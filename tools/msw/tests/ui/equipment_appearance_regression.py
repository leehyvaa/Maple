"""Equipped weapon, armor and accessory draw over the member's saved costume (2026-10-21)."""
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
                ac_ring={rendererContract='EQUIP_AND_ICON',avatarSlot='EYE_ACCESSORY',avatarItemRuid='glasses'},
                ac_earring={rendererContract='EQUIP_AND_ICON',avatarSlot='EAR_ACCESSORY',avatarItemRuid='earring'},
                ar_shirt={rendererContract='EQUIP_AND_ICON',avatarSlot='COAT',avatarItemRuid='shirt'},
                ac_icon={rendererContract='ICON_ONLY',avatarSlot='EAR_ACCESSORY',avatarItemRuid='icon-only'}}
            _PresentationAssetCatalogLogic={GetAvatarVisual=function() return nil end,
                GetEquipmentVisual=function(_,id) return visuals[id] end,
                GetPairedPantsRuid=function(_,coat) return coat=='shirt' and 'shirt-pants' or '' end}
            _StarterAppearanceCatalogLogic={GetByCostumeId=function(_,id)
                if id=='starter-bowmaster-202610' then return {oneHandRuid='cosmetic-bow'} end end}
            base={bodyRuid='body',coatRuid='own-coat',pantsRuid='own-pants',longcoatRuid='',capRuid='own-cap',
                eyeAccessoryRuid='',earAccessoryRuid='',oneHandRuid='stale',twoHandRuid='',subWeaponRuid=''}
            function inventory(weapon,armor,accessory)
                return {items={w={templateId=weapon},a={templateId=armor},c={templateId=accessory}},
                    equippedByCharacter={hero={weapon=weapon and 'w' or '',armor=armor and 'a' or '',
                        accessory=accessory and 'c' or ''}}}
            end
            logic=_AvatarEquipmentAppearanceLogic
        ''')

    def test_armor_and_accessory_draw_over_the_base_costume(self):
        self.lua.execute('''
            local a=logic:Build(base,'hero',inventory(nil,'ar_mail','ac_ring'),'')
            assert(a.longcoatRuid=='mail' and a.coatRuid=='' and a.pantsRuid=='', 'long-coat armor replaces top and bottom')
            assert(a.capRuid=='own-cap' and a.eyeAccessoryRuid=='glasses', 'accessory draws its own slot only')
            assert(a.oneHandRuid=='' and a.twoHandRuid=='', 'bare-handed without a weapon')
            local cap=logic:Build(base,'hero',inventory(nil,'ar_cap',nil),'')
            assert(cap.capRuid=='helmet' and cap.coatRuid=='own-coat')
            local shirt=logic:Build(base,'hero',inventory(nil,'ar_shirt','ac_earring'),'')
            assert(shirt.coatRuid=='shirt' and shirt.pantsRuid=='own-pants' and shirt.earAccessoryRuid=='earring')
            -- A long-coat costume saves no pants; a coat armor over it borrows the coat's catalogued pants.
            local robed={bodyRuid='body',coatRuid='',pantsRuid='',longcoatRuid='own-robe'}
            local robeShirt=logic:Build(robed,'hero',inventory(nil,'ar_shirt',nil),'')
            assert(robeShirt.coatRuid=='shirt' and robeShirt.longcoatRuid=='' and robeShirt.pantsRuid=='shirt-pants')
            assert(robed.pantsRuid=='' and robed.longcoatRuid=='own-robe', 'the saved costume is not mutated')
            local iconOnly=logic:Build(base,'hero',inventory(nil,nil,'ac_icon'),'')
            assert(iconOnly.earAccessoryRuid=='', 'ICON_ONLY rows still never dress')
            -- Unequipping shows the saved costume again because every build starts from the base.
            local bare=logic:Build(base,'hero',inventory(nil,nil,nil),'')
            assert(bare.coatRuid=='own-coat' and bare.pantsRuid=='own-pants' and bare.capRuid=='own-cap')
        ''')

    def test_snapshot_equipment_ids_dress_rivals_and_old_snapshots_keep_the_costume(self):
        self.lua.execute('''
            local equipment={weaponTemplateId='wp_bow',armorTemplateId='ar_shirt',accessoryTemplateId='ac_earring'}
            local a=logic:BuildWithEquipment(base,'',equipment,nil)
            assert(a.twoHandRuid=='bow' and a.coatRuid=='shirt' and a.earAccessoryRuid=='earring')
            local b=logic:ResolveAppearance({appearance=base,equipmentBonuses=equipment})
            assert(b.twoHandRuid=='bow' and b.coatRuid=='shirt' and b.earAccessoryRuid=='earring')
            -- A snapshot saved before 2026-10-21 has only the weapon id.
            local old=logic:ResolveAppearance({appearance=base,equipmentBonuses={weaponTemplateId='wp_sword'}})
            assert(old.oneHandRuid=='sword' and old.coatRuid=='own-coat' and old.earAccessoryRuid=='')
            assert(base.coatRuid=='own-coat' and base.oneHandRuid=='stale', 'snapshot appearance is not mutated')
            local long=logic:BuildWithEquipment(base,'',{weaponTemplateId='wp_sword',armorTemplateId='ar_mail'},nil)
            assert(long.longcoatRuid=='mail' and long.oneHandRuid=='sword', 'armor never clears the weapon')
        ''')

    def test_equipped_weapon_is_drawn_on_the_bare_handed_base(self):
        self.lua.execute('''
            local a=logic:Build(base,'hero',inventory('wp_sword','ar_mail','ac_ring'),'')
            assert(a.oneHandRuid=='sword' and a.twoHandRuid=='' and a.longcoatRuid=='mail')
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

    def test_starter_costume_marker_never_replaces_the_equipped_weapon(self):
        self.lua.execute('''
            base.starterCostumeId='starter-bowmaster-202610'
            local a=logic:Build(base,'hero',inventory('wp_sword','ar_mail','ac_ring'),'')
            assert(a.oneHandRuid=='sword' and a.twoHandRuid=='' and a.longcoatRuid=='mail')
            local b=logic:ResolveAppearance({appearance=base,weaponTemplateId='wp_bow'})
            assert(b.twoHandRuid=='bow' and b.oneHandRuid=='')
            local c=logic:ResolveAppearance({appearance=base,weaponTemplateId=''})
            assert(c.oneHandRuid=='' and c.twoHandRuid=='', 'no cosmetic weapon without equipment')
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
