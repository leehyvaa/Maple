"""Equipment rendering scans ownership once per render, keeping current snapshot semantics."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class EquipmentGridWorkRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ExpeditionMaintenanceRosterPolicyLogic')
        self.h.lua.execute('''
            policy=_ExpeditionMaintenanceRosterPolicyLogic
            ownerScans=0;names=0;locale='ko'
            policy.CharacterNameById=function(_,snapshot,id)
                names=names+1;return locale..':'..(snapshot.names[id] or 'missing')
            end
            policy.EquipmentIconRuid=function(_,item) return 'icon:'..item.templateId end
            _CombatSpatialCatalogLogic={ResolveWeaponType=function() return 'SWORD' end}
            function snapshot(count)
                local equipped={schemaVersion=1,invalid=5,A={weapon='w1',armor='w2',accessory='w3'},B={weapon='w4'}}
                setmetatable(equipped,{__pairs=function(t) ownerScans=ownerScans+1;return next,t,nil end})
                local s={names={A='Alice',B='Bob'},inventory={items={},equippedByCharacter=equipped}}
                local ids={WEAPON={}}
                for i=1,count do
                    local id='w'..i
                    s.inventory.items[id]={templateId='template'..i,equipmentLevel=i,optimizedCharacterId=i==2 and 'A' or ''}
                    table.insert(ids.WEAPON,id)
                end
                return s,ids
            end
        ''')

    def test_large_grid_scans_owners_once_and_resolves_each_name_once(self):
        self.h.lua.execute('''
            local s,ids=snapshot(250)
            local rows=policy:BuildEquipmentGrid(s,'A','w2','WEAPON',ids)
            assert(#rows==250 and ownerScans==1,'ownership scan scales with item count')
            assert(names==2,'owner names recalculated per item')
            assert(rows[1].ownerName=='ko:Alice' and rows[1].equippedBySelectedCharacter)
            assert(rows[2].selected and rows[2].optimized and rows[3].isEquipped)
            assert(rows[4].ownerName=='ko:Bob' and not rows[5].isEquipped)
            assert(rows[250].itemId=='w250' and rows[250].equipmentLevel==250 and rows[250].weaponType=='SWORD')
        ''')

    def test_in_place_equip_unequip_rename_and_locale_changes_are_not_cached_across_renders(self):
        self.h.lua.execute('''
            local s,ids=snapshot(6)
            local first=policy:BuildEquipmentGrid(s,'A','','WEAPON',ids)
            s.inventory.equippedByCharacter.A.weapon='w5'
            s.inventory.equippedByCharacter.B.weapon='w1'
            s.names.B='Renamed';locale='en'
            local second=policy:BuildEquipmentGrid(s,'A','','WEAPON',ids)
            assert(second[1].ownerName=='en:Renamed' and not second[1].equippedBySelectedCharacter)
            assert(not second[4].isEquipped and second[4].ownerName=='')
            assert(second[5].isEquipped and second[5].equippedBySelectedCharacter)
            assert(first[1].ownerName=='ko:Alice' and first[1].equippedBySelectedCharacter)
            second[1].ownerName='caller edit'
            assert(s.names.B=='Renamed' and s.inventory.equippedByCharacter.B.weapon=='w1')
        ''')

    def test_legacy_missing_items_empty_snapshot_and_duplicate_owner_order_match_old_lookup(self):
        self.h.lua.execute('''
            local s,ids=snapshot(5)
            s.inventory.equippedByCharacter.B.weapon='w1'
            local expected=policy:EquippedOwnerCharacterId(s,'w1')
            s.inventory.items.w3=nil
            local rows=policy:BuildEquipmentGrid(s,'A','w3','WEAPON',ids)
            assert(rows[1].ownerName=='ko:'..s.names[expected],'duplicate ownership chose a different first match')
            assert(rows[3].itemId=='w3' and not rows[3].visible and rows[3].selected)
            assert(rows[3].ownerName=='' and not rows[3].equippedBySelectedCharacter)
            assert(#policy:BuildEquipmentGrid(nil,'','','',{})==0)
            assert(#policy:BuildEquipmentGrid({inventory={}},'','','WEAPON',{})==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
