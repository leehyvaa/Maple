"""Analysis tests use isolated synthetic fixtures, never labelled player evidence."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.catalog_snapshot import CatalogSnapshot, InputError, read_json
from tools.msw.balance.metrics import population_quantile, binomial_interval, summarize_target, balance_key
from tools.msw.balance.scenario_schema import validate_scenario, scenario_hash
from tools.msw.balance.report import csv_value, render_dashboard
from tools.msw.balance.compare import compare_reports, evaluate_goals
from tools.msw.balance.search import candidate_overlays


def scenario():
    return {"schema_version": 1, "horizon_days": 10, "seed": 7, "count": 2,
            "timing": {"assumed_run_minutes": 5, "active_fraction": .5, "evidence": "UNIT_TEST_ASSUMPTION"},
            "profiles": [{"id": "free", "login_windows": [{"start_minute": 0, "duration_minutes": 30}],
                          "target_dungeon_id": "DUN_LOW_FOREST"}],
            "targets": [{"id": "one", "kind": "RUNS", "value": 1}]}


class CoreTests(unittest.TestCase):
    def test_population_censored_quantiles(self):
        self.assertEqual(population_quantile([1, 2, None, None], .5)["elapsed_ms"], 2)
        self.assertIsNone(population_quantile([1, 2, None, None], .9)["elapsed_ms"])
        self.assertEqual(population_quantile([1, 2], .5, unknown=1)["status"], "UNKNOWN_INCOMPLETE_EVIDENCE")

    def test_unknown_not_slow_player(self):
        result = summarize_target([{"milestones": {"x": 86400000}},
                                   {"milestones": {"x": None}, "milestone_status": {"x": "UNKNOWN"}}],
                                  {"id": "x", "kind": "RUNS"}, [1, 10], 10)
        self.assertEqual(result["unknown"], 1)
        self.assertEqual(result["censored"], 0)
        self.assertIsNone(result["p50_days"])
        self.assertEqual(result["attainment"][0]["fraction_kind"], "CONFIRMED_LOWER_BOUND")

    def test_interval_and_real_balance_paths(self):
        self.assertLess(binomial_interval(0, 10)[1], .5)
        self.assertEqual(balance_key("inventory.stackables.MAT_FOREST_ESSENCE"), "MAT_FOREST_ESSENCE")
        self.assertIsNone(balance_key("resources.dataVersion"))
        self.assertIsNone(balance_key("resources.appliedOps.job1"))

    def test_strict_scenario(self):
        good = validate_scenario(scenario())
        self.assertEqual(scenario_hash(good), scenario_hash(copy.deepcopy(good)))
        canonical = scenario(); canonical["profiles"][0]["policy"] = "MONSTER_HUNT"
        self.assertEqual(validate_scenario(canonical)["profiles"][0]["policy"], "MONSTER_HUNT")
        bad = scenario(); bad["horizon_days"] = True
        with self.assertRaises(InputError): validate_scenario(bad)
        bad = scenario(); bad["profiles"][0]["login_windows"].append({"start_minute": 20, "duration_minutes": 30})
        with self.assertRaises(InputError): validate_scenario(bad)
        bad = scenario(); bad["typo"] = 1
        with self.assertRaises(InputError): validate_scenario(bad)
        bad = scenario(); bad["timing"]["evidence"] = ""
        with self.assertRaises(InputError): validate_scenario(bad)

    def test_csv_formula_is_text(self):
        self.assertEqual(csv_value("=SUM(A1:A2)"), "'=SUM(A1:A2)")
        self.assertEqual(csv_value(-5), -5)

    def test_json_duplicates_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "input.json"
            p.write_text('{"a":1,"a":2}', encoding="utf-8")
            with self.assertRaises(InputError): read_json(p)
            p.write_text('{"a":NaN}', encoding="utf-8")
            with self.assertRaises(InputError): read_json(p)

    def test_snapshot_and_overlay_preserve_original(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "source"
            catalogs = root / "RootDesk/MyDesk/Data/Catalogs"
            catalogs.mkdir(parents=True)
            text = 'ruleId,numberValue,enabled\nENERGY_MAX,100,true\nENERGY_RECHARGE_INTERVAL_MS,360000,true\nENERGY_COST_PER_EXPEDITION,10,true\n'
            original = catalogs / "PlayerResourceRuleData.csv"
            original.write_text(text, encoding="utf-8")
            snap = CatalogSnapshot.capture(root, base / "snapshot")
            change = {"schema_version": 1, "base_snapshot_id": snap.snapshot_id, "changes": [{
                "table": "PlayerResourceRuleData", "selector": {"ruleId": "ENERGY_COST_PER_EXPEDITION"},
                "column": "numberValue", "old_value": "10", "new_value": 9, "rationale": "test"}]}
            candidate = snap.apply_overlay(change, base / "candidate")
            self.assertEqual(candidate.value("PlayerResourceRuleData", "ruleId", "ENERGY_COST_PER_EXPEDITION", "numberValue"), "9")
            self.assertEqual(original.read_text(encoding="utf-8"), text)
            snap.verify()
            stale = copy.deepcopy(change); stale["changes"][0]["old_value"] = "11"
            with self.assertRaises(InputError): snap.apply_overlay(stale, base / "stale")
            zero = copy.deepcopy(change); zero["changes"][0]["new_value"] = 0
            with self.assertRaises(InputError): snap.apply_overlay(zero, base / "zero")
            (snap.root / "RootDesk/MyDesk/Data/Catalogs/PlayerResourceRuleData.csv").write_text(text + "X,1,true\n", encoding="utf-8")
            with self.assertRaises(InputError): snap.verify()

    def test_unknown_goal_not_feasible(self):
        report = {"summary": {"profiles": [{"profile_id": "free", "metrics": {}, "targets": [
            {"target_id": "x", "unknown": 1, "p50_days": None}]}]}}
        goals = {"schema_version": 1, "goals": [{"id": "g", "profile_id": "free", "target_id": "x", "operator": "<=", "value": 5}]}
        self.assertEqual(evaluate_goals(report, goals)[0]["status"], "UNKNOWN")

    def test_comparison_rejects_changed_scenario(self):
        with self.assertRaises(InputError): compare_reports({"scenario_hash": "a"}, {"scenario_hash": "b"})

    def test_search_is_bounded(self):
        class Snapshot: snapshot_id = "test"
        plan = {"schema_version": 1, "max_candidates": 2, "parameters": [{"values": [1, 2, 3]}]}
        with self.assertRaises(InputError): list(candidate_overlays(Snapshot(), plan))


if __name__ == "__main__":
    unittest.main()
