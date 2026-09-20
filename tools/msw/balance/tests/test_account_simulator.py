from __future__ import annotations

import copy
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.msw.balance.account_simulator import _EnergyOpportunityTracker, _state_diff_events, simulate
from tools.msw.balance.player_policies import plan_maintenance, promotion_requirements


class FakeSnapshot:
    root = Path("C:/fixed-snapshot")

    TABLES = {
        "PlayerResourceRuleData": [
            {"ruleId": "ENERGY_MAX", "numberValue": "100"},
            {"ruleId": "ENERGY_RECHARGE_INTERVAL_MS", "numberValue": "360000"},
            {"ruleId": "ENERGY_COST_PER_EXPEDITION", "numberValue": "10"},
        ],
        "LevelGrowthData": [{"level": str(level), "requiredExp": "0" if level == 10 else "100"}
                            for level in range(1, 11)],
        "PromotionProgressionData": [{"promotion": str(promotion), "enabled": "true"}
                                     for promotion in range(5)],
        "LifecycleJobData": [
            {"ruleId": "PROMOTE_0", "jobKind": "PROMOTE", "promotion": "0", "durationMs": "0",
             "goldCost": "5000", **{f"cost{i}Id": "" for i in range(1, 6)},
             **{f"cost{i}Amount": "" for i in range(1, 6)}},
            {"ruleId": "PROMOTE_1", "jobKind": "PROMOTE", "promotion": "1", "durationMs": "86400000",
             "goldCost": "20000",
             "cost1Id": "MAT_FOREST_ESSENCE", "cost1Amount": "10",
             "cost2Id": "MAT_RUINS_ESSENCE", "cost2Amount": "10",
             "cost3Id": "MAT_SNOW_ESSENCE", "cost3Amount": "10",
             "cost4Id": "MAT_LAVA_ESSENCE", "cost4Amount": "10",
             "cost5Id": "MAT_UNDERWATER_ESSENCE", "cost5Amount": "10"},
        ],
    }

    def rows(self, name):
        return copy.deepcopy(self.TABLES[name])

    def value(self, table, row_key, key_value, column):
        matches = [row for row in self.TABLES[table] if row[row_key] == str(key_value)]
        if len(matches) != 1:
            raise ValueError("not unique")
        return matches[0][column]


class FakeRuntimeAdapter:
    """A tiny source-state adapter; simulator must never recreate these mutations."""

    def __init__(self, root, scenario):
        self.scenario = scenario

    def create_account(self, seed, profile):
        chars = [{"characterId": f"C{i}", "level": 1, "promotion": 0, "exp": 0,
                  "overflowExp": 0, "pendingLevelUps": {"count": 0, "offersById": {}}}
                 for i in range(1, 4)]
        return {"profile": profile, "state": {
            "profileApplication": "FAKE_TEST",
            "resources": {"energy": {"current": 100, "max": 100, "nextRechargeAtUtcMs": 0},
                          "gold": 0,
                          "wallet": {"dimension_crystal": int(profile.get("initial_crystals", 0))},
                          "convenience": {"monthlyPass": {
                              "expiresAtUtcMs": 2_592_000_000 if profile.get("monthly_pass") else 0}},
                          "expeditionProgression": {"level": 1, "xp": 0}},
            "characters": {"characters": chars},
            "inventory": {"stackables": {}},
            "league": {"ticket": {"balance": 0}, "season": {"tierId": "BRONZE"}},
        }, "day": -1, "runs": 0}

    def export_state(self, handle):
        result = copy.deepcopy(handle["state"])
        result["wallet"] = copy.deepcopy(result["resources"]["wallet"])
        return result

    def capabilities(self):
        return {"actions": {"supported": ["LOGIN"], "unsupported": []}}

    def call_action(self, handle, kind, params, now_ms):
        state = handle["state"]
        if kind == "LOGIN":
            day = now_ms // 86_400_000
            # Source behavior: refill-to-5, not +5; active fake monthly pass grants one login-day crystal bundle.
            if day != handle["day"]:
                handle["day"] = day
                state["league"]["ticket"]["balance"] = min(10, max(state["league"]["ticket"]["balance"], 5))
                if handle["profile"].get("monthly_pass"):
                    state["resources"]["wallet"]["dimension_crystal"] += 2
            return {"ok": True, "code": "OK", "supported": True}
        if kind == "ENERGY_EXCHANGE":
            return {"ok": False, "code": "UNSUPPORTED", "supported": False}
        return {"ok": False, "code": "UNSUPPORTED", "supported": False}

    def execute_expedition(self, handle, dungeon_id, policy, now_ms):
        state = handle["state"]
        energy = state["resources"]["energy"]
        if energy["current"] < 10:
            return {"ok": False, "code": "ENERGY_EMPTY", "supported": True, "elapsed_ms": 0,
                    "source": "fake:measured"}
        energy["current"] -= 10
        handle["runs"] += 1
        # One expPerCharacter grant goes once to each of the three participants.
        for character in state["characters"]["characters"]:
            character["exp"] += 10
        state["resources"]["gold"] += 7
        return {"ok": True, "code": "OK", "supported": True, "status": "COMPLETE",
                "elapsed_ms": 1234, "source": "fake:measured", "outcome": {"winner": "PARTY"}}


