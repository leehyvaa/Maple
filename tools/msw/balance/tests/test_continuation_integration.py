"""Synthetic control-flow regressions. Never included in player samples."""
from __future__ import annotations

import copy
import types
import sys
import tempfile
import csv
from pathlib import Path
import unittest
from unittest.mock import patch

from tools.msw.balance.account_simulator import simulate, _explicit_dungeon_clear, _explicit_boss_clear
from tools.msw.balance.execution_control import AccountExecutionControl, GuardedAdapter
from tools.msw.balance.scenario_schema import validate_scenario
from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.metrics import summarize
from tools.msw.balance.resource_ledger import account_ledger
from tools.msw.balance.report import build_report, write_report
from tools.msw.balance.tests.test_account_simulator import FakeSnapshot, FakeRuntimeAdapter, base_scenario


class DungeonSnapshot(FakeSnapshot):
    snapshot_id = "SYNTHETIC_CONTROL_FLOW_FIXTURE_NOT_PLAYER_DATA"
    TABLES = copy.deepcopy(FakeSnapshot.TABLES) | {
        "DungeonCatalogData": [
            {"dungeonId": "D-LOW", "enabled": "true", "gradeOrder": "1", "recommendedPower": "1"},
            {"dungeonId": "D-NEXT", "enabled": "true", "gradeOrder": "2", "recommendedPower": "9999999"}],
        "DungeonMonsterPoolData": [], "DungeonHiddenBossPoolData": [],
        "DungeonDimensionalBossPoolData": [], "MonsterDropData": [],
    }


def run_fake(scenario, adapter=FakeRuntimeAdapter, snapshot=None):
    module = types.ModuleType("tools.msw.balance.runtime_adapter")
    module.RuntimeAdapter = adapter
    with patch.dict(sys.modules, {"tools.msw.balance.runtime_adapter": module}):
        return simulate(snapshot or DungeonSnapshot(), scenario)


