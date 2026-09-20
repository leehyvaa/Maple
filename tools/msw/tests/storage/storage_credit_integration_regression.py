"""Actual storage orchestration plus credit observation, with explicit native ports.

JSON, storage, wall clock, entity lifetime and catalog/codec values are host
substitutes. These tests do not prove Maker typing, platform billing or latency.
The assertions protect native call counts, final receipt bytes, page ownership,
generation/uncertain-save gates and observation failure isolation.
"""
from pathlib import Path
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".builder-work/ui-review-deps"))
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness, _LUA_WORDS


class StorageCreditIntegrationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("DiagnosticLogLogic")
        self.h.load_class("MasterDataValueLogic")
        self.lua.execute("_UtilLogic.ElapsedSeconds=0; _DiagnosticLogLogic:ConfigureStorageMetrics(true)")

    def snapshot(self):
        http = self.lua.globals()._HttpService
        return json.loads(http.JSONEncode(http, self.lua.globals()._DiagnosticLogLogic.StorageMetricsSnapshot(
            self.lua.globals()._DiagnosticLogLogic)))

    def bucket(self, site):
        return next(row for row in self.snapshot()["buckets"] if row["site"] == site)

    def install_pages(self):
        self.h.load_class("PersistenceBootstrapWriteBatchLogic")
        self.lua.execute("""
            nativeCalls = {get=0, page=0, current=0, move=0}
            pageError = 0
            function makePages(firstRows, secondRows)
                local position = 1
                return {IsLastPage=false,
                    GetCurrentPageDatas=function(self)
                        nativeCalls.current=nativeCalls.current+1
                        return position==1 and firstRows or secondRows
                    end,
                    LoadNextPageAndWait=function(self)
                        nativeCalls.page=nativeCalls.page+1
                        _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.006
                        return pageError
                    end,
                    MoveToNextPageAndWait=function(self)
                        nativeCalls.move=nativeCalls.move+1
                        assert(pageError==0)
                        position=2; self.IsLastPage=true
                    end}
            end
            keys={}; firstRows={}; secondRows={}
            for i=1,26 do
                keys[i]='private:'..tostring(i)
                local row={KeyInfo={Key=keys[i]}, Value=i==26 and string.rep('x',4001) or 'v'}
                if i<=25 then table.insert(firstRows,row) else table.insert(secondRows,row) end
            end
            storage={BatchGetAndWait=function(self, requested)
                nativeCalls.get=nativeCalls.get+1
                assert(#requested==26)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.003
                return 0,makePages(firstRows,secondRows)
            end}
            context={storage=storage, player={}, batch={}}
        """)

    def test_bootstrap_consumes_pages_once_and_models_26_keys(self):
        self.install_pages()
        self.lua.execute("""
            local result=_PersistenceBootstrapWriteBatchLogic:LoadBootstrapStoragePayloads(context,keys,{})
            assert(result.ok and result.foundCount==26)
            assert(#result.payloads[keys[26]]==4001)
            assert(nativeCalls.get==1 and nativeCalls.page==1 and nativeCalls.current==2 and nativeCalls.move==1)
        """)
        row = self.bucket("BOOTSTRAP_READ")
        self.assertEqual((row["attempts"], row["completions"], row["pageLoads"]), (2, 2, 1))
        self.assertEqual((row["requestedKeys"], row["observedKeys"], row["missingKeys"]), (26, 26, 0))
        self.assertEqual(row["attemptedModelCredits"], 27)
        self.assertEqual(row["returnedBytes"], 4026)
        self.assertAlmostEqual(row["elapsedMs"], 9)

    def test_missing_rows_are_finalized_only_after_full_success(self):
        self.install_pages()
        self.lua.execute("""
            table.remove(firstRows,1); secondRows={}
            local result=_PersistenceBootstrapWriteBatchLogic:LoadBootstrapStoragePayloads(context,keys,{})
            assert(result.ok and result.foundCount==24)
            assert(nativeCalls.get==1 and nativeCalls.page==1 and nativeCalls.current==2)
        """)
        row = self.bucket("BOOTSTRAP_READ")
        self.assertEqual((row["attemptedModelCredits"], row["missingKeys"], row["incompleteReads"]), (26, 2, 0))

    def test_page_failure_preserves_existing_error_and_does_not_invent_missing(self):
        self.install_pages()
        self.lua.execute("""
            table.remove(firstRows,1); pageError=1000005
            local result=_PersistenceBootstrapWriteBatchLogic:LoadBootstrapStoragePayloads(context,keys,{})
            assert(not result.ok and result.code=='BATCH_GET_PAGE_1000005' and result.payloads==nil)
            assert(nativeCalls.get==1 and nativeCalls.page==1 and nativeCalls.current==1 and nativeCalls.move==0)
        """)
        row = self.bucket("BOOTSTRAP_READ")
        self.assertEqual((row["missingKeys"], row["incompleteReads"], row["lastErrorCode"]), (0, 1, 1000005))

    def test_page_contexts_do_not_cross_when_reads_complete_out_of_order(self):
        self.install_pages()
        self.lua.execute("""
            local diag=_DiagnosticLogLogic
            local first=diag:BeginStorageObservation('BOOTSTRAP_READ','BatchGetAndWait',nil,2,'',1)
            local pagesA={IsLastPage=true,GetCurrentPageDatas=function()return {
                {KeyInfo={Key='a'},Value='small'},{KeyInfo={Key='b'},Value=string.rep('x',4001)}} end}
            diag:FinishStorageObservation(first,0,''); diag:TrackStorageReadPages(first,pagesA)
            local second=diag:BeginStorageObservation('LEGACY_BOOTSTRAP_READ','BatchGetAndWait',nil,1,'',1)
            local pagesB={IsLastPage=true,GetCurrentPageDatas=function()return {} end}
            diag:FinishStorageObservation(second,0,''); diag:TrackStorageReadPages(second,pagesB)
            assert(_MasterDataValueLogic:ReadStoragePages(pagesB).ok)
            assert(_MasterDataValueLogic:ReadStoragePages(pagesA).ok)
        """)
        first = self.bucket("BOOTSTRAP_READ")
        second = self.bucket("LEGACY_BOOTSTRAP_READ")
        self.assertEqual((first["attemptedModelCredits"], first["missingKeys"], first["returnedBytes"]), (3, 0, 4006))
        self.assertEqual((second["attemptedModelCredits"], second["missingKeys"], second["returnedBytes"]), (1, 1, 0))

    def test_observation_faults_do_not_stop_page_consumption(self):
        self.install_pages()
        self.lua.execute("""
            _DiagnosticLogLogic.ObserveStorageReadPage=function() error('diagnostic only') end
            _DiagnosticLogLogic.BeginStoragePageObservation=function() error('diagnostic only') end
            _DiagnosticLogLogic.FinishStorageObservation=function() error('diagnostic only') end
            local result=_PersistenceBootstrapWriteBatchLogic:LoadBootstrapStoragePayloads(context,keys,{})
            assert(result.ok and result.foundCount==26)
            assert(nativeCalls.get==1 and nativeCalls.page==1 and nativeCalls.current==2 and nativeCalls.move==1)
        """)

    def install_coordinator(self):
        self.h.load_class("PlayerSaveCoordinatorComponent")
        self.h.load_class("PersistenceBootstrapWriteBatchLogic")
        self.lua.execute("""
            coordinator=_PlayerSaveCoordinatorComponent
            manager={LoadComplete=true,LoadSucceeded=true,RequestReady=true,
                BlockUnsafeSaves=function(self,reason)
                    self.blocked=reason; self.LoadComplete=false; self.LoadSucceeded=false; self.RequestReady=false
                end}
            resources={PrepareForPersistence=function() end}
            owner={PlayerComponent={ProfileCode='private-owner'},GetComponent=function(self,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
                if name=='script.PlayerResourceComponent' then return resources end
            end}
            coordinator.Entity=owner
            _PersistenceDomainRegistryLogic.PlayerCoreKey='PlayerCore'
            _PersistenceDomainRegistryLogic.ResourcesKey='Resources'
            _PersistenceDomainRegistryLogic.PendingJobsKey='PendingJobs'
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'Resources','PlayerCore','PendingJobs'} end
            _PersistenceDomainRegistryLogic.GetDescriptor=function()return {warnBytes=100000,maxBytes=200000} end
            payloads={Resources=string.rep('r',4000),PlayerCore=string.rep('c',4001),PendingJobs=string.rep('j',4001)}
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
                local values={}
                for _,key in ipairs(keys) do values[key]=payloads[key] end
                return {ok=true,values=values}
            end
            _PaidCrystalLedgerLogic={ValidateReceipt=function(_,receipt)return receipt.purchaseId=='purchase-test' end,
                ReceiptKey=function(_,id)return 'PaidCrystalV1:'..id end}
            receipt={purchaseId='purchase-test',ownerProfileCode='private-owner',name='영수증'}
            writes=0; batchWrites=0; transactWrites=0; nativeCode=0; partial=false; throwNative=false; sent=nil
            stored={}
            storage={
                TransactSetAndWait=function(_,values)
                    transactWrites=transactWrites+1
                    writes=writes+1; sent=copy(values)
                    if throwNative then error('native write exception') end
                    local keys={}
                    for key,raw in pairs(values) do stored[key]=raw; table.insert(keys,key) end
                    return nativeCode,keys
                end,
                BatchSetAndWait=function(_,values)
                    batchWrites=batchWrites+1
                    writes=writes+1; sent=copy(values)
                    if throwNative then error('native write exception') end
                    if partial then
                        stored.Resources=values.Resources
                        coordinator:MarkDomainDirty('PlayerCore')
                        return 1000006,{'Resources'}
                    end
                    local keys={}
                    for key,raw in pairs(values) do stored[key]=raw; table.insert(keys,key) end
                    return nativeCode,keys
                end}
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(profile=='private-owner'); return storage end}
            coordinator:Initialize()
        """)

    def test_real_paid_save_models_final_receipt_arguments_and_preserves_atomic_call(self):
        self.install_coordinator()
        self.lua.execute("""
            coordinator:MarkDomainsDirty({'Resources','PlayerCore'})
            assert(coordinator:SavePaidCrystalAndWait({'Resources','PlayerCore'},'private-reason',receipt))
            assert(writes==1 and sent['PaidCrystalV1:purchase-test']~=nil and not coordinator:IsDirty())
            sentBytes=0; sentCredits=0
            for _,raw in pairs(sent) do
                sentBytes=sentBytes+#raw
                sentCredits=sentCredits+2*math.max(1,math.ceil(#raw/4000))
            end
        """)
        row = self.bucket("PLAYER_ATOMIC")
        self.assertEqual(row["writeBytes"], self.lua.globals().sentBytes)
        self.assertEqual(row["attemptedModelCredits"], self.lua.globals().sentCredits)
        self.assertEqual((row["requestedKeys"], row["attempts"], row["reason"]), (3, 1, "OTHER"))
        self.assertNotIn("private-owner", json.dumps(self.snapshot()))
        self.assertNotIn("purchase-test", json.dumps(self.snapshot()))

    def test_clean_flush_is_free_and_partial_batch_preserves_generations(self):
        self.install_coordinator()
        self.lua.execute("""
            assert(coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))
            assert(writes==0 and #_DiagnosticLogLogic:StorageMetricsSnapshot().buckets==0)
            coordinator:MarkDomainsDirty({'Resources','PlayerCore'}); partial=true
            assert(not coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))
            assert(writes==1 and coordinator.SavedDomainGenerations.Resources==coordinator.DomainGenerations.Resources)
            assert(coordinator.SavedDomainGenerations.PlayerCore~=coordinator.DomainGenerations.PlayerCore)
            assert(coordinator:IsDirty() and manager.RequestReady)
        """)
        row = self.bucket("PLAYER_DIRTY")
        self.assertEqual((row["attemptedModelCredits"], row["lastErrorCode"], row["unverifiedChargeAttempts"]), (3, 1000006, 1))

    def test_dirty_ambiguous_codes_do_not_acknowledge_even_when_success_keys_are_returned(self):
        for code in (1000000, 1000001, 1000004):
            with self.subTest(code=code):
                self.install_coordinator()
                self.lua.globals().nativeCode = code
                self.lua.execute('''
                    coordinator:MarkDomainsDirty({'Resources','PlayerCore'})
                    assert(not coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))
                    assert(writes==1 and coordinator:IsDirty() and not manager.RequestReady)
                    assert(manager.blocked=='BATCH_COMMIT_UNCERTAIN')
                    assert(coordinator.SavedDomainGenerations.Resources~=coordinator.DomainGenerations.Resources)
                    assert(coordinator.SavedDomainGenerations.PlayerCore~=coordinator.DomainGenerations.PlayerCore)
                    assert(not coordinator:SaveAtomicKeysAndWait({'Resources'},'AUDIO_SETTINGS'))
                    assert(writes==1)
                ''')

    def test_dirty_missing_ack_blocks_but_explicit_rejection_keeps_dirty_without_false_success(self):
        for kind in ('missing', 'rejected'):
            with self.subTest(kind=kind):
                self.install_coordinator()
                self.lua.globals().failureKind = kind
                self.lua.execute('''
                    storage.BatchSetAndWait=function(_,values)
                        writes=writes+1
                        return failureKind=='missing' and 0 or 1000005,{}
                    end
                    coordinator:MarkDomainDirty('Resources')
                    assert(not coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))
                    assert(writes==1 and coordinator:IsDirty())
                    assert(manager.RequestReady==(failureKind=='rejected'))
                ''')

    def test_only_reviewed_one_key_reasons_use_batch_and_half_the_modeled_credits(self):
        cases = [("Resources", reason, 1) for reason in ("AUDIO_SETTINGS", "DISPLAY_SETTINGS", "MUTATION_CONFIG")]
        cases += [("PendingJobs", reason, 2) for reason in
                  ("SCOUT_PREFERENCE", "AUTO_STEP", "AUTO_ACK_REPLAY", "AUTO_TAKEOVER")]
        for key, reason, expected in cases:
            with self.subTest(key=key, reason=reason):
                self.install_coordinator()
                self.lua.execute("_DiagnosticLogLogic:ConfigureStorageMetrics(true)")
                self.lua.globals().saveKey, self.lua.globals().saveReason = key, reason
                self.lua.execute("""
                    coordinator:MarkDomainDirty(saveKey)
                    assert(coordinator:SaveAtomicKeysAndWait({saveKey},saveReason))
                    assert(batchWrites==1 and transactWrites==0 and writes==1)
                    assert(not coordinator:IsDirty() and manager.RequestReady and sent[saveKey]==payloads[saveKey])
                """)
                row = self.bucket("PLAYER_ATOMIC")
                self.assertEqual((row["methodName"], row["requestedKeys"], row["attemptedModelCredits"]),
                                 ("BatchSetAndWait", 1, expected))

    def test_unreviewed_wrong_key_multiple_keys_and_paid_receipt_stay_transactional(self):
        self.install_coordinator()
        self.lua.execute("""
            assert(coordinator:SaveAtomicKeysAndWait({'Resources'},'GENERAL_MAIL_CLAIM'))
            assert(coordinator:SaveAtomicKeysAndWait({'PlayerCore'},'AUDIO_SETTINGS'))
            assert(coordinator:SaveAtomicKeysAndWait({'Resources','PlayerCore'},'AUDIO_SETTINGS'))
            assert(coordinator:SavePaidCrystalAndWait({'Resources','PlayerCore'},'AUDIO_SETTINGS',receipt))
            assert(transactWrites==4 and batchWrites==0 and writes==4)
            assert(sent['PaidCrystalV1:purchase-test']~=nil)
            assert(not coordinator:CanUseSingleKeyBatch({'Resources'},'AUDIO_SETTINGS',receipt))
            assert(not coordinator:CanUseSingleKeyBatch({},'AUDIO_SETTINGS',nil))
        """)

    def test_reviewed_batch_incomplete_ack_and_ambiguous_outcomes_keep_write_block(self):
        for case in ("missing_ack", "timeout", "partial", "exception"):
            with self.subTest(case=case):
                self.install_coordinator()
                self.lua.globals().failureKind = case
                self.lua.execute("""
                    storage.BatchSetAndWait=function(_, values)
                        batchWrites=batchWrites+1
                        if failureKind=='exception' then error('native write exception') end
                        stored.Resources=values.Resources
                        if failureKind=='missing_ack' then return 0,{} end
                        return failureKind=='partial' and 1000006 or 1000004,{'Resources'}
                    end
                    coordinator:MarkDomainDirty('Resources')
                    assert(not coordinator:SaveAtomicKeysAndWait({'Resources'},'AUDIO_SETTINGS'))
                    assert(batchWrites==1 and transactWrites==0 and not manager.RequestReady and coordinator:IsDirty())
                    assert(not coordinator:SaveDirtyAndWait('USER_LEAVE') and batchWrites==1)
                """)

    def test_single_key_batch_keeps_new_generation_dirty_and_uow_rollback_is_memory_only(self):
        self.install_coordinator()
        self.lua.execute("""
            local native=storage.BatchSetAndWait
            storage.BatchSetAndWait=function(self, values)
                coordinator:MarkDomainDirty('Resources')
                return native(self,values)
            end
            coordinator:MarkDomainDirty('Resources')
            assert(coordinator:SaveAtomicKeysAndWait({'Resources'},'AUDIO_SETTINGS'))
            assert(coordinator:IsDirty() and manager.RequestReady)
        """)
        self.h.load_class("PersistenceUnitOfWorkLogic")
        self.lua.execute("""
            resources.PayloadJson='old-resource-payload'
            resources.RestorePayload=function(self, raw) self.PayloadJson=raw end
            _PersistenceDomainRegistryLogic.GetDescriptor=function()
                return {componentType='script.PlayerResourceComponent',warnBytes=100000,maxBytes=200000}
            end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function()
                return {ok=true,values={Resources=resources.PayloadJson}}
            end
            manager.MarkDomainsDirty=function(_,keys) coordinator:MarkDomainsDirty(keys) end
            manager.SaveDomainsAtomicAndWait=function(_,keys,reason) return coordinator:SaveAtomicKeysAndWait(keys,reason) end
            local work=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=resources,domainKey='Resources'}})
            assert(work.ok)
            resources.PayloadJson='new-resource-payload'
            nativeCode=1000004
            local result=_PersistenceUnitOfWorkLogic:Commit(work,{reason='AUDIO_SETTINGS'})
            assert(not result.ok and resources.PayloadJson=='old-resource-payload' and not manager.RequestReady)
            assert(stored.Resources=='new-resource-payload', 'memory rollback must not pretend to undo uncertain durable write')
        """)

    def test_native_error_and_exception_keep_unsafe_save_gate(self):
        for throw_native in (False, True):
            with self.subTest(throw_native=throw_native):
                self.install_coordinator()
                self.lua.execute("_DiagnosticLogLogic:ConfigureStorageMetrics(true)")
                self.lua.globals().throwNative = throw_native
                self.lua.globals().nativeCode = 1000004
                self.lua.execute("""
                    coordinator:MarkDomainsDirty({'Resources','PlayerCore'})
                    assert(not coordinator:SaveAtomicKeysAndWait({'Resources','PlayerCore'},'MANUAL_COMMAND'))
                    assert(writes==1 and not manager.RequestReady and coordinator:IsDirty())
                """)
                row = self.bucket("PLAYER_ATOMIC")
                self.assertEqual(row["attempts"], 1)
                self.assertEqual(row["completions"], 0 if throw_native else 1)
                self.assertEqual(row["attemptedModelCredits"], 6)
                self.assertEqual(self.lua.globals().manager.blocked,
                                 "SAVE_EXCEPTION" if throw_native else "ATOMIC_COMMIT_UNCERTAIN")

    def test_telemetry_fault_does_not_change_paid_save_or_generation_ack(self):
        self.install_coordinator()
        self.lua.execute("""
            _DiagnosticLogLogic.BeginStorageObservation=function()error('diagnostic begin')end
            _DiagnosticLogLogic.FinishStorageObservation=function()error('diagnostic end')end
            coordinator:MarkDomainsDirty({'Resources','PlayerCore'})
            assert(coordinator:SavePaidCrystalAndWait({'Resources','PlayerCore'},'MANUAL_COMMAND',receipt))
            assert(writes==1 and not coordinator:IsDirty() and manager.RequestReady)
            assert(sent['PaidCrystalV1:purchase-test']~=nil)
        """)

    def test_page_registry_is_weak_bounded_and_reset_safe(self):
        self.lua.execute("""
            local d=_DiagnosticLogLogic
            kept={}
            for i=1,129 do
                local token=d:BeginStorageObservation('BOOTSTRAP_READ','BatchGetAndWait',nil,1,'',1)
                d:FinishStorageObservation(token,0,'')
                kept[i]={IsLastPage=true,GetCurrentPageDatas=function()return {}end}
                d:TrackStorageReadPages(token,kept[i])
            end
            assert(d:StorageMetricsSnapshot().droppedPageObservations==1)
            assert(getmetatable(d._T.storageMetricState.reads).__mode=='k')
            d:ConfigureStorageMetrics(true)
            assert(d:FindStorageReadObservation(kept[1])==nil)
            assert(_MasterDataValueLogic:ReadStoragePages(kept[1]).ok)
            assert(#d:StorageMetricsSnapshot().buckets==0)
        """)

    def test_account_queue_and_execution_are_observations_without_native_io(self):
        self.install_coordinator()
        self.lua.execute("""
            coordinator.OperationInProgress=true
            wait=function(seconds)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds
                coordinator.OperationInProgress=false
            end
            local result=coordinator:RunAccountOperation('AUTO_STEP',true,function()
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.125
                return {ok=true,code='SAME_RESULT'}
            end)
            assert(result.ok and result.code=='SAME_RESULT' and writes==0)
            assert(not coordinator.OperationInProgress and manager.RequestReady)
        """)
        queue, operation = self.bucket("ACCOUNT_QUEUE"), self.bucket("ACCOUNT_OPERATION")
        self.assertAlmostEqual(queue["elapsedMs"], 50)
        self.assertAlmostEqual(operation["elapsedMs"], 125)
        for row in (queue, operation):
            self.assertEqual((row["group"], row["attempts"], row["completions"], row["attemptedModelCredits"]),
                             ("Observation", 1, 1, 0))

    def test_activity_faults_do_not_modify_operation_results_or_busy_rejection(self):
        self.install_coordinator()
        self.lua.execute("""
            _DiagnosticLogLogic.BeginStorageObservation=function()error('observation only')end
            _DiagnosticLogLogic.FinishStorageObservation=function()error('observation only')end
            coordinator.OperationInProgress=true
            local denied=coordinator:RunAccountOperation('AUTO_STEP',false,function()error('not executed')end)
            assert(not denied.ok and denied.code=='ACCOUNT_BUSY' and writes==0)
            coordinator.OperationInProgress=false
            local result=coordinator:RunAccountOperation('AUTO_STEP',false,function()return {ok=false,code='UNCHANGED'}end)
            assert(not result.ok and result.code=='UNCHANGED' and manager.RequestReady)
            assert(not coordinator.OperationInProgress and writes==0)
        """)

    def test_payload_collection_time_is_separate_from_actual_storage_attempts(self):
        self.install_coordinator()
        self.lua.execute("""
            local collect=_PersistenceDomainRegistryLogic.CollectPayloadsResult
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(self,owner,keys)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.25
                return collect(self,owner,keys)
            end
            coordinator:MarkDomainDirty('Resources')
            assert(coordinator:SaveAtomicKeysAndWait({'Resources'},'AUDIO_SETTINGS'))
            assert(writes==1 and batchWrites==1 and transactWrites==0 and not coordinator:IsDirty())
        """)
        row = self.bucket("PAYLOAD_COLLECTION")
        self.assertEqual((row["elapsedMs"], row["attemptedModelCredits"]), (250, 0))
        native = self.bucket("PLAYER_ATOMIC")
        self.assertEqual((native["attempts"], native["attemptedModelCredits"]), (1, 1))

    def test_login_total_includes_hooks_before_readiness_and_records_hook_failure(self):
        # Actual load/finalization/failure orchestration; catalog, hydrate, transport and hooks are ports.
        for accepted in (True, False):
            with self.subTest(hooks_succeed=accepted):
                self.setUp()
                self.install_coordinator()
                self.h.load_class("PlayerDBManagerComponent")
                self.lua.globals().hooksAccepted = accepted
                self.lua.execute("""
                    manager=_PlayerDBManagerComponent; manager.Entity=owner
                    _ProjectReadinessLogic={EnsureReady=function()return true end}
                    manager.GetLegacyStorageKeys=function()return {} end
                    manager.LoadBootstrapStoragePayloads=function()
                        _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.25
                        return {ok=true,payloads={Resources='{}',PlayerCore='{}',PendingJobs='{}'}}
                    end
                    manager.MigrateBootstrapPayloads=function(_,context,values)
                        return {ok=true,payloads=values,migratedKeyCount=0}
                    end
                    manager.RunBootstrapMigrationStages=function(_,context,values)
                        _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.125
                        return {ok=true,payloads=values,schemaMigration={changedCount=0}}
                    end
                    manager.HydrateDomains=function()return true end
                    manager.EnsureAutosaveTimer=function()end
                    local get=owner.GetComponent
                    owner.GetComponent=function(self,name)
                        if name=='script.CharacterDataComponent' then return {ReconcileRunLocks=function()return {changed=false}end} end
                        if name=='script.PlayerRunStateComponent' then return {GetData=function()return {}end} end
                        return get(self,name)
                    end
                    _AccountLoginHookRegistryLogic={RunLogin=function(_,entity,canContinue)
                        assert(entity==owner and canContinue() and not manager.RequestReady)
                        _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.5
                        return hooksAccepted
                    end}
                    _PersistenceRuntimePolicyCatalogLogic={GetLoadRetryMaxAttempts=function()return 3 end,
                        GetLoadRetryDelaySeconds=function()return 2 end}
                    manager:LoadAndBootstrap()
                    assert(manager.RequestReady==hooksAccepted and manager._T.loginStorageObservation==nil)
                    assert(writes==0)
                """)
                total, hooks = self.bucket("LOGIN_TOTAL"), self.bucket("LOGIN_HOOKS")
                self.assertEqual(total["elapsedMs"], 875)
                self.assertEqual(hooks["elapsedMs"], 500)
                for row in (total, hooks):
                    self.assertEqual((row["completions"], row["failures"], row["attemptedModelCredits"]),
                                     (1, 0 if accepted else 1, 0))


