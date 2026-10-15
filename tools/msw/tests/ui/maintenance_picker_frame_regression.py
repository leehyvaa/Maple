"""Maintenance picker chrome must stay attached to its window (2026-10-15).

1. The instructor picker's window skin (PanelFrame) was a stretch child with a 0x0 rect; Maker resolved it to
   nothing, so the title, card and buttons floated over the dim with no panel behind them.
2. The equipment picker shrinks its window to 1200 wide, but the 1440-wide title bar stayed, sticking out past
   both sides of the window.
Local UIBuilder/Lua regression only; Maker rendering is verified separately.
"""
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
        self.h.load_class('WarehouseItemDialogLogic', {'ApplyEquipmentLayout'})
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


if __name__ == '__main__':
    unittest.main()
