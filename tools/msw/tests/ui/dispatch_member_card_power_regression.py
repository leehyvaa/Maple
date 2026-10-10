"""탐험하기 member cards show combat power; league entry and maintenance cards keep potential stars (2026-10-11).

Runs the authored ExpeditionDispatchRosterPresenterLogic, CharacterAbilityStarPresenterLogic and the maintenance
gallery card renderer (MaintenanceDetailLayoutLogic.RenderCard) in Lua 5.4 over stub entities, and checks that
both dispatch call sites use the dispatch-only card method. Maker rendering is outside this fixture.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

STUB_WORLD = r'''
ImageType = {Simple = 0, Filled = 3}
FillMethodType = {Horizontal = 0}
PreserveSpriteType = {None = 0}
function DataRef(id) return {DataId = id} end
Color = setmetatable({white = {r = 1, g = 1, b = 1, a = 1},
    FromHexCode = function(hex) return {hex = hex} end},
    {__call = function(_, r, g, b, a) return {r = r, g = g, b = b, a = a} end})
_PresentationAssetCatalogLogic = {GetRuid = function(_, key) return 'ruid:' .. key end}
_PresentationCopyCatalogLogic = {Text = function(_, key)
    if key == 'ui.dispatch.roster.member_power' then return '전투력' end
    return key end, FormatLegacy = function(_, text) return text end}
_ExpeditionPresentationRuleCatalogLogic = {GetColor = function() return {r = 1, g = 1, b = 1, a = 1} end}
-- Every child exists; components are plain tables so renderers can write to them.
function stubEntity(name)
    local entity = {name = name, Enable = true, children = {}, SpriteGUIRendererComponent = {},
        TextGUIRendererComponent = {}, ButtonComponent = {}, CanvasGroupComponent = {GroupAlpha = 1}}
    function entity:GetChildByName(child)
        if self.children[child] == nil then self.children[child] = stubEntity(child) end
        return self.children[child]
    end
    return entity
end
function starsShown(root)
    if not root.Enable then return false end
    for index = 1, 5 do
        if not root:GetChildByName('Star' .. index).Enable then return false end
    end
    return true
end
CHARACTER = {characterId = 'C1', ability = 47, potential = 81, power = 1234.6, level = 7}
'''


class DispatchMemberCardPowerRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.lua.execute(STUB_WORLD)
        self.h.load_class('CharacterAbilityStarPresenterLogic')
        self.h.load_class('ExpeditionDispatchRosterPresenterLogic', {'ApplyRosterCard', 'ApplyDispatchRosterCard'})

    def test_dispatch_card_shows_power_and_hides_stars(self):
        self.lua.execute('''
            local card = stubEntity('Cell')
            local entry = {character = CHARACTER, name = '대원', level = 7, lock = '', selected = false, state = ''}
            _ExpeditionDispatchRosterPresenterLogic:ApplyDispatchRosterCard(entry, card,
                card:GetChildByName('NameLevelText'), card:GetChildByName('StateBadge'), nil)
            local power = card:GetChildByName('PowerText')
            assert(power.Enable and power.TextGUIRendererComponent.Text == '전투력 1234', power.TextGUIRendererComponent.Text)
            assert(not card:GetChildByName('AbilityRating').Enable, 'dispatch card still shows potential stars')
            entry.selected = true
            _ExpeditionDispatchRosterPresenterLogic:ApplyDispatchRosterCard(entry, card, nil, nil, nil)
            assert(power.TextGUIRendererComponent.FontColor ~= Color.white, 'selected card keeps the dark selected text')
            -- A recycled empty cell clears the value instead of keeping the previous member's power.
            _ExpeditionDispatchRosterPresenterLogic:ApplyDispatchRosterCard(nil, card, nil, nil, nil)
            assert(not power.Enable and not card:GetChildByName('AbilityRating').Enable)
        ''')

    def test_shared_card_for_league_entry_keeps_potential_stars(self):
        self.lua.execute('''
            local card = stubEntity('LeagueCell')
            local entry = {character = CHARACTER, name = '대원', level = 7, lock = '', selected = false, state = ''}
            _ExpeditionDispatchRosterPresenterLogic:ApplyRosterCard(entry, card, nil, nil, nil)
            assert(starsShown(card:GetChildByName('AbilityRating')), 'league entry lost its stars')
            assert(card.children.PowerText == nil, 'shared card touched the dispatch power label')
        ''')

    def test_maintenance_gallery_card_keeps_potential_stars(self):
        self.h.load_class('MaintenanceDetailLayoutLogic', {'RenderCard'})
        self.lua.execute('''
            _UIMotionLogic = {IsPlaying = function() return false end}
            local layout = _MaintenanceDetailLayoutLogic
            layout._T.memberGeneration = 3
            local content = stubEntity('Content')
            local card = {Id = 'card-1'}
            layout.CellBindings = {['card-1'] = {generation = 3, index = 1, content = content}}
            layout.Members = {CHARACTER}
            layout.SetCardSelection = function() end
            layout.PrepareCardPortrait = function() end
            layout.GetContext = function() return {GetSelectedCharacterId = function() return '' end,
                CharacterDisplayName = function() return '대원' end,
                GetSnapshot = function() return {lifecycle = {jobs = {}, instructors = {}}} end} end
            layout:RenderCard(1, card)
            assert(starsShown(content:GetChildByName('AbilityRating')), 'maintenance card lost its potential stars')
            assert(content.children.PowerText == nil, 'maintenance card shows the dispatch power label')
        ''')

    def test_both_dispatch_call_sites_use_the_dispatch_card(self):
        sites = {
            'RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua': 1,
            'RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchRosterViewSupportLogic.mlua': 1,
        }
        for relative, expected in sites.items():
            text = (ROOT / relative).read_text(encoding='utf-8-sig')
            self.assertEqual(len(re.findall(r'_ExpeditionDispatchRosterPresenterLogic:ApplyDispatchRosterCard\(', text)),
                             expected, relative)
            self.assertNotRegex(text, r'_ExpeditionDispatchRosterPresenterLogic:ApplyRosterCard\(', relative)
        league = (ROOT / 'RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua').read_text(encoding='utf-8-sig')
        self.assertNotIn('ApplyDispatchRosterCard', league)


if __name__ == '__main__':
    unittest.main()
