"""Synthetic negative replay/validation cases; never growth population samples."""
import copy
import unittest

from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.reproducibility import paired_input_contract, verify_repeated_baseline
from tools.msw.balance.validation_workflow import audit_report, observed_state_changed


def report():
    return {"snapshot_id": "source-a", "scenario_hash": "scenario-a",
            "input_provenance": {"kind": "BASELINE", "parent_snapshot_id": None},
            "execution": {"tool_source_hashes": {"simulator.py": "hash-a"}},
            "accounts": [{"profile_id": "fixture", "seed": 11, "status": "COMPLETE",
                          "initial_state": {"snapshotId": "source-a", "resources": {"crystals": 202}},
                          "final_state": {"hostStateUnknown": False, "sockets": [{"tier": "T3"}]},
                          "events": [{"kind": "ACTION", "delta": 1, "details": {"host_timing_ms": {"total": 1}, "source_timing": 2000}}],
                          "milestone_status": {"target": "CENSORED"},
                          "coverage": [{"domain": "initial_crystals", "status": "MEASURED"},
                                       {"domain": "monthly_pass", "status": "MEASURED"}],
                          "resource_ledger": {"status": "PASS"}}]}


class ReplayTests(unittest.TestCase):
    def test_host_time_is_excluded_but_actual_source_time_is_not(self):
        baseline = report()
        repeated = copy.deepcopy(baseline)
        repeated["accounts"][0]["events"][0]["details"]["host_timing_ms"]["total"] = 9999
        self.assertEqual(verify_repeated_baseline(baseline, repeated)["status"], "PASS_IDENTICAL_BASELINE_REPLAY")
        repeated["accounts"][0]["events"][0]["details"]["source_timing"] = 4000
        result = verify_repeated_baseline(baseline, repeated)
        self.assertEqual(result["status"], "FAIL_NONDETERMINISTIC_BASELINE")
        self.assertIn("source_timing", result["accounts"][0]["first_difference"])

    def test_build_changes_are_not_excluded_as_rng_noise(self):
        baseline = report()
        changed = copy.deepcopy(baseline)
        changed["accounts"][0]["final_state"]["sockets"][0]["tier"] = "T2"
        self.assertEqual(verify_repeated_baseline(baseline, changed)["status"], "FAIL_NONDETERMINISTIC_BASELINE")

    def test_overlay_requires_same_meaningful_initial_state(self):
        baseline = report()
        candidate = copy.deepcopy(baseline)
        candidate["snapshot_id"] = "source-b"
        candidate["input_provenance"] = {"kind": "OVERLAY", "parent_snapshot_id": "source-a"}
        candidate["accounts"][0]["initial_state"]["snapshotId"] = "source-b"
        self.assertTrue(paired_input_contract(baseline, candidate)["same_initial_states"])
        candidate["accounts"][0]["initial_state"]["resources"]["crystals"] += 1
        with self.assertRaisesRegex(InputError, "initial state"):
            paired_input_contract(baseline, candidate)

    def test_same_seed_cannot_hide_missing_tool_or_snapshot_relationship(self):
        baseline = report()
        for bad in ("tools", "parent", "initial", "scenario"):
            candidate = copy.deepcopy(baseline)
            if bad == "tools": candidate["execution"]["tool_source_hashes"] = {}
            if bad == "parent": candidate["snapshot_id"] = "unrelated"
            if bad == "initial": candidate["accounts"][0].pop("initial_state")
            if bad == "scenario": candidate["scenario_hash"] = "different"
            with self.subTest(bad=bad), self.assertRaises(InputError):
                paired_input_contract(baseline, candidate)

    def test_completed_account_and_ledger_do_not_hide_unknown_initial_grant(self):
        good = report()
        self.assertTrue(all(audit_report(good).values()), "Ordinary CENSORED is not an execution failure")
        good["accounts"][0]["coverage"][0]["status"] = "UNKNOWN"
        self.assertFalse(audit_report(good)["required_initial_evidence"])
        self.assertFalse(all(audit_report(good).values()))
        self.assertFalse(all(audit_report({"accounts": []}).values()))

    def test_actual_string_slot_change_counts_even_when_numeric_delta_is_zero(self):
        # Exact shape of the recorded source RESOLVE_SKILL_CHOICE transition.
        event = {"kind": "STATE_DELTA", "delta": 0, "reason": "RESOLVE_SKILL_CHOICE",
                 "resource_id": "characters.characters.char-guardian.skillSlots.slot1",
                 "details": {"before": "", "after": "SK_SLOT_04"}}
        self.assertTrue(observed_state_changed(event))
        event["details"]["before"] = "SK_SLOT_04"
        self.assertFalse(observed_state_changed(event))
        event["details"] = {"before": 1, "after": True}
        self.assertTrue(observed_state_changed(event), "JSON type changes are not silently conflated")

    def test_source_mutation_requires_before_and_after_not_success_or_claimed_delta(self):
        for event in ({"kind": "ACTION", "delta": 1, "details": {"before": "", "after": "SK_SLOT_04"}},
                      {"kind": "STATE_DELTA", "delta": 1},
                      {"kind": "STATE_DELTA", "delta": 1, "details": {"before": 0}},
                      {"kind": "STATE_DELTA", "delta": 1, "details": {"before": 0, "after": 0}}):
            with self.subTest(event=event):
                self.assertFalse(observed_state_changed(event))


if __name__ == "__main__":
    unittest.main()
