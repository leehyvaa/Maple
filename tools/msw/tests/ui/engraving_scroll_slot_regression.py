"""Engraving option change shows the one chaos scroll it spends, and the member-detail roster header stays current.

1. (2026-10-17) Chaos is the only engraving scroll, so the option-change view has no "+" scroll picker: opening it
   selects engraving_scroll_chaos, hides ScrollSlotButton and shows the scroll icon with "x1" even when none is owned.
2. (2026-10-17) A member detail opened without a gallery pass first (history back from appearance) kept the roster
   header at "0 / 0" beneath the dim; the detail render now refreshes that count too.
Local Lua regression only; Maker rendering is verified separately.
"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

ENGRAVING = ROOT / 'RootDesk/MyDesk/Engraving/UI/MagicEngravingUILogic.mlua'
DETAIL = ROOT / 'RootDesk/MyDesk/Expedition/UI/MaintenanceDetailLayoutLogic.mlua'


class EngravingScrollSlot(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('MagicEngravingUILogic', {'OpenOptionChange', 'RefreshActionPanel'})
        self.lua.execute('''
            function isvalid(v) return v ~= nil end
            function DataRef(v) return {ruid=v} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            local function node() return {Entity={Enable=true}, Enable=true, Text=""} end
            owned = 0
            _PresentationCopyCatalogLogic = {Text=function(_, key) return key end}
            _MagicEngravingPresenterLogic = {
                FormatSocketLine=function() return {title="empty", occupied=false} end,
                FormatTierRateTable=function() return "" end,
                FormatOptionPoolText=function() return "" end,
                FormatScrollInfo=function(_, id) return {desc="desc:"..id, icon="icon:"..id} end}
            _PaidRandomConsumablePolicyLogic = {Available=function() return owned end}
            _RandomConsumablePresentationLogic = {
                CanExplainRestriction=function() return false end,
                CountsText=function(_, _, id) return "owned:"..id..":"..tostring(owned) end}
            e = _MagicEngravingUILogic
            e.Snapshot = {skillRules={}}
            e.SelectedSocketIndex = 1
            e.SelectedScrollItemId = ""
            for _, name in ipairs({"ActionPanel","CurrentSocketSummaryText","RateTableText","PoolText","ExecuteChangeButton",
                "ActionHeaderTitle","OptionChangeGroup","RefineGroup","ScrollSlotButton","SelectedScrollName",
                "SelectedScrollDesc","SelectedScrollOwnedText","SelectedScrollIcon"}) do e[name] = node() end
            e.SelectedScrollIcon.Entity.Enable = false
            e.Refresh = function(self) self:RefreshActionPanel({slot="weapon", engravingSockets={}}) end
        ''')

    def test_change_view_spends_one_chaos_scroll_without_a_picker(self):
        self.lua.execute('e:OpenOptionChange()')
        e = self.lua.globals().e
        self.assertEqual(e.SelectedScrollItemId, 'engraving_scroll_chaos')
        self.assertFalse(e.ScrollSlotButton.Entity.Enable, 'the "+" scroll picker slot is gone')
        self.assertTrue(e.SelectedScrollIcon.Entity.Enable, 'the chaos icon takes its place')
        self.assertEqual(e.SelectedScrollIcon.ImageRUID.ruid, 'icon:engraving_scroll_chaos')
        self.assertEqual(e.SelectedScrollName.Text, 'ui.random.consume_one')
        self.assertEqual(e.SelectedScrollOwnedText.Text, 'owned:engraving_scroll_chaos:0', 'shown even with none owned')
        self.assertFalse(e.ExecuteChangeButton.Enable, 'no scroll and no restriction notice keeps the action off')

    def test_reopening_after_another_selection_still_uses_chaos(self):
        self.lua.execute('e.SelectedScrollItemId = "engraving_scroll_legacy"; owned = 2; e:OpenOptionChange()')
        e = self.lua.globals().e
        self.assertEqual(e.SelectedScrollItemId, 'engraving_scroll_chaos')
        self.assertTrue(e.ExecuteChangeButton.Enable)

    def test_scroll_slot_no_longer_opens_the_scroll_picker(self):
        source = ENGRAVING.read_text(encoding='utf-8-sig')
        self.assertIsNone(re.search(r'ScrollSlotButton[^\n]*ConnectEvent', source))
        self.assertIsNone(re.search(r'scrollSlot\s*=\s*[^\n]*OpenScrollPicker', source))


class EngravingWindowChrome(unittest.TestCase):
    """(2026-10-17) The Meso balance is an icon plus the amount; background panels never tint on click."""

    def test_meso_icon_and_untinted_panels(self):
        result = subprocess.run(['node', '-e', r'''
const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b=UIBuilder.read('ui/MagicEngravingUI'+String.fromCharCode(46)+'ui');
const out={};
for(const p of ['ScreenRoot/Window','ScreenRoot/ScrollPickerPopup/Window','ScreenRoot/ChaosChoicePopup/Window'])
  out[p]=b.getComponent(p,'MOD.Core.ButtonComponent').Transition;
const icon=b.getComponent('ScreenRoot/Window/MesoIcon','MOD.Core.SpriteGUIRendererComponent');
const gold=b.getComponent('ScreenRoot/Window/ActionPanel/RefineGroup/GoldIcon','MOD.Core.SpriteGUIRendererComponent');
out.icon=icon.ImageRUID.DataId===gold.ImageRUID.DataId && icon.RaycastTarget===false;
console.log(JSON.stringify(out));
'''], cwd=ROOT, check=True, capture_output=True, text=True)
        data = json.loads(result.stdout.strip().splitlines()[-1])
        for path in ('ScreenRoot/Window', 'ScreenRoot/ScrollPickerPopup/Window', 'ScreenRoot/ChaosChoicePopup/Window'):
            self.assertEqual(data[path], 0, path + ' must not colour-tint on click')
        self.assertTrue(data['icon'])
        source = ENGRAVING.read_text(encoding='utf-8-sig')
        self.assertIn('self.MesoBalanceText.Text = tostring(currentGold)', source)


class MemberDetailRosterCount(unittest.TestCase):
    def test_detail_render_refreshes_the_roster_header_beneath_the_dim(self):
        source = DETAIL.read_text(encoding='utf-8-sig')
        detail_branch = re.search(r'if self\.Mode == "DETAIL" and _UIScreenStateLogic\.CurrentScreen == "MEMBER_DETAIL" then(.*?)\n\t\tend', source, re.S)
        self.assertIsNotNone(detail_branch)
        body = detail_branch.group(1)
        self.assertIn('self:RenderGalleryCount(', body)
        self.assertLess(body.index('self:RenderGalleryCount('), body.index('return'))

    def test_count_reads_roster_size_and_capacity(self):
        h = create_harness()
        h.load_class('MaintenanceDetailLayoutLogic', {'RenderGalleryCount'})
        h.lua.execute('''
            label = {TextGUIRendererComponent={Text="0 / 0"}}
            _PresentationCopyCatalogLogic = {Text=function(_, key) return key end,
                FormatLegacy=function(_, _, args) return args[1].." / "..args[2] end}
            _CharacterDetailUILogic = {Snapshot={rosterCapacity=15}}
            d = _MaintenanceDetailLayoutLogic
            d.Control = function() return label end
            d:RenderGalleryCount({GetCharacterIds=function() return {"a","b","c","d"} end})
        ''')
        self.assertEqual(h.lua.globals().label.TextGUIRendererComponent.Text, '4 / 15')


if __name__ == '__main__':
    unittest.main()
