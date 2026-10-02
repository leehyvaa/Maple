"""Execute creation gear with production catalogs; check atomic grants and persisted replay."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost


class CreationEquipmentRegression(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})
        self.h.load('PlayerInventorySupportLogic')
        self.h.lua.execute('''
            function fixture(capacity)
                return {schemaVersion=2,dataVersion=7,capacity=capacity or 2,
                    items={schemaVersion=1},equippedByCharacter={schemaVersion=1},
                    appliedOps={schemaVersion=1},lastActionId=''}
            end
            function recruit(strength,intelligence,role)
                return {characterId='new-character',stats={str=strength,int=intelligence},roleTag=role}
            end
            function grant(data,character)
                return _PlayerInventorySupportLogic:BuildRecruitWeaponGrant(data,character)
            end
        ''')

    def tearDown(self):
        self.h.verify()

    def test_stats_choose_sword_staff_and_tie_sword_with_common_armor(self):
        self.h.lua.execute('''
            for _,case in ipairs({{9,2,'MAGE','wp_sword_1302000'},
                {2,9,'FRONTLINE','wp_staff_1382000'},{5,5,'SCOUT','wp_sword_1302000'}}) do
                local d=fixture(); local result=grant(d,recruit(case[1],case[2],case[3]))
                assert(result.ok and result.mutated and result.item.templateId==case[4])
                assert(result.armor.templateId=='ar_recruit_mail' and d.dataVersion==8)
                for field,item in pairs({weapon=result.item,armor=result.armor}) do
                    assert(item.equipmentLevel==1 and item.minLevel==1 and item.accountBound)
                    assert(not item.decomposable and item.boundCharacterId=='new-character')
                    assert(d.equippedByCharacter['new-character'][field]==item.itemInstanceId)
                end
            end
        ''')

    def test_one_free_slot_rejects_both_and_retry_grants_once(self):
        self.h.lua.execute('''
            local d=fixture(1); local character=recruit(2,9,'MAGE')
            local before=_HttpService:JSONEncode(d)
            assert(grant(d,character).code=='INVENTORY_FULL')
            assert(_HttpService:JSONEncode(d)==before)
            d.capacity=2; assert(grant(d,character).mutated)
            local saved=_HttpService:JSONEncode(d)
            d=_HttpService:JSONDecode(saved)
            local restored=_HttpService:JSONEncode(d)
            local result=grant(d,character)
            assert(result.ok and not result.mutated and _HttpService:JSONEncode(d)==restored)
        ''')

    def test_missing_armor_template_does_not_partially_grant_weapon(self):
        self.h.lua.execute('''
            local catalog=_EquipmentCatalogLogic
            local original=catalog.BuildInventoryItem
            catalog.BuildInventoryItem=function(self,id,template,bound)
                if template=='ar_recruit_mail' then return nil end
                return original(self,id,template,bound)
            end
            local d=fixture(); local before=_HttpService:JSONEncode(d)
            assert(grant(d,recruit(9,2,'SCOUT')).code=='EQUIPMENT_TEMPLATE_NOT_FOUND')
            assert(_HttpService:JSONEncode(d)==before)
            catalog.BuildInventoryItem=original
        ''')

    def test_conflicting_slot_or_instance_keeps_existing_equipment(self):
        self.h.lua.execute('''
            for _,field in ipairs({'weapon','armor'}) do
                local d=fixture(10)
                d.equippedByCharacter['new-character']={[field]='existing'}
                local before=_HttpService:JSONEncode(d)
                assert(grant(d,recruit(2,9,'MAGE')).code=='ITEM_INSTANCE_DUPLICATE')
                assert(_HttpService:JSONEncode(d)==before)
                d=fixture(10); d.items['recruit-new-character-'..field]={kind='EQUIPMENT'}
                before=_HttpService:JSONEncode(d)
                assert(grant(d,recruit(2,9,'MAGE')).code=='ITEM_INSTANCE_DUPLICATE')
                assert(_HttpService:JSONEncode(d)==before)
            end
        ''')

    def test_initial_roster_and_inventory_use_same_base_stats(self):
        self.h.lua.execute('''
            local inventory=_PlayerInventoryComponent:BuildDefaultData()
            for _,starter in ipairs(_CharacterProgressionRepositoryLogic:GetStarterRoster()) do
                local stats=_CharacterTemplateCatalogLogic:Get(starter.templateId)
                local slots=inventory.equippedByCharacter[starter.characterId]
                local expected=stats.int>stats.str and 'wp_staff_1382000' or 'wp_sword_1302000'
                assert(inventory.items[slots.weapon].templateId==expected)
                assert(inventory.items[slots.armor].templateId=='ar_recruit_mail')
                assert(inventory.items[slots.weapon].equipmentLevel==1)
                assert(inventory.items[slots.armor].equipmentLevel==1)
                assert(inventory.items[slots.accessory]~=nil)
            end
        ''')

    def test_component_payload_roundtrip_equips_both_without_storage(self):
        self.h.lua.execute('''
            local inventory=_PlayerInventoryComponent
            inventory:Hydrate(_HttpService:JSONEncode(fixture()))
            local character=recruit(2,9,'MAGE')
            local result=inventory:GrantRecruitWeapon(character)
            assert(result.mutated and result.armor~=nil)
            local saved=inventory.PayloadJson
            inventory:Hydrate(saved)
            assert(not inventory:GrantRecruitWeapon(character).mutated)
            assert(inventory.PayloadJson==saved)
            local d=inventory:GetData()
            local slots=d.equippedByCharacter[character.characterId]
            assert(d.items[slots.weapon].templateId=='wp_staff_1382000')
            assert(d.items[slots.armor].templateId=='ar_recruit_mail')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
