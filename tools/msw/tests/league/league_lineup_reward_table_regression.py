"""League lineup 리그보상 card (2026-10-11): read-only projection from the live reward catalogs and its card fill.

Runs the authored LeagueRewardChestDomainLogic.BuildOddsView, LeagueSeasonRewardDomainLogic.BuildTableView,
LeagueProjectionSupportLogic.BuildRewardTableView/BuildDispatchPresetView and LeagueRewardTablePresenterLogic.Render
over the shipped LeagueRewardChestData / LeagueSeasonRewardData / LeagueRuleData CSVs. Nothing is rolled, granted
or stored. Maker rendering and hover timing are outside this fixture.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization

CATALOGS = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def read_rows(name):
    with (CATALOGS / (name + '.csv')).open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


class LeagueLineupRewardTable(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ('MasterDataValueLogic', 'LeagueRewardChestDomainLogic', 'LeagueSeasonRewardDomainLogic',
                     'LeagueRewardTablePresenterLogic'):
            self.h.load_class(name)
        self.h.load_class('LeagueProjectionSupportLogic', {'BuildRewardTableView', 'BuildDispatchPresetView'})
        install_native_localization(self.h)
        catalogs = {name: read_rows(name) for name in ('LeagueRewardChestData', 'LeagueSeasonRewardData', 'LeagueRuleData')}
        self.lua.globals().catalog_json = json.dumps(catalogs)
        self.lua.execute(r'''
            local function decode(text)
                local value = _HttpService ~= nil and _HttpService.JSONDecode and _HttpService:JSONDecode(text) or nil
                return value
            end
            catalogs = decode(catalog_json)
            _GameDataRepositoryLogic = {GetTable=function(_, name)
                local rows = catalogs[name]
                return {GetRowCount=function() return #rows end, GetCell=function(_, index, key) return rows[index][key] end}
            end}
            _DataSetManifestCatalogLogic = {HasDeclaredRows=function() return true end}
            _LeagueCatalogLogic = {EnsureLoaded=function() return true end,
                GetRuleInteger=function(_, key)
                    for _, row in ipairs(catalogs.LeagueRuleData) do
                        if row.ruleKey == key then return tonumber(row.value) end
                    end
                    error('missing league rule ' .. key)
                end,
                GetTier=function(_, id) return {tierId=id} end,
                GetTiers=function() return {{tierId='BRONZE',tierOrder=1},{tierId='SILVER',tierOrder=2},
                    {tierId='GOLD',tierOrder=3},{tierId='PLATINUM',tierOrder=4},{tierId='DIAMOND',tierOrder=5}} end}
            _ResourceLedgerCatalogLogic = {GetStore=function(_, id)
                if id == 'gold' then return 'GOLD' end
                if string.find(id, 'engraving_') then return 'STACKABLE' end
                return 'WALLET'
            end}
            _GrowthItemCatalogLogic = {GetSnapshot=function() return {} end,
                Resolve=function(_, _, id) return {iconRuid='icon:' .. id, titleKey='title.' .. id, sortOrder=1} end}
        ''')

    def test_projection_reads_enabled_catalog_rows_without_rolling(self):
        chest = read_rows('LeagueRewardChestData')
        enabled = [row for row in chest if row['enabled'] == 'true']
        total = sum(int(row['weight']) for row in enabled)
        self.lua.globals().expected_total = total
        self.lua.globals().expected_rows = len(enabled)
        self.lua.execute(r'''
            _UtilLogic = {RandomDouble=function() error('the disclosure must not roll a chest') end}
            local view = _LeagueProjectionSupportLogic:BuildRewardTableView()
            assert(view.match.available and view.match.totalWeight == expected_total and #view.match.rows == expected_rows)
            assert(view.match.slotCount == 3, tostring(view.match.slotCount))
            for _, row in ipairs(view.match.rows) do
                assert(row.rewardId ~= 'TOKEN_300', 'a disabled chest row is disclosed')
                assert(row.iconRuid ~= '' and row.labelKey ~= '' and row.weight > 0 and row.amount > 0)
            end
            assert(view.season.available and #view.season.tiers == 5)
            local gold = view.season.tiers[3]
            assert(gold.tierId == 'GOLD' and #gold.bands == 5 and gold.bands[1].minRank == 1 and gold.bands[1].maxRank == 1)
            assert(#gold.bands[1].items == 4, 'GOLD 1st place also pays one epic awakening stone')
            for _, band in ipairs(view.season.tiers[1].bands) do assert(#band.items >= 1) end
        ''')

    def test_presets_projection_is_a_read_only_copy(self):
        self.lua.execute(r'''
            local stored = {dispatchPresets={['PRESET:1']={memberIds={'C1','C2','C3'},version=7,lastActionId='a'}}}
            local view = _LeagueProjectionSupportLogic:BuildDispatchPresetView(stored)
            assert(view['PRESET:1'].version == 7 and view['PRESET:1'].memberIds[3] == 'C3')
            assert(view['PRESET:1'].lastActionId == nil, 'receipt ids stay server-side')
            view['PRESET:1'].memberIds[1] = 'X'
            assert(stored.dispatchPresets['PRESET:1'].memberIds[1] == 'C1', 'projection aliases the stored preset')
            assert(next(_LeagueProjectionSupportLogic:BuildDispatchPresetView({})) == nil)
            assert(next(_LeagueProjectionSupportLogic:BuildDispatchPresetView(nil)) == nil)
        ''')

    def test_card_shows_catalog_odds_icons_and_current_tier(self):
        self.lua.execute(r'''
            isvalid = function(v) return type(v) == 'table' end
            DataRef = function(id) return {DataId=id} end
            -- Fixed authored slots only: GetChildByName never invents a child.
            function slot(name, children)
                local e = {Name=name, Enable=true, children=children or {}, TextGUIRendererComponent={Text=''},
                    SpriteGUIRendererComponent={}}
                function e:GetChildByName(child) return self.children[child] end
                e.Children={ToTable=function()local all={} for _,child in pairs(e.children) do table.insert(all,child) end return all end}
                return e
            end
            local card = slot('RewardPopup', {Header=slot('Header', {Title=slot('Title')}),
                MatchTitle=slot('MatchTitle'), SeasonTitle=slot('SeasonTitle')})
            for index = 1, 10 do
                card.children['MatchSlot' .. index] = slot('MatchSlot' .. index, {
                    Frame=slot('Frame', {Icon=slot('Icon')}), Amount=slot('Amount'),
                    Chance=slot('Chance', {Text=slot('Text')})})
            end
            for tier = 1, 5 do
                local row = slot('Tier' .. tier, {Name=slot('Name'), Current=slot('Current')})
                local badges = slot('TierBadge')
                for _,id in ipairs({'BRONZE','SILVER','GOLD','PLATINUM','DIAMOND'}) do badges.children[id]=slot(id) end
                row.children.TierBadge=badges
                for band = 1, 5 do
                    local cell = slot('Band' .. band, {Rank=slot('Rank')})
                    for item = 1, 4 do cell.children['Item' .. item] = slot('Item' .. item, {Icon=slot('Icon'), Amount=slot('Amount')}) end
                    row.children['Band' .. band] = cell
                end
                card.children['Tier' .. tier] = row
            end
            local presenter = _LeagueRewardTablePresenterLogic
            presenter.Table = _LeagueProjectionSupportLogic:BuildRewardTableView()
            presenter.CurrentTierId = 'GOLD'
            presenter:Render(card)
            local rows = presenter.Table.match.rows
            local first = card.children.MatchSlot1
            assert(first.Enable and first.children.Frame.children.Icon.SpriteGUIRendererComponent.ImageRUID.DataId == rows[1].iconRuid)
            local expected = presenter:FormatPercent(rows[1].weight, presenter.Table.match.totalWeight)
            assert(first.children.Chance.children.Text.TextGUIRendererComponent.Text == expected, expected)
            assert(card.children['MatchSlot' .. (#rows + 1)].Enable == false, 'unused chest cells stay hidden')
            assert(card.children.MatchTitle.TextGUIRendererComponent.Text:find('3', 1, true))
            assert(card.children.Tier3.children.Current.Enable and not card.children.Tier1.children.Current.Enable)
            for index,tier in ipairs(presenter.Table.season.tiers) do
                for _,badge in ipairs(card.children['Tier' .. index].children.TierBadge.Children:ToTable()) do
                    assert(badge.Enable == (badge.Name == tier.tierId), 'badge must match the projected tier')
                end
            end
            -- Rows may be rebound in another order: a previously visible icon must turn off.
            presenter:RenderTierRow(card.children.Tier1,presenter.Table.season.tiers[5])
            assert(card.children.Tier1.children.TierBadge.children.DIAMOND.Enable)
            assert(not card.children.Tier1.children.TierBadge.children.BRONZE.Enable)
            local goldFirst = card.children.Tier3.children.Band1
            assert(goldFirst.children.Rank.TextGUIRendererComponent.Text == '1위', goldFirst.children.Rank.TextGUIRendererComponent.Text)
            assert(card.children.Tier1.children.Band2.children.Rank.TextGUIRendererComponent.Text == '2~3위')
            assert(goldFirst.children.Item4.Enable and goldFirst.children.Item1.children.Amount.TextGUIRendererComponent.Text:sub(1, 1) == 'x')
            assert(goldFirst.children.Item4.children.Icon.Enable, 'fourth reward must be visible')
            assert(presenter:FormatPercent(2400, 10000) == '24%' and presenter:FormatPercent(1, 3) == '33.33%')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
