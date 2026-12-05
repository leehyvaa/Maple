"""Rows 52-54 through actual inventory migration/validation and bootstrap isolation.

Catalog/default lookups and unrelated skill normalization are explicit ports;
native storage is the existing in-memory copy fixture. No Maker/live access.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import core_domain_load_isolation_regression as core


class InventoryLoadRows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        core.CoreDomainLoadIsolation.setUpClass()

    @classmethod
    def tearDownClass(cls):
        core.CoreDomainLoadIsolation.tearDownClass()

    def setUp(self):
        self.fixture = core.CoreDomainLoadIsolation()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.h.load_class('PlayerInventoryComponent', {'ValidatePayload', 'MigrateToCurrent'})
        self.lua.globals()._PlayerInventorySupportLogic = self.h.load_class('PlayerInventorySupportLogic')
        self.h.load_class('InventoryEquipmentBindingPolicyLogic')
        self.lua.execute('''
            local create=rewrite_new_session
            rewrite_new_session=function()
                create()
                local target=rewrite_components['script.PlayerInventoryComponent']
                target.ValidatePayload=_PlayerInventoryComponent.ValidatePayload
                target.MigrateToCurrent=_PlayerInventoryComponent.MigrateToCurrent
            end
            _InventoryDefaultDataDomainLogic={BuildDefaultStackables=function()return {schemaVersion=1}end}
            _EquipmentCatalogLogic={GetOwned=function(_,id)
                if id=='fixture-current-equipment' then return {id=id,slot='WEAPON'} end
            end}
            _InventoryOperationCatalogLogic={
                IsDungeonOnlyFlower=function(_,id)return id=='luminous_bloom_forest'end,
                ContainsStackable=function(_,id)return id=='fixture-material'end,
                CanonicalEngravingScrollId=function(_,id)return id=='legacy-scroll' and 'engraving_scroll_chaos' or id end}
            _SkillProjectionDomainLogic={NormalizeSkillStoneStackables=function()return false end,
                ConvertLegacyFragments=function()return false end}
            _EquipmentOptimizationPolicyLogic={CanEquip=function()return true end}
            _ResourceLedgerDomainLogic.ReportMisfiledBalances=function()end
            function inventory_row_source()
                return {schemaVersion=2,growthDataVersion=3,dataVersion=9,capacity=100,
                    items={schemaVersion=1},equippedByCharacter={schemaVersion=1},stackables={schemaVersion=1},
                    appliedOps={schemaVersion=1,['keep-receipt']=true},future={keep=true}}
            end
        ''')

    def run_faults(self, edits):
        for edit in edits:
            for enabled in (False, True):
                with self.subTest(edit=edit, flags=enabled):
                    self.lua.globals().inventory_row_flags = enabled
                    self.lua.execute('''
                        core_reset();_ResiliencePolicyLogic.IsEnabled=function()return inventory_row_flags end
                        local data=inventory_row_source()
                    ''' + edit + '''
                        local raw=_HttpService:JSONEncode(data)
                        rewrite_durable.Inventory=raw;rewrite_manager:LoadAndBootstrap()
                        core_assert_preserved('Inventory',raw)
                        local kept=_HttpService:JSONDecode(raw)
                        assert(kept.appliedOps['keep-receipt'] and kept.future.keep)
                    ''')

    def test_row_52_root_growth_and_nested_future_formats_keep_original_inventory(self):
        self.run_faults(["data.schemaVersion=nil", "data.schemaVersion=3", "data.schemaVersion=0",
                        "data.growthDataVersion=5", "data.growthDataVersion='3'", "data.soulStoneDataVersion=2",
                        "data.appliedOps.schemaVersion=2", "data.pendingEngravingChoice={schemaVersion=2}"])

    def test_row_53_dungeon_cleanup_scroll_and_backup_conflict_never_partially_publish(self):
        self.run_faults([
            "data.stackables.resentment_crystal=-1",
            "data.stackables.luminous_bloom_forest=.5",
            "data.stackables['legacy-scroll']=-1",
            "data.items.flower={templateId='luminous_bloom_forest',quantity=1};"
            "data.dungeonOnlyItemCleanup={schemaVersion=1,stackables={schemaVersion=1},"
            "items={schemaVersion=1,flower={quantity=7}}}",
            "data.stackables.resentment_crystal=1;"
            "data.dungeonOnlyItemCleanup={schemaVersion=1,stackables={schemaVersion=1,resentment_crystal=9007199254740991},"
            "items={schemaVersion=1}}",
        ])

    def test_row_54_missing_v2_owned_maps_never_unbind_or_recreate_equipment(self):
        self.run_faults([
            "data.items=nil",
            "data.equippedByCharacter=nil;data.items.owned={kind='EQUIPMENT',itemInstanceId='owned',"
            "templateId='fixture-current-equipment',slot='WEAPON',boundCharacterId='existing-owner',locked=true}",
        ])

    def test_row_64_real_legacy_quantity_arithmetic_exception_preserves_original_domain(self):
        self.lua.execute('''
            core_reset()
            local data=inventory_row_source()
            data.growthDataVersion=1
            data.items.legacy={kind='MATERIAL',templateId='fixture-material',quantity='private-bad-quantity'}
            local raw=_HttpService:JSONEncode(data)
            local attempted=pcall(function()
                _PlayerInventorySupportLogic:BuildMigrateToCurrent(_HttpService:JSONDecode(raw))
            end)
            assert(not attempted,'fixture must reach the authored arithmetic exception')
            rewrite_durable.Inventory=raw;rewrite_manager:LoadAndBootstrap()
            core_assert_preserved('Inventory',raw)
            assert(rewrite_manager._T.loadIsolatedDomains.Inventory=='MIGRATION_EXCEPTION')
            for _,line in ipairs(rewrite_logs)do assert(not string.find(line,'private-bad-quantity',1,true))end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
