"""League entry reward-table and preset projections: read-only views from the live reward catalogs.

The lineup screen and its LeagueRewardTablePresenterLogic card were removed with the 2026-10-23 duel revamp;
GetEntryOptions still ships these projections. Runs the authored LeagueRewardChestDomainLogic.BuildOddsView,
LeagueSeasonRewardDomainLogic.BuildTableView and LeagueProjectionSupportLogic.BuildRewardTableView/BuildDispatchPresetView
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
        for name in ('MasterDataValueLogic', 'LeagueRewardChestDomainLogic', 'LeagueSeasonRewardDomainLogic'):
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


if __name__ == '__main__':
    unittest.main(verbosity=2)
