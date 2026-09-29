"""Execute authored ManaStoneGradeUpDropPolicyLogic.RollForDefeatedMonster with mocked catalogs."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class ManaStoneDrops(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManaStoneGradeUpDropPolicyLogic')
        # Monster definitions come from DungeonContentRepositoryLoaderLogic: monsterKind, no role field.
        self.h.lua.execute('''
            testRoll = 9999
            _ResourceEconomyCatalogLogic = {GetSettlementNumber=function() return 10000 end}
            _DungeonCatalogLogic = {GetDungeon=function(self, id) return {gradeOrder=testGradeOrder} end}
            _DungeonContentRepositoryLogic = {GetMonsterDefinition=function(self, id)
                return {monsterId=id, monsterKind=(id == "elite" and "ELITE" or "NORMAL")} end}
            _SettlementRewardPolicyLogic = {StableRewardRoll=function() return testRoll end}
            function drops(id, rewardBp, encounterKind)
                local result = _ManaStoneGradeUpDropPolicyLogic:RollForDefeatedMonster(
                    {dungeonId="D"}, {}, "battle", 1, id, rewardBp or 10000, encounterKind or "MONSTER")
                local totals = {}
                for _, item in ipairs(result ~= nil and result.items or {}) do
                    totals[item.resourceId] = (totals[item.resourceId] or 0) + item.quantity
                end
                return totals
            end
        ''')

    def drops(self, grade_order, monster_id, roll, reward_bp=10000, encounter='MONSTER'):
        self.h.lua.globals().testGradeOrder = grade_order
        self.h.lua.globals().testRoll = roll
        return dict(self.h.lua.eval(f'drops("{monster_id}", {reward_bp}, "{encounter}")').items())

    def test_elite_uses_guaranteed_table(self):
        # Every chance fails (roll 9999): elites still keep their guaranteed stones.
        self.assertEqual(self.drops(1, 'elite', 9999), {'low_mana_stone': 1})
        self.assertEqual(self.drops(2, 'elite', 9999), {'low_mana_stone': 3})
        self.assertEqual(self.drops(3, 'elite', 9999), {'mid_mana_stone': 1})
        self.assertEqual(self.drops(4, 'elite', 9999), {'mid_mana_stone': 3})
        self.assertEqual(self.drops(1, 'normal', 9999), {})

    def test_elite_node_makes_normal_kind_species_elite(self):
        # Low..upper elite pools hold NORMAL-kind species (the same species is a normal elsewhere).
        self.assertEqual(self.drops(1, 'normal', 9999, encounter='ELITE'), {'low_mana_stone': 1})
        self.assertEqual(self.drops(3, 'normal', 9999, encounter='ELITE'), {'mid_mana_stone': 1})
        self.assertEqual(self.drops(1, 'normal', 9999, encounter='MONSTER'), {})

    def test_every_chance_passes_at_roll_zero(self):
        self.assertEqual(self.drops(1, 'elite', 0), {'low_mana_stone': 2, 'mid_mana_stone': 1})
        self.assertEqual(self.drops(1, 'normal', 0), {'low_mana_stone': 1, 'mid_mana_stone': 1})
        # A repeat battle halves the chances: 2500 x 0.5 = 1250 > roll 1249, 50 x 0.5 = 25 <= roll.
        self.assertEqual(self.drops(1, 'normal', 1249, 5000), {'low_mana_stone': 1})


if __name__ == '__main__':
    unittest.main()
