from pathlib import Path
import csv
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class ChaosScrollRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('InventoryOperationCatalogLogic', {'CanonicalEngravingScrollId', 'IsRetiredUnusedMaterial'})
        self.h.load_class('PlayerInventorySupportLogic', {'CanonicalEngravingScrollId', 'ConsolidateEngravingScrolls', 'IsRetiredUnusedMaterial'})

    def test_quantity_backup_and_idempotence(self):
        self.h.lua.execute('''
            local s=_PlayerInventorySupportLogic
            local d={stackables={engraving_scroll_low_str=2,engraving_scroll_weapon_str=3,engraving_scroll_chaos=4,engraving_refine_stone=7}}
            assert(s:ConsolidateEngravingScrolls(d).moved==5)
            assert(d.stackables.engraving_scroll_chaos==9)
            assert(d.stackables.engraving_refine_stone==7)
            assert(d.legacyEngravingScrolls.engraving_scroll_weapon_str==3)
            assert(s:ConsolidateEngravingScrolls(d).moved==0)
            assert(d.stackables.engraving_scroll_chaos==9)
        ''')

    def test_invalid_balance_does_not_partially_convert(self):
        self.h.lua.execute('''
            local d={stackables={engraving_scroll_low_str=2,engraving_scroll_weapon_str=-1,engraving_scroll_chaos=4}}
            assert(not _PlayerInventorySupportLogic:ConsolidateEngravingScrolls(d).ok)
            assert(d.stackables.engraving_scroll_low_str==2 and d.stackables.engraving_scroll_chaos==4)
        ''')

    def test_drop_and_catalog_contract(self):
        def rows(name):
            with (ROOT/'RootDesk/MyDesk/Data/Catalogs'/name).open(encoding='utf-8-sig',newline='') as f:
                return list(csv.DictReader(f))
        drops=[r for r in rows('MonsterDropData.csv') if r['itemTemplateId'].startswith('engraving_scroll_')]
        self.assertTrue(drops)
        self.assertEqual({r['itemTemplateId'] for r in drops},{'engraving_scroll_chaos_free'})
        for name in ['GrowthItemCatalogData.csv','ItemUseData.csv']:
            active=[r['itemId'] for r in rows(name) if r['itemId'].startswith('engraving_scroll_') and r['enabled']=='true']
            self.assertEqual(active,['engraving_scroll_chaos','engraving_scroll_chaos_free'])

    def test_bag_merge_preserves_priority_and_drop_receipt(self):
        self.h.load_class('MasterDataValueLogic', {'CopyValue'})
        self.h.load_class('AsyncSnapshotLogic', {'CopyValue'})
        self.h.load_class('ManualProgressionCargoSupportLogic', {'EnsureRecoveredItems'})
        self.h.lua.execute('''
            local party={cargoOrder={"R:low_ore","I:CONSUMABLE:engraving_scroll_low_str","I:CONSUMABLE:engraving_scroll_chaos"},
                recoveredItems={schemaVersion=1,appliedDropKeys={schemaVersion=1,drop1=true},rows={
                    {kind="CONSUMABLE",templateId="engraving_scroll_low_str",itemKey="CONSUMABLE:engraving_scroll_low_str",quantity=2},
                    {kind="CONSUMABLE",templateId="engraving_scroll_chaos",itemKey="CONSUMABLE:engraving_scroll_chaos",quantity=3}}}}
            _ManualProgressionCargoSupportLogic:EnsureRecoveredItems(party)
            _ManualProgressionCargoSupportLogic:EnsureRecoveredItems(party)
            assert(#party.recoveredItems.rows==1 and party.recoveredItems.rows[1].quantity==5)
            assert(#party.cargoOrder==2 and party.cargoOrder[2]=="I:CONSUMABLE:engraving_scroll_chaos")
            assert(party.recoveredItems.appliedDropKeys.drop1)
            assert(#party.recoveredItems.legacyEngravingRows==1)
        ''')

if __name__=='__main__': unittest.main()
