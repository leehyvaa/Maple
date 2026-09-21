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

from tools.msw.balance.account_simulator import (
    _EnergyOpportunityTracker, _daily_state_snapshot, _engraving_build_value,
    _skill_build_value, _state_diff_events, simulate,
)
from tools.msw.balance.player_policies import plan_maintenance, promotion_requirements


class FakeSnapshot:
    root = Path("C:/fixed-snapshot")

    TABLES = {
        "PlayerResourceRuleData": [
            {"ruleId": "ENERGY_MAX", "numberValue": "100"},
            {"ruleId": "ENERGY_RECHARGE_INTERVAL_MS", "numberValue": "360000"},
            {"ruleId": "ENERGY_COST_PER_EXPEDITION", "numberValue": "10"},
        ],
        "CommerceRuleData": [
            {"ruleId": "MONTHLY_DAILY_CRYSTAL_QUANTITY", "integerValue": "2"},
        ],
        "AutoDirectiveData": [
            {"directiveId": "SAFE"}, {"directiveId": "FAST"},
            {"directiveId": "TREASURE"}, {"directiveId": "BOSS"},
        ],
        "GrowthPolicyData": [
            {"policyId": "OFFENSE"}, {"policyId": "SURVIVAL"}, {"policyId": "EXPLORATION"},
            {"policyId": "FARMING"}, {"policyId": "BALANCED"},
            {"policyId": "OFFENSE_MAGICAL"}, {"policyId": "OFFENSE_HEALING"},
        ],
        "EngravingRuleData": [
            {"tier": f"T{rank}", "rank": str(rank), "enabled": "true"} for rank in range(1, 10)
        ],
        "SkillSlotUnlockData": [
            {"minPromotion": "0", "slotCount": "1", "activeAllowed": "true", "topAllowed": "false", "enabled": "true"},
            {"minPromotion": "1", "slotCount": "2", "activeAllowed": "false", "topAllowed": "false", "enabled": "true"},
            {"minPromotion": "2", "slotCount": "3", "activeAllowed": "true", "topAllowed": "false", "enabled": "true"},
            {"minPromotion": "3", "slotCount": "4", "activeAllowed": "false", "topAllowed": "false", "enabled": "true"},
            {"minPromotion": "4", "slotCount": "5", "activeAllowed": "true", "topAllowed": "true", "enabled": "true"},
        ],
        "SkillSystemRuleData": [
            {"ruleId": "MAX_EQUIPPED_ACTIVE", "numberValue": "3"},
            {"ruleId": "MAX_EQUIPPED_TOP", "numberValue": "1"},
            {"ruleId": "DEFAULT_REPLACEMENT_SLOT_INDEX", "numberValue": "1"},
        ],
        "SkillCatalogData": [
            {"skillId": "SKILL_A", "skillClass": "SLOT", "grade": "COMMON", "kind": "ACTIVE", "enabled": "true"},
            {"skillId": "SKILL_B", "skillClass": "SLOT", "grade": "COMMON", "kind": "PASSIVE", "enabled": "true"},
            {"skillId": "SKILL_TOP", "skillClass": "SLOT", "grade": "ULTIMATE", "kind": "PASSIVE", "enabled": "true"},
        ],
        "WeaponSourceData": [
            {"sourceItemId": "1302000", "weaponCategory": "ONE_HANDED_SWORD"},
            {"sourceItemId": "1302007", "weaponCategory": "ONE_HANDED_SWORD"},
            {"sourceItemId": "1382000", "weaponCategory": "STAFF"},
        ],
        "EquipmentCatalogData": [
            {"templateId": "wp_rust_sword", "slot": "WEAPON", "level": "1", "powerScore": "27",
             "attack": "13", "sourceItemId": ""},
            {"templateId": "wp_sword_1302000", "slot": "WEAPON", "level": "1", "powerScore": "26",
             "attack": "13", "sourceItemId": "1302000"},
            {"templateId": "wp_sword_1302007", "slot": "WEAPON", "level": "2", "powerScore": "33",
             "attack": "17", "sourceItemId": "1302007"},
            {"templateId": "wp_staff_1382000", "slot": "WEAPON", "level": "1", "powerScore": "23",
             "attack": "12", "sourceItemId": "1382000"},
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
                          "wallet": {"dimension_crystal": 0},
                          "convenience": {"monthlyPass": {"expiresAtUtcMs": 0}},
                          "expeditionProgression": {"level": 1, "xp": 0}},
            "characters": {"characters": chars},
            "inventory": {"stackables": {}, "items": {}, "equippedByCharacter": {}},
            "league": {"ticket": {"balance": 0}, "season": {"tierId": "BRONZE"}},
        }, "day": -1, "runs": 0, "initial_applied": False, "monthly_grant_day": -1}

    def export_state(self, handle):
        result = copy.deepcopy(handle["state"])
        result["wallet"] = copy.deepcopy(result["resources"]["wallet"])
        return result

    def capabilities(self):
        return {"actions": {"supported": ["LOGIN", "REFRESH_ENERGY", "INITIAL_PROFILE", "PURCHASE_SHOP"],
                            "unsupported": []}}

    def call_action(self, handle, kind, params, now_ms):
        state = handle["state"]
        if kind == "INITIAL_PROFILE":
            if handle["initial_applied"]:
                return {"ok": True, "code": "DUPLICATE", "supported": True, "status": "OK"}
            state["resources"]["wallet"]["dimension_crystal"] += int(handle["profile"].get("initial_crystals", 0))
            if handle["profile"].get("monthly_pass"):
                state["resources"]["convenience"]["monthlyPass"]["expiresAtUtcMs"] = 2_592_000_000
                state["resources"]["wallet"]["dimension_crystal"] += 2
                handle["monthly_grant_day"] = 0
            handle["initial_applied"] = True
            return {"ok": True, "code": "OK_SCENARIO_INITIAL_PROFILE", "supported": True, "status": "OK"}
        if kind == "LOGIN":
            day = now_ms // 86_400_000
            # Source behavior: refill-to-5, not +5; active fake monthly pass grants one login-day crystal bundle.
            if day != handle["day"]:
                handle["day"] = day
                state["league"]["ticket"]["balance"] = min(10, max(state["league"]["ticket"]["balance"], 5))
                if handle["profile"].get("monthly_pass") and handle["monthly_grant_day"] != day:
                    state["resources"]["wallet"]["dimension_crystal"] += 2
                    handle["monthly_grant_day"] = day
            return {"ok": True, "code": "OK", "supported": True}
        if kind == "REFRESH_ENERGY":
            state["resources"]["energy"]["current"] = 100
            return {"ok": True, "code": "OK", "supported": True, "status": "OK"}
        if kind == "PURCHASE_SHOP":
            if state["resources"]["wallet"]["dimension_crystal"] < 2:
                return {"ok": False, "code": "RESOURCE_LOW_dimension_crystal", "supported": True,
                        "status": "REJECTED"}
            state["resources"]["wallet"]["dimension_crystal"] -= 2
            state["inventory"]["stackables"]["scheduled_purchase_marker"] = \
                state["inventory"]["stackables"].get("scheduled_purchase_marker", 0) + 1
            return {"ok": True, "code": "OK", "supported": True, "status": "OK"}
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
                "elapsed_ms": 1234, "source": "fake:measured", "cleared": True,
                "terminal": {"cleared": True, "bossDefeated": False}}

    def execute_league_match(self, handle, policy, now_ms):
        state = handle["state"]
        energy = state["resources"]["energy"]
        ticket = state["league"]["ticket"]
        if ticket["balance"] < 1:
            return {"ok": False, "code": "LEAGUE_TICKET_EMPTY", "supported": True, "status": "REJECTED"}
        if energy["current"] < 10:
            return {"ok": False, "code": "ENERGY_EMPTY", "supported": True, "status": "REJECTED"}
        ticket["balance"] -= 1
        energy["current"] -= 10
        matches = int(state["league"].get("matches", 0)) + 1
        state["league"]["matches"] = matches
        if matches >= 2:
            state["league"]["season"]["tierId"] = "SILVER"
        return {"ok": True, "code": "OK", "supported": True, "status": "OK",
                "elapsed_ms": 900, "source": "fake:league", "is_league": True,
                "timing": {"completedAtMs": now_ms + 60_000},
                "league": {"round": matches, "placement": 1}}


