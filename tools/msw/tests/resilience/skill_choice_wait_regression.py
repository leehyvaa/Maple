"""Choice and retirement recovery execute authored handlers against native boundary ports."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
from mlua_test_harness import create_harness
from ui_request_ownership_regression import load_authored_handler


class SkillChoiceWaitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('UIRequestWaitLogic')
        cls.h.load_class('SkillChoiceRequestRecoveryLogic')
        for name in ('OnObserved','OnWriteConfirmed','OnRecoveryResponse'):
            load_authored_handler(cls.h,'SkillChoiceRequestRecoveryLogic',name)
        cls.h.load_class('SkillChoiceUILogic', {'BeginOwnedRequest','DispatchOwnedRequest','RetryOwnedRequest',
          'InvalidatePendingRequest','AdvanceRequestTimeout','OwnsRequestResult'})
        load_authored_handler(cls.h,'SkillChoiceUILogic','OnSkillChoiceRequestResult')

    def setUp(self):
        self.lua.execute('''
          isvalid=function(v)return type(v)=='table'end
          log=function()end;log_warning=function()end;log_error=function()end
          _DataStorageService=setmetatable({},{__index=function()error('NO_CLIENT_DB')end})
          _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,raw)return raw end,
            DecodeObject=function(_,raw)return type(raw)=='table' and raw or nil end}
          _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
          local serial=0;_UtilLogic={ElapsedSeconds=100,NewGuid=function()serial=serial+1 return 'id'..serial end}
          calls={};routes={};renders=0;enabled=true
          _UIScreenStateLogic={CurrentScreen='SKILL_CHOICE',Navigate=function(_,action,payload)table.insert(routes,{action=action,payload=payload})end}
          _UIScreenRequestSessionLogic={GetOperationsPolicy=function()return {UI_REQUEST_TIMEOUT_SECONDS=12}end}
          bridge={RequestLoadCached=function(_,id)table.insert(calls,{op='Load',id=id})end}
          _GameRequestBridgeCharacterLogic={RequestResolveSkillChoice=function(_,b,c,o,s,slot,fragment,id)table.insert(calls,{op='ResolveSkillChoice',id=id})end,
            RequestRejectSkillChoice=function(_,b,c,o,s,id)table.insert(calls,{op='RejectSkillChoice',id=id})end}
          _GameRequestBridgeFacilityLogic={RequestStartRetirement=function(_,b,c,s,id)table.insert(calls,{op='StartRetirement',id=id})end,
            RequestClaimLifecycleJob=function(_,b,job,id)table.insert(calls,{op='ClaimLifecycleJob',job=job,id=id})end}
          _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,query)table.insert(calls,{op='ObservedResult',originalOp=op,original=id,id=query})end}
          _RewardAcquireOverlayLogic={Show=function()error('UNEXPECTED_REWARD_REPLAY')end}
          waiters=_UIRequestWaitLogic;waiters:OnEndPlay();waiters:RegisterPolicyPort({enabled=function()return enabled end})
          recovery=_SkillChoiceRequestRecoveryLogic;recovery:OnEndPlay()
          view=_SkillChoiceUILogic;view:InvalidatePendingRequest();view.ScreenRoot={Enable=true};view.StatusText={}
          view.GetBridge=function()return bridge end;view.Render=function()renders=renders+1 end
          view.CloseSkillConfirmPopup=function()end
          view.CharacterId='member-a';view.OfferId='offer-a';view.SelectedSkillId='skill-a';view.RetirementJobId=''
          view.Mode='SKILL';view.ParentReturnMode='POST_SETTLEMENT'
          function begin(op)
            if op=='StartRetirement' then view.Mode='RETIREMENT';view.ParentReturnMode='' end
            local id=view:BeginOwnedRequest(op,'skill-');view.PendingSlot='slot1';assert(id~='')
            assert(view:DispatchOwnedRequest());return id
          end
          function event(op,id,ok,code,payload)return {Topic='REQUEST_RESULT',Action=op,PayloadJson={clientActionId=id,ok=ok,code=code or 'OK',payloadJson=payload or {}}}end
          function snapshot(id,job)
            return {lifecycle={jobs={{kind='RETIRE',characterId='member-a',retirementStartOperationId=id,
              retirementStartSkillId='skill-a',state='READY',jobId=job or 'job-a'}}}}
          end
        ''')

    def test_retirement_native_proof_replaces_queued_metadata_without_spending_its_credit(self):
        self.lua.execute('''
          local id=begin('StartRetirement');view:OnSkillChoiceRequestResult(event('StartRetirement',id,false,'SAVE_FAILED'))
          local intent=recovery.Intent;assert(waiters.PendingReads[intent.owner]~=nil)
          recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestStartRetirement',StorageOperation='RETIREMENT_START'})
          waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='Load' and intent.owner.waitReads==1)
          recovery:OnRecoveryResponse(event('StartRetirement',id,false,'APPLICATION_RESULT_INVALID'))
          assert(recovery.Intent==intent and intent.confirmed)
        ''')

    def test_normal_choice_response_preserves_existing_flow_and_adds_no_read(self):
        self.lua.execute('''
          local id=begin('ResolveSkillChoice')
          view:OnSkillChoiceRequestResult(event('ResolveSkillChoice',id,true))
          waiters:Advance(100)
          assert(recovery.Intent==nil and #calls==1 and #routes==1 and routes[1].action=='RETURN_SKILL_PARENT')
        ''')

    def test_two_second_release_removes_blocking_root_and_never_reissues_choice(self):
        self.lua.execute('''
          local id=begin('ResolveSkillChoice');waiters:Advance(2)
          assert(not view.ScreenRoot.Enable and view.PendingRequestId=='' and recovery.Intent.id==id)
          assert(#routes==1 and routes[1].action=='OPEN_MANAGEMENT')
          waiters:Advance(8);waiters:Advance(2);view:RetryOwnedRequest();waiters:Advance(100)
          assert(#calls==2 and calls[2].op=='ObservedResult' and calls[2].original==id)
          assert(view:BeginOwnedRequest('ResolveSkillChoice','another-')=='')
        ''')

    def test_unknown_reply_or_metadata_cannot_end_intent_and_exact_late_proof_never_reopens(self):
        self.lua.execute('''
          local id=begin('RejectSkillChoice');view:OnSkillChoiceRequestResult(event('RejectSkillChoice',id,false,'SAVE_FAILED'))
          waiters:Advance(2);assert(recovery.Intent.id==id and not view.ScreenRoot.Enable)
          local observed={QueryId=calls[2].id,Operation='RejectSkillChoice',RequestId=id,Known=false,Ok=false}
          recovery:OnObserved(observed);assert(recovery.Intent~=nil)
          local count=#routes;observed.Known=true;observed.Ok=true;recovery:OnObserved(observed)
          assert(recovery.Intent==nil and #routes==count and #calls==2)
        ''')

    def test_early_write_proof_also_releases_invisible_dim_when_original_reply_is_lost(self):
        self.lua.execute('''
          local id=begin('ResolveSkillChoice')
          recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestResolveSkillChoice',StorageOperation='GROWTH_SKILL_CHOICE'})
          waiters:Advance(100)
          assert(recovery.Intent==nil and not view.ScreenRoot.Enable and #routes==1 and #calls==1)
        ''')

    def test_retirement_exact_start_proof_reads_then_claims_one_bound_job(self):
        self.lua.execute('''
          local id=begin('StartRetirement');waiters:Advance(2)
          recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestStartRetirement',StorageOperation='RETIREMENT_START'})
          waiters:Advance(2);assert(#calls==2 and calls[2].op=='Load')
          local response=event('Load',calls[2].id,true,'OK',snapshot(id))
          recovery:OnRecoveryResponse(response);recovery:OnRecoveryResponse(response)
          assert(#calls==3 and calls[3].op=='ClaimLifecycleJob' and calls[3].job=='job-a' and calls[3].id=='retire-claim-'..id)
          assert(recovery.Intent.operation=='ClaimLifecycleJob','start confirmation was displayed as completed retirement')
          local count=#routes;recovery:OnRecoveryResponse(event('ClaimLifecycleJob',calls[3].id,true))
          assert(recovery.Intent==nil and #routes==count and not view.ScreenRoot.Enable)
        ''')

    def test_retirement_missing_or_foreign_job_never_mints_a_claim(self):
        self.lua.execute('''
          local id=begin('StartRetirement');waiters:Advance(2)
          recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestStartRetirement',StorageOperation='RETIREMENT_START'})
          waiters:Advance(2)
          recovery:OnRecoveryResponse(event('Load',calls[2].id,true,'OK',snapshot('another-start')))
          waiters:Advance(100);recovery:OnUpdate(100)
          assert(#calls==2 and recovery.Intent==nil,'a confirmed start without its exact job must not hold the lock')
          view:InvalidatePendingRequest();assert(view:BeginOwnedRequest('ResolveSkillChoice','after-')~='')
        ''')

    def test_retirement_malformed_jobs_never_continue(self):
        self.lua.execute('''
          begin('StartRetirement');recovery.Intent.confirmed=true
          assert(not recovery:ContinueRetirement(recovery.Intent,{lifecycle={jobs='malformed'}}))
        ''')

    def test_retirement_lost_recovery_read_releases_without_claim(self):
        self.lua.execute('''
          local id=begin('StartRetirement');waiters:Advance(2)
          recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestStartRetirement',StorageOperation='RETIREMENT_START'})
          waiters:Advance(2);assert(#calls==2 and calls[2].op=='Load')
          waiters:Advance(10);recovery:OnUpdate(1)
          assert(recovery.Intent==nil and #calls==2)
        ''')

    def test_dropped_choice_is_asked_again_and_known_failure_is_final(self):
        # A request dropped before admission never replies; the choice lock must resolve by a later final answer.
        self.lua.execute('''
          local id=begin('ResolveSkillChoice');waiters:Advance(2);waiters:Advance(8);waiters:Advance(2)
          assert(#calls==2 and calls[2].op=='ObservedResult')
          recovery:OnUpdate(1);assert(#calls==2,'re-query is rate limited')
          _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+30;recovery:OnUpdate(1)
          assert(#calls==3 and calls[3].op=='ObservedResult' and calls[3].original==id)
          recovery:OnObserved({QueryId=calls[2].id,Operation='ResolveSkillChoice',RequestId=id,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
          assert(recovery.Intent~=nil,'a superseded query cannot settle the intent')
          recovery:OnObserved({QueryId=calls[3].id,Operation='ResolveSkillChoice',RequestId=id,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'})
          assert(recovery.Intent==nil and #calls==3)
        ''')

    def test_spent_read_budget_still_sends_final_result_query(self):
        self.lua.execute('''
          local id=begin('RejectSkillChoice');waiters:Advance(2)
          recovery.Intent.owner.waitReads=2;waiters:Advance(8)
          assert(#calls==2 and calls[2].op=='ObservedResult' and calls[2].original==id)
        ''')

    def test_retirement_late_snapshot_pauses_new_child_while_off_then_keeps_stable_id(self):
        self.lua.execute('''
          local id=begin('StartRetirement');enabled=false;waiters:Advance(2)
          recovery:OnRecoveryResponse(event('StartRetirement',id,true,'OK',snapshot(id)))
          assert(#calls==1 and recovery.Intent.pendingClaimJobId=='job-a')
          enabled=true;recovery:OnUpdate(1);recovery:OnUpdate(1)
          assert(#calls==2 and calls[2].id=='retire-claim-'..id)
          recovery:OnEndPlay();waiters:Advance(100);assert(#calls==2 and recovery.Intent==nil)
        ''')

    def test_pre_dispatch_exception_has_finite_release_without_a_proof_or_write(self):
        self.lua.execute('''
          view.Render=function()error('RENDER_FAILED')end
          assert(not pcall(function()view:BeginOwnedRequest('ResolveSkillChoice','not-sent-')end))
          waiters:Advance(2);waiters:Advance(8);waiters:Advance(100)
          assert(not view.ScreenRoot.Enable and recovery.Intent==nil and #calls==0)
        ''')

    def test_confirmed_cached_job_continuation_releases_root_before_replacing_deadline_owner(self):
        self.lua.execute('''
          local id=begin('StartRetirement')
          assert(not recovery:ConsumeResult('StartRetirement',{clientActionId=id,ok=true,payloadJson='broken'}))
          assert(recovery.Intent.confirmed and view.ScreenRoot.Enable)
          assert(recovery:ContinueRetirement(recovery.Intent,snapshot(id)))
          assert(not view.ScreenRoot.Enable and #routes==1 and #calls==2 and calls[2].op=='ClaimLifecycleJob')
          recovery:OnRecoveryResponse(event('ClaimLifecycleJob',calls[2].id,true))
          waiters:Advance(100);assert(recovery.Intent==nil and #routes==1 and not view.ScreenRoot.Enable)
        ''')


if __name__=='__main__':unittest.main()