class StorageCreditCoverageRegression(unittest.TestCase):
    def test_all_current_native_io_calls_have_fail_open_observation(self):
        # This is a source coverage guard, not proof of runtime reachability or API completeness.
        names = ("BatchGetAndWait|GetAndWait|BatchSetAndWait|SetAndWait|SetByInfoAndWait|"
                 "TransactSetAndWait|UpdateAndWait|BatchDeleteAndWait|DeleteAndWait|"
                 "GetSortedAndWait|LoadNextPageAndWait|GetAsync|SetAsync|BatchGetAsync|"
                 "BatchSetAsync|UpdateAsync|TransactSetAsync|GetPagesAndWait|GetVersionsAndWait|IncreaseAndWait")
        call_pattern = re.compile(r":(" + names + r")\s*\(")
        missing, observed = [], []
        for source in (ROOT / "RootDesk/MyDesk").rglob("*.mlua"):
            text = source.read_text(encoding="utf-8-sig")
            masked = _LUA_WORDS.sub(
                lambda m: " " * len(m.group()) if m.group("string") or m.group("comment") else m.group(), text)
            for call in call_pattern.finditer(masked):
                before, after = text[max(0, call.start()-550):call.start()], text[call.end():call.end()+500]
                begin = "BeginStoragePageObservation" if call.group(1)=="LoadNextPageAndWait" else "BeginStorageObservation"
                location = f"{source.relative_to(ROOT).as_posix()}:{text.count(chr(10),0,call.start())+1}"
                if begin not in before or "FinishStorageObservation" not in after or "pcall(function()" not in before:
                    missing.append(location)
                else:
                    observed.append(location)
        self.assertFalse(missing, "Unobserved native I/O: " + ", ".join(missing))
        self.assertGreaterEqual(len(observed), 35)


if __name__ == "__main__":
    unittest.main(verbosity=2)
