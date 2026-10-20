"""Core7 isolation from an already-local released copy. No Maker/network/live storage."""
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import domain_load_isolation_regression as optional

CORE = {'PlayerCore': 'PlayerCoreDataComponent', 'Resources': 'PlayerResourceComponent',
        'Characters': 'CharacterDataComponent', 'Inventory': 'PlayerInventoryComponent',
        'Squads': 'SquadDataComponent', 'ActiveRun': 'PlayerRunStateComponent',
        'PendingJobs': 'PendingJobComponent'}


class CoreDomainLoadIsolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        optional.DomainLoadIsolationRegression.setUpClass()

    @classmethod
    def tearDownClass(cls):
        optional.DomainLoadIsolationRegression.tearDownClass()

    def setUp(self):
        self.fixture = optional.DomainLoadIsolationRegression()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.h.load_class('PersistencePayloadCacheLogic')
        self.h.load_class('PersistenceIsolatedReadViewLogic')
        methods = {'Hydrate', 'GetData', 'GetIsolatedReadView', 'CreateWorkingCopy', 'RestorePayload', 'ReplaceData'}
        for name in CORE.values():
            self.h.load_class(name, methods)
        self.lua.execute('''
            _ResiliencePolicyLogic={IsEnabled=function()return false end}
            core_classes={PlayerCore=_PlayerCoreDataComponent,Resources=_PlayerResourceComponent,
                Characters=_CharacterDataComponent,Inventory=_PlayerInventoryComponent,
                Squads=_SquadDataComponent,ActiveRun=_PlayerRunStateComponent,PendingJobs=_PendingJobComponent}
            local create=rewrite_new_session
            rewrite_new_session=function()
                create()
                for key,class in pairs(core_classes) do
                    local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor(key)
                    local target=rewrite_components[descriptor.componentType]
                    target._T={};target.Entity=rewrite_owner;target.CachedJson='';target.CachedData=nil
                    for _,method in ipairs({'Hydrate','GetData','GetIsolatedReadView','CreateWorkingCopy',
                        'RestorePayload','ReplaceData'}) do target[method]=class[method] end
                    if key=='ActiveRun' then
                        target.EnsureEphemeralRuntimeState=function()return {}end
                    end
                end
            end
            core_original=copy(isolation_source)
            function core_reset()
                rewrite_durable=copy(core_original);rewrite_reads=0;rewrite_writes=0;rewrite_kicks=0
                rewrite_timers={};rewrite_new_session()
            end
            function core_assert_preserved(key,raw)
                assert(rewrite_manager.LoadSucceeded and rewrite_manager.RequestReady,
                    'core isolated login not ready: '..key..' code='..tostring(rewrite_manager.LastErrorCode))
                assert(rewrite_kicks==0 and rewrite_manager.LoadAttempt==1 and rewrite_reads==1)
                assert(rewrite_writes==0,'quarantine itself must not write')
                local registry=_PersistenceDomainRegistryLogic
                assert(registry:IsLoadIsolated(rewrite_owner,key),'not isolated: '..key)
                assert(not rewrite_coordinator:CanWriteDomains({key}))
                local target=rewrite_components[registry:GetDescriptor(key).componentType]
                local before=target.PayloadJson
                assert(target:CreateWorkingCopy()==nil and target:GetData()==nil)
                assert(not pcall(function()target:RestorePayload('{}')end))
                assert(target.PayloadJson==before)
                assert(rewrite_durable[key]==raw)
                for other,source in pairs(core_original) do
                    if other~=key then assert(rewrite_durable[other]==source,'unrelated source changed: '..other)end
                end
            end
            core_reset()
        ''')

    def test_each_core_future_schema_preserves_source_without_retry_or_write(self):
        for key in CORE:
            with self.subTest(domain=key):
                self.lua.globals().case_key = key
                self.lua.execute('''core_reset()
                    local raw='{"schemaVersion":999,"receipt":"preserve","gold":987654321}'
                    rewrite_durable[case_key]=raw
                    rewrite_manager:LoadAndBootstrap()
                    core_assert_preserved(case_key,raw)
                ''')

    def test_each_core_missing_domain_is_returning_unknown_not_defaults(self):
        for key in CORE:
            with self.subTest(domain=key):
                self.lua.globals().case_key = key
                self.lua.execute('''core_reset();rewrite_durable[case_key]=nil
                    rewrite_manager:LoadAndBootstrap();core_assert_preserved(case_key,nil)
                    assert(rewrite_manager._T.bootstrapAccountKind=='RETURNING')
                ''')

    def test_each_core_malformed_json_is_quarantined_without_parsing_projection(self):
        for key in CORE:
            with self.subTest(domain=key):
                self.lua.globals().case_key = key
                self.lua.execute('''core_reset();rewrite_durable[case_key]='not-json'
                    rewrite_manager:LoadAndBootstrap();core_assert_preserved(case_key,'not-json')
                ''')

    def test_each_core_present_invalid_native_value_never_becomes_a_new_account(self):
        for key in CORE:
            for value in ('', False, 123):
                with self.subTest(domain=key, value_type=type(value).__name__):
                    self.lua.globals().case_key = key
                    self.lua.globals().case_value = value
                    self.lua.execute('''
                        core_reset();rewrite_durable[case_key]=case_value
                        -- Return present false/empty values exactly as the native page, rather than
                        -- letting the older fixture's truthiness check omit the damaged key.
                        rewrite_storages['rewrite-profile'].BatchGetAndWait=function(_,keys)
                            rewrite_reads=rewrite_reads+1
                            local items={}
                            for _,key in ipairs(keys)do
                                if rewrite_durable[key]~=nil then
                                    table.insert(items,{KeyInfo={Key=key,Version='stored-version'},Value=rewrite_durable[key]})
                                end
                            end
                            return 0,{IsLastPage=true,GetCurrentPageDatas=function()return items end}
                        end
                        rewrite_manager:LoadAndBootstrap()
                        core_assert_preserved(case_key,case_value)
                        assert(rewrite_manager._T.bootstrapAccountKind=='RETURNING')
                    ''')

    def test_unknown_core_bundle_never_loads_shadow_resources(self):
        self.lua.execute('''
            core_reset();rewrite_durable.PlayerCore='{"storageCodec":"FUTURE","schemaVersion":999}'
            local shadow=rewrite_durable.Resources
            rewrite_manager:LoadAndBootstrap();core_assert_preserved('PlayerCore',rewrite_durable.PlayerCore)
            assert(_PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'Resources'))
            assert(rewrite_durable.Resources==shadow)
        ''')

    def test_no_core_read_projection_ever_fabricates_currency_or_identity(self):
        self.lua.execute('''
            local view=_PersistenceIsolatedReadViewLogic
            assert(view:Build('Resources','{"schemaVersion":4,"gold":123}',nil)==nil)
            assert(view:Build('PlayerCore','{"schemaVersion":2,"publicOwnerId":"old"}',nil)==nil)
            assert(view:Build('ActiveRun','{"schemaVersion":1,"state":"CLAIMED"}',nil)==nil)
            assert(view:Build('Inventory','{"schemaVersion":99,"items":{}}',nil)==nil)
        ''')

    def test_character_collision_group_is_entirely_hidden_and_raw_is_unchanged(self):
        self.lua.execute('''
            local raw='{"schemaVersion":2,"dataVersion":7,"characters":['
                ..'{"characterId":"one","marketAssetId":"same"},'
                ..'{"characterId":"two","marketAssetId":"same"},'
                ..'{"characterId":"good","marketAssetId":"unique"}]}'
            local result=_PersistenceIsolatedReadViewLogic:Build('Characters',raw,function()return true end)
            assert(result.unavailable and #result.characters==1 and result.characters[1].characterId=='good')
            result.characters[1].characterId='changed-view'
            assert(_HttpService:JSONDecode(raw).characters[3].characterId=='good')
        ''')

    def test_inventory_view_does_not_invent_equipment_bindings_or_receipts(self):
        self.lua.execute('''
            local raw='{"schemaVersion":2,"dataVersion":3,"items":{"item":{"templateId":"x","kind":"EQUIPMENT"}},'
                ..'"equippedByCharacter":"damaged","stackables":{"known":2,"negative":-1},"appliedOps":{"receipt":true}}'
            local view=_PersistenceIsolatedReadViewLogic:Build('Inventory',raw,nil)
            assert(view.unavailable and view.items.item.templateId=='x' and view.stackables.known==2)
            assert(view.equippedByCharacter==nil and view.appliedOps==nil and view.stackables.negative==nil)
        ''')

    def test_healthy_and_isolated_evaluations_report_without_storage_or_private_values(self):
        self.lua.execute('''
            observed_events={};observed_rules={}
            _PersistenceDomainRegistryLogic:RegisterObservationPort({
                record=function(owner,event)_ResilienceReportLogic:Record(owner,event)end,
                rule=function(rule,n)_ResilienceReportLogic:RecordRuleEvaluation(rule,n)end})
            _ResilienceReportLogic={
                Record=function(_,owner,event)table.insert(observed_events,event)end,
                RecordRuleEvaluation=function(_,rule,n)observed_rules[rule]=(observed_rules[rule] or 0)+n end}
            core_reset();rewrite_manager:LoadAndBootstrap()
            assert((observed_rules['PERSIST.LOAD.DOMAIN'] or 0)>0)
            for _,event in ipairs(observed_events)do assert(event.eventType~='DOMAIN_ISOLATED')end
            core_reset();rewrite_durable.Resources='PRIVATE_RAW_NEVER_REPORT'
            rewrite_manager:LoadAndBootstrap();core_assert_preserved('Resources','PRIVATE_RAW_NEVER_REPORT')
            local found=false
            for _,event in ipairs(observed_events)do
                if event.eventType=='DOMAIN_ISOLATED' and event.domain=='Resources' then
                    found=true;assert(event.ruleId=='PERSIST.LOAD.DOMAIN' and event.isolatedCount==1)
                    assert(not string.find(_HttpService:JSONEncode(event),'PRIVATE_RAW_NEVER_REPORT',1,true))
                end
            end
            assert(found)
        ''')

    def test_item_report_counts_evaluated_rows_and_only_reports_fixed_schema_path(self):
        self.lua.execute('''
            local events,denominator={},0
            _ResilienceReportLogic={Record=function(_,owner,event)table.insert(events,event)end,
                RecordRuleEvaluation=function(_,rule,n)assert(rule=='PERSIST.ITEM.READ_VIEW');denominator=denominator+n end}
            local raw='{"schemaVersion":2,"characters":[{"characterId":"private-duplicate"},'
                ..'{"characterId":"private-duplicate"},{"characterId":"private-valid"}]}'
            local target=rewrite_components['script.CharacterDataComponent']
            target.ValidateCharacter=function()return true end;target.PayloadJson=raw
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            local view=target:GetIsolatedReadView()
            assert(#view.characters==1 and denominator==3 and #events==1)
            assert(events[1].evaluatedCount==3 and events[1].isolatedCount==2 and events[1].itemPath=='characters[*]')
            assert(not string.find(_HttpService:JSONEncode(events[1]),'private',1,true))
            assert(rewrite_reads==0 and rewrite_writes==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
