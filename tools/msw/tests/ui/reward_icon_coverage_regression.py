"""Exercise reward icon branches against the current public catalogs."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

def rows(name):
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

class RewardIcons(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('RewardSummaryUILogic', only={'BindResourceIcon', 'UpdateRewardCell'})
        self.h.load_class('RewardRowPresenterLogic', only={'LabelText', 'ResolveIconRuid'})
        self.h.load_class('ManualExplorationPresentationCatalogLogic', only={'GetRecoveredResourcePresentation'})
        self.h.load_class('GrowthItemCatalogLogic', only={'Resolve', 'ItemIconRuid', 'GetSkillStoneVisual', 'ItemName'})
        self.h.load_class('SkillStoneIconPresentationLogic', only={'Clear', 'Apply'})
        # Non-stone reward art is fitted by the shared item-icon profile since c88beb9d.
        self.h.load_class('ItemIconFitLogic')
        self.assets = {r['assetKey']: r['ruid'] for r in rows('PresentationAssetData')}
        growth = rows('GrowthItemCatalogData')
        catalog = {'entries': {r['itemId']: {'itemId': r['itemId'], 'iconRuid': r['iconImageRuid'], 'titleKey': r['titleKey']} for r in growth if r['matchMode'] == 'EXACT'},
                   'prefixes': [{'itemId': r['itemId'], 'iconRuid': r['iconImageRuid'], 'titleKey': r['titleKey']} for r in growth if r['matchMode'] == 'PREFIX'],
                   'fallback': next({'iconRuid': r['iconImageRuid'], 'titleKey': r['titleKey']} for r in growth if r['matchMode'] == 'FALLBACK')}
        self.growth = growth
        self.h.lua.globals().catalog = self.h.lua.table_from(catalog, recursive=True)
        self.h.lua.globals().assets = self.h.lua.table_from(self.assets)
        self.h.lua.globals().equipment = self.h.lua.table_from({r['templateId']: r for r in rows('EquipmentVisualData')}, recursive=True)
        self.h.lua.globals().skills = self.h.lua.table_from({r['skillId']: r for r in rows('MonsterSkillData')}, recursive=True)
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function DataRef(id) return {DataId=id} end
            Vector2=setmetatable({zero={x=0,y=0}},{__call=function(_,x,y)return {x=x,y=y}end})
            function Vector3(x,y,z)return {x=x,y=y,z=z}end
            Color={white={r=1,g=1,b=1,a=1}};ImageType={Simple=0};PreserveSpriteType={None=0}
            function entity(children)
                local e={Enable=true,SpriteGUIRendererComponent={},TextGUIRendererComponent={},
                    UITransformComponent={RectSize=Vector2(52,52)},children=children or {}}
                function e:GetChildByName(name) return self.children[name] end
                return e
            end
            icon=entity({SkillStoneSkillIcon=entity({Image=entity()})})
            cell=entity({Icon=icon,Quantity=entity()})
            -- Hover wiring is covered in Maker; the grid cell itself only shows art, grade strip and quantity.
            _RewardSummaryUILogic.BindCellHover=function() end;_RewardSummaryUILogic.CellRowIndex={}
            _GrowthItemCatalogLogic.GetSnapshot=function() return catalog end
            _PlayerInventorySupportLogic={CanonicalEngravingScrollId=function(_,id) return id end}
            _InventoryOperationCatalogLogic={CanonicalEngravingScrollId=function(_,id) return id end,
                CanonicalTimeAcceleratorId=function(_,id) return id or '' end}
            _MonsterSkillCatalogLogic={Get=function(_,id) return skills[id] end}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key) return assets[key] or '' end,
                GetEquipmentVisual=function(_,id) return equipment[id] end}
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            _ItemGradePresentationLogic={ApplyItemStripe=function(_,e,id,kind) e.gradeId=id;e.gradeKind=kind end}
        ''')

    def bind(self, row):
        self.h.lua.globals().row = self.h.lua.table_from(row)
        self.h.lua.execute('''
            _RewardSummaryUILogic.CurrentSummary={rows={row}}
            _RewardSummaryUILogic:UpdateRewardCell(1,cell)
            assert(cell.Enable and icon.Enable)
            assert(icon.SpriteGUIRendererComponent.Color.a==1)
            assert(icon.SpriteGUIRendererComponent.Type==ImageType.Simple)
            assert(icon.SpriteGUIRendererComponent.PreserveSprite==PreserveSpriteType.None)
            assert(_RewardRowPresenterLogic:LabelText(row)~='')
            local art=icon.SpriteGUIRendererComponent
            local fit=_ItemIconFitLogic:ScaleForRuid(art.ImageRUID.DataId)
            assert(art.LocalScale.x==fit and art.LocalScale.y==fit,'reward art uses the shared icon fit')
        ''')
        return self.h.lua.eval('icon.SpriteGUIRendererComponent.ImageRUID.DataId')

    def test_supply_gain_and_loss_use_existing_meat_and_clear_skill_inset(self):
        self.bind({'kind': 'SKILL_STONE', 'templateId': 'skill_stone.skill_monster_mon_slime', 'quantity': 1})
        for qty in (25, -25):
            self.assertEqual(self.bind({'kind': 'SUPPLY', 'quantity': qty}), '8f60ea094565421192284c7b364382d5')
            self.h.lua.execute('assert(not icon.children.SkillStoneSkillIcon.Enable and icon.gradeId==nil)')
            self.assertEqual(self.h.lua.eval('cell.children.Quantity.TextGUIRendererComponent.Text'), '+' + str(qty) if qty > 0 else str(qty))

    def test_every_current_resource_equipment_and_skill_has_an_icon(self):
        for resource in ['low_mana_stone', 'mid_mana_stone', 'high_mana_stone', 'low_ore', 'high_ore', 'rare_resource', 'dimension_crystal_fragment', 'dimension_crystal']:
            with self.subTest(resource=resource):
                self.assertEqual(self.bind({'kind': 'RESOURCE_ITEM', 'resourceId': resource, 'quantity': 1}), self.assets['UI.REWARD_ITEM.' + resource.upper()])
        for entry in rows('EquipmentVisualData'):
            self.assertEqual(self.bind({'kind': 'EQUIPMENT', 'templateId': entry['templateId'], 'quantity': 1}), entry['iconImageRuid'])
        for skill in rows('MonsterSkillData'):
            self.assertEqual(self.bind({'kind': 'SKILL_STONE', 'templateId': 'skill_stone.' + skill['skillId'], 'quantity': 1}), self.assets['UI.SKILL_STONE.' + skill['grade']])

    def test_materials_consumables_generic_items_and_extra_wallet_rows(self):
        for kind, item in [('GATHERING_MATERIAL', 'luminous_bloom_forest'), ('MATERIAL', 'MAT_FOREST_ESSENCE'), ('CONSUMABLE', 'engraving_scroll_chaos'), ('ITEM', 'mastery_stone'), ('RESOURCE_ITEM', 'expedition_token')]:
            entry = next(r for r in self.growth if r['itemId'] == item)
            row = {'kind': kind, 'quantity': 2, 'resourceId' if kind == 'RESOURCE_ITEM' else 'templateId': item}
            self.assertEqual(self.bind(row), entry['iconImageRuid'])
            if item == 'MAT_FOREST_ESSENCE':
                self.assertGreater(self.h.lua.eval('icon.SpriteGUIRendererComponent.LocalScale.x'), 1)
        # Final receipts may omit the item kind; every active exact item keeps its catalog icon.
        for entry in self.growth:
            if entry['enabled'] == 'true' and entry['matchMode'] == 'EXACT':
                with self.subTest(item=entry['itemId']):
                    self.assertEqual(self.bind({'kind': 'ITEM', 'templateId': entry['itemId'], 'quantity': 1}), entry['iconImageRuid'])

    def test_unknown_empty_row_clears_previous_icon(self):
        self.bind({'kind': 'SUPPLY', 'quantity': 1})
        self.h.lua.globals().row = self.h.lua.table_from({'kind': 'UNKNOWN', 'quantity': 1})
        self.h.lua.execute('''
            _RewardSummaryUILogic:BindResourceIcon(cell,row)
            assert(not icon.Enable and icon.SpriteGUIRendererComponent.ImageRUID.DataId=='')
            assert(not icon.children.SkillStoneSkillIcon.Enable)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
