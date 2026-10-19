"""Authored tutorial queue and idempotent progress; grants are never replayed here."""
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
        cls.h.load_class('TutorialFlowLogic',{'Persist','PumpPersist','ClearPersistQueue','CompletePersist',
            'RequestStarterGrant','RequestStarterGrantRecovery','SuspendGuidance','IsTransientOnboardingFailure',
            'OnTutorialRequestResult','OnUpdate','ApplySnapshot','ScheduleTargetRetry'})
        cls.h.load_class('TutorialProgressSupportLogic')
        source=(ROOT/'RootDesk/MyDesk/Tutorial/TutorialFlowLogic.mlua').read_text(encoding='utf-8-sig')
        source=source.replace('handler OnTutorialRequestResult(', 'method void OnTutorialRequestResult(', 1)
        body=next(body for name,_,body in method_bodies(source) if name=='OnTutorialRequestResult')
        cls.lua.globals()._TutorialFlowLogic.OnTutorialRequestResult=cls.lua.eval(
            'function(self,event)\n'+lower_continue(lower_compound_assignments(body))+'\nend')

    def setUp(self):
        self.lua.execute('''
            function log()end;function log_warning()end
            function isvalid(v)return v~=nil end
            sent={}; view=_TutorialFlowLogic;view._T={requestTimeoutSeconds=10}
            view.ActiveFlowId='FLOW_MAIN';view.ActiveStepId='A';view.GrantGeneration=1
            view.Completed=false;view.Skipped=false;view:ClearPersistQueue()
            _UIScreenStateLogic={AccountMaintenanceBlocked=false}
            bridge={InvalidateSnapshotCache=function()end}
            _UserService={LocalPlayer={GetComponent=function()return bridge end}}
            _GameRequestBridgeTutorialLogic={RequestPersist=function(_,b,flow,step,completed,skipped,generation,id)
                table.insert(sent,{flow=flow,step=step,generation=generation,id=id})end}
            grants,reads,hidden,shown=0,0,0,0
            view.Ready=false;view.GrantRequestInFlight=false;view.GrantRequestElapsed=0
            view.LatestGrantRequestId='';view.LatestGrantRecoveryRequestId='';view.StarterReady=false
            view.TargetRetryTimerId=0;view.TargetRetryAttempts=0
            view.ReturnHomeTimerId=0;clearedTimer=nil
            view.Hide=function()hidden=hidden+1 end
            view.ClearAdvance=function()end
            view.ClearTargetRetry=function(self)self.TargetRetryTimerId=0;targetTimer=nil end
            view.ShowIfScreenMatches=function()shown=shown+1 end
            view.StepsByFlow={FLOW_MAIN={{stepId='A'}}};view.StepIndexById={['FLOW_MAIN:A']=1}
            _OnboardingPresentationGateLogic={HelpButtonSpotlight=false}
            _GameRequestBridgeTutorialLogic.RequestGrantStarterBundle=function()grants=grants+1 end
            bridge.RequestLoadCached=function()reads=reads+1 end
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                return ({TUTORIAL_TARGET_RETRY_SECONDS=0.2,TUTORIAL_TARGET_TIMEOUT_SECONDS=10,
                    TUTORIAL_GRANT_RETRY_SECONDS=2})[key] or 15 end}
            _TimerService={SetTimerRepeat=function(_,fn)targetTimer=fn;return 17 end,
                ClearTimer=function(_,id)clearedTimer=id end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function()return reply end,
                DecodeObject=function()return decodedReply end}
        ''')

    def check(self,s): self.lua.execute(s)

    def test_duplicate_inflight_and_confirmed_are_suppressed(self):
        self.check("view:Persist();view:Persist();assert(#sent==1);view:CompletePersist(true);view:Persist();assert(#sent==1)")

    def test_latest_unsent_step_is_not_lost(self):
        self.check("view:Persist();view.ActiveStepId='B';view:Persist();view.ActiveStepId='C';view:Persist();assert(#sent==1);view:CompletePersist(true);view:PumpPersist(0);assert(#sent==2 and sent[2].step=='C')")

    def test_timeout_retries_only_three_times(self):
        self.check("view:Persist();for i=1,12 do view:PumpPersist(12)end;assert(#sent==3 and view.LatestPersistRequestId=='')")

    def test_new_generation_never_resends_old_progress(self):
        self.check("view:Persist();view.GrantGeneration=2;view:PumpPersist(12);assert(#sent==1);view:ClearPersistQueue();view:Persist();assert(#sent==2 and sent[2].generation==2)")

    def test_maintenance_barrier_prevents_retry_flood(self):
        self.check("view:Persist();_UIScreenStateLogic.AccountMaintenanceBlocked=true;for i=1,30 do view:PumpPersist(20)end;assert(#sent==1)")

    def test_client_end_session_retires_pending(self):
        self.check("view:Persist();view.ActiveStepId='B';view:Persist();view:ClearPersistQueue();view:PumpPersist(30);assert(#sent==1)")

    def test_permanent_onboarding_rejection_suspends_only_guidance_without_recording_completion(self):
        for code in ('FEATURE_DISABLED', 'TUTORIAL_GRANT_STALE', 'DOMAIN_MISSING', 'SAVE_FAILED'):
            with self.subTest(code=code):
                self.setUp()
                self.lua.globals().failure_code = code
                self.check('''
                    view:RequestStarterGrant()
                    view.ReturnHomeTimerId=44
                    reply={ok=false,code=failure_code,clientActionId=view.LatestGrantRequestId}
                    view:OnTutorialRequestResult({Topic='REQUEST_RESULT',Action='TutorialGrant',PayloadJson='{}'})
                    for i=1,20 do view:OnUpdate(100);view:RequestStarterGrant()end
                    assert(grants==1 and reads==0 and #sent==0 and hidden>0)
                    assert(view._T.guidanceSuspended and not view.Completed and not view.Skipped)
                    assert(not _UIScreenStateLogic.AccountMaintenanceBlocked)
                    assert(clearedTimer==44 and view.ReturnHomeTimerId==0)
                ''')

    def test_transient_ack_retries_are_bounded_and_new_generation_can_recover(self):
        self.check('''
            view:RequestStarterGrant()
            for i=1,8 do
                reply={ok=false,code='LOAD_NOT_READY',clientActionId=view.LatestGrantRequestId}
                view:OnTutorialRequestResult({Topic='REQUEST_RESULT',Action='TutorialGrant',PayloadJson='{}'})
                view:OnUpdate(3)
            end
            assert(grants==3 and reads==0 and view._T.guidanceSuspended and #sent==0)
            view:ApplySnapshot({flowId='FLOW_MAIN',stepId='A',grantGeneration=2,rewardGranted=false})
            assert(grants==4 and view.GrantGeneration==2 and not view._T.guidanceSuspended)
        ''')

    def test_missing_ack_and_load_replies_cannot_loop_forever(self):
        self.check('''
            view:RequestStarterGrant()
            for i=1,20 do view:OnUpdate(11)end
            assert(grants==1 and reads==3 and view._T.guidanceSuspended)
            assert(view.LatestGrantRequestId=='' and view.LatestGrantRecoveryRequestId=='')
            assert(not view.Completed and not view.Skipped and #sent==0)
            view:ApplySnapshot({flowId='FLOW_MAIN',stepId='A',grantGeneration=1,rewardGranted=true})
            assert(not view._T.guidanceSuspended and shown==1 and grants==1 and reads==3)
        ''')

    def test_ui_target_timeout_stops_timer_without_advancing_or_persisting(self):
        self.check('''
            view:ScheduleTargetRetry()
            for i=1,100 do if targetTimer~=nil then targetTimer()end end
            assert(targetTimer==nil and view.TargetRetryTimerId==0 and view._T.guidanceSuspended)
            assert(shown==49 and #sent==0 and grants==0 and reads==0 and view.ActiveStepId=='A')
            view:ScheduleTargetRetry();assert(targetTimer==nil)
        ''')

    def test_progress_validation_rejection_is_not_retried(self):
        self.check('''
            view:Persist()
            reply={ok=false,code='TUTORIAL_STEP_INVALID',clientActionId=view.LatestPersistRequestId}
            view:OnTutorialRequestResult({Topic='REQUEST_RESULT',Action='TutorialPersist',PayloadJson='{}'})
            for i=1,20 do view:OnUpdate(20);view:PumpPersist(20)end
            assert(#sent==1 and view._T.guidanceSuspended and not view.Completed and not view.Skipped)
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
