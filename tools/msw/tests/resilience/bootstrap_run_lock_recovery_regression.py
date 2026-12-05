"""Hydrated-login run-lock writes: actual bootstrap/coordinator, synthetic native storage."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
import bootstrap_load_retry_regression as fixture


class BootstrapRunLockRecoveryTests(unittest.TestCase):
    def setUp(self):
        fixture.BootstrapCodecRewriteRegressionTests.make_case(self)
        self.h.load_class('PersistenceRecoveryStepLogic')
        self.h.load_class('PersistenceWriteRecoveryLogic')
        self.lua.execute('''
          lockFlags=true
          _ResiliencePolicyLogic={IsEnabled=function()return lockFlags end}
          DataStorageKeyInfo=function(key,version,tag)return{Key=key,Version=version,Tag=tag}end
          -- The unrelated exploration ports must be valid empty current domains, not malformed fake legacy terminals.
          rewrite_logical.ActiveRun='{"schemaVersion":1,"state":"NONE","run":{"schemaVersion":1}}'
          rewrite_logical.PendingJobs='{"schemaVersion":1,"jobs":{}}'
          for _,key in ipairs({'ActiveRun','PendingJobs'})do
            local encoded=_PersistencePayloadCodecLogic:EncodePayload(rewrite_logical[key],_PersistenceDomainRegistryLogic:GetDescriptor(key))
            assert(encoded.ok);rewrite_durable[key]=encoded.storedJson;rewrite_original[key]=encoded.storedJson
          end
          lockReconciles=0;lockWrites=0;lockReadQueries=0;lockDurable=true;lockSubmissions={}
          local chars=rewrite_components['script.CharacterDataComponent']
          chars.RestorePayload=function(self,raw)self.PayloadJson=raw end
          chars.ReconcileRunLocks=function(self,run)
            lockReconciles=lockReconciles+1
            local data=self:GetData();data.reconciledRunLock='original-run';self.PayloadJson=_HttpService:JSONEncode(data)
            return {changed=true,count=1,runId='original-run'}
          end
          local storage=rewrite_storages['rewrite-profile']
          storage.TransactSetByInfoAndWait=function(self,tagged)
            lockWrites=lockWrites+1;lockSubmitted={};local keys={}
            for info,raw in pairs(tagged)do
              lockSubmitted[info.Key]=raw;table.insert(keys,info)
              if lockDurable then rewrite_durable[info.Key]=raw end
            end
            table.insert(lockSubmissions,copy(lockSubmitted))
            if lockMode=='OK' then return 0,keys end
            if lockMode=='THROW' then error('synthetic native write uncertainty')end
            return lockCode or 1000001,{}
          end
          local batchRead=storage.BatchGetAndWait
          storage.BatchGetAndWait=function(self,keys)
            if rewrite_manager.LoadComplete then
              lockReadQueries=lockReadQueries+1
              if lockReadCode then return lockReadCode,nil end
            end
            return batchRead(self,keys)
          end
          lockEphemeral=0;lockReset=0;lockSafetyReady={}
          _AccountLoginHookRegistryLogic:RegisterOrdered('OPERATOR_ACCOUNT_RESET',10,function(owner)
            lockReset=lockReset+1;table.insert(lockSafetyReady,rewrite_manager.RequestReady)
            if lockResetClosing then rewrite_coordinator.Closing=true end
            if lockResetPending then rewrite_manager._T.accountResetDisconnectPending=true end
          end)
          _AccountLoginHookRegistryLogic:RegisterOrdered('EPHEMERAL_EXPLORATION',50,function(owner)
            lockEphemeral=lockEphemeral+1
            assert(rewrite_coordinator:CanWriteDomains({'Characters','ActiveRun','PendingJobs'}))
            if lockEphemeralThrows then error('synthetic hook failure after entry')end
          end)
          function lock_recover_write()
            local pending=rewrite_coordinator._T.pendingWriteRecovery
            assert(pending,'missing pending write');_UtilLogic.ElapsedSeconds=pending.nextCheckAt
            rewrite_coordinator:ResumeWriteRecovery(pending.incidentId)
          end
          function lock_recover_hooks()
            _PersistenceRecoverySupportLogic:ResumeBusinessContinuation(rewrite_coordinator:BuildPersistenceContext(),'BOOTSTRAP_HOOKS')
          end
        ''')

    def test_uncertain_run_lock_write_does_not_skip_hooks_or_protect_whole_loaded_account(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          assert(lockWrites==1,'did not reach actual run-lock native write')
          assert(lockReconciles==1)
          assert(not rewrite_manager._T.protectedShell,'run-lock write uncertainty forced the whole account into protected home')
          assert(rewrite_manager.RequestReady,'independent gameplay never became ready')
          assert(rewrite_hooks==#_AccountLoginHookRegistryLogic.RequiredHookIds,'login hooks did not run exactly once')
          assert(rewrite_coordinator._T.pendingWriteRecovery~=nil,'frozen run-lock write was discarded')
          assert(lockReset==1 and lockSafetyReady[1]==false and lockEphemeral==0)
          assert(not rewrite_coordinator:CanWriteDomains({'Characters'}))
          assert(not rewrite_coordinator:CanWriteDomains({'ActiveRun'}))
          assert(not rewrite_coordinator:CanWriteDomains({'PendingJobs'}))
          assert(rewrite_coordinator:CanWriteDomains({'Resources'}))
          assert(rewrite_kicks==0)
        ''')

    def test_late_committed_write_runs_only_deferred_hook_and_preserves_independent_progress(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          local resource=rewrite_components['script.PlayerResourceComponent']
          local resourceBefore=resource.PayloadJson;resource.PayloadJson=resourceBefore..' '
          local current=resource.PayloadJson
          lock_recover_write()
          assert(lockReadQueries==1 and lockWrites==1 and lockReconciles==1)
          assert(rewrite_coordinator._T.pendingWriteRecovery==nil)
          assert(not rewrite_coordinator:CanWriteDomains({'ActiveRun'}),'hook dependency was exposed before cleanup')
          assert(resource.PayloadJson==current,'independent progress overwritten')
          lock_recover_hooks();lock_recover_hooks()
          assert(lockEphemeral==1 and lockReset==1 and rewrite_hooks==4)
          assert(rewrite_coordinator:CanWriteDomains({'Characters','ActiveRun','PendingJobs'}))
          assert(rewrite_manager.RequestReady and not rewrite_coordinator.OperationInProgress)
          assert(lockReadQueries==1 and lockWrites==1)
        ''')

    def test_not_committed_replays_identical_bytes_and_never_recalculates_run_lock(self):
        self.lua.execute('''
          lockDurable=false;rewrite_manager:LoadAndBootstrap()
          lockDurable=true;lockMode='OK';lock_recover_write();lock_recover_hooks()
          assert(lockWrites==2 and lockReadQueries==1 and lockReconciles==1)
          for key,raw in pairs(lockSubmissions[1])do assert(lockSubmissions[2][key]==raw,key)end
          assert(lockEphemeral==1 and rewrite_hooks==4 and rewrite_manager.RequestReady)
        ''')

    def test_native_exception_observes_late_commit_but_never_blindly_replays_old_values(self):
        self.lua.execute('''
          lockMode='THROW';lockDurable=false;rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and lockWrites==1)
          lock_recover_write();assert(lockWrites==1 and lockReadQueries==1 and lockEphemeral==0)
          for key,raw in pairs(lockSubmissions[1])do rewrite_durable[key]=raw end
          lock_recover_write();lock_recover_hooks()
          assert(lockWrites==1 and lockReadQueries==2 and lockEphemeral==1 and lockReconciles==1)
        ''')

    def test_credit_rejection_backoff_preserves_frozen_intent_and_independent_login(self):
        self.lua.execute('''
          lockCode=1000005;lockDurable=false;rewrite_manager:LoadAndBootstrap()
          local pending=rewrite_coordinator._T.pendingWriteRecovery
          assert(pending and pending.writeRejected and pending.nextCheckAt>=60)
          assert(rewrite_manager.RequestReady and not rewrite_manager._T.protectedShell)
          lockMode='OK';lockDurable=true;lock_recover_write();lock_recover_hooks()
          assert(lockWrites==2 and lockReconciles==1 and lockEphemeral==1)
          for key,raw in pairs(lockSubmissions[1])do assert(lockSubmissions[2][key]==raw)end
        ''')

    def test_flag_off_retains_pending_write_and_postcommit_hook_barrier(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          lockFlags=false
          local pending=rewrite_coordinator._T.pendingWriteRecovery
          local timerCount=#rewrite_timers
          _PersistenceRecoverySupportLogic:ScheduleWriteRecovery(rewrite_coordinator:BuildPersistenceContext())
          assert(#rewrite_timers==timerCount and pending==rewrite_coordinator._T.pendingWriteRecovery)
          assert(rewrite_manager.RequestReady and lockEphemeral==0 and rewrite_hooks==4)
          lockFlags=true;lock_recover_write();lockFlags=false;lock_recover_hooks()
          assert(lockEphemeral==0 and not rewrite_coordinator:CanWriteDomains({'ActiveRun'}))
          lockFlags=true;lock_recover_hooks();assert(lockEphemeral==1 and rewrite_hooks==4)
        ''')

    def test_mandatory_reset_or_closing_never_publishes_ready_after_uncertain_write(self):
        for state in ('lockResetPending','lockResetClosing'):
            with self.subTest(state=state):
                self.setUp()
                self.lua.execute(state+'=true;rewrite_manager:LoadAndBootstrap()')
                self.lua.execute('''
                  assert(not rewrite_manager.RequestReady and lockReset==1 and lockEphemeral==0)
                  rewrite_manager:ResumeConfirmedWriteRecovery()
                  assert(not rewrite_manager.RequestReady,'generic recovery bypassed mandatory safety gate')
                ''')

    def test_successful_normal_path_adds_no_recovery_read_or_hook_replay(self):
        self.lua.execute('''
          lockMode='OK';rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and lockWrites==1 and lockReadQueries==0)
          assert(lockReset==1 and lockEphemeral==1 and rewrite_hooks==4)
          assert(rewrite_coordinator._T.pendingWriteRecovery==nil)
          assert(next(rewrite_coordinator._T.pendingBusinessContinuations or {})==nil)
        ''')

    def test_failed_deferred_hook_is_not_reexecuted_and_keeps_its_barrier(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap();lock_recover_write();lockEphemeralThrows=true
          lock_recover_hooks();lock_recover_hooks()
          assert(lockEphemeral==1 and rewrite_hooks==4 and lockReset==1)
          local pending=rewrite_coordinator._T.pendingBusinessContinuations.BOOTSTRAP_HOOKS
          assert(pending.requiresRepair and not rewrite_coordinator:CanWriteDomains({'Characters'}))
          assert(rewrite_manager.RequestReady and rewrite_kicks==0)
        ''')

    def test_pre_submission_exception_keeps_original_storage_and_only_dependency_barrier(self):
        self.lua.execute('''
          local collect=_PersistenceDomainRegistryLogic.CollectPayloadsResult
          _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(self,owner,keys)
            if rewrite_manager._T.bootstrapRunLockActive then error('synthetic validation failure')end
            return collect(self,owner,keys)
          end
          rewrite_manager:LoadAndBootstrap()
          assert(lockWrites==0 and lockReadQueries==0 and lockEphemeral==0)
          assert(rewrite_durable.Characters==rewrite_original.Characters)
          assert(rewrite_manager.RequestReady and not rewrite_manager._T.protectedShell)
          assert(not rewrite_coordinator:CanWriteDomains({'Characters','ActiveRun','PendingJobs'}))
          assert(rewrite_coordinator:CanWriteDomains({'Resources','GeneralMail'}))
          assert(rewrite_coordinator._T.pendingWriteRecovery==nil and rewrite_hooks==4 and lockReset==1)
        ''')

    def test_deterministic_native_rejection_is_not_retried_or_reported_as_committed(self):
        self.lua.execute('''
          lockCode=1000003;lockDurable=false;rewrite_manager:LoadAndBootstrap()
          local pending=rewrite_coordinator._T.pendingWriteRecovery
          assert(pending and pending.requiresRepair and rewrite_manager.RequestReady)
          lock_recover_write();lock_recover_hooks()
          assert(lockWrites==1 and lockReadQueries==0 and lockEphemeral==0)
          assert(rewrite_durable.Characters==rewrite_original.Characters)
          assert(not rewrite_coordinator:CanWriteDomains({'Characters'}))
        ''')

    def test_native_owner_replacement_cannot_reuse_completed_hook_progress(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap();lock_recover_write()
          local progress=rewrite_manager._T.bootstrapHookProgress
          local foreign={PlayerComponent=rewrite_owner.PlayerComponent}
          assert(not _AccountLoginHookRegistryLogic:RunLoginWithProgress(foreign,{canContinue=function()return true end},progress))
          assert(lockEphemeral==0 and rewrite_hooks==4 and progress.owner==rewrite_owner)
          rewrite_coordinator.Closing=true;lock_recover_hooks()
          assert(lockEphemeral==0 and not rewrite_coordinator:CanWriteDomains({'ActiveRun'}))
        ''')

    def test_actual_ephemeral_login_uow_runs_after_proof_without_replaying_completed_hooks(self):
        self.h.load_class('PlayerBootstrapLogic', {'RecoverEphemeralExplorationOnLogin'})
        self.h.load_class('PersistenceUnitOfWorkLogic')
        self.lua.execute('''
          local run=rewrite_components['script.PlayerRunStateComponent']
          local jobs=rewrite_components['script.PendingJobComponent']
          run.RestorePayload=function(self,raw)self.PayloadJson=raw end
          jobs.RestorePayload=function(self,raw)self.PayloadJson=raw end
          jobs.BuildSupportHandle=function(self)return {target=self}end
          run.PrepareEphemeralDisconnectAbandon=function()
            lockEphemeral=lockEphemeral+1;return {ok=true,changed=false}
          end
          _PendingJobSupportLogic={SupportPrepareEphemeralDisconnectAbandon=function()return {ok=true,changed=false}end}
          _LeagueApplicationSupportLogic={ResolveEntryAfterAbandon=function()return {ok=true}end}
          _AccountLoginHookRegistryLogic:RegisterOrdered('EPHEMERAL_EXPLORATION',50,function(owner)
            _PlayerBootstrapLogic:RecoverEphemeralExplorationOnLogin(owner)
          end)
          rewrite_manager:LoadAndBootstrap()
          assert(lockEphemeral==0 and rewrite_manager.RequestReady)
          lock_recover_write();lock_recover_hooks()
          assert(lockEphemeral==1 and rewrite_manager.RequestReady and rewrite_hooks==4 and lockReset==1)
          assert(rewrite_coordinator:CanWriteDomains({'Characters','ActiveRun','PendingJobs'}))
          assert(lockReadQueries==1 and lockWrites==1)
        ''')

    def test_unrelated_mail_isolation_does_not_extend_run_lock_barrier_after_cleanup(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          local progress=rewrite_manager._T.bootstrapHookProgress
          progress.completed.GLOBAL_MAIL=nil;progress.deferred.GLOBAL_MAIL=true
          rewrite_manager._T.loadIsolatedDomains={GeneralMail='SYNTHETIC_MAIL_INVALID'}
          rewrite_coordinator._T.isolatedDomains={GeneralMail='SYNTHETIC_MAIL_INVALID'}
          lock_recover_write();lock_recover_hooks()
          assert(lockEphemeral==1 and rewrite_hooks==4 and progress.deferred.GLOBAL_MAIL)
          assert(rewrite_coordinator:CanWriteDomains({'Characters','ActiveRun','PendingJobs'}))
          assert(not rewrite_coordinator:CanWriteDomains({'GeneralMail'}))
        ''')

    def test_recovery_callback_cannot_publish_ready_before_bootstrap_hooks(self):
        self.lua.execute('''
          rewrite_manager._T.bootstrapMigrationStage='LOGIN_HOOKS'
          rewrite_manager.LoadComplete=true;rewrite_manager.LoadSucceeded=true;rewrite_manager.RequestReady=false
          rewrite_manager:HoldUnconfirmedWrite();rewrite_manager:ResumeConfirmedWriteRecovery()
          assert(not rewrite_manager.RequestReady,'generic write recovery skipped bootstrap hooks')
          assert(rewrite_hooks==0)
        ''')


if __name__=='__main__':unittest.main()
