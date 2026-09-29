import re
import unittest
from pathlib import Path

from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.good_player_model import (
    INDIVIDUAL_MONSTER_MANA, MINING_MANA, _expected_mining_mana, _expected_mining_xp,
    _expected_target_mana_resources, _individual_monster_mana_per_kill, _mining_plan)
from tools.msw.balance.scenario_schema import _validate_ev_profile, _validate_ev_root

ROOT = Path(__file__).resolve().parents[4]
POLICY_LUA = ROOT / "RootDesk/MyDesk/Exploration/Policy/ManaStoneGradeUpDropPolicyLogic.mlua"
SUMMARY_LUA = ROOT / "RootDesk/MyDesk/Exploration/Domain/ManualRewardSummaryDomainLogic.mlua"


class FakeSnapshot:
    def __init__(self, *, bundle_chance_bp=0, individual=True):
        rules = {"MANUAL_BP_FULL": 10000, "MANUAL_MONSTER_REPEAT_REWARD_BP": 5000,
                 "MANUAL_MIN_REWARD_UNITS": 1, "MANUAL_ITEM_REWARD_UNITS_PER_ELIGIBLE_NODE": 10,
                 "MANUAL_ITEM_BATTLE_LOW_MANA_WEIGHT_BP": 7000, "MANUAL_ITEM_BATTLE_MID_MANA_WEIGHT_BP": 2500,
                 "MANUAL_ITEM_BATTLE_HIGH_MANA_WEIGHT_BP": 500, "MANA_STONE_GRADE_UP_DROP_CHANCE_BP": 400}
        if individual:
            rules["MANUAL_ITEM_BATTLE_MANA_DROP_CHANCE_BP"] = bundle_chance_bp
        self.tables = {
            "ExplorationNumericRuleData": [{"ruleId": key, "value": str(value)} for key, value in rules.items()],
            "ExplorationGradeRuleData": [
                {"gradeId": "LOWER", "stage1RewardBp": "10000", "stage2RewardBp": "4000", "stage3RewardBp": "1500"},
                {"gradeId": "MIDDLE", "stage1RewardBp": "10000", "stage2RewardBp": "4000", "stage3RewardBp": "1500"},
                {"gradeId": "UPPER", "stage1RewardBp": "10000", "stage2RewardBp": "4500", "stage3RewardBp": "2000"},
                {"gradeId": "HIGHEST", "stage1RewardBp": "10000", "stage2RewardBp": "5000", "stage3RewardBp": "2500"}],
            "SettlementProgressionGradeData": [
                {"grade": "LOW", "miningExpMin": "30", "miningExpMax": "50", "miningExpMaxBonusBp": "2000"}],
            "DungeonMonsterPoolData": [], "MonsterFullData": [],
        }

    def rows(self, table):
        return self.tables[table]


LOW = {"dungeon_id": "DUN_LOW_FOREST", "grade": "LOWER", "grade_order": 1}


def _lua_block(text, start, end):
    return text[text.index(start):text.index(end, text.index(start))]


