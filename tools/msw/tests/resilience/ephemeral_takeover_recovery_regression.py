"""Real takeover/UoW/coordinator/runtime finalizer; native storage and domain projection are ports."""
import sys
import unittest
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
import request_exception_recovery_regression as request_ports
import ephemeral_exploration_stage3_regression as ephemeral_ports
import mlua_test_harness as harness_source


class EphemeralTakeoverRecovery(unittest.TestCase):
    def setUp(self):
        request_ports.RequestExceptionRecoveryRegression.setUp(self)
        self._entity_serial=0
        run=ephemeral_ports.EphemeralExplorationStage3Regression._run_state(self)
        self.h.load_class('PendingJobSupportLogic',ephemeral_ports.EPHEMERAL_PENDING_SUPPORT_METHODS)
        self.h.load_class('SharedBossEncounterDomainLogic',{'ClearAutoReplayObservers'})
        self.h.load_class('PersistenceUnitOfWorkLogic')
        self.h.load_class('LiveAutoExplorationApplicationLogic',{'TakeOverEphemeral'})
        self.lua.globals().take_run=run
        self.lua.execute('''
            take_run.Entity=owner;owner.Id='takeover-owner'
            take_run:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,ownerProfileCode='private-owner',
                version=3,state='NONE',lastActionId='',lastActionKind='',run={runId='',state='NONE',version=3}}))
            take_run.Success=function(_,run,version,mutated)return {ok=true,run=run,version=version,mutated=mutated}end
            take_job={jobId='auto:one',storageModel='EPHEMERAL_RUN_V1',version=5,takeoverRequested=true,
                dungeonId='DUN_LOW_FOREST',rewardMode='STANDARD',headerRevision=1,
                snapshot={squadId='squad-01',memberIds={'c1','c2','c3'}}}
            take_session={run={autoMode=true,liveAuto=true,manual={turn=5,bag={held=9},rngState=77}}}
            take_runtime={job=take_job,session=take_session}
            take_pending={_T={ephemeralAutoRuns={['auto:one']=take_runtime},ephemeralAutoDrafts={}},
                PayloadJson=_HttpService:JSONEncode({schemaVersion=1,dataVersion=4,jobs={['AUTO:squad-01']={jobId='auto:one'}}}),
                BuildSupportHandle=function(self)return self end,AutoJobKey=function()return 'AUTO:squad-01'end,
                ReplaceData=function(self,data)self.PayloadJson=_HttpService:JSONEncode(data)end,
                RestorePayload=function(self,raw)self.PayloadJson=raw end,
                CreateWorkingCopy=function(self)return _HttpService:JSONDecode(self.PayloadJson)end}
            take_chars={PayloadJson='{"schemaVersion":2,"characters":[{"characterId":"c1","runLockId":""}]}',
                RestorePayload=function(self,raw)self.PayloadJson=raw end,
                SetRunLock=function(self,ids,id)local d=_HttpService:JSONDecode(self.PayloadJson)
                    d.characters[1].runLockId=id;self.PayloadJson=_HttpService:JSONEncode(d);return true end}
            local resolve=owner.GetComponent
            owner.GetComponent=function(self,name)
                if name=='script.PlayerRunStateComponent'then return take_run end
                if name=='script.PendingJobComponent'then return take_pending end
                if name=='script.CharacterDataComponent'then return take_chars end
                if name=='script.PlayerLeagueComponent'then return nil end
                return resolve(self,name)
            end
            _PersistenceDomainRegistryLogic.CharactersKey='Characters'
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'ActiveRun','PendingJobs','Characters'}end
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                local types={ActiveRun='PlayerRunStateComponent',PendingJobs='PendingJobComponent',Characters='CharacterDataComponent'}
                return types[key] and {componentType='script.'..types[key],maxBytes=200000,warnBytes=100000}or nil
            end
            _PersistenceDomainRegistryLogic.DecodePayloads=function(_,values)return {ok=true,values=values}end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
                local values={};for _,key in ipairs(keys)do values[key]=entity:GetComponent(
                    _PersistenceDomainRegistryLogic:GetDescriptor(key).componentType).PayloadJson end
                return {ok=true,values=values}
            end
            _ResilienceRequestDomainPolicyLogic={DomainsForOperation=function()
                return {known=true,reads={'ActiveRun','PendingJobs','Characters'},writes={'ActiveRun','PendingJobs','Characters'}}end}
            coordinator:Initialize()
            local before={ActiveRun=take_run.PayloadJson,PendingJobs=take_pending.PayloadJson,Characters=take_chars.PayloadJson}
            coordinator._T.accountLayout={bundles={},confirmed=copy(before),physicalConfirmed=copy(before)}
            for key,raw in pairs(before)do stored[key]=raw end
            take_before=copy(before)
            _LeagueApplicationSupportLogic={PreserveClaimedRunBeforeDispatch=function()return {ok=true}end}
            _ExplorationResultCodecLogic={Result=function(_,v)return v end,
                Failure=function(_,code,key,version)return {ok=false,code=code,version=version}end}
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)return key=='MANUAL_RUN_SQUAD_MEMBER_COUNT'and 3 or 1 end}
            local app=_LiveAutoExplorationApplicationLogic
            app.BuildRun=function(_,owner,job,session,version)
                return {schemaVersion=1,runId=job.jobId,ownerProfileCode='private-owner',state='ACTIVE_WAITING_INPUT',version=version,
                    dungeonId=job.dungeonId,squadId='squad-01',memberIds={'c1','c2','c3'},rewardMode='STANDARD',
                    manual=copy(session.run.manual),seed=33}
            end
            app.MaterializeTakeoverProgression=function()return {ok=true}end
            function take()
                return coordinator:RunAccountOperation('AUTO_TAKEOVER',false,function()
                    return app:TakeOverEphemeral(owner,take_pending,take_pending:CreateWorkingCopy(),take_job,take_session,'take-one')
                end)
            end
            function assert_manual()
                assert(take_run:GetEphemeralRuntimeData('auto:one').run.manual.bag.held==9)
                assert(take_run:GetEphemeralRuntimeData('auto:one').run.manual.rngState==77)
                assert(take_pending._T.ephemeralAutoRuns['auto:one']==nil)
                assert(take_run._T.takeoverRecovery.done and coordinator._T.pendingWriteRecovery==nil)
                assert(manager.RequestReady and not coordinator.OperationInProgress and not coordinator.WriteInProgress)
            end
        ''')

    def test_normal_takeover_has_one_native_commit_and_no_confirmation_read(self):
        self.lua.execute('assert(take().ok);assert_manual();assert(writes==1 and reads==nil)')

    def test_header_representation_matches_actual_a23_builder(self):
        old = subprocess.check_output(['git','show',
            'a23a64a6:RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua'],
            cwd=ROOT).decode('utf-8-sig')
        _,params,body = next(row for row in harness_source.method_bodies(old) if row[0]=='BuildEphemeralHeader')
        names=[part.strip().split()[-1] for part in params.split(',') if part.strip()]
        body=harness_source.lower_continue(harness_source.lower_compound_assignments(body))
        self.lua.globals().released_header=self.lua.eval('function(self,'+','.join(names)+')\n'+body+'\nend')
        self.lua.execute('''
            assert(take().ok);assert_manual()
            local full=take_run:GetEphemeralRuntimeData('auto:one')
            local previous=released_header(take_run,full,'MANUAL','LIVE_AUTO','take-one',full.run.headerRevision)
            local current=_HttpService:JSONDecode(take_run.PayloadJson)
            assert(_EphemeralTakeoverRecoveryLogic:SameValue(previous,current))
            assert(writes==1 and reads==nil)
        ''')

    def test_explicit_rejection_discards_only_unsubmitted_draft_and_keeps_auto_runtime(self):
        self.lua.execute('''
            local calls=0
            storage.TransactSetAndWait=function()calls=calls+1;return 1000005,{}end
            local result=take()
            assert(not result.ok and not result.runtimePending and calls==1 and writes==0 and reads==nil)
            assert(take_run.PayloadJson==take_before.ActiveRun and take_pending.PayloadJson==take_before.PendingJobs)
            assert(take_chars.PayloadJson==take_before.Characters)
            assert(take_pending._T.ephemeralAutoRuns['auto:one']==take_runtime)
            assert(take_run._T.ephemeralDrafts['auto:one']==nil and take_run._T.takeoverRecovery==nil)
            assert(manager.RequestReady and coordinator._T.pendingWriteRecovery==nil)
            assert(next(coordinator:GetBlockedDomains())==nil)
        ''')

    def test_native_throw_waits_for_late_commit_without_replay_or_runtime_recalculation(self):
        self.lua.execute('''
            local submitted=nil
            storage.TransactSetAndWait=function(_,values)writes=writes+1;submitted=copy(values);error('native return lost')end
            assert(not take().ok and coordinator._T.pendingWriteRecovery.nativeCompleted==false)
            local prepared=take_run._T.ephemeralDrafts['auto:one']
            fire()
            assert(reads==1 and writes==1 and take_run._T.ephemeralDrafts['auto:one']==prepared)
            assert(take_pending._T.ephemeralAutoRuns['auto:one']==take_runtime)
            for key,raw in pairs(submitted)do stored[key]=raw end
            _LiveAutoExplorationApplicationLogic.BuildRun=function()error('must not rebuild runtime')end
            fire();assert_manual();assert(reads==2 and writes==1)
        ''')

    def test_switches_stop_new_recheck_and_replay_but_preserve_exact_runtime_until_enabled(self):
        self.lua.execute('''
            local flags={RESILIENCE_RECHECK_ENABLED=false,RESILIENCE_ROLLFORWARD_ENABLED=false,
                RESILIENCE_LIVE_RELOAD_ENABLED=false}
            _ResiliencePolicyLogic.IsEnabled=function(_,key)return flags[key]~=false end
            local native=storage.TransactSetAndWait;local calls=0
            storage.TransactSetAndWait=function(self,values)
                calls=calls+1;if calls==1 then return 1000001,{}end
                return native(self,values)
            end
            assert(not take().ok and scheduled==nil and reads==nil)
            local prepared=take_run._T.ephemeralDrafts['auto:one']
            flags.RESILIENCE_RECHECK_ENABLED=true;coordinator:OnUpdate(1);fire()
            assert(reads==1 and calls==1 and take_run._T.ephemeralDrafts['auto:one']==prepared)
            flags.RESILIENCE_ROLLFORWARD_ENABLED=true;fire()
            assert(reads==2 and calls==2 and coordinator._T.pendingWriteRecovery.confirmed.ok)
            assert(take_run._T.ephemeralRuns['auto:one']==nil and take_pending._T.ephemeralAutoRuns['auto:one']==take_runtime)
            flags.RESILIENCE_LIVE_RELOAD_ENABLED=true;fire()
            assert_manual();assert(reads==2 and calls==2 and writes==1)
        ''')

    def test_lost_ack_keeps_exact_draft_until_one_confirmation_then_publishes(self):
        self.lua.execute('''
            local native=storage.TransactSetAndWait
            storage.TransactSetAndWait=function(self,values)native(self,values);return 1000001,{}end
            local result=take();assert(not result.ok and result.runtimePending)
            assert(take_run.PayloadJson==take_before.ActiveRun and take_job.takeoverRequested)
            assert(take_run._T.ephemeralDrafts['auto:one']~=nil and take_run._T.ephemeralRuns['auto:one']==nil)
            assert(take_pending._T.ephemeralAutoRuns['auto:one']==take_runtime)
            fire();assert_manual();assert(writes==1 and reads==1)
        ''')

    def test_confirmed_publish_failure_retries_ram_without_native_read_or_write(self):
        self.lua.execute('''
            local publish=take_run.PublishEphemeralRuntime
            take_run.PublishEphemeralRuntime=function()error('RAM publish failed')end
            local result=take();assert(not result.ok and result.runtimePending)
            assert(coordinator._T.pendingWriteRecovery.confirmed.ok and manager.RequestReady)
            fire();assert(writes==1 and reads==nil and coordinator._T.pendingWriteRecovery~=nil)
            take_run.PublishEphemeralRuntime=publish
            fire();assert_manual();assert(writes==1 and reads==nil)
        ''')

    def test_partial_publish_and_remove_failure_are_idempotent(self):
        self.lua.execute('''
            local remove=_PendingJobSupportLogic.SupportRemoveEphemeralAutoRuntime
            _PendingJobSupportLogic.SupportRemoveEphemeralAutoRuntime=function(self,pending,id)
                remove(self,pending,id);error('remove completed but return lost')end
            assert(not take().ok and coordinator._T.pendingWriteRecovery.confirmed.ok)
            assert(take_run._T.ephemeralRuns['auto:one']~=nil and take_pending._T.ephemeralAutoRuns['auto:one']==nil)
            _PendingJobSupportLogic.SupportRemoveEphemeralAutoRuntime=remove
            fire();assert_manual();assert(writes==1 and reads==nil)
        ''')

    def test_leave_never_publishes_old_draft_or_runs_followup_io(self):
        self.lua.execute('''
            local native=storage.TransactSetAndWait
            storage.TransactSetAndWait=function(self,values)native(self,values);return 1000001,{}end
            assert(not take().ok)
            coordinator.Closing=true;fire()
            assert(take_run._T.ephemeralRuns['auto:one']==nil and reads==nil and writes==1)
            assert(scheduled==nil and take_run._T.ephemeralDrafts['auto:one']~=nil)
        ''')

    def test_replaced_auto_runtime_stops_retry_and_never_publishes_old_draft(self):
        self.lua.execute('''
            local native=storage.TransactSetAndWait
            storage.TransactSetAndWait=function(self,values)native(self,values);return 1000001,{}end
            assert(not take().ok)
            take_pending._T.ephemeralAutoRuns['auto:one']={job=copy(take_job),session=copy(take_session)}
            fire()
            assert(take_run._T.ephemeralRuns['auto:one']==nil and coordinator._T.pendingWriteRecovery~=nil)
            assert(writes==1 and reads==1 and manager.RequestReady)
            assert(coordinator._T.pendingWriteRecovery.requiresRepair and coordinator.RecoveryTimerId==0)
        ''')

    def test_draft_or_operation_identity_change_stops_retry_without_publishing(self):
        for change in ["take_run._T.ephemeralDrafts['auto:one'].data.run.manual.rngState=99",
                       "take_run._T.ephemeralDrafts['auto:one'].equipmentReservation={changed=true}",
                       "take_runtime.frozen={changed=true}",
                       "take_runtime.equipmentReservation={changed=true}",
                       "take_run._T.takeoverRecovery.metadata.operationId='different-operation'"]:
            with self.subTest(change=change.split('=')[0]):
                self.setUp()
                self.lua.execute('''
                    local native=storage.TransactSetAndWait
                    storage.TransactSetAndWait=function(self,values)native(self,values);return 1000001,{}end
                    assert(not take().ok)
                '''+change+'''
                    fire()
                    assert(take_run._T.ephemeralRuns['auto:one']==nil)
                    assert(coordinator._T.pendingWriteRecovery.requiresRepair and coordinator.RecoveryTimerId==0)
                    assert(take_pending._T.ephemeralAutoRuns['auto:one']==take_runtime)
                    assert(writes==1 and reads==1 and manager.RequestReady)
                ''')


if __name__=='__main__':unittest.main()
