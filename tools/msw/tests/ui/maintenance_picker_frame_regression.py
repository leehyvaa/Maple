"""Maintenance picker chrome must stay attached to its window (2026-10-15).

1. The instructor picker's window skin (PanelFrame) was a stretch child with a 0x0 rect; Maker resolved it to
   nothing, so the title, card and buttons floated over the dim with no panel behind them.
2. The equipment picker shrinks its window to 1200 wide, but the 1440-wide title bar stayed, sticking out past
   both sides of the window.
3. (2026-10-17) The equipment picker drops its title bar and title but keeps the X; item targeting keeps both.
   Optimization is still being checked, so only Maker shows it: live hides the button, centres Engrave under
   the detail card, and refuses the confirmation even if it is reached another way.
Local UIBuilder/Lua regression only; Maker rendering is verified separately.
"""
import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class InstructorPickerFrame(unittest.TestCase):
    def test_panel_frame_renders_the_full_picker_window(self):
        # Structured UI is inspected through its builder, never raw JSON.
        result = subprocess.run(['node', '-e', r'''
const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b=UIBuilder.read('ui/ExpeditionMaintenanceUI.ui');
const P='ScreenRoot/Window/MemberChrome/InstructorPicker';
const t=p=>b.getComponent(P+p,'MOD.Core.UITransformComponent');
const s=b.getComponent(P+'/PanelFrame','MOD.Core.SpriteGUIRendererComponent');
console.log(JSON.stringify({picker:t(''),frame:t('/PanelFrame'),ruid:s.ImageRUID&&s.ImageRUID.DataId,alpha:s.Color.a}));
'''], cwd=ROOT, check=True, capture_output=True, text=True)
        data = json.loads(result.stdout.strip().splitlines()[-1])
        frame, picker = data['frame'], data['picker']
        # Rendered size of each axis: parent span * (anchor max - min) + (offset max - offset min).
        for axis in ('x', 'y'):
            span = frame['AnchorsMax'][axis] - frame['AnchorsMin'][axis]
            rendered = (picker['RectSize'][axis] * span if span else frame['RectSize'][axis]) \
                + (frame['OffsetMax'][axis] - frame['OffsetMin'][axis] if span else 0)
            self.assertEqual(rendered, picker['RectSize'][axis], f'PanelFrame {axis} must cover the picker window')
        self.assertTrue(data['ruid'])
        self.assertEqual(data['alpha'], 1)


