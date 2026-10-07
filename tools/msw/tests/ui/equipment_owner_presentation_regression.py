"""Equipment owner labels preserve legacy metadata and share the roster display-name contract.

Runs authored presenter and roster policy with explicit copy/format/entity ports.
No Maker rendering, retirement feature activation or account mutation occurs.
"""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness


class EquipmentOwnerPresentationRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.lua=self.h.lua
        self.h.load_class('EquipmentOptimizationPresenterLogic')
        self.h.load_class('CharacterRosterValuePolicyLogic',{'FindCharacter','CharacterDisplayName'})
        self.lua.execute('''
            _PresentationCopyCatalogLogic={Text=function(_,key)
                if key=='ui.equipment.optimization.detail' then return '%s|%s' end
                return string.match(key,'[^.]+$')
            end,FormatLegacy=function(_,template,values) return string.format(template,table.unpack(values)) end}
        ''')

    def test_live_and_legacy_owner_labels_preserve_the_input(self):
        self.lua.execute('''
            local view=_EquipmentOptimizationPresenterLogic
            local roster={characters={{characterId='owner',baseName='Current Name'}}}
            for _,row in ipairs({
                {snapshot=roster,name='Saved Name',expected='Current Name'},
                {snapshot={},name='Saved Name',expected='Saved Name'},
                {snapshot={},name='',expected='owner'},
                {snapshot={},expected='owner'}
            }) do
                local item={optimizedCharacterId='owner',optimizedCharacterName=row.name,
                    slot='WEAPON',quantity=2,legacyExtension={id='kept'}}
                local reloaded=_HttpService:JSONDecode(_HttpService:JSONEncode(item))
                local original=_HttpService:JSONEncode(reloaded)
                assert(view:Describe(row.snapshot,reloaded)==row.expected..'|primary_bonus')
                assert(_HttpService:JSONEncode(reloaded)==original, 'presentation must not migrate saved metadata')
            end
        ''')

    def test_unoptimized_and_slot_specific_copy_keep_their_contract(self):
        self.lua.execute('''
            local view=_EquipmentOptimizationPresenterLogic
            assert(view:Describe({},nil)=='')
            assert(view:Describe({},{optimizedCharacterId=''})=='')
            assert(view:BonusText(nil)=='primary_bonus')
            assert(view:BonusText({slot='ARMOR'})=='primary_bonus')
            assert(view:BonusText({slot='ACCESSORY'})=='health_bonus')
            assert(view:Describe(nil,{optimizedCharacterId='owner',optimizedCharacterName='Saved',slot='ACCESSORY'})
                =='Saved|health_bonus')
        ''')

    def test_reused_badges_clear_at_motion_content_and_root_fallback(self):
        self.lua.execute('''
            local badge={Enable=false}
            local content={GetChildByName=function(_,key) if key=='OptimizationBadge' then return badge end end}
            local nested={GetChildByName=function(_,key) if key=='MotionContent' then return content end end}
            local flat={GetChildByName=function(_,key) if key=='OptimizationBadge' then return badge end end}
            local view=_EquipmentOptimizationPresenterLogic
            for _,entity in ipairs({nested,flat}) do
                view:ApplyBadge(entity,true); assert(badge.Enable)
                view:ApplyBadge(entity,false); assert(not badge.Enable)
            end
            view:ApplyBadge(nil,true)
        ''')


if __name__=='__main__': unittest.main()
