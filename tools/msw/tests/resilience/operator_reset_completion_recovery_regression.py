"""Actual RESET Finish + bootstrap retry; storage/auth/backup ports stay in memory."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import operator_reset_login_recovery_regression as base


class OperatorResetCompletionRecoveryTests(unittest.TestCase):
    def setUp(self):
        base.OperatorResetLoginRecoveryTests.setUp(self)
        self.lua.globals()._OperatorAccountResetLogic.Finish=None
        self.h.load_class('OperatorAccountResetLogic',{'OnAccountLogin','GetPolicy','Finish','BuildCompletionProof',
            'ResumeCompletion','CompletionFailure','ObserveCleanupFailure','VerifySharedCleanup',
            'PurgeMarketObserved','PurgeMailQueueObserved','RetireDiamondRosterObserved','BackupShared','BackupMode'})
        self.h.load_class('OperatorAccountResetScopeLogic',{'ScopeSet'})
        self.h.load_class('OperatorAccountAuditStorageLogic',{'Append','ReadKey','EventKey'})
        self.h.load_class('OperatorOperationStorageLogic',{'Name','InboxKey','JobKey','Read','ReadInbox','IsSupportedRecordForKey','Transition'})
        self.lua.execute(r'''
          resetFault='OK';resetHasJob=true;finishFault='MAIL_READ';finishNative=1000004
          finishQueueReads=0;finishAuditReads=0;finishAuditWrites=0;finishJobWrites=0;finishAuthority=0;finishUnlinks=0
          finishApplied=0;finishRefunded=0;finishNow=1000;finishAuditRaw=nil
          finishJob={kind='DE_OPERATOR_OPERATION',schemaVersion=1,id='reset-fixture',action='RESET_ACCOUNT',
            actorProfileCode='opsactor',targetProfileCode='rewrite-profile',state='SHARED_CLEANUP_PENDING',
            revision=2,plan={resetEpoch=2,scopes={'MAIL'}},shared={userId='rewrite-user'}}
          finishReceipt={kind='DE_OPERATOR_RECEIPT',operationId='reset-fixture',effectKind='RESET',
            ownerProfileCode='rewrite-profile',actorProfileCode='opsactor',resetEpochBefore=2,resetEpoch=3,
            scopes={'MAIL'},backupId='frozen-backup',backupMode='COLLECTOR',sharedUserId='rewrite-user'}
          finishReceiptRaw=_HttpService:JSONEncode(finishReceipt);finishJobRaw=_HttpService:JSONEncode(finishJob)
          rewrite_owner.PlayerComponent.UserId='rewrite-user'
          local persistedCore=_HttpService:JSONDecode(rewrite_logical.PlayerCore);persistedCore.resetEpoch=3
          rewrite_logical.PlayerCore=_HttpService:JSONEncode(persistedCore)
          rewrite_durable.PlayerCore=_PersistenceDomainRegistryLogic:EncodePayloads({PlayerCore=rewrite_logical.PlayerCore}).values.PlayerCore
          local core=rewrite_components['script.PlayerCoreDataComponent'];local readCore=core.GetData
          core.GetData=function(self)local data=readCore(self);if finishEpoch~=nil then data.resetEpoch=finishEpoch end;return data end
          _OperatorAccountResetLogic.PreparationPort={requireStoredActor=function(_,job)
            finishAuthority=finishAuthority+1;return {ok=not finishForbidden,code='OPERATOR_FORBIDDEN'}end}
          _OperatorAccountResetLogic.ApplyAccount=function()finishApplied=finishApplied+1;error('committed reset repeated')end
          _OperatorAccountResetLogic.Execute=function()error('committed reset executed again')end
          local oldRead=_SharedStorageLogic.Get
          _SharedStorageLogic.Get=function(self,name,key)
            if key=='op:reset-fixture' then
              resetReads=resetReads+1
              if finishFault=='JOB_READ' then return {ok=false,code='READ_FAILED',nativeCode=finishNative}end
              return {ok=true,value=finishJobRaw}
            end
            return oldRead(self,name,key)
          end
          _SharedStorageLogic.CompareAndSwap=function(_,name,key,expected,raw)
            assert(key=='op:reset-fixture' and expected==finishJobRaw)
            finishJobWrites=finishJobWrites+1
            if finishFault=='JOB_LOST_ACK' then finishJobRaw=raw;return {ok=false,nativeCode=finishNative,retryable=false}end
            if finishFault=='JOB_REJECT' then return {ok=false,nativeCode=finishNative,retryable=false}end
            finishJobRaw=raw;return {ok=true}
          end
          _OperatorOperationStorageLogic.UnlinkInbox=function()finishUnlinks=finishUnlinks+1;return {ok=true}end
          _OperatorOperationReceiptStorageLogic.ReadRaw=function(_,profile,key)
            receiptReads=receiptReads+1
            if finishFault=='RECEIPT_READ' then return {nativeCode=finishNative}end
            return {nativeCode=0,value=finishReceiptRaw}
          end
          _PersonalMailQueueStorageLogic={StorageName='fixture-mail',LoadState=function()
            finishQueueReads=finishQueueReads+1
            if finishFault=='MAIL_READ' then return {ok=false,code='MAIL_UNAVAILABLE',nativeCode=finishNative}end
            if finishFault=='MAIL_INVALID' then return {ok=false,code='QUEUE_INVALID'}end
            return {ok=true,raw='',data={deliveries={}}}
          end}
          _OperatorProfileCodeLogic={IsValid=function()return true end}
          _OperatorAccountFieldCatalogLogic.AuditEventBytes=function()return 30000 end
          _SharedStorageLogic.MissingCode=function()return 1000002 end
          _UtcSchedulePolicyLogic.NowUtcMs=function()finishNow=finishNow+1;return finishNow end
          local accountStorage=_DataStorageService.GetUserDataStorage
          _DataStorageService.GetUserDataStorage=function(self,profile)
            if profile~='opsactor' then return accountStorage(self,profile) end
            return {GetAndWait=function(_,key)
              finishAuditReads=finishAuditReads+1
              if finishFault=='AUDIT_READ' then return finishNative,nil end
              return finishAuditRaw and 0 or 1000002,finishAuditRaw
            end,SetByInfoAndWait=function(_,info,raw)
              finishAuditWrites=finishAuditWrites+1
              if finishFault=='AUDIT_REJECT' then return finishNative end
              finishAuditRaw=raw
              if finishFault=='AUDIT_LOST_ACK' then finishFault='AUDIT_READ';return finishNative end
              return 0
            end}
          end
        ''')

    def test_transient_mail_cleanup_resumes_actual_finish_with_same_receipt_and_no_account_reset(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          local pending=rewrite_manager._T.pendingResetLogin
          assert(not rewrite_manager.RequestReady and pending.retryable and pending.completion.operationId=='reset-fixture')
          assert(finishQueueReads==1 and finishAuditWrites==0 and finishJobWrites==1 and finishAuthority==0)
          finishFault='OK';reset_tick()
          assert(rewrite_manager.RequestReady and finishApplied==0 and earlyReward==1 and rewrite_hooks==4)
          assert(finishAuthority==1 and finishQueueReads==3 and finishAuditWrites==1 and finishJobWrites==2)
          assert(_HttpService:JSONDecode(finishJobRaw).state=='COMPLETED' and rewrite_kicks==0)
        ''')

    def test_audit_lost_ack_reuses_exact_frozen_record_and_never_rewrites_private_account(self):
        self.lua.execute('''
          finishFault='AUDIT_LOST_ACK';rewrite_manager:LoadAndBootstrap()
          local pending=rewrite_manager._T.pendingResetLogin
          assert(pending.retryable and pending.completion.auditRecord and finishAuditWrites==1)
          local raw=finishAuditRaw;local account=rewrite_components['script.PlayerCoreDataComponent'].PayloadJson
          finishFault='OK';reset_tick()
          assert(rewrite_manager.RequestReady and finishAuditWrites==1 and finishAuditRaw==raw)
          assert(finishApplied==0 and earlyReward==1 and rewrite_hooks==4)
          assert(rewrite_components['script.PlayerCoreDataComponent'].PayloadJson==account)
        ''')

    def test_completed_job_lost_ack_is_observed_without_repeating_cleanup_or_audit(self):
        self.lua.execute('''
          finishFault='JOB_LOST_ACK';rewrite_manager:LoadAndBootstrap()
          assert(not rewrite_manager.RequestReady and rewrite_manager._T.pendingResetLogin.retryable)
          local queue,audit,writes=finishQueueReads,finishAuditWrites,finishJobWrites
          finishFault='OK';reset_tick()
          assert(rewrite_manager.RequestReady and finishApplied==0 and earlyReward==1)
          assert(finishQueueReads==queue and finishAuditWrites==audit and finishJobWrites==writes and finishAuthority==1)
        ''')

    def test_same_job_proof_survives_an_intermediate_read_failure(self):
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap();local proof=rewrite_manager._T.pendingResetLogin.completion
          finishFault='RECEIPT_READ';reset_tick()
          assert(not rewrite_manager.RequestReady and rewrite_manager._T.pendingResetLogin.completion==proof)
          finishFault='OK';reset_tick()
          assert(rewrite_manager.RequestReady and finishAuthority==1 and finishApplied==0 and earlyReward==1)
        ''')

    def test_receipt_actor_epoch_or_plan_change_never_restarts_cleanup(self):
        for boundary in ('RECEIPT','ACTOR','EPOCH','SCOPES','AUTHORITY'):
            with self.subTest(boundary=boundary):
                self.setUp();self.lua.globals().finishBoundary=boundary
                self.lua.execute('''
                  rewrite_manager:LoadAndBootstrap();finishFault='OK'
                  local writes=finishJobWrites
                  if finishBoundary=='RECEIPT' then finishReceiptRaw=finishReceiptRaw..' ' end
                  if finishBoundary=='ACTOR' then local job=_HttpService:JSONDecode(finishJobRaw);job.actorProfileCode='foreign';finishJobRaw=_HttpService:JSONEncode(job)end
                  if finishBoundary=='EPOCH' then finishEpoch=4 end
                  if finishBoundary=='SCOPES' then local job=_HttpService:JSONDecode(finishJobRaw);job.plan.scopes={'MAIL','MARKET'};finishJobRaw=_HttpService:JSONEncode(job)end
                  if finishBoundary=='AUTHORITY' then finishForbidden=true end
                  reset_tick()
                  assert(not rewrite_manager.RequestReady and rewrite_manager._T.protectedShell)
                  assert(not rewrite_manager._T.pendingResetLogin.retryable and rewrite_manager.LoadRetryTimerId==0)
                  assert(finishQueueReads==1 and finishApplied==0 and finishJobWrites==writes and finishAuditWrites==0)
                ''')

    def test_deterministic_cleanup_and_audit_conflict_keep_protection_without_retry(self):
        for fault in ('MAIL_INVALID','AUDIT_CONFLICT'):
            with self.subTest(fault=fault):
                self.setUp();self.lua.globals().finishFault=fault
                self.lua.execute('''
                  if finishFault=='AUDIT_CONFLICT' then finishAuditRaw='foreign-audit-record' end
                  rewrite_manager:LoadAndBootstrap()
                  assert(not rewrite_manager.RequestReady and not rewrite_manager._T.pendingResetLogin.retryable)
                  assert(rewrite_manager.LoadRetryTimerId==0 and finishAuditWrites==0 and finishApplied==0 and rewrite_kicks==0)
                ''')

    def test_quota_cleanup_off_and_owner_closing_keep_existing_fence(self):
        self.lua.execute('''
          finishNative=1000005;rewrite_manager:LoadAndBootstrap()
          assert(resetTimers[rewrite_manager.LoadRetryTimerId].delay>=60)
          local proof=rewrite_manager._T.pendingResetLogin.completion
          lockFlags=false;finishFault='OK';reset_tick()
          assert(not rewrite_manager.RequestReady and finishQueueReads==1 and finishAuthority==0)
          lockFlags=true;rewrite_coordinator.Closing=true
          rewrite_manager:ScheduleProtectedReadRetry();assert(rewrite_manager.LoadRetryTimerId==0)
          assert(rewrite_manager._T.pendingResetLogin.completion==proof and finishApplied==0)
        ''')


    def prepare_diamond(self):
        self.h.load_class('DiamondLeagueRosterStorageLogic',{'PreparePublication','SubmitPublication','ConfirmPublication'})
        self.lua.execute(r'''
          finishFault='OK';diamondFault='BODY_LOST_ACK';diamondReads=0;diamondSets=0;diamondCas=0;diamondIndices=0;diamondBackups=0
          finishJob.plan.scopes={'LEAGUE'};finishJob.shared={publicOwnerId='fixture-public',diamondVersion=4}
          finishReceipt.scopes={'LEAGUE'};finishReceipt.sharedPublicOwnerId='fixture-public';finishReceipt.sharedDiamondVersion=4
          finishJobRaw=_HttpService:JSONEncode(finishJob);finishReceiptRaw=_HttpService:JSONEncode(finishReceipt)
          diamondRaw=_HttpService:JSONEncode({snapshotId='snapshot:diamond:fixture-public',publicOwnerId='fixture-public',version=4,active=true})
          _SharedEndgameStorageLogic={IsDurableRelease=function()return true end,EnsurePolicy=function()return true end,
            ValidatePublicPayload=function(_,snapshot)return {ok=true,snapshot=snapshot,raw=_HttpService:JSONEncode(snapshot)}end}
          _AsyncSnapshotLogic={Publish=function(_,facts,now,duration,version)
            return {publicOwnerId=facts.publicOwnerId,version=version,combatants={},power=0}end}
          _OperatorAccountResetLogic.BackupShared=function(_,job,phase,shared)
            assert(job.id=='reset-fixture' and phase=='DIAMOND_RETIRE' and shared.diamondRoster==diamondRaw)
            diamondBackups=diamondBackups+1;return {ok=true}
          end
          local priorShared=_SharedStorageLogic.Get
          _SharedStorageLogic.Get=function(self,name,key)
            if key=='snapshot:diamond:fixture-public' then return {ok=true,value=diamondRaw}end
            return priorShared(self,name,key)
          end
          local native={SetByInfoAndWait=function(_,info,raw)
            diamondSets=diamondSets+1
            if diamondFault=='BODY_REJECT' then return 1000005 end
            if diamondFault~='BODY_DELAYED' then diamondRaw=raw end
            if diamondFault=='BODY_LOST_ACK' or diamondFault=='BODY_DELAYED' then return 1000001 end
            return 0
          end,GetAndWait=function()
            diamondReads=diamondReads+1
            if diamondFault=='READ_QUOTA' then return 1000005,nil end
            return 0,diamondRaw
          end,UpdateByInfoAndWait=function(_,info,expected,raw)
            assert(expected==diamondRaw);diamondCas=diamondCas+1;diamondRaw=raw;return 0
          end}
          _EndgameSnapshotStorageLogic={GetSnapshotStorage=function()return native end,
            CommitPowerIndex=function(_,name,key,indexValue,attempts)
              diamondIndices=diamondIndices+1;assert(indexValue==0 and attempts==1)
              if diamondFault=='INDEX_QUOTA' then return {ok=false,code='SNAPSHOT_INDEX_SAVE_1000005',nativeCode=1000005}end
              return {ok=true}
            end}
        ''')

    def test_diamond_lost_body_ack_uses_exact_frozen_publication_and_index_only(self):
        self.prepare_diamond()
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap()
          local proof=rewrite_manager._T.pendingResetLogin.completion
          assert(proof.diamondPublication.phase=='BODY_UNKNOWN' and diamondSets==1 and diamondIndices==0)
          local frozen=proof.diamondPublication.raw;diamondFault='OK';reset_tick()
          assert(rewrite_manager.RequestReady and diamondRaw==frozen and diamondSets==1 and diamondReads==1)
          assert(diamondIndices==1 and diamondCas==0 and diamondBackups==1 and finishApplied==0)
        ''')

    def test_diamond_delayed_body_never_republishes_until_same_bytes_are_observed(self):
        self.prepare_diamond()
        self.lua.execute('''
          diamondFault='BODY_DELAYED';rewrite_manager:LoadAndBootstrap()
          local proof=rewrite_manager._T.pendingResetLogin.completion;local frozen=proof.diamondPublication.raw
          diamondFault='OK';reset_tick();reset_tick()
          assert(not rewrite_manager.RequestReady and diamondSets==1 and diamondCas==0 and diamondIndices==0)
          diamondRaw=frozen;reset_tick()
          assert(rewrite_manager.RequestReady and diamondSets==1 and diamondIndices==1 and diamondBackups==1)
        ''')

    def test_diamond_proven_quota_rejection_uses_guarded_cas_and_index_quota_rewrites_no_body(self):
        for fault in ('BODY_REJECT','INDEX_QUOTA'):
            with self.subTest(fault=fault):
                self.setUp();self.prepare_diamond();self.lua.globals().diamondFault=fault
                self.lua.execute('''
                  rewrite_manager:LoadAndBootstrap();assert(resetTimers[rewrite_manager.LoadRetryTimerId].delay>=60)
                  diamondFault='OK';reset_tick()
                  assert(rewrite_manager.RequestReady and diamondSets==1 and diamondBackups==1 and finishApplied==0)
                ''')
                self.assertEqual(self.lua.globals().diamondCas,1 if fault=='BODY_REJECT' else 0)

    def test_healthy_diamond_keeps_one_body_and_one_index_write_without_confirmation_read(self):
        self.prepare_diamond()
        self.lua.execute('''
          diamondFault='OK';rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and diamondSets==1 and diamondIndices==1 and diamondReads==0 and diamondCas==0)
          assert(finishApplied==0 and rewrite_manager._T.pendingResetLogin==nil)
        ''')

    def test_previous_matching_result_audit_is_verified_without_rewriting_or_assuming_foreign_success(self):
        self.lua.execute('''
          finishFault='OK'
          finishAuditRaw=_HttpService:JSONEncode({kind='DE_OPERATOR_AUDIT',schemaVersion=1,profileCode='opsactor',
            operationId='reset-fixture',phase='RESULT',action='RESET_ACCOUNT',effectState='COMMITTED',resetEpoch=3,
            backup={id='frozen-backup',mode='COLLECTOR'},scopes={'MAIL'},targetReceiptKey='opsreceipt:v1:reset-fixture:RESET',atUtcMs=20})
          rewrite_manager:LoadAndBootstrap()
          assert(rewrite_manager.RequestReady and finishAuditWrites==0 and finishApplied==0 and finishAuditReads==2)
        ''')



    def test_market_cas_lost_ack_does_not_duplicate_bidder_refund(self):
        self.h.load_class('OperatorAccountResetScopeLogic',{'PurgeMarket','MarketFootprint'})
        self.lua.execute('''
          finishFault='OK';marketCas=0;marketRefunds=0
          finishJob.plan.scopes={'MARKET'};finishJob.shared={};finishReceipt.scopes={'MARKET'}
          finishJobRaw=_HttpService:JSONEncode(finishJob);finishReceiptRaw=_HttpService:JSONEncode(finishReceipt)
          local market={version=4,listings={one={state='BIDDING',sellerProfileCode='rewrite-profile',
            currentBidderProfileCode='other-user',currentBid=10,version=1,character={id='owned'}}},refunds={}}
          _TransferMarketLogic={NormalizeState=function(_,state)return state end,AddRefund=function(_,state,profile,id,amount)
            marketRefunds=marketRefunds+1;state.refunds[profile]=state.refunds[profile] or {};table.insert(state.refunds[profile],{listingId=id,amount=amount})end}
          _TransferMarketStorageLogic={LoadState=function()return {ok=true,state=market,token=market.version}end,
            CompareAndSwapRecovery=function(_,token,state)
              assert(token==market.version);marketCas=marketCas+1;market=state
              return {ok=false,code='MARKET_UNKNOWN',nativeCode=1000001}
            end}
          _OperatorAccountResetLogic.BackupShared=function()return {ok=true}end
          rewrite_manager:LoadAndBootstrap()
          assert(not rewrite_manager.RequestReady and marketCas==1 and marketRefunds==1)
          reset_tick()
          assert(rewrite_manager.RequestReady and marketCas==1 and marketRefunds==1 and finishApplied==0)
          assert(#market.refunds['other-user']==1 and market.refunds['other-user'][1].amount==10)
        ''')

    def test_mail_queue_lost_ack_rechecks_current_queue_and_preserves_delivery_receipts(self):
        self.lua.execute('''
          finishFault='OK';mailCas=0
          local queue={revision=1,deliveries={{id='pending'}},receipts={delivered=true}}
          local raw=_HttpService:JSONEncode(queue)
          _PersonalMailQueueStorageLogic.LoadState=function()return {ok=true,raw=raw,key='rewrite-user',data=_HttpService:JSONDecode(raw)}end
          _PersonalMailQueueStorageLogic.EncodeState=function(_,state)return _HttpService:JSONEncode(state)end
          _OperatorAccountResetLogic.BackupShared=function()return {ok=true}end
          local priorCas=_SharedStorageLogic.CompareAndSwap
          _SharedStorageLogic.CompareAndSwap=function(self,name,key,expected,value)
            if name~='fixture-mail' then return priorCas(self,name,key,expected,value)end
            assert(expected==raw);mailCas=mailCas+1;raw=value
            return {ok=false,code='STORAGE_UPDATE_FAILED',nativeCode=1000001,retryable=true}
          end
          rewrite_manager:LoadAndBootstrap()
          assert(not rewrite_manager.RequestReady and mailCas==1)
          reset_tick()
          assert(rewrite_manager.RequestReady and mailCas==1 and finishApplied==0)
          assert(_HttpService:JSONDecode(raw).receipts.delivered and #_HttpService:JSONDecode(raw).deliveries==0)
        ''')



    def test_full_successful_cleanup_recheck_cost_includes_actual_terminal_inbox_pruning(self):
        self.lua.globals()._OperatorOperationStorageLogic.UnlinkInbox=None
        self.h.load_class('OperatorOperationStorageLogic',{'UnlinkInbox','ProvenTerminal'})
        self.lua.execute('''
          local previousRead=_SharedStorageLogic.Get;local previousCas=_SharedStorageLogic.CompareAndSwap
          local inboxRaw=nil;finishInboxWrites=0
          _SharedStorageLogic.Get=function(self,name,key)
            if key~='inbox:rewrite-profile' then return previousRead(self,name,key)end
            if inboxRaw==nil then local value=previousRead(self,name,key);inboxRaw=value.value;return value end
            resetReads=resetReads+1;return {ok=true,value=inboxRaw}
          end
          _SharedStorageLogic.CompareAndSwap=function(self,name,key,expected,raw)
            if key~='inbox:rewrite-profile' then return previousCas(self,name,key,expected,raw)end
            assert(expected==inboxRaw);finishInboxWrites=finishInboxWrites+1;inboxRaw=raw;return {ok=true}
          end
          rewrite_manager:LoadAndBootstrap()
          local reads=resetReads+receiptReads+finishQueueReads+finishAuditReads
          local writes=finishJobWrites+finishAuditWrites+finishInboxWrites
          finishFault='OK';reset_tick()
          assert(rewrite_manager.RequestReady and finishApplied==0)
          assert(resetReads+receiptReads+finishQueueReads+finishAuditReads-reads==9)
          assert(finishJobWrites+finishAuditWrites+finishInboxWrites-writes==3)
          assert(#finishJobRaw<=4000 and #finishReceiptRaw<=4000 and #finishAuditRaw<=4000 and #inboxRaw<=4000)
          assert(_HttpService:JSONDecode(inboxRaw).operationIds==nil or #_HttpService:JSONDecode(inboxRaw).operationIds==0)
        ''')



    def test_a23_operation_reader_writer_accepts_new_completion_without_persisting_memory_proof(self):
        import subprocess
        from mlua_test_harness import method_bodies,lower_compound_assignments,lower_continue
        source=subprocess.check_output(['git','show','a23a64a6:RootDesk/MyDesk/Operator/Storage/OperatorOperationStorageLogic.mlua'],cwd=Path(__file__).resolve().parents[4]).decode('utf-8')
        old=self.lua.table()
        for name,params,body in method_bodies(source):
            if name not in {'Name','JobKey','Read','IsSupportedRecordForKey','Transition','ProvenTerminal'}:continue
            args=[param.strip().split()[-1] for param in params.split(',') if param.strip()]
            old[name]=self.lua.eval('function(self'+(', '+', '.join(args) if args else '')+')\n'+lower_continue(lower_compound_assignments(body))+'\nend')
        self.lua.globals().releasedResetOps=old
        self.lua.execute('''
          rewrite_manager:LoadAndBootstrap();finishFault='OK';reset_tick()
          local loaded=releasedResetOps:Read('op:reset-fixture')
          assert(loaded.ok and loaded.data.state=='COMPLETED')
          assert(loaded.data.completion==nil and loaded.data.receiptRaw==nil and loaded.data.failures==nil)
          assert(releasedResetOps:ProvenTerminal('rewrite-profile','reset-fixture'))
          local before=finishReceiptRaw
          loaded.data.revision=loaded.data.revision+1
          assert(releasedResetOps:Transition('op:reset-fixture',loaded.raw,loaded.data).ok)
          local current=_OperatorOperationStorageLogic:Read('op:reset-fixture')
          assert(current.ok and current.data.state=='COMPLETED' and current.data.plan.resetEpoch==2)
          assert(current.data.targetProfileCode=='rewrite-profile' and finishReceiptRaw==before)
        ''')



    def test_cold_unknown_audit_without_original_bytes_never_invents_a_second_result(self):
        self.lua.execute('''
          finishFault='OK';finishJob.state='EFFECT_COMMITTED_AUDIT_PENDING';finishJob.auditState='RESULT_PENDING'
          finishJobRaw=_HttpService:JSONEncode(finishJob)
          rewrite_manager:LoadAndBootstrap()
          assert(not rewrite_manager.RequestReady and finishAuditReads==1 and finishAuditWrites==0)
          assert(not rewrite_manager._T.pendingResetLogin.retryable and finishApplied==0 and rewrite_kicks==0)
        ''')

    def test_cold_diamond_unknown_only_finishes_proven_inactive_body_without_new_publication(self):
        for inactive in (False,True):
            with self.subTest(inactive=inactive):
                self.setUp();self.prepare_diamond();self.lua.globals().coldInactive=inactive
                self.lua.execute('''
                  finishJob.shared.diamond='DIAMOND_BODY_1000001';finishJobRaw=_HttpService:JSONEncode(finishJob)
                  if coldInactive then diamondRaw=_HttpService:JSONEncode({snapshotId='snapshot:diamond:fixture-public',publicOwnerId='fixture-public',version=5,active=false})end
                  diamondFault='OK';rewrite_manager:LoadAndBootstrap()
                  assert(diamondSets==0 and diamondCas==0 and diamondBackups==0 and finishApplied==0)
                  if coldInactive then assert(rewrite_manager.RequestReady and diamondIndices==1)
                  else assert(not rewrite_manager.RequestReady and diamondIndices==0 and not rewrite_manager._T.pendingResetLogin.retryable)end
                ''')



    def test_final_shared_read_failure_cannot_mutate_frozen_audit_payload(self):
        self.lua.execute('''
          finishFault='OK';local queueRead=_PersonalMailQueueStorageLogic.LoadState;local calls=0
          _PersonalMailQueueStorageLogic.LoadState=function(self,user)
            calls=calls+1
            if calls==2 then return {ok=false,code='MAIL_VERIFY_UNAVAILABLE',nativeCode=1000004}end
            return queueRead(self,user)
          end
          rewrite_manager:LoadAndBootstrap();local proof=rewrite_manager._T.pendingResetLogin.completion
          assert(not rewrite_manager.RequestReady and proof.auditRecord.shared.mailQueue=='OK')
          local audit=finishAuditRaw;reset_tick()
          assert(rewrite_manager.RequestReady and finishAuditWrites==1 and finishAuditRaw==audit and finishAuditReads==3)
          assert(finishApplied==0 and earlyReward==1)
        ''')


if __name__=='__main__':unittest.main()