def base_scenario(**profile_overrides):
    profile = {"id": "free", "login_windows": [{"start_minute": 60, "duration_minutes": 20}],
               "monthly_pass": False, "initial_crystals": 0, "energy_exchanges_per_day": 0,
               "policy": "BALANCED", "target_dungeon_id": "D-LOW"}
    profile.update(profile_overrides)
    return {"schema_version": 1, "horizon_days": 1, "seed": 17, "count": 1,
            "profiles": [profile], "targets": [{"id": "run4", "kind": "RUN_COUNT", "value": 4},
            {"id": "run99", "kind": "RUN_COUNT", "value": 99}],
            "timing": {"assumed_run_minutes": 5, "active_fraction": 1.0,
                       "evidence": "test timing assumption"}}


class AccountSimulatorTests(unittest.TestCase):
    def _simulate(self, scenario):
        module = types.ModuleType("tools.msw.balance.runtime_adapter")
        module.RuntimeAdapter = FakeRuntimeAdapter
        with patch.dict(sys.modules, {"tools.msw.balance.runtime_adapter": module}):
            return simulate(FakeSnapshot(), scenario)

    def test_adapter_is_single_authority_for_xp_rewards_and_currency(self):
        result = self._simulate(base_scenario())
        account = result["accounts"][0]
        self.assertEqual(account["metrics"]["completed_runs"], 4)
        self.assertEqual(account["final_state"]["resources"]["gold"], 28)
        # The classic error would make each participant receive 10 * 3 per run.  Source state says 10 each.
        self.assertEqual([row["exp"] for row in account["final_state"]["characters"]["characters"]], [40, 40, 40])
        exp_deltas = [event["delta"] for event in account["events"]
                      if event["kind"] == "STATE_DELTA" and event["resource_id"].endswith(".exp")]
        self.assertEqual(exp_deltas, [10] * 12)
        gold_delta = sum(event["delta"] for event in account["events"]
                         if event["resource_id"] == "resources.gold")
        self.assertEqual(gold_delta, 28)
        self.assertEqual(account["metrics"]["dungeon_clears"], {"D-LOW": 4})

    def test_virtual_time_milestone_null_and_runtime_elapsed_are_separate(self):
        result = self._simulate(base_scenario())
        account = result["accounts"][0]
        self.assertEqual(account["milestones"]["run4"], 60 * 60_000 + 20 * 60_000)
        self.assertIsNone(account["milestones"]["run99"])
        self.assertEqual(account["milestone_status"], {"run4": "REACHED", "run99": "CENSORED"})
        self.assertTrue(account["coverage"])
        self.assertEqual(account["daily"][0]["assumed_active_ms"], 20 * 60_000)
        self.assertEqual(account["daily"][0]["runtime_elapsed_ms"], 4 * 1234)
        self.assertFalse(account["timing"]["runtime_elapsed_is_user_time"])

    def test_cap_loss_monthly_login_and_league_refill_are_observed_without_double_grant(self):
        scenario = base_scenario(monthly_pass=True, initial_crystals=3)
        scenario["profiles"][0]["login_windows"] = [{"start_minute": 60, "duration_minutes": 1}]
        scenario["timing"]["assumed_run_minutes"] = 5
        result = self._simulate(scenario)
        account = result["accounts"][0]
        self.assertEqual(account["final_state"]["resources"]["wallet"]["dimension_crystal"], 5)
        self.assertEqual(account["final_state"]["league"]["ticket"]["balance"], 5)
        # At full energy from t=0 to login at minute 60, ten six-minute opportunities were capped.
        self.assertEqual(account["daily"][0]["energy_cap_loss"], 240)
        # Remaining day stays capped because no run fits the one-minute active window: 24h / 6m = 240 total.
        losses = [event for event in account["events"] if event["kind"] == "ENERGY_CAP_LOSS"]
        self.assertTrue(all(event["delta"] == 0 for event in losses))
        self.assertEqual(sum(event["details"]["lost_units"] for event in losses), 240)

    def test_energy_exchange_budget_is_intent_only_when_runtime_rejects_it(self):
        result = self._simulate(base_scenario(energy_exchanges_per_day=3))
        account = result["accounts"][0]
        exchange = [event for event in account["events"]
                    if event["kind"] == "ACTION" and event["reason"] == "UNSUPPORTED"]
        self.assertEqual(len(exchange), 1)
        self.assertIn("Energy exchange intent is unsupported", " ".join(result["warnings"]))
        self.assertEqual(account["final_state"]["resources"]["wallet"]["dimension_crystal"], 0)

    def test_profiles_share_replica_seed_and_active_fraction_does_not_remove_run_slots(self):
        scenario = base_scenario()
        scenario["count"] = 2
        scenario["profiles"].append({**copy.deepcopy(scenario["profiles"][0]), "id": "paid"})
        scenario["timing"]["active_fraction"] = 0.25
        result = self._simulate(scenario)
        self.assertEqual([(row["profile_id"], row["replica"], row["seed"]) for row in result["accounts"]],
                         [("free", 0, 17), ("free", 1, 18), ("paid", 0, 17), ("paid", 1, 18)])
        for account in result["accounts"]:
            self.assertEqual(account["metrics"]["completed_runs"], 4)
            self.assertEqual(account["daily"][0]["simulated_run_time_ms"], 20 * 60_000)
            self.assertEqual(account["daily"][0]["assumed_active_ms"], 5 * 60_000)

    def test_diff_uses_stable_character_ids_counts_new_balances_and_hides_metadata(self):
        before = {"resources": {"gold": 0, "wallet": {}, "appliedOps": {}},
                  "inventory": {"stackables": {}, "dataVersion": 1},
                  "characters": {"characters": [
                      {"characterId": "C1", "exp": 1}, {"characterId": "C2", "exp": 2}]}}
        after = {"resources": {"gold": 7, "wallet": {"dimension_crystal": 2},
                               "appliedOps": {"opaque-op": True}},
                 "inventory": {"stackables": {"MAT_FOREST_ESSENCE": 5}, "dataVersion": 2},
                 "characters": {"characters": [
                     {"characterId": "C2", "exp": 2}, {"characterId": "C1", "exp": 4}]}}
        events = _state_diff_events(before, after, 10, "TEST")
        by_path = {event["resource_id"]: event for event in events}
        self.assertEqual(by_path["resources.gold"]["delta"], 7)
        self.assertEqual(by_path["resources.wallet.dimension_crystal"]["delta"], 2)
        self.assertEqual(by_path["inventory.stackables.MAT_FOREST_ESSENCE"]["delta"], 5)
        self.assertEqual(by_path["characters.characters.C1.exp"]["delta"], 3)
        self.assertFalse(any("appliedOps" in event["resource_id"] or "dataVersion" in event["resource_id"]
                             for event in events))
        self.assertFalse(any("characters.characters.0" in event["resource_id"] for event in events))

    def test_energy_opportunity_tracker_counts_only_after_below_cap_refills(self):
        state = {"resources": {"energy": {"current": 99, "max": 100}}}
        events = []
        tracker = _EnergyOpportunityTracker(FakeSnapshot(), state, 0)
        lost = tracker.advance(20 * 60_000, events)
        self.assertEqual(lost, 2)
        self.assertEqual(tracker.current, 100)
        self.assertEqual(sum(event["details"]["lost_units"] for event in events), 2)

    def test_daily_snapshot_keeps_actual_economy_and_character_growth_fields(self):
        account = self._simulate(base_scenario())["accounts"][0]
        end = account["daily"][0]["end_snapshot"]
        self.assertEqual(end["gold"], 28)
        self.assertEqual(end["expedition_level"], 1)
        self.assertEqual([row["exp"] for row in end["characters"]], [40, 40, 40])
        self.assertIn("wallet", end)
        self.assertIn("stackables", end)


