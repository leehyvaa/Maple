"""Real auto intent/read owners: missing responses never authorize another dispatch or claim."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'.builder-work/ui-review-deps'))
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class AutoRequestRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua
        cls.h.load_class('UIRequestWaitLogic')
        cls.h.load_class('AutoRequestRecoveryLogic')
        cls.h.load_class('FacilityJobApplicationLogic', {'ObserveAutoExploration'})
        cls.h.load_class('AutoExplorationUILogic',{'TrackAutoRequest','RecoveryPorts','ReleaseAutoWait','FinishAutoRecovery','Refresh','RequestAutomaticRecovery','OnUpdate','ResetSession','Close','OwnsFinalSettlement','IsPresentationActive','IsLeagueStageScreen'})

    def setUp(self):
        self.lua.execute('''
            function log()end;function log_warning()end;function isvalid(v)return v~=nil end
            helper=_AutoRequestRecoveryLogic;waits=_UIRequestWaitLogic;waits:OnEndPlay();policy=true
            waits:RegisterPolicyPort({enabled=function()return policy end})
            view=_AutoExplorationUILogic;view._T={autoVisit=1,autoRequests={},autoResilience={}}
            view.SelectedSquadId='squad-1';view.SelectedDungeonId='dungeon';view.LoadingTicket='ticket'
            view.ScreenRoot={Enable=true};view.CloseButton={Enable=false};view.DispatchButton={Enable=false}
            view.DirectiveText={Text=''};view.WaitingText={Text=''}
            view.StartRequestInFlight=true;view.AutoAckInFlight=false;view.SettlementHandoffInFlight=false;view.ReturnHomeAfterAutoAck=false
            view.Job={jobId='job-1',state='SETTLEMENT'}
            routes={};proofs={};reads={};decoded={job={jobId='job-1',state='SETTLEMENT'}}
            _UITransitionLogic={Generation=4}
            _UIScreenStateLogic={CurrentScreen='AUTO',Navigate=function(self,action)table.insert(routes,action);self.CurrentScreen=action end}
            _IllustratedLoadingLogic={Mode='AUTO',Ticket='ticket',Cancel=function(self)self.Mode=''end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _UIPresentationEventBusLogic={DecodeObject=function()return decoded end}
            bridge={};view.GetBridge=function()return bridge end;view.ClearTimer=function()end
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)table.insert(proofs,{operation=op,id=id,query=q})end}
            _GameRequestBridgeExplorationLogic={RequestGetAutoExploration=function(_,b,s,id)table.insert(reads,{squadId=s,id=id,normal=true})end,RequestObserveAutoExploration=function(_,b,s,id)table.insert(reads,{squadId=s,id=id,pure=true})end}
            ackRetries={};_GameRequestBridgeExplorationLogic.RequestAcknowledgeAutoExploration=function(_,b,s,j,id)table.insert(ackRetries,{squad=s,job=j,id=id})end
            function tick(dt)waits:Advance(dt);view:OnUpdate(dt)end
            function state()return view._T.autoResilience end
            function consume(op,id,ok,code)return helper:Consume(state(),op,{clientActionId=id,ok=ok,code=code,payloadJson='fixture'},view:RecoveryPorts())end
            function proof(row,ok)helper:Observed(state(),row.query,row.operation,row.id,true,ok,"",view:RecoveryPorts())end
        ''')

    def check(self,code):self.lua.execute(code)

    def test_timely_result_retains_original_presenter_without_extra_read(self):
        self.check("assert(view:TrackAutoRequest('StartAuto','start',''));assert(not consume('StartAuto','start',true));tick(20);assert(#proofs==0 and #reads==0 and state().intent==nil)")

    def test_off_switch_does_not_extend_the_visual_deadline(self):
        self.check("policy=false;view:TrackAutoRequest('StartAuto','start','');tick(1.99);assert(not view.CloseButton.Enable);tick(.01);assert(view.CloseButton.Enable and not view.StartRequestInFlight and _IllustratedLoadingLogic.Mode=='');tick(8);assert(next(waits.Entries)==nil and state().intent.requestId=='start' and #proofs==0)")

    def test_start_timeout_never_allows_a_second_mutation(self):
        self.check("view:TrackAutoRequest('StartAuto','start','');for i=1,20 do tick(20);assert(not view:TrackAutoRequest('StartAuto','new',''))end;assert(#proofs==1 and #reads==0 and state().intent.requestId=='start')")

    def test_unknown_account_write_requires_exact_proof_before_reading(self):
        self.check("view:TrackAutoRequest('ClaimAuto','claim','job-1');assert(consume('ClaimAuto','claim',false,'SAVE_FAILED'));tick(2);assert(#proofs==1 and #reads==0);proof(proofs[1],true);tick(2);assert(#reads==1)")

    def test_confirmed_claim_uses_matching_job_before_releasing(self):
        self.check("view:TrackAutoRequest('ClaimAuto','claim','job-1');tick(2);tick(2);proof(proofs[1],true);tick(2);decoded={job={jobId='other',state='SETTLEMENT'}};assert(consume('GetAuto',reads[1].id,true) and state().intent~=nil);decoded={job={jobId='job-1',state='SETTLEMENT'}};assert(not consume('GetAuto',reads[1].id,true) and state().intent==nil)")

    def test_missing_read_replies_have_one_shared_two_read_budget(self):
        self.check("view:Refresh();for i=1,20 do tick(20)end;assert(#reads==3 and #proofs==0 and next(waits.Entries)==nil,'initial read plus at most two recovery reads')")

    def test_close_after_unknown_start_never_requests_speculative_entry_refund(self):
        self.check("view._T.leagueEntryActionId='entry';view.Job=nil;view:TrackAutoRequest('StartAuto','start','');tick(2);view:Close();assert(routes[1]=='OPEN_DUNGEON_EXPEDITION' and state().intent.requestId=='start');tick(2);assert(#proofs==1)")

    def test_receipt_ack_releases_screen_at_two_seconds_and_confirms_in_background(self):
        self.check("view.ScreenRoot.Enable=false;_UIScreenStateLogic.CurrentScreen='REWARD_SUMMARY';view._T.finalSettlementJobId='job-1';view._T.finalSettlementGeneration=4;view.ReturnHomeAfterAutoAck=true;view:TrackAutoRequest('AcknowledgeAuto','ack','job-1');tick(2);assert(routes[1]=='OPEN_PRODUCT_HOME' and state().intent~=nil);tick(2);assert(#proofs==1);proof(proofs[1],true);assert(state().intent==nil and #routes==1 and #reads==0)")

    def test_reset_retains_original_intent_and_does_not_replay(self):
        self.check("view:TrackAutoRequest('ClaimAuto','claim','job-1');tick(2);tick(2);local old=state().intent;view:ResetSession();assert(state().intent==old and view._T.autoRecovery==old);view:Refresh();assert(#reads==0);proof(proofs[1],true);tick(2);assert(#reads==1 and state().intent==old)")

    def test_wrong_proof_rpc_and_request_do_not_clear_guard(self):
        self.check("view:TrackAutoRequest('AcknowledgeAuto','ack','job-1');helper:AccountProof(state(),'wrong','RequestAcknowledgeAutoExploration',view:RecoveryPorts());helper:AccountProof(state(),'ack','RequestClaimAutoExploration',view:RecoveryPorts());assert(state().intent~=nil);helper:AccountProof(state(),'ack','RequestAcknowledgeAutoExploration',view:RecoveryPorts());assert(state().intent==nil)")

    def test_unknown_metadata_does_not_turn_empty_job_into_success(self):
        self.check("view:TrackAutoRequest('CancelAuto','cancel','job-1');tick(2);tick(2);local p=proofs[1];helper:Observed(state(),p.query,p.operation,p.id,false,false,'',view:RecoveryPorts());decoded={job={state='NONE'}};view:Refresh();assert(#reads==0 and state().intent~=nil)")

    def test_valid_original_reply_after_close_does_not_navigate_again(self):
        self.check("view:TrackAutoRequest('CancelAuto','cancel','job-1');tick(2);view:Close();local n=#routes;assert(consume('CancelAuto','cancel',true));assert(state().intent==nil and #routes==n)")

    def test_explicit_ack_admission_rejection_has_two_original_id_retries_after_receipt_exit(self):
        self.check("view.ScreenRoot.Enable=false;_UIScreenStateLogic.CurrentScreen='REWARD_SUMMARY';view._T.finalSettlementJobId='job-1';view._T.finalSettlementGeneration=4;view:TrackAutoRequest('AcknowledgeAuto','ack','job-1');for i=1,3 do assert(consume('AcknowledgeAuto','ack',false,'ACCOUNT_BUSY'));tick(2)end;assert(#ackRetries==2 and #routes==1 and state().intent==nil);for _,r in ipairs(ackRetries)do assert(r.id=='ack' and r.job=='job-1' and r.squad=='squad-1')end")

    def test_ack_write_uncertainty_does_not_allow_ack_retries(self):
        self.check("view:TrackAutoRequest('AcknowledgeAuto','ack','job-1');consume('AcknowledgeAuto','ack',false,'SAVE_FAILED');for i=1,20 do tick(20)end;assert(#ackRetries==0 and state().intent~=nil and #proofs==1)")

    def test_malformed_read_is_not_retried_as_an_infrastructure_failure(self):
        self.check("view:Refresh();decoded=nil;assert(consume('GetAuto',reads[1].id,true));for i=1,20 do tick(20)end;assert(#reads==1 and view.DirectiveText.Text=='ui.support.domain_unavailable')")

    def test_legacy_observation_never_enters_cleanup_simulation_shared_query_or_save(self):
        self.check('''
            local raw={jobs={one={jobId='legacy',state='COMPLETE',version=7}}}
            local calls=0
            local pending={GetData=function()return raw end,GetAutoJobFromData=function(_,data,squad)assert(data==raw);return data.jobs.one end,
                ProjectAutoJobForClient=function(_,job)calls=calls+1;return {jobId=job.jobId,state=job.state,version=job.version}end,
                GetAutoExploration=function()error('lazy completion forbidden')end}
            local resource={GetData=function()return {gold=123}end}
            local owner={GetComponent=function(_,name)if name=='script.PendingJobComponent'then return pending end;return resource end}
            _PendingJobSupportLogic={SupportIsEphemeralAutoHeader=function()return false end}
            _PersistenceUnitOfWorkLogic={Begin=function()error('write forbidden')end}
            _SharedEndgameStorageLogic={QuerySnapshots=function()error('shared read forbidden')end}
            _DataStorageService={GetUserDataStorage=function()error('native read forbidden')end}
            local r=_FacilityJobApplicationLogic:ObserveAutoExploration(owner,'squad-1')
            local p=_HttpService:JSONDecode(r.payloadJson)
            assert(r.ok and p.job.jobId=='legacy' and p.job.state=='COMPLETE' and p.gold==123 and calls==1)
            assert(raw.jobs.one.state=='COMPLETE' and raw.jobs.one.version==7)
            pending.ProjectAutoJobForClient=function()return nil end
            r=_FacilityJobApplicationLogic:ObserveAutoExploration(owner,'squad-1');assert(not r.ok and r.code=='LOAD_NOT_READY')
        ''')

    def test_missing_ephemeral_runtime_is_not_reported_as_an_empty_slot(self):
        self.check('''
            local job={jobId='ephemeral',state='RUNNING',version=8}
            local pending={GetData=function()return {}end,GetAutoJobFromData=function()return job end,BuildSupportHandle=function()return {}end}
            local owner={GetComponent=function()return pending end}
            _PendingJobSupportLogic={SupportIsEphemeralAutoHeader=function()return true end,SupportGetEphemeralAutoRuntime=function()return nil end}
            local r=_FacilityJobApplicationLogic:ObserveAutoExploration(owner,'squad-1')
            assert(not r.ok and r.code=='EPHEMERAL_RUN_NOT_AVAILABLE' and r.payloadJson=='')
        ''')

    def test_client_end_retires_background_observer(self):
        self.check("view:TrackAutoRequest('ClaimAuto','claim','job-1');tick(2);helper:Discard(state());tick(20);assert(#proofs==0 and #reads==0 and state().intent==nil)")

    def test_runtime_completion_cancels_queued_metadata_and_reads_once(self):
        self.check("view:TrackAutoRequest('StartAuto','start','');tick(2);helper:RuntimeProof(state(),'start','RequestStartAutoExploration','AUTO_DISPATCH_RUNTIME','AUTO_RUNTIME',view:RecoveryPorts());tick(2);assert(#proofs==0 and #reads==1 and state().intent.confirmed)")

    def test_wrong_runtime_proof_and_late_closed_proof_never_reopens(self):
        self.check("view:TrackAutoRequest('StartAuto','start','');helper:RuntimeProof(state(),'start','RequestClaimAutoExploration','AUTO_DISPATCH_RUNTIME','AUTO_RUNTIME',view:RecoveryPorts());assert(not state().intent.confirmed);tick(2);view:Close();local n=#routes;helper:RuntimeProof(state(),'start','RequestStartPracticeAutoExploration','AUTO_DISPATCH_RUNTIME','AUTO_RUNTIME',view:RecoveryPorts());tick(2);assert(#routes==n and #reads==0 and state().intent.confirmed)")

if __name__=='__main__':unittest.main()


