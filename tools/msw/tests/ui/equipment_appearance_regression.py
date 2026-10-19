"""Saved starter costumes override weapon visuals; unmarked members retain equipped-weapon behavior."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tools/msw'))
from mlua_test_harness import create_harness


class EquipmentAppearanceTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('AvatarEquipmentAppearanceLogic')
        self.lua = self.h.lua
        self.lua.execute('''
            _MasterDataValueLogic={CopyValue=function(_,v) return v end}
            local visuals={
                wp_sword={rendererContract='EQUIP_AND_ICON',avatarSlot='ONE_HANDED_WEAPON',avatarItemRuid='sword'},
                wp_bow={rendererContract='EQUIP_AND_ICON',avatarSlot='TWO_HANDED_WEAPON',avatarItemRuid='bow'},
                ar_mail={rendererContract='EQUIP_AND_ICON',avatarSlot='LONGCOAT',avatarItemRuid='mail'},
                ar_cap={rendererContract='EQUIP_AND_ICON',avatarSlot='CAP',avatarItemRuid='helmet'},
                ac_ring={rendererContract='EQUIP_AND_ICON',avatarSlot='EYE_ACCESSORY',avatarItemRuid='glasses'}}
            _PresentationAssetCatalogLogic={GetAvatarVisual=function() return nil end,
                GetEquipmentVisual=function(_,id) return visuals[id] end}
            _StarterAppearanceCatalogLogic={GetByCostumeId=function(_,id)
                if id=='starter-bowmaster-202610' then return {oneHandRuid='cosmetic-bow'} end end}
            base={bodyRuid='body',coatRuid='own-coat',pantsRuid='own-pants',longcoatRuid='',capRuid='own-cap',
                eyeAccessoryRuid='',oneHandRuid='stale',twoHandRuid='',subWeaponRuid=''}
            function inventory(weapon,armor,accessory)
                return {items={w={templateId=weapon},a={templateId=armor},c={templateId=accessory}},
                    equippedByCharacter={hero={weapon=weapon and 'w' or '',armor=armor and 'a' or '',
                        accessory=accessory and 'c' or ''}}}
            end
            logic=_AvatarEquipmentAppearanceLogic
        ''')

    def test_armor_and_accessory_keep_the_base_costume(self):
        self.lua.execute('''
            local a=logic:Build(base,'hero',inventory(nil,'ar_mail','ac_ring'),'')
            assert(a.coatRuid=='own-coat' and a.pantsRuid=='own-pants' and a.longcoatRuid=='', 'armor never dresses')
            assert(a.capRuid=='own-cap' and a.eyeAccessoryRuid=='', 'accessory never dresses')
            assert(a.oneHandRuid=='' and a.twoHandRuid=='', 'bare-handed without a weapon')
            local cap=logic:Build(base,'hero',inventory(nil,'ar_cap',nil),'')
            assert(cap.capRuid=='own-cap')
        ''')

    def test_equipped_weapon_is_drawn_on_the_bare_handed_base(self):
        self.lua.execute('''
            local a=logic:Build(base,'hero',inventory('wp_sword','ar_mail','ac_ring'),'')
            assert(a.oneHandRuid=='sword' and a.twoHandRuid=='' and a.coatRuid=='own-coat')
            local b=logic:Build(base,'hero',inventory('wp_bow',nil,nil),'')
            assert(b.twoHandRuid=='bow' and b.oneHandRuid=='')
        ''')

    def test_base_costume_is_not_mutated(self):
        self.lua.execute('''
            _MasterDataValueLogic={CopyValue=function(_,v) if type(v)~='table' then return v end
                local c={} for k,x in pairs(v) do c[k]=x end return c end}
            logic:Build(base,'hero',inventory('wp_sword',nil,nil),'')
            assert(base.oneHandRuid=='stale' and base.coatRuid=='own-coat')
        ''')

    def test_new_starter_weapon_survives_equipment_changes_and_snapshot_projection(self):
        self.lua.execute('''
            base.starterCostumeId='starter-bowmaster-202610'
            for _,w in ipairs({'wp_sword','wp_bow',''}) do
                local inv=inventory(w,'ar_mail','ac_ring')
                local a=logic:Build(base,'hero',inv,'')
                assert(a.oneHandRuid=='cosmetic-bow' and a.twoHandRuid=='' and a.subWeaponRuid=='')
                assert(a.coatRuid=='own-coat' and inv.items.w.templateId==w, 'rendering never changes gear')
                local b=logic:ResolveAppearance({appearance=base,weaponTemplateId=w})
                assert(b.oneHandRuid=='cosmetic-bow' and b.twoHandRuid=='')
            end
        ''')

    def test_missing_or_unknown_marker_keeps_legacy_equipped_weapon(self):
        self.lua.execute('''
            for _,id in ipairs({'','removed-costume'}) do
                base.starterCostumeId=id
                local a=logic:Build(base,'char-scout',nil,'')
                assert(a.oneHandRuid=='' and a.twoHandRuid=='')
                local b=logic:BuildWithWeaponTemplate(base,'','wp_bow')
                assert(b.twoHandRuid=='bow' and b.oneHandRuid=='')
            end
        ''')


if __name__ == '__main__':
    unittest.main()
