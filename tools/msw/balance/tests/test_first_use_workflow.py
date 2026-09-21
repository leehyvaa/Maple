"""Synthetic orchestration tests for the bounded first-use workflow.

These fixtures validate control flow and fail-closed evidence gates only.  They
are not progression, combat, economy or population evidence.
"""
from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.catalog_snapshot import InputError, canonical, read_json
from tools.msw.balance.first_use_validation_workflow import (
    BASELINE_SNAPSHOT_ID,
    _goal_statuses_are_observed,
    _normal_bottleneck_count,
    audit_first_use_report,
    first_use_scenario,
    require_first_use_exact,
    run_workflow,
)
from tools.msw.balance.scenario_schema import scenario_hash


PROFILE_IDS = ("free", "energy_budget", "engraving_budget")


def fixture_report(snapshot_id: str, scenario: dict, *, parent: str | None = None) -> dict:
    accounts = []
    summary_profiles = []
    for index, profile_id in enumerate(PROFILE_IDS):
        initial_crystals = (0, 20, 200)[index]
        accounts.append({
            "profile_id": profile_id,
            "seed": 11,
            "status": "COMPLETE",
            "initial_state": {
                "snapshotId": snapshot_id,
                "resources": {"crystals": initial_crystals, "energy": 100},
                "sourceClock": 1789830000000,
            },
            "final_state": {"hostStateUnknown": False, "nativeRandom": {}},
            "execution_control": {"host_state_unknown": False},
            "coverage": [
                {"domain": "initial_crystals", "status": "MEASURED"},
                {"domain": "monthly_pass", "status": "MEASURED"},
            ],
            "resource_ledger": {"status": "PASS"},
            "metrics": {"completed_runs": 6},
            "milestones": {"settlement_6": 86400000, "promotion_1": 172800000},
            "milestone_status": {"settlement_6": "REACHED", "promotion_1": "REACHED"},
            "events": [
                {"kind": "ACTION", "reason": "OK", "delta": 1,
                 "details": {"action": "RESOLVE_LEVEL_UP", "result": {
                    "ok": True, "supported": True, "authoritative": True, "mutated": True,
                 }}},
                {"kind": "EXPEDITION", "resource_id": "DUN_LOW_FOREST", "delta": 1,
                 "reason": "SETTLED", "details": {"result": {"ok": True, "supported": True}}},
                {"kind": "DELAY", "domain": "engraving", "reason": "PROTECTED_REFINE_GOLD_LOW",
                 "delta": 0, "details": {"missing": {"gold": {"owned": 0, "required": 10000}}}},
            ],
            "fidelity": {"conditional_on_model": False, "evidence_level": "EXACT_HOST"},
        })
        summary_profiles.append({
            "profile_id": profile_id,
            "incomplete_account_count": 0,
            "targets": [
                {"target_id": "settlement_6", "unknown": 0, "population": 1, "reached": 1,
                 "p10_days": 1.0, "p50_days": 1.0, "p90_days": 1.0,
                 "attainment": [{"day": 2, "fraction": 1.0}]},
                {"target_id": "promotion_1", "unknown": 0, "population": 1, "reached": 1,
                 "p10_days": 2.0, "p50_days": 2.0, "p90_days": 2.0,
                 "attainment": [{"day": 2, "fraction": 1.0}]},
            ],
            "metrics": {
                "in_progress_activities": {"mean": 0.0, "p10": 0.0, "p50": 0.0, "p90": 0.0,
                                             "unknown": 0, "n": 1, "population": 1},
            },
            "economy": {},
        })
    return {
        "status": "COMPLETE_WITH_DECLARED_ASSUMPTIONS",
        "snapshot_id": snapshot_id,
        "scenario_hash": scenario_hash(scenario),
        "scenario": copy.deepcopy(scenario),
        "input_provenance": {"kind": "OVERLAY" if parent else "BASELINE", "parent_snapshot_id": parent},
        "execution": {"tool_source_hashes": {"fixture.py": "hash"}, "host_elapsed_seconds": 0.01},
        "accounts": accounts,
        "summary": {"profiles": summary_profiles},
        "fidelity_manifest": {
            "execution_mode": "EXACT",
            "requested_quality": "VALIDATED",
            "execution_configuration": copy.deepcopy(scenario.get("runtime", {})),
            "accuracy_status": "NOT_APPLICABLE_EXACT_HOST",
            "kernel_bank_ids": [],
        },
    }


