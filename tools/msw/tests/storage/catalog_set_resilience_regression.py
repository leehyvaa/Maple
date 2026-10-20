"""Full actual typed catalog/readiness/cross-reference chain, isolated native CSV port.

No native storage calls are permitted. Host CPU/Lua heap measurements are not
Maker timing or published memory evidence. Every required catalog remains real.
"""
import copy
import csv
import json
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

DEPENDENCIES = [
    'CatalogRuntimeStateLogic', 'ProjectReadinessLogic', 'PersistenceDomainRegistryLogic',
    'CharacterDomainLogic', 'PersistenceDomainRegistrySupportLogic', 'PersistencePayloadCodecLogic',
    'DeterministicRandomLogic', 'CharacterAvatarPartCatalogSupportLogic',
    'AutoExplorationPolicyScalarSchemaSupportLogic', 'DungeonContentRepositoryLoaderLogic',
    'DungeonContentRepositoryParseLogic', 'SkillCatalogSupportLogic', 'SkillCatalogIntegrityPolicyLogic',
    'SkillCatalogCodecLogic', 'GrowthPolicyRulesLogic', 'ResourceEconomyCatalogSupportLogic',
    'EquipmentOptionContractLogic', 'ExplorationRuleCatalogLoaderLogic', 'ExplorationRuleCatalogParseLogic',
    'ExplorationRuleCatalogLoaderSupportLogic', 'UIPresentationFeatureCatalogLogic',
    'AutoBattlerAdoptionDataValidatorLogic', 'DimensionalInvasionDomainLogic',
    'DimensionalInvasionCatalogSupportLogic', 'DungeonCatalogLoaderLogic', 'DungeonCatalogParseLogic',
    'CombatElementKeyLogic',
]


class CatalogSetResilienceRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.manifest = json.loads((ROOT / 'tools/msw/fixtures/resilience/catalog_release_manifest.json').read_text(encoding='utf-8'))
        for name in cls.manifest['runtimeOwners'] + cls.manifest['runtimeStateParts'] + DEPENDENCIES:
            cls.h.load_class(name)
        cls.original = {}
        for path in (ROOT / 'RootDesk/MyDesk/Data/Catalogs').glob('*.csv'):
            with path.open(encoding='utf-8-sig', newline='') as stream:
                cls.original[path.stem] = list(csv.DictReader(stream))

    def setUp(self):
        self.lua = self.h.lua
        self.rows = copy.deepcopy(self.original)
        self.install()
        self.lua.execute('''
            _CatalogRuntimeStateLogic:Reset()
            repo=_GameDataRepositoryLogic;repo._T={}
            _CatalogReleasedSnapshotRepositoryLogic._T={}
            ready=_ProjectReadinessLogic;ready._T={};ready.IsReady=false;ready.LastCode=''
            fallback=true;shadow=true;enforce=false;events={};security_error_logs={}
            _ResiliencePolicyLogic={IsEnabled=function(_,name)
                if name=='RESILIENCE_CATALOG_FALLBACK_ENABLED' then return fallback end
                if name=='RESILIENCE_SHADOW_ENABLED' then return shadow end
                if name=='RESILIENCE_ENFORCE_ENABLED' then return enforce end
                return false
            end}
            _ResilienceReportLogic={Record=function(_,owner,event)table.insert(events,event)end,
                RecordRuleEvaluation=function()end}
            _DataStorageService=setmetatable({},{__index=function()error('CATALOG_NATIVE_DB_ACCESS')end})
            _SharedStorageLogic=setmetatable({},{__index=function()error('CATALOG_SHARED_DB_ACCESS')end})
        ''')

    def install(self):
        tables = {name: self.lua.table_from({
            'GetRowCount': lambda _, rows=rows: len(rows),
            'GetCell': lambda _, row, key, rows=rows: rows[row-1].get(key, ''),
            'FindRow': lambda _, key, value, rows=rows: next(
                (self.lua.table_from(row) for row in rows if row.get(key)==value), None),
        }) for name, rows in self.rows.items()}
        self.lua.globals()._DataService = self.lua.table_from({'GetTable': lambda _, name: tables.get(name)})

    def change_policy(self, value):
        next(row for row in self.rows['PersistenceRuntimePolicyData']
             if row['policyKey']=='AUTOSAVE_INTERVAL_SECONDS')['numberValue']=str(value)

    def assert_ready(self, kind):
        self.lua.globals().expectedKind = kind
        self.lua.execute('''
            assert(ready:EnsureReady(),ready.LastCode)
            assert(repo:ActiveKind()==expectedKind,repo:ActiveKind())
            assert(_ContentValidatorLogic:ValidateAll().ok)
            assert(repo._T.workingSource==nil)
        ''')

    def test_normal_full_typed_chain_keeps_current_revision_without_storage_io(self):
        self.lua.execute("collectgarbage('collect')")
        before = self.lua.eval("collectgarbage('count')")
        start = time.perf_counter()
        self.assert_ready('CANDIDATE')
        elapsed = time.perf_counter()-start
        self.lua.execute('''
            assert(_PersistenceRuntimePolicyCatalogLogic:GetAutosaveIntervalSeconds()==600)
            assert(#events==0)
        ''')
        print('CATALOG_HOST_MEASUREMENT '+json.dumps({'path':'NORMAL','seconds':round(elapsed,4),
            'luaHeapBeforeKiB':round(before,1),'luaHeapAfterKiB':round(self.lua.eval("collectgarbage('count')"),1),
            'datasets':self.manifest['datasets'],'rows':self.manifest['totalRows'],'extraDataStorage':0}))

    def test_cold_faults_restore_whole_release_instead_of_mixing_valid_fresh_policy(self):
        self.change_policy(900)
        self.rows.pop('SkillCatalogData')
        self.install()
        start=time.perf_counter()
        self.assert_ready('RELEASED')
        self.lua.execute('''
            assert(_PersistenceRuntimePolicyCatalogLogic:GetAutosaveIntervalSeconds()==600)
            assert(#events>=1 and events[#events].domain=='CATALOG_SET')
            assert(repo:GetTable('SkillCatalogData')~=nil)
        ''')
        print('CATALOG_HOST_MEASUREMENT '+json.dumps({'path':'COLD_FALLBACK','seconds':round(time.perf_counter()-start,4),
            'luaHeapAfterKiB':round(self.lua.eval("collectgarbage('count')"),1),'extraDataStorage':0}))

    def test_warm_bad_candidate_restores_every_typed_owner_and_raw_view_then_recovers(self):
        self.change_policy(900)
        self.install()
        self.assert_ready('CANDIDATE')
        self.change_policy(1200)
        self.rows.pop('SkillCatalogData')
        self.install()
        self.lua.execute('''
            fallback=false
            local previousRevision=repo.PublicRevision
            assert(ready:RefreshCatalogs())
            assert(ready.LastCode=='CATALOG_LAST_GOOD_ACTIVE')
            assert(repo:ActiveKind()=='CANDIDATE')
            assert(_PersistenceRuntimePolicyCatalogLogic:GetAutosaveIntervalSeconds()==900)
            assert(_ContentValidatorLogic:ValidateAll().ok)
            assert(repo.PublicRevision==previousRevision)
        ''')
        self.rows['SkillCatalogData']=copy.deepcopy(self.original['SkillCatalogData'])
        self.install()
        self.lua.execute('''
            assert(ready:RefreshCatalogs())
            assert(_PersistenceRuntimePolicyCatalogLogic:GetAutosaveIntervalSeconds()==1200)
            assert(_ContentValidatorLogic:ValidateAll().ok)
        ''')

    def test_cold_off_keeps_bootstrap_readers_and_later_verified_on_recovers_without_reconnect(self):
        self.rows.pop('SkillCatalogData')
        self.rows.pop('OperationsPolicyData')
        self.rows.pop('OperationalFlagData')
        self.install()
        self.lua.execute('''
            fallback=false
            assert(repo:GetTable('OperationsPolicyData')~=nil and repo:GetTable('OperationalFlagData')~=nil)
            assert(not ready:EnsureReady())
            assert(not repo:HasActiveRevision())
            assert(ready._T.candidateRejected)
            fallback=true
            local generation=repo._T.generation
            ready:OnUpdate(0.1)
            assert(ready.IsReady and repo._T.generation==generation)
            for index=1,20 do ready:OnUpdate(0.1) end
            assert(repo._T.generation==generation)
        ''')
        self.assert_ready('RELEASED')
        self.lua.execute('fallback=false;assert(ready:EnsureReady());assert(repo:ActiveKind()=="RELEASED")')

    def test_invalid_released_cross_reference_never_claims_ready(self):
        self.rows.pop('SkillCatalogData')
        self.install()
        self.lua.execute('''
            local actual=repo.ReleasedTable
            repo.ReleasedTable=function(self,name)
                if name=='SkillCatalogData' then return nil end
                return actual(self,name)
            end
            assert(not ready:EnsureReady())
            assert(not repo:HasActiveRevision() and ready._T.releasedRejected)
            repo.ReleasedTable=actual
        ''')

    def test_catalog_owned_cache_reset_preserves_registry_isolation_callback_ports(self):
        self.lua.execute('''
            local port=function() return 'preserved' end
            _PersistenceDomainRegistryLogic.LoadIsolationPort=port
            _PersistenceDomainRegistryLogic.LoadIsolationStatePort=port
            local snapshot=_CatalogRuntimeStateLogic:Capture()
            _CatalogRuntimeStateLogic:Reset();_CatalogRuntimeStateLogic:Restore(snapshot)
            assert(_PersistenceDomainRegistryLogic.LoadIsolationPort==port)
            assert(_PersistenceDomainRegistryLogic.LoadIsolationStatePort==port)
        ''')

    def test_client_revision_resets_public_caches_without_exposing_server_only_tables(self):
        self.lua.execute('''
            local snapshot=_CatalogReleasedSnapshotRepositoryLogic
            repo.IsClient=function()return true end;snapshot.IsClient=function()return true end
            repo:RegisterClientResetPort(function() _CatalogRuntimeStateLogic:ResetClient() end)
            repo.PublicRevision='RELEASED:'..snapshot.Revision
            _PresentationAssetCatalogLogic.IsReady=true
            assert(snapshot:IsPublic('PresentationAssetData'))
            assert(repo:GetTable('PresentationAssetData'):GetRowCount()>0)
            assert(not _PresentationAssetCatalogLogic.IsReady)
            _PresentationAssetCatalogLogic.IsClient=function()return true end
            _PresentationAssetCatalogLogic.IsServer=function()return false end
            assert(_PresentationAssetCatalogLogic:EnsureLoaded())
            assert(not snapshot:IsPublic('OperationalFlagData'))
            assert(repo:GetTable('OperationalFlagData')==nil)
            assert(repo:GetTable('SkillCatalogData')==nil)
            assert(snapshot:GetNative('OperationalFlagData')==nil)
            repo.IsClient=function()return false end;snapshot.IsClient=function()return false end
            _PresentationAssetCatalogLogic.IsClient=function()return false end
            _PresentationAssetCatalogLogic.IsServer=function()return true end
        ''')

    def test_native_and_frozen_whole_readiness_heap_comparison_after_gc(self):
        self.lua.execute("collectgarbage('collect')")
        start=time.perf_counter()
        self.lua.execute('assert(ready:ValidateWorkingSet(),ready.LastCode)')
        native_seconds=time.perf_counter()-start
        self.lua.execute("collectgarbage('collect')")
        native_heap=self.lua.eval("collectgarbage('count')")
        self.lua.execute('''
            _CatalogRuntimeStateLogic:Reset();repo._T={};ready._T={};ready.IsReady=false
            collectgarbage('collect')
        ''')
        start=time.perf_counter()
        self.assert_ready('CANDIDATE')
        frozen_seconds=time.perf_counter()-start
        self.lua.execute("collectgarbage('collect')")
        frozen_heap=self.lua.eval("collectgarbage('count')")
        print('CATALOG_HOST_MATCHED_HEAP '+json.dumps({'nativeValidationSeconds':round(native_seconds,4),
            'frozenValidationSeconds':round(frozen_seconds,4),'nativeAfterGcKiB':round(native_heap,1),
            'frozenAfterGcKiB':round(frozen_heap,1),'snapshotAdditionalKiB':round(frozen_heap-native_heap,1),
            'nativeSnapshotCsvUtf8Bytes':self.manifest['snapshotCsvUtf8Bytes'],
            'bothHarnessesIncludeNativeSnapshotCsvPorts':True,'makerMeasured':False}))

    def test_deployment_snapshot_generator_matches_all_current_csv_and_owner_fields(self):
        import subprocess
        result = subprocess.run(['node','tools/msw/builders/generate_catalog_snapshot.cjs','--check'],
                                cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)

    def test_multiple_catalog_fault_families_and_registry_schema_share_one_baseline(self):
        for name in ('DataSetManifestData', 'PersistenceRuntimePolicyData', 'PersistenceDomainData', 'EquipmentCatalogData',
                     'LeagueRuleData', 'ContentLocaleKeys'):
            with self.subTest(dataset=name):
                self.setUp()
                self.change_policy(900)
                self.rows.pop(name)
                self.install()
                self.assert_ready('RELEASED')
                self.lua.execute('assert(_PersistenceRuntimePolicyCatalogLogic:GetAutosaveIntervalSeconds()==600)')

    def test_native_snapshot_missing_corrupt_or_wrong_revision_never_becomes_ready(self):
        for fault in ('missing', 'changed_cell', 'changed_index'):
            with self.subTest(fault=fault):
                self.setUp()
                self.rows.pop('SkillCatalogData')
                if fault == 'missing':
                    self.rows.pop('RLS_SkillCatalogData')
                elif fault == 'changed_cell':
                    row = self.rows['RLS_SkillCatalogData'][0]
                    row[next(iter(row))] += '_CORRUPTED'
                else:
                    self.rows['CatalogReleaseIndexData'][0]['fingerprint'] = '17'
                self.install()
                self.lua.execute('assert(not ready:EnsureReady());assert(not repo:HasActiveRevision())')

    def test_native_companion_metadata_preserves_visibility_and_unique_identity(self):
        data=ROOT / 'RootDesk/MyDesk/Data/Catalogs'
        ids=set()
        for entry in self.manifest['entries']:
            original=json.loads((data/(entry['name']+'.userdataset')).read_text(encoding='utf-8-sig'))
            released=json.loads((data/(entry['snapshotName']+'.userdataset')).read_text(encoding='utf-8-sig'))
            old,new=original['ContentProto']['Json'],released['ContentProto']['Json']
            self.assertEqual(old['serveronly'],new['serveronly'])
            self.assertNotEqual(old['id'],new['id'])
            self.assertNotIn(new['id'],ids);ids.add(new['id'])
            self.assertEqual(released['EntryKey'],'userdataset://'+new['id'])
            self.assertEqual(new['name'],entry['snapshotName'])
            self.assertEqual(released['UseService'],1 if old['serveronly'] else 0)
            self.assertEqual(released['UsePublish'],1)
        self.assertEqual(len(ids),205)

    def test_live_runtime_off_cache_is_outside_catalog_cache_reset(self):
        self.h.load_class('LiveOpsCatalogLogic')
        self.h.load_class('OperationalFlagLogic')
        self.lua.execute('''
            _OperationalFlagLogic.Values={sentinel='runtime-off'}
            _OperationalFlagLogic.CommittedOffRevisions={retained=31}
            _OperationalFlagLogic.LastVerifiedAt=42
            _LiveOpsCatalogLogic.StorageRevision=17
            _LiveOpsCatalogLogic.Flags={sentinel='verified-current'}
            local flags=_LiveOpsCatalogLogic.Flags
            local values=_OperationalFlagLogic.Values
            local state=_CatalogRuntimeStateLogic:Capture()
            _CatalogRuntimeStateLogic:Reset();_CatalogRuntimeStateLogic:Restore(state)
            assert(_OperationalFlagLogic.Values==values and _LiveOpsCatalogLogic.Flags==flags)
            assert(_OperationalFlagLogic.CommittedOffRevisions.retained==31)
            assert(_OperationalFlagLogic.LastVerifiedAt==42)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
