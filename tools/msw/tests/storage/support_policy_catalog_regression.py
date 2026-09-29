"""Support UserDataSet policy: preserved values, atomic rejection and cache boundary."""
import csv
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
EXPECTED={
    "DAILY_LIMIT": 10,
    "WINDOW_SECONDS": 7200,
    "BUFFER_LIMIT": 500,
    "ATTACHMENT_BYTES": 420000,
    "INCIDENT_TEXT_BYTES": 240,
    "BODY_BYTES": 1800,
    "UPLOAD_CHUNK_BYTES": 6000,
    "UPLOAD_COOLDOWN_MS": 30000,
    "UPLOAD_TTL_MS": 300000,
    "SUBMIT_COOLDOWN_MS": 30000,
    "TICKET_RETENTION_MS": 2592000000,
    "LIST_SESSION_TTL_MS": 300000,
    "LIST_PAGE_SIZE": 5,
    "LIST_SCAN_MAX": 50,
    "INDEX_RETAINED": 15,
    "CLEANUP_BATCH": 20,
    "CLEANUP_INTERVAL_SECONDS": 600,
    "CLEANUP_DELAY_SECONDS": 60,
    "DISCORD_CONFIG_CACHE_SECONDS": 300,
    "DISCORD_PENDING_MAX": 100,
    "DISCORD_DISCOVERY_PAGE_SIZE": 5,
    "DISCORD_DISCOVERY_SCAN_MAX": 50,
    "DISCORD_DISCOVERY_SECONDS": 300,
    "DISCORD_RETRY_MAX_SECONDS": 86400,
    "DISCORD_SENDING_TIMEOUT_MS": 120000,
    "DISCORD_MAX_ATTEMPTS": 6,
    "DISCORD_RETRY_BASE_SECONDS": 60,
    "DISCORD_PROCESS_SECONDS": 10,
    "CASE_QUEUE_TTL_MS": 3600000,
    "CASE_COMPLETE_TTL_MS": 600000,
    "CASE_BACKOFF_MAX_SECONDS": 600,
    "CASE_BACKOFF_BASE_SECONDS": 10,
    "CASE_PROCESS_SECONDS": 3,
    "EVIDENCE_INTERVAL_MS": 10000,
    "EVIDENCE_TTL_MS": 300000,
    "EVIDENCE_PAGE_BYTES": 6000,
    "UPLOAD_INTERVAL_SECONDS": 0.6,
    "EXPORT_POLL_SECONDS": 3,
    "REQUEST_TIMEOUT_SECONDS": 35,
    "DIAGNOSTIC_PRUNE_SECONDS": 30,
    "DIAGNOSTIC_GROUP_SPAN_SECONDS": 60
}

class SupportPolicyCatalogRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness(); self.lua=self.h.lua
        self.catalog=self.lua.globals()._SupportPolicyCatalogLogic
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/SupportPolicyData.csv').open(encoding='utf-8-sig',newline='') as stream:
            self.rows=list(csv.DictReader(stream))
    def table(self,rows):
        return self.lua.table_from({'GetRowCount':lambda _:len(rows),'GetCell':lambda _,index,key:rows[int(index)-1].get(key,'')})
    def test_original_values_and_no_repeated_dataset_query(self):
        for key,value in EXPECTED.items():self.assertEqual(self.catalog.Rules[key],value,key)
        self.lua.execute("_DataService.GetTable=function()error('cache miss')end;assert(_SupportPolicyCatalogLogic:GetRules().BUFFER_LIMIT==500)")
    def test_all_required_keys_and_malformed_values_fail_closed(self):
        for key in EXPECTED:
            with self.subTest(missing=key):self.assertIsNone(self.catalog.ParseRules(self.catalog,self.table([r for r in self.rows if r['ruleId']!=key])))
        for value in ('','nan','inf','-1','0','0.5'):
            rows=[dict(r,value=value) if r['ruleId']=='BUFFER_LIMIT' else r for r in self.rows]
            self.assertIsNone(self.catalog.ParseRules(self.catalog,self.table(rows)))
        rows=[dict(r,value='51') if r['ruleId']=='LIST_PAGE_SIZE' else r for r in self.rows]
        self.assertIsNone(self.catalog.ParseRules(self.catalog,self.table(rows)))
        self.assertIsNone(self.catalog.ParseRules(self.catalog,self.table(self.rows+[self.rows[0]])))
    def test_unavailable_policy_cannot_publish_partial_or_zero_limits(self):
        self.catalog.Rules=None
        bad=self.table(self.rows[1:])
        self.lua.globals()._DataService=self.lua.table_from({'GetTable':lambda _,name:bad})
        self.assertFalse(self.catalog.EnsureLoaded(self.catalog))
        self.assertIsNone(self.catalog.Rules)
        self.lua.execute("local ok=pcall(function()_SupportPolicyCatalogLogic:GetRules()end);assert(not ok)")
    def test_prune_uses_one_policy_lookup_and_keeps_exact_window_boundary(self):
        self.h.load_class('SupportDiagnosticLogic',{'GetPolicy','Prune'})
        self.lua.execute('''
            local d=_SupportDiagnosticLogic
            local original=d.GetPolicy
            prune_policy_reads=0
            d.GetPolicy=function(self)
                prune_policy_reads=prune_policy_reads+1
                return original(self)
            end
            _UtilLogic.ElapsedSeconds=8000
            d.Entries={{firstAt=799,count=2},{firstAt=800,count=3},{firstAt=801,count=4}}
            d:Prune()
            assert(#d.Entries==2 and d.Entries[1].firstAt==800 and d.ExpiredEvents==2)
            assert(prune_policy_reads==1)
        ''')
    def test_initial_prune_delay_matches_subsequent_cycles(self):
        self.h.load_class('SupportDiagnosticLogic',{'GetPolicy','OnBeginPlay'})
        self.lua.execute("_SupportDiagnosticLogic:OnBeginPlay();assert(_SupportDiagnosticLogic.PruneCountdown==30)")

if __name__=='__main__':unittest.main(verbosity=2)