class FakeSnapshot:
    def __init__(self, snapshot_id: str = BASELINE_SNAPSHOT_ID, parent_snapshot_id: str | None = None):
        self.snapshot_id = snapshot_id
        self.parent_snapshot_id = parent_snapshot_id
        self.manifest = {"schema_version": 1, "snapshot_id": snapshot_id}
        self.root = Path("synthetic-fixture")

    def verify(self) -> None:
        return None

    def apply_overlay(self, overlay: dict, output: Path):
        value = overlay["changes"][0]["new_value"]
        return FakeSnapshot(f"overlay-energy-{value}", self.snapshot_id)


class FirstUseWorkflowTests(unittest.TestCase):
    def test_input_preserves_three_natural_autoheal_profiles_and_initial_resources(self):
        scenario = first_use_scenario()
        self.assertEqual([p["id"] for p in scenario["profiles"]], list(PROFILE_IDS))
        self.assertEqual([p["initial_crystals"] for p in scenario["profiles"]], [0, 20, 200])
        self.assertTrue(all(p["maintenance"]["auto_heal"] for p in scenario["profiles"]))
        self.assertEqual(scenario["horizon_days"], 2)
        self.assertEqual(scenario["report_days"], [1, 2])
        self.assertEqual(scenario["seed"], 11)
        self.assertEqual(scenario["runtime"]["mode"], "EXACT")
        self.assertFalse({"kernel_bank", "quality", "max_reference_battles", "source_recipe_cache"}
                         & set(scenario["runtime"]))

    def test_first_use_is_exact_two_day_prefix_of_recorded_natural_autoheal_input(self):
        source = read_json(Path(
            "tools/msw/balance/runs/acceleration_resume_01/inputs/natural_week_autoheal.json"))
        first_use = first_use_scenario()
        allowed = {"horizon_days", "report_days", "id", "description", "runtime"}
        source_fixed = {key: value for key, value in source.items() if key not in allowed}
        first_use_fixed = {key: value for key, value in first_use.items() if key not in allowed}
        self.assertEqual(canonical(source_fixed), canonical(first_use_fixed))
        self.assertEqual(first_use["horizon_days"], 2)
        self.assertEqual(first_use["report_days"], [1, 2])
        self.assertEqual(first_use["runtime"]["mode"], "EXACT")

    def test_first_use_runtime_rejects_model_or_frozen_bank_options(self):
        scenario = first_use_scenario()
        require_first_use_exact(scenario)
        for field, value in (
            ("mode", "BULK_FAST"),
            ("kernel_bank", "old-bank.json"),
            ("quality", "VALIDATED"),
            ("max_reference_battles", 1),
            ("source_recipe_cache", True),
        ):
            changed = copy.deepcopy(scenario)
            changed["runtime"][field] = value
            with self.subTest(field=field), self.assertRaises(InputError):
                require_first_use_exact(changed)

    def test_report_gate_rejects_zero_action_host_unknown_ledger_and_modelled_evidence(self):
        scenario = first_use_scenario()
        good = fixture_report(BASELINE_SNAPSHOT_ID, scenario)
        self.assertEqual(audit_first_use_report(good)["status"], "PASS_FIRST_USE_REPORT_GATE")

        zero = copy.deepcopy(good)
        zero["accounts"][0]["events"] = []
        zero["accounts"][0]["metrics"]["completed_runs"] = 0
        gate = audit_first_use_report(zero)
        self.assertFalse(gate["checks"]["meaningful_source_actions"])
        self.assertFalse(gate["checks"]["actual_end_to_end_settlement"])

        login_only = copy.deepcopy(good)
        login_only["accounts"][0]["events"] = [{
            "kind": "ACTION", "reason": "OK", "delta": 1,
            "details": {"action": "GET_INITIAL_PROFILE", "result": {"ok": True, "supported": True}},
        }]
        login_only["accounts"][0]["metrics"]["completed_runs"] = 0
        self.assertFalse(audit_first_use_report(login_only)["checks"]["meaningful_source_actions"])

        duplicate = copy.deepcopy(good)
        duplicate["accounts"][0]["events"] = [{
            "kind": "ACTION", "reason": "OK", "delta": 1,
            "details": {"action": "CLAIM_LIFECYCLE_JOB", "result": {
                "ok": True, "supported": True, "duplicate": True, "statePreserved": True,
            }},
        }]
        duplicate["accounts"][0]["metrics"]["completed_runs"] = 0
        self.assertFalse(audit_first_use_report(duplicate)["checks"]["meaningful_source_actions"])

        host = copy.deepcopy(good)
        host["accounts"][0]["execution_control"]["host_state_unknown"] = True
        self.assertFalse(audit_first_use_report(host)["checks"]["no_host_unknown"])

        ledger = copy.deepcopy(good)
        ledger["accounts"][0]["resource_ledger"]["status"] = "FAIL"
        self.assertFalse(audit_first_use_report(ledger)["checks"]["ledgers_reconciled"])

        modelled = copy.deepcopy(good)
        modelled["accounts"][0]["fidelity"]["conditional_on_model"] = True
        modelled["accounts"][0]["fidelity"]["evidence_level"] = "PREVIEW"
        self.assertFalse(audit_first_use_report(modelled)["checks"]["exact_execution"])

        unknown = copy.deepcopy(good)
        unknown["accounts"][0]["coverage"][0]["status"] = "UNKNOWN"
        self.assertFalse(audit_first_use_report(unknown)["checks"]["required_initial_evidence"])

    def test_normal_bottleneck_excludes_host_or_unknown_delay(self):
        scenario = first_use_scenario()
        report = fixture_report(BASELINE_SNAPSHOT_ID, scenario)
        self.assertEqual(_normal_bottleneck_count(report), 3)
        for account in report["accounts"]:
            account["events"][-1]["reason"] = "HOST_ERROR"
        self.assertEqual(_normal_bottleneck_count(report), 0)

    def test_unknown_or_unvalidated_goals_are_never_observed_success(self):
        self.assertTrue(_goal_statuses_are_observed({"candidate_goals": [{"status": "PASS"}, {"status": "FAIL"}]}))
        self.assertFalse(_goal_statuses_are_observed({"candidate_goals": [{"status": "UNVALIDATED"}]}))
        self.assertFalse(_goal_statuses_are_observed({"candidate_goals": [{"status": "UNKNOWN"}]}))
        self.assertFalse(_goal_statuses_are_observed({"candidate_goals": []}))

    def test_orchestration_runs_seven_exact_reports_and_records_first_cold_then_warm(self):
        calls: list[tuple[str, str]] = []

        def fake_run(snapshot: FakeSnapshot, scenario: dict, output: Path) -> dict:
            require_first_use_exact(scenario)
            calls.append((snapshot.snapshot_id, output.name))
            parent = snapshot.parent_snapshot_id
            return fixture_report(snapshot.snapshot_id, scenario, parent=parent)

        def fake_sweep(snapshot: FakeSnapshot, scenario: dict, plan: dict, output: Path, run_fn):
            run_fn(snapshot, scenario, output / "baseline")
            for index, value in enumerate((9, 8)):
                source = FakeSnapshot(f"overlay-energy-{value}", snapshot.snapshot_id)
                run_fn(source, scenario, output / f"candidate_{index:03d}/result")
            return {"status": "SEARCH_FINISHED", "candidates": [
                {"index": 0, "status": "FEASIBLE"},
                {"index": 1, "status": "INFEASIBLE"},
            ]}

        def fake_pack(snapshot: FakeSnapshot, report: dict, intent: str, output: Path) -> dict:
            self.assertEqual(report["snapshot_id"], snapshot.snapshot_id)
            self.assertTrue(intent)
            return {"status": "READY_FOR_EVIDENCE_BASED_AGENT_REVIEW", "snapshot_id": snapshot.snapshot_id}

        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            result = run_workflow(
                root / "out",
                snapshot_root=root / "synthetic_snapshot",
                run_fn=fake_run,
                sweep_fn=fake_sweep,
                pack_fn=fake_pack,
                snapshot_factory=lambda _path: FakeSnapshot(),
                tool_hash_fn=lambda: {"fixture.py": "hash"},
            )

        self.assertEqual(result["status"], "PASS_BOUNDED_FIRST_USE_EXACT_VALIDATION")
        self.assertEqual(result["workflow_exit_code"], 0)
        self.assertEqual(len(calls), 7)
        self.assertEqual(len(result["timings"]), 7)
        self.assertEqual(result["timings"][0]["temperature_class"], "COLD_FIRST_ACCOUNT_RUN")
        self.assertTrue(all(row["temperature_class"] == "WARM_SAME_PROCESS_SUBSEQUENT_RUN"
                            for row in result["timings"][1:]))
        self.assertTrue(result["checks"]["candidate_source_changed_without_bank_reuse"])
        self.assertTrue(result["checks"]["normal_bottleneck_observed"])
        self.assertEqual(result["hashes"]["model_hashes"], {})
        self.assertIn("NOT_APPLICABLE_EXACT_MODE", result["hashes"]["model_hash_status"])


if __name__ == "__main__":
    unittest.main()
