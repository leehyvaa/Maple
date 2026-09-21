"""Source objective action boundaries and explicit LIGHT healing input mapping."""
from __future__ import annotations

import unittest
from pathlib import Path

from tools.msw.balance.runtime_adapter import RuntimeAdapter
from tools.msw.balance.player_policies import _plan_auto_heal
from tools.msw.balance.domain_actions import _arguments


class ObjectiveContinuationTests(unittest.TestCase):
    def test_actual_claim_all_and_invalid_choice_rejection(self):
        snapshot = Path(__file__).resolve().parents[1] / "runs/baseline_inputs"
        adapter = RuntimeAdapter(snapshot, {"start_utc_ms": 1789830000000, "runtime": {"fast_json": True}})
        handle = adapter.create_account(73, {"initial_crystals": 0, "monthly_pass": False})
        for kind in ("QUEST", "ACHIEVEMENT"):
            result = adapter.call_action(handle, "CLAIM_ALL_OBJECTIVES", {"objective_kind": kind}, 0)
            self.assertTrue(result.get("ok"), result)
            self.assertEqual(result["source"], "AUTHORED_APPLICATION_HOST")
            self.assertIsInstance(result.get("claimed"), int)
            self.assertIsInstance(result.get("failed"), int)
        before = adapter.export_state(handle)
        rejected = adapter.call_action(handle, "CLAIM_OBJECTIVE_CHOICE", {
            "objective_id": "VALIDATION_MISSING_OBJECTIVE", "choice_id": "VALIDATION_MISSING_CHOICE"}, 0)
        self.assertFalse(rejected.get("ok"))
        self.assertEqual(rejected.get("status"), "REJECTED", rejected)
        after = adapter.export_state(handle)
        self.assertFalse(after["hostStateUnknown"])
        self.assertEqual(before["resources"], after["resources"])
        self.assertEqual(before["inventory"], after["inventory"])
        self.assertIn("quest_progress", after)

    def test_light_heal_policy_and_action_mapping_use_exact_source_kind(self):
        state = {"characters": {"characters": [{"characterId": "c1", "injury": {"severity": "LIGHT"},
                                                  "retired": False, "runLockId": ""}]}, "pending": {}}
        action, delay = _plan_auto_heal(state)
        self.assertIsNotNone(action)
        self.assertIsNone(delay)
        self.assertEqual(action.params["severity"], "LIGHT")
        self.assertEqual(_arguments("START_HEAL", action.params, None, 1, "validation", None)[1], "HEAL_LIGHT")


if __name__ == "__main__":
    unittest.main()
