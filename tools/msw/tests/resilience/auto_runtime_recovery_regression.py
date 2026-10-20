"""Actual deferred auto application/UoW and runtime publication; simulation and native IO are explicit ports."""
import sys, unittest, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(Path(__file__).resolve().parent))
import manual_runtime_recovery_regression as manual
import ephemeral_exploration_stage3_regression as ephemeral
import mlua_test_harness as source

class AutoRuntimeRecoveryTests(unittest.TestCase):
    def setUp(self):
        manual.ManualRuntimeRecoveryTests.setUp(self)
        self.h.load_class('AutoRuntimeRecoveryLogic')
        self.h.load_class('PendingJobSupportLogic',ephemeral.EPHEMERAL_PENDING_SUPPORT_METHODS)
        self.h.load_class('PendingJobComponent',{'BuildSupportHandle','AutoJobKey','GetAutoJobFromData','RestorePayload','CreateWorkingCopy'})
        self.h.load_class('FacilityJobApplicationLogic',{'Result','FinalizeUnitOfWork','StartAutoExplorationMode'})
        self.h.load_class('GameRequestBridgeComponent',{'PublishRecoveredAutoResult'})
        self.lua.execute("""
            pending=setmetatable({_T={},Entity=owner,PayloadJson='{"schemaVersion":1,"dataVersion":1,"jobs":{},"appliedOperations":{}}'},
                {__index=_PendingJobComponent})
            pending.GetData=function(self)return _HttpService:JSONDecode(self.PayloadJson)end
            pending.ProjectAutoJobForClient=function(_,job)return copy(job)end
            pending.PreflightAutoExploration=function()return {ok=true}end
            local resolve=owner.GetComponent
            owner.GetComponent=function(self,name)if name=='script.PendingJobComponent'then return pending end;return resolve(self,name)end
            _DungeonUnlockPolicyLogic={EvaluateAutoClearGate=function()return {ok=true}end}
            local describe=_PersistenceDomainRegistryLogic.GetDescriptor
            _PersistenceDomainRegistryLogic.PendingJobsKey='PendingJobs'
            _PersistenceDomainRegistryLogic.GetDescriptor=function(self,key)
                if key=='PendingJobs'then return {componentType='script.PendingJobComponent',warnBytes=100000,maxBytes=200000}end
                return describe(self,key)
            end
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'PendingJobs','Resources'}end
            _ResilienceRequestDomainPolicyLogic.DomainsForOperation=function()return {known=true,reads={'PendingJobs'},writes={}}end
            coordinator:Initialize()
            coordinator._T.accountLayout={bundles={},confirmed={PendingJobs=pending.PayloadJson,Resources=resources.PayloadJson},
                physicalConfirmed={PendingJobs=pending.PayloadJson,Resources=resources.PayloadJson}}
            starts=0;operation='RequestStartAutoExploration';rewardMode='STANDARD';lastHeader=nil;publications=0
            pending.StartAutoExploration=function(self,request)
                starts=starts+1
                local job={jobId='auto:one',jobType='AUTO_EXPLORATION',liveAuto=true,state='RUNNING',version=1,
                    dungeonId=request.dungeonId,startedAtUtcMs=100,snapshot={squadId=request.squadId,memberIds={'a','b','c'}},
                    entryEnergyOperationId='auto-energy:'..request.clientActionId,rewardMode=request.requestedRewardMode}
                local reservation={squadId=request.squadId,memberIds={'a','b','c'},itemIdsByMember={a={'item-1'},b={},c={}}}
                local prepared=_PendingJobSupportLogic:SupportPrepareEphemeralAutoRuntime(self:BuildSupportHandle(),
                    job,{jobId=job.jobId,run={rngState=777}},{frozen=true},reservation)
                assert(prepared.ok);lastHeader=copy(prepared.header)
                local data=self:GetData();data.jobs[self:AutoJobKey(request.squadId)]=prepared.header;data.dataVersion=2
                self:RestorePayload(_HttpService:JSONEncode(data));resources.PayloadJson='{"energy":90,"gold":1000,"wallet":{}}'
                return {ok=true,code='OK',mutated=true,job=job,ephemeralToken=prepared.token,publicSnapshot={same='frozen'}}
            end
            local ports=_PersistenceResiliencePortLogic.ResilienceRecoveryPort
            ports.business=function(entity,family)assert(family=='AUTO_RUNTIME');return _AutoRuntimeRecoveryLogic:Finalize(entity)end
            ports.notify=function(entity,kind,detail)
                table.insert(notices,{kind=kind,detail=detail})
                if kind=='BUSINESS'then bridge:PublishRecoveredAutoResult(detail.requestId,detail.requestOperation)end
            end
            baseAutoPublish=_PendingJobSupportLogic.SupportPublishEphemeralAutoRuntime
            function startAuto()
                return coordinator:RunAccountOperation(operation,false,function()
                    return _FacilityJobApplicationLogic:StartAutoExplorationMode(owner,'squad-1','DUN_LOW_FOREST','BALANCED',action,rewardMode,'')
                end)
            end
            function failPublish()_PendingJobSupportLogic.SupportPublishEphemeralAutoRuntime=function()return false end end
            function restorePublish()_PendingJobSupportLogic.SupportPublishEphemeralAutoRuntime=baseAutoPublish end
            function assertAuto()
                local runtime=pending._T.ephemeralAutoRuns['auto:one']
                assert(starts==1 and resources:GetData().energy==90 and runtime.session.run.rngState==777)
                assert(runtime.equipmentReservation.itemIdsByMember.a[1]=='item-1')
                assert(writes==0 and reads==nil and manager.RequestReady and not manager.UnsafeSession)
            end
        """)

    def test_normal_auto_has_no_additional_account_io_or_recovery(self):
        self.lua.execute("assert(startAuto().ok);assertAuto();assert(pending._T.autoRuntimeRecovery==nil and publications==1 and next(coordinator._T.pendingBusinessContinuations)==nil)")

    def test_failed_publish_preserves_original_job_charge_reservation_and_snapshot(self):
        self.lua.execute("""
            failPublish();local result=startAuto();assert(not result.ok and result.code=='PERSISTENCE_RECOVERING')
            local draft=pending._T.ephemeralAutoDrafts['auto:one'];assert(publications==0)
            restorePublish();recover();assertAuto()
            assert(pending._T.ephemeralAutoRuns['auto:one']==draft and pending._T.autoRuntimeRecovery.done and publications==1)
            assert(bridge:FindObservedResult('StartAuto',action).known)
        """)

    def test_exception_after_publication_does_not_reset_progress(self):
        self.lua.execute("""
            _PendingJobSupportLogic.SupportPublishEphemeralAutoRuntime=function(self,p,id,token)baseAutoPublish(self,p,id,token);error('lost return')end
            assert(not startAuto().ok);pending._T.ephemeralAutoRuns['auto:one'].session.run.rngState=779
            _PendingJobSupportLogic.SupportPublishEphemeralAutoRuntime=function()error('must not replay')end
            recover();assert(pending._T.autoRuntimeRecovery.done and pending._T.ephemeralAutoRuns['auto:one'].session.run.rngState==779)
            assert(starts==1 and resources:GetData().energy==90 and writes==0 and reads==nil)
        """)

    def test_partial_reference_move_cleans_only_same_draft(self):
        self.lua.execute("""
            _PendingJobSupportLogic.SupportPublishEphemeralAutoRuntime=function(_,p,id) p._T.ephemeralAutoRuns[id]=p._T.ephemeralAutoDrafts[id];error('between moves')end
            assert(not startAuto().ok);recover();assertAuto();assert(pending._T.ephemeralAutoDrafts['auto:one']==nil)
        """)

    def test_changed_original_header_stops_without_replacing_it(self):
        self.lua.execute("""
            failPublish();assert(not startAuto().ok)
            local data=pending:GetData();data.jobs[pending:AutoJobKey('squad-1')].version=2;pending:RestorePayload(_HttpService:JSONEncode(data))
            restorePublish();recover();assert(coordinator._T.pendingBusinessContinuations.AUTO_RUNTIME.requiresRepair)
            assert(pending._T.ephemeralAutoRuns['auto:one']==nil and starts==1 and writes==0 and reads==nil)
        """)

    def test_other_pending_jobs_are_preserved(self):
        self.lua.execute("""
            failPublish();assert(not startAuto().ok)
            local data=pending:GetData();data.jobs.other={jobId='independent',value=19};pending:RestorePayload(_HttpService:JSONEncode(data))
            restorePublish();recover();assertAuto();assert(pending:GetData().jobs.other.value==19)
        """)

    def test_off_retains_exact_intent_and_on_finishes(self):
        self.lua.execute("""
            enabled=false;_ResiliencePolicyLogic.IsEnabled=function()return enabled end
            failPublish();assert(not startAuto().ok);coordinator:OnUpdate(1);assert(scheduled==nil)
            local record=pending._T.autoRuntimeRecovery;enabled=true;restorePublish();recover();assertAuto()
            assert(record==pending._T.autoRuntimeRecovery and record.done)
        """)

    def test_leave_never_publishes_or_notifies_old_owner(self):
        self.lua.execute("failPublish();assert(not startAuto().ok);coordinator:OnUpdate(1);coordinator.Closing=true;fire();assert(pending._T.ephemeralAutoRuns['auto:one']==nil and #notices==0)")

    def test_practice_completion_proof_requires_original_request(self):
        self.lua.execute("""
            operation='RequestStartPracticeAutoExploration';rewardMode='PRACTICE';failPublish();assert(not startAuto().ok)
            bridge:PublishRecoveredAutoResult(action,operation);assert(not bridge:FindObservedResult('StartAuto',action).known)
            bridge:ObserveResultUntilKnown('StartAuto',action,'observer');restorePublish();recover()
            assert(#proofs==1 and proofs[1].known and proofs[1].ok)
            bridge:PublishRecoveredAutoResult('wrong',operation);assert(not bridge:FindObservedResult('StartAuto','wrong').known)
            assert(pending._T.ephemeralAutoRuns['auto:one'].job.rewardMode=='PRACTICE')
        """)

    def test_current_header_matches_actual_released_builder(self):
        old=subprocess.check_output(['git','show','a23a64a6:RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua'],cwd=ROOT).decode('utf-8-sig')
        _,params,body=next(row for row in source.method_bodies(old) if row[0]=='SupportBuildEphemeralAutoHeader')
        names=[part.strip().split()[-1] for part in params.split(',') if part.strip()]
        self.lua.globals().released_auto_header=self.lua.eval('function(self,'+','.join(names)+')\n'+source.lower_continue(source.lower_compound_assignments(body))+'\nend')
        self.lua.execute("""
            failPublish();assert(not startAuto().ok);restorePublish();recover();assertAuto()
            local job=pending._T.ephemeralAutoRuns['auto:one'].job
            local old=released_auto_header(_PendingJobSupportLogic,job)
            local current=pending:GetAutoJobFromData(pending:GetData(),'squad-1')
            assert(_AutoRuntimeRecoveryLogic:SameValue(old,current))
            assert(#_HttpService:JSONEncode(old)==#_HttpService:JSONEncode(current))
        """)

if __name__=='__main__':unittest.main()
