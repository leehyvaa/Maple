"""Real authored tutorial request owner: bounded waits, exact proof and original-ID retries."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'.builder-work/ui-review-deps'))
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments, lower_continue

class TutorialPersistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('UIRequestWaitLogic')
        cls.h.load_class('TutorialRequestRecoveryLogic')
        cls.h.load_class('TutorialProgressSupportLogic')
        cls.h.load_class('TutorialFlowLogic',{'ScheduleReturnHome','ScheduleTargetRetry','ClearTargetRetry','OnUpdate','InstallRequestPorts','RequestStarterGrant','ClearPersistQueue','ApplySnapshot','ShowIfScreenMatches','SuspendGuidance'})
        source=(ROOT/'RootDesk/MyDesk/Tutorial/TutorialRequestRecoveryLogic.mlua').read_text(encoding='utf-8-sig')
        for name in ('OnObservedResult','OnWriteConfirmed'):
            converted=source.replace('handler '+name+'(', 'method void '+name+'(',1)
            body=next(body for n,_,body in method_bodies(converted) if n==name)
            cls.lua.globals()._TutorialRequestRecoveryLogic[name]=cls.lua.eval(
                'function(self,event)\n'+lower_continue(lower_compound_assignments(body))+'\nend')

    def setUp(self):
        self.lua.execute('''
            function log()end;function log_warning()end;function isvalid(v)return v~=nil end
            sent={};proofs={};loads={};applied={};quiet=0;rejected={};allowed=true;policy=true
            waitOwner=_UIRequestWaitLogic;waitOwner:OnEndPlay()
            waitOwner:RegisterPolicyPort({enabled=function()return policy end})
            recovery=_TutorialRequestRecoveryLogic;recovery.Entries={}
            bridge={InvalidateSnapshotCache=function()end,RequestLoadCached=function(_,id,fresh)table.insert(loads,id)end}
            recovery:Install({bridge=function()return bridge end,canSend=function()return allowed end,
                quiet=function()quiet=quiet+1 end,reject=function(code)table.insert(rejected,code)end,
                apply=function(state,isQuiet)table.insert(applied,{state=state,quiet=isQuiet})end})
            _GameRequestBridgeTutorialLogic={
                RequestGrantStarterBundle=function(_,b,g,id)table.insert(sent,{operation='TutorialGrant',generation=g,id=id})end,
                RequestPersist=function(_,b,f,s,c,k,g,id)table.insert(sent,{operation='TutorialPersist',flowId=f,stepId=s,completed=c,skipped=k,generation=g,id=id})end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                table.insert(proofs,{operation=op,id=id,query=q})end}
            _UIPresentationEventBusLogic={DecodeObject=function()return decoded end}
            function progress(step,g)recovery:Persist({flowId='FLOW_MAIN',stepId=step,completed=false,skipped=false,generation=g or 1})end
            function tick(dt)waitOwner:Advance(dt);recovery:OnUpdate(dt)end
            function answer(op,id,ok,code)recovery:ObserveResult(op,{clientActionId=id,ok=ok,code=code,payloadJson='fixture'})end
            function proof(row,ok,code)recovery:OnObservedResult({Operation=row.operation,RequestId=row.id,QueryId=row.query,Known=true,Ok=ok,Code=code})end
        ''')

    def check(self,s):self.lua.execute(s)

    def test_duplicate_and_confirmed_progress_are_suppressed(self):
        self.check("progress('A');progress('A');assert(#sent==1);answer('TutorialPersist',sent[1].id,true);progress('A');assert(#sent==1)")

    def test_latest_unsent_progress_waits_for_exact_predecessor_proof(self):
        self.check("progress('A');progress('B');progress('C');tick(2);tick(2);tick(6);assert(#sent==1 and quiet>0);proof(proofs[1],true);assert(#sent==2 and sent[2].stepId=='C')")

    def test_timeout_never_replays_a_mutation(self):
        self.check("progress('A');for i=1,40 do tick(20)end;assert(#sent==1 and #proofs==1 and #loads==0 and recovery:IsPending());assert(next(waitOwner.Entries)==nil)")

    def test_off_switch_still_unblocks_at_two_seconds_and_retires_at_ten(self):
        self.check("policy=false;recovery:StartGrant(1);tick(1.99);assert(quiet==0);tick(.01);assert(quiet==1);tick(8);assert(next(waitOwner.Entries)==nil);assert(#sent==1 and #proofs==0 and #loads==0)")

    def test_turning_reads_on_after_deadline_does_not_resubmit(self):
        self.check("policy=false;recovery:StartGrant(1);tick(20);policy=true;tick(1);tick(2);assert(#sent==1 and #proofs==1)")

    def test_transient_rejections_use_same_frozen_id_at_most_three_times(self):
        self.check("progress('A');local id=sent[1].id;for i=1,3 do answer('TutorialPersist',id,false,'LOAD_NOT_READY');tick(2)end;assert(#sent==3 and #rejected==1);for _,r in ipairs(sent)do assert(r.id==id and r.stepId=='A')end")

    def test_validation_rejection_is_not_retried(self):
        self.check("recovery:StartGrant(1);answer('TutorialGrant',sent[1].id,false,'TUTORIAL_GRANT_STALE');for i=1,20 do tick(20)end;assert(#sent==1 and #proofs==0 and #rejected==1 and #applied==0)")

    def test_unknown_save_is_read_only_and_not_a_failed_grant(self):
        self.check("recovery:StartGrant(1);answer('TutorialGrant',sent[1].id,false,'SAVE_FAILED');tick(2);assert(#sent==1 and #proofs==1 and #rejected==0 and #applied==0)")

    def test_grant_proof_reserves_only_one_post_confirmation_load(self):
        self.check("recovery:StartGrant(1);tick(2);tick(2);proof(proofs[1],true);tick(2);for i=1,20 do tick(20)end;assert(#sent==1 and #proofs==1 and #loads==1 and #applied==0)")

    def test_matching_late_grant_result_applies_once_without_reopening(self):
        self.check("recovery:StartGrant(1);tick(10);decoded={tutorialState={grantGeneration=1,rewardGranted=true}};answer('TutorialGrant',sent[1].id,true);answer('TutorialGrant',sent[1].id,true);assert(#applied==1 and applied[1].quiet and #sent==1)")

    def test_grant_payload_wrong_generation_never_applies(self):
        self.check("recovery:StartGrant(1);decoded={tutorialState={grantGeneration=2,rewardGranted=true}};answer('TutorialGrant',sent[1].id,true);assert(#applied==0)")

    def test_old_generation_proof_is_rejected(self):
        self.check("recovery:StartGrant(1);tick(2);tick(2);local old=proofs[1];recovery:StartGrant(2);proof(old,true);tick(2);assert(#loads==0 and #applied==0 and sent[2].generation==2)")

    def test_false_loaded_receipt_never_completes_original(self):
        self.check("recovery:StartGrant(1);recovery:ObserveSnapshot({grantGeneration=1,rewardGranted=false});assert(recovery:IsPending() and #sent==1);recovery:ObserveSnapshot({grantGeneration=1,rewardGranted=true});assert(not recovery:IsPending() and #sent==1)")

    def test_wrong_metadata_ids_do_not_release_pending_progress(self):
        self.check("progress('A');tick(2);tick(2);local p=proofs[1];recovery:OnObservedResult({Operation=p.operation,RequestId='other',QueryId=p.query,Known=true,Ok=true});assert(recovery:IsPending() and recovery.ConfirmedSignature=='')")

    def test_write_proof_requires_original_rpc_and_request(self):
        self.check("recovery:StartGrant(1);local id=sent[1].id;recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestPersist'});tick(1);assert(#loads==0);recovery:OnWriteConfirmed({RequestId=id,RequestOperation='RequestGrantStarterBundle'});tick(2);assert(#loads==1 and #applied==0)")

    def test_reset_drops_queue_and_cancels_delayed_reads(self):
        self.check("progress('A');progress('B');tick(2);recovery:Reset(2);tick(20);assert(#sent==1 and #proofs==0 and not recovery:IsPending())")

    def test_blocked_gameplay_prevents_only_unsent_progress(self):
        self.check("allowed=false;progress('A');for i=1,10 do tick(10)end;assert(#sent==0);allowed=true;tick(1);assert(#sent==1)")

    def test_return_home_busy_does_not_register_an_unbounded_timer(self):
        self.check('''
            view=_TutorialFlowLogic;view._T={};view.ReturnHomeTimerId=0;view.ActiveStepId='HOME';view.Completed=false;view.Skipped=false
            view.CurrentStep=function()return{stepId='HOME'}end;view.IsOnRequiredScreen=function()return true end
            view.Hide=function()quiet=quiet+1 end
            _UITransitionStatusLogic={IsIdle=function()return false end};_SkillLoadoutUILogic={PendingId='pending'}
            timers={};_TimerService={SetTimerOnce=function(_,fn)table.insert(timers,fn);return #timers end}
            view:ScheduleReturnHome();timers[1]();for i=1,10 do view:ScheduleReturnHome()end
            assert(#timers==1 and view.ReturnHomeTimerId==0 and view._T.requestGuidanceDeferred)
        ''')

    def test_native_target_timer_failure_is_still_bounded(self):
        self.check('''
            view=_TutorialFlowLogic;view._T={};view.Ready=false;view.LayoutElapsed=0
            view.TargetRetryTimerId=0;view.TargetRetryAttempts=0;view.ReturnHomeTimerId=0
            view.ClearAdvance=function()end;view.Hide=function()quiet=quiet+1 end
            view.GrantRequestInFlight=false
            _OnboardingPresentationGateLogic={HelpButtonSpotlight=false}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)if key=='TUTORIAL_TARGET_RETRY_SECONDS'then return .2 end;return 100 end}
            registrations=0;_TimerService={SetTimerRepeat=function()registrations=registrations+1;return 0 end,ClearTimer=function()end}
            view:ScheduleTargetRetry()
            for i=1,99 do view:OnUpdate(.1);view:ScheduleTargetRetry()end
            assert(registrations==1 and not view._T.guidanceSuspended)
            view:OnUpdate(.2);view:ScheduleTargetRetry()
            assert(view._T.guidanceSuspended and view._T.targetRetryFrame==nil and registrations==1)
        ''')

    def test_real_facade_late_grant_cannot_show_overlay_after_deadline(self):
        self.check('''
            view=_TutorialFlowLogic;view._T={};view.GrantGeneration=1;view.Completed=false;view.Skipped=false
            view.ReturnHomeTimerId=0;view.TargetRetryTimerId=0;view.TargetRetryAttempts=0
            view.TutorialRoot={Enable=true};view.Hide=function(self)self.TutorialRoot.Enable=false end
            view.ClearAdvance=function()end;view.HideMoveFrames=function()end
            view.StepsByFlow={FLOW_MAIN={{stepId='A'}}};view.StepIndexById={['FLOW_MAIN:A']=1}
            _UIScreenStateLogic={AccountMaintenanceBlocked=false};_OnboardingPresentationGateLogic={HelpButtonSpotlight=false}
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            view:InstallRequestPorts();view:RequestStarterGrant();tick(2)
            assert(not view.TutorialRoot.Enable and view._T.requestGuidanceDeferred)
            decoded={tutorialState={flowId='FLOW_MAIN',stepId='A',grantGeneration=1,rewardGranted=true}}
            answer('TutorialGrant',sent[1].id,true)
            assert(view.StarterReady and not view.TutorialRoot.Enable and view._T.requestGuidanceDeferred and #sent==1)
        ''')

    def test_server_same_confirmed_step_does_not_write_or_increment_version(self):
        self.check('''
            data={dataVersion=7,gold=12111,tutorialState={grantGeneration=1,flowId='FLOW_MAIN',stepId='A'}}
            writes=0
            _UIPresentationFeatureCatalogLogic={BuildTutorialCatalog=function()return {stepIndexById={['FLOW_MAIN:A']=1,['FLOW_MAIN:B']=2}}end}
            _PersistenceDomainRegistryLogic.ResourcesKey='Resources'
            resource={PayloadJson='original',CreateWorkingCopy=function()return data end,
                ApplySupportPayload=function()end,RestorePayload=function()end}
            save={DomainGenerations={Resources=0},SavedDomainGenerations={Resources=0},
                MarkDomainDirty=function()end,SaveAtomicKeysAndWait=function()writes=writes+1;return true end}
            owner={GetComponent=function(_,name)if name=='script.PlayerResourceComponent'then return resource end;return save end}
            local r=_TutorialProgressSupportLogic:Persist(owner,'FLOW_MAIN','A',false,false,1)
            assert(r.ok and r.code=='ALREADY_SAVED' and writes==0 and data.dataVersion==7 and data.gold==12111)
            r=_TutorialProgressSupportLogic:Persist(owner,'FLOW_MAIN','A',false,false,2)
            assert(not r.ok and writes==0)
        ''')


if __name__=='__main__': unittest.main()
