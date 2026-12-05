"""Canonical typed failures and real readiness/bootstrap/RPC admission; catalogs/native IO are explicit ports."""
import csv,re,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class CatalogFeatureAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness();self.lua=self.h.lua
        for name in ('CatalogFeatureAvailabilityLogic','CatalogRuntimeStateLogic','ProjectReadinessLogic'):
            self.h.load_class(name)
        self.h.load_class('PlayerBootstrapWorkflowSupportLogic',{'Begin'})
        self.h.load_class('GameRequestBridgeComponent',{'ValidateCaller'})
        text=(ROOT/'RootDesk/MyDesk/Shared/Catalog/CatalogRuntimeStateLogic.mlua').read_text(encoding='utf-8-sig')
        owners=re.findall(r'self:Check\(result,"(\w+)"',text)
        self.assertEqual(len(owners),64)
        self.lua.globals().owners=self.lua.table_from(owners)
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv').open(encoding='utf-8-sig') as stream:
            rates=list(csv.DictReader(stream))
        self.lua.globals().routes=self.lua.table_from({r['functionName']:r['logicName'] for r in rates})
        self.lua.execute("""
            failures={};calls={};events={};reporting=true;native=0;failedLoads={}
            for _,name in ipairs(owners)do
                local captured=name
                _G['_'..name]={EnsureLoaded=function()
                    calls[captured]=(calls[captured]or 0)+1
                    if failures[captured]=='THROW'then error('bad CSV')end
                    return failures[captured]==nil
                end}
            end
            _SkillSourceCatalogLogic.EnsurePresentationResources=function()return true end
            _SkillSourceCatalogLogic.EnsurePresentationFallbacks=function()return true end
            _PersistenceRuntimePolicyCatalogLogic.GetRequestBridgeLogicName=function(_,name)return routes[name]or ''end
            _PersistenceDomainRegistryLogic.ValidateRegistry=function()return {ok=true}end
            _CombatDefinitionRepositoryLogic.GetCombatInteger=function()return 10000 end
            _ResourceEconomyCatalogLogic.GetSettlementNumber=function()return 10000 end
            _ExplorationRuleCatalogLogic.GetInteger=function()return 10000 end
            _ChampionsLeagueCatalogLogic.GetRuleInteger=function()return 10000 end
            _SnapshotMatchCatalogLogic.GetRuleInteger=function()return 10000 end
            _GrowthPolicyRulesLogic={BuildRuleSnapshot=function()return {}end}
            contentFault=nil
            _ContentValidatorLogic={}
            for _,methodName in ipairs({'ValidateDataSetManifest','ValidateLocaleReferences','ValidateVisualMappings',
                'ValidateCharacterGenerationData','ValidateBalanceTargets','ValidateMonetizationPolicy','ValidateCanonicalDungeonContent'})do
                local captured=methodName
                _ContentValidatorLogic[captured]=function()
                    if contentFault~=nil and contentFault.method==captured then return contentFault.result end
                    return {ok=true}
                end
            end
            _AutoBattlerAdoptionDataValidatorLogic={Validate=function()return {ok=true}end}
            _ResiliencePolicyLogic={IsEnabled=function()return reporting end}
            _ResilienceReportLogic={Record=function(_,owner,event)table.insert(events,event)end,RecordCounter=function()end}
            _PersistenceHooksLogic={SaveCoordinatorState=function()return {closing=false}end}
            _DiagnosticLogLogic={BeginStorageObservation=function()end,ShouldLogServer=function()return false end}
            _DataStorageService={GetUserDataStorage=function()native=native+1;error('no IO in admission')end}
            owner={PlayerComponent={UserId='user',ProfileCode='profile'}}
            manager={_T={},Entity=owner,LoadAttempt=0,IsLoading=false,LoadComplete=false,LoadSucceeded=false,RequestReady=false,
                FailLoad=function(_,code)table.insert(failedLoads,code)end}
            owner.GetComponent=function(_,name)
                if name=='script.PlayerIdentityComponent'then return {MatchesCurrentPlayer=function()return true end}end
                if name=='script.PlayerDBManagerComponent'then return manager end
                if name=='script.PlayerSaveCoordinatorComponent'then return {_T={}}end
            end
            _CoreSchemaLogic={IsOperationId=function(_,id)return id=='original' end}
            bridge=setmetatable({Entity=owner,SecurityReady=true,_T={}}, {__index=_GameRequestBridgeComponent})
            ready=_ProjectReadinessLogic;ready._T={};ready.IsReady=false;ready.BootstrapReady=false;ready.LastCode=''
            function validate(operation)
                manager.LoadComplete=true;manager.LoadSucceeded=true;manager.RequestReady=true
                bridge._T.activeOperation=operation
                return bridge:ValidateCaller('user','original',true)
            end
        """)

    def test_normal_all_catalogs_and_existing_requests_continue_without_extra_io(self):
        self.lua.execute("""
            assert(ready:EnsureReady() and ready.BootstrapReady)
            for name in pairs(routes)do assert(validate(name)=='OK',name)end
            assert(#events==0 and native==0)
        """)

    def test_market_failure_loads_account_and_blocks_only_market_requests(self):
        self.lua.execute("""
            failures.MarketCatalogLogic=true
            assert(not ready:EnsureReady() and ready.BootstrapReady)
            assert(_PlayerBootstrapWorkflowSupportLogic:Begin(manager) and #failedLoads==0)
            assert(validate('RequestPlaceTransferBid')=='DATA_RULE_INVALID')
            assert(validate('RequestStartRun')=='OK' and validate('RequestPersist')=='OK' and validate('RequestGetGeneralMail')=='OK')
            assert(native==0 and #events==1 and events[1].eventType=='CATALOG_INVALID' and events[1].domain=='MARKET')
        """)

    def test_multiple_failures_and_exception_do_not_hide_independent_features(self):
        self.lua.execute("""
            failures.MarketCatalogLogic='THROW';failures.ChampionsLeagueCatalogLogic=true
            _ChampionsLeagueCatalogLogic.GetRuleInteger=function()error('failed catalog must not be re-read for a derived comparison')end
            assert(not ready:EnsureReady() and ready.BootstrapReady)
            assert(calls.SupportPolicyCatalogLogic==1,'all 64 must be evaluated')
            assert(validate('RequestJoinChampionsQueue')=='DATA_RULE_INVALID' and validate('RequestPlaceTransferBid')=='DATA_RULE_INVALID')
            assert(validate('RequestStartRun')=='OK' and validate('RequestGetShop')=='OK')
        """)

    def test_bad_persistence_contract_keeps_protected_bootstrap_boundary(self):
        self.lua.execute("""
            failures.PersistenceRuntimePolicyCatalogLogic=true
            assert(not ready:EnsureReady() and not ready.BootstrapReady)
            assert(not _PlayerBootstrapWorkflowSupportLogic:Begin(manager) and failedLoads[1]=='CATALOG_NOT_READY' and native==0)
            bridge._T.activeOperation='RequestLoad'
            assert(bridge:ValidateCaller('user','original',false)=='OK','initial load must reach protected-shell workflow')
            assert(validate('RequestStartRun')=='DATA_RULE_INVALID')
        """)

    def test_manifest_failure_uses_named_dataset_scope(self):
        self.lua.execute("""
            contentFault={method='ValidateDataSetManifest',result={ok=false,code='ROW_COUNT_BELOW_MINIMUM',dataSetName='MarketRuleData'}}
            assert(not ready:EnsureReady() and ready.BootstrapReady)
            assert(validate('RequestQueryTransferMarket')=='DATA_RULE_INVALID' and validate('RequestStartRun')=='OK')
        """)

    def test_unknown_failure_keeps_home_and_result_observation_without_mutation(self):
        self.lua.execute("""
            contentFault={method='ValidateDataSetManifest',result={ok=false,code='DATASET_MANIFEST_NAME_INVALID'}}
            assert(not ready:EnsureReady() and ready.BootstrapReady)
            assert(validate('RequestScreenData')=='OK' and validate('RequestObservedResult')=='OK')
            assert(validate('RequestPurchaseShopProduct')=='DATA_RULE_INVALID' and validate('RequestStartRun')=='DATA_RULE_INVALID')
        """)

    def test_report_off_does_not_clear_guard_or_loop_catalog_parse(self):
        self.lua.execute("""
            reporting=false;failures.MarketCatalogLogic=true;assert(not ready:EnsureReady());assert(#events==0)
            for i=1,100 do assert(not ready:EnsureReady());ready:OnUpdate(1)end
            assert(calls.MarketCatalogLogic==1 and validate('RequestPlaceTransferBid')=='DATA_RULE_INVALID')
            reporting=true;ready:OnUpdate(1);ready:OnUpdate(1);assert(#events==1 and native==0)
        """)

    def test_authentication_is_not_relaxed_by_partial_readiness(self):
        self.lua.execute("""
            failures.MarketCatalogLogic=true;assert(not ready:EnsureReady())
            assert(bridge:ValidateCaller('wrong','original',false)=='AUTH_INVALID')
            assert(bridge:ValidateCaller('user','wrong',false)=='INVALID_PAYLOAD')
        """)

    def test_every_typed_owner_and_transport_has_an_explicit_feature_mapping(self):
        self.lua.execute("""
            for _,name in ipairs(owners)do
                local features=_CatalogFeatureAvailabilityLogic:FeaturesForOwner(name)
                assert(#features>0 and features[1]~='GAMEPLAY',name)
            end
            for operation,logic in pairs(routes)do
                assert(_CatalogFeatureAvailabilityLogic:RequestFeatures(operation,logic)~=nil,operation)
            end
        """)

    def test_skill_failure_blocks_changes_and_combat_but_keeps_safe_and_liveops_reads(self):
        self.lua.execute("""
            failures.SkillCatalogLogic=true;assert(not ready:EnsureReady() and ready.BootstrapReady)
            assert(validate('RequestResolveSkillChoice')=='DATA_RULE_INVALID' and validate('RequestStartRun')=='DATA_RULE_INVALID')
            assert(validate('RequestSetAudioSettings')=='OK' and validate('RequestGetLiveOps')=='OK')
        """)

    def test_champions_basis_point_mismatch_does_not_close_unrelated_economy(self):
        self.lua.execute("""
            _ChampionsLeagueCatalogLogic.GetRuleInteger=function()return 100 end
            assert(not ready:EnsureReady() and ready.BootstrapReady)
            assert(validate('RequestJoinChampionsQueue')=='DATA_RULE_INVALID')
            assert(validate('RequestStartRun')=='OK' and validate('RequestPersist')=='OK')
        """)

sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
import catalog_set_resilience_regression as canonical

class CanonicalCatalogAdmissionTests(unittest.TestCase):
    install=canonical.CatalogSetResilienceRegression.install

    def setUp(self):
        canonical.CatalogSetResilienceRegression.setUp(self)
        self.h.load_class('PlayerBootstrapWorkflowSupportLogic',{'Begin'})
        self.h.load_class('GameRequestBridgeComponent',{'ValidateCaller'})
        self.lua.execute("""
            _PersistenceHooksLogic={SaveCoordinatorState=function()return {closing=false}end}
            _DiagnosticLogLogic={BeginStorageObservation=function()end,ShouldLogServer=function()return false end}
            _ResilienceReportLogic.RecordCounter=function()end
            owner={PlayerComponent={UserId='user',ProfileCode='profile'}}
            manager={_T={},Entity=owner,LoadAttempt=0,IsLoading=false,LoadComplete=false,LoadSucceeded=false,RequestReady=false,
                FailLoad=function(_,code)error('unexpected account-wide failure '..code)end}
            owner.GetComponent=function(_,name)
                if name=='script.PlayerIdentityComponent'then return {MatchesCurrentPlayer=function()return true end}end
                if name=='script.PlayerDBManagerComponent'then return manager end
                if name=='script.PlayerSaveCoordinatorComponent'then return {_T={}}end
            end
            bridge=setmetatable({Entity=owner,SecurityReady=true,_T={}}, {__index=_GameRequestBridgeComponent})
            function admit(operation)
                manager.LoadComplete=true;manager.LoadSucceeded=true;manager.RequestReady=true
                bridge._T.activeOperation=operation
                return bridge:ValidateCaller('user','catalog-check',true)
            end
        """)

    def test_actual_normal_canonical_csv_readiness_and_bootstrap_admission(self):
        self.lua.execute("""
            assert(_ProjectReadinessLogic:EnsureReady(),_ProjectReadinessLogic.LastCode)
            assert(_ProjectReadinessLogic.BootstrapReady)
            assert(_PlayerBootstrapWorkflowSupportLogic:Begin(manager))
            assert(admit('RequestStartRun')=='OK' and admit('RequestPlaceTransferBid')=='OK')
        """)

    def test_actual_bad_market_csv_does_not_block_bootstrap_or_other_features(self):
        self.rows.pop('MarketRuleData');self.install()
        self.lua.execute("""
            assert(not _ProjectReadinessLogic:EnsureReady() and _ProjectReadinessLogic.BootstrapReady)
            assert(_PlayerBootstrapWorkflowSupportLogic:Begin(manager))
            assert(admit('RequestPlaceTransferBid')=='DATA_RULE_INVALID')
            assert(admit('RequestStartRun')=='OK' and admit('RequestPersist')=='OK' and admit('RequestSetDisplaySettings')=='OK')
            assert(_GameDataRepositoryLogic:GetTable('MarketRuleData')==nil)
            assert(_GameDataRepositoryLogic:GetTable('RLS_MarketRuleData')==nil)
        """)

    def test_actual_bad_shop_csv_blocks_purchase_without_overwriting_canonical_source(self):
        self.rows.pop('ShopProductData');self.install()
        self.lua.execute("""
            assert(not _ProjectReadinessLogic:EnsureReady() and _ProjectReadinessLogic.BootstrapReady)
            assert(_PlayerBootstrapWorkflowSupportLogic:Begin(manager))
            assert(admit('RequestPurchaseShopProduct')=='DATA_RULE_INVALID')
            assert(admit('RequestStartRun')=='OK' and admit('RequestPersist')=='OK')
            assert(_GameDataRepositoryLogic:GetTable('ShopProductData')==nil)
        """)

    def test_actual_quoted_fallback_cells_limit_presentation_without_blocking_gameplay(self):
        # Reproduce native GetCell values observed in Maker, rather than Python CSV's unquoted values.
        self.rows['SkillSourcePresentationFallbackData'][0]['frameCount']='"5"'
        self.rows['SkillSourcePresentationFallbackData'][0]['slot']='"caster"'
        self.install()
        self.lua.execute("""
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            assert(not _ProjectReadinessLogic:EnsureReady() and _ProjectReadinessLogic.BootstrapReady)
            assert(_SkillSourceCatalogLogic.IsReady,'presentation failure must not invalidate source facts')
            assert(_PlayerBootstrapWorkflowSupportLogic:Begin(manager))
            for _,operation in ipairs({'RequestSetSquad','RequestStartRun','RequestClaimResult',
                'RequestPlaceTransferBid','RequestClaimMarketAcquisition','RequestPersist'})do
                assert(admit(operation)=='OK',operation)
            end
            assert(_SkillSourceCatalogLogic:GetPresentationFallback('1000000','')==nil)
            local unique=_SkillSourceCatalogLogic:GetFirstJobUnique('unique_first_job_1000000')
            assert(unique~=nil and unique.sourceSkillId=='1000000' and unique.combatEffectStatus=='CONNECTED')
            assert(_SkillSourceCatalogLogic:GetCombatRule(unique.id,1).amount==3)
            assert(#events>0)
            for _,event in ipairs(events)do
                assert(event.eventType=='CATALOG_INVALID' and event.domain=='PRESENTATION')
            end
            assert(_GameDataRepositoryLogic:GetTable('SkillSourcePresentationFallbackData'):GetCell(1,'frameCount')=='"5"')
        """)

    def test_actual_missing_fallback_manifest_is_presentation_only(self):
        self.rows.pop('SkillSourcePresentationFallbackData');self.install()
        self.lua.execute("""
            assert(not _ProjectReadinessLogic:EnsureReady() and _ProjectReadinessLogic.BootstrapReady)
            assert(_SkillSourceCatalogLogic.IsReady)
            assert(_ProjectReadinessLogic._T.blockedFeatures.PRESENTATION~=nil)
            assert(_ProjectReadinessLogic._T.blockedFeatures.CHARACTER==nil)
            assert(admit('RequestSetSquad')=='OK' and admit('RequestStartRun')=='OK')
            assert(admit('RequestClaimResult')=='OK' and admit('RequestPlaceTransferBid')=='OK')
            assert(_SkillSourceCatalogLogic:GetPresentationFallback('1000000','')==nil)
        """)

    def test_actual_visual_and_animation_errors_preserve_source_identity_and_combat_rule(self):
        for data_set,column,value in (
            ('SkillSourceVisualData','animationCount','invalid'),
            ('SkillSourceAnimationData','animationRuid','invalid'),
        ):
            with self.subTest(data_set=data_set):
                self.setUp()
                self.rows[data_set][0][column]=value;self.install()
                self.lua.execute("""
                    _ResiliencePolicyLogic.IsEnabled=function()return true end
                    assert(not _ProjectReadinessLogic:EnsureReady() and _ProjectReadinessLogic.BootstrapReady)
                    assert(_SkillSourceCatalogLogic.IsReady)
                    local unique=_SkillSourceCatalogLogic:GetFirstJobUnique('unique_first_job_1000000')
                    assert(unique~=nil and unique.sourceSkillId=='1000000' and unique.iconImageRuid=='')
                    assert(_SkillSourceCatalogLogic:GetCombatRule(unique.id,1).amount==3)
                    assert(#_SkillSourceCatalogLogic:GetAnimations(unique.sourceSkillKey)==0)
                    for _,operation in ipairs({'RequestSetSquad','RequestStartRun','RequestClaimResult',
                        'RequestPlaceTransferBid','RequestPersist'})do assert(admit(operation)=='OK',operation)end
                    assert(#events>0)
                    for _,event in ipairs(events)do assert(event.domain=='PRESENTATION')end
                """)

    def test_actual_source_fact_failure_still_blocks_character_dependent_economy(self):
        self.rows['SkillSourceData'][0]['maxLevel']='0';self.install()
        self.lua.execute("""
            assert(not _ProjectReadinessLogic:EnsureReady() and _ProjectReadinessLogic.BootstrapReady)
            assert(not _SkillSourceCatalogLogic.IsReady)
            assert(_SkillSourceCatalogLogic:GetFirstJobUnique('unique_first_job_1000000')==nil)
            for _,operation in ipairs({'RequestSetSquad','RequestStartRun','RequestClaimResult',
                'RequestPlaceTransferBid'})do assert(admit(operation)=='DATA_RULE_INVALID',operation)end
            assert(_GameDataRepositoryLogic:GetTable('SkillSourceData'):GetCell(1,'maxLevel')=='0')
        """)

    def test_actual_presentation_failure_does_not_relax_market_validation_or_auth(self):
        self.rows['SkillSourcePresentationFallbackData'][0]['frameCount']='"5"'
        self.rows.pop('MarketRuleData');self.install()
        self.lua.execute("""
            assert(not _ProjectReadinessLogic:EnsureReady() and _ProjectReadinessLogic.BootstrapReady)
            assert(admit('RequestSetSquad')=='OK' and admit('RequestStartRun')=='OK')
            assert(admit('RequestPlaceTransferBid')=='DATA_RULE_INVALID')
            assert(bridge:ValidateCaller('wrong','catalog-check',false)=='AUTH_INVALID')
            assert(_GameDataRepositoryLogic:GetTable('MarketRuleData')==nil)
        """)

    def test_actual_fallback_exception_is_cached_and_reporting_off_keeps_gameplay(self):
        self.lua.execute("""
            local data=_GameDataRepositoryLogic:GetTable('SkillSourcePresentationFallbackData')
            local read=data.GetCell
            local failures=0
            data.GetCell=function(self,row,column)
                if column=='frameCount' then failures=failures+1;error('native presentation-cell error')end
                return read(self,row,column)
            end
            _ResiliencePolicyLogic.IsEnabled=function()return false end
            assert(not _ProjectReadinessLogic:EnsureReady() and _ProjectReadinessLogic.BootstrapReady)
            assert(_SkillSourceCatalogLogic.IsReady and #events==0 and failures==1)
            for i=1,100 do
                assert(_SkillSourceCatalogLogic:GetPresentationFallback('1000000','')==nil)
                assert(admit('RequestStartRun')=='OK')
                _ProjectReadinessLogic:OnUpdate(1)
            end
            assert(failures==1 and #events==0,'deterministic presentation failure is not re-read')
            assert(next(_SkillSourceCatalogLogic.PresentationFallbacks)==nil,'no partially valid rows escape')
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            _ProjectReadinessLogic:OnUpdate(1);_ProjectReadinessLogic:OnUpdate(1)
            assert(#events==1 and events[1].domain=='PRESENTATION')
            assert(events[1].code=='SKILL_SOURCE_PRESENTATION_FALLBACK_INVALID')
            assert(failures==1 and admit('RequestClaimResult')=='OK')
        """)

    def test_actual_missing_visual_or_animation_manifest_does_not_reclassify_as_core(self):
        for data_set in ('SkillSourceVisualData','SkillSourceAnimationData'):
            with self.subTest(data_set=data_set):
                self.setUp();self.rows.pop(data_set);self.install()
                self.lua.execute("""
                    assert(not _ProjectReadinessLogic:EnsureReady() and _ProjectReadinessLogic.BootstrapReady)
                    assert(_SkillSourceCatalogLogic.IsReady)
                    assert(_ProjectReadinessLogic._T.blockedFeatures.PRESENTATION~=nil)
                    assert(_ProjectReadinessLogic._T.blockedFeatures.CHARACTER==nil)
                    assert(_ProjectReadinessLogic._T.blockedFeatures.EXPLORATION==nil)
                    local unique=_SkillSourceCatalogLogic:GetFirstJobUnique('unique_first_job_1000000')
                    assert(unique~=nil and unique.iconImageRuid=='')
                    assert(#_SkillSourceCatalogLogic:GetAnimations(unique.sourceSkillKey)==0)
                    assert(admit('RequestSetSquad')=='OK' and admit('RequestStartRun')=='OK')
                    assert(admit('RequestClaimResult')=='OK' and admit('RequestPlaceTransferBid')=='OK')
                """)

if __name__=='__main__':unittest.main()
