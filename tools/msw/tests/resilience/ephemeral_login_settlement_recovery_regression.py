"""Authored draft readers/claim boundaries; native IO is an isolated memory port."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class EphemeralLoginSettlementRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness(); self.lua = self.h.lua
        self.h.load_class('SharedEndgameStorageLogic', {'LoadUserJson'})
        self.h.load_class('PlayerRunStateComponent', {'PrepareRunClaim', 'Failure'})
        self.h.load_class('ExplorationSettlementServiceLogic', {'ClaimManual', 'SupportSimulateAutoSettleJob'})
        self.lua.execute('''
          draftCode=1000004;draftRaw='';draftReads=0;draftWrites=0;draftGrants=0
          _DataStorageService={GetUserDataStorage=function(_,profile)
            assert(profile=='draft-profile')
            return setmetatable({GetAndWait=function(_,key)
              assert(key=='draft:manual' or key=='draft:auto');draftReads=draftReads+1;return draftCode,draftRaw
            end},{__index=function()return function()draftWrites=draftWrites+1;error('unexpected draft mutation')end end})
          end}
          manual={schemaVersion=1,version=7,state='FINISHED_UNCLAIMED',run={schemaVersion=1,
            runId='manual-id',ownerProfileCode='draft-profile',storageModel='EPHEMERAL_RUN_V1',settlementDraftStorageKey='draft:manual'}}
          run=_PlayerRunStateComponent
          run.CreateWorkingCopy=function()return _MasterDataValueLogic:CopyValue(manual)end
          run.CreateEphemeralRuntimeWorkingCopy=function()return nil end
          run.Failure=function(_,code,version)return {ok=false,code=code,version=version,mutated=false}end
          local pending={BuildSupportHandle=function()return {}end}
          _PendingJobSupportLogic={SupportGetEphemeralAutoRuntime=function()return nil end}
          owner={PlayerComponent={ProfileCode='draft-profile'},GetComponent=function(_,name)
            if name=='script.PlayerRunStateComponent' then return run end
            if name=='script.PendingJobComponent' then return pending end
            return {}
          end}
          run.Entity=owner
          _PersistenceUnitOfWorkLogic={Begin=function()return {ok=true}end,Rollback=function()end,
            Commit=function()draftGrants=draftGrants+1;error('unreadable draft reached commit')end}
          auto={jobId='auto-id',storageModel='EPHEMERAL_RUN_V1',state='SIMULATING',version=9,
            settlementDraftStorageKey='draft:auto',transitionTrace={{state='SIMULATING'}}}
        ''')

    def test_actual_manual_reader_and_claim_keep_transient_native_reason_without_mutating_header(self):
        for code in (1000001,1000004,1000005,1000006):
            with self.subTest(code=code):
                self.lua.globals().draftCode=code
                self.lua.execute('''
                  local before=_HttpService:JSONEncode(manual)
                  local leaf=run:PrepareRunClaim('draft-profile','manual-id',7)
                  assert(not leaf.ok and leaf.nativeCode==draftCode and leaf.failureStage=='SETTLEMENT_DRAFT_READ')
                  local claimed=_ExplorationSettlementServiceLogic:ClaimManual(owner,'draft-profile','manual-id',7,'login-settle:manual-id')
                  assert(not claimed.ok and claimed.nativeCode==draftCode and claimed.failureStage=='SETTLEMENT_DRAFT_READ')
                  assert(_HttpService:JSONEncode(manual)==before and draftWrites==0 and draftGrants==0)
                ''')

    def test_actual_auto_draft_read_keeps_native_reason_and_claimable_identity(self):
        self.lua.execute('''
          local result=_ExplorationSettlementServiceLogic:SupportSimulateAutoSettleJob(owner,auto,8,0)
          assert(not result.ok and result.result.nativeCode==1000004 and result.result.failureStage=='SETTLEMENT_DRAFT_READ')
          assert(auto.jobId=='auto-id' and auto.state=='CLAIMABLE' and auto.version==8 and #auto.transitionTrace==0)
          assert(draftReads==1 and draftWrites==0 and draftGrants==0)
        ''')

    def test_missing_corrupt_and_unknown_format_drafts_are_deterministic_and_preserve_original(self):
        for code,raw in ((1000002,''),(0,''),(0,'broken'),(0,'{"schemaVersion":2}')):
            with self.subTest(code=code,raw=raw):
                self.lua.globals().draftCode=code;self.lua.globals().draftRaw=raw
                self.lua.execute('''
                  local before=_HttpService:JSONEncode(manual)
                  local result=run:PrepareRunClaim('draft-profile','manual-id',7)
                  assert(not result.ok and result.code=='SETTLEMENT_DRAFT_INVALID')
                  assert(result.nativeCode==draftCode and draftWrites==0 and draftGrants==0)
                  assert(_HttpService:JSONEncode(manual)==before)
                ''')




    def test_a23_terminal_draft_reader_accepts_same_bytes_after_current_read(self):
        import subprocess
        from mlua_test_harness import method_bodies,lower_compound_assignments,lower_continue
        relative='RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua'
        source=subprocess.check_output(['git','show','a23a64a6:'+relative],cwd=Path(__file__).resolve().parents[4]).decode('utf-8')
        params,body=next((params,body) for name,params,body in method_bodies(source) if name=='PrepareRunClaim')
        args=[param.strip().split()[-1] for param in params.split(',') if param.strip()]
        self.lua.globals().releasedPrepareRunClaim=self.lua.eval('function(self, '+', '.join(args)+')\n'+lower_continue(lower_compound_assignments(body))+'\nend')
        self.lua.execute('''
          manual.state='CLAIMED';manual.run.settlement={state='COMPLETE'}
          draftCode=0;draftRaw=_HttpService:JSONEncode({schemaVersion=1,runData=manual})
          local raw=draftRaw;local before=_HttpService:JSONEncode(manual)
          local current=run:PrepareRunClaim('draft-profile','manual-id',7)
          local released=releasedPrepareRunClaim(run,'draft-profile','manual-id',7)
          assert(current.ok and current.duplicate and released.ok and released.duplicate)
          assert(draftRaw==raw and _HttpService:JSONEncode(manual)==before and draftWrites==0 and draftGrants==0)
          assert(draftReads==2)
        ''')


class EphemeralLoginContinuationTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        import bootstrap_run_lock_recovery_regression as bootstrap
        bootstrap.BootstrapRunLockRecoveryTests.setUp(self)
        self.h.load_class('PlayerBootstrapLogic',{'RecoverEphemeralExplorationOnLogin'})
        self.h.load_class('PlayerRunStateComponent',{'PrepareRunClaim','IsEphemeralHeader'})
        self.h.load_class('SharedEndgameStorageLogic',{'LoadUserJson'})
        self.h.load_class('PersistenceUnitOfWorkLogic')
        self.lua.execute(r'''
          lockMode='OK';loginDraftFault=1000004;loginDraftReads=0;loginManualGrants=0;loginCleanup=0
          local manual={schemaVersion=1,version=7,state='FINISHED_UNCLAIMED',run={schemaVersion=1,
            runId='manual-login',ownerProfileCode='rewrite-profile',storageModel='EPHEMERAL_RUN_V1',
            settlementDraftStorageKey='draft:manual-login'}}
          rewrite_logical.ActiveRun=_HttpService:JSONEncode(manual)
          local encoded=_PersistencePayloadCodecLogic:EncodePayload(rewrite_logical.ActiveRun,_PersistenceDomainRegistryLogic:GetDescriptor('ActiveRun'))
          rewrite_durable.ActiveRun=encoded.storedJson;rewrite_original.ActiveRun=encoded.storedJson
          local run=rewrite_components['script.PlayerRunStateComponent'];local jobs=rewrite_components['script.PendingJobComponent']
          run.IsEphemeralHeader=_PlayerRunStateComponent.IsEphemeralHeader
          run.CreateEphemeralRuntimeWorkingCopy=function()return nil end
          run.PrepareRunClaim=_PlayerRunStateComponent.PrepareRunClaim
          run.Entity=rewrite_owner
          run.PrepareEphemeralDisconnectAbandon=function()loginCleanup=loginCleanup+1;return {ok=true,changed=false}end
          run.RestorePayload=function(self,raw)self.PayloadJson=raw end
          jobs.RestorePayload=function(self,raw)self.PayloadJson=raw end
          jobs.BuildSupportHandle=function(self)return {target=self}end
          _PendingJobSupportLogic={SupportIsEphemeralAutoHeader=function(_,job)return job.storageModel=='EPHEMERAL_RUN_V1'end,
            SupportPrepareEphemeralDisconnectAbandon=function()return {ok=true,changed=false}end}
          _LeagueApplicationSupportLogic={SettleMatch=function()return {ok=true}end,ResolveEntryAfterAbandon=function()return {ok=true}end}
          local storage=rewrite_storages['rewrite-profile']
          storage.GetAndWait=function(_,key)
            assert(key=='draft:manual-login');loginDraftReads=loginDraftReads+1
            if loginDraftFault~=0 then return loginDraftFault,nil end
            return 0,_HttpService:JSONEncode({schemaVersion=1,runData=manual})
          end
          _ExplorationSettlementServiceLogic={ClaimManual=function(_,owner,profile,id,version,action)
            assert(id=='manual-login' and action=='login-settle:manual-login')
            -- The authored claim leaf owns infrastructure/format rejection. The successful grant is an explicit port.
            if loginDraftFault~=0 then return run:PrepareRunClaim(profile,id,version)end
            loginDraftReads=loginDraftReads+1;loginManualGrants=loginManualGrants+1
            local data=run:GetData();data.state='CLAIMED';run:RestorePayload(_HttpService:JSONEncode(data))
            return {ok=true}
          end}
          _AccountLoginHookRegistryLogic:RegisterOrdered('EPHEMERAL_EXPLORATION',50,function(owner)
            return _PlayerBootstrapLogic:RecoverEphemeralExplorationOnLogin(owner)
          end)
          loginTimers={};local nextId=1000
          _TimerService.SetTimerOnce=function(_,callback,delay)nextId=nextId+1;loginTimers[nextId]={callback=callback,delay=delay};return nextId end
          _TimerService.ClearTimer=function(_,id)loginTimers[id]=nil end
          function login_recover()
            local id=rewrite_coordinator.RecoveryTimerId;local item=loginTimers[id];assert(item,'missing settlement timer')
            loginTimers[id]=nil;_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+item.delay;item.callback()
          end
        ''')

    def test_transient_draft_read_keeps_independent_play_then_resumes_only_original_hook(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and not rewrite_manager._T.protectedShell and rewrite_kicks==0)
          assert(loginDraftReads==1 and loginManualGrants==0 and loginCleanup==0)
          local progress=rewrite_manager._T.bootstrapHookProgress
          assert(progress.deferred.EPHEMERAL_EXPLORATION and not progress.completed.EPHEMERAL_EXPLORATION)
          assert(not rewrite_coordinator:CanWriteDomains({'ActiveRun','Characters','PendingJobs'}))
          assert(rewrite_coordinator:CanWriteDomains({'Resources'}) and rewrite_hooks==4 and lockReset==1)
          local resources=rewrite_components['script.PlayerResourceComponent'];resources.PayloadJson=resources.PayloadJson..' '
          local independent=resources.PayloadJson;loginDraftFault=0;login_recover()
          assert(rewrite_manager.RequestReady and loginManualGrants==1 and loginCleanup==1 and loginDraftReads==2)
          assert(progress.completed.EPHEMERAL_EXPLORATION and not progress.deferred.EPHEMERAL_EXPLORATION)
          assert(rewrite_coordinator:CanWriteDomains({'ActiveRun','Characters','PendingJobs'}))
          assert(resources.PayloadJson==independent and rewrite_hooks==4 and lockReset==1 and lockReconciles==1)
        ''')

    def test_quota_read_backoff_and_off_keep_claim_barrier_without_blocking_other_login_hooks(self):
        self.lua.execute('''
          loginDraftFault=1000005;rewrite_manager:LoadAndBootstrap()
          local pending=rewrite_coordinator._T.pendingBusinessContinuations.BOOTSTRAP_HOOKS
          assert(loginTimers[rewrite_coordinator.RecoveryTimerId].delay>=60 and rewrite_manager.RequestReady)
          lockFlags=false;loginDraftFault=0;login_recover()
          assert(loginDraftReads==1 and loginManualGrants==0 and rewrite_manager.RequestReady)
          assert(rewrite_coordinator._T.pendingBusinessContinuations.BOOTSTRAP_HOOKS==pending)
          lockFlags=true;_PersistenceRecoverySupportLogic:ScheduleWriteRecovery(rewrite_coordinator:BuildPersistenceContext());login_recover()
          assert(loginManualGrants==1 and loginCleanup==1 and rewrite_hooks==4)
        ''')

    def test_missing_draft_preserves_original_and_never_enters_abandon_or_retry_loop(self):
        self.lua.execute('''
          loginDraftFault=1000002;rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and not rewrite_manager._T.protectedShell)
          local pending=rewrite_coordinator._T.pendingBusinessContinuations.BOOTSTRAP_HOOKS
          assert(pending.requiresRepair and rewrite_coordinator.RecoveryTimerId==0)
          assert(loginDraftReads==1 and loginManualGrants==0 and loginCleanup==0)
          assert(rewrite_components['script.PlayerRunStateComponent']:GetData().run.settlementDraftStorageKey=='draft:manual-login')
          assert(not rewrite_coordinator:CanWriteDomains({'ActiveRun'}) and rewrite_hooks==4 and rewrite_kicks==0)
        ''')

    def test_foreign_run_witness_never_claims_or_abandons_the_replacement(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          local run=rewrite_components['script.PlayerRunStateComponent'];local data=run:GetData()
          data.run.runId='foreign-run';run:RestorePayload(_HttpService:JSONEncode(data))
          loginDraftFault=0;login_recover()
          assert(rewrite_manager.RequestReady and loginManualGrants==0 and loginCleanup==0 and loginDraftReads==1)
          assert(rewrite_coordinator._T.pendingBusinessContinuations.BOOTSTRAP_HOOKS.requiresRepair)
          assert(not rewrite_coordinator:CanWriteDomains({'ActiveRun'}))
        ''')


    def test_login_settlement_unknown_write_uses_frozen_transaction_before_hook_resumption(self):
        self.lua.execute('''
          loginDraftFault=0
          local run=rewrite_components['script.PlayerRunStateComponent']
          local resources=rewrite_components['script.PlayerResourceComponent']
          resources.RestorePayload=function(self,raw)self.PayloadJson=raw end
          resources.PrepareForPersistence=function()end -- synthetic wallet policy; actual UoW/coordinator still submit and reconcile
          _ExplorationSettlementServiceLogic.ClaimManual=function(_,owner,profile,id,version,action)
            loginManualGrants=loginManualGrants+1
            local unit=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=run,domainKey='ActiveRun'},{target=resources,domainKey='Resources'}})
            assert(unit.ok)
            local data=run:GetData();data.state='CLAIMED';data.version=8;run:RestorePayload(_HttpService:JSONEncode(data))
            local wallet=resources:GetData();wallet.fixtureGrant=73;resources:RestorePayload(_HttpService:JSONEncode(wallet))
            lockMode='UNKNOWN'
            local result=_PersistenceUnitOfWorkLogic:Commit(unit,{reason='SETTLEMENT_ACK',forceSave=false})
            return {ok=result.ok,code=result.code}
          end
          rewrite_manager:LoadAndBootstrap()
          local held=rewrite_coordinator._T.pendingWriteRecovery
          assert(rewrite_manager.RequestReady and held and held.bootstrapSettlement and not rewrite_manager.UnsafeSession)
          assert(loginManualGrants==1 and loginCleanup==0 and rewrite_hooks==4 and lockReset==1)
          assert(not rewrite_coordinator:CanWriteDomains({'Resources','ActiveRun'}))
          lock_recover_write()
          assert(rewrite_coordinator._T.pendingWriteRecovery==nil and resources:GetData().fixtureGrant==73)
          _PersistenceRecoverySupportLogic:ResumeBusinessContinuation(rewrite_coordinator:BuildPersistenceContext(),'BOOTSTRAP_HOOKS')
          assert(loginManualGrants==1 and loginCleanup==1 and rewrite_hooks==4 and lockReset==1)
          assert(rewrite_coordinator:CanWriteDomains({'Resources','ActiveRun'}) and rewrite_manager.RequestReady)
        ''')



    def test_healthy_login_claim_does_not_create_recovery_or_repeat_normal_storage_work(self):
        self.lua.execute('''
          loginDraftFault=0;rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and loginManualGrants==1 and loginDraftReads==1 and loginCleanup==1)
          assert(rewrite_coordinator._T.pendingBusinessContinuations==nil or next(rewrite_coordinator._T.pendingBusinessContinuations)==nil)
          assert(rewrite_coordinator.RecoveryTimerId==0 and lockWrites==1 and rewrite_reads==1 and rewrite_hooks==4)
        ''')

    def test_closing_owner_never_claims_or_clears_its_existing_dependency_barrier(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap();local pending=rewrite_coordinator._T.pendingBusinessContinuations.BOOTSTRAP_HOOKS
          rewrite_coordinator.Closing=true;loginDraftFault=0;login_recover()
          assert(loginDraftReads==1 and loginManualGrants==0 and loginCleanup==0)
          assert(rewrite_coordinator._T.pendingBusinessContinuations.BOOTSTRAP_HOOKS==pending)
          assert(not rewrite_coordinator:CanWriteDomains({'ActiveRun'}) and rewrite_kicks==0)
        ''')

    def test_completed_manual_claim_is_not_repeated_when_a_later_auto_draft_recovers(self):
        self.lua.execute('''
          autoLoginClaims=0;autoLoginGrants=0
          local run=rewrite_components['script.PlayerRunStateComponent'];local jobs=rewrite_components['script.PendingJobComponent']
          _ExplorationSettlementServiceLogic.ClaimManual=function()
            loginManualGrants=loginManualGrants+1;local data=run:GetData();data.state='CLAIMED';run:RestorePayload(_HttpService:JSONEncode(data));return {ok=true}
          end
          local encoded=_PersistencePayloadCodecLogic:EncodePayload(_HttpService:JSONEncode({schemaVersion=1,jobs={auto={
            jobId='auto-login',version=9,storageModel='EPHEMERAL_RUN_V1',state='CLAIMABLE',
            settlementDraftStorageKey='draft:auto-login',snapshot={squadId='squad-login'}}}}),_PersistenceDomainRegistryLogic:GetDescriptor('PendingJobs'))
          rewrite_durable.PendingJobs=encoded.storedJson;rewrite_original.PendingJobs=encoded.storedJson
          _ExplorationSettlementServiceLogic.ClaimAuto=function(_,owner,squad,id,action)
            autoLoginClaims=autoLoginClaims+1;assert(squad=='squad-login' and id=='auto-login' and action=='login-settle:auto-login')
            if loginDraftFault~=0 then return {ok=false,code='SETTLEMENT_DRAFT_LOAD_FAILED',nativeCode=loginDraftFault,failureStage='SETTLEMENT_DRAFT_READ'}end
            autoLoginGrants=autoLoginGrants+1;local data=jobs:GetData();data.jobs.auto.state='SETTLEMENT';jobs:RestorePayload(_HttpService:JSONEncode(data));return {ok=true}
          end
          rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and loginManualGrants==1 and autoLoginClaims==1 and autoLoginGrants==0 and loginCleanup==0)
          loginDraftFault=0;login_recover()
          assert(loginManualGrants==1 and autoLoginClaims==2 and autoLoginGrants==1 and loginCleanup==1)
          assert(rewrite_manager.RequestReady and rewrite_hooks==4 and lockReset==1)
        ''')



    def test_proven_lazy_ready_write_advances_only_same_job_witness_before_auto_retry(self):
        self.lua.execute('''
          loginDraftFault=0;autoCalls=0;autoGrants=0
          local run=rewrite_components['script.PlayerRunStateComponent'];local jobs=rewrite_components['script.PendingJobComponent']
          local encoded=_PersistencePayloadCodecLogic:EncodePayload(_HttpService:JSONEncode({schemaVersion=1,jobs={auto={
            jobId='auto-login',version=9,storageModel='EPHEMERAL_RUN_V1',state='CLAIMABLE',
            settlementDraftStorageKey='draft:auto-login',snapshot={squadId='squad-login'}}}}),_PersistenceDomainRegistryLogic:GetDescriptor('PendingJobs'))
          rewrite_durable.PendingJobs=encoded.storedJson;rewrite_original.PendingJobs=encoded.storedJson
          _ExplorationSettlementServiceLogic.ClaimAuto=function(_,owner,squad,id,action)
            autoCalls=autoCalls+1
            if autoCalls>1 then
              autoGrants=autoGrants+1;local data=jobs:GetData();data.jobs.auto.state='SETTLEMENT'
              jobs:RestorePayload(_HttpService:JSONEncode(data));return {ok=true}
            end
            local unit=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=jobs,domainKey='PendingJobs'}});assert(unit.ok)
            local data=jobs:GetData();data.jobs.auto.version=10;jobs:RestorePayload(_HttpService:JSONEncode(data))
            lockMode='UNKNOWN';local committed=_PersistenceUnitOfWorkLogic:Commit(unit,{reason='AUTO_LAZY_READY',forceSave=false})
            return {ok=false,code=committed.code}
          end
          rewrite_manager:LoadAndBootstrap()
          local hooks=rewrite_coordinator._T.pendingBusinessContinuations.BOOTSTRAP_HOOKS
          assert(rewrite_manager.RequestReady and rewrite_coordinator._T.pendingWriteRecovery and autoCalls==1)
          assert(hooks.settlementClaims['AUTO:auto-login'].version==9)
          lock_recover_write()
          assert(hooks.settlementClaims['AUTO:auto-login'].version==10 and jobs:GetData().jobs.auto.version==10)
          _PersistenceRecoverySupportLogic:ResumeBusinessContinuation(rewrite_coordinator:BuildPersistenceContext(),'BOOTSTRAP_HOOKS')
          assert(autoCalls==2 and autoGrants==1 and loginManualGrants==1 and loginCleanup==1)
          assert(rewrite_coordinator:CanWriteDomains({'PendingJobs','ActiveRun'}) and rewrite_manager.RequestReady)
        ''')



    def test_deferred_settlement_event_keeps_actual_login_counter_successful(self):
        self.h.load_class('ResilienceReportLogic',{'Record','RecordCounter'})
        self.lua.execute('''
          _UtcSchedulePolicyLogic={NowUtcMs=function()return 1792412935837 end}
          rewrite_manager:LoadAndBootstrap()
          local counters=_ResilienceReportLogic._T.counters
          assert(rewrite_manager.RequestReady and counters['login_attempted:LOGIN_BOOTSTRAP'].value==1)
          assert(counters['login_succeeded:LOGIN_BOOTSTRAP'].value==1 and counters['login_failed:LOGIN_BOOTSTRAP']==nil)
          assert(counters['auto_action:LOAD_FAILED'].value>=1)
          loginDraftFault=0;login_recover()
          assert(counters['login_succeeded:LOGIN_BOOTSTRAP'].value==1 and counters['login_failed:LOGIN_BOOTSTRAP']==nil)
          assert(counters['auto_action:ISOLATION_RELEASED'].value>=1)
        ''')


if __name__=='__main__': unittest.main()
