"""Actual canonical catalogs and deployment validation; no fallback source exists.

DataService and native storage poison are explicit host ports. Maker timing,
platform registration, and published memory are separate verification steps.
"""
import copy,csv,json,sys,time,unittest,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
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
OWNERS=['AllianceCatalogLogic', 'ChampionsLeagueCatalogLogic', 'ResourceLedgerCatalogLogic', 'FacilityPresentationRuleCatalogLogic', 'EquipmentCatalogLogic', 'InventoryOperationCatalogLogic', 'ItemUseCatalogLogic', 'WeaponSourceCatalogLogic', 'LeagueCatalogLogic', 'LeagueEmblemCatalogLogic', 'MailCatalogLogic', 'MarketCatalogLogic', 'ObjectiveCatalogLogic', 'OperatorAccountFieldCatalogLogic', 'OperatorCatalogLogic', 'CalendarRuleCatalogLogic', 'MonetizationCatalogLogic', 'ResourceEconomyCatalogLogic', 'SquadRuleCatalogLogic', 'SupportPolicyCatalogLogic', 'CharacterGenerationCatalogLogic', 'CharacterLifecycleCatalogLogic', 'CharacterProgressionRepositoryLogic', 'CharacterRelationshipCatalogLogic', 'CharacterTemplateCatalogLogic', 'PersonalityCatalogLogic', 'StarterAppearanceCatalogLogic', 'CombatDefinitionRepositoryLogic', 'CombatRuntimeCatalogLogic', 'CombatSpatialCatalogLogic', 'DungeonCombatCatalogLogic', 'HeadlessCombatLoadoutCatalogLogic', 'CombatSkillCatalogLogic', 'MonsterSkillCatalogLogic', 'SkillCatalogLogic', 'SkillCompatibilityCatalogLogic', 'SkillDefinitionCatalogLogic', 'SkillEconomyCatalogLogic', 'SkillGrowthRuleCatalogLogic', 'SkillInheritanceCatalogLogic', 'SkillSourceCatalogLogic', 'UniqueSkillEvolutionCatalogLogic', 'DialogCatalogLogic', 'ExpeditionPresentationRuleCatalogLogic', 'AutoExplorationPolicyCatalogLogic', 'ContentBuildCatalogLogic', 'DungeonCatalogLogic', 'DungeonContentRepositoryLogic', 'ExplorationRuleCatalogLogic', 'ManualExplorationPresentationCatalogLogic', 'MutationCatalogLogic', 'SnapshotMatchCatalogLogic', 'TreasureChestRewardCatalogLogic', 'RuleCodexCatalogLogic', 'ContentValidatorLogic', 'FeatureCatalogLogic', 'SystemTextCatalogLogic', 'MasterDataRepositoryLogic', 'PresentationEffectCatalogLogic', 'AutoBattlerAdoptionCatalogLogic', 'CombatVisualPresetCatalogLogic', 'GrowthItemCatalogLogic', 'LanguageOptionCatalogLogic', 'LocalizedUIBindingCatalogLogic', 'PartyStatusHudPresentationCatalogLogic', 'PresentationAssetCatalogLogic', 'PresentationAssetVariantCatalogLogic', 'PresentationCopyCatalogLogic', 'ScreenShakeCatalogLogic', 'SoundVolumeCatalogLogic', 'UIMotionPresetCatalogLogic', 'UIPresentationRuleCatalogLogic', 'UIScreenFocusPolicyCatalogLogic', 'PersistenceCodecAliasCatalogLogic', 'PersistenceDomainRegistryLogic', 'PersistenceRuntimePolicyCatalogLogic', 'SharedStoragePolicyCatalogLogic']


class CatalogSetResilienceRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        for name in OWNERS+DEPENDENCIES+['CatalogFeatureAvailabilityLogic']:
            if list((ROOT/'RootDesk/MyDesk').rglob(name+'.mlua')):self.h.load_class(name)
        self.lua=self.h.lua
        self.original={}
        for path in (ROOT/'RootDesk/MyDesk/Data/Catalogs').glob('*.csv'):
            with path.open(encoding='utf-8-sig',newline='')as stream:self.original[path.stem]=list(csv.DictReader(stream))
        self.rows=copy.deepcopy(self.original);self.install()
        self.lua.execute("""
            repo=_GameDataRepositoryLogic;events={};security_error_logs={}
            _ResiliencePolicyLogic={IsEnabled=function(_,key)return key=='RESILIENCE_SHADOW_ENABLED'end}
            _ResilienceReportLogic={Record=function(_,owner,event)table.insert(events,event)end,RecordRuleEvaluation=function()end}
            _DataStorageService=setmetatable({},{__index=function()error('CATALOG_NATIVE_DB_ACCESS')end})
            _SharedStorageLogic=setmetatable({},{__index=function()error('CATALOG_SHARED_DB_ACCESS')end})
        """)

    def install(self):
        tables={name:self.lua.table_from({
            'GetRowCount':lambda _,rows=rows:len(rows),
            'GetCell':lambda _,row,key,rows=rows:rows[row-1].get(key,''),
            'FindRow':lambda _,key,value,rows=rows:next((self.lua.table_from(row)for row in rows if row.get(key)==value),None),
        })for name,rows in self.rows.items()}
        self.lua.globals()._DataService=self.lua.table_from({'GetTable':lambda _,name:tables.get(name)})

    def test_normal_full_typed_chain_validates_canonical_rows_without_storage_io(self):
        started=time.perf_counter()
        self.lua.execute("""
            local typed=_CatalogRuntimeStateLogic:ValidateTypedOwners();assert(typed.ok,tostring(typed.owner)..':'..tostring(typed.code))
            local result=_ContentValidatorLogic:ValidateAll();assert(result.ok,result.code)
            assert(repo:GetTable('RLS_ShopProductData')==nil and repo:GetTable('CatalogReleaseIndexData')==nil)
        """)
        print('CANONICAL_CATALOG_HOST_SECONDS',round(time.perf_counter()-started,4))

    def test_bad_canonical_catalog_is_rejected_without_silent_replacement(self):
        self.rows.pop('MarketRuleData');self.install()
        self.lua.execute("""
            local result=_CatalogRuntimeStateLogic:ValidateTypedOwners()
            assert(not result.ok and type(result.failures)=='table')
            local market=false;for _,entry in ipairs(result.failures)do if entry.owner=='MarketCatalogLogic'then market=true end end
            assert(market and result.count==64 and not _MarketCatalogLogic.IsReady)
            assert(_SupportPolicyCatalogLogic:EnsureLoaded())
            assert(repo:GetTable('MarketRuleData')==nil)
        """)

    def test_manifest_minimum_self_declaration_and_native_inventory_are_consistent(self):
        self.lua.execute("""
            local result=_ContentValidatorLogic:ValidateDataSetManifest();assert(result.ok,result.code)
            local manifest=repo:GetTable('DataSetManifestData')
            for row=1,manifest:GetRowCount()do
                if manifest:GetCell(row,'dataSetName')=='DataSetManifestData'then
                    assert(manifest:GetCell(row,'cardinalityMode')=='MINIMUM')
                    assert(tonumber(manifest:GetCell(row,'minRows'))==manifest:GetRowCount())
                end
            end
        """)
        result=subprocess.run(['node','tools/msw/check_catalog_inputs.cjs','--check'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

    def test_canonical_reader_follows_native_visibility_and_never_uses_cached_revision(self):
        self.lua.execute("""
            local first={GetRowCount=function()return 1 end};local second={GetRowCount=function()return 2 end}
            local current=first
            _DataService={GetTable=function(_,name)if name=='public'then return current end;return nil end}
            assert(repo:GetTable('public')==first and repo:GetTable('server-only')==nil)
            current=second;assert(repo:GetTable('public')==second and repo:GetTable('RLS_public')==nil)
            current=nil;assert(repo:GetTable('public')==nil)
        """)

if __name__=='__main__':unittest.main(verbosity=2)
