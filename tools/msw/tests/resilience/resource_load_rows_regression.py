"""Classification 33-41 leaf faults through the authored bootstrap and resource code.

Native IO/timers and unrelated gameplay domains use the established explicit ports.
The test mutates only an in-memory copy of an already-local released snapshot.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import core_domain_load_isolation_regression as core

FIXTURE = ROOT / 'tools/msw/fixtures/resilience/resource_load_faults.json'


class ResourceLoadRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core.CoreDomainLoadIsolation.setUpClass()
        cls.inputs = json.loads(FIXTURE.read_text(encoding='utf-8'))['cases']

    @classmethod
    def tearDownClass(cls):
        core.CoreDomainLoadIsolation.tearDownClass()

    def setUp(self):
        self.fixture = core.CoreDomainLoadIsolation()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.lua.globals()._EntitlementStateDomainLogic = self.h.load_class('EntitlementStateDomainLogic')
        self.lua.execute('''
            _MonetizationCatalogLogic={EnsureLoaded=function()return true end,GetWalletDefaults=function()return copy(rollback_defaults)end}
            resource_baseline=_PersistencePayloadCodecLogic:DecodePayload(core_original.Resources,
                _PersistenceDomainRegistryLogic:GetDescriptor('Resources')).logicalJson
            assert(_PlayerResourceSupportLogic:SupportValidatePayload(_HttpService:JSONDecode(resource_baseline)),
                'representative resource must be valid before injecting a leaf failure')
            resource_ready=_ResourceEconomyCatalogLogic.EnsureLoaded
            resource_wallet=_ResourceEconomyCatalogLogic.BuildInitialWallet
        ''')

    def run_row(self, row):
        inputs = [entry for entry in self.inputs if entry['row'] == row]
        self.assertTrue(inputs)
        for entry in inputs:
            for flags_enabled in (False, True):
                with self.subTest(case=entry['id'], flags_enabled=flags_enabled):
                    self.lua.globals().resource_fault = self.lua.table_from(entry, recursive=True)
                    self.lua.globals().resource_flags = flags_enabled
                    self.lua.execute('''
                        core_reset()
                        _ResiliencePolicyLogic.IsEnabled=function()return resource_flags end
                        _ResourceEconomyCatalogLogic.EnsureLoaded=resource_ready
                        _ResourceEconomyCatalogLogic.BuildInitialWallet=resource_wallet
                        local data=_HttpService:JSONDecode(resource_baseline)
                        for _,edit in ipairs(resource_fault.edits)do
                            local target=data
                            for i=1,#edit.path-1 do
                                local key=edit.path[i]
                                if target[key]==nil then target[key]={schemaVersion=1}end
                                target=target[key]
                            end
                            local key=edit.path[#edit.path]
                            if edit.remove then target[key]=nil else target[key]=edit.value end
                        end
                        local raw=_HttpService:JSONEncode(data)
                        if resource_fault.row==40 or resource_fault.row==41 then
                            local checked=_PlayerResourceMigrationSupportLogic:SupportValidateStoredSettings(data)
                            assert(not checked.ok,'economic source must fail before any default completion')
                            assert(_HttpService:JSONEncode(data)==raw,'preflight changed economic source')
                        end
                        if resource_fault.catalogFault=='NOT_READY' then
                            _ResourceEconomyCatalogLogic.EnsureLoaded=function()return false end
                        elseif resource_fault.catalogFault=='WALLET_DEFAULTS_MISSING' then
                            _ResourceEconomyCatalogLogic.BuildInitialWallet=function()return nil end
                        end
                        rewrite_durable.Resources=raw
                        rewrite_manager:LoadAndBootstrap()
                        core_assert_preserved('Resources',raw)
                        assert(rewrite_manager._T.bootstrapAccountKind=='RETURNING')
                        assert(not rewrite_coordinator:CanWriteDomains({'PlayerCore'}))
                        assert(not rewrite_coordinator:CanWriteDomains({'ActiveRun','PendingJobs'}))
                        assert(rewrite_coordinator:CanWriteDomains({'RunHistory'}))
                    ''')

    def test_row_33_missing_invalid_future_root_is_not_new_data(self): self.run_row(33)
    def test_row_34_economic_nested_state_is_not_defaulted(self): self.run_row(34)
    def test_row_35_unsupported_settings_keep_whole_resource_source(self): self.run_row(35)
    def test_row_36_paid_accelerator_and_misfiled_gold_keep_original_values(self): self.run_row(36)
    def test_row_37_catalog_failure_protects_resource_without_account_kick(self): self.run_row(37)
    def test_row_38_invalid_currency_and_energy_are_never_rounded_or_regranted(self): self.run_row(38)
    def test_row_39_market_escrow_without_evidence_cannot_be_acknowledged(self): self.run_row(39)

    def test_row_40_entitlements_keep_monthly_rights_and_claim_evidence(self): self.run_row(40)
    def test_row_41_tutorial_appearance_and_pity_keep_original_entitlements(self): self.run_row(41)

    def test_missing_legacy_rights_fields_keep_known_completion_without_new_normal_io(self):
        self.lua.execute('''
            local data=_HttpService:JSONDecode(resource_baseline)
            data.tutorialState.grantGeneration=nil;data.tutorialState.rewardGranted=nil
            data.progressionPity.midPromotionSealFailures=nil
            local old=_HttpService:JSONEncode(data)
            local result=_PlayerResourceMigrationSupportLogic:SupportMigrateToCurrent(data,{})
            assert(result.ok and result.changed and result.payloadJson~=nil)
            local completed=_HttpService:JSONDecode(result.payloadJson)
            assert(completed.tutorialState.grantGeneration==1)
            assert(type(completed.tutorialState.rewardGranted)=='boolean')
            assert(completed.progressionPity.midPromotionSealFailures==0)
            for _,key in ipairs({'wallet','appliedOps','financialOps','energyRefunds','energySpendAmounts','convenience'})do
                assert(_HttpService:JSONEncode(completed[key])==_HttpService:JSONEncode(_HttpService:JSONDecode(old)[key]),key)
            end
            assert(_PlayerResourceSupportLogic:SupportValidatePayload(completed))
            assert(not _PlayerResourceMigrationSupportLogic:SupportMigrateToCurrent(completed,{}).changed)
            core_reset();rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.LoadSucceeded and rewrite_manager.RequestReady)
            assert(rewrite_reads==1 and rewrite_writes==0 and rewrite_kicks==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
