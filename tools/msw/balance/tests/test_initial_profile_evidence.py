"""Actual initial grants plus negative observation-only fixtures; no player samples."""
from __future__ import annotations

import copy
import unittest
from pathlib import Path

from tools.msw.balance.account_simulator import (
    _configured_action_completed, _profile_setup_evidence, _result_completed,
)
from tools.msw.balance.runtime_adapter import RuntimeAdapter
from tools.msw.balance.tests.test_account_simulator import FakeSnapshot, base_scenario
from tools.msw.balance.tests.test_continuation_integration import run_fake

ROOT = Path(__file__).resolve().parents[1]


def observe(snapshot, before, after, profile, action):
    events, warnings = [], []
    rows = _profile_setup_evidence(snapshot, before, after, profile, action, events, warnings)
    return {r.domain: r.status for r in rows}, events[0]["details"], warnings


class InitialProfileSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adapter = RuntimeAdapter(ROOT / "runs/baseline_inputs", {
            "start_utc_ms": 1789830000000, "runtime": {"fast_json": True},
            "energy_exchange": {"enabled": True, "mode": "SCENARIO_RULE", "crystal_cost": 1,
                                "energy_gain": 100, "evidence": "EXPLICIT_VALIDATION_INPUT"}})

    def test_actual_matrix_and_duplicate_evidence_not_second_grant(self):
        adapter = self.adapter
        amount = int(adapter.snapshot.value("CommerceRuleData", "ruleId",
                                            "MONTHLY_DAILY_CRYSTAL_QUANTITY", "integerValue"))
        self.assertEqual(amount, 2)  # pinned immutable source, not a reporting fallback
        for crystals, monthly in ((0, False), (200, False), (0, True), (200, True)):
            with self.subTest(crystals=crystals, monthly=monthly):
                profile = {"initial_crystals": crystals, "monthly_pass": monthly}
                handle = adapter.create_account(11, profile)
                before = adapter.export_state(handle)
                expected = crystals + (amount if monthly else 0)
                self.assertEqual(before["resources"]["wallet"]["dimension_crystal"], expected)
                evidence = before["initialProfileEvidence"]
                self.assertEqual(evidence["balance_before"], 0)
                self.assertEqual(evidence["balance_after"], expected)
                self.assertEqual(evidence["scenario_initial_crystals"], crystals)
                self.assertEqual(evidence["initial_monthly_daily_crystals"], amount if monthly else 0)
                duplicate = adapter.call_action(handle, "INITIAL_PROFILE", {}, 0)
                self.assertEqual(duplicate["code"], "DUPLICATE")
                self.assertTrue(_configured_action_completed("INITIAL_PROFILE", duplicate))
                self.assertFalse(_result_completed(duplicate), "Scenario ownership is not an authored gameplay outcome")
                after = adapter.export_state(handle)
                self.assertEqual(after, before)
                coverage, details, warnings = observe(adapter.snapshot, before, after, profile, duplicate)
                self.assertEqual(coverage["initial_crystals"], "MEASURED" if crystals or monthly else "NOT_REQUESTED")
                self.assertEqual(details["expected_after"], expected)
                self.assertEqual(warnings, [])
                self.assertTrue(adapter.call_action(handle, "LOGIN", {}, 0)["ok"])
                self.assertEqual(adapter.export_state(handle)["resources"]["wallet"]["dimension_crystal"], expected)

    def test_actual_login_day_absence_and_exact_expiry(self):
        adapter = self.adapter
        handle = adapter.create_account(17, {"initial_crystals": 200, "monthly_pass": True})
        initial = adapter.export_state(handle)
        def balance():
            return adapter.export_state(handle)["resources"]["wallet"]["dimension_crystal"]
        day = 86400000
        self.assertEqual(balance(), 202)
        self.assertTrue(adapter.call_action(handle, "REFRESH_ENERGY", {}, day)["ok"])
        self.assertEqual(balance(), 202, "Offline refresh cannot claim monthly currency")
        grant = adapter.call_action(handle, "LOGIN", {}, day)
        self.assertEqual(grant["monthly_crystals"], 2)
        self.assertEqual(balance(), 204)
        self.assertEqual(adapter.call_action(handle, "LOGIN", {}, day + 1)["monthly_crystals"], 0)
        self.assertEqual(balance(), 204)
        self.assertTrue(adapter.call_action(handle, "REFRESH_ENERGY", {}, 3 * day)["ok"])
        self.assertEqual(balance(), 204)
        self.assertEqual(adapter.call_action(handle, "LOGIN", {}, 3 * day)["monthly_crystals"], 2)
        self.assertEqual(balance(), 206, "Missed days must not accumulate")
        expires_source = initial["resources"]["convenience"]["monthlyPass"]["expiresAtUtcMs"]
        expires_elapsed = expires_source - initial["clock"]["source_utc_ms"]
        self.assertGreater(expires_elapsed, 3 * day)
        expired = adapter.call_action(handle, "LOGIN", {}, expires_elapsed)
        self.assertTrue(expired["ok"], expired)
        self.assertEqual(expired["monthly_crystals"], 0)
        self.assertEqual(balance(), 206)

    def test_explicit_exchange_success_keeps_scenario_classification_and_is_finite(self):
        adapter = self.adapter
        handle = adapter.create_account(11, {"initial_crystals": 1})
        before = adapter.export_state(handle)
        result = adapter.call_action(handle, "ENERGY_EXCHANGE", {"operation_id": "finite-exchange"}, 0)
        self.assertTrue(_configured_action_completed("ENERGY_EXCHANGE", result))
        self.assertFalse(_result_completed(result))
        after = adapter.export_state(handle)
        self.assertEqual(after["resources"]["energy"]["current"], before["resources"]["energy"]["current"] + 100)
        self.assertEqual(after["resources"]["wallet"]["dimension_crystal"], 0)
        repeat = adapter.call_action(handle, "ENERGY_EXCHANGE", {"operation_id": "finite-exchange"}, 0)
        self.assertEqual(repeat["code"], "DUPLICATE")
        self.assertEqual(adapter.export_state(handle), after)
        refused = adapter.call_action(handle, "ENERGY_EXCHANGE", {"operation_id": "another-exchange"}, 0)
        self.assertFalse(_configured_action_completed("ENERGY_EXCHANGE", refused))
        self.assertEqual(adapter.export_state(handle), after)