class NoLeagueRuntimeAdapter(FakeRuntimeAdapter):
    execute_league_match = None


class EngineOverrunRuntimeAdapter(FakeRuntimeAdapter):
    def execute_expedition(self, handle, dungeon_id, policy, now_ms):
        result = super().execute_expedition(handle, dungeon_id, policy, now_ms)
        if result.get("ok"):
            result["timing"] = {"completedAtMs": now_ms + 6 * 60_000}
        return result


class LeagueLevelEnergyRuntimeAdapter(FakeRuntimeAdapter):
    def execute_league_match(self, handle, policy, now_ms):
        result = super().execute_league_match(handle, policy, now_ms)
        if result.get("ok"):
            state = handle["state"]
            progress = state["resources"].setdefault("expeditionProgression", {"level": 1, "xp": 0})
            before_level = int(progress.get("level", 1))
            progress["level"] = before_level + 1
            progress["xp"] = 0
            state["resources"]["energy"]["current"] += 100
            result["terminal"] = {
                "expPerCharacter": 0,
                "expeditionProgression": {
                    "fromLevel": before_level,
                    "level": before_level + 1,
                    "gainedXp": 10,
                    "energyGranted": 100,
                },
            }
        return result


def base_scenario(**profile_overrides):
    profile = {"id": "free", "login_windows": [{"start_minute": 60, "duration_minutes": 20}],
               "monthly_pass": False, "initial_crystals": 0, "energy_exchanges_per_day": 0,
               "policy": "SAFE", "growth_policy": "BALANCED", "target_dungeon_id": "D-LOW"}
    profile.update(profile_overrides)
    return {"schema_version": 1, "horizon_days": 1, "seed": 17, "count": 1,
            "profiles": [profile], "targets": [{"id": "run4", "kind": "RUN_COUNT", "value": 4},
            {"id": "run99", "kind": "RUN_COUNT", "value": 99}],
            "timing": {"assumed_run_minutes": 5, "active_fraction": 1.0,
                       "evidence": "test timing assumption"}}