class ManaIncomeModelTests(unittest.TestCase):
    def test_python_tables_mirror_lua_constants(self):
        # Chances in authored order: elite grades 1..4 then normal grades 1..4; mining grades 1..4.
        policy = POLICY_LUA.read_text(encoding="utf-8")
        lua_chances = [int(v) for v in re.findall(r"math\.floor\((\d+) \* bpRatio\)", policy)]
        py_chances = [chance for role in ("ELITE", "NORMAL") for order in (1, 2, 3, 4)
                      for _, _, chance in INDIVIDUAL_MONSTER_MANA[(role, order)] if chance]
        self.assertEqual(lua_chances, py_chances)
        mining = _lua_block(SUMMARY_LUA.read_text(encoding="utf-8"), 'if siteKind == "ORE" and dungeonGradeOrder',
                            "return { resources = resources")
        lua_mining = [int(v) for v in re.findall(r"math\.floor\((\d+) \* effRatio\)", mining)]
        py_mining = [chance for order in (1, 2, 3, 4) for _, _, chance in MINING_MANA[order] if chance]
        self.assertEqual(lua_mining, py_mining)
        # Guaranteed quantities: "local lowQty/midQty = N" rolls a +1 on top (guaranteed and chance);
        # a literal grant is fixed only when the entry has no chance (else it is the rolled "+1"/"quantity = 1").
        self.assertEqual([int(v) for v in re.findall(r"local (?:low|mid)Qty = (\d+)", policy)],
                         [g for order in (1, 2, 3, 4) for _, g, c in INDIVIDUAL_MONSTER_MANA[("ELITE", order)]
                          if g and c])
        self.assertEqual([int(v) for v in re.findall(r"quantity = (\d+) }\)\n", policy)
                          if v != "1"],
                         [g for order in (1, 2, 3, 4) for _, g, c in INDIVIDUAL_MONSTER_MANA[("ELITE", order)]
                          if g and not c])
        self.assertEqual([int(v) for v in re.findall(r"local (?:low|mid)Qty = (\d+)", mining)],
                         [g for order in (1, 2, 3, 4) for _, g, c in MINING_MANA[order] if g and c])
        self.assertEqual([int(v) for v in re.findall(r"or 0\) \+ (\d+)\n", mining)],
                         [g if not c else 1 for order in (1, 2, 3, 4) for _, g, c in MINING_MANA[order]
                          if not (g and c)])

    def test_elite_and_normal_expectations_scale_with_reward_bp(self):
        full = _individual_monster_mana_per_kill(1, "ELITE", 10000, 10000)
        self.assertAlmostEqual(full["low_mana_stone"], 1.5)
        self.assertAlmostEqual(full["mid_mana_stone"], 0.08)
        repeat = _individual_monster_mana_per_kill(1, "ELITE", 5000, 10000)
        self.assertAlmostEqual(repeat["low_mana_stone"], 1.25)  # guaranteed 1 + 25%
        self.assertAlmostEqual(repeat["mid_mana_stone"], 0.04)
        boss = _individual_monster_mana_per_kill(3, "BOSS", 10000, 10000)  # non-elite table
        self.assertAlmostEqual(boss["mid_mana_stone"], 0.25)
        self.assertEqual(_individual_monster_mana_per_kill(1, "ELITE", 0, 10000), {})

    def test_mining_expectation_uses_stage_reward_for_chances_only(self):
        stage1 = _expected_mining_mana(FakeSnapshot(), 1, {1: 1.0})
        self.assertAlmostEqual(stage1["low_mana_stone"], 3.5)
        self.assertAlmostEqual(stage1["mid_mana_stone"], 0.05)
        stage3 = _expected_mining_mana(FakeSnapshot(), 1, {3: 1.0})
        self.assertAlmostEqual(stage3["low_mana_stone"], 3 + 0.075)  # guaranteed 3 survive depletion
        top = _expected_mining_mana(FakeSnapshot(), 4, {1: 1.0})
        self.assertAlmostEqual(top["high_mana_stone"], 1.1)
        self.assertAlmostEqual(top["mid_mana_stone"], 1.0)

    def test_bundle_gate_and_sources(self):
        plan = {"activities_per_run": 2.0, "stage_share": {1: 1.0}, "score_fraction": 1.0, "seconds_per_activity": 0}
        parts = {}
        total = _expected_target_mana_resources(
            FakeSnapshot(bundle_chance_bp=0), LOW, observed_full_reward_battles=3, observed_repeat_battles=1,
            observed_reward_eligible_kills=4, observed_role_kills={"NORMAL": 2, "ELITE": 2},
            observed_repeat_kills=0, mining=plan, by_source=parts)
        self.assertEqual(parts["battle_bundle"], {})
        self.assertAlmostEqual(parts["monster"]["low_mana_stone"], 2 * 0.25 + 2 * 1.5)
        self.assertAlmostEqual(parts["mining"]["low_mana_stone"], 7.0)
        self.assertAlmostEqual(total["low_mana_stone"], 10.5)
        half = {}
        _expected_target_mana_resources(
            FakeSnapshot(bundle_chance_bp=5000), LOW, observed_full_reward_battles=2, observed_repeat_battles=0,
            observed_reward_eligible_kills=0, observed_role_kills={}, by_source=half)
        self.assertAlmostEqual(sum(half["battle_bundle"].values()), 0.5 * 2 * 10)

    def test_legacy_snapshot_keeps_bundle_on_every_battle(self):
        parts = {}
        _expected_target_mana_resources(
            FakeSnapshot(individual=False), LOW, observed_full_reward_battles=2, observed_repeat_battles=0,
            observed_reward_eligible_kills=5, observed_role_kills={"NORMAL": 1},
            mining={"activities_per_run": 3.0, "stage_share": {1: 1.0}}, by_source=parts)
        self.assertAlmostEqual(sum(parts["battle_bundle"].values()), 20)
        self.assertEqual(parts["mining"], {})  # no mining mana before the 2026-09-29 economy

    def test_mining_plan_schema_and_profile_override(self):
        ev = {"evidence": "test", "mining": {"activities_per_run": 1.4, "stage_share": {"1": 0.7, "2": 0.3},
                         "score_fraction": 0.8, "seconds_per_activity": 12, "evidence": "TREASURE batch"}}
        _validate_ev_root(ev)
        plan = _mining_plan(ev, {"mining_activities_per_run": 3})
        self.assertEqual(plan["activities_per_run"], 3.0)
        self.assertEqual(plan["stage_share"], {1: 0.7, 2: 0.3})
        self.assertIsNone(_mining_plan({}, {}))
        with self.assertRaises(InputError):
            _validate_ev_root({"evidence": "t", "mining": {"activities_per_run": 1, "stage_share": {"1": 0.5},
                                                           "evidence": "x"}})
        with self.assertRaises(InputError):
            _validate_ev_root({"evidence": "t", "mining": {"activities_per_run": 1}})
        _validate_ev_profile({"daily_meso": 5000, "mining_activities_per_run": 0}, "p")
        with self.assertRaises(InputError):
            _validate_ev_profile({"daily_meso": -1}, "p")

    def test_mining_xp_score_bonus(self):
        self.assertAlmostEqual(_expected_mining_xp(FakeSnapshot(), LOW, 1.0), 40 * 1.2)
        self.assertAlmostEqual(_expected_mining_xp(FakeSnapshot(), LOW, 0.0), 40)


if __name__ == "__main__":
    unittest.main()