class PlayerPolicyTests(unittest.TestCase):
    def test_promotion_recipe_uses_all_five_shared_theme_materials(self):
        recipe = promotion_requirements(FakeSnapshot(), 1)
        self.assertIsNotNone(recipe)
        self.assertEqual(recipe["duration_ms"], 86_400_000)
        self.assertEqual(set(recipe["costs"]), {
            "MAT_FOREST_ESSENCE", "MAT_RUINS_ESSENCE", "MAT_SNOW_ESSENCE",
            "MAT_LAVA_ESSENCE", "MAT_UNDERWATER_ESSENCE"})
        self.assertEqual(set(recipe["costs"].values()), {10})

    def test_pending_level_up_precedes_promotion_and_busy_character_is_delayed(self):
        state = {"characters": [
            {"characterId": "C1", "level": 10, "promotion": 1,
             "pendingLevelUps": {"count": 1, "offersById": {
                 "offer-1": {"offerId": "offer-1", "level": 10, "state": "PENDING"}}}},
            {"characterId": "C2", "level": 10, "promotion": 1,
             "pendingLevelUps": {"count": 0, "offersById": {}}},
        ], "facility": {"jobs": {"job-2": {"jobId": "job-2", "kind": "PROMOTE",
                                                "state": "RUNNING", "characterId": "C2"}}}}
        planned = plan_maintenance(FakeSnapshot(), state, {"policy": "OFFENSE"}, 0)
        self.assertEqual(planned["actions"][0]["kind"], "RESOLVE_LEVEL_UP")
        self.assertEqual(planned["actions"][0]["params"]["policy"], "OFFENSE")
        self.assertFalse(any(action["kind"] == "START_PROMOTION" for action in planned["actions"]))
        self.assertTrue(any(delay["reason"] == "CHARACTER_BUSY" and delay["character_id"] == "C2"
                            for delay in planned["delays"]))

    def test_promotion_waits_for_observed_materials_instead_of_assuming_drops(self):
        state = {"characters": [{"characterId": "C1", "level": 10, "promotion": 1,
                                  "pendingLevelUps": {"count": 0, "offersById": {}}}],
                 "resources": {"gold": 20_000, "wallet": {}},
                 "inventory": {"stackables": {
                    "MAT_FOREST_ESSENCE": 10, "MAT_RUINS_ESSENCE": 10,
                    "MAT_SNOW_ESSENCE": 9, "MAT_LAVA_ESSENCE": 10,
                    "MAT_UNDERWATER_ESSENCE": 10}}}
        planned = plan_maintenance(FakeSnapshot(), state, {"policy": "BALANCED"}, 0)
        self.assertFalse(any(action["kind"] == "START_PROMOTION" for action in planned["actions"]))
        delay = next(delay for delay in planned["delays"] if delay["reason"] == "PROMOTION_RESOURCES_LOW")
        self.assertEqual(delay["missing"]["MAT_SNOW_ESSENCE"], {"required": 10, "owned": 9})

    def test_max_promotion_is_not_started_again(self):
        state = {"characters": [{"characterId": "C1", "level": 10, "promotion": 4,
                                  "pendingLevelUps": {"count": 0, "offersById": {}}}],
                 "resources": {"gold": 999_999}, "inventory": {"stackables": {}}}
        planned = plan_maintenance(FakeSnapshot(), state, {"policy": "BALANCED"}, 0)
        self.assertFalse(any(action["kind"] == "START_PROMOTION" for action in planned["actions"]))

    def test_actual_skill_choice_shape_can_follow_explicit_first_offered_policy(self):
        state = {"characters": [{"characterId": "C1", "level": 3, "promotion": 0,
            "skillSlots": {"slot1": "", "slot2": "", "slot3": "", "slot4": "", "slot5": ""},
            "pendingLevelUps": {"count": 1, "offersById": {"offer-3": {
                "offerId": "offer-3", "level": 3, "state": "SKILL_CHOICE",
                "result": {"generalSkillCandidates": ["SKILL_A", "SKILL_B"], "inheritedSkillId": ""}}}}}]}
        planned = plan_maintenance(FakeSnapshot(), state,
                                   {"policy": "BALANCED"}, 0)
        action = next(action for action in planned["actions"] if action["kind"] == "RESOLVE_SKILL_CHOICE")
        self.assertEqual(action["params"]["skill_id"], "SKILL_A")
        self.assertEqual(action["params"]["replace_slot"], "slot1")
        self.assertEqual(action["reason"], "FIRST_OFFERED_FALLBACK")


if __name__ == "__main__":
    unittest.main()
