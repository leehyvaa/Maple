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
from mlua_test_harness import create_harness, _LUA_WORDS, method_bodies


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

    def test_native_nil_value_rows_keep_minimum_credit_and_present_byte_tiers(self):
        self.install_pages()
        self.lua.execute("""
            -- Native Maker BatchGet returns missing keys as Value=nil rows, too.
            -- Put one first so the old early return loses the entire first page.
            firstRows[1].Value=nil
            firstRows[2].Value=string.rep('x',8001)
            local d=_DiagnosticLogLogic
            local o=d:BeginStorageObservation('BOOTSTRAP_READ','BatchGetAndWait',nil,#keys,'',1)
            local code,pages=storage:BatchGetAndWait(keys)
            d:FinishStorageObservation(o,code,''); d:TrackStorageReadPages(o,pages)
            local result=_MasterDataValueLogic:ReadStoragePages(pages)
            assert(result.ok and #result.items==26 and result.values[keys[1]]==nil)
            assert(nativeCalls.get==1 and nativeCalls.page==1 and nativeCalls.current==2 and nativeCalls.move==1)
        """)
        row = self.bucket("BOOTSTRAP_READ")
        self.assertEqual((row["observedKeys"], row["missingKeys"], row["incompleteReads"]), (25, 1, 0))
        self.assertEqual((row["attemptedModelCredits"], row["returnedBytes"]), (29, 12025))

    def test_all_native_nil_rows_are_missing_not_free_or_incomplete(self):
        self.install_pages()
        self.lua.execute("""
            for _,row in ipairs(firstRows)do row.Value=nil end
            for _,row in ipairs(secondRows)do row.Value=nil end
            local d=_DiagnosticLogLogic
            local o=d:BeginStorageObservation('BOOTSTRAP_READ','BatchGetAndWait',nil,#keys,'',1)
            local code,pages=storage:BatchGetAndWait(keys)
            d:FinishStorageObservation(o,code,''); d:TrackStorageReadPages(o,pages)
            local result=_MasterDataValueLogic:ReadStoragePages(pages)
            assert(result.ok and #result.items==26 and next(result.values)==nil)
            assert(nativeCalls.get==1 and nativeCalls.page==1 and nativeCalls.current==2 and nativeCalls.move==1)
        """)
        row = self.bucket("BOOTSTRAP_READ")
        self.assertEqual((row["observedKeys"], row["missingKeys"], row["incompleteReads"]), (0, 26, 0))
        self.assertEqual((row["attemptedModelCredits"], row["returnedBytes"]), (26, 0))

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

    def install_support_storage(self):
        # Authored storage/policy/metrics; only native I/O, page objects and clock are ports.
        self.h.load_class("OperatorProfileCodeLogic")
        self.h.load_class("OperatorInspectionPolicyLogic", {"IsProfileCode"})
        self.h.load_class("OperatorAccountInspectionLogic", {"IsProfileCode"})
        self.h.load_class("SupportInquiryPolicyLogic")
        self.h.load_class("SupportInquiryStorageLogic")
        self.lua.execute(r'''
            nativeCalls={read=0,write=0,list=0,page=0,move=0,delete=0}
            writeCode=0; readCode=0; pageCode=0; supportRaw=''; quotaRaw=''; supportPageRaw={}; expiredFirst=false
            _UtcSchedulePolicyLogic={NowUtcMs=function()return 1000 end}
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            supportTicket={schemaVersion=1,ticketId='ticket:private:entry0001',profileCode='private',
                createdAtUtcMs=1000,body=string.rep('x',4001),expiresAtUtcMs=2000}
            local function makePages()
                local rows={{},{}}
                supportPageRaw={}
                for i=1,5 do
                    local ticket={schemaVersion=1,ticketId='ticket:private:entry000'..i,
                        body='PRIVATE_PAYLOAD',category='BUG',createdAtUtcMs=100,
                        expiresAtUtcMs=expiredFirst and i<=3 and 999 or 2000}
                    local raw=_HttpService:JSONEncode(ticket)
                    supportPageRaw[ticket.ticketId]=raw
                    table.insert(rows[i<=3 and 1 or 2],{KeyInfo={Key=ticket.ticketId},Value=raw})
                end
                local index=1
                return {IsLastPage=false,GetCurrentPageDatas=function()return rows[index] end,
                    LoadNextPageAndWait=function()
                        nativeCalls.page=nativeCalls.page+1;return pageCode end,
                    MoveToNextPageAndWait=function(self)
                        assert(pageCode==0);nativeCalls.move=nativeCalls.move+1
                        index=2;self.IsLastPage=true end}
            end
            supportStorage={
                GetAndWait=function(_,key)
                    nativeCalls.read=nativeCalls.read+1
                    if supportPageRaw[key]~=nil then return 0,supportPageRaw[key] end
                    if key=='quota:'..supportTicket.profileCode then
                        return quotaRaw~='' and 0 or 1000002,quotaRaw
                    end
                    assert(key==supportTicket.ticketId)
                    return readCode,supportRaw end,
                SetByInfoAndWait=function(_,key,raw)
                    assert(key.Key==supportTicket.ticketId and key.Tag=='inquiry')
                    nativeCalls.write=nativeCalls.write+1;supportRaw=raw;return writeCode end,
                TransactSetByInfoAndWait=function(_,tagged)
                    nativeCalls.write=nativeCalls.write+1
                    for key,raw in pairs(tagged) do
                        if key.Tag=='inquiry' then
                            assert(key.Key==supportTicket.ticketId);supportRaw=raw
                        elseif key.Tag=='inquiry-quota' then
                            assert(key.Key=='quota:'..supportTicket.profileCode);quotaRaw=raw
                        else
                            error('unexpected support transaction tag '..tostring(key.Tag))
                        end
                    end
                    return writeCode
                end,
                GetPagesAndWait=function(_,tag)
                    assert(tag=='inquiry');nativeCalls.list=nativeCalls.list+1;return 0,makePages() end,
                DeleteAndWait=function(_,key)
                    assert(string.sub(key,1,7)=='ticket:');nativeCalls.delete=nativeCalls.delete+1;return 0 end}
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_SUPPORT_INQUIRIES_V1');return supportStorage end}
        ''')

    def test_support_write_readback_and_missing_use_final_bytes_without_changing_results(self):
        for broken_metrics in (False, True):
            with self.subTest(broken_metrics=broken_metrics):
                self.setUp()
                self.install_support_storage()
                if broken_metrics:
                    self.lua.execute('''
                        _DiagnosticLogLogic.BeginStorageObservation=function()error('metrics only')end
                        _DiagnosticLogLogic.FinishStorageObservation=function()error('metrics only')end
                    ''')
                self.lua.execute('''
                    writeCode=1000004
                    assert(_SupportInquiryStorageLogic:Write(supportTicket).ok)
                    assert(nativeCalls.write==1 and nativeCalls.read==2)
                    assert(_HttpService:JSONDecode(supportRaw).body==supportTicket.body)
                    readCode=1000002;supportRaw=''
                    assert(_SupportInquiryStorageLogic:Read(supportTicket.ticketId).missing)
                    assert(nativeCalls.read==3 and nativeCalls.write==1)
                ''')
                if not broken_metrics:
                    write, read = self.bucket('SUPPORT_WRITE'), self.bucket('SUPPORT_READ')
                    self.assertEqual((write['attempts'], write['attemptedModelCredits'], write['lastErrorCode']),
                                     (1, 6, 1000004))
                    self.assertEqual((read['attempts'], read['attemptedModelCredits'], read['missingKeys']),
                                     (3, 4, 2))
                    self.assertNotIn('ticket:private', json.dumps(self.snapshot()))

    def test_support_list_counts_native_pages_not_rows_or_cached_cursor_views(self):
        self.install_support_storage()
        self.lua.execute('''
            supportOwner={}
            local first=_SupportInquiryStorageLogic:List(supportOwner,'')
            assert(first.ok and #first.rows==5 and first.cursor~='')
            local second=_SupportInquiryStorageLogic:List(supportOwner,first.cursor)
            assert(second.ok and #second.rows==0 and second.cursor=='')
            assert(nativeCalls.list==1 and nativeCalls.page==1 and nativeCalls.move==1)
            assert(nativeCalls.read==0 and nativeCalls.write==0 and nativeCalls.delete==0)
        ''')
        row = self.bucket('SUPPORT_LIST')
        self.assertEqual((row['group'], row['attempts'], row['pageLoads'], row['attemptedModelCredits']),
                         ('List', 2, 1, 2))
        self.assertEqual((row['returnedBytes'], row['missingKeys'], row['incompleteReads']), (0, 0, 0))
        self.assertNotIn('PRIVATE_PAYLOAD', json.dumps(self.snapshot()))

    def test_support_page_exhaustion_preserves_failure_and_never_moves_or_retries(self):
        self.install_support_storage()
        self.lua.execute('''
            supportOwner={};pageCode=1000005
            local result=_SupportInquiryStorageLogic:List(supportOwner,'')
            assert(not result.ok and result.code=='STORAGE_READ_FAILED')
            assert(supportOwner.supportInboxCursor==nil)
            assert(nativeCalls.list==1 and nativeCalls.page==1 and nativeCalls.move==0)
        ''')
        row = self.bucket('SUPPORT_LIST')
        self.assertEqual((row['attempts'], row['exhausted'], row['attemptedModelCredits']), (2, 1, 2))

    def test_support_cleanup_observation_is_fail_open_and_retains_original_expiry_rule(self):
        for broken_metrics in (False, True):
            with self.subTest(broken_metrics=broken_metrics):
                self.setUp()
                self.install_support_storage()
                if broken_metrics:
                    self.lua.execute('''
                        _DiagnosticLogLogic.BeginStorageObservation=function()error('metrics only')end
                        _DiagnosticLogLogic.BeginStoragePageObservation=function()error('metrics only')end
                        _DiagnosticLogLogic.FinishStorageObservation=function()error('metrics only')end
                    ''')
                self.lua.execute('''
                    expiredFirst=true
                    _SupportInquiryStorageLogic:SweepExpired()
                    _SupportInquiryStorageLogic:SweepExpired()
                    assert(nativeCalls.list==1 and nativeCalls.page==1 and nativeCalls.move==1)
                    assert(nativeCalls.delete==3 and nativeCalls.read==3 and nativeCalls.write==0)
                    assert(_SupportInquiryStorageLogic._T.sweepPages==nil and not _SupportInquiryStorageLogic._T.sweeping)
                ''')
                if not broken_metrics:
                    scan, delete = self.bucket('SUPPORT_CLEANUP_LIST'), self.bucket('SUPPORT_DELETE')
                    self.assertEqual((scan['group'], scan['attemptedModelCredits']), ('List', 2))
                    self.assertEqual((delete['group'], delete['attemptedModelCredits']), ('Delete', 3))

    def test_account_inspection_batch_pages_and_audit_reads_share_no_budget(self):
        self.install_pages()
        self.h.load_class('SharedStorageLogic')
        self.lua.execute('''
            auditCounterCalls=0; auditIncrementCalls=0
            local originalBatch=storage.BatchGetAndWait
            storage.BatchGetAndWait=function(self,requested)
                for i=1,25 do firstRows[i].KeyInfo.Key=requested[i] end
                secondRows[1].KeyInfo.Key=requested[26]
                return originalBatch(self,requested)
            end
            _DataStorageService={
                GetUserDataStorage=function(_,profile)assert(profile=='private-owner');return storage end,
                GetGlobalDataStorage=function()return storage end,
                GetSortableDataStorage=function()return {
                    GetAndWait=function()auditCounterCalls=auditCounterCalls+1;return 0,26 end,
                    IncreaseAndWait=function(_,day,delta)
                        assert(delta==1);auditIncrementCalls=auditIncrementCalls+1;return 0,27 end}end}
            local inspected=_SharedStorageLogic:ReadAccountInspectionKeys('private-owner',keys)
            assert(inspected.ok and #inspected.items==26 and nativeCalls.get==1 and nativeCalls.page==1)
            local reserve=_SharedStorageLogic:ReserveOperatorAuditSequence('private-audit','private-day')
            assert(reserve.ok and reserve.sequence==27 and auditIncrementCalls==1)
            local read=_SharedStorageLogic:ReadOperatorAuditPartition('private-audit','private-day',26)
            assert(read.ok and #read.items==26 and #read.keys==26 and auditCounterCalls==1)
            for i,key in ipairs(read.keys) do assert(read.items[i].KeyInfo.Key==key and read.values[key]~=nil) end
            assert(nativeCalls.get==2 and nativeCalls.page==2 and nativeCalls.move==2)
        ''')
        inspection, archive = self.bucket('ACCOUNT_INSPECTION_READ'), self.bucket('AUDIT_PARTITION_READ')
        for row in (inspection, archive):
            self.assertEqual((row['group'], row['attempts'], row['attemptedModelCredits'], row['incompleteReads']),
                             ('Get', 2, 27, 0))
        index_read, index_write = self.bucket('AUDIT_INDEX_READ'), self.bucket('AUDIT_INDEX_WRITE')
        self.assertEqual((index_read['group'], index_read['attemptedModelCredits']), ('Get', 1))
        self.assertEqual((index_write['group'], index_write['attemptedModelCredits']), ('Set', 1))
        self.assertNotIn('private-', json.dumps(self.snapshot()))

    def test_list_method_overflow_keeps_the_existing_total_bucket_bound(self):
        self.lua.execute('''
            local d=_DiagnosticLogLogic
            local methods={'Activity','GetAndWait','BatchGetAndWait','GetSortedAndWait','GetPagesAndWait',
                'DeleteAndWait','BatchDeleteAndWait','SortableSetAndWait','IncreaseAndWait',
                'SetAndWait','BatchSetAndWait','SetByInfoAndWait','UpdateAndWait','TransactSetAndWait'}
            for site,_ in pairs(d.StorageMetricSites) do
                for _,method in ipairs(methods) do
                    local token=d:BeginStorageObservation(site,method,{'x'},1,'',1)
                    assert(token~=nil);d:FinishStorageObservation(token,0,'')
                end
            end
            assert(#d:StorageMetricsSnapshot().buckets<=128)
            local sawList=false
            for _,row in ipairs(d:StorageMetricsSnapshot().buckets) do
                if row.site=='OTHER' and row.group=='List' then sawList=true end
            end
            assert(sawList)
        ''')

    def install_coordinator(self):
        self.h.load_class("OperatorOperationReceiptLogic")
        self.h.load_class("LiveOpsJournalStorageLogic")
        self.h.load_class("PlayerSaveCoordinatorComponent")
        self.h.load_class("PlayerDBManagerComponent", {"HoldUnconfirmedWrite", "ResumeConfirmedWriteRecovery"})
        self.h.load_class("PersistenceBootstrapWriteBatchLogic")
        self.lua.execute("""
            coordinator=_PlayerSaveCoordinatorComponent
            manager={_T={},LoadComplete=true,LoadSucceeded=true,RequestReady=true,
                BlockUnsafeSaves=function(self,reason)
                    self.blocked=reason; self.LoadComplete=false; self.LoadSucceeded=false; self.RequestReady=false
                end}
            setmetatable(manager,{__index=_PlayerDBManagerComponent})
            manager.EnsureAutosaveTimer=function()end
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
            _PersistenceDomainRegistryLogic.ActiveRunKey='ActiveRun'
            _PersistenceDomainRegistryLogic.QuestProgressKey='QuestProgress'
            _PersistenceDomainRegistryLogic.AchievementProgressKey='AchievementProgress'
            _PersistenceDomainRegistryLogic.GameplayFactOutboxKey='GameplayFactOutbox'
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'Resources','PlayerCore','PendingJobs','ActiveRun'} end
            _PersistenceDomainRegistryLogic.GetDescriptor=function()return {warnBytes=100000,maxBytes=200000} end
            payloads={Resources=string.rep('r',4000),PlayerCore=string.rep('c',4001),PendingJobs=string.rep('j',4001)}
            payloads.ActiveRun=string.rep('a',8001)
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
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Tag=tag}end
            storage.TransactSetByInfoAndWait=function(_,values)
                local plain={};for info,raw in pairs(values)do plain[info.Key]=raw end
                local code,keys=storage:TransactSetAndWait(plain)
                local infos={};for _,key in ipairs(keys)do table.insert(infos,{Key=key})end
                return code,infos
            end
            -- Synthetic byte-bucket payloads use an explicit legacy physical layout.
            coordinator._T.accountLayout={bundles={},confirmed={}}
            coordinator:Initialize()
        """)

    def test_dirty_balance_preparation_is_journaled_in_same_native_transaction(self):
        self.install_coordinator()
        self.lua.execute('''
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)return {componentType=key=='Resources' and 'script.PlayerResourceComponent' or 'unused',warnBytes=100000,maxBytes=200000}end
            resources.PayloadJson='{"gold":100}'
            coordinator:Initialize()
            resources.PrepareForPersistence=function(self)self.PayloadJson='{"gold":80}';payloads.Resources=self.PayloadJson end
            coordinator:MarkDomainDirty('Resources')
            assert(coordinator:SaveDirtyAndWait('AUTOSAVE'))
            assert(transactWrites==1 and batchWrites==0 and stored.Resources=='{"gold":80}')
            local found=false
            for key,raw in pairs(stored)do if string.sub(key,1,11)=='opsjournal:' then
                local doc=_HttpService:JSONDecode(raw);assert(doc.changes[1].before==100 and doc.changes[1].after==80);found=true
            end end
            assert(found and coordinator._T.liveOpsBalances['Resources.gold']==80)
        ''')

    def test_missing_journal_ack_blocks_success_even_when_game_domain_ack_exists(self):
        self.install_coordinator()
        self.lua.execute('''
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)return {componentType=key=='Resources' and 'script.PlayerResourceComponent' or 'unused',warnBytes=100000,maxBytes=200000}end
            resources.PayloadJson='{"gold":100}';coordinator:Initialize()
            resources.PayloadJson='{"gold":80}';payloads.Resources=resources.PayloadJson
            local native=storage.TransactSetByInfoAndWait
            storage.TransactSetByInfoAndWait=function(self,values)
                local code,infos=native(self,values);local result={}
                for _,info in ipairs(infos)do if string.sub(info.Key,1,11)~='opsjournal:' then table.insert(result,info)end end
                return code,result
            end
            coordinator:MarkDomainDirty('Resources')
            assert(not coordinator:SaveDirtyAndWait('AUTOSAVE'))
            assert(writes==1 and not manager.RequestReady and coordinator:IsDirty())
            assert(coordinator._T.liveOpsBalances['Resources.gold']==100)
        ''')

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
        self.assertEqual((row["requestedKeys"], row["attempts"], row["reason"]), (4, 1, "OTHER"))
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
        cases += [("ActiveRun", "MANUAL_COMMAND", 3)]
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
            assert(not _PersistenceWritePipelineLogic:CanUseSingleKeyBatch(coordinator:BuildPersistenceContext(), {'Resources'},'AUDIO_SETTINGS',receipt))
            assert(not _PersistenceWritePipelineLogic:CanUseSingleKeyBatch(coordinator:BuildPersistenceContext(), {},'AUDIO_SETTINGS',nil))
            assert(not _PersistenceWritePipelineLogic:CanUseSingleKeyBatch(coordinator:BuildPersistenceContext(), {'ActiveRun'},'MANUAL_CANCEL_BEFORE_ACTION',nil))
            assert(not _PersistenceWritePipelineLogic:CanUseSingleKeyBatch(coordinator:BuildPersistenceContext(), {'ActiveRun'},'MANUAL_RECOVERY_DISCARD',nil))
            assert(not _PersistenceWritePipelineLogic:CanUseSingleKeyBatch(coordinator:BuildPersistenceContext(), {'ActiveRun','Resources'},'MANUAL_COMMAND',nil))
            assert(not _PersistenceWritePipelineLogic:CanUseSingleKeyBatch(coordinator:BuildPersistenceContext(), {'Resources'},'MANUAL_COMMAND',nil))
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
            resources.PayloadJson='{"gold":10}'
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
            resources.PayloadJson='{"gold":20}'
            nativeCode=1000004
            local result=_PersistenceUnitOfWorkLogic:Commit(work,{reason='AUDIO_SETTINGS'})
            assert(not result.ok and resources.PayloadJson=='{"gold":10}' and manager.RequestReady)
            assert(not coordinator:CanWriteDomains({'Resources'}) and coordinator._T.pendingWriteRecovery~=nil)
            assert(stored.Resources=='{"gold":20}', 'memory rollback must not pretend to undo uncertain durable write')
        """)

    def test_manual_checkpoint_batch_uncertainty_preserves_durable_receipt_and_blocks_retry(self):
        for failure in ('missing_ack', 'timeout', 'partial', 'exception'):
            with self.subTest(failure=failure):
                self.install_coordinator()
                self.h.load_class('PersistenceUnitOfWorkLogic')
                self.lua.globals().failureKind = failure
                self.lua.execute('''
                    local before='{"schemaVersion":1,"version":7,"lastAction":"old","cargo":{"gold":3}}'
                    local after='{"schemaVersion":1,"version":8,"lastAction":"once","cargo":{"gold":9}}'
                    local state={PayloadJson=before,RestorePayload=function(self,raw)self.PayloadJson=raw end}
                    local resolve=owner.GetComponent
                    owner.GetComponent=function(self,name)
                        if name=='script.PlayerRunStateComponent' then return state end
                        return resolve(self,name)
                    end
                    _PersistenceDomainRegistryLogic.GetDescriptor=function()
                        return {componentType='script.PlayerRunStateComponent',warnBytes=100000,maxBytes=200000}
                    end
                    _PersistenceDomainRegistryLogic.CollectPayloadsResult=function()
                        return {ok=true,values={ActiveRun=state.PayloadJson}}
                    end
                    manager.MarkDomainsDirty=function(_,keys)coordinator:MarkDomainsDirty(keys)end
                    manager.SaveDomainsAtomicAndWait=function(_,keys,reason)
                        return coordinator:SaveAtomicKeysAndWait(keys,reason)
                    end
                    storage.BatchSetAndWait=function(_,values)
                        batchWrites=batchWrites+1
                        stored.ActiveRun=values.ActiveRun -- lost response AFTER the complete one-value commit
                        if failureKind=='exception' then error('lost native response') end
                        if failureKind=='missing_ack' then return 0,{} end
                        return failureKind=='partial' and 1000006 or 1000004,{'ActiveRun'}
                    end
                    local work=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=state,domainKey='ActiveRun'}})
                    assert(work.ok)
                    state.PayloadJson=after
                    local result=_PersistenceUnitOfWorkLogic:Commit(work,{reason='MANUAL_COMMAND'})
                    assert(not result.ok and state.PayloadJson==before and stored.ActiveRun==after,'memory/durable split')
                    assert(manager.RequestReady and coordinator:IsDirty(),'uncertain commit lost readiness or dirty generation')
                    assert(not coordinator:CanWriteDomains({'ActiveRun'}))
                    assert(coordinator:SaveDirtyAndWait('PERIODIC_EMPTY')) -- blocked keys never enter this batch
                    assert(not coordinator:SaveAtomicKeysAndWait({'ActiveRun'},'MANUAL_COMMAND'))
                    assert(batchWrites==1 and transactWrites==0)
                    local cold=_HttpService:JSONDecode(stored.ActiveRun)
                    assert(cold.version==8 and cold.lastAction=='once' and cold.cargo.gold==9)
                ''')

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
                self.assertEqual(row["attemptedModelCredits"], 8)
                self.assertEqual(self.lua.globals().manager.blocked,
                                 "ATOMIC_COMMIT_UNCERTAIN")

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
                    Environment.IsMakerPlay=function()return false end
                    _ProjectReadinessLogic={EnsureReady=function()return true end}
                    _PersistenceDomainRegistryLogic.GetLegacyStorageKeys=function()return {} end
                    manager.LoadBootstrapStoragePayloads=function(_,context)
                        _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.25
                        local values={Resources='{}',PlayerCore='{}',PendingJobs='{}',ActiveRun='{}'}
                        context.layout={bundles={},confirmed=copy(values)}
                        return {ok=true,payloads=values,physicalValues=copy(values),physicalRoots={'Resources','PlayerCore','PendingJobs','ActiveRun'}}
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
                        if name=='script.PlayerDBManagerComponent' then return manager end
                        if name=='script.CharacterDataComponent' then return {ReconcileRunLocks=function()return {changed=false}end} end
                        if name=='script.PlayerRunStateComponent' then return {GetData=function()return {}end} end
                        return get(self,name)
                    end
                    _AccountLoginHookRegistryLogic={RunLoginWithProgress=function(_,entity,control,progress)
                        assert(entity==owner and control.canContinue() and progress.owner==owner and not manager.RequestReady)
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
                 "TransactSetByInfoAndWait|TransactSetAndWait|UpdateAndWait|BatchDeleteAndWait|DeleteAndWait|"
                 "GetSortedAndWait|LoadNextPageAndWait|GetAsync|SetAsync|BatchGetAsync|"
                 "BatchSetAsync|UpdateAsync|TransactSetAsync|GetUserDataStoragePagesAndWait|GetPagesAndWait|GetVersionsAndWait|IncreaseAndWait")
        call_pattern = re.compile(r":(" + names + r")\s*\(")
        missing, observed = [], []
        sources = {}
        for source in (ROOT / "RootDesk/MyDesk").rglob("*.mlua"):
            text = source.read_text(encoding="utf-8-sig")
            masked = _LUA_WORDS.sub(
                lambda m: " " * len(m.group()) if m.group("string") or m.group("comment") else m.group(), text)
            sources[source.relative_to(ROOT).as_posix()] = (text, masked)

        # The batch primitive delegates observation to every caller. Verify both
        # its exact native shape and every current caller before recognizing it.
        primitive = "RootDesk/MyDesk/Shared/Storage/SharedStorageBatchLogic.mlua"
        delegated = {"ReadGlobal": "BatchGetAndWait", "Write": "BatchSetAndWait"}
        definitions = {name: body for name, _, body in method_bodies(sources[primitive][0])}
        self.assertEqual(
            sorted(call.group(1) for call in call_pattern.finditer(sources[primitive][1])),
            sorted(delegated.values()), "Batch primitive gained an unverified native call")
        for method, native in delegated.items():
            self.assertEqual([call.group(1) for call in call_pattern.finditer(definitions[method])], [native])
        delegate_pattern = re.compile(r"_SharedStorageBatchLogic:(ReadGlobal|Write)\s*\(")
        caller_counts = dict.fromkeys(delegated, 0)

        for path, (text, masked) in sources.items():
            for call in delegate_pattern.finditer(masked):
                method = call.group(1)
                caller_counts[method] += 1
                before, after = text[max(0, call.start()-550):call.start()], text[call.end():call.end()+500]
                location = f"{path}:{text.count(chr(10),0,call.start())+1}"
                if ("BeginStorageObservation" not in before or "pcall(function()" not in before
                        or '"' + delegated[method] + '"' not in before
                        or "FinishStorageObservation" not in after
                        or (method == "ReadGlobal" and "TrackStorageReadPages" not in after)):
                    missing.append(location + " (delegated " + delegated[method] + ")")
                else:
                    observed.append(location)

            for call in call_pattern.finditer(masked):
                if path == primitive and call.group(1) in delegated.values():
                    continue  # Exact one-native-call methods and all callers checked above.
                if re.search(r"\b_HttpService\s*$", masked[max(0, call.start()-40):call.start()]):
                    continue  # HTTP requests share method names but spend no DataStorage credit.
                before, after = text[max(0, call.start()-550):call.start()], text[call.end():call.end()+500]
                begin = "BeginStoragePageObservation" if call.group(1)=="LoadNextPageAndWait" else "BeginStorageObservation"
                location = f"{path}:{text.count(chr(10),0,call.start())+1}"
                if begin not in before or "FinishStorageObservation" not in after or "pcall(function()" not in before:
                    missing.append(location)
                else:
                    observed.append(location)
        self.assertTrue(all(caller_counts.values()), "A delegated native boundary has no verified callers")
        self.assertFalse(missing, "Unobserved native I/O: " + ", ".join(missing))
        self.assertGreaterEqual(len(observed), 35)


if __name__ == "__main__":
    unittest.main(verbosity=2)
