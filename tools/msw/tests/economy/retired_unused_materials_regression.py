"""Unused materials cannot drop, survive in active bags, or reappear from old rewards."""
import csv
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
IDS={'MAT_HIDDEN_SEAL_FRAGMENT','MAT_SLIME_GEL'}

class RetiredMaterialsRegression(unittest.TestCase):
    def test_sources_and_catalogs(self):
        def rows(name):
            with (ROOT/'RootDesk/MyDesk/Data/Catalogs'/name).open(encoding='utf-8-sig',newline='') as f:
                return list(csv.DictReader(f))
        for name in ['MonsterDropData.csv','SettlementRewardData.csv']:
            self.assertFalse(any(r['itemTemplateId'] in IDS for r in rows(name)))
        for name in ['GrowthItemCatalogData.csv','ItemUseData.csv']:
            retired=[r for r in rows(name) if r['itemId'] in IDS]
            self.assertEqual(len(retired),2)
            self.assertTrue(all(r['enabled']=='false' for r in retired))

    def test_inventory_archive_and_old_grant(self):
        h=create_harness()
        h.load_class('PlayerInventorySupportLogic',{'ArchiveRetiredUnusedMaterials','IsRetiredUnusedMaterial',
                     'CanonicalEngravingScrollId','SupportAddStackablesOnce'})
        h.load_class('SkillProjectionDomainLogic',{'LegacyFragmentStoneRate'})
        h.load_class('InventoryOperationCatalogLogic',{'CanonicalEngravingScrollId','IsRetiredUnusedMaterial','IsDungeonOnlyItem'})
        h.lua.execute('''
            _InventoryOperationCatalogLogic.ContainsStackable=function() return true end
            -- Receipt admission checks equipment references; this bag holds no equipment rows.
            _EquipmentCatalogLogic={EnsureLoaded=function() return true end,GetOwned=function() return nil end}
            local s=_PlayerInventorySupportLogic
            local d={schemaVersion=1,stackables={MAT_SLIME_GEL=7,MAT_HIDDEN_SEAL_FRAGMENT=2,mastery_stone=3},appliedOps={}}
            assert(s:ArchiveRetiredUnusedMaterials(d))
            assert(not s:ArchiveRetiredUnusedMaterials(d))
            assert(d.retiredUnusedMaterials.MAT_SLIME_GEL==7 and d.retiredUnusedMaterials.MAT_HIDDEN_SEAL_FRAGMENT==2)
            assert(d.stackables.MAT_SLIME_GEL==0 and d.stackables.mastery_stone==3)
            assert(s:SupportAddStackablesOnce(d,"old-reward",{MAT_SLIME_GEL=3,mastery_stone=1}).ok)
            assert(d.stackables.MAT_SLIME_GEL==0 and d.stackables.mastery_stone==4)
            assert(s:SupportAddStackablesOnce(d,"old-reward",{MAT_SLIME_GEL=3,mastery_stone=1}).ok)
            assert(d.stackables.mastery_stone==4)
        ''')

    def test_bag_archive_and_frozen_drop(self):
        h=create_harness()
        h.load_class('InventoryOperationCatalogLogic',{'CanonicalEngravingScrollId','IsRetiredUnusedMaterial'})
        h.load_class('PlayerInventorySupportLogic',{'IsRetiredUnusedMaterial','CanonicalEngravingScrollId'})
        h.load_class('MasterDataValueLogic',{'CopyValue'})
        h.load_class('AsyncSnapshotLogic',{'CopyValue'})
        h.load_class('ManualProgressionCargoSupportLogic',{'EnsureRecoveredItems','CreateRecoveredItems',
                     'AddRecoveredItem','BuildRecoveredItemKey'})
        h.lua.execute('''
            local row={kind="MATERIAL",templateId="MAT_SLIME_GEL",quantity=2,itemKey="MATERIAL:MAT_SLIME_GEL"}
            local p={cargoOrder={"I:MATERIAL:MAT_SLIME_GEL","R:low_ore"},recoveredItems={schemaVersion=1,rows={row}}}
            local s=_ManualProgressionCargoSupportLogic
            assert(s:EnsureRecoveredItems(p).ok)
            assert(#p.recoveredItems.rows==0 and #p.recoveredItems.retiredUnusedMaterialRows==1)
            assert(#p.cargoOrder==1 and p.cargoOrder[1]=="R:low_ore")
            assert(s:AddRecoveredItem(p,row,"frozen-drop").ok)
            assert(#p.recoveredItems.rows==0 and p.recoveredItems.appliedDropKeys['frozen-drop'])
            assert(s:EnsureRecoveredItems(p).ok and #p.recoveredItems.retiredUnusedMaterialRows==1)
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
