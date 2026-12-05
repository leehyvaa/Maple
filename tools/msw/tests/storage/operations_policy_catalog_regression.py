"""Operations UserDataSet policy: preserved values, atomic rejection and cache boundary."""
import csv
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
EXPECTED={
    "OPS_UI_CASE_INPUT_MAX": 1800,
    "MAILBOX_ENTRIES_MAX": 100,
    "MAIL_TERMINAL_RETENTION_DAYS": 30,
    "MAIL_TERMINAL_HISTORY_MAX": 32,
    "MAIL_CAMPAIGNS_MAX": 64,
    "ENGRAVING_INHERITANCE_RECEIPTS_MAX": 64,
    "FACT_RECEIPTS_MAX": 256,
    "ATTENDANCE_CHECK_SECONDS": 60,
    "COMMERCE_DAILY_CHECK_SECONDS": 60,
    "RESOURCE_SUPPORT_RECEIPTS_MAX": 20,
    "REQUEST_SNAPSHOT_CACHE_SECONDS": 5,
    "REQUEST_DISPATCH_CACHE_SECONDS": 5,
    "REQUEST_QUEUE_MAX": 16,
    "UI_REQUEST_TIMEOUT_SECONDS": 12,
    "UI_APPEARANCE_TIMEOUT_SECONDS": 8,
    "UI_PROMOTION_TIMEOUT_SECONDS": 30,
    "OPS_CASE_ITEM_SUMMARY_MAX": 20,
    "SUPPORT_CASE_ENTITLEMENTS_MAX": 40,
    "MARKET_RETIRED_LISTINGS_MAX": 32,
    "MAIL_DELIVERIES_MAX": 64,
    "ACCOUNT_ACTIVITY_SECONDS": 60,
    "OPS_CASE_RESPONSE_RETAINED": 128,
    "OPS_CASE_RESPONSE_WINDOW_MS": 7200000,
    "OPS_CASE_REFERENCE_MAX": 32,
    "OPS_CASE_RECORD_MAX": 80,
    "OPS_BULK_TARGET_MAX": 20,
    "OPS_BULK_RECIPIENT_TEXT_MAX": 1800,
    "OPS_CURSOR_TTL_SECONDS": 600,
    "OPS_BULK_CLEANUP_SECONDS": 300,
    "OPS_REASON_MIN": 4,
    "OPS_PRIVILEGED_REASON_MIN": 8,
    "OPS_REASON_MAX": 180,
    "OPS_CASE_BODY_MAX": 240,
    "OPS_CASE_HISTORY_RETAINED": 12,
    "OPS_CLEANUP_SECONDS": 60,
    "OPS_LEAGUE_RECHARGE_AMOUNT": 10,
    "OPS_NOTICE_SECONDS": 8,
    "OPS_MAIL_RETENTION_DAYS": 7,
    "OPS_STORAGE_READ_INTERVAL_SECONDS": 20,
    "OPS_USER_READ_INTERVAL_SECONDS": 5,
    "OPS_SCAN_TTL_SECONDS": 1800,
    "OPS_SCAN_LIMIT_MAX": 1000,
    "OPS_ARCHIVE_INTERVAL_SECONDS": 30,
    "OPS_AUDIT_FLUSH_SECONDS": 30,
    "OPS_DETAIL_CLEANUP_SECONDS": 10,
    "OPS_DETAIL_CACHE_SECONDS": 120,
    "OPS_PAGE_SIZE": 25,
    "OPS_PAGE_MAX": 50,
    "OPS_FILTER_MAX": 10,
    "OPS_ASSET_SELECTION_MAX": 20,
    "OPS_PREVIEW_TTL_MS": 120000,
    "OPS_RECLAIM_CURRENCY_MAX": 1000000000000,
    "OPS_RECLAIM_CRYSTAL_MAX": 1000000000,
    "OPS_RECLAIM_ITEM_MAX": 1000000,
    "OPS_DIRECTORY_SCAN_BUDGET": 8,
    "OPS_DIRECTORY_MATCH_MAX": 4000,
    "OPS_DIRECTORY_SUMMARY_SECONDS": 60,
    "OPS_RESTRICTION_CACHE_SECONDS": 30,
    "OPS_RESTRICTION_MAX_HOURS": 720,
    "OPS_AUDIT_RECORDS_PER_DAY_MAX": 2048,
    "OPS_AUDIT_SNAPSHOT_DAYS": 7,
    "OPS_AUDIT_SNAPSHOT_MAX": 50,
    "OPS_INBOX_MAX": 32,
    "OPS_ROSTER_MAX": 64,
    "OPS_PENDING_GRANTS_MAX": 16,
    "OPS_APPROVAL_TTL_DAYS": 7,
    "OPS_UI_ACCOUNT_TIMEOUT_SECONDS": 30,
    "OPS_UI_COMMAND_TIMEOUT_SECONDS": 45,
    "OPS_UI_HISTORY_MAX": 32,
    "OPS_UI_EXPORT_TIMEOUT_SECONDS": 15,
    "ANALYTICS_FLUSH_SECONDS": 15,
    "ANALYTICS_WINDOW_MS": 60000,
    "ANALYTICS_WINDOW_ATTEMPTS": 8,
    "ANALYTICS_ITEM_TTL_MS": 600000,
    "ANALYTICS_BATCH_MAX": 128,
    "OBSERVATION_GROUP_MAX": 64,
    "OBSERVATION_PROFILE_MAX": 200,
    "OBSERVATION_CHANGE_MAX": 20,
    "OBSERVATION_ECONOMY_MAX": 20,
    "OBSERVATION_RETENTION_MS": 2592000000,
    "OBSERVATION_CURSOR_TTL_SECONDS": 600,
    "OBSERVATION_ARCHIVE_SECONDS": 30,
    "OBSERVATION_URGENT_FLUSH_SECONDS": 60,
    "OBSERVATION_FLUSH_SECONDS": 900,
    "CATALOG_RECONCILE_SECONDS": 300,
    "CATALOG_REFRESH_DELAY_SECONDS": 0.1,
    "FLAG_RECONCILE_SECONDS": 300,
    "FLAG_MAX_VERIFIED_AGE_SECONDS": 660,
    "FLAG_FAILURE_RETRY_SECONDS": 15,
    "ACTIVITY_RETRY_MS": 30000,
    "ACTIVITY_FLUSH_SECONDS": 300,
    "JOURNAL_ARCHIVE_BATCH_MAX": 25,
    "JOURNAL_ARCHIVE_SECONDS": 300,
    "TRANSPORT_CONFIG_CACHE_SECONDS": 300,
    "MAIL_RECEIPTS_MAX": 256,
    "MAIL_POLL_SECONDS": 5,
    "MAIL_RECONCILE_SECONDS": 30,
    "DIAGNOSTIC_CHANNEL_BUDGET": 200,
    "DIAGNOSTIC_STORAGE_BUCKET_LIMIT": 128
}

class OperationsPolicyCatalogRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness(); self.lua=self.h.lua
        self.catalog=self.lua.globals()._OperationsPolicyCatalogLogic
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/OperationsPolicyData.csv').open(encoding='utf-8-sig',newline='') as stream:
            self.rows=list(csv.DictReader(stream))
    def table(self,rows):
        return self.lua.table_from({'GetRowCount':lambda _:len(rows),'GetCell':lambda _,index,key:rows[int(index)-1].get(key,'')})
    def test_original_values_and_no_repeated_dataset_query(self):
        for key,value in EXPECTED.items():self.assertEqual(self.catalog.Rules[key],value,key)
        self.lua.execute("_DataService.GetTable=function()error('cache miss')end;assert(_OperationsPolicyCatalogLogic:GetRules().ANALYTICS_BATCH_MAX==128)")
    def test_all_required_keys_and_malformed_values_fail_closed(self):
        for key in EXPECTED:
            with self.subTest(missing=key):self.assertIsNone(self.catalog.ParseRules(self.catalog,self.table([r for r in self.rows if r['ruleId']!=key])))
        for value in ('','nan','inf','-1','0','0.5'):
            rows=[dict(r,value=value) if r['ruleId']=='ANALYTICS_BATCH_MAX' else r for r in self.rows]
            self.assertIsNone(self.catalog.ParseRules(self.catalog,self.table(rows)))
        rows=[dict(r,value='299') if r['ruleId']=='FLAG_MAX_VERIFIED_AGE_SECONDS' else r for r in self.rows]
        self.assertIsNone(self.catalog.ParseRules(self.catalog,self.table(rows)))
        self.assertIsNone(self.catalog.ParseRules(self.catalog,self.table(self.rows+[self.rows[0]])))
    def test_unavailable_policy_cannot_publish_partial_or_zero_limits(self):
        self.catalog.Rules=None
        bad=self.table(self.rows[1:])
        self.lua.globals()._DataService=self.lua.table_from({'GetTable':lambda _,name:bad})
        self.assertFalse(self.catalog.EnsureLoaded(self.catalog))
        self.assertIsNone(self.catalog.Rules)
        self.lua.execute("local ok=pcall(function()_OperationsPolicyCatalogLogic:GetRules()end);assert(not ok)")

    def test_request_timeout_boundary_and_recovery_never_replays_mutation(self):
        self.h.load_class("UIScreenRequestSessionLogic")
        self.h.load_class("UIRequestWaitLogic")
        # 1fc5ce99b: an armed presentation wait shortens the screen deadline to 10s;
        # UI_REQUEST_TIMEOUT_SECONDS=12 remains the deadline when that registration fails.
        self.lua.execute("""
            local f = _UIScreenRequestSessionLogic
            local function scenario(deadline)
                local session = f:Begin()
                assert(f:Track(session, "Buy", "one") and session.remaining == deadline)
                assert(not f:AdvanceTimeout(session, deadline - 0.01))
                assert(f:AdvanceTimeout(session, 0.02) and session.recovering)
                assert(not f:Track(session, "Buy", "two"))
                assert(f:Track(session, "GetSnapshot", "read"))
                assert(not f:Accept(session, "Buy", "one"))
                assert(f:Accept(session, "GetSnapshot", "read"))
                f:ConfirmRecovery(session)
                assert(f:CanRequest(session))
            end
            local waits = _UIRequestWaitLogic
            _UIRequestWaitLogic = nil
            scenario(12)
            _UIRequestWaitLogic = waits
            waits:OnEndPlay()
            scenario(10)
        """)

    def test_repeating_checks_preserve_period_and_initial_delay(self):
        self.h.load_class("GameplayFactOutboxLogic", {"OnBeginPlay", "GetOperationsPolicy"})
        self.h.load_class("CommerceApplicationLogic", {"OnBeginPlay", "GetOperationsPolicy"})
        self.lua.execute("""
            local timers = {}
            _TimerService = {SetTimerRepeat=function(self, callback, interval, delay)
                table.insert(timers,{interval=interval,delay=delay}) return #timers end}
            _AccountLoginHookRegistryLogic={RegisterOrdered=function()end}
            _GameplayFactOutboxLogic:OnBeginPlay()
            _CommerceApplicationLogic:OnBeginPlay()
            assert(#timers==2)
            for _, timer in ipairs(timers) do assert(timer.interval==60 and timer.delay==60) end
        """)

if __name__=='__main__':unittest.main(verbosity=2)
