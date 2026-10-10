"""Runtime regressions for native storage calls that must stay observable and fail-open.

The authored mLua methods execute through ``mlua_test_harness``. DataStorage, clock,
and page cursors are explicit in-memory native ports; this is not Maker/native runtime
verification. The tests pin only observation side effects and preservation of the
existing storage result/call contract.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class _ObservationCase(unittest.TestCase):
    def new_harness(self, *classes):
        self.h = create_harness()
        self.lua = self.h.lua
        self.diag = self.h.load_class("DiagnosticLogLogic")
        self.lua.globals()._UtilLogic.ElapsedSeconds = 100
        self.diag.ConfigureStorageMetrics(self.diag, True)
        for name in classes:
            self.h.load_class(name)
        return self.lua

    def snapshot(self):
        value = self.diag.StorageMetricsSnapshot(self.diag)
        http = self.lua.globals()._HttpService
        return json.loads(http.JSONEncode(http, value))

    def bucket(self, site, method):
        rows = [row for row in self.snapshot()["buckets"]
                if row["site"] == site and row["methodName"] == method]
        self.assertEqual(len(rows), 1, f"missing/duplicate storage observation {site}/{method}: {self.snapshot()}")
        return rows[0]

    def assert_no_site(self, site):
        self.assertFalse([row for row in self.snapshot()["buckets"] if row["site"] == site], self.snapshot())

    def break_metrics(self):
        self.lua.execute(r'''
            _DiagnosticLogLogic.BeginStorageObservation=function() error('metrics-begin-only') end
            _DiagnosticLogLogic.BeginStoragePageObservation=function() error('metrics-page-only') end
            _DiagnosticLogLogic.FinishStorageObservation=function() error('metrics-finish-only') end
        ''')


class SupportObservationGapsRegression(_ObservationCase):
    def setUp(self):
        self.new_harness("SupportInquiryPolicyLogic", "SupportInquiryStorageLogic")
        self.lua.execute(r'''
            support = _SupportInquiryStorageLogic
            now = 100000
            ticketKey = 'ticket:actor:case-1234567890'
            blobId = 'blob-1234567890123456'
            getCode = 0
            pageCode = 0
            deleteCode = 0
            transactDeleteCode = 0
            nativeGet = 0
            nativeBatch = 0
            nativePage = 0
            nativeMove = 0
            nativeCurrent = 0
            nativeDelete = 0
            nativeTransactDelete = 0
            lastDeleteKeys = nil
            _OperatorAccountInspectionLogic = {IsProfileCode=function(_, profile) return profile == 'actor' end}
            _CoreSchemaLogic = {IsFiniteInteger=function(_, value, minimum, maximum)
                return type(value)=='number' and value==math.floor(value) and value>=minimum and value<=maximum
            end}
            _UtcSchedulePolicyLogic = {NowUtcMs=function() return now end}
            _SupportCaseDiscordStorageLogic = {Checksum=function(_, raw) return 77 end}
            DataStorageKeyInfo=function(key, version, tag) return {Key=key,Version=version,Tag=tag} end

            fullTicket = {schemaVersion=1,ticketId=ticketKey,profileCode='actor',createdAtUtcMs=now,
                body='body',expiresAtUtcMs=now+100000}
            fullRaw = _HttpService:JSONEncode(fullTicket)
            split = math.floor(#fullRaw/2)
            part1 = string.sub(fullRaw, 1, split)
            part2 = string.sub(fullRaw, split+1)
            headerRaw = _HttpService:JSONEncode({schemaVersion=1,ticketId=ticketKey,profileCode='actor',
                createdAtUtcMs=now,expiresAtUtcMs=now+100000,
                blob={id=blobId,total=2,bytes=#fullRaw,checksum=77}})
            quotaRaw = _HttpService:JSONEncode({schemaVersion=1,day=0,count=0,lastAcceptedUtcMs=0})

            pages = {index=1, IsLastPage=false}
            function pages:GetCurrentPageDatas()
                nativeCurrent=nativeCurrent+1
                if self.index==1 then
                    return {{KeyInfo={Key='supportblob:'..blobId..':1'},Value=part1}}
                end
                return {{KeyInfo={Key='supportblob:'..blobId..':2'},Value=part2}}
            end
            function pages:LoadNextPageAndWait()
                nativePage=nativePage+1
                return pageCode
            end
            function pages:MoveToNextPageAndWait()
                nativeMove=nativeMove+1
                self.index=2
                self.IsLastPage=true
                return 0
            end

            storage = {
                GetAndWait=function(_, key)
                    nativeGet=nativeGet+1
                    if getCode~=0 then return getCode,nil end
                    if string.sub(key,1,6)=='quota:' then return 0,quotaRaw end
                    if key==ticketKey then return 0,headerRaw end
                    return 1000002,nil
                end,
                BatchGetAndWait=function(_, keys)
                    nativeBatch=nativeBatch+1
                    assert(#keys==2)
                    pages.index=1;pages.IsLastPage=false
                    return 0,pages
                end,
                DeleteAndWait=function(_, key)
                    nativeDelete=nativeDelete+1
                    return deleteCode
                end,
                TransactDeleteAndWait=function(_, keys)
                    nativeTransactDelete=nativeTransactDelete+1
                    lastDeleteKeys=keys
                    return transactDeleteCode,keys
                end
            }
            _DataStorageService={GetGlobalDataStorage=function(_, name)
                assert(name=='DE_SUPPORT_INQUIRIES_V1')
                return storage
            end}
        ''')

    def reset_metrics(self):
        self.diag.ConfigureStorageMetrics(self.diag, True)

    def test_quota_blob_page_and_transaction_delete_report_actual_native_shape(self):
        self.lua.execute(r'''
            local quota=support:CheckQuota('actor',now)
            assert(quota.ok and nativeGet==1)
        ''')
        quota = self.bucket("SUPPORT_READ", "GetAndWait")
        self.assertEqual((quota["attempts"], quota["requestedKeys"], quota["attemptedModelCredits"]), (1, 1, 1))

        self.reset_metrics()
        self.lua.execute(r'''
            nativeGet,nativeBatch,nativePage,nativeMove,nativeCurrent=0,0,0,0,0
            local result=support:Read(ticketKey)
            assert(result.ok and result.ticket.body=='body')
            assert(nativeGet==1 and nativeBatch==1 and nativePage==1 and nativeMove==1 and nativeCurrent==2)
        ''')
        header = self.bucket("SUPPORT_READ", "GetAndWait")
        blob = self.bucket("SUPPORT_READ", "BatchGetAndWait")
        self.assertEqual((header["attempts"], header["pageLoads"]), (1, 0))
        self.assertEqual((blob["attempts"], blob["pageLoads"], blob["requestedKeys"]), (2, 1, 2))
        self.assertEqual(blob["returnedBytes"], len(self.lua.globals().fullRaw.encode("utf-8")))
        self.assertEqual(blob["incompleteReads"], 0)

        self.reset_metrics()
        self.lua.execute(r'''
            nativeGet,nativeDelete,nativeTransactDelete=0,0,0
            local result=support:Delete(ticketKey)
            assert(result.ok and nativeGet==1 and nativeDelete==0 and nativeTransactDelete==1)
            assert(#lastDeleteKeys==3)
        ''')
        deleted = self.bucket("SUPPORT_DELETE", "TransactDeleteAndWait")
        self.assertEqual((deleted["attempts"], deleted["requestedKeys"], deleted["attemptedModelCredits"]), (1, 3, 6))

    def test_delete_read_failure_never_records_or_executes_a_fake_delete(self):
        self.reset_metrics()
        self.lua.execute(r'''
            getCode=1000004
            nativeGet,nativeDelete,nativeTransactDelete=0,0,0
            local result=support:Delete(ticketKey)
            assert(not result.ok and result.code=='STORAGE_READ_FAILED')
            assert(nativeGet==1 and nativeDelete==0 and nativeTransactDelete==0)
        ''')
        self.assert_no_site("SUPPORT_DELETE")
        read = self.bucket("SUPPORT_READ", "GetAndWait")
        self.assertEqual((read["attempts"], read["failures"], read["lastErrorCode"]), (1, 1, 1000004))

    def test_support_observation_exceptions_preserve_native_results_without_retry(self):
        self.break_metrics()
        self.lua.execute(r'''
            getCode=0
            nativeGet,nativeBatch,nativePage,nativeMove,nativeDelete,nativeTransactDelete=0,0,0,0,0,0
            local quota=support:CheckQuota('actor',now)
            assert(quota.ok and nativeGet==1)
            nativeGet=0
            local read=support:Read(ticketKey)
            assert(read.ok and nativeGet==1 and nativeBatch==1 and nativePage==1 and nativeMove==1)
            nativeGet=0
            local deleted=support:Delete(ticketKey)
            assert(deleted.ok and nativeGet==1 and nativeDelete==0 and nativeTransactDelete==1)
        ''')


class SharedInitializerObservationGapRegression(_ObservationCase):
    def setUp(self):
        self.new_harness("SharedStorageLogic")
        self.lua.execute(r'''
            shared=_SharedStorageLogic
            increaseCalls=0
            targetSetCalls=0
            resetCalls=0
            nativeIncreaseCode=0
            nativeTicket=1
            _SharedStoragePolicyCatalogLogic={
                EnsureLoaded=function() return true end,
                GetInteger=function(_, key) return 30720 end,
                GetString=function(_, key) return key end,
                WaitBeforeCasRetry=function() end
            }
            sortable={
                IncreaseAndWait=function(_, key, delta)
                    increaseCalls=increaseCalls+1
                    return nativeIncreaseCode,nativeTicket
                end,
                SetAndWait=function(_, key, value) resetCalls=resetCalls+1 return 0 end
            }
            global={
                SetAndWait=function(_, key, value) targetSetCalls=targetSetCalls+1 return 0 end,
                GetAndWait=function() return 1000002,nil end
            }
            _DataStorageService={
                GetSortableDataStorage=function(_, name) assert(name=='DE_MAIL_INIT_V1');return sortable end,
                GetGlobalDataStorage=function(_, name) return global end
            }
        ''')

    def test_initializer_increase_is_observed_once_and_metrics_are_fail_open(self):
        self.lua.execute(r'''
            local result=shared:InitializeMailDocument('DE_GLOBAL_MAIL_V1','campaigns','{}')
            assert(result.ok and increaseCalls==1 and targetSetCalls==1 and resetCalls==0)
        ''')
        row = self.bucket("INITIALIZER_ELECTION", "IncreaseAndWait")
        self.assertEqual((row["attempts"], row["requestedKeys"], row["attemptedModelCredits"]), (1, 1, 1))

        self.break_metrics()
        self.lua.execute(r'''
            increaseCalls,targetSetCalls,resetCalls=0,0,0
            local result=shared:InitializeMailDocument('DE_GLOBAL_MAIL_V1','campaigns','{}')
            assert(result.ok and increaseCalls==1 and targetSetCalls==1 and resetCalls==0)
        ''')


class DirectoryObservationGapsRegression(_ObservationCase):
    def setUp(self):
        self.new_harness("SharedStorageLogic", "OperatorPlayerDirectoryLogic", "OperatorPlayerSummaryStorageLogic")
        self.lua.execute(r'''
            shared=_SharedStorageLogic
            directory=_OperatorPlayerDirectoryLogic
            nativeList=0
            nativePage=0
            nativeMove=0
            summaryReads=0
            summaryWrites=0
            nativeItemList=0
            summaryRaw=''
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 123456 end}
            _MasterDataValueLogic={CopyJsonSafe=function(_, value) return value end}
            _OperatorAccountFieldCatalogLogic={SummaryStorageName=function() return 'DE_OPERATOR_ACCOUNT_SUMMARY_V1' end}
            _SharedStoragePolicyCatalogLogic={EnsureLoaded=function() return true end,GetInteger=function() return 30720 end,
                GetString=function(_, key) return key end,WaitBeforeCasRetry=function() end}
            DataStorageKeyInfo=function(key, version, tag) return {Key=key,Version=version,Tag=tag} end

            pages={index=1,IsLastPage=false}
            function pages:GetCurrentPageDatas() return {} end
            function pages:LoadNextPageAndWait() nativePage=nativePage+1 return 0 end
            function pages:MoveToNextPageAndWait()
                nativeMove=nativeMove+1;self.index=2;self.IsLastPage=true;return 0
            end
            summaryStorage={
                GetAndWait=function(_, key) summaryReads=summaryReads+1 return 1000002,nil end,
                SetByInfoAndWait=function(_, info, raw)
                    summaryWrites=summaryWrites+1;summaryRaw=raw;return 0
                end
            }
            _DataStorageService={
                GetUserDataStoragePagesAndWait=function() nativeList=nativeList+1;pages.index=1;pages.IsLastPage=false;return 0,pages end,
                GetGlobalDataStorage=function(_, name)
                    if name=='DE_OPERATOR_CASES_V1' then return {GetPagesAndWait=function(_, tag)
                        assert(tag=='case');nativeItemList=nativeItemList+1
                        return 0,{IsLastPage=true,GetCurrentPageDatas=function()return {}end}
                    end} end
                    assert(name=='DE_OPERATOR_ACCOUNT_SUMMARY_V1');return summaryStorage
                end
            }
        ''')

    def test_directory_listing_next_page_and_summary_io_use_distinct_actual_methods(self):
        self.lua.execute(r'''
            local listing=shared:ReadAccountDirectoryPages()
            assert(listing.code==0 and nativeList==1)
            local state=directory:Projection()
            state.accountPages=listing.pages;state.accountOffset=1
            state.worker={phase='DISCOVERY',rows={},failures=0,attemptAt=123456,startedAt=123456}
            directory:ScanBudget(state,8)
            assert(state.discoveryComplete and nativePage==1 and nativeMove==1)
            local items=shared:ReadLiveOpsPages('DE_OPERATOR_CASES_V1','case')
            assert(items.code==0 and nativeItemList==1)
        ''')
        scan = self.bucket("LIVEOPS_LIST", "GetUserDataStoragePagesAndWait")
        self.assertEqual(scan["group"], "ListDataStorage")
        self.assertEqual((scan["attempts"], scan["pageLoads"], scan["attemptedModelCredits"]), (2, 1, 2))
        items = self.bucket("LIVEOPS_LIST", "GetPagesAndWait")
        self.assertEqual(items["group"], "List")
        self.assertEqual((items["attempts"], items["pageLoads"], items["attemptedModelCredits"]), (1, 0, 1))

        self.diag.ConfigureStorageMetrics(self.diag, True)
        self.lua.execute(r'''
            directory.PendingSummaries={['profile-a']={kind='DE_OPERATOR_ACCOUNT_SUMMARY',schemaVersion=1,profileCode='profile-a',resetEpoch=1,observedAtUtcMs=100}}
            directory._T.summaryAge=59
            directory:OnUpdate(1)
            assert(summaryReads==1 and summaryWrites==1 and summaryRaw~='')
        ''')
        read = self.bucket("LIVEOPS_STORAGE", "GetAndWait")
        write = self.bucket("LIVEOPS_STORAGE", "SetByInfoAndWait")
        self.assertEqual((read["attempts"], read["requestedKeys"]), (1, 1))
        self.assertEqual((write["attempts"], write["requestedKeys"]), (1, 1))
        self.assertGreater(write["writeBytes"], 0)

    def test_directory_summary_observation_exceptions_do_not_drop_native_write_or_retry(self):
        self.break_metrics()
        self.lua.execute(r'''
            summaryReads,summaryWrites=0,0
            directory.PendingSummaries={['profile-b']={kind='DE_OPERATOR_ACCOUNT_SUMMARY',schemaVersion=1,profileCode='profile-b',resetEpoch=1,observedAtUtcMs=200}}
            directory._T.summaryAge=59
            directory:OnUpdate(1)
            assert(summaryReads==1 and summaryWrites==1)
            assert(directory.PendingSummaries['profile-b']==nil and not directory._T.summaryBusy)
        ''')


class OperatorAuditObservationGapRegression(_ObservationCase):
    def setUp(self):
        self.new_harness("OperatorInspectionPolicyLogic", "OperatorAccountFieldCatalogLogic",
                         "OperatorAccountAuditStorageLogic")
        self.lua.execute(r'''
            audit=_OperatorAccountAuditStorageLogic
            nativeList=0
            nativePage=0
            nativeMove=0
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            function record(id, phase)
                return {Value=_HttpService:JSONEncode({kind='DE_OPERATOR_AUDIT',schemaVersion=1,
                    profileCode='actor',operationId=id,phase=phase,atUtcMs=100})}
            end
            pages={index=1,IsLastPage=false}
            function pages:GetCurrentPageDatas()
                if self.index==1 then return {record('op-1','INTENT')} end
                return {record('op-1','RESULT')}
            end
            function pages:LoadNextPageAndWait() nativePage=nativePage+1 return 0 end
            function pages:MoveToNextPageAndWait() nativeMove=nativeMove+1;self.index=2;self.IsLastPage=true;return 0 end
            storage={GetPagesAndWait=function(_, tag)
                assert(tag=='opsadm');nativeList=nativeList+1;pages.index=1;pages.IsLastPage=false;return 0,pages
            end}
            _DataStorageService={GetUserDataStorage=function(_, profile) assert(profile=='actor');return storage end}
        ''')

    def test_audit_list_tracks_initial_and_next_native_page_without_restarting_scan(self):
        self.lua.execute(r'''
            audit.Queries={}
            local first=audit:List('actor',{groupByOperation=false})
            assert(first.ok and first.nextCursor~='')
            local second=audit:List('actor',{cursor=first.nextCursor})
            assert(second.ok and second.enumerationComplete)
            assert(nativeList==1 and nativePage==1 and nativeMove==1)
        ''')
        row = self.bucket("LIVEOPS_STORAGE", "GetPagesAndWait")
        self.assertEqual((row["attempts"], row["pageLoads"], row["attemptedModelCredits"]), (2, 1, 2))


class SharedAuditPartitionBoundaryRegression(_ObservationCase):
    def setUp(self):
        self.new_harness("SharedStorageLogic", "MasterDataValueLogic")
        self.lua.execute(r'''
            shared=_SharedStorageLogic
            indexCode,indexCount,batchCode,pageCode=0,3,0,0
            indexReads,batchReads,pageLoads=0,0,0
            batchKeys=nil
            rows={ {KeyInfo={Key='day:0:record:3'},Value=''},
                   {KeyInfo={Key='day:0:record:1'},Value='future-raw'} }
            shared.OperationsPolicy={OPS_AUDIT_SNAPSHOT_MAX=50}
            pages={IsLastPage=true}
            function pages:GetCurrentPageDatas() return rows end
            function pages:LoadNextPageAndWait() pageLoads=pageLoads+1 return pageCode end
            function pages:MoveToNextPageAndWait() self.IsLastPage=true return 0 end
            counter={GetAndWait=function(_, day)
                assert(day=='day:0');indexReads=indexReads+1;return indexCode,indexCount
            end}
            storage={BatchGetAndWait=function(_, keys)
                batchReads=batchReads+1;batchKeys=keys;return batchCode,pages
            end}
            _DataStorageService={
                GetSortableDataStorage=function(_, name) assert(name=='AUDIT_INDEX_V2');return counter end,
                GetGlobalDataStorage=function(_, name) assert(name=='AUDIT');return storage end
            }
            function auditRead() return shared:ReadOperatorAuditPartition('AUDIT','day:0',100) end
        ''')

    def test_missing_and_zero_counter_are_empty_but_initial_io_failure_is_not(self):
        self.lua.execute(r'''
            indexCode,indexCount=1000002,nil
            local missing=auditRead()
            assert(missing.ok and missing.missing and #missing.keys==0 and next(missing.values)==nil)
            assert(indexReads==1 and batchReads==0)
            indexCode,indexCount=0,0
            local empty=auditRead()
            assert(empty.ok and not empty.missing and #empty.keys==0 and next(empty.values)==nil)
            assert(indexReads==2 and batchReads==0)
            for _,code in ipairs({1000004,1000005,42}) do
                indexCode,indexCount=code,nil
                local failed=auditRead()
                assert(not failed.ok and failed.code=='AUDIT_INDEX_READ_FAILED' and failed.nativeCode==code)
                assert(failed.resourceExhausted==(code==1000005) and batchReads==0)
            end
        ''')

    def test_invalid_counter_does_not_read_or_reinterpret_payload(self):
        self.lua.execute(r'''
            for _,count in ipairs({'', '3', false, -1, 1.5, math.huge, 0/0}) do
                indexCode,indexCount=0,count
                local result=auditRead()
                assert(not result.ok and result.code=='AUDIT_INDEX_INVALID' and batchReads==0)
            end
            -- c88beb9d (Docs/Operations/LiveOps_Console.md 2026-10-08): native Sortable absence is
            -- success 0 with a nil counter, so it is a missing partition, not an invalid index.
            indexCount=nil
            local absent=auditRead()
            assert(absent.ok and absent.missing and #absent.keys==0 and next(absent.values)==nil)
            assert(batchReads==0)
        ''')

    def test_batch_and_page_failures_remain_failures_with_native_codes(self):
        self.lua.execute(r'''
            batchCode=1000004
            local failed=auditRead()
            assert(not failed.ok and failed.code=='AUDIT_PARTITION_READ_FAILED' and failed.nativeCode==1000004)
            batchCode,pages=0,nil
            assert(auditRead().code=='AUDIT_PARTITION_READ_INVALID')
            pages={IsLastPage=false,GetCurrentPageDatas=function() return rows end,
                LoadNextPageAndWait=function() pageLoads=pageLoads+1 return 1000005 end,
                MoveToNextPageAndWait=function() error('must not advance failed page') end}
            failed=auditRead()
            assert(not failed.ok and failed.code==1000005 and failed.nativeCode==1000005)
            assert(pageLoads==1 and next(failed.values)==nil)
        ''')

    def test_missing_append_slot_and_present_empty_raw_are_distinct_without_writes(self):
        self.break_metrics()
        self.lua.execute(r'''
            local result=auditRead()
            assert(result.ok and indexReads==1 and batchReads==1)
            assert(#result.keys==3 and result.keys[1]=='day:0:record:3')
            assert(result.values['day:0:record:3']=='')
            assert(result.values['day:0:record:2']==nil)
            assert(result.values['day:0:record:1']=='future-raw')
            assert(rows[1].Value=='' and rows[2].Value=='future-raw')
        ''')

    def test_actual_operator_caller_never_certifies_failed_or_invalid_partition(self):
        self.h.load_class("OperatorAuditStorageLogic")
        self.lua.execute(r'''
            audit=_OperatorAuditStorageLogic
            audit.PolicyRules={OPS_AUDIT_RECORDS_PER_DAY_MAX=100,OPS_AUDIT_SNAPSHOT_DAYS=1,
                OPS_AUDIT_SNAPSHOT_MAX=50}
            audit.StorageName=function() return 'AUDIT' end
            audit.DayKey=function() return 'day:0' end
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 0 end}
            shared.Get=function() return {ok=true,value='',missing=true} end
            indexCode,indexCount=1000004,nil
            assert(audit:ReadAppendRows('AUDIT','day:0')==nil)
            assert(audit:BuildSnapshot()==nil and batchReads==0)
            indexCode,indexCount=1000002,nil
            assert(#audit:BuildSnapshot()==0 and batchReads==0)
            indexCode,indexCount=0,3
            assert(audit:BuildSnapshot()==nil,'present empty row certified a snapshot')
            rows={{KeyInfo={Key='day:0:record:1'},Value=_HttpService:JSONEncode({
                schemaVersion=2,recordId='kept',action='ACTION',target='target',
                ok=false,code='FAILED',atUtcMs=0})}}
            local result=audit:BuildSnapshot()
            assert(#result==1 and result[1].recordId=='kept' and result[1].ok==false)
            assert(rows[1].Value~='' and result[1].atUtcMs==0)
        ''')


class OperatorReceiptObservationGapRegression(_ObservationCase):
    def setUp(self):
        self.new_harness("SharedStorageLogic", "OperatorOperationReceiptStorageLogic", "OperatorOperationReceiptLogic")
        self.lua.execute(r'''
            receipt=_OperatorOperationReceiptLogic
            nativeReads=0
            receiptRaw='{"kind":"DE_OPERATOR_RECEIPT","schemaVersion":1}'
            storage={GetAndWait=function(_, key) nativeReads=nativeReads+1 return 0,receiptRaw end}
            _DataStorageService={GetUserDataStorage=function(_, profile) assert(profile=='actor');return storage end}
        ''')

    def test_receipt_read_observes_actual_get_and_metrics_fail_open(self):
        self.lua.execute(r'''
            local result=receipt:Read('actor','opsreceipt:v1:op-1:RECLAIM')
            assert(result.ok and not result.missing and result.value==receiptRaw and nativeReads==1)
        ''')
        row = self.bucket("LIVEOPS_STORAGE", "GetAndWait")
        self.assertEqual((row["attempts"], row["requestedKeys"]), (1, 1))
        self.assertEqual(row["returnedBytes"], len('{"kind":"DE_OPERATOR_RECEIPT","schemaVersion":1}'.encode("utf-8")))

        self.break_metrics()
        self.lua.execute(r'''
            nativeReads=0
            local result=receipt:Read('actor','opsreceipt:v1:op-2:RESTORE')
            assert(result.ok and result.value==receiptRaw and nativeReads==1)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
