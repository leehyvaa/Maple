"""Synthetic activity-audit contract tests; no row is natural gameplay evidence."""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.activity_audit import audit_cohort, main
from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.cohort_runner import _WORKER, _publish_account, atomic_json


def _state(level: int = 1, promotion: int = 0, injury: str = "NONE", gold: int = 0) -> dict:
    return {
        "resources": {"gold": gold, "wallet": {}},
        "characters": {"characters": [{
            "characterId": "char-a", "level": level, "exp": 0, "promotion": promotion,
            "injury": {"severity": injury}, "equipped_item_ids": {"weapon": "item-a"},
        }]},
        "inventory": {"items": {"item-a": {"templateId": "fixture"}}},
        "league": {"season": {"tierId": "BRONZE", "currentRound": 2, "phase": "REGULAR", "history": [{}]}},
    }


def _event(time_ms: int, kind: str, *, delta: int = 0, domain: str = "account",
           resource: str = "", reason: str = "OK", details: dict | None = None) -> dict:
    return {"time_ms": time_ms, "kind": kind, "domain": domain, "resource_id": resource,
            "delta": delta, "reason": reason, "source": "SYNTHETIC_VALIDATION_INPUT_ONLY",
            "details": details or {}}


def _base_account(*, days: int = 2) -> dict:
    events = [
        _event(100, "STATE_DELTA", delta=5, domain="economy", resource="resources.gold",
               reason="EXPEDITION", details={"before": 0, "after": 5}),
        _event(100, "EXPEDITION", delta=1, domain="exploration",
               details={"result": {"ok": True, "supported": True, "completed": True,
                                   "authoritative": True, "status": "OK"}}),
        _event(DAY_MS + 10, "ACTION", delta=1, domain="heal", resource="char-a",
               details={"action": "START_HEAL", "result": {"ok": True, "supported": True,
                        "authoritative": True, "status": "OK"}}),
        _event(DAY_MS + 11, "STATE_DELTA", domain="lifecycle", resource="pending.jobs.heal-1.kind",
               reason="GET_LIFECYCLE", details={"before": None, "after": "HEAL_HEAVY"}),
        _event(DAY_MS + 12, "STATE_DELTA", domain="lifecycle", resource="pending.jobs.heal-1.state",
               reason="GET_LIFECYCLE", details={"before": "RUNNING", "after": "READY"}),
        _event(DAY_MS + 13, "ACTION", delta=1, domain="heal", resource="heal-1",
               details={"action": "CLAIM_LIFECYCLE_JOB", "result": {"ok": True, "supported": True,
                        "authoritative": True, "status": "OK"}}),
        _event(DAY_MS + 14, "STATE_DELTA", domain="growth", resource="characters.characters.char-a.level",
               reason="RESOLVE_LEVEL_UP", details={"before": 1, "after": 2}),
        _event(DAY_MS + 15, "ACTION", delta=1, domain="growth",
               details={"action": "RESOLVE_LEVEL_UP", "result": {"ok": True, "supported": True,
                        "authoritative": True, "status": "OK"}}),
        _event(DAY_MS + 16, "LEAGUE_MATCH", delta=1, domain="league",
               details={"result": {"ok": True, "supported": True, "completed": True,
                                   "authoritative": True, "status": "OK"}}),
    ]
    return {
        "status": "COMPLETE", "profile_id": "fixture", "seed": 1, "replica": 0,
        "initial_state": _state(), "opening_balances": {"resources.gold": 0},
        "final_state": _state(level=2, gold=5),
        "metrics": {"completed_runs": 1, "league_matches_completed": 1},
        "daily": [{"day": day} for day in range(days)],
        "milestones": {"level2": DAY_MS + 14, "diamond": None},
        "milestone_status": {"level2": "REACHED", "diamond": "CENSORED"},
        "fidelity": {"evidence_level": "EXACT_HOST", "conditional_on_model": False},
        "events": events,
    }


DAY_MS = 86_400_000


class ActivityAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.original_worker = dict(_WORKER)

    def tearDown(self) -> None:
        _WORKER.clear()
        _WORKER.update(self.original_worker)

    def _publish(self, root: Path, account: dict, *, stats: dict | None = None,
                 status: str = "COMPLETE_WITH_DECLARED_ASSUMPTIONS") -> dict:
        job = {"job_id": "p000-r000000", "profile_index": 0, "profile_id": "fixture", "replica": 0}
        attempt = root / "accounts" / job["job_id"] / "attempt-fixture"
        attempt.mkdir(parents=True)
        _WORKER.clear()
        _WORKER.update(output=root, contract_hash="fixture-contract")
        descriptor = _publish_account(job, account, attempt, 0.0, stats or {
            "requests": 0, "reference_battles": 0, "model_battles": 0})
        scenario = {"horizon_days": 7, "targets": [{"id": "level2"}, {"id": "diamond"}]}
        atomic_json(root / "cohort_manifest.json", {
            "scenario": scenario, "jobs": [job], "committed": {job["job_id"]: descriptor}, "status": status,
        })
        atomic_json(root / "scenario.json", scenario)
        return descriptor

    def test_normal_committed_account_reports_activity_growth_heal_and_resources(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            self._publish(root, _base_account(), stats={"requests": 2, "reference_battles": 2, "model_battles": 0})
            result = audit_cohort(root)
        self.assertEqual(result["status"], "COMPLETE_EVIDENCE_AUDIT")
        profile = result["profiles"][0]
        self.assertEqual(profile["active_account_days"], 2)
        self.assertEqual(profile["gameplay_completion_account_days"], 2)
        account = profile["account_samples"][0]
        self.assertEqual(account["growth"]["level_up_action_completions"], 1)
        self.assertEqual(account["healing"]["start"]["completed"], 1)
        self.assertEqual(account["healing"]["ready"]["confirmed_heal_transitions"], 1)
        self.assertEqual(account["healing"]["claim"]["completed"], 1)
        self.assertEqual(account["expedition_attempts"], 1)
        self.assertEqual(account["league_match_attempts"], 1)
        self.assertEqual(account["resources"]["net_by_resource"]["gold"], 5)
        self.assertEqual(account["resource_ledger"]["finality"], "FINAL_COMPLETE_ACCOUNT")

    def test_corrupted_commit_is_rejected_by_existing_hash_verifier(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            descriptor = self._publish(root, _base_account())
            account_path = root / descriptor["directory"] / "account.json"
            account_path.write_text(account_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
            with self.assertRaisesRegex(InputError, "hash mismatch"):
                audit_cohort(root)

    def test_input_invalidated_cohort_is_not_a_complete_evidence_audit(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            source_status = "INVALIDATED_INPUT_CHANGED_DURING_EXECUTION"
            self._publish(root, _base_account(), status=source_status)
            result = audit_cohort(root)
        self.assertEqual(result["status"], "INVALID_EVIDENCE_INTEGRITY")
        self.assertIn(source_status, result["integrity_errors"])
        self.assertEqual(result["source"]["cohort_status"], source_status)
        # Valid shard hashes still permit diagnostic observations, not approval
        # of a run whose source/tool/bank contract changed during execution.
        self.assertEqual(result["profiles"][0]["completed_expeditions"], 1)

    def test_cli_rejects_invalidated_input_without_rewriting_source_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name) / "cohort"
            self._publish(root, _base_account(), status="INVALIDATED_INPUT_CHANGED_DURING_EXECUTION")
            manifest = root / "cohort_manifest.json"
            before = manifest.read_bytes()
            destination = root.parent / "audit.json"
            self.assertEqual(main([str(root), "--output", str(destination)]), 4)
            self.assertEqual(json.loads(destination.read_text(encoding="utf-8"))["status"],
                             "INVALID_EVIDENCE_INTEGRITY")
            self.assertEqual(manifest.read_bytes(), before)

    def test_parent_error_descriptor_stays_unknown_and_has_no_final_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            job = {"job_id": "p000-r000000", "profile_index": 0, "profile_id": "fixture", "replica": 0}
            scenario = {"horizon_days": 7, "targets": [{"id": "level2"}]}
            atomic_json(root / "cohort_manifest.json", {"scenario": scenario, "jobs": [job], "status": "INCOMPLETE",
                "committed": {job["job_id"]: {**job, "status": "ERROR_WORKER", "error_type": "FixtureError",
                                                  "population_outcome": "UNKNOWN_NOT_CENSORED"}}})
            result = audit_cohort(root)
        self.assertEqual(result["status"], "INCOMPLETE_OR_ERROR_EVIDENCE_AUDIT")
        sample = result["profiles"][0]["account_samples"][0]
        self.assertEqual(sample["milestone_status_effective"]["level2"], "UNKNOWN")
        self.assertEqual(sample["resource_ledger"]["finality"], "NO_COMMITTED_ACCOUNT_ARTIFACT")
        self.assertEqual(sample["population_outcome"], "UNKNOWN_NOT_CENSORED")

    def test_observation_days_with_zero_activity_are_not_throughput(self) -> None:
        account = _base_account(days=7)
        account["events"] = []
        account["metrics"] = {"completed_runs": 0, "league_matches_completed": 0}
        account["final_state"] = copy.deepcopy(account["initial_state"])
        account["milestone_status"] = {"level2": "CENSORED", "diamond": "CENSORED"}
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            self._publish(root, account)
            result = audit_cohort(root)
        profile = result["profiles"][0]
        self.assertEqual(profile["observation_account_days"], 7)
        self.assertEqual(profile["active_account_days"], 0)
        self.assertEqual(profile["gameplay_completion_account_days"], 0)
        self.assertEqual(profile["completed_expeditions"], 0)

    def test_output_guard_rejects_source_internal_and_existing_destinations(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            parent = Path(name)
            root = parent / "cohort"
            root.mkdir()
            self._publish(root, _base_account())
            inside = root / "audit.json"
            self.assertEqual(main([str(root), "--output", str(inside)]), 2)
            self.assertFalse(inside.exists())
            existing = parent / "existing.json"
            existing.write_text("sentinel", encoding="utf-8")
            self.assertEqual(main([str(root), "--output", str(existing)]), 2)
            self.assertEqual(existing.read_text(encoding="utf-8"), "sentinel")

    def test_empty_job_manifest_is_never_complete(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            atomic_json(root / "cohort_manifest.json", {
                "scenario": {"horizon_days": 1, "targets": []}, "jobs": [], "committed": {},
                "status": "COMPLETE_WITH_DECLARED_ASSUMPTIONS",
            })
            result = audit_cohort(root)
        self.assertEqual(result["population"]["planned_accounts"], 0)
        self.assertEqual(result["status"], "INCOMPLETE_OR_ERROR_EVIDENCE_AUDIT")

    def test_complete_label_with_unknown_host_state_never_makes_ledger_final(self) -> None:
        account = _base_account()
        account["execution_control"] = {
            "status": "ERROR_HOST_BOUNDARY", "host_state_unknown": True,
            "stopped_at_ms": DAY_MS + 20, "last_verified_at_ms": DAY_MS + 10,
        }
        account["final_state_status"] = "LAST_VERIFIED_BEFORE_HOST_ERROR"
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            self._publish(root, account, stats={"requests": 2, "reference_battles": 2, "model_battles": 0})
            result = audit_cohort(root)
        self.assertEqual(result["status"], "INCOMPLETE_OR_ERROR_EVIDENCE_AUDIT")
        sample = result["profiles"][0]["account_samples"][0]
        self.assertEqual(sample["resource_ledger"]["observed_status"], "PASS")
        self.assertEqual(sample["resource_ledger"]["finality"], "NON_FINAL_ACCOUNT_DO_NOT_INTERPRET_AS_PASS")
        self.assertEqual(sample["milestone_status_effective"]["diamond"], "UNKNOWN")

    def test_delta_one_with_failure_result_is_an_integrity_error_not_completion(self) -> None:
        account = _base_account(days=1)
        account["events"] = [_event(10, "ACTION", delta=1, domain="growth", details={
            "action": "RESOLVE_LEVEL_UP",
            "result": {"ok": False, "supported": True, "authoritative": True, "status": "REJECTED"},
        })]
        account["metrics"] = {"completed_runs": 0, "league_matches_completed": 0}
        account["final_state"] = copy.deepcopy(account["initial_state"])
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            self._publish(root, account)
            result = audit_cohort(root)
        self.assertEqual(result["status"], "INVALID_EVIDENCE_INTEGRITY")
        sample = result["profiles"][0]["account_samples"][0]
        self.assertEqual(sample["action_completions"], {})
        self.assertIn("ACTION:RESOLVE_LEVEL_UP:DELTA1_CONTRADICTS_RESULT", sample["integrity_errors"])

    def test_empirical_model_event_cannot_be_hidden_by_exact_host_account_grade(self) -> None:
        account = _base_account(days=1)
        account["events"] = [_event(10, "EXPEDITION", delta=1, domain="exploration", details={"result": {
            "ok": True, "supported": True, "completed": True, "authoritative": False, "status": "MODELLED",
            "modelTransition": {"schema_version": 1, "kind": "BATTLE_KERNEL", "accounting_method": "AUTHORED_DOMAIN",
                "settlement_applied": True, "outcome_method": "EMPIRICAL_KERNEL", "evidence_level": "PREVIEW",
                "kernel_bank_id": "fixture-bank", "model_version": "fixture-v1"}}})]
        account["metrics"] = {"completed_runs": 1, "league_matches_completed": 0}
        account["fidelity"] = {"evidence_level": "EXACT_HOST", "conditional_on_model": False}
        account["opening_balances"] = {"resources.gold": 0}
        account["final_state"] = copy.deepcopy(account["initial_state"])
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            self._publish(root, account, stats={"requests": 1, "reference_battles": 0, "model_battles": 1})
            result = audit_cohort(root)
        self.assertEqual(result["status"], "INVALID_EVIDENCE_INTEGRITY")
        errors = result["profiles"][0]["account_samples"][0]["integrity_errors"]
        self.assertIn("EMPIRICAL_KERNEL_EVENT_WITHOUT_CONDITIONAL_MODEL_FIDELITY", errors)
        self.assertIn("EMPIRICAL_KERNEL_EVENT_WITH_EXACT_HOST_ACCOUNT_GRADE", errors)

    def test_exact_cache_model_count_is_not_misclassified_as_preview(self) -> None:
        account = _base_account(days=1)
        account["events"] = [_event(10, "EXPEDITION", delta=1, domain="exploration", details={"result": {
            "ok": True, "supported": True, "completed": True, "authoritative": False, "status": "MODELLED",
            "modelTransition": {"schema_version": 1, "kind": "BATTLE_KERNEL", "accounting_method": "AUTHORED_DOMAIN",
                "settlement_applied": True, "outcome_method": "EXACT_CACHE", "evidence_level": "EXACT_HOST",
                "kernel_bank_id": "fixture-bank", "model_version": "fixture-v1"}}})]
        account["metrics"] = {"completed_runs": 1, "league_matches_completed": 0}
        account["fidelity"] = {"evidence_level": "EXACT_HOST", "conditional_on_model": False}
        account["opening_balances"] = {"resources.gold": 0}
        account["final_state"] = copy.deepcopy(account["initial_state"])
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            self._publish(root, account, stats={"requests": 1, "reference_battles": 0, "model_battles": 1})
            result = audit_cohort(root)
        self.assertEqual(result["status"], "COMPLETE_EVIDENCE_AUDIT")
        self.assertEqual(result["battle_counts"]["model_battles"], 1)


if __name__ == "__main__":
    unittest.main()
