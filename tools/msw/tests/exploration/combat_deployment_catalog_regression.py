"""Public deployment cells preserve server placement and legacy replay fallback coordinates."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class CombatDeploymentCatalogRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("PlacementCombatGridLogic")
        self.h.load_class("SharedBossCombatPolicyLogic")

    def test_enemy_starts_one_column_right_and_party_boss_slots_are_preserved(self):
        self.h.lua.execute('''
            local grid, boss = _PlacementCombatGridLogic, _SharedBossCombatPolicyLogic
            for i, cell in ipairs({19,27,35,11,43}) do assert(grid:DefaultCell("PARTY",i)==cell) end
            for i, cell in ipairs({23,31,39,15,47}) do assert(grid:DefaultCell("MONSTER",i)==cell) end
            assert(grid:DefaultCell("PARTY",6)==0 and boss:BossAnchorCell()==21)
            for slot, cells in ipairs({{20,19,11},{22,23,14},{29,37,36}}) do
                for member, cell in ipairs(cells) do assert(boss:SlotAnchorCell(slot,member)==cell) end
            end
            assert(boss:SlotAnchorCell(99,99)==20)
        ''')

    def test_consumers_use_cached_catalog_without_private_weapon_table(self):
        self.h.lua.execute('''
            local catalog = _CombatSpatialCatalogLogic
            local deployment = catalog:GetDeploymentRules()
            deployment.PARTY[1] = 18
            _DataService = {GetTable=function() error("unexpected reload") end}
            assert(_PlacementCombatGridLogic:DefaultCell("PARTY",1)==18)
            assert(_SharedBossCombatPolicyLogic:BossAnchorCell()==21)
        ''')

    def test_missing_out_of_range_duplicate_and_wrong_half_are_rejected(self):
        self.h.lua.execute('''
            local c = _CombatSpatialCatalogLogic
            local source = _DataService:GetTable("CombatSpatialRuleData")
            local rules = c:LoadSpatialRules(source)
            assert(c:BuildDeploymentRules(rules) ~= nil)
            for _, value in ipairs({0,57,27,22}) do
                rules.PARTY_DEFAULT_CELL_1 = value
                assert(c:BuildDeploymentRules(rules)==nil)
            end
            rules.PARTY_DEFAULT_CELL_1 = nil
            assert(c:BuildDeploymentRules(rules)==nil)
            rules.PARTY_DEFAULT_CELL_1 = 19
            rules.SHARED_BOSS_SLOT1_CELL1 = rules.SHARED_BOSS_ANCHOR_CELL
            assert(c:BuildDeploymentRules(rules)==nil)
        ''')

    def test_every_cell_coordinate_and_authoritative_quantization_are_identical(self):
        self.h.lua.execute("""
            local grid = _PlacementCombatGridLogic
            for cell = 1, 56 do
                local row, column = math.floor((cell-1)/8), (cell-1)%8
                local x = -516.2 + column*137.75 + (row%2)*68.15
                local y = 250.125 - row*83.375
                local actual = grid:Cell(cell)
                assert(actual.x == x and actual.y == y)
                assert(math.floor(actual.x*10) == math.floor(x*10))
            end
            local c = _CombatSpatialCatalogLogic
            local rules = c:LoadSpatialRules(_DataService:GetTable("CombatSpatialRuleData"))
            rules.GRID_COLUMN_STEP_MILLIPX = nil
            assert(c:BuildDeploymentRules(rules)==nil)
        """)

    def test_missing_public_dataset_returns_no_deployment(self):
        self.h.lua.execute('''
            _CombatSpatialCatalogLogic.DeploymentRules=nil
            _DataService={GetTable=function() return nil end}
            assert(_CombatSpatialCatalogLogic:GetDeploymentRules()==nil)
        ''')


if __name__ == "__main__":
    unittest.main()
