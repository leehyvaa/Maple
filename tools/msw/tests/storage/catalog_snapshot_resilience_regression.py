"""Actual canonical policy validation and shadow execution; snapshot fallback was removed.

DataService delivery and report output are host ports. No Maker/runtime timing,
live database, global catalog-set availability, or schema migration is claimed.
"""
import copy
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class CatalogSnapshotResilienceRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PersistenceRuntimePolicyCatalogLogic')
        self.h.load_class('PersistenceCodecAliasCatalogLogic')
        self.h.load_class('ContentValidatorLogic', {'BuildIdSet', 'ValidateDataSetManifest'})
        self.lua = self.h.lua
        directory = ROOT / 'RootDesk/MyDesk/Data/Catalogs'
        self.rows = {}
        for name in ('DataSetManifestData', 'PersistenceRuntimePolicyData', 'RequestRateLimitData'):
            with (directory / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
                self.rows[name] = list(csv.DictReader(stream))
        self.original = copy.deepcopy(self.rows)
        self.lua.globals().expectedRateCount = len(self.rows['RequestRateLimitData'])
        self.install()
        self.lua.execute('''
            policy=_PersistenceRuntimePolicyCatalogLogic
            fallback=true;shadow=true;enforce=false;events={};evaluated=0
            _ResiliencePolicyLogic={IsEnabled=function(_,name)
                if name=='RESILIENCE_CATALOG_FALLBACK_ENABLED' then return fallback end
                if name=='RESILIENCE_SHADOW_ENABLED' then return shadow end
                if name=='RESILIENCE_ENFORCE_ENABLED' then return enforce end
                return false
            end}
            _ResilienceReportLogic={Record=function(_,owner,event)table.insert(events,event)end,
                RecordRuleEvaluation=function(_,rule,count)evaluated=evaluated+count end}
            _DataStorageService=setmetatable({},{__index=function()error('catalog storage IO')end})
            _SharedStorageLogic=setmetatable({},{__index=function()error('catalog shared storage IO')end})
        ''')

    def install(self):
        datasets = {name: self.lua.table_from({
            'GetRowCount': lambda _, rows=rows: len(rows),
            'GetCell': lambda _, row, key, rows=rows: rows[row-1].get(key, ''),
        }) for name, rows in self.rows.items()}
        self.lua.globals()._DataService = self.lua.table_from({'GetTable': lambda _, name: datasets.get(name)})

    def test_canonical_policy_and_endpoint_rows_validate_without_snapshot(self):
        self.lua.execute('''
            assert(policy:EnsureLoaded())
            assert(#policy.RequestRateLimitOrderedFunctions==expectedRateCount)
            assert(policy:GetAutosaveIntervalSeconds()==600)
            assert(evaluated==1 and #events==0)
        ''')

    def test_cold_bad_policy_or_rate_table_is_unavailable_even_with_old_flag_enabled(self):
        for broken in ('PersistenceRuntimePolicyData', 'RequestRateLimitData'):
            self.rows = copy.deepcopy(self.original)
            self.rows.pop(broken)
            self.install()
            self.lua.execute('''
                policy.CatalogReady=false
                assert(not policy:EnsureLoaded())
                assert(policy.ValuesByKey==nil and policy.RequestRateLimitSpecsByFunction==nil)
            ''')

    def test_old_fallback_flag_does_not_restore_invalid_canonical_rules(self):
        self.rows.pop('PersistenceRuntimePolicyData')
        self.install()
        self.lua.execute('fallback=false;assert(not policy:EnsureLoaded());assert(policy.ValuesByKey==nil)')
        self.rows = copy.deepcopy(self.original)
        self.install()
        self.lua.execute('assert(policy:EnsureLoaded());assert(policy.ValuesByKey.AUTOSAVE_INTERVAL_SECONDS==600)')
        self.rows.pop('RequestRateLimitData')
        self.install()
        self.lua.execute('''
            assert(not policy:RefreshCandidate())
            assert(policy.ValuesByKey==nil and policy:GetRequestRateLimitSpec('RequestLoad')==nil)
        ''')

    def test_rejected_refresh_clears_invalid_authority_and_later_canonical_fix_recovers(self):
        self.lua.execute('assert(policy:EnsureLoaded())')
        self.rows['RequestRateLimitData'][0]['maxCalls'] = '0'
        self.install()
        self.lua.execute('''
            assert(not policy:RefreshCandidate())
            assert(policy.RequestRateLimitSpecsByFunction==nil)
            assert(#events==1 and events[1].eventType=='CATALOG_INVALID')
        ''')
        self.rows['RequestRateLimitData'][0]['maxCalls'] = '5'
        self.install()
        self.lua.execute('''
            assert(policy:RefreshCandidate())
            assert(policy:GetRequestRateLimitSpec('RequestLoad').maxCalls==5)
        ''')

    def test_new_limit_rule_reports_in_shadow_and_only_enforce_rejects_candidate(self):
        row = next(row for row in self.rows['PersistenceRuntimePolicyData']
                   if row['policyKey'] == 'CHARACTER_OPERATION_HISTORY_MAX')
        row['numberValue'] = '32'
        self.install()
        self.lua.execute('''
            assert(policy:EnsureLoaded())
            assert(policy.ValuesByKey.CHARACTER_OPERATION_HISTORY_MAX==32)
            assert(evaluated==1 and #events==1 and events[1].eventType=='SHADOW_WOULD_REJECT')
            policy.CatalogReady=false;enforce=true
            assert(not policy:EnsureLoaded())
            assert(policy.ValuesByKey==nil)
            shadow=false;enforce=false;assert(policy:RefreshCandidate())
            assert(policy.ValuesByKey.CHARACTER_OPERATION_HISTORY_MAX==32)
        ''')

    def test_manifest_does_not_hide_missing_canonical_rate_table_with_effective_cache(self):
        manifest = self.rows['DataSetManifestData']
        manifest[:] = [row for row in manifest if row['dataSetName'] in self.rows]
        next(row for row in manifest if row['dataSetName']=='DataSetManifestData')['minRows']='3'
        next(row for row in manifest if row['dataSetName']=='DataSetManifestData')['cardinalityMode']='MINIMUM'
        self.rows.pop('RequestRateLimitData')
        self.install()
        self.lua.execute('''
            assert(not policy:EnsureLoaded())
            local result=_ContentValidatorLogic:ValidateDataSetManifest()
            assert(not result.ok and result.code=='DATASET_MISSING' and result.dataSetName=='RequestRateLimitData')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
