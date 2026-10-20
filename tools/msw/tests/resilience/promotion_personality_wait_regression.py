"""Authored promotion wait/correlation handlers; native UI and network are boundary ports."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class PromotionPersonalityWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('UIRequestWaitLogic')
        cls.h.load_class('PromotionPersonalityUILogic')
        cls.h.load_class('CharacterMetaLogic', {'HandleResolvePersonality','DispatchAppearanceResult'})
        for name in ('OnPresentation','OnPromotionClaimObserved','OnPersonalityWriteConfirmed'):
            load_authored_handler(cls.h,'PromotionPersonalityUILogic',name)

    def setUp(self):
        self.lua.execute('''
          isvalid=function(v)return type(v)=='table'end
          log=function()end;log_warning=function()end;log_error=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          local serial=0;_UtilLogic={NewGuid=function()serial=serial+1 return 'id'..serial end}
          enabled=true;calls={};refreshes=0;visit=1
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return enabled end})
          p=_PromotionPersonalityUILogic
          p.PopupRoot=setmetatable({Enable=false},{__index=function(t,k)if k=='EnabledInHierarchy' then return t.Enable end end})
          p.OwnerRoot={EnabledInHierarchy=true}
          for _,key in ipairs({'TitleText','StatusText','PreviousName','PreviousDetail','CandidateName','CandidateDetail'}) do p[key]={Text=''} end
          for _,key in ipairs({'KeepButton','ApplyButton','RetryButton','CloseButton'}) do p[key]={Enable=true,Entity={Enable=true}} end
          p.Connections={};p:ResetSession();p.OperationsPolicy={UI_PROMOTION_TIMEOUT_SECONDS=30}
          bridge={};context={bridge=bridge,currentVisit=function()return visit end,refresh=function()refreshes=refreshes+1 end,reopen=function()end}
          _UIScreenStateLogic={CurrentScreen='MANAGEMENT'}
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
          _CharacterPersonalityDisplaySupportLogic={PersonalityNameFromSnapshot=function(_,s,tag)return tag end,
            PersonalityDescriptionFromSnapshot=function()return 'description' end,FormatPersonalityModifiersFromSnapshot=function()return 'modifiers' end}
          _PostSettlementGrowthQueueLogic={Active=false,CountPendingOffers=function()return 0 end}
          _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return type(raw)=='table' and raw or nil end,
            DecodePresentationEnvelope=function(_,topic,op,raw)return raw end}
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,query)table.insert(calls,{op='ObservedResult',originalOp=op,original=id,id=query})end}
          _GameRequestBridgeCharacterLogic={RequestCharacterMetaSnapshot=function(_,b,id)table.insert(calls,{op='Snapshot',id=id})end,
            RequestCharacterMetaPersonality=function(_,b,c,apply,id)table.insert(calls,{op='Personality',character=c,apply=apply,id=id})end}
          function snap(id,state,op)
            return {requestId=id,characters={{characterId='member-a',baseName='Member',pendingPersonalityChoice={state=state or 'PENDING',
              currentTag='BOLD',candidateTag='KEEN',promotion=2,operationId=op}}}}
          end
          function preview()
            assert(p:TrackClaim('member-a','claim-a',context))
            p:HandleClaimResult({ok=true,clientActionId='claim-a'})
            p:HandleMetaResult('Snapshot',{ok=true,payloadJson=snap(calls[1].id)})
          end
          function result(ok,code,state,op)
            return {ok=ok,code=code,payloadJson=snap(p.ResolveId,state,op)}
          end
        ''')

    def test_native_claim_reply_cancels_queued_metadata_before_normal_preview(self):
        self.lua.execute('''
          p:TrackClaim('member-a','claim-a',context);waiters:Advance(10)
          local owner=p._T.waitOwner;assert(waiters.PendingReads[owner]~=nil)
          p:HandleClaimResult({ok=true,clientActionId='claim-a'});waiters:Advance(2)
          assert(#calls==1 and calls[1].op=='Snapshot' and (owner.waitReads or 0)==0)
        ''')

    def test_normal_claim_and_choice_add_no_recovery_read_or_repeat(self):
        self.lua.execute('''
          preview();p:Resolve(true);local id=p.ResolveId
          p:HandleMetaResult('Personality',result(true,'OK','RESOLVED',id));waiters:Advance(100)
          assert(#calls==2 and calls[2].apply and p.ResolveId=='' and refreshes==1 and not p.PopupRoot.Enable)
        ''')

    def test_unknown_choice_keeps_frozen_intent_and_only_two_reads(self):
        self.lua.execute('''
          preview();p:Resolve(true);local id=p.ResolveId
          p:HandleMetaResult('Personality',result(false,'SAVE_FAILED'));waiters:Advance(2)
          assert(not p.PopupRoot.Enable and p.ResolveId==id and p.ApplyCandidate and calls[3].op=='Snapshot')
          p:HandleMetaResult('Snapshot',{ok=true,payloadJson=snap(calls[3].id)})
          waiters:Advance(2);assert(calls[4].op=='Snapshot')
          for i=1,20 do waiters:Advance(10);p:OnUpdate(10);p:Retry() end
          assert(#calls==4 and p.ResolveId==id and p.Choice.candidateTag=='KEEN' and not p.RetryButton.Entity.Enable)
        ''')

    def test_lost_preview_releases_at_two_seconds_and_never_selects_keep(self):
        self.lua.execute('''
          assert(p:TrackClaim('member-a','claim-a',context));p:HandleClaimResult({ok=true,clientActionId='claim-a'})
          enabled=false;waiters:Advance(2);assert(not p.PopupRoot.Enable and not p.Busy and p.ResolveId=='')
          waiters:Advance(8);p:OnUpdate(10);assert(#calls==1 and p.ResolveId=='')
          enabled=true;p:OnUpdate(1);waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='Snapshot' and p.ResolveId=='')
          p:HandleMetaResult('Snapshot',{ok=true,payloadJson=snap(calls[2].id)})
          assert(p.PopupRoot.Enable and p.Choice.candidateTag=='KEEN' and p.ResolveId=='')
        ''')

    def test_unrelated_read_or_choice_does_not_settle_original_owner(self):
        self.lua.execute('''
          preview();p:Resolve(true);local id=p.ResolveId
          p:HandleMetaResult('Snapshot',{ok=true,payloadJson=snap('other','RESOLVED',id)})
          p:HandleMetaResult('Personality',{ok=true,payloadJson=snap('other','RESOLVED','other')})
          assert(p.ResolveId==id and refreshes==0 and p.PopupRoot.Enable)
          p:OnPersonalityWriteConfirmed({RequestId=id,RequestOperation='RequestCharacterMetaPersonality',StorageOperation='PERSONALITY_CHOICE'})
          waiters:Advance(100);assert(p.ResolveId=='' and not p.PopupRoot.Enable and #calls==2 and refreshes==0)
        ''')

    def test_explicit_dismiss_keeps_previous_once_and_late_result_never_reopens(self):
        self.lua.execute('''
          preview();p:Dismiss();local id=p.ResolveId
          assert(#calls==2 and calls[2].apply==false and not p.PopupRoot.Enable)
          visit=2;_UIScreenStateLogic.CurrentScreen='HOME';p:OnUpdate(10);p:Dismiss();waiters:Advance(2)
          p:HandleMetaResult('Personality',result(true,'OK','RESOLVED',id))
          waiters:Advance(100);assert(#calls==2 and p.ResolveId=='' and refreshes==0 and not p.PopupRoot.Enable)
        ''')

    def test_lost_claim_requires_exact_known_proof_before_candidate_read(self):
        self.lua.execute('''
          p:TrackClaim('member-a','claim-a',context);waiters:Advance(10);waiters:Advance(2)
          assert(#calls==1 and calls[1].op=='ObservedResult' and calls[1].original=='claim-a')
          local e={Operation='ClaimLifecycleJob',RequestId='claim-a',QueryId=calls[1].id,Known=false,Ok=false}
          p:OnPromotionClaimObserved(e);waiters:Advance(100);assert(#calls==1 and p.ClaimRequestId=='claim-a')
          e.Known=true;e.Ok=true;p:OnPromotionClaimObserved(e);waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='Snapshot')
          p:HandleMetaResult('Snapshot',{ok=true,payloadJson=snap(calls[2].id)})
          assert(p.PopupRoot.Enable and p.ResolveId=='' and p.Choice.candidateTag=='KEEN')
        ''')

    def test_departure_before_claim_proof_waits_for_candidate_and_off_pauses_keep(self):
        self.lua.execute('''
          p:TrackClaim('member-a','claim-a',context);visit=2;_UIScreenStateLogic.CurrentScreen='HOME';p:OnUpdate(1)
          assert(#calls==0 and p.Dismissed and p.ResolveId=='')
          p:HandleClaimResult({ok=true,clientActionId='claim-a'});waiters:Advance(2)
          assert(#calls==1 and calls[1].op=='Snapshot')
          enabled=false;p:HandleMetaResult('Snapshot',{ok=true,payloadJson=snap(calls[1].id)})
          assert(p._T.keepReady and #calls==1 and not p.PopupRoot.Enable)
          enabled=true;p:OnUpdate(1);p:OnUpdate(1)
          assert(#calls==2 and calls[2].op=='Personality' and calls[2].apply==false and p.Dismissed)
        ''')

    def test_uncertain_claim_never_authorizes_keep_or_replaces_original_claim(self):
        self.lua.execute('''
          p:TrackClaim('member-a','claim-a',context);p:CloseWithPrevious()
          p:HandleClaimResult({ok=false,code='SAVE_FAILED',clientActionId='claim-a'});waiters:Advance(2)
          assert(p.ClaimRequestId=='claim-a' and p.ResolveId=='' and #calls==1 and calls[1].op=='ObservedResult')
          p:OnEndPlay();waiters:Advance(100);assert(#calls==1 and p.CharacterId=='')
        ''')

    def test_growth_resume_deadline_does_not_manufacture_a_personality_write(self):
        self.lua.execute('''
          p:TrackClaim('member-a','claim-a',context);p._T.resumeScreen='MANAGEMENT';_UIScreenStateLogic.CurrentScreen='HOME'
          p:ResumeAfterGrowth();p:OnUpdate(10)
          assert(p.CharacterId=='' and not p.PopupRoot.Enable and #calls==0)
        ''')

    def test_server_personality_response_attaches_request_id_without_database_access(self):
        self.lua.execute('''
          _HttpService={JSONDecode=function(_,v)return v end,JSONEncode=function(_,v)return v end}
          _CharacterMetaApplicationLogic={HandleResolvePersonality=function()return {operation='Personality',ok=false,code='SAVE_FAILED',payloadJson=''}end}
          local response=nil;_CharacterMetaLogic.ReceiveMetaResult=function(_,op,ok,code,payload,user)response={op=op,ok=ok,code=code,payload=payload,user=user}end
          _CharacterMetaLogic:HandleResolvePersonality('user-a','member-a',true,'choice-a')
          assert(response.op=='Personality' and response.payload.requestId=='choice-a' and response.user=='user-a' and not response.ok)
        ''')


if __name__=='__main__':unittest.main()
