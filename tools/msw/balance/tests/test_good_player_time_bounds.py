"""Bounded clock regressions for the expected-value model, not gameplay samples."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from functools import cache
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools.msw.balance import good_player_model as model
from tools.msw.balance.scenario_schema import validate_scenario


ROOT = Path(__file__).resolve().parents[4]


class GoodPlayerTimeBoundsTests(unittest.TestCase):
    def setUp(self) -> None:
        @cache
        def rows(name):
            path = ROOT / "RootDesk/MyDesk/Data/Catalogs" / f"{name}.csv"
            with path.open(encoding="utf-8-sig", newline="") as stream:
                return list(csv.DictReader(stream))

        self.snapshot = SimpleNamespace(rows=rows)
        self.initial_state = {
            "characters": {"characters": [
                {"characterId": f"clock-test-{i}", "stats": {"str": 10},
                 "ability": 20, "potential": 70}
                for i in range(3)
            ]},
            "inventory": {},
        }
        # Zero-yield synthetic evidence isolates scheduling from promotion waits.
        self.reference = [{
            "profile_id": "clock-test", "dungeon_id": "DUN_LOW_FOREST",
            "outcome_code": "FAILED", "safe_exit_xp": 0, "actual_xp": 0,
            "retained_bp": 3000,
        }]

    def project(self, *, minutes=5, days=1, start_minute=540, exchanges=False,
                windows=None, absent_days=None, weekend_windows=None, start_utc_ms=0,
                calendar_offset_minutes=540, monthly_pass=False, ev_model=None):
        profile = {"id": "clock-test", "target_dungeon_id": "DUN_LOW_FOREST",
                   "initial_crystals": 4,
                   "energy_exchanges_per_day": 1 if exchanges else 0,
                   "login_windows": ([{"start_minute": start_minute, "duration_minutes": 1}]
                                     if windows is None else windows),
                   "monthly_pass": monthly_pass}
        if absent_days is not None:
            profile["absent_days"] = absent_days
        if weekend_windows is not None:
            profile["weekend_login_windows"] = weekend_windows
        scenario = validate_scenario({
            "schema_version": 1, "horizon_days": days, "start_utc_ms": start_utc_ms,
            "calendar_timezone_offset_minutes": calendar_offset_minutes,
            "timing": {"assumed_run_minutes": minutes,
                       "evidence": "SYNTHETIC_CLOCK_REGRESSION_NOT_GAMEPLAY"},
            "profiles": [profile],
            "targets": [],
            **({"ev_model": ev_model} if ev_model is not None else {}),
            "energy_exchange": {"enabled": exchanges, "mode": "SCENARIO_RULE",
                                "crystal_cost": 1, "energy_gain": 100,
                                "evidence": "SYNTHETIC_CLOCK_REGRESSION"},
        }, self.snapshot)
        check_energy = model._session_has_energy
        checks = 0
        # A regression must fail promptly instead of hanging the test process.
        max_checks = int(days * 1440 / minutes) + days * max(1, len(profile["login_windows"])) + 20

        def bounded_energy_check(energy, cost):
            nonlocal checks
            checks += 1
            self.assertLessEqual(checks, max_checks,
                                 "projection keeps running beyond its finite observation horizon")
            return check_energy(energy, cost)

        with patch.object(model, "_reference_initial_state", return_value=self.initial_state), \
                patch.object(model, "_session_has_energy", side_effect=bounded_energy_check):
            return model.project_profile(self.snapshot, scenario, scenario["profiles"][0],
                                         self.reference, 0.8, Path("unused-clock-fixture"))

    def test_boss_treatment_closes_session_and_resumes_at_next_login(self) -> None:
        ev = {"evidence": "SYNTHETIC_TREATMENT_SCHEDULING_NOT_GAMEPLAY",
              "clear_curve": {"default": [[0, 1], [100, 1]]},
              "boss_attempt": {"evidence": "SYNTHETIC_RETRY_PROBABILITY",
                               "kill_curve": {"default": [[0, .5], [100, .5]]},
                               "min_kill_rate": .5, "failure_recovery_minutes": 120}}
        jobs = {0: {"gold_cost": 999999, "duration_ms": 0,
                    "costs": {"MAT_FOREST_ESSENCE": 1000}}}
        with patch.object(model, "_promotion_level_caps", return_value={0: 1, 1: 50}), \
                patch.object(model, "_promotion_jobs", return_value=jobs):
            result = self.project(windows=[{"start_minute": minute, "duration_minutes": 1}
                                           for minute in (540, 780, 1260)], ev_model=ev)
        self.assertEqual(result["projected_runs"], 6)
        self.assertEqual(result["daily_rows"][0]["sessions"], 3)
        self.assertEqual(result["ev_model"]["boss_failure_recovery_minutes"], 360)
        self.assertEqual(result["total_playtime_ms"], 30 * model.MINUTE_MS)
        times = [row["time_ms"] for row in result["run_rows"]]
        self.assertEqual(times[2], 785 * model.MINUTE_MS)
        self.assertEqual(times[4], 1265 * model.MINUTE_MS)

    def test_regeneration_equal_to_cost_stops_at_observation_end(self) -> None:
        cost = model._player_resource_rule(self.snapshot, "ENERGY_COST_PER_EXPEDITION")
        interval = model._player_resource_rule(self.snapshot, "ENERGY_RECHARGE_INTERVAL_MS")
        minutes = cost * interval / model.MINUTE_MS
        result = self.project(minutes=minutes)
        self.assertEqual(result["projected_runs"], int((1440 - 540) // minutes))
        self.assertTrue(all(row["time_ms"] <= model.DAY_MS for row in result["run_rows"]))
        self.assertGreaterEqual(result["final_energy"], cost)

    def test_long_finite_session_does_not_replay_an_earlier_login_window(self) -> None:
        # Valid numeric what-if inputs, kept in memory only.
        for row in self.snapshot.rows("PlayerResourceRuleData"):
            if row["ruleId"] == "ENERGY_MAX":
                row["numberValue"] = "300"
        for row in self.snapshot.rows("SettlementRuleData"):
            if row["ruleId"] == "EXPEDITION_SETTLEMENT_XP":
                row["numberValue"] = "0"
        result = self.project(minutes=30, days=4, exchanges=True)
        times = [row["time_ms"] for row in result["run_rows"]]
        self.assertGreater(len(times), 1)
        self.assertTrue(all(b - a >= 30 * model.MINUTE_MS for a, b in zip(times, times[1:])),
                        "the next daily window overlaps a still-running previous session")
        self.assertLessEqual(times[-1], 4 * model.DAY_MS)

    def test_run_finishing_after_horizon_does_not_grant_rewards(self) -> None:
        result = self.project(minutes=5, start_minute=1439)
        self.assertEqual(result["projected_runs"], 0)
        self.assertEqual(result["final_expedition_xp"], 0)
        self.assertEqual(result["final_expedition_level"], 1)
        self.assertEqual(result["total_playtime_ms"], 0)

    def test_short_login_window_still_spends_energy_without_window_cutoff(self) -> None:
        result = self.project(minutes=5)
        self.assertGreater(result["projected_runs"], 1)
        self.assertGreater(result["total_playtime_ms"], model.MINUTE_MS)
        self.assertLess(result["final_energy"],
                        model._player_resource_rule(self.snapshot, "ENERGY_COST_PER_EXPEDITION"))
        self.assertGreater(result["level_energy_granted_total"], 0)

    def test_multiple_login_windows_are_sorted_and_each_available_session_runs(self) -> None:
        sorted_windows = [
            {"start_minute": 540, "duration_minutes": 1},
            {"start_minute": 1260, "duration_minutes": 1},
        ]
        one = self.project(minutes=5, windows=sorted_windows[:1])
        ordered = self.project(minutes=5, windows=sorted_windows)
        reversed_input = self.project(minutes=5, windows=list(reversed(sorted_windows)))
        ordered_times = [row["time_ms"] for row in ordered["run_rows"]]
        self.assertGreater(ordered["projected_runs"], one["projected_runs"])
        self.assertTrue(any(time_ms > 1260 * model.MINUTE_MS for time_ms in ordered_times))
        self.assertEqual(ordered_times, [row["time_ms"] for row in reversed_input["run_rows"]])

    def test_empty_absent_and_weekend_override_follow_validated_calendar_schedule(self) -> None:
        empty = self.project(windows=[])
        self.assertEqual(empty["projected_runs"], 0)

        absent = self.project(days=2, absent_days=[0])
        self.assertTrue(absent["run_rows"])
        self.assertGreaterEqual(absent["run_rows"][0]["time_ms"], model.DAY_MS + 540 * model.MINUTE_MS)

        friday_late_utc = int(datetime(2026, 9, 18, 23, 30, tzinfo=timezone.utc).timestamp() * 1000)
        weekend = self.project(
            start_utc_ms=friday_late_utc,
            calendar_offset_minutes=540,
            windows=[{"start_minute": 60, "duration_minutes": 1}],
            weekend_windows=[{"start_minute": 1200, "duration_minutes": 1}],
        )
        self.assertTrue(weekend["run_rows"])
        self.assertGreaterEqual(weekend["run_rows"][0]["time_ms"],
                                friday_late_utc + 1200 * model.MINUTE_MS)
        weekend_empty = self.project(
            start_utc_ms=friday_late_utc,
            calendar_offset_minutes=540,
            windows=[{"start_minute": 60, "duration_minutes": 1}],
            weekend_windows=[],
        )
        self.assertEqual(weekend_empty["projected_runs"], 0)

    def test_overlapping_long_session_keeps_monotonic_clock_and_horizon_bound(self) -> None:
        for row in self.snapshot.rows("PlayerResourceRuleData"):
            if row["ruleId"] == "ENERGY_MAX":
                row["numberValue"] = "300"
        for row in self.snapshot.rows("SettlementRuleData"):
            if row["ruleId"] == "EXPEDITION_SETTLEMENT_XP":
                row["numberValue"] = "0"
        result = self.project(minutes=30, windows=[
            {"start_minute": 540, "duration_minutes": 1},
            {"start_minute": 600, "duration_minutes": 1},
        ])
        times = [row["time_ms"] for row in result["run_rows"]]
        self.assertTrue(all(b > a for a, b in zip(times, times[1:])))
        self.assertLessEqual(times[-1], model.DAY_MS)

    def test_daily_exchange_and_monthly_grant_do_not_repeat_per_login(self) -> None:
        windows = [
            {"start_minute": 540, "duration_minutes": 1},
            {"start_minute": 1260, "duration_minutes": 1},
        ]
        paid = self.project(minutes=5, exchanges=True, windows=windows)
        self.assertTrue(any(row["time_ms"] > 1260 * model.MINUTE_MS for row in paid["run_rows"]))
        self.assertEqual(paid["remaining_crystals"], 3)

        same_game_day_windows = [
            {"start_minute": 540, "duration_minutes": 1},
            {"start_minute": 720, "duration_minutes": 1},
        ]
        # Early expedition levels nearly refund their own energy; isolate the per-day grant contract.
        for row in self.snapshot.rows("SettlementRuleData"):
            if row["ruleId"] == "EXPEDITION_SETTLEMENT_XP":
                row["numberValue"] = "0"
        monthly_one = self.project(days=2, monthly_pass=True, windows=same_game_day_windows[:1])
        monthly_two = self.project(days=2, monthly_pass=True, windows=same_game_day_windows)
        self.assertGreater(monthly_two["projected_runs"], monthly_one["projected_runs"])
        self.assertEqual(monthly_two["monthly_pass_daily_crystals_granted"],
                         monthly_one["monthly_pass_daily_crystals_granted"])


if __name__ == "__main__":
    unittest.main()