class InitialProfileNegativeObservationTests(unittest.TestCase):
    def fixture(self):
        # This is deliberately a broken-observation fixture, never a cohort state.
        state = {"resources": {"wallet": {"dimension_crystal": 202},
                  "convenience": {"monthlyPass": {"expiresAtUtcMs": 86400000}}},
                 "initialProfileEvidence": {"balance_before": 0, "balance_after": 202,
                     "scenario_initial_crystals": 200, "initial_monthly_daily_crystals": 2}}
        action = {"ok": True, "supported": True, "status": "OK", "code": "DUPLICATE",
                  "source": "SCENARIO_INITIAL_OR_EXCHANGE", "authoritative": False}
        return state, {"initial_crystals": 200, "monthly_pass": True}, action

    def test_corrupted_capture_is_not_measured_even_when_final_balance_matches(self):
        state, profile, action = self.fixture()
        for field, value in (("scenario_initial_crystals", 199), ("initial_monthly_daily_crystals", 3),
                             ("balance_after", 201)):
            with self.subTest(field=field):
                broken = copy.deepcopy(state)
                broken["initialProfileEvidence"][field] = value
                coverage, details, warnings = observe(FakeSnapshot(), state, broken, profile, action)
                self.assertEqual(coverage["initial_crystals"], "NOT_APPLIED")
                self.assertTrue(details["inconsistent_evidence"])
                self.assertTrue(warnings)

    def test_missing_rule_does_not_use_constant_or_wrong_column(self):
        class WrongSchema(FakeSnapshot):
            TABLES = copy.deepcopy(FakeSnapshot.TABLES)
            TABLES["CommerceRuleData"] = [{"ruleId": "MONTHLY_DAILY_CRYSTAL_QUANTITY", "numberValue": "2"}]
        state, profile, action = self.fixture()
        coverage, details, warnings = observe(WrongSchema(), state, state, profile, action)
        self.assertEqual(coverage["initial_crystals"], "UNKNOWN")
        self.assertIsNone(details["expected_after"])
        self.assertTrue(warnings)
        account = run_fake(base_scenario(initial_crystals=200, monthly_pass=True), snapshot=WrongSchema())["accounts"][0]
        self.assertEqual(account["status"], "INCOMPLETE")
        self.assertEqual(account["metrics"]["completed_runs"], 0)
        self.assertEqual(account["execution_control"]["reason"], "INITIAL_PROFILE_UNVERIFIED")

    def test_duplicate_without_original_capture_is_unknown_not_double_expected(self):
        state, profile, action = self.fixture()
        state.pop("initialProfileEvidence")
        coverage, details, warnings = observe(FakeSnapshot(), state, state, profile, action)
        self.assertEqual(coverage["initial_crystals"], "UNKNOWN")
        self.assertIn("DUPLICATE_WITHOUT_ORIGINAL_GRANT_OBSERVATION", details["missing_evidence"])
        self.assertTrue(warnings)

    def test_host_error_and_non_scenario_non_authoritative_result_never_pass(self):
        _, _, action = self.fixture()
        self.assertFalse(_configured_action_completed("EXPEDITION", action))
        action["status"] = "ERROR_HOST_BOUNDARY"
        self.assertFalse(_configured_action_completed("INITIAL_PROFILE", action))
        self.assertFalse(_configured_action_completed("ENERGY_EXCHANGE", action))


if __name__ == "__main__":
    unittest.main()
