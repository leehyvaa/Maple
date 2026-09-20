"""Synthetic contract negatives; none of these rows is a source battle sample."""
import copy
import unittest
from unittest.mock import patch

from tools.msw.balance.account_simulator import _execution_completed, _result_completed, _safe_result
from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.compare import evaluate_goals
from tools.msw.balance.execution_control import AccountExecutionControl, GuardedAdapter
from tools.msw.balance.fidelity import account_evidence, model_completed
from tools.msw.balance.scenario_schema import validate_scenario
from tools.msw.balance.tests.test_analysis_core import scenario


def modeled():
    return {"ok": True, "supported": True, "completed": True, "authoritative": False,
            "status": "MODELLED", "modelTransition": {
                "schema_version": 1, "kind": "BATTLE_KERNEL", "accounting_method": "AUTHORED_DOMAIN",
                "settlement_applied": True, "outcome_method": "EMPIRICAL_KERNEL",
                "evidence_level": "PREVIEW", "kernel_bank_id": "fixture-bank", "model_version": "fixture-v1"}}


class FidelityTests(unittest.TestCase):
    def test_source_completion_is_not_weakened(self):
        result = modeled()
        self.assertFalse(_result_completed(result))
        self.assertFalse(_execution_completed(result))
        self.assertTrue(_execution_completed(result, allow_model=True))
        self.assertFalse(_execution_completed({"ok": True, "authoritative": False, "status": "OK"}))

    def test_every_model_contract_member_required(self):
        original = modeled()
        for key in original["modelTransition"]:
            value = copy.deepcopy(original)
            del value["modelTransition"][key]
            with self.subTest(field=key):
                self.assertFalse(model_completed(value))
        for key in ("ok", "supported", "completed"):
            value = copy.deepcopy(original); value[key] = 1
            self.assertFalse(model_completed(value))
        value = modeled(); value["modelTransition"]["schema_version"] = True
        self.assertFalse(model_completed(value))

    def test_validation_and_source_failures_are_not_labels_only(self):
        value = modeled(); value["modelTransition"]["evidence_level"] = "VALIDATED_APPROXIMATION"
        self.assertFalse(model_completed(value))
        value["modelTransition"]["validation_id"] = "held-out-fixture"
        self.assertTrue(model_completed(value))
        for field, invalid in (("status", "PAUSED_ONLINE_WINDOW"), ("hostStateUnknown", True), ("supported", False)):
            bad = copy.deepcopy(value); bad[field] = invalid
            self.assertFalse(model_completed(bad))

    def test_provenance_survives_event_projection_and_growth(self):
        source = modeled()
        safe = _safe_result(source)
        self.assertEqual(safe["modelTransition"], source["modelTransition"])
        events = [{"time_ms": 50, "kind": "EXPEDITION", "details": {"result": safe}},
                  {"time_ms": 60, "kind": "ACTION", "details": {"result": {"ok": True, "authoritative": True}}}]
        evidence = account_evidence(events, {"runtime": {"mode": "HYBRID"}})
        self.assertTrue(evidence["conditional_on_model"])
        self.assertEqual(evidence["evidence_level"], "PREVIEW")
        self.assertEqual(evidence["first_modelled_at_ms"], 50)

    def test_schema_defaults_preserve_original_and_reject_ignored_modes(self):
        good = validate_scenario(scenario())
        self.assertNotIn("runtime", good)
        for config in ({"mode": "fast"}, {"mode": "EXACT", "kernel_bank": "bank"},
                       {"mode": "HYBRID", "quality": "certain"},
                       {"mode": "HYBRID", "max_reference_battles": True},
                       {"mode": "HYBRID", "kernel_bank": ""}):
            value = scenario(); value["runtime"] = config
            with self.subTest(config=config), self.assertRaises(InputError):
                validate_scenario(value)
        value = scenario(); value["runtime"] = {"mode": "HYBRID", "quality": "PREVIEW", "max_reference_battles": 0}
        self.assertEqual(validate_scenario(value)["runtime"], value["runtime"])

    def test_budget_stop_is_not_censored_or_host_success(self):
        class Adapter:
            def call_action(self, *args):
                return {"status": "BUDGET_EXHAUSTED", "ok": False, "code": "REFERENCE_BUDGET", "supported": True}
        control = AccountExecutionControl()
        adapter = GuardedAdapter(Adapter(), control)
        adapter.call_action(None, "TEST", {}, 5)
        self.assertTrue(control.halted)
        self.assertEqual(control.status, "BUDGET_EXHAUSTED")
        self.assertFalse(control.host_state_unknown)

    def test_preview_goal_is_not_certified_pass(self):
        report = {"accounts": [{"fidelity": {"conditional_on_model": True}}],
                  "fidelity_manifest": {"accuracy_status": "INSUFFICIENT_VALIDATION"},
                  "summary": {"profiles": [{"profile_id": "free", "metrics": {}, "targets": [
                      {"target_id": "one", "unknown": 0, "p50_days": 1}]}]}}
        goals = {"schema_version": 1, "goals": [{"id": "g", "profile_id": "free", "target_id": "one",
                    "operator": "<=", "value": 2}]}
        result = evaluate_goals(report, goals)[0]
        self.assertEqual(result["value"], 1)
        self.assertEqual(result["conditional_observed_status"], "PASS")
        self.assertEqual(result["status"], "UNVALIDATED")


if __name__ == "__main__":
    unittest.main()
