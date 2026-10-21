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
            _UtilLogic.ElapsedSeconds=0
            function tick(dt)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+dt;waitOwner:Advance(dt);recovery:OnUpdate(dt)end
            function answer(op,id,ok,code)recovery:ObserveResult(op,{clientActionId=id,ok=ok,code=code,payloadJson='fixture'})end
            function proof(row,ok,code)recovery:OnObservedResult({Operation=row.operation,RequestId=row.id,QueryId=row.query,Known=true,Ok=ok,Code=code})end
        ''')

    def check(self,s):self.lua.execute(s)

    def test_duplicate_and_confirmed_progress_are_suppressed(self):
        self.check("progress('A');progress('A');assert(#sent==1);answer('TutorialPersist',sent[1].id,true);progress('A');assert(#sent==1)")

    def test_latest_unsent_progress_waits_for_exact_predecessor_proof(self):
        self.check("progress('A');progress('B');progress('C');tick(2);tick(2);tick(6);assert(#sent==1 and quiet>0);proof(proofs[1],true);assert(#sent==2 and sent[2].stepId=='C')")

    def test_timeout_never_replays_a_mutation(self):
        # Unanswered proofs are re-asked at most every 30 s; the mutation itself is never replayed.
        self.check("progress('A');for i=1,40 do tick(20)end;assert(#sent==1 and #proofs>1 and #proofs<=1+800//30 and #loads==0 and recovery:IsPending());assert(next(waitOwner.Entries)==nil)")

    def test_off_switch_still_unblocks_at_two_seconds_and_retires_at_ten(self):
        self.check("policy=false;recovery:StartGrant(1);tick(1.99);assert(quiet==0);tick(.01);assert(quiet==1);tick(8);assert(next(waitOwner.Entries)==nil);assert(#sent==1 and #proofs==0 and #loads==0)")

    def test_turning_reads_on_after_deadline_does_not_resubmit(self):
        self.check("policy=false;recovery:StartGrant(1);tick(20);policy=true;tick(1);tick(2);assert(#sent==1 and #proofs==1)")

    def test_transient_rejections_use_same_frozen_id_with_bounded_backoff(self):
        self.check("progress('A');local id=sent[1].id;for i=1,6 do answer('TutorialPersist',id,false,'LOAD_NOT_READY');tick(2*i)end;assert(#sent==6 and #rejected==1);for _,r in ipairs(sent)do assert(r.id==id and r.stepId=='A')end")

    def test_cold_server_feature_disabled_grant_is_resent_even_when_policy_is_off(self):
        # 2026-10-03: a fresh server rejects the first grant before its switches load; the tutorial must not vanish.
        self.check("policy=false;recovery:StartGrant(1);local id=sent[1].id;answer('TutorialGrant',id,false,'FEATURE_DISABLED');tick(2);assert(#sent==2 and sent[2].id==id and #rejected==0)")

    def test_known_failure_proof_is_final_not_a_stuck_read(self):
        self.check("progress('A');answer('TutorialPersist',sent[1].id,false,'SAVE_FAILED');tick(2);assert(#proofs==1);local p=proofs[1];recovery:OnObservedResult({Operation=p.operation,RequestId=sent[1].id,QueryId=p.query,Known=true,Ok=false,Code='SAVE_FAILED'});assert(not recovery:IsPending() and #rejected==1)")

    def test_not_started_proof_resends_under_a_new_identity_because_the_old_one_is_fenced(self):
        self.check("progress('A');tick(2);tick(2);local p=proofs[1];recovery:OnObservedResult({Operation=p.operation,RequestId=sent[1].id,QueryId=p.query,Known=true,Ok=false,Code='REQUEST_NOT_STARTED'});tick(2);assert(#sent==2 and sent[2].id~=sent[1].id and sent[2].stepId=='A' and #rejected==0)")

    def test_fenced_reply_reissues_once_then_fails_instead_of_looping(self):
        self.check("progress('A');answer('TutorialPersist',sent[1].id,false,'REQUEST_FENCED');tick(2);assert(#sent==2 and sent[2].id~=sent[1].id);answer('TutorialPersist',sent[2].id,false,'REQUEST_FENCED');tick(10);assert(#sent==2 and #rejected==1 and not recovery:IsPending())")

    def test_unknown_proof_is_asked_again_every_thirty_seconds_outside_the_read_budget(self):
        self.check("progress('A');answer('TutorialPersist',sent[1].id,false,'SAVE_FAILED');tick(2);assert(#proofs==1);local p=proofs[1];recovery:OnObservedResult({Operation=p.operation,RequestId=sent[1].id,QueryId=p.query,Known=false,Ok=false});for i=1,14 do tick(2)end;assert(#proofs==1);tick(2);assert(#proofs==2 and proofs[2].id==sent[1].id and #sent==1);for i=1,15 do tick(2)end;assert(#proofs==3 and #sent==1);policy=false;for i=1,30 do tick(2)end;assert(#proofs==3)")

    def test_final_progress_rejection_does_not_block_later_progress(self):
        self.check("progress('A');answer('TutorialPersist',sent[1].id,false,'TUTORIAL_STEP_INVALID');progress('B');tick(1);assert(#rejected==1 and #sent==2 and sent[2].stepId=='B')")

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

    def target_owner_fixture(self):
        self.h.load_class('TutorialFlowLogic',{'OnEndPlay'})
        self.check('''
            target=setmetatable({_T={},Ready=false,Completed=false,Skipped=false,LayoutElapsed=0,
                TargetRetryTimerId=0,TargetRetryAttempts=0,ReturnHomeTimerId=0,GrantRequestInFlight=false,
                TutorialRoot={Enable=true},TargetHandlers={},TargetEntities={}}, {__index=_TutorialFlowLogic})
            target.ClearAdvance=function()end;target.HideMoveFrames=function()end
            target.Hide=function(self)self.TutorialRoot.Enable=false;quiet=quiet+1 end
            target.ShowIfScreenMatches=function()targetShows=targetShows+1 end
            local serial=0;targetCallbacks={};targetShows=0;timerFailure='NONE';timerClears={};nativeAttempts=0
            _UtilLogic={NewGuid=function()serial=serial+1;return tostring(serial)end}
            _OnboardingPresentationGateLogic={HelpButtonSpotlight=false}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                if key=='TUTORIAL_TARGET_RETRY_SECONDS'then return .2 end;return 100 end}
            _TimerService={SetTimerRepeat=function(_,callback)
                if timerFailure=='REGISTER_THROW'then error('TARGET_TIMER_REGISTER')end
                table.insert(targetCallbacks,callback);return #targetCallbacks end,
                ClearTimer=function(_,id)table.insert(timerClears,id)
                    if timerFailure=='CLEAR_THROW'then error('TARGET_TIMER_CLEAR')end end}
            _DataStorageService=setmetatable({},{__index=function()nativeAttempts=nativeAttempts+1;error('NO_CLIENT_DB')end})
        ''')

    def test_actual_target_owner_off_hides_at_two_and_retires_at_ten_without_tutorial_write(self):
        self.target_owner_fixture()
        self.check('''
            policy=false;target:ScheduleTargetRetry();local original=target._T.targetWait.id
            waitOwner:Advance(1.99);assert(target.TutorialRoot.Enable)
            waitOwner:Advance(.01);assert(not target.TutorialRoot.Enable and quiet==1)
            waitOwner:Advance(8)
            assert(target._T.guidanceSuspended and target.TargetRetryTimerId==0 and target._T.targetWait==nil)
            assert(waitOwner.Entries[original]==nil and #sent==0 and #proofs==0 and #loads==0 and nativeAttempts==0)
            for _,callback in ipairs(targetCallbacks)do callback()end
            assert(targetShows==0 and not target.TutorialRoot.Enable)
        ''')

    def test_actual_target_timer_throw_and_clear_throw_cannot_extend_deadline_or_keep_native_owner(self):
        self.target_owner_fixture()
        self.check('''
            timerFailure='REGISTER_THROW'
            assert(pcall(function()target:ScheduleTargetRetry()end),'optional target timer exception must not abort caller')
            assert(target._T.targetRetryFrame~=nil and target.TargetRetryTimerId==0)
            waitOwner:Advance(2);assert(not target.TutorialRoot.Enable)
            waitOwner:Advance(8);assert(target._T.guidanceSuspended and target._T.targetWait==nil)
            target._T.guidanceSuspended=false;target.TutorialRoot.Enable=true;timerFailure='NONE'
            target:ScheduleTargetRetry();local second=target.TargetRetryTimerId
            assert(second>0);timerFailure='CLEAR_THROW'
            waitOwner:Advance(2);waitOwner:Advance(8)
            assert(not target.TutorialRoot.Enable and target.TargetRetryTimerId==0 and target._T.targetWait==nil)
            assert(#sent==0 and nativeAttempts==0)
        ''')

    def test_actual_target_replaced_and_endplay_callbacks_cannot_suspend_or_reopen_new_owner(self):
        self.target_owner_fixture()
        self.check('''
            target:ScheduleTargetRetry();local old=targetCallbacks[1]
            target:ClearTargetRetry();target:ScheduleTargetRetry()
            local current=target._T.targetWait;local currentTimer=target.TargetRetryTimerId
            target.TargetRetryAttempts=49;old()
            assert(target._T.targetWait==current and target.TargetRetryTimerId==currentTimer)
            assert(target.TargetRetryAttempts==49 and not target._T.guidanceSuspended and targetShows==0)
            target:OnEndPlay();for _,callback in ipairs(targetCallbacks)do callback()end
            assert(target.TargetRetryTimerId==0 and target._T.targetWait==nil and targetShows==0)
            assert(#sent==0 and #proofs==0 and #loads==0 and nativeAttempts==0)
        ''')

    def test_actual_target_hide_child_and_show_exceptions_cannot_preserve_modal_after_deadline(self):
        self.target_owner_fixture()
        source=(ROOT/'RootDesk/MyDesk/Tutorial/TutorialFlowLogic.mlua').read_text(encoding='utf-8-sig')
        body=next(body for name,_,body in method_bodies(source) if name=='Hide')
        self.lua.globals().actualTargetHide=self.lua.eval(
            'function(self)\n'+lower_continue(lower_compound_assignments(body))+'\nend')
        self.check('''
            target.Hide=actualTargetHide
            target.HideMoveFrames=function()error('TARGET_CHILD_HIDE')end
            target.ShowIfScreenMatches=function()error('TARGET_SHOW_CONSUMER')end
            target:ScheduleTargetRetry();local original=target._T.targetWait
            assert(not pcall(targetCallbacks[1]))
            waitOwner:Advance(2)
            assert(not target.TutorialRoot.Enable and original.owner.nonblocking)
            waitOwner:Advance(8)
            assert(target._T.guidanceSuspended and target._T.targetWait==nil and not original.owner.active)
            assert(target.TargetRetryTimerId==0 and not target.TutorialRoot.Enable)
            assert(pcall(targetCallbacks[1]) and #sent==0 and nativeAttempts==0)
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

    def request_facade_fixture(self):
        self.check('''
            requestView=setmetatable({_T={},GrantGeneration=1,Completed=false,Skipped=false,ReturnHomeTimerId=0,
                TargetRetryTimerId=0,TargetRetryAttempts=0,TutorialRoot={Enable=true},
                StepsByFlow={FLOW_MAIN={{stepId='A'}}},StepIndexById={['FLOW_MAIN:A']=1}},
                {__index=_TutorialFlowLogic})
            requestView.Hide=function(self)self.TutorialRoot.Enable=false end
            requestView.ClearAdvance=function()end;requestView.HideMoveFrames=function()end
            _UIScreenStateLogic={AccountMaintenanceBlocked=false}
            _OnboardingPresentationGateLogic={HelpButtonSpotlight=false}
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            _TimerService={ClearTimer=function()error('NO_REQUEST_TIMER')end}
            nativeAttempts=0
            _DataStorageService=setmetatable({},{__index=function()nativeAttempts=nativeAttempts+1;error('NO_CLIENT_DB')end})
            requestView:InstallRequestPorts()
        ''')

    def test_actual_grant_and_progress_transport_throw_off_deadlines_never_replay_or_keep_overlay(self):
        for operation in ('TutorialGrant','TutorialPersist'):
            with self.subTest(operation=operation):
                self.setUp()
                self.request_facade_fixture()
                self.lua.globals().operation=operation
                self.check('''
                    policy=false
                    local grant=_GameRequestBridgeTutorialLogic.RequestGrantStarterBundle
                    local persist=_GameRequestBridgeTutorialLogic.RequestPersist
                    _GameRequestBridgeTutorialLogic.RequestGrantStarterBundle=function(...)grant(...);error('GRANT_TRANSPORT')end
                    _GameRequestBridgeTutorialLogic.RequestPersist=function(...)persist(...);error('PERSIST_TRANSPORT')end
                    assert(not pcall(function()
                        if operation=='TutorialGrant'then requestView:RequestStarterGrant()else progress('A')end
                    end))
                    local entry=recovery.Entries[operation];local original=entry.id
                    assert(#sent==1 and sent[1].id==original)
                    tick(1.99);assert(requestView.TutorialRoot.Enable)
                    tick(.01);assert(not requestView.TutorialRoot.Enable and requestView._T.requestGuidanceDeferred)
                    tick(8);assert(waitOwner.Entries[original]==nil and entry.expired and not entry.finished)
                    tick(100);assert(#sent==1 and #proofs==0 and #loads==0 and nativeAttempts==0)
                    recovery:OnEndPlay()
                    assert(not recovery:ObserveResult(operation,{clientActionId=original,ok=true,payloadJson='late'}))
                    assert(next(waitOwner.PendingReads)==nil and #sent==1)
                ''')

    def test_actual_grant_decoder_throw_keeps_original_pending_and_facade_hides_without_claiming_success(self):
        self.request_facade_fixture()
        self.check('''
            requestView:RequestStarterGrant();local entry=recovery.Entries.TutorialGrant;local original=entry.id
            _UIPresentationEventBusLogic.DecodeObject=function()error('GRANT_PAYLOAD_DECODE')end
            assert(not pcall(function()answer('TutorialGrant',original,true)end))
            tick(2);assert(not requestView.TutorialRoot.Enable and entry.quiet and not entry.confirmed)
            tick(2);tick(6)
            assert(#sent==1 and #proofs==1 and #loads==0 and waitOwner.Entries[original]==nil)
            assert(not entry.finished and nativeAttempts==0)
        ''')

    def test_actual_confirmed_grant_display_throw_retires_overlay_without_reapplying_or_resending(self):
        self.request_facade_fixture()
        self.check('''
            requestView.ShowIfScreenMatches=function()error('CONFIRMED_GRANT_DISPLAY')end
            requestView:RequestStarterGrant();local original=sent[1].id
            decoded={tutorialState={flowId='FLOW_MAIN',stepId='A',grantGeneration=1,rewardGranted=true}}
            pcall(function()answer('TutorialGrant',original,true)end)
            assert(recovery.Entries.TutorialGrant.finished and recovery.Entries.TutorialGrant.confirmed)
            assert(requestView.StarterReady and requestView.GrantGeneration==1)
            assert(not requestView.TutorialRoot.Enable,'confirmed display failure must release its overlay')
            for i=1,5 do tick(10)end
            answer('TutorialGrant',original,true)
            assert(#sent==1 and #proofs==0 and #loads==0 and nativeAttempts==0)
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