class EquipmentPickerHeader(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('WarehouseItemDialogLogic', {'ApplyEquipmentLayout', 'ConfirmOptimization'})
        self.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            entities={}
            local function entity()
                return setmetatable({Enable=true,UITransformComponent={RectSize=Vector2(0,0),anchoredPosition=Vector2(0,0)}},
                    {__index=function(t,k) local c={}; rawset(t,k,c); return c end})
            end
            d=_WarehouseItemDialogLogic
            d.Control=function(_,path) entities[path]=entities[path] or entity(); return entities[path] end
            d:Control('Picker/Window').UITransformComponent.RectSize=Vector2(1440,820)
            d:Control('Picker/Window/BlueSkyHeader').UITransformComponent.RectSize=Vector2(1440,96)
            d:Control('Picker/Window/EquipmentDetail/Card').UITransformComponent.anchoredPosition=Vector2(292,-40)
            d:Control('Picker/Window/EquipmentDetail/Engrave').UITransformComponent.anchoredPosition=Vector2(156,-292)
            makerVisible=true
            _LaunchFeatureGateLogic={IsMakerOnlyVisible=function() return makerVisible end}
            d.Rows={}; d.Page=1
            _UILogic={SetSiblingIndex=function() end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            _EquipmentOptimizationPresenterLogic={Copy=function(_,k) return k end}
        ''')

    def test_title_bar_follows_window_width_in_both_modes(self):
        self.lua.execute('''
            local header=d:Control('Picker/Window/BlueSkyHeader').UITransformComponent
            local window=d:Control('Picker/Window').UITransformComponent
            d.Mode='EQUIP';d:ApplyEquipmentLayout()
            assert(window.RectSize.x==1200 and header.RectSize.x==1200 and header.RectSize.y==96,
                'title bar sticks out of the 1200-wide equipment window: '..tostring(header.RectSize.x))
            d.Mode='USE';d:ApplyEquipmentLayout()
            assert(window.RectSize.x==1440 and header.RectSize.x==1440 and header.RectSize.y==96)
        ''')

    def test_equipment_picker_hides_title_bar_but_keeps_close(self):
        self.lua.execute('''
            d.Mode='EQUIP';d:ApplyEquipmentLayout()
            assert(entities['Picker/Window/BlueSkyHeader'].Enable==false, 'equipment picker title bar must be hidden')
            assert(entities['Picker/Window/Title'].Enable==false, 'equipment picker title must be hidden')
            assert(entities['Picker/Window/Close'].Enable==true, 'the X must stay')
            d.Mode='USE';d:ApplyEquipmentLayout()
            assert(entities['Picker/Window/BlueSkyHeader'].Enable==true and entities['Picker/Window/Title'].Enable==true,
                'item targeting keeps its title bar')
        ''')

    def test_optimize_is_maker_only(self):
        self.lua.execute('''
            local engrave=entities['Picker/Window/EquipmentDetail/Engrave'].UITransformComponent
            d.Mode='EQUIP';d:ApplyEquipmentLayout()
            assert(entities['Picker/Window/EquipmentDetail/Optimize'].Enable==true, 'Maker shows optimization')
            assert(engrave.anchoredPosition.x==156, 'Maker keeps Engrave beside Optimize')
            makerVisible=false
            d:ApplyEquipmentLayout()
            assert(entities['Picker/Window/EquipmentDetail/Optimize'].Enable==false, 'live hides optimization')
            assert(engrave.anchoredPosition.x==292 and engrave.anchoredPosition.y==-292, 'live centres Engrave under the card')
        ''')

    def test_live_refuses_optimization_confirmation(self):
        self.lua.execute('''
            d.Mode='EQUIP';d.Stage='PICKER';d.SelectedIndex=1
            makerVisible=false
            d:ConfirmOptimization()
            assert(entities['Picker/Window/EquipmentDetail/Optimize']==nil, 'live must stop before reading the optimize button')
            makerVisible=true
            d:ConfirmOptimization()
            assert(entities['Picker/Window/EquipmentDetail/Optimize']~=nil, 'Maker reaches the existing button guard')
        ''')


class EquipmentPickerSelection(unittest.TestCase):
    """(2026-10-17) Picking a card only swaps its frame; refreshing cells re-applied icons and flashed old ones."""

    def test_select_swaps_frames_without_refreshing_cells(self):
        h = create_harness()
        h.load_class('WarehouseItemDialogLogic', {'ApplyCellSelection'})
        h.lua.execute('''
            function isvalid(v) return v ~= nil end
            frames={}
            _ExpeditionMaintenancePresenterLogic={ApplyEquipmentSelectionState=function(_,e,sel) frames[e.name]=sel end,
                ApplyEquipmentGridEntity=function() error('selection must not re-render the card') end}
            d=_WarehouseItemDialogLogic
            d.Mode='EQUIP'
            d.Rows={{itemId='a'},{itemId='b'},{itemId='c'}}
            local function cell(name,index) return {entity={name=name,Enable=true},index=index} end
            d.CellConnections={x=cell('A',1),y=cell('B',2),z=cell('C',3)}
            d:ApplyCellSelection(1,3)
        ''')
        g = h.lua.globals()
        self.assertFalse(g.frames['A'])
        self.assertTrue(g.frames['C'])
        self.assertIsNone(g.frames['B'], 'unrelated cards stay untouched')
        self.assertTrue(g.d.Rows[3].selected)
        self.assertFalse(g.d.Rows[1].selected)

    def test_select_no_longer_refreshes_grid_indices(self):
        source = (ROOT / 'RootDesk/MyDesk/Expedition/UI/WarehouseItemDialogLogic.mlua').read_text(encoding='utf-8-sig')
        select = source[source.index('method void Select('):source.index('method void ApplyEquipmentLayout(')]
        self.assertNotIn('RefreshIndex', select)
        self.assertIn('self:ApplyCellSelection(old, index)', select)


RING_RUID = 'bed90e4deda541af9e8d5c6c61dcbe8b'
RING_TILES = (
    'ScreenRoot/ItemDialogs/Picker/Window/EquipmentGrid/Template/MotionContent',
    'ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1/MotionContent',
    'ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1/MotionContent',
)


def read_ui(script):
    # Structured UI is inspected through its builder, never raw JSON.
    result = subprocess.run(['node', '-e', "const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');"
                             "const b=UIBuilder.read('ui/ExpeditionMaintenanceUI.ui');" + script],
                            cwd=ROOT, check=True, capture_output=True, text=True)
    return json.loads(result.stdout.strip().splitlines()[-1])


class SelectionRingAboveGradeStripe(unittest.TestCase):
    """(2026-10-17) The grade stripe is a child of the card, so it covered the bottom of the card's own gold
    border. A border-only copy of the selected frame now draws above the stripe and below the badges."""

    def test_tile_templates_carry_a_hidden_ring_between_stripe_and_badges(self):
        data = read_ui('''
const R='/ui/ExpeditionMaintenanceUI/';const out={};
for(const c of %s){
  const kids=b.listEntities().filter(e=>e.path.startsWith(R+c+'/')&&e.path.split('/').length===(R+c).split('/').length+1)
    .map(e=>({name:e.path.split('/').pop(),order:b.find(e.path).jsonString.displayOrder}));
  const ring=c+'/SelectionRing';
  out[c]={kids,enable:b.find(ring).jsonString.enable,t:b.getComponent(ring,'MOD.Core.UITransformComponent'),
    parent:b.getComponent(c,'MOD.Core.UITransformComponent').RectSize,
    s:b.getComponent(ring,'MOD.Core.SpriteGUIRendererComponent'),
    frame:b.getComponent(c,'MOD.Core.SpriteGUIRendererComponent').Type};
}
console.log(JSON.stringify(out));''' % json.dumps(list(RING_TILES)))
        for path, tile in data.items():
            order = {kid['name']: kid['order'] for kid in tile['kids']}
            self.assertEqual(len(set(order.values())), len(order), path + ' sibling orders must be unique')
            self.assertLess(order['GradeFrame'], order['SelectionRing'], path + ' ring must draw above the stripe')
            for badge in ('LevelBadge', 'EquippedBadge', 'OptimizationBadge', 'Quantity'):
                if badge in order:
                    self.assertLess(order['SelectionRing'], order[badge], path + ' badges stay above the ring')
            self.assertFalse(tile['enable'], 'the ring only shows on the selected card')
            self.assertEqual(tile['s']['ImageRUID']['DataId'], RING_RUID)
            self.assertFalse(tile['s']['RaycastTarget'], 'the ring must not steal card clicks')
            self.assertEqual(tile['s']['Color'], {'r': 1, 'g': 1, 'b': 1, 'a': 1})
            # Full-card stretch with the frame's own image type, so it lands on the frame border exactly.
            self.assertEqual((tile['t']['AnchorsMin'], tile['t']['AnchorsMax']), ({'x': 0, 'y': 0}, {'x': 1, 'y': 1}))
            self.assertEqual((tile['t']['OffsetMin'], tile['t']['OffsetMax']), ({'x': 0, 'y': 0}, {'x': 0, 'y': 0}))
            # Maker resolves a stretched axis to parentRuntime + (RectSize - parentSerializedRectSize): the first
            # ring shipped with RectSize 0x0 and collapsed to nothing at runtime (2026-10-17).
            self.assertEqual(tile['t']['RectSize'], tile['parent'], path + ' stretch ring must carry the card size')
            self.assertEqual(tile['s']['Type'], 0)

    def test_stripe_lifts_the_ring_before_the_badges(self):
        h = create_harness()
        h.load_class('ItemGradePresentationLogic', {'ApplyStripe', 'ApplyStripeTrimmed', 'GetGradeFrame', 'FrameColorHex'})
        h.lua.execute('''
            function isvalid(v) return v ~= nil end
            function Vector2(x,y) return {x=x,y=y} end
            Color=setmetatable({FromHexCode=function() return {r=1,g=0,b=0,a=1} end},
                {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            lifted={}
            _UILogic={SetSiblingIndex=function(_,t) lifted[#lifted+1]=t.name end}
            local content={Name='MotionContent',UITransformComponent={RectSize=Vector2(112,112)}}
            local function child(name, extra)
                local e={Name=name,Parent=content,UITransformComponent={name=name,RectSize=Vector2(0,0),anchoredPosition=Vector2(0,0)}}
                for k,v in pairs(extra or {}) do e[k]=v end
                return e
            end
            local kids={GradeFrame=child('GradeFrame',{PixelGUIRendererComponent={Width=0,Height=0,
                GetPixel=function() return nil end,ResetWithColors=function() end}}),
                SelectionRing=child('SelectionRing'),LevelBadge=child('LevelBadge'),EquippedBadge=child('EquippedBadge')}
            function content:GetChildByName(name) return kids[name] end
            _ItemGradePresentationLogic._T={}
            _ItemGradePresentationLogic:ApplyStripe(content,'EPIC')
        ''')
        self.assertEqual(list(h.lua.globals().lifted.values()), ['GradeFrame', 'SelectionRing', 'LevelBadge', 'EquippedBadge'])

    def test_side_trim_narrows_only_the_trimmed_strip(self):
        # (2026-10-17) The warehouse trims 1 and the equipment picker 2 UI px per side; other grids keep size - 4.
        h = create_harness()
        h.load_class('ItemGradePresentationLogic', {'ApplyStripe', 'ApplyStripeTrimmed', 'GetGradeFrame', 'FrameColorHex'})
        h.lua.execute('''
            function isvalid(v) return v ~= nil end
            function Vector2(x,y) return {x=x,y=y} end
            Color=setmetatable({FromHexCode=function() return {r=1,g=0,b=0,a=1} end},
                {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            _UILogic={SetSiblingIndex=function() end}
            function stripeWidth(cardWidth, trim)
                local content={Name='MotionContent',UITransformComponent={RectSize=Vector2(cardWidth,cardWidth)}}
                local frame={Name='GradeFrame',Parent=content,UITransformComponent={RectSize=Vector2(0,0),anchoredPosition=Vector2(0,0)},
                    PixelGUIRendererComponent={Width=0,Height=0,GetPixel=function() return nil end,ResetWithColors=function() end}}
                function content:GetChildByName(name) return name=='GradeFrame' and frame or nil end
                _ItemGradePresentationLogic._T={}
                if trim == nil then _ItemGradePresentationLogic:ApplyStripe(content,'EPIC')
                else _ItemGradePresentationLogic:ApplyStripeTrimmed(content,'EPIC',trim) end
                return frame.UITransformComponent.RectSize.x
            end
        ''')
        width = h.lua.globals().stripeWidth
        self.assertEqual(width(112, None), 108)
        self.assertEqual(width(112, 1), 106)
        self.assertEqual(width(144, 2), 136)

    def test_each_screen_passes_its_own_trim_rule(self):
        root = ROOT
        rules = {row['ruleId']: row for row in csv.DictReader(
            (root / 'RootDesk/MyDesk/Data/Catalogs/UIPresentationRuleData.csv').open(encoding='utf-8-sig'))}
        self.assertEqual(rules['WAREHOUSE_ITEM_STRIPE_SIDE_TRIM']['value'], '2')
        self.assertEqual(rules['EQUIPMENT_PICKER_STRIPE_SIDE_TRIM']['value'], '3')
        catalog = (root / 'RootDesk/MyDesk/Shared/Presentation/Catalog/UIPresentationRuleCatalogLogic.mlua').read_text(encoding='utf-8')
        for rule in ('WAREHOUSE_ITEM_STRIPE_SIDE_TRIM', 'EQUIPMENT_PICKER_STRIPE_SIDE_TRIM'):
            self.assertIn('"' + rule + '"', catalog, rule + ' must be a required rule or the catalog rejects the row')
        picker = (root / 'RootDesk/MyDesk/Expedition/UI/WarehouseItemDialogLogic.mlua').read_text(encoding='utf-8')
        grid = (root / 'RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenanceGridPresenterLogic.mlua').read_text(encoding='utf-8')
        presenter = (root / 'RootDesk/MyDesk/Expedition/Presentation/ExpeditionMaintenancePresenterLogic.mlua').read_text(encoding='utf-8')
        self.assertIn('GetNumber("EQUIPMENT_PICKER_STRIPE_SIDE_TRIM")', picker)
        self.assertIn('GetNumber("WAREHOUSE_ITEM_STRIPE_SIDE_TRIM")', grid)
        self.assertIn('GetNumber("WAREHOUSE_ITEM_STRIPE_SIDE_TRIM")', presenter, 'warehouse growth tiles')

    def test_selection_toggles_the_ring_with_the_frame(self):
        h = create_harness()
        h.load_class('ItemGradePresentationLogic', {'ApplySelectionRing'})
        h.load_class('ExpeditionMaintenancePresenterLogic', {'ApplyEquipmentSelectionState', 'ApplyGrowthSelectionState'})
        h.lua.execute('''
            function isvalid(v) return v ~= nil end
            function DataRef(v) return v end
            _PresentationAssetCatalogLogic={GetRuid=function(_,k) return k end}
            function tile()
                local ring={Enable=false}
                local content={SpriteGUIRendererComponent={},GetChildByName=function(_,n) return n=='SelectionRing' and ring or nil end}
                local root={SpriteGUIRendererComponent={},GetChildByName=function(_,n) return n=='MotionContent' and content or nil end}
                return root, content, ring
            end
            p=_ExpeditionMaintenancePresenterLogic
            eq, eqContent, eqRing = tile()
            p:ApplyEquipmentSelectionState(eq, true)
            eqOn = eqRing.Enable; eqFrame = eqContent.SpriteGUIRendererComponent.ImageRUID
            p:ApplyEquipmentSelectionState(eq, false)
            eqOff = eqRing.Enable
            gr, grContent, grRing = tile()
            p:ApplyGrowthSelectionState(gr, true)
            grOn = grRing.Enable
            p:ApplyGrowthSelectionState(gr, false)
            grOff = grRing.Enable
        ''')
        g = h.lua.globals()
        self.assertEqual(g.eqFrame, 'UI.BLUE_SOFT_CARD.SELECTED', 'the yellow card fill still swaps')
        self.assertTrue(g.eqOn)
        self.assertFalse(g.eqOff)
        self.assertTrue(g.grOn)
        self.assertFalse(g.grOff)


class EquipmentPickerDetailLayout(unittest.TestCase):
    """(2026-10-17) The detail card starts level with the grid, and the X is the member-detail X on its corner."""

    def test_detail_card_top_matches_the_grid_top(self):
        data = read_ui('''
const W='ScreenRoot/ItemDialogs/Picker/Window/';
console.log(JSON.stringify({card:b.getComponent(W+'EquipmentDetail/Card','MOD.Core.UITransformComponent'),
  grid:b.getComponent(W+'EquipmentGrid','MOD.Core.UITransformComponent')}));''')
        card, grid = data['card'], data['grid']
        card_top = card['anchoredPosition']['y'] + card['RectSize']['y'] / 2
        # The 144px tiles overflow their 128px cells past the 6px padding, so their drawn edge starts at the
        # grid rect's top. The panel skin draws its border about 6px inside its rect (both measured in Maker),
        # so the card rect sits 6px higher for the two drawn edges to meet.
        grid_top = grid['anchoredPosition']['y'] + grid['RectSize']['y'] / 2
        self.assertEqual(card_top, grid_top + 6)
        self.assertEqual(card['OffsetMax']['y'], card_top, 'offsets must follow the new rect')
        self.assertEqual(card['anchoredPosition']['y'] - card['RectSize']['y'] / 2, -356, 'the card bottom stays put')

    def test_close_copies_the_member_detail_x(self):
        data = read_ui('''
const s=(p,c)=>b.getComponent(p,'MOD.Core.'+c);
const M='ScreenRoot/Window/MemberChrome/Header/Close',P='ScreenRoot/ItemDialogs/Picker/Window/Close';
console.log(JSON.stringify({m:[s(M,'SpriteGUIRendererComponent'),s(M,'TextGUIRendererComponent').Enable,s(M+'/ThemeIcon','SpriteGUIRendererComponent'),s(M+'/ThemeIcon','UITransformComponent').RectSize],
  p:[s(P,'SpriteGUIRendererComponent'),s(P,'TextGUIRendererComponent').Enable,s(P+'/ThemeIcon','SpriteGUIRendererComponent'),s(P+'/ThemeIcon','UITransformComponent').RectSize]}));''')
        self.assertEqual(data['p'], data['m'])
        self.assertFalse(data['p'][1], 'the small text X stays hidden behind the icon')

    def test_close_sits_on_the_card_corner(self):
        source = (ROOT / 'RootDesk/MyDesk/Expedition/UI/WarehouseItemDialogLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIn('Picker/Window/Close").UITransformComponent.anchoredPosition=equip and Vector2(528,296)', source)
        self.assertIn('Picker/Window/Status").UITransformComponent.anchoredPosition=equip and Vector2(292,220)', source)


if __name__ == '__main__':
    unittest.main()
