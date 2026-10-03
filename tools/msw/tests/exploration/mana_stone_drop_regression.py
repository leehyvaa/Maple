"""Execute authored ManaStoneGradeUpDropPolicyLogic.RollForDefeatedMonster with the real
SettlementRuleData.MONSTER_MANA_DROP_BY_TIER table and mocked catalogs."""
import csv
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, ROOT

CATALOGS = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def mana_tiers():
    with (CATALOGS / 'SettlementRuleData.csv').open(encoding='utf-8-sig', newline='') as stream:
        row = next(r for r in csv.DictReader(stream) if r['ruleId'] == 'MONSTER_MANA_DROP_BY_TIER')
    return row['jsonValue']


class ManaStoneDrops(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ManaStoneGradeUpDropPolicyLogic')
        self.h.lua.globals().tiersJson = mana_tiers()
        # Monster ids encode their source grade: "g2" is a mid-grade species.
        self.h.lua.execute('''
            testRoll = 9999
            local tiers = _HttpService:JSONDecode(tiersJson)
            _ResourceEconomyCatalogLogic = {
                GetSettlementNumber=function() return 10000 end,
                GetSettlementJson=function(self, id) return id == "MONSTER_MANA_DROP_BY_TIER" and tiers or nil end}
            _DungeonCatalogLogic = {GetDungeon=function(self, id) return {gradeOrder=testGradeOrder} end}
            _DungeonContentRepositoryLogic = {GetMonsterDefinition=function(self, id)
                return {monsterId=id, sourceGradeOrder=tonumber(string.sub(id, 2))} end}
            _SettlementRewardPolicyLogic = {StableRewardRoll=function() return testRoll end}
            function drops(id, rewardBp, encounterKind)
                local result = _ManaStoneGradeUpDropPolicyLogic:RollForDefeatedMonster(
                    {dungeonId="D"}, {}, "battle", 1, id, rewardBp, encounterKind)
                local totals = {}
                for _, item in ipairs(result ~= nil and result.items or {}) do
                    totals[item.resourceId] = (totals[item.resourceId] or 0) + item.quantity
                end
                return totals
            end
        ''')

    def drops(self, dungeon_grade, monster_id, roll, reward_bp=10000, encounter='MONSTER'):
        self.h.lua.globals().testGradeOrder = dungeon_grade
        self.h.lua.globals().testRoll = roll
        return dict(self.h.lua.eval(f'drops("{monster_id}", {reward_bp}, "{encounter}")').items())

    def tier(self, source, dungeon, encounter):
        return self.h.lua.eval(
            f'_ManaStoneGradeUpDropPolicyLogic:ResolveMonsterManaTier({source}, {dungeon}, "{encounter}")')

    def test_tier_is_monster_grade_with_elite_node_one_above_dungeon(self):
        self.assertEqual(self.tier(1, 1, 'MONSTER'), 1)
        self.assertEqual(self.tier(2, 1, 'ELITE'), 2)   # low elite node = mid monster
        self.assertEqual(self.tier(2, 2, 'MONSTER'), 2)  # the same species on a mid normal node
        self.assertEqual(self.tier(4, 4, 'ELITE'), 5)   # top elite node has no higher species
        self.assertEqual(self.tier(1, 1, 'BOSS'), 1)

    def test_same_species_same_table_on_low_elite_and_mid_normal_nodes(self):
        for roll in (0, 999, 3999, 9999):
            self.assertEqual(self.drops(1, 'g2', roll, encounter='ELITE'), self.drops(2, 'g2', roll))

    def test_every_chance_passes_at_roll_zero(self):
        self.assertEqual(self.drops(1, 'g1', 0), {'low_mana_stone': 1, 'mid_mana_stone': 1})
        self.assertEqual(self.drops(4, 'g4', 0, encounter='ELITE'), {'mid_mana_stone': 1, 'high_mana_stone': 1})
        self.assertEqual(self.drops(1, 'g1', 9999), {})
        self.assertEqual(self.drops(4, 'g4', 9999, encounter='ELITE'), {'mid_mana_stone': 1})  # guaranteed

    def test_repeat_battle_scales_chance_only(self):
        # 2500 x 0.5 = 1250 > roll 1249, 50 x 0.5 = 25 <= roll.
        self.assertEqual(self.drops(1, 'g1', 1249, 5000), {'low_mana_stone': 1})
        self.assertEqual(self.drops(4, 'g4', 9999, 5000, encounter='ELITE'), {'mid_mana_stone': 1})

    def test_record_uses_resolved_elite_tier_once(self):
        self.h.load_class('ExplorationDefeatedMonsterRewardDomainLogic')
        self.h.lua.globals().testGradeOrder = 1
        self.h.lua.globals().testRoll = 800
        self.h.lua.execute('''
            _DungeonExperienceLogic = {RecordMonsterBattle=function() return 0 end}
            _DimensionalInvasionDomainLogic = {IsInvadingMonster=function() return false end}
            _ExplorationRuleCatalogLogic = {GetInteger=function() return 10000 end}
            local battle = {winner="PARTY", defeatedMonsterIds={"g1"}}
            local run = {dungeonId="D"}
            local elite = {recoveredResources={schemaVersion=2}}
            local pending = {battleKey="elite-battle", encounterKind="MONSTER",
                resolvedEncounterKind="ELITE", eventEliteDropBonusBp=0}
            _ExplorationDefeatedMonsterRewardDomainLogic:Record(elite, battle, pending, run)
            _ExplorationDefeatedMonsterRewardDomainLogic:Record(elite, battle, pending, run)
            eliteTotals = elite.recoveredResources
            local normal = {recoveredResources={schemaVersion=2}}
            pending = {battleKey="normal-battle", encounterKind="MONSTER",
                resolvedEncounterKind="NORMAL"}
            _ExplorationDefeatedMonsterRewardDomainLogic:Record(normal, battle, pending, run)
            normalTotals = normal.recoveredResources
        ''')
        self.assertEqual(self.h.lua.eval('eliteTotals.low_mana_stone'), 1)
        self.assertEqual(self.h.lua.eval('eliteTotals.mid_mana_stone'), 1)
        self.assertEqual(self.h.lua.eval('normalTotals.low_mana_stone'), 1)
        self.assertIsNone(self.h.lua.eval('normalTotals.mid_mana_stone'))

    def test_table_rises_with_tier(self):
        rates = json.loads(mana_tiers())
        meso = {'low_mana_stone': 100, 'mid_mana_stone': 1000, 'high_mana_stone': 10000}
        value = [sum((r['quantity'] + r['chanceBp'] / 10000) * meso[r['resourceId']] for r in rates[str(t)])
                 for t in range(1, len(rates) + 1)]
        self.assertEqual(value, sorted(value))


if __name__ == '__main__':
    unittest.main()
