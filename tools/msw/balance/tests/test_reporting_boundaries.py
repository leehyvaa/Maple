"""Synthetic report/control fixtures; never natural battle or growth evidence."""
from __future__ import annotations

import copy
import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tools.msw.balance.account_simulator import _simulate_account
from tools.msw.balance.catalog_snapshot import InputError, canonical, read_json
from tools.msw.balance.cohort_report import build_cohort_report
from tools.msw.balance.cohort_runner import _WORKER, _publish_account, atomic_json, jobs_for, run_cohort
from tools.msw.balance.fidelity import seal_manifest
from tools.msw.balance.scenario_schema import validate_scenario
from tools.msw.balance.search import run_sweep
from tools.msw.balance.tests.test_account_simulator import FakeSnapshot, FakeRuntimeAdapter
from tools.msw.balance.tests.test_analysis_core import scenario
from tools.msw.balance.tests.test_cohort_runner import account


class ReportingBoundaries(unittest.TestCase):
    def test_configured_frozen_bank_recorded_without_any_model_hit(self):
        class Adapter(FakeRuntimeAdapter):
            battle_provider = SimpleNamespace(bank_id="fixture-frozen-bank")
        config = scenario()
        config.update(horizon_days=1, count=1)
        config["runtime"] = {"mode": "HYBRID", "quality": "VALIDATED"}
        result = _simulate_account(FakeSnapshot(), Adapter(FakeSnapshot.root, config),
            config, config["profiles"][0], 0, 0, [], [])
        self.assertFalse(result["fidelity"]["conditional_on_model"])
        self.assertEqual(result["fidelity"]["configured_kernel_bank_id"], "fixture-frozen-bank")

    def test_cohort_hash_covers_the_final_complete_manifest(self):
        previous = dict(_WORKER)
        try:
            with tempfile.TemporaryDirectory() as name:
                root = Path(name)
                _WORKER.update(output=root, contract_hash="fixture-contract")
                config = scenario()
                jobs = jobs_for(config)
                attempt = root / "accounts/p000-r000000/attempt-test"
                attempt.mkdir(parents=True)
                descriptor = _publish_account(jobs[0], account(), attempt, 0.0, {})
                atomic_json(root / "cohort_manifest.json", {
                    "scenario": config, "jobs": jobs,
                    "committed": {jobs[0]["job_id"]: descriptor},
                    "status": "PAUSED_COHORT_WORK_BUDGET",
                })
                build_cohort_report(root)
                manifest = read_json(root / "fidelity_manifest.json")
                self.assertIn("recorded_frozen_bank_files", manifest)
                recorded = manifest.pop("execution_manifest_hash")
                self.assertEqual(recorded, hashlib.sha256(canonical(manifest).encode("utf-8")).hexdigest())
        finally:
            _WORKER.clear()
            _WORKER.update(previous)

    def test_seal_is_idempotent_and_new_fields_change_the_hash(self):
        value = {"schema_version": 1, "status": "FIXTURE"}
        first = seal_manifest(value)
        self.assertEqual(first, seal_manifest(first))
        self.assertNotIn("execution_manifest_hash", value)
        changed = seal_manifest({**first, "cohort_status": "INCOMPLETE"})
        self.assertNotEqual(first["execution_manifest_hash"], changed["execution_manifest_hash"])

    def test_recipe_flag_is_strict_and_never_ignored_by_exact(self):
        for invalid in (0, 1, "true", {}, None):
            value = scenario()
            value["runtime"] = {"mode": "BULK_FAST", "source_recipe_cache": invalid}
            with self.subTest(invalid=invalid), self.assertRaises(InputError):
                validate_scenario(value)
        for enabled in (True, False):
            value = scenario()
            value["runtime"] = {"mode": "BULK_FAST", "source_recipe_cache": enabled}
            self.assertIs(validate_scenario(value)["runtime"]["source_recipe_cache"], enabled)
            value["runtime"]["mode"] = "EXACT"
            with self.assertRaises(InputError):
                validate_scenario(value)

    def test_preview_sweep_does_not_certify_feasibility_or_infeasibility(self):
        class Snapshot:
            snapshot_id = "SYNTHETIC_CONTROL_FIXTURE"
            def apply_overlay(self, *_args):
                return self
            def verify(self):
                return None
        fixture_report = {
            "status": "COMPLETE_WITH_DECLARED_ASSUMPTIONS",
            "accounts": [{"status": "COMPLETE", "fidelity": {"conditional_on_model": True}}],
            "fidelity_manifest": {"accuracy_status": "INSUFFICIENT_VALIDATION"},
            "summary": {"profiles": [{"profile_id": "free", "metrics": {}, "targets": [
                {"target_id": "one", "unknown": 0, "p50_days": 1}]}]},
        }
        goals = {"schema_version": 1, "goals": [{"id": "g", "profile_id": "free", "target_id": "one",
                  "operator": "<=", "value": 2}]}
        for priority in ("hard", "soft"):
            goals["goals"][0]["priority"] = priority
            with tempfile.TemporaryDirectory() as name, \
                 patch("tools.msw.balance.search.validate_scenario", lambda value, _: value), \
                 patch("tools.msw.balance.search.candidate_overlays", return_value=iter([{"changes": []}])), \
                 patch("tools.msw.balance.search.compare_reports", return_value={}), \
                 patch("tools.msw.balance.search.write_comparison"):
                result = run_sweep(Snapshot(), scenario(), {"goals": goals}, Path(name),
                                   lambda *_args: copy.deepcopy(fixture_report))
                self.assertEqual(result["candidates"][0]["status"], "UNVALIDATED")
                self.assertEqual(result["feasible_candidate_indexes"], [])
                self.assertEqual(result["unvalidated_candidate_indexes"], [0])

    def test_uninstrumented_exact_battles_are_unknown_not_zero(self):
        class Snapshot(FakeSnapshot):
            snapshot_id = "SYNTHETIC_REPORT_FIXTURE"
            def __init__(self, root):
                self.root = Path(root)
            def verify(self):
                return None
        config = scenario()
        config.update(horizon_days=1, count=1)
        previous = dict(_WORKER)
        try:
            with tempfile.TemporaryDirectory() as name, \
                 patch("tools.msw.balance.cohort_runner.CatalogSnapshot", Snapshot), \
                 patch("tools.msw.balance.cohort_runner.validate_scenario", lambda value, _: validate_scenario(value)), \
                 patch("tools.msw.balance.account_simulator._runtime_adapter", lambda snapshot, settings: FakeRuntimeAdapter(snapshot.root, settings)):
                output = Path(name) / "cohort"
                result = run_cohort(Path(name), config, output)
                self.assertGreater(result["logical_expedition_count"], 0)
                performance = read_json(output / "performance.json")
                self.assertIsNone(performance["reference_battle_calls"])
                self.assertIsNone(performance["logical_battle_count"])
                self.assertEqual(performance["battle_counter_status"], "NOT_INSTRUMENTED_EXACT_NOT_ZERO_BATTLES")
                self.assertEqual(performance["kernel_reuses"], 0)
        finally:
            _WORKER.clear()
            _WORKER.update(previous)


if __name__ == "__main__":
    unittest.main()