class AccountSimulatorTests(unittest.TestCase):
    def _simulate(self, scenario, adapter_cls=FakeRuntimeAdapter):
        module = types.ModuleType("tools.msw.balance.runtime_adapter")
        module.RuntimeAdapter = adapter_cls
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

    def test_canonical_monster_hunt_strategy_is_not_rejected_as_missing_legacy_csv_row(self):
        result = self._simulate(base_scenario(policy="MONSTER_HUNT"))
        account = result["accounts"][0]
        self.assertEqual(account["metrics"]["completed_runs"], 4)
        run_policy = next(row for row in account["coverage"] if row["domain"] == "run_policy")
        self.assertEqual(run_policy["status"], "SUPPORTED")
        self.assertEqual(run_policy["detail"], "MONSTER_HUNT")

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

    def test_engine_clock_overrun_never_becomes_declared_user_time(self):
        result = self._simulate(base_scenario(), EngineOverrunRuntimeAdapter)
        account = result["accounts"][0]
        expeditions = [event for event in account["events"] if event["kind"] == "EXPEDITION"]
        self.assertGreater(len(expeditions), 0)
        first = expeditions[0]["details"]
        self.assertEqual(first["user_time_ms"], 5 * 60_000)
        self.assertEqual(first["account_clock_advance_ms"], 6 * 60_000)
        self.assertEqual(first["engine_overrun_ms"], 60_000)
        self.assertEqual(first["time_model_status"], "ENGINE_OVERRAN_DECLARED_USER_DURATION")
        self.assertEqual(account["daily"][0]["assumed_active_ms"],
                         account["metrics"]["completed_runs"] * 5 * 60_000)

    def test_league_settlement_level_energy_is_observed_separately(self):
        scenario = base_scenario(league_matches_per_day=1)
        scenario["profiles"][0]["login_windows"] = [{"start_minute": 60, "duration_minutes": 5}]
        scenario["timing"]["league_run_minutes"] = 5
        result = self._simulate(scenario, LeagueLevelEnergyRuntimeAdapter)
        account = result["accounts"][0]
        league = next(event for event in account["events"] if event["kind"] == "LEAGUE_MATCH")
        self.assertEqual(league["details"]["energy_evidence"]["level_energy_granted"], 100)
        self.assertEqual(league["details"]["energy_evidence"]["before"], 100)
        self.assertEqual(league["details"]["energy_evidence"]["after"], 190)
        self.assertEqual(league["details"]["growth_evidence"]["expedition_level_before"], 1)
        self.assertEqual(league["details"]["growth_evidence"]["expedition_level_after"], 2)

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
        before = {"resources": {"gold": 0, "wallet": {}, "appliedOps": {}, "appliedOpOrder": [],
                                "energySpendAmounts": {}},
                  "inventory": {"stackables": {}, "dataVersion": 1},
                  "pending": {"jobs": {}},
                  "characters": {"characters": [
                      {"characterId": "C1", "exp": 1}, {"characterId": "C2", "exp": 2}]}}
        after = {"resources": {"gold": 7, "wallet": {"dimension_crystal": 2},
                               "appliedOps": {"opaque-op": True}, "appliedOpOrder": ["opaque-op"],
                               "energySpendAmounts": {"opaque-op": 10}},
                 "inventory": {"stackables": {"MAT_FOREST_ESSENCE": 5}, "dataVersion": 2},
                 "pending": {"jobs": {"AUTO:C1": {"jobId": "opaque-job", "state": "DISPATCHED"}}},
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
        self.assertFalse(any("energySpendAmounts" in event["resource_id"] or event["resource_id"].startswith("pending.")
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

    def test_run_directive_defaults_to_safe_and_rejects_growth_policy_in_run_field(self):
        scenario = base_scenario()
        scenario["profiles"][0].pop("policy")
        safe = self._simulate(scenario)["accounts"][0]
        self.assertEqual(safe["metrics"]["completed_runs"], 4)
        invalid = base_scenario(policy="BALANCED")
        invalid_account = self._simulate(invalid)["accounts"][0]
        self.assertEqual(invalid_account["metrics"]["completed_runs"], 0)
        self.assertTrue(any(entry["domain"] == "run_policy" and entry["status"] == "ERROR"
                            for entry in invalid_account["coverage"]))

    def test_scheduled_action_spends_finite_budget_at_requested_window_position(self):
        scenario = base_scenario(initial_crystals=4)
        scenario["profiles"][0]["scheduled_actions"] = [
            {"day": 0, "minute": 70, "kind": "PURCHASE_SHOP",
             "params": {"product_id": "TEST", "quantity": 1}},
        ]
        account = self._simulate(scenario)["accounts"][0]
        self.assertEqual(account["final_state"]["resources"]["wallet"]["dimension_crystal"], 2)
        scheduled = [event for event in account["events"] if event["kind"] == "SCHEDULED_ACTION"]
        self.assertEqual(len(scheduled), 1)
        self.assertEqual(scheduled[0]["details"]["scheduled_minute"], 70)
        self.assertEqual(scheduled[0]["reason"], "OK")
        self.assertFalse(any("remained unspent" in warning for warning in account["warnings"]))

    def test_repeating_scheduled_action_expands_on_virtual_days(self):
        scenario = base_scenario(initial_crystals=6)
        scenario["horizon_days"] = 3
        scenario["profiles"][0]["scheduled_actions"] = [
            {"day": 0, "minute": 70, "kind": "PURCHASE_SHOP",
             "params": {"product_id": "TEST", "quantity": 1},
             "repeat_every_days": 1, "repeat_count": 3},
        ]
        account = self._simulate(scenario)["accounts"][0]
        scheduled = [event for event in account["events"] if event["kind"] == "SCHEDULED_ACTION"]
        self.assertEqual([event["details"]["scheduled_day"] for event in scheduled], [0, 1, 2])
        self.assertEqual(account["final_state"]["resources"]["wallet"]["dimension_crystal"], 0)

    def test_league_matches_consume_online_time_and_do_not_count_as_normal_runs(self):
        scenario = base_scenario(league_matches_per_day=2)
        scenario["timing"]["league_run_minutes"] = 4
        scenario["targets"].append({"id": "silver", "kind": "LEAGUE_TIER", "tier_id": "SILVER"})
        account = self._simulate(scenario)["accounts"][0]
        self.assertEqual(account["metrics"]["league_matches_completed"], 2)
        self.assertEqual(account["metrics"]["completed_runs"], 2)
        self.assertEqual(account["milestones"]["silver"], 68 * 60_000)
        self.assertEqual(account["milestone_status"]["silver"], "REACHED")
        self.assertEqual(len([event for event in account["events"] if event["kind"] == "LEAGUE_MATCH"]), 2)

    def test_unavailable_league_path_reserves_user_time_and_keeps_tier_target_unknown(self):
        scenario = base_scenario(league_matches_per_day=2)
        scenario["timing"]["league_run_minutes"] = 4
        scenario["targets"].append({"id": "silver", "kind": "LEAGUE_TIER", "tier_id": "SILVER"})
        account = self._simulate(scenario, NoLeagueRuntimeAdapter)["accounts"][0]
        self.assertEqual(account["metrics"]["league_matches_completed"], 0)
        self.assertEqual(account["metrics"]["league_planned_unknown"], 2)
        self.assertEqual(account["metrics"]["completed_runs"], 2)
        self.assertIsNone(account["milestones"]["silver"])
        self.assertEqual(account["milestone_status"]["silver"], "UNKNOWN")
        self.assertTrue(any(entry["domain"] == "league" and entry["status"] == "UNSUPPORTED"
                            for entry in account["coverage"]))

    def test_skill_build_reads_actual_slots_and_mastery_metadata(self):
        state = {"characters": {"characters": [{
            "characterId": "C1",
            "skillSlots": {"slot1": "SKILL_A", "slot2": "SKILL_B", "slot3": "", "slot4": "", "slot5": ""},
            "skillSlotMetadata": {"slot1": {"skillId": "SKILL_A", "masteryLevel": 4, "masteryExp": 0},
                                  "slot2": {"skillId": "SKILL_B", "masteryLevel": 2, "masteryExp": 0}},
        }]}}
        self.assertTrue(_skill_build_value(state, {"skill_ids": ["SKILL_A"], "mastery_level": 4}))
        self.assertFalse(_skill_build_value(state, {"skill_ids": ["SKILL_A"], "mastery_level": 5}))

    def test_engraving_build_uses_t1_t9_rank_and_distinct_sockets(self):
        state = {"inventory": {"items": {"item-1": {
            "itemInstanceId": "item-1", "kind": "EQUIPMENT", "slot": "WEAPON", "boundCharacterId": "C1",
            "engravingSockets": [
                {"socketIndex": 1, "optionType": "STAT_STR", "tier": "T1", "value": 1, "occupied": True},
            ],
        }}, "equippedByCharacter": {"C1": {"weapon": "item-1", "armor": "", "accessory": ""}}}}
        self.assertFalse(_engraving_build_value(
            FakeSnapshot(), state,
            {"character_id": "C1", "slot": "WEAPON", "options": ["STAT_STR"], "min_tier": "T9"}))
        self.assertFalse(_engraving_build_value(
            FakeSnapshot(), state,
            {"character_id": "C1", "slot": "WEAPON", "options": ["STAT_STR", "STAT_STR"], "min_tier": "T1"}))
        state["inventory"]["items"]["item-1"]["engravingSockets"].append(
            {"socketIndex": 2, "optionType": "STAT_STR", "tier": "T9", "value": 5, "occupied": True})
        self.assertTrue(_engraving_build_value(
            FakeSnapshot(), state,
            {"character_id": "C1", "slot": "WEAPON", "options": ["STAT_STR", "STAT_STR"], "min_tier": "T1"}))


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
        planned = plan_maintenance(FakeSnapshot(), state, {"growth_policy": "OFFENSE"}, 0)
        # Source lifecycle refresh precedes choices, but never starts promotion
        # ahead of an unresolved level-up offer.
        mutations = [a for a in planned["actions"] if a["kind"] != "GET_LIFECYCLE"]
        self.assertEqual(mutations[0]["kind"], "RESOLVE_LEVEL_UP")
        self.assertEqual(mutations[0]["params"]["policy"], "OFFENSE")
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
        planned = plan_maintenance(FakeSnapshot(), state, {"growth_policy": "BALANCED"}, 0)
        self.assertFalse(any(action["kind"] == "START_PROMOTION" for action in planned["actions"]))
        delay = next(delay for delay in planned["delays"] if delay["reason"] == "PROMOTION_RESOURCES_LOW")
        self.assertEqual(delay["missing"]["MAT_SNOW_ESSENCE"], {"required": 10, "owned": 9})

    def test_max_promotion_is_not_started_again(self):
        state = {"characters": [{"characterId": "C1", "level": 10, "promotion": 4,
                                  "pendingLevelUps": {"count": 0, "offersById": {}}}],
                 "resources": {"gold": 999_999}, "inventory": {"stackables": {}}}
        planned = plan_maintenance(FakeSnapshot(), state, {"growth_policy": "BALANCED"}, 0)
        self.assertFalse(any(action["kind"] == "START_PROMOTION" for action in planned["actions"]))

    def test_actual_skill_choice_shape_can_follow_explicit_first_offered_policy(self):
        state = {"characters": [{"characterId": "C1", "level": 3, "promotion": 0,
            "skillSlots": {"slot1": "", "slot2": "", "slot3": "", "slot4": "", "slot5": ""},
            "pendingLevelUps": {"count": 1, "offersById": {"offer-3": {
                "offerId": "offer-3", "level": 3, "state": "SKILL_CHOICE",
                "result": {"generalSkillCandidates": ["SKILL_A", "SKILL_B"], "inheritedSkillId": ""}}}}}]}
        planned = plan_maintenance(FakeSnapshot(), state,
                                   {"growth_policy": "BALANCED"}, 0)
        action = next(action for action in planned["actions"] if action["kind"] == "RESOLVE_SKILL_CHOICE")
        self.assertEqual(action["params"]["skill_id"], "SKILL_A")
        self.assertEqual(action["params"]["replace_slot"], "slot1")
        self.assertEqual(action["reason"], "FIRST_OFFERED_FALLBACK")

    def test_skill_choice_never_uses_locked_or_kind_restricted_empty_slot(self):
        state = {"characters": [{"characterId": "C1", "level": 4, "promotion": 1,
            "skillSlots": {"slot1": "SKILL_A", "slot2": "", "slot3": "", "slot4": "", "slot5": ""},
            "pendingLevelUps": {"count": 1, "offersById": {"offer-4": {
                "offerId": "offer-4", "level": 4, "state": "SKILL_CHOICE",
                "result": {"generalSkillCandidates": ["SKILL_A", "SKILL_B"], "inheritedSkillId": ""}}}}}]}
        # SKILL_A is ACTIVE. Promotion 1 unlocks slot2, but slot2 explicitly forbids ACTIVE;
        # slot3..5 are locked. The deterministic policy must replace slot1 instead.
        planned = plan_maintenance(FakeSnapshot(), state, {
            "growth_policy": "BALANCED", "skill_priority": ["SKILL_A"]}, 0)
        action = next(action for action in planned["actions"] if action["kind"] == "RESOLVE_SKILL_CHOICE")
        self.assertEqual(action["params"]["replace_slot"], "slot1")

    def test_multiple_pending_levelups_resolve_lowest_level_first(self):
        state = {"characters": [{"characterId": "C1", "level": 5, "promotion": 0,
            "skillSlots": {"slot1": "", "slot2": "", "slot3": "", "slot4": "", "slot5": ""},
            "pendingLevelUps": {"count": 2, "offersById": {
                "offer-5": {"offerId": "offer-5", "level": 5, "state": "PENDING"},
                "offer-4": {"offerId": "offer-4", "level": 4, "state": "PENDING"},
            }}}]}
        planned = plan_maintenance(FakeSnapshot(), state, {"growth_policy": "SURVIVAL"}, 0)
        first = next(action for action in planned["actions"] if action["kind"] == "RESOLVE_LEVEL_UP")
        self.assertEqual(first["params"]["offer_id"], "offer-4")
        self.assertEqual(first["params"]["policy"], "SURVIVAL")

    def test_growth_policy_must_exist_in_current_growth_policy_catalog(self):
        state = {"characters": [{"characterId": "C1", "level": 2, "promotion": 0,
                                  "pendingLevelUps": {"count": 1, "offersById": {
                                      "offer-2": {"offerId": "offer-2", "level": 2, "state": "PENDING"}}}}]}
        planned = plan_maintenance(FakeSnapshot(), state, {"growth_policy": "DEFENSE"}, 0)
        self.assertFalse(any(action["kind"] == "RESOLVE_LEVEL_UP" for action in planned["actions"]))
        self.assertTrue(any(delay["reason"] == "GROWTH_POLICY_INVALID" for delay in planned["delays"]))

    def test_daily_character_projection_keeps_growth_mastery_injury_busy_and_equipment(self):
        state = {
            "resources": {"energy": {"current": 77, "max": 100}, "gold": 123, "wallet": {}},
            "characters": {"characters": [{
                "characterId": "C1", "level": 1, "promotion": 2, "exp": 35, "overflowExp": 14,
                "ability": 18, "potential": 24,
                "stats": {"str": 7, "agi": 5, "int": 2, "vit": 4, "sense": 3, "luck": 1},
                "uniqueSkillId": "unique_guard_stance", "uniqueSkillGrade": "RARE", "uniqueSkillLevel": 3,
                "growthPolicy": {"kind": "SURVIVAL"},
                "skillSlots": {"slot1": "SKILL_A", "slot2": "SKILL_B", "slot3": "", "slot4": "", "slot5": ""},
                "skillSlotMetadata": {
                    "schemaVersion": 1,
                    "slot1": {"skillId": "SKILL_A", "masteryLevel": 4, "masteryExp": 55,
                              "source": "GENERAL", "grade": "COMMON", "inheritedLevel": 0},
                    "slot2": {"skillId": "SKILL_B", "masteryLevel": 2, "masteryExp": 12,
                              "source": "GENERAL", "grade": "COMMON", "inheritedLevel": 0},
                },
                "injury": {"severity": "HEAVY", "healCompleteAtUtcMs": 9999},
                "runLockId": "RUN-C1",
                "pendingLevelUps": {"count": 0, "offersById": {}},
            }]},
            "inventory": {
                "stackables": {},
                "equippedByCharacter": {"C1": {"weapon": "W1", "armor": "A1", "accessory": ""}},
                "items": {
                    "W1": {"itemInstanceId": "W1", "kind": "EQUIPMENT", "templateId": "wp_sword_1302007",
                           "equipmentLevel": 2, "powerScore": 999,
                           "engravingSockets": [
                               {"socketIndex": 1, "optionType": "STAT_STR", "tier": "T3", "value": 2, "occupied": True},
                               {"socketIndex": 2, "optionType": "", "tier": "", "value": 0, "occupied": False},
                           ]},
                    "A1": {"itemInstanceId": "A1", "kind": "EQUIPMENT", "templateId": "ar_recruit_mail",
                           "equipmentLevel": 1, "engravingSockets": []},
                },
            },
            "pending": {"jobs": {"job-1": {"jobId": "job-1", "kind": "PROMOTE", "state": "RUNNING",
                                                  "characterId": "C1"}}},
        }
        snapshot = _daily_state_snapshot(state, 1234)
        row = snapshot["characters"][0]
        self.assertEqual((row["promotion"], row["level"], row["ability"], row["potential"]), (2, 1, 18, 24))
        self.assertEqual(row["grade"], "RARE")
        self.assertEqual(row["unique_skill_id"], "unique_guard_stance")
        self.assertEqual(row["unique_skill_level"], 3)
        self.assertEqual(row["growth_policy"], {"kind": "SURVIVAL"})
        self.assertEqual(row["skill_slots"]["slot1"], "SKILL_A")
        self.assertEqual(row["skill_slot_metadata"]["slot1"]["mastery_level"], 4)
        self.assertEqual(row["skill_slot_metadata"]["slot1"]["mastery_exp"], 55)
        self.assertEqual(row["injury"], {"severity": "HEAVY", "healCompleteAtUtcMs": 9999})
        self.assertTrue(row["run_locked"])
        self.assertTrue(row["busy"])
        self.assertIn("RUN_LOCK", row["busy_sources"])
        self.assertIn("LIFECYCLE_PROMOTE_RUNNING", row["busy_sources"])
        self.assertEqual(row["equipped_item_ids"], {"weapon": "W1", "armor": "A1", "accessory": ""})
        self.assertEqual(row["equipped_items"]["weapon"]["template_id"], "wp_sword_1302007")
        self.assertEqual(row["equipped_items"]["weapon"]["equipment_level"], 2)
        self.assertEqual(row["equipped_items"]["weapon"]["engraving_sockets"][0]["tier"], "T3")
        # Item powerScore is never promoted into combat power. Only an actual character/snapshot power field is copied.
        self.assertNotIn("combat_power", row)

        state["characters"]["characters"][0]["power"] = 321
        state["characters"]["characters"][0]["uninjuredPower"] = 350
        with_power = _daily_state_snapshot(state, 2345)["characters"][0]
        self.assertEqual(with_power["combat_power"], 321)
        self.assertEqual(with_power["uninjured_power"], 350)

    def test_auto_equip_prefers_highest_available_same_weapon_family(self):
        state = {"characters": {"characters": [{"characterId": "C1", "level": 1, "promotion": 0,
                                                  "pendingLevelUps": {"count": 0, "offersById": {}}}]},
                 "inventory": {"items": {
                     "starter": {"itemInstanceId": "starter", "templateId": "wp_rust_sword",
                                 "kind": "EQUIPMENT", "slot": "WEAPON", "equipmentLevel": 1,
                                 "powerScore": 27, "boundCharacterId": "C1",
                                 "bonuses": {"attack": 13, "attackType": "PHYSICAL", "weaponType": "MELEE"}},
                     "sword2": {"itemInstanceId": "sword2", "templateId": "wp_sword_1302007",
                                "kind": "EQUIPMENT", "slot": "WEAPON", "equipmentLevel": 2,
                                "powerScore": 33, "boundCharacterId": "",
                                "bonuses": {"attack": 17, "attackType": "PHYSICAL", "weaponType": "MELEE"}},
                     "staff1": {"itemInstanceId": "staff1", "templateId": "wp_staff_1382000",
                                "kind": "EQUIPMENT", "slot": "WEAPON", "equipmentLevel": 9,
                                "powerScore": 99, "boundCharacterId": "",
                                "bonuses": {"magic": 99, "attackType": "MAGIC", "weaponType": "RANGED"}},
                 }, "equippedByCharacter": {"C1": {"weapon": "starter", "armor": "", "accessory": ""}}},
                 "resources": {"gold": 0, "wallet": {}}}
        planned = plan_maintenance(FakeSnapshot(), state, {
            "growth_policy": "BALANCED", "maintenance": {"auto_equip": True},
            "equipment_policy": {"mode": "HIGHEST_LEVEL_SAME_FAMILY", "same_weapon_family": True},
        }, 0)
        action = next(action for action in planned["actions"] if action["domain"] == "equipment")
        # BuildApplyEquip replaces the old same-slot item. BuildApplySwapEquipment
        # requires another equipped owner and rejects this unbound sword.
        self.assertEqual(action["kind"], "EQUIP_ITEM")
        self.assertEqual(action["params"]["item_instance_id"], "sword2")

    def test_stat_weight_equipment_policy_uses_exported_bonuses(self):
        state = {"characters": {"characters": [{"characterId": "C1", "level": 1, "promotion": 0,
                                                  "pendingLevelUps": {"count": 0, "offersById": {}}}]},
                 "inventory": {"items": {
                     "starter": {"itemInstanceId": "starter", "templateId": "wp_rust_sword",
                                 "kind": "EQUIPMENT", "slot": "WEAPON", "equipmentLevel": 1,
                                 "boundCharacterId": "C1", "bonuses": {"attack": 13, "str": 1}},
                     "candidate": {"itemInstanceId": "candidate", "templateId": "wp_sword_1302007",
                                   "kind": "EQUIPMENT", "slot": "WEAPON", "equipmentLevel": 2,
                                   "boundCharacterId": "", "bonuses": {"attack": 12, "str": 4}},
                 }, "equippedByCharacter": {"C1": {"weapon": "starter", "armor": "", "accessory": ""}}},
                 "resources": {"gold": 0, "wallet": {}}}
        planned = plan_maintenance(FakeSnapshot(), state, {
            "growth_policy": "BALANCED", "maintenance": {"auto_equip": True},
            "equipment_policy": {"mode": "STAT_HEURISTIC", "same_weapon_family": True,
                                 "stat_weights": {"attack": 1, "str": 10}},
        }, 0)
        action = next(action for action in planned["actions"] if action["domain"] == "equipment")
        self.assertEqual(action["params"]["item_instance_id"], "candidate")
        self.assertEqual(action["reason"], "EXPLICIT_STAT_WEIGHT_HEURISTIC")


if __name__ == "__main__":
    unittest.main()
