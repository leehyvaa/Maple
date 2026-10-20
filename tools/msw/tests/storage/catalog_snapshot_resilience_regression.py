"""Actual typed policy candidate, last-good/cold snapshot and shadow execution.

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
        self.native_catalog_port = self.lua.globals()._DataService.GetTable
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
        self.lua.globals()._DataService = self.lua.table_from({'GetTable': lambda _, name: self.native_catalog_port(None,name) if name=='CatalogReleaseIndexData' or name.startswith('RLS_') else datasets.get(name)})

    def test_released_snapshot_matches_actual_candidate_all_policies_and_endpoints(self):
        self.lua.execute('''
            assert(policy:EnsureLoaded())
            local released=policy:BuildReleasedSnapshot()
            assert(policy:ValidateSnapshot(released))
            for key,value in pairs(policy.ValuesByKey)do assert(released.values[key]==value,key)end
            assert(#policy.RequestRateLimitOrderedFunctions==expectedRateCount and #released.order==expectedRateCount)
            for name,row in pairs(policy.RequestRateLimitSpecsByFunction)do
                for key,value in pairs(row)do assert(released.byFunction[name][key]==value,name..key)end
            end
            assert(evaluated==1 and #events==0)
        ''')

    def test_cold_bad_policy_or_rate_table_uses_validated_release_when_enabled(self):
        for broken in ('PersistenceRuntimePolicyData', 'RequestRateLimitData'):
            self.rows = copy.deepcopy(self.original)
            self.rows.pop(broken)
            self.install()
            self.lua.execute('''
                policy.CatalogReady=false;policy._T.lastGood=nil
                assert(policy:EnsureLoaded())
                assert(policy._T.activeSource=='RELEASED_BASELINE')
                assert(policy:GetAutosaveIntervalSeconds()==600)
                assert(policy:EffectiveValidationSummary('RequestRateLimitData').count==expectedRateCount)
                assert(policy:EffectiveValidationSummary('PersistenceRuntimePolicyData').count==17)
            ''')

    def test_cold_flag_off_does_not_activate_fallback_but_existing_valid_state_survives_off(self):
        self.rows.pop('PersistenceRuntimePolicyData')
        self.install()
        self.lua.execute('fallback=false;assert(not policy:EnsureLoaded());assert(policy.ValuesByKey==nil)')
        self.rows = copy.deepcopy(self.original)
        self.install()
        self.lua.execute('assert(policy:EnsureLoaded());assert(policy.ValuesByKey.AUTOSAVE_INTERVAL_SECONDS==600)')
        self.rows.pop('RequestRateLimitData')
        self.install()
        self.lua.execute('''
            assert(policy:RefreshCandidate())
            assert(policy._T.activeSource=='LAST_GOOD')
            assert(policy:GetAutosaveIntervalSeconds()==600)
            assert(policy:GetRequestRateLimitSpec('RequestLoad').maxCalls==4)
        ''')

    def test_rejected_refresh_preserves_complete_set_and_later_valid_candidate_recovers(self):
        self.lua.execute('assert(policy:EnsureLoaded())')
        self.rows['RequestRateLimitData'][0]['maxCalls'] = '0'
        self.install()
        self.lua.execute('''
            assert(policy:RefreshCandidate())
            assert(policy._T.activeSource=='LAST_GOOD')
            assert(policy:GetRequestRateLimitSpec('RequestLoad').maxCalls==4)
            assert(#events==1 and events[1].eventType=='CATALOG_FALLBACK')
        ''')
        self.rows['RequestRateLimitData'][0]['maxCalls'] = '5'
        self.install()
        self.lua.execute('''
            assert(policy:RefreshCandidate())
            assert(policy._T.activeSource=='CANDIDATE')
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
            policy.CatalogReady=false;policy._T.lastGood=nil;enforce=true
            assert(policy:EnsureLoaded())
            assert(policy._T.activeSource=='RELEASED_BASELINE')
            assert(policy.ValuesByKey.CHARACTER_OPERATION_HISTORY_MAX==64)
            shadow=false;enforce=false;assert(policy:RefreshCandidate())
            assert(policy.ValuesByKey.CHARACTER_OPERATION_HISTORY_MAX==32)
        ''')

    def test_effective_manifest_uses_validated_snapshot_after_candidate_missing(self):
        manifest = self.rows['DataSetManifestData']
        manifest[:] = [row for row in manifest if row['dataSetName'] in self.rows]
        next(row for row in manifest if row['dataSetName']=='DataSetManifestData')['minRows']='3'
        self.rows.pop('RequestRateLimitData')
        self.install()
        self.lua.execute('''
            assert(policy:EnsureLoaded())
            local result=_ContentValidatorLogic:ValidateDataSetManifest()
            assert(result.ok,result.code)
            assert(result.dataSetCount==3 and result.total==20+expectedRateCount)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
