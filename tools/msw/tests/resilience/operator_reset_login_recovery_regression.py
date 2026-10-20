"""Actual bootstrap/RESET/readers with synthetic shared storage and receipt-finalization port."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bootstrap_run_lock_recovery_regression as base


class OperatorResetLoginRecoveryTests(unittest.TestCase):
    def setUp(self):
        base.BootstrapRunLockRecoveryTests.setUp(self)
        self.h.load_class('OperatorAccountResetLogic',{'OnAccountLogin','GetPolicy'})
        self.h.load_class('OperatorOperationStorageLogic',{'Name','InboxKey','JobKey','Read','ReadInbox','IsSupportedRecordForKey'})
        self.h.load_class('OperatorOperationReceiptLogic',{'Key','ValidKey','Read'})
        self.lua.execute('''
          lockMode='OK';resetFault='INBOX';resetNative=1000004;resetReads=0;receiptReads=0;resetFinished=0;earlyReward=0
          _OperatorFeatureGateSupportLogic={IsEnabled=function()return false end}
          _OperationalFlagLogic.LastVerifiedAt=1
          _OperatorAccountFieldCatalogLogic={OperationStorageName=function()return 'synthetic-reset-ops'end}
          _SharedStorageLogic={MissingCode=function()return 1000002 end,Get=function(_,name,key)
            resetReads=resetReads+1
            if resetFault=='INBOX' or (resetFault=='JOB' and string.sub(key,1,3)=='op:') then
              return {ok=false,code='STORAGE_READ_FAILED',nativeCode=resetNative}
            end
            if string.sub(key,1,6)=='inbox:' then
              return {ok=true,value=_HttpService:JSONEncode({kind='DE_OPERATOR_INBOX',schemaVersion=resetFuture and 2 or 1,
                profileCode='rewrite-profile',operationIds=resetHasJob and {'reset-fixture'} or {}})}
            end
            if resetMissingJob then return {ok=true,value=''} end
            return {ok=true,value=_HttpService:JSONEncode({kind='DE_OPERATOR_OPERATION',schemaVersion=1,
              id='reset-fixture',action='RESET_ACCOUNT',targetProfileCode=resetWrongTarget and 'other-profile' or 'rewrite-profile',state='SHARED_CLEANUP_PENDING'})}
          end}
          _OperatorOperationReceiptStorageLogic={ReadRaw=function(_,profile,key)
            receiptReads=receiptReads+1
            assert(profile=='rewrite-profile' and key=='opsreceipt:v1:reset-fixture:RESET')
            if resetFault=='RECEIPT' then return {nativeCode=resetNative} end
            if resetMissingReceipt then return {nativeCode=1000002} end
            return {nativeCode=0,value='synthetic-confirmed-reset-receipt'}
          end}
          _OperatorAccountResetLogic.Finish=function(_,owner,job,raw,receipt)
            assert(job.id=='reset-fixture' and receipt=='synthetic-confirmed-reset-receipt')
            resetFinished=resetFinished+1;return {ok=true}
          end
          local hooks=_AccountLoginHookRegistryLogic
          for index,id in ipairs(hooks.RequiredHookIds)do
            hooks:RegisterOrdered(id,100*index,function()rewrite_hooks=rewrite_hooks+1 end)
          end
          hooks:RegisterOrdered('EARLY_RECEIPTED_REWARD',5,function()earlyReward=earlyReward+1 end)
          hooks:RegisterOrdered('OPERATOR_ACCOUNT_RESET',10,function(owner)_OperatorAccountResetLogic:OnAccountLogin(owner)end)
          resetTimers={};local nextTimer=100
          _TimerService.SetTimerOnce=function(_,callback,delay)
            nextTimer=nextTimer+1;resetTimers[nextTimer]={callback=callback,delay=delay};return nextTimer
          end
          _TimerService.ClearTimer=function(_,id)resetTimers[id]=nil end
          function reset_tick()
            local id=rewrite_manager.LoadRetryTimerId;local timer=resetTimers[id]
            assert(timer,'RESET transient read has no automatic recheck')
            resetTimers[id]=nil;_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+timer.delay;timer.callback()
          end
        ''')

    def test_transient_inbox_read_rechecks_without_reloading_account_or_repeating_prior_reward(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          assert(not rewrite_manager.RequestReady and rewrite_manager._T.protectedShell and rewrite_kicks==0)
          assert(earlyReward==1 and rewrite_hooks==0 and resetReads==1)
          assert(not rewrite_manager._T.bootstrapHookProgress.completed.OPERATOR_ACCOUNT_RESET)
          local reads,writes=rewrite_reads,lockWrites
          resetFault='OK';reset_tick()
          assert(rewrite_manager.RequestReady and not rewrite_manager._T.protectedShell)
          assert(earlyReward==1 and rewrite_hooks==4 and resetReads==2 and lockReconciles==1)
          assert(rewrite_reads==reads and lockWrites==writes and rewrite_kicks==0)
        ''')

    def test_job_and_receipt_read_recover_only_the_same_durable_job(self):
        for fault in ('JOB','RECEIPT'):
            with self.subTest(fault=fault):
                self.setUp();self.lua.globals().resetFault=fault
                self.lua.execute('''
                  resetHasJob=true;rewrite_manager:LoadAndBootstrap()
                  assert(not rewrite_manager.RequestReady and resetFinished==0)
                  resetFault='OK';reset_tick()
                  assert(rewrite_manager.RequestReady and resetFinished==1 and earlyReward==1 and rewrite_hooks==4)
                  assert(rewrite_manager.LoadRetryTimerId==0 and rewrite_kicks==0)
                ''')

    def test_quota_backoff_is_at_least_sixty_seconds_and_never_opens_economic_requests(self):
        self.lua.execute('''
          resetNative=1000005;rewrite_manager:LoadAndBootstrap()
          assert(resetTimers[rewrite_manager.LoadRetryTimerId].delay>=60)
          local denied=rewrite_coordinator:RunAccountOperation('RequestPurchaseShopProduct',false,function()error('unsafe request entered')end)
          assert(denied.code=='PROFILE_NOT_LOADED')
          reset_tick();assert(resetTimers[rewrite_manager.LoadRetryTimerId].delay>=120)
          assert(not rewrite_manager.RequestReady and resetReads==2 and earlyReward==1)
          resetFault='OK';reset_tick()
          assert(rewrite_manager.RequestReady and earlyReward==1 and rewrite_hooks==4 and rewrite_kicks==0)
        ''')

    def test_deterministic_inbox_job_and_receipt_conflicts_preserve_protection_without_polling(self):
        for case in ('resetFuture','resetMissingJob','resetMissingReceipt','resetWrongTarget'):
            with self.subTest(case=case):
                self.setUp();self.lua.globals()[case]=True
                self.lua.execute('''
                  resetFault='OK';resetHasJob=true;rewrite_manager:LoadAndBootstrap()
                  assert(not rewrite_manager.RequestReady and rewrite_manager._T.protectedShell)
                  assert(rewrite_manager.LoadRetryTimerId==0 and not rewrite_manager._T.pendingResetLogin.retryable)
                  assert(resetFinished==0 and rewrite_hooks==0 and earlyReward==1 and rewrite_kicks==0)
                  local reads=resetReads;rewrite_manager:ScheduleProtectedReadRetry();assert(resetReads==reads and rewrite_manager.LoadRetryTimerId==0)
                ''')

    def test_off_busy_closing_and_other_pending_write_never_replace_protected_state(self):
        for boundary in ('OFF','BUSY','CLOSING','PENDING_WRITE'):
            with self.subTest(boundary=boundary):
                self.setUp();self.lua.globals().resetBoundary=boundary
                self.lua.execute('''
                  rewrite_manager:LoadAndBootstrap();local pending=rewrite_manager._T.pendingResetLogin
                  if resetBoundary=='OFF' then lockFlags=false end
                  if resetBoundary=='BUSY' then rewrite_coordinator.OperationInProgress=true end
                  if resetBoundary=='CLOSING' then rewrite_coordinator.Closing=true end
                  if resetBoundary=='PENDING_WRITE' then rewrite_coordinator._T.pendingWriteRecovery={blockedDomains={Characters=true}}end
                  resetFault='OK';reset_tick()
                  assert(resetReads==1 and rewrite_manager._T.pendingResetLogin==pending and not rewrite_manager.RequestReady)
                  assert(rewrite_manager._T.protectedShell and rewrite_hooks==0 and earlyReward==1)
                  lockFlags=true;rewrite_coordinator.OperationInProgress=false;rewrite_coordinator.Closing=false
                  rewrite_coordinator._T.pendingWriteRecovery=nil
                  rewrite_manager:ScheduleProtectedReadRetry();reset_tick()
                  assert(rewrite_manager.RequestReady and earlyReward==1 and rewrite_hooks==4)
                ''')

    def test_changed_payload_or_replaced_component_cannot_restore_hydration_authority(self):
        for boundary in ('RAW','COMPONENT','OWNER'):
            with self.subTest(boundary=boundary):
                self.setUp();self.lua.globals().resetBoundary=boundary
                self.lua.execute('''
                  rewrite_manager:LoadAndBootstrap();resetFault='OK'
                  if resetBoundary=='RAW' then
                    local c=rewrite_components['script.PlayerResourceComponent'];c.PayloadJson=c.PayloadJson..' '
                  elseif resetBoundary=='COMPONENT' then
                    local c=rewrite_components['script.PlayerResourceComponent'];rewrite_components['script.PlayerResourceComponent']={PayloadJson=c.PayloadJson}
                  else rewrite_components['script.PlayerDBManagerComponent']={Entity=rewrite_owner,RequestReady=false,_T={}} end
                  reset_tick()
                  assert(resetReads==1 and not rewrite_manager.RequestReady and not rewrite_manager.LoadComplete)
                  assert(rewrite_manager._T.protectedShell and rewrite_hooks==0 and earlyReward==1)
                ''')

    def test_repeat_read_failure_keeps_reset_deferred_then_runs_remaining_hooks_once(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap();reset_tick();reset_tick()
          local progress=rewrite_manager._T.bootstrapHookProgress
          assert(progress.deferred.OPERATOR_ACCOUNT_RESET and not progress.completed.OPERATOR_ACCOUNT_RESET)
          assert(not progress.failed.OPERATOR_ACCOUNT_RESET and earlyReward==1 and rewrite_hooks==0 and resetReads==3)
          resetFault='OK';reset_tick()
          assert(progress.completed.OPERATOR_ACCOUNT_RESET and not progress.deferred.OPERATOR_ACCOUNT_RESET)
          assert(resetReads==4 and earlyReward==1 and rewrite_hooks==4 and lockReconciles==1)
        ''')

    def test_healthy_reset_inbox_keeps_normal_read_and_write_counts(self):
        self.lua.execute('''
          resetFault='OK';rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and resetReads==1 and receiptReads==0 and resetFinished==0)
          assert(rewrite_manager._T.pendingResetLogin==nil and rewrite_manager._T.bootstrapActivation==nil)
          assert(rewrite_manager.LoadRetryTimerId==0 and rewrite_reads==1 and rewrite_writes==1 and lockWrites==1)
          assert(earlyReward==1 and rewrite_hooks==4)
        ''')

    def test_actual_shared_adapter_preserves_transient_native_code_and_existing_retry_cost(self):
        for native,expected in ((1000004,3),(1000005,1)):
            with self.subTest(native=native):
                self.setUp()
                self.lua.execute('fixtureResetRead=_SharedStorageLogic.Get')
                self.lua.globals()._SharedStorageLogic=self.h.load_class('SharedStorageLogic',{
                    'Get','MissingCode','ResolveStorageName','ShouldInjectFailure','CacheKey','RememberLastKnownGood'})
                self.lua.globals().resetNative=native;self.lua.globals().expectedNativeGets=expected
                self.lua.execute('''
                  nativeResetGets=0;nativeResetWaits=0
                  _SharedStoragePolicyCatalogLogic={WaitBeforeCasRetry=function()nativeResetWaits=nativeResetWaits+1 end}
                  _DataStorageService.GetGlobalDataStorage=function(_,name)
                    assert(name=='synthetic-reset-ops')
                    return {GetAndWait=function(_,key)
                      nativeResetGets=nativeResetGets+1
                      local result=fixtureResetRead(nil,name,key)
                      return result.ok and 0 or result.nativeCode,result.value
                    end}
                  end
                  rewrite_manager:LoadAndBootstrap()
                  assert(nativeResetGets==expectedNativeGets)
                  assert(rewrite_manager._T.pendingResetLogin.nativeCode==resetNative)
                  assert(nativeResetWaits==expectedNativeGets-1 and not rewrite_manager.RequestReady)
                  local writes=lockWrites;resetFault='OK';reset_tick()
                  assert(nativeResetGets==expectedNativeGets+1 and rewrite_manager.RequestReady)
                  assert(lockWrites==writes and earlyReward==1 and rewrite_hooks==4)
                ''')

    def test_unknown_first_reset_proof_prevents_later_job_execution_in_same_pass(self):
        self.lua.execute('''
          resetFault='RECEIPT';resetHasJob=true
          local reader=_SharedStorageLogic.Get
          _SharedStorageLogic.Get=function(self,name,key)
            if key=='op:later-reset' then error('later job executed before first reset receipt was known')end
            local result=reader(self,name,key)
            if result.ok and string.sub(key,1,6)=='inbox:' then
              local data=_HttpService:JSONDecode(result.value);data.operationIds={'reset-fixture','later-reset'}
              result.value=_HttpService:JSONEncode(data)
            end
            return result
          end
          rewrite_manager:LoadAndBootstrap()
          assert(resetReads==2 and receiptReads==1 and resetFinished==0)
          assert(rewrite_manager._T.pendingResetLogin.retryable and rewrite_manager._T.pendingResetLogin.phase=='RECEIPT_READ')
          assert(not rewrite_manager.RequestReady and rewrite_hooks==0 and earlyReward==1)
        ''')

    def test_confirmed_frozen_write_updates_reset_witness_only_after_payload_installation(self):
        self.lua.execute('''
          lockMode='UNKNOWN';lockDurable=true
          local accept=_PlayerBootstrapWorkflowSupportLogic.AcceptResetLoginWriteProof
          resetProofCalls=0
          _PlayerBootstrapWorkflowSupportLogic.AcceptResetLoginWriteProof=function(self,manager,proof)
            resetProofCalls=resetProofCalls+1
            for key,entry in pairs(proof)do assert(entry.target.PayloadJson==entry.after)end
            return accept(self,manager,proof)
          end
          rewrite_manager:LoadAndBootstrap()
          assert(rewrite_coordinator._T.pendingWriteRecovery and rewrite_manager._T.pendingResetLogin)
          lock_recover_write()
          assert(resetProofCalls==1 and rewrite_coordinator._T.pendingWriteRecovery==nil)
          assert(not rewrite_manager.RequestReady and rewrite_manager._T.protectedShell)
          resetFault='OK';reset_tick()
          assert(rewrite_manager.RequestReady and earlyReward==1 and rewrite_hooks==4 and lockReconciles==1)
        ''')

    def test_witness_callback_updates_only_proven_previous_string_and_generation(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          local pending=rewrite_manager._T.pendingResetLogin
          local witness=pending.snapshot.Resources
          local old=witness.raw;local updated=old..' '
          witness.target.PayloadJson=updated
          local proof={Resources={target=witness.target,before=old,after=updated,
            generation=witness.generation,confirmedGeneration=witness.generation}}
          proof.Resources.before=old..'x'
          assert(not _PersistenceBootstrapPortLogic:AcceptResetLoginWriteProof(rewrite_owner,proof) and witness.raw==old)
          proof.Resources.before=old;proof.Resources.confirmedGeneration=(witness.generation or 0)+1
          assert(not _PersistenceBootstrapPortLogic:AcceptResetLoginWriteProof(rewrite_owner,proof) and witness.raw==old)
          proof.Resources.confirmedGeneration=witness.generation
          local chars=pending.snapshot.Characters;local charsBefore=chars.raw
          assert(_PersistenceBootstrapPortLogic:AcceptResetLoginWriteProof(rewrite_owner,proof))
          assert(witness.raw==updated and chars.raw==charsBefore)
          chars.target.PayloadJson=charsBefore..'unrelated'
          resetFault='OK';reset_tick()
          assert(not rewrite_manager.RequestReady and not pending.retryable and resetReads==1)
        ''')

    def test_runtime_finalization_failure_does_not_publish_witness_proof(self):
        self.lua.execute('''
          lockMode='UNKNOWN';lockDurable=true;rewrite_manager:LoadAndBootstrap()
          local accept=_PlayerBootstrapWorkflowSupportLogic.AcceptResetLoginWriteProof
          resetProofCalls=0
          _PlayerBootstrapWorkflowSupportLogic.AcceptResetLoginWriteProof=function(self,manager,proof)
            resetProofCalls=resetProofCalls+1;return accept(self,manager,proof)
          end
          _PersistenceResiliencePortLogic.FinalizeRuntimeContinuation=function()return {ok=false,code='SYNTHETIC_RUNTIME_UNAVAILABLE'}end
          lock_recover_write()
          assert(resetProofCalls==0 and rewrite_coordinator._T.pendingWriteRecovery~=nil)
          assert(not rewrite_manager.RequestReady and rewrite_manager._T.protectedShell)
        ''')


if __name__=='__main__':unittest.main()
