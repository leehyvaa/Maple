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
        for name in ('OnPresentation','OnPromotionClaimObserved','OnPersonalityWriteConfirmed','OnPersonalityObserved'):
            load_authored_handler(cls.h,'PromotionPersonalityUILogic',name)

    def setUp(self):
        self.lua.execute('''
          isvalid=function(v)return type(v)=='table'end
          log=function()end;log_warning=function()end;log_error=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          local serial=0;_UtilLogic={ElapsedSeconds=100,NewGuid=function()serial=serial+1 return 'id'..serial end}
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
          assert(calls[3].op=='ObservedResult' and calls[3].originalOp=='Personality' and calls[3].original==id)
          assert(not p.PopupRoot.Enable and p.ResolveId==id and p.ApplyCandidate and calls[4].op=='Snapshot')
          p:HandleMetaResult('Snapshot',{ok=true,payloadJson=snap(calls[4].id)})
          waiters:Advance(2);assert(calls[5].op=='Snapshot')
          for i=1,20 do waiters:Advance(10);p:OnUpdate(10);p:Retry() end
          assert(#calls==5 and p.ResolveId==id and p.Choice.candidateTag=='KEEN' and not p.RetryButton.Entity.Enable)
        ''')

    def test_known_choice_failure_is_final_and_unblocks_next_promotion(self):
        self.lua.execute('''
          preview();p:Resolve(true);local id=p.ResolveId
          p:HandleMetaResult('Personality',result(false,'SAVE_FAILED'))
          local q=calls[3];assert(q.op=='ObservedResult' and q.original==id)
          p:OnPersonalityObserved({Operation='Personality',RequestId=id,QueryId='other',Known=true,Ok=false,Code='SAVE_FAILED'})
          assert(p.ResolveId==id)
          p:OnPersonalityObserved({Operation='Personality',RequestId=id,QueryId=q.id,Known=true,Ok=false,Code='SAVE_FAILED'})
          assert(p.ResolveId=='' and p.CharacterId=='' and not p.Dismissed)
          assert(p:TrackClaim('member-b','claim-b',context))
        ''')

    def test_dropped_choice_asks_final_result_at_deadline_and_again_after_thirty_seconds(self):
        # A choice dropped before admission never replies; it must not block later promotions for the session.
        self.lua.execute('''
          preview();p:Resolve(false);local id=p.ResolveId
          waiters:Advance(10)
          local first=calls[#calls];assert(first.op=='ObservedResult' and first.originalOp=='Personality' and first.original==id)
          local count=#calls;p:OnUpdate(1);assert(#calls==count,'re-query is rate limited')
          _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+30;p:OnUpdate(1)
          local second=calls[#calls];assert(#calls==count+1 and second.op=='ObservedResult' and second.id~=first.id)
          p:OnPersonalityObserved({Operation='Personality',RequestId=id,QueryId=second.id,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
          assert(p.ResolveId=='' and p:TrackClaim('member-b','claim-b',context))
          for _,call in ipairs(calls)do assert(call.op~='Personality' or call.id==id,'choice was resubmitted') end
        ''')

    def test_lost_claim_query_is_asked_again_after_thirty_seconds(self):
        self.lua.execute('''
          p:TrackClaim('member-a','claim-a',context);waiters:Advance(10);waiters:Advance(2)
          assert(#calls==1 and calls[1].op=='ObservedResult')
          p:OnUpdate(1);assert(#calls==1)
          _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+30;p:OnUpdate(1)
          assert(#calls==2 and calls[2].op=='ObservedResult' and calls[2].original=='claim-a')
          enabled=false;_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+60;p:OnUpdate(1)
          assert(#calls==2,'OFF pauses the automatic claim re-query');enabled=true
          p:OnPromotionClaimObserved({Operation='ClaimLifecycleJob',RequestId='claim-a',QueryId=calls[2].id,Known=true,Ok=false})
          assert(p.ClaimRequestId=='' and p:TrackClaim('member-b','claim-b',context))
        ''')

    def test_dismissed_comparison_with_lost_reads_is_abandoned_without_keep(self):
        self.lua.execute('''
          p:TrackClaim('member-a','claim-a',context);visit=2;_UIScreenStateLogic.CurrentScreen='HOME';p:OnUpdate(1)
          p:HandleClaimResult({ok=true,clientActionId='claim-a'})
          for i=1,10 do waiters:Advance(10);waiters:Advance(2);p:OnUpdate(1) end
          assert(p.CharacterId=='' and p.ResolveId=='' and not p.Dismissed)
          for _,call in ipairs(calls)do assert(call.op~='Personality','a lost read must not manufacture KEEP') end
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
