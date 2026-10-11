"""탐험하기 and league lineup member cards show combat power; maintenance cards keep potential stars (2026-10-11).

Runs the authored ExpeditionDispatchRosterPresenterLogic, CharacterAbilityStarPresenterLogic and the maintenance
gallery card renderer (MaintenanceDetailLayoutLogic.RenderCard) in Lua 5.4 over stub entities, and checks that the
dispatch member step and the league lineup paint their cards only through the shared
MemberSelectionPanelPresenterLogic. Maker rendering is outside this fixture.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

STUB_WORLD = r'''
ImageType = {Simple = 0, Sliced = 1, Filled = 3}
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
            -- The 232x222 card 9-slices the 459x156 button art; Simple squashed the side bevel (2026-10-11).
            assert(card.SpriteGUIRendererComponent.Type == ImageType.Sliced, 'dispatch card art is stretched as Simple')
            -- The member card uses its own HQ-button surface, not the shared roster/button parts.
            assert(card.SpriteGUIRendererComponent.ImageRUID.DataId == 'ruid:UI.DISPATCH_MEMBER_CARD.AVAILABLE')
            entry.selected = true
            _ExpeditionDispatchRosterPresenterLogic:ApplyDispatchRosterCard(entry, card, nil, nil, nil)
            assert(power.TextGUIRendererComponent.FontColor ~= Color.white, 'selected card keeps the dark selected text')
            assert(card.SpriteGUIRendererComponent.Type == ImageType.Sliced, 'selected rebind returned to Simple')
            assert(card.SpriteGUIRendererComponent.ImageRUID.DataId == 'ruid:UI.DISPATCH_MEMBER_CARD.SELECTED')
            -- A recycled empty cell clears the value instead of keeping the previous member's power.
            _ExpeditionDispatchRosterPresenterLogic:ApplyDispatchRosterCard(nil, card, nil, nil, nil)
            assert(not power.Enable and not card:GetChildByName('AbilityRating').Enable)
        ''')

    def test_shared_card_body_keeps_potential_stars(self):
        # The plain roster body (ApplyRosterCard) still draws stars; only the member-grid wrapper swaps them for power.
        self.lua.execute('''
            local card = stubEntity('RosterCell')
            local entry = {character = CHARACTER, name = '대원', level = 7, lock = '', selected = false, state = ''}
            _ExpeditionDispatchRosterPresenterLogic:ApplyRosterCard(entry, card, nil, nil, nil)
            assert(starsShown(card:GetChildByName('AbilityRating')), 'shared card body lost its stars')
            assert(card.SpriteGUIRendererComponent.ImageRUID.DataId == 'ruid:UI.DISPATCH_ROSTER_CARD.AVAILABLE',
                'shared card body must keep the shared roster card parts')
            assert(card.children.PowerText == nil, 'shared card body touched the power label')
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

    def test_member_grids_paint_cards_only_through_the_shared_panel(self):
        # 2026-10-11: the league lineup reuses the dispatch member grid, so both screens go through one presenter.
        shared = (ROOT / 'RootDesk/MyDesk/Expedition/Presentation/MemberSelectionPanelPresenterLogic.mlua').read_text(
            encoding='utf-8-sig')
        self.assertEqual(len(re.findall(r'_ExpeditionDispatchRosterPresenterLogic:ApplyDispatchRosterCard\(', shared)), 2)
        sites = {
            'RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua': r'_MemberSelectionPanelPresenterLogic:RefreshMemberCard\(',
            'RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchRosterViewSupportLogic.mlua': r'_MemberSelectionPanelPresenterLogic:ApplyMemberCell\(',
            'RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua': r'_MemberSelectionPanelPresenterLogic:ApplyMemberCell\(',
        }
        for relative, pattern in sites.items():
            text = (ROOT / relative).read_text(encoding='utf-8-sig')
            self.assertRegex(text, pattern, relative)
            self.assertNotIn('ApplyDispatchRosterCard', text, relative)
            self.assertNotRegex(text, r'_ExpeditionDispatchRosterPresenterLogic:ApplyRosterCard\(', relative)
        league = (ROOT / 'RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIn('_MemberSelectionPanelPresenterLogic:RefreshMemberCard(', league)

if __name__ == '__main__':
    unittest.main()