class ContinuationTests(unittest.TestCase):
    def test_empty_auto_jobs_do_not_mask_ready_lifecycle_job(self):
        from tools.msw.balance.player_policies import _jobs, _claimable_promotion_jobs, _busy_character_ids
        state = {"pending": {"jobs": {"schemaVersion": 1}, "lifecycle": {"jobs": {
            "schemaVersion": 1, "JOB_1": {"kind": "PROMOTE", "state": "READY", "characterId": "c1"}}}}}
        self.assertEqual(len(_jobs(state)), 1)
        self.assertEqual(_claimable_promotion_jobs(state)[0]["jobId"], "JOB_1")
        self.assertIn("c1", _busy_character_ids(state))

    def test_environment_boss_kill_without_player_participation_is_not_player_clear(self):
        self.assertFalse(_explicit_boss_clear({"terminal": {"bossDefeated": True, "playerBossClear": False}}))
        self.assertIsNone(_explicit_boss_clear({"terminal": {"bossDefeated": True, "playerBossClear": None}}))
    def test_online_pause_resume_is_not_a_second_attempt_or_early_goal(self):
        class Pausing(FakeRuntimeAdapter):
            calls = []
            def execute_expedition(self, handle, dungeon_id, policy, now_ms, *, online_until_ms=None):
                self.calls.append((dungeon_id, now_ms, online_until_ms))
                if len(self.calls) == 1:
                    return {"ok": True, "supported": True, "authoritative": True,
                            "status": "PAUSED_ONLINE_WINDOW", "code": "ONLINE_WINDOW_END",
                            "timing": {"pausedAtMs": online_until_ms - 1000}}
                result = super().execute_expedition(handle, dungeon_id, policy, now_ms)
                result["timing"] = {"completedAtMs": now_ms + 60000}
                return result
        scenario = base_scenario()
        scenario["profiles"][0]["login_windows"] = [
            {"start_minute": 60, "duration_minutes": 5}, {"start_minute": 120, "duration_minutes": 1}]
        account = run_fake(scenario, Pausing)["accounts"][0]
        self.assertEqual(len(Pausing.calls), 2)
        self.assertEqual(account["metrics"]["run_attempts"], 1)
        self.assertEqual(account["metrics"]["completed_runs"], 1)
        self.assertEqual(account["metrics"]["in_progress_activities"], 0)
        expeditions = [e for e in account["events"] if e["kind"] == "EXPEDITION"]
        self.assertTrue(expeditions[0]["details"]["paused"])
        self.assertEqual(expeditions[0]["delta"], 0)
        self.assertTrue(expeditions[1]["details"]["resumed"])
        self.assertEqual(sum(e["details"]["user_time_ms"] for e in expeditions), 6 * 60000)

    def test_resource_reconciliation_catches_missing_event_without_regranting(self):
        account = run_fake(base_scenario(initial_crystals=20, monthly_pass=True))["accounts"][0]
        ledger = account_ledger(account)
        self.assertEqual(ledger["status"], "PASS", ledger["reconciliation"])
        account["events"] = [e for e in account["events"] if not (
            e["kind"] == "STATE_DELTA" and e["resource_id"] == "resources.gold")]
        self.assertEqual(account_ledger(account)["status"], "FAIL_OBSERVATION_CONSERVATION")

    def test_report_exports_detailed_tables_and_auditable_energy(self):
        scenario = base_scenario()
        result = run_fake(scenario)
        report = build_report(result, scenario, DungeonSnapshot())
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            write_report(report, out)
            for filename in ("skill_slots.csv", "character_stats.csv", "equipped_items.csv", "engraving_sockets.csv",
                             "resource_flows.csv", "resource_reconciliation.csv", "run_outcomes.csv"):
                self.assertTrue((out / filename).exists())
            with (out / "daily_resources.csv").open(encoding="utf-8-sig", newline="") as stream:
                resources = list(csv.DictReader(stream))
            self.assertTrue(any(r["resource_id"] == "energy" for r in resources))
            self.assertEqual(report["accounts"][0]["resource_ledger"]["status"], "PASS")

    def test_unobserved_terminal_remains_unknown_not_failed_or_censored(self):
        class NoTerminal(FakeRuntimeAdapter):
            def execute_expedition(self, *args):
                result = super().execute_expedition(*args)
                result.pop("terminal", None)
                result.pop("cleared", None)
                return result
        scenario = base_scenario()
        scenario["targets"] = [{"id": "boss", "kind": "DUNGEON_BOSS_CLEAR", "dungeon_id": "D-LOW", "value": 1},
                               {"id": "escape", "kind": "DUNGEON_CLEARS", "dungeon_id": "D-LOW", "value": 1}]
        account = run_fake(scenario, NoTerminal)["accounts"][0]
        self.assertEqual(account["metrics"]["completed_runs"], 4)
        self.assertEqual(account["milestone_status"], {"boss": "UNKNOWN", "escape": "UNKNOWN"})

    def test_main_dispatch_uses_observed_frontier_policy_not_fixed_target(self):
        scenario = base_scenario(dungeon_policy={"mode": "MATERIALS_THEN_FRONTIER", "min_clear_samples": 1,
                                                "min_clear_rate": 1.0, "retreat_after_failures": 2})
        scenario["profiles"][0]["login_windows"][0]["duration_minutes"] = 10
        account = run_fake(scenario)["accounts"][0]
        history = account["metrics"]["run_history"]
        self.assertEqual([row["dungeon_id"] for row in history], ["D-LOW", "D-NEXT"])
        decisions = [event for event in account["events"] if event["kind"] == "DUNGEON_SELECTION"]
        self.assertEqual(len(decisions), 2)
        self.assertIn("evidence", decisions[1]["details"])
        self.assertIn("details", decisions[1]["details"])

    def test_battle_winner_and_boss_string_never_count_as_terminal_success(self):
        result = {"ok": True, "outcome": {"winner": "PARTY", "stopReason": "BOSS_ESCAPE_FAILED"}}
        self.assertIsNone(_explicit_dungeon_clear(result))
        self.assertIsNone(_explicit_boss_clear(result))
        self.assertTrue(_explicit_boss_clear({"cleared": False, "terminal": {"bossDefeated": True}}))
        self.assertFalse(_explicit_dungeon_clear({"cleared": False, "outcome": {"winner": "PARTY"}}))

    def test_host_commit_then_exception_stops_account_and_does_not_export_bad_state(self):
        class Broken(FakeRuntimeAdapter):
            calls = []

            def call_action(self, handle, kind, params, now_ms):
                self.calls.append(kind)
                if kind == "PURCHASE_SHOP":
                    handle["state"]["resources"]["gold"] = 123456789  # simulated commit before failed projection
                    raise RuntimeError("projection failed after commit")
                return super().call_action(handle, kind, params, now_ms)

        scenario = base_scenario(initial_crystals=2)
        scenario["profiles"][0]["scheduled_actions"] = [
            {"day": 0, "minute": 60, "kind": "PURCHASE_SHOP", "params": {"product_id": "TEST"}}]
        account = run_fake(scenario, Broken)["accounts"][0]
        self.assertEqual(Broken.calls[-1], "PURCHASE_SHOP")
        self.assertEqual(account["status"], "INCOMPLETE")
        self.assertEqual(account["final_state_status"], "LAST_VERIFIED_BEFORE_HOST_ERROR")
        self.assertEqual(account["final_state"]["resources"]["gold"], 0)
        self.assertTrue(account["execution_control"]["host_state_unknown"])
        self.assertTrue(all(value == "UNKNOWN" for value in account["milestone_status"].values()))
        failed = next(e for e in account["events"] if e["kind"] == "SCHEDULED_ACTION")
        self.assertFalse(failed["details"]["result"]["statePreserved"])
        self.assertFalse(any(e["delta"] == 123456789 for e in account["events"]))

    def test_normal_rejection_is_not_host_poison(self):
        scenario = base_scenario(initial_crystals=0)
        scenario["profiles"][0]["scheduled_actions"] = [
            {"day": 0, "minute": 60, "kind": "PURCHASE_SHOP", "params": {"product_id": "TEST"}}]
        account = run_fake(scenario)["accounts"][0]
        self.assertEqual(account["status"], "COMPLETE")
        self.assertFalse(account["execution_control"]["host_state_unknown"])
        self.assertEqual(account["metrics"]["completed_runs"], 4)

    def test_event_budget_is_enforced_and_not_a_game_limit(self):
        scenario = base_scenario()
        scenario["max_events_per_account"] = 20  # direct simulator fixture; CLI minimum is separately validated
        account = run_fake(scenario)["accounts"][0]
        self.assertEqual(len(account["events"]), 20)
        self.assertEqual(account["execution_control"]["reason"], "MAX_EVENTS_PER_ACCOUNT")
        self.assertEqual(account["status"], "INCOMPLETE")
        self.assertTrue(account["events"][-1]["details"]["not_a_gameplay_limit"])

    def test_weekend_schedule_uses_explicit_calendar_date(self):
        scenario = base_scenario(weekend_login_windows=[{"start_minute": 60, "duration_minutes": 10}])
        scenario["horizon_days"] = 2
        scenario["start_utc_ms"] = 1789830000000  # 2026-09-20 00:00 Asia/Seoul, Sunday
        account = run_fake(scenario)["accounts"][0]
        self.assertEqual([d["completed_runs"] for d in account["daily"]], [2, 4])

    def test_already_applied_initial_profile_uses_captured_before_not_double_expectation(self):
        class AlreadyApplied(FakeRuntimeAdapter):
            def create_account(self, seed, profile):
                handle = super().create_account(seed, profile)
                self.call_action(handle, "INITIAL_PROFILE", {}, 0)
                handle["state"]["initialProfileEvidence"] = {
                    "balance_before": 0, "balance_after": 22, "scenario_initial_crystals": 20,
                    "initial_monthly_daily_crystals": 2, "evidence": "SYNTHETIC_SOURCE_CAPTURE_FIXTURE"}
                return handle
        scenario = base_scenario(initial_crystals=20, monthly_pass=True)
        result = run_fake(scenario, AlreadyApplied)
        account = result["accounts"][0]
        self.assertFalse(any(row["status"] == "NOT_APPLIED" for row in account["coverage"]))
        self.assertEqual(account["final_state"]["resources"]["wallet"]["dimension_crystal"], 22)
        captured = [e for e in account["events"] if e["resource_id"] == "resources.wallet.dimension_crystal"]
        self.assertEqual(sum(e["delta"] for e in captured), 22)

    def test_management_actions_have_distinct_clocks_and_fit_window(self):
        class Growth(FakeRuntimeAdapter):
            times = []
            def create_account(self, seed, profile):
                handle = super().create_account(seed, profile)
                for char in handle["state"]["characters"]["characters"]:
                    char["pendingLevelUps"] = {"count": 1, "offersById": {
                        "offer": {"offerId": "offer", "level": 2, "state": "PENDING"}}}
                return handle
            def call_action(self, handle, kind, params, now_ms):
                if kind == "RESOLVE_LEVEL_UP":
                    self.times.append(now_ms)
                    char = next(c for c in handle["state"]["characters"]["characters"] if c["characterId"] == params["character_id"])
                    char["pendingLevelUps"] = {"count": 0, "offersById": {}}
                    return {"ok": True, "supported": True, "status": "OK"}
                return super().call_action(handle, kind, params, now_ms)
        scenario = base_scenario()
        scenario["timing"]["maintenance_minutes"] = 2
        scenario["profiles"][0]["login_windows"][0]["duration_minutes"] = 5
        account = run_fake(scenario, Growth)["accounts"][0]
        self.assertEqual(Growth.times, [60 * 60000, 62 * 60000])
        self.assertEqual(account["metrics"]["completed_runs"], 0)

    def test_guard_never_calls_or_exports_after_poison(self):
        class Raw:
            calls = 0
            exports = 0
            def export_state(self, handle):
                self.exports += 1
                return {"gold": 10}
            def call_action(self, *args):
                self.calls += 1
                return {"ok": False, "status": "ERROR_HOST_BOUNDARY", "statePreserved": True}
        raw = Raw()
        guard = GuardedAdapter(raw, AccountExecutionControl())
        guard.export_state(None)
        self.assertFalse(guard.call_action(None, "X", {}, 1)["statePreserved"])
        guard.call_action(None, "X", {}, 2)
        guard.export_state(None)
        self.assertEqual((raw.calls, raw.exports), (1, 1))

    def test_nested_schema_rejects_silent_policy_and_calendar_mistakes(self):
        scenario = base_scenario()
        scenario["targets"] = [{"id": "x", "kind": "RUNS", "value": 1}]
        bad = copy.deepcopy(scenario)
        bad["profiles"][0]["dungeon_policy"] = {"mode": "FIXED", "min_claer_samples": 1}
        with self.assertRaises(InputError):
            validate_scenario(bad)
        bad = copy.deepcopy(scenario)
        bad["profiles"][0]["weekend_login_windows"] = []
        with self.assertRaises(InputError):
            validate_scenario(bad)
        bad = copy.deepcopy(scenario)
        bad["profiles"][0]["monthly_world_coin_budget"] = 100
        with self.assertRaises(InputError):
            validate_scenario(bad)


if __name__ == "__main__":
    unittest.main()
