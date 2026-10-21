"""Real live-run request owners and pure RAM observation; no timeout mutation replay."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'.builder-work/ui-review-deps'))
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class LiveAutoRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        for name in ('UIRequestWaitLogic','AutoRequestRecoveryLogic','LiveAutoRequestRecoveryLogic','ExplorationResultCodecLogic'):
            cls.h.load_class(name)
        cls.h.load_class('LiveAutoExplorationApplicationLogic',{'Observe','CompletedResponse'})
        cls.h.load_class('LiveAutoExplorationUILogic',{'RecoveryState','TrackLiveRequest','RecoveryPorts','ReleaseLiveWait',
            'Send','RequestTakeover','RequestExit','SendExit','ResetSession','Configure','GetContext','Install'})

    def setUp(self):
        self.lua.execute('''
            function log()end;function log_warning()end;function isvalid(v)return v~=nil end
            _UtilLogic.ElapsedSeconds=0
            helper=_LiveAutoRequestRecoveryLogic;helper:OnEndPlay();waits=_UIRequestWaitLogic;waits:OnEndPlay();policy=true
            waits:RegisterPolicyPort({enabled=function()return policy end})
            view=_LiveAutoExplorationUILogic;view._T={};view.JobId='job';view.SquadId='squad';view.StepPaused=false
            view.DeferredNodeResult=nil;view.TakeoverRequested=false
            view.CloseNodePresentation=function()end;view.RestoreAutomaticChoiceMarks=function()end;view.StopGatheringMotion=function()end
            view.RenderControls=function()closeEnabled=view.StepPaused end
            local phase='IDLE';local id='';local deadline=0;local ticket='ticket'
            c={ScreenRoot={Enable=true},StatusText={Text=''},GetSessionActive=function()return active end,
                GetRequestPhase=function()return phase end,SetRequestPhase=function(v)phase=v end,
                GetPendingRequestId=function()return id end,SetPendingRequestId=function(v)id=v end,
                GetRequestDeadline=function()return deadline end,SetRequestDeadline=function(v)deadline=v end,
                GetRun=function()return {runId=view.JobId,version=4}end,GetBridge=function()return {}end,
                GetLoadingTicket=function()return ticket end,SetLoadingTicket=function(v)ticket=v end}
            view.InstalledContexts={default=c};active=true;closeEnabled=false
            sent={};reads={};proofs={};applied={};cancelled=0
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON'}
            _IllustratedLoadingLogic={Mode='MANUAL',Ticket='ticket',Cancel=function(self)self.Mode=''end}
            _SupplyBlackoutOverlayLogic={CancelEscapeWait=function()end,CancelPredictedBlackout=function()end}
            _SupportDiagnosticLogic={BeginRequest=function(_,op,id)return id end}
            _GameRequestBridgeExplorationLogic={
                RequestManualCommand=function(_,b,job,cmd,arg,version,id)table.insert(sent,{job=job,cmd=cmd,id=id})end,
                RequestCancelAutoExploration=function(_,b,squad,job,id)table.insert(sent,{job=job,cmd='CANCEL',id=id})end,
                RequestObserveLiveAuto=function(_,b,squad,job,id)table.insert(reads,{job=job,id=id})end}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)table.insert(proofs,{operation=op,id=id,query=q})end}
            decoded={run={runId='job'},liveAuto=true}
            _UIPresentationEventBusLogic={DecodeObject=function()return decoded end}
            view.ApplyLiveResult=function(_,key,cmd,result)table.insert(applied,result)end
            view.HandleExitResult=function()cancelled=cancelled+1 end
            function tick(dt)waits:Advance(dt);helper:OnUpdate(dt)end
            function state()return view:RecoveryState()end
            function consume(op,id,ok,code)return helper:Consume(state(),op,{clientActionId=id,ok=ok,code=code,payloadJson='payload'},view:RecoveryPorts())end
            function proof(row,ok)helper:Observed(state(),{queryId=row.query,operation=row.operation,requestId=row.id,known=true,ok=ok},view:RecoveryPorts())end
        ''')

    def check(self,code):self.lua.execute(code)

    def test_fast_step_keeps_original_presentation_and_adds_no_reads(self):
        self.check("view:Send('default','AUTO_STEP','');assert(#sent==1);assert(not consume('ManualCommand',sent[1].id,true));tick(30);assert(#proofs==0 and #reads==0 and next(state().jobs)==nil)")

    def test_two_second_release_and_ten_second_cleanup_work_with_flag_off(self):
        self.check("policy=false;view:Send('default','AUTO_TAKEOVER','');tick(1.99);assert(not closeEnabled);tick(.01);assert(closeEnabled and view.StepPaused and c.GetRequestPhase()=='RECOVERING' and _IllustratedLoadingLogic.Mode=='');tick(8);assert(next(waits.Entries)==nil and state().jobs.job~=nil and #reads==0)")

    def test_timed_out_step_is_never_resubmitted_by_takeover_or_exit(self):
        self.check("view:Send('default','AUTO_STEP','');tick(2);for i=1,20 do view:RequestTakeover('default');view:RequestExit('default');view:Send('default','AUTO_STEP','');tick(20)end;assert(#sent==1 and #proofs==1 and #reads==0)")

    def test_exact_step_metadata_then_ram_observation_resumes_current_run(self):
        self.check("view:Send('default','AUTO_STEP','');tick(2);tick(2);proof(proofs[1],true);tick(2);assert(#reads==1);assert(consume('LiveAutoState',reads[1].id,true));assert(#applied==1 and next(state().jobs)==nil and not view.StepPaused and c.GetRequestPhase()=='IDLE' and #sent==1)")

    def test_unknown_cancel_does_not_resume_or_infer_success_from_missing_job(self):
        self.check("view:RequestExit('default');local id=sent[1].id;assert(consume('CancelAuto',id,false,'SAVE_FAILED'));tick(2);local p=proofs[1];helper:Observed(state(),{queryId=p.query,requestId=p.id,operation=p.operation,known=false},view:RecoveryPorts());tick(30);assert(cancelled==0 and #reads==0 and state().jobs.job~=nil and #sent==1)")

    def test_confirmed_cancel_uses_exact_proof_without_read_or_second_cancel(self):
        self.check("view:RequestExit('default');tick(2);tick(2);proof(proofs[1],true);tick(30);assert(cancelled==1 and #sent==1 and #reads==0 and next(state().jobs)==nil)")

    def test_closed_run_late_reply_never_reopens_or_applies(self):
        self.check("view:Send('default','AUTO_STEP','');local id=sent[1].id;view:ResetSession();active=false;assert(consume('ManualCommand',id,true));tick(30);assert(#applied==0 and #reads==0 and state().jobs.job.confirmed)")

    def test_reopen_same_job_keeps_original_identity_and_shared_budget(self):
        self.check("view:Send('default','AUTO_STEP','');local id=sent[1].id;tick(2);tick(2);view:Configure({liveAutoJobId='job',squadId='squad'});c.SetRequestPhase('IDLE');view:Send('default','AUTO_LOAD','');assert(#sent==1 and state().jobs.job.id==id);proof(proofs[1],true);tick(2);assert(#reads==1);tick(50);assert(#reads==1 and #proofs==1)")

    def test_other_job_snapshot_cannot_release_original_mutation(self):
        self.check("view:Send('default','AUTO_STEP','');tick(2);tick(2);proof(proofs[1],true);tick(2);decoded={run={runId='other'}};consume('LiveAutoState',reads[1].id,true);assert(state().jobs.job~=nil and #applied==0);tick(100);assert(#reads==1)")

    def test_failed_view_after_known_outcome_releases_job_on_next_command(self):
        # A wrong/failed snapshot keeps the job only for this visit; the next command must not be blocked for the session.
        self.check("view:Send('default','AUTO_STEP','');tick(2);tick(2);proof(proofs[1],true);tick(2);decoded={run={runId='other'}};consume('LiveAutoState',reads[1].id,true);assert(state().jobs.job~=nil);view:Configure({liveAutoJobId='job',squadId='squad'});c.SetRequestPhase('IDLE');view:Send('default','AUTO_LOAD','');assert(#sent==2 and sent[2].id~=sent[1].id and state().jobs.job.id==sent[2].id)")

    def test_known_failure_proof_leads_to_a_view_and_then_releases_the_job(self):
        self.check("view:Send('default','AUTO_STEP','');tick(2);tick(2);proof(proofs[1],false);tick(2);assert(#reads==1 and state().jobs.job.rejected);assert(consume('LiveAutoState',reads[1].id,true));assert(next(state().jobs)==nil and #applied==1)")

    def test_snapshot_for_closed_visit_frees_read_and_unanswered_proof_is_requeried_after_thirty_seconds(self):
        self.check("view:Send('default','AUTO_STEP','');tick(2);tick(2);assert(#proofs==1);_UtilLogic.ElapsedSeconds=29;view:Configure({liveAutoJobId='job',squadId='squad'});c.SetRequestPhase('IDLE');view:Send('default','AUTO_LOAD','');tick(2);assert(#proofs==1);_UtilLogic.ElapsedSeconds=31;view:Configure({liveAutoJobId='job',squadId='squad'});c.SetRequestPhase('IDLE');view:Send('default','AUTO_LOAD','');tick(2);assert(#proofs==2 and proofs[2].id==sent[1].id and #sent==1)")

    def test_unknown_proofs_keep_being_asked_after_the_read_budget_is_spent(self):
        # Unknown answers used to spend the two-read budget and keep the job guarded for the session.
        self.check('''
            view:Send('default','AUTO_STEP','');local id=sent[1].id;tick(2);tick(2);assert(#proofs==1)
            local function later(s)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+s;tick(s)end
            helper:Observed(state(),{queryId=proofs[1].query,operation=proofs[1].operation,requestId=id,known=false},view:RecoveryPorts())
            later(29);assert(#proofs==1);later(1);assert(#proofs==2 and proofs[2].id==id)
            state().jobs.job.observer.waitReads=2
            later(30);assert(#proofs==3 and #sent==1)
            policy=false;later(60);assert(#proofs==3);policy=true
            proof(proofs[3],false);assert(state().jobs.job.rejected)
        ''')

    def test_fenced_reply_is_a_final_not_executed_answer(self):
        self.check("view:Send('default','AUTO_STEP','');tick(2);assert(consume('ManualCommand',sent[1].id,false,'REQUEST_FENCED'));assert(state().jobs.job.rejected and #proofs==0 and #sent==1)")

    def test_missing_initial_load_response_uses_pure_observation_once(self):
        self.check("view:Send('default','AUTO_LOAD','');tick(2);tick(2);assert(#proofs==0 and #reads==1);for i=1,20 do tick(20)end;assert(#sent==1 and #reads==1 and next(waits.Entries)==nil)")

    def test_flag_on_resumes_existing_observation_without_resetting_it(self):
        self.check("policy=false;view:Send('default','AUTO_STEP','');tick(10);assert(#proofs==0);policy=true;tick(0);tick(2);assert(#proofs==1);policy=false;proof(proofs[1],true);tick(10);assert(#reads==0);policy=true;tick(0);tick(2);assert(#reads==1 and #sent==1)")

    def test_wrong_rpc_or_id_cannot_confirm_takeover(self):
        self.check("view:Send('default','AUTO_TAKEOVER','');local id=sent[1].id;helper:AccountProof(state(),id,'RequestClaimAutoExploration',view:RecoveryPorts());helper:AccountProof(state(),'wrong','RequestManualCommand',view:RecoveryPorts());assert(not state().jobs.job.confirmed);helper:AccountProof(state(),id,'RequestManualCommand',view:RecoveryPorts());assert(state().jobs.job.confirmed)")

    def test_account_proof_replaces_queued_metadata_with_snapshot_without_budget_reset(self):
        self.check("view:Send('default','AUTO_STEP','');local id=sent[1].id;tick(2);helper:AccountProof(state(),id,'RequestManualCommand',view:RecoveryPorts());tick(2);assert(#proofs==0 and #reads==1 and state().jobs.job.observer.waitReads==1)")

    def test_late_negative_metadata_cannot_reverse_durable_proof(self):
        self.check("view:Send('default','AUTO_STEP','');local id=sent[1].id;tick(2);tick(2);helper:AccountProof(state(),id,'RequestManualCommand',view:RecoveryPorts());proof(proofs[1],false);tick(2);assert(state().jobs.job.confirmed and not state().jobs.job.rejected and #reads==1)")

    def test_missing_ram_is_failure_not_empty_or_new_account(self):
        self.check('''
            local job={jobId='job',liveAuto=true,state='RUNNING',version=9}
            local pending={GetData=function()return {}end,GetAutoJobFromData=function()return job end,BuildSupportHandle=function()return {}end}
            local owner={GetComponent=function(_,name)if name=='script.PendingJobComponent'then return pending end;return {}end}
            _PendingJobSupportLogic={SupportIsEphemeralAutoHeader=function()return true end,SupportGetEphemeralAutoRuntime=function()return nil end}
            local r=_LiveAutoExplorationApplicationLogic:Observe(owner,'squad','job')
            assert(not r.ok and r.code=='EPHEMERAL_RUN_NOT_AVAILABLE')
        ''')

    def test_actual_observe_projects_detached_ram_without_mutation_or_storage(self):
        self.check('''
            local job={jobId='job',liveAuto=true,state='RUNNING',version=9}
            local session={run={marker=7}}
            local pending={GetData=function()return {}end,GetAutoJobFromData=function()return job end,BuildSupportHandle=function()return {}end,
                CreateWorkingCopy=function()error('not a mutation')end}
            local owner={GetComponent=function(_,name)if name=='script.PendingJobComponent'then return pending end;return {}end}
            _PendingJobSupportLogic={SupportIsEphemeralAutoHeader=function()return true end,SupportGetEphemeralAutoRuntime=function()return {job=job,session=session}end}
            _DataStorageService={GetUserDataStorage=function()error('native storage forbidden')end}
            _PersistenceUnitOfWorkLogic={Begin=function()error('write forbidden')end}
            local app=_LiveAutoExplorationApplicationLogic
            app.MaterializeDeferredCargo=function()error('migration forbidden')end
            app.AdvanceRuntimeStep=function()error('simulation forbidden')end
            app.Response=function(_,o,j,s)assert(o==owner and j~=job and s~=session and s.run~=session.run);s.run.marker=99;j.version=20;return {ok=true}end
            local r=app:Observe(owner,'squad','job');assert(r.ok and job.version==9 and session.run.marker==7)
        ''')

if __name__=='__main__':unittest.main()
