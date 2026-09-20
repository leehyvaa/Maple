"""Connected account-loop regression using unchanged frozen game input.

This host regression is not a population sample or measured human playtime.
"""
from __future__ import annotations

import copy
import unittest
from pathlib import Path

from tools.msw.balance.account_simulator import simulate
from tools.msw.balance.catalog_snapshot import CatalogSnapshot, read_json
from tools.msw.balance.scenario_schema import validate_scenario
from tools.msw.balance.resource_ledger import account_ledger


ROOT = Path(__file__).resolve().parents[1]


class AuthoredAccountContinuation(unittest.TestCase):
    def test_actual_main_loop_endowment_run_and_closing_balances(self):
        snapshot = CatalogSnapshot(ROOT / "runs/baseline_inputs")
        scenario = read_json(ROOT / "scenarios/validation_profiles.json")
        scenario["profiles"] = [copy.deepcopy(scenario["profiles"][1])]
        scenario["targets"] = [scenario["targets"][0], scenario["targets"][1]]
        scenario["runtime"]["fast_json"] = True
        scenario = validate_scenario(scenario, snapshot)
        result = simulate(snapshot, scenario)
        account = result["accounts"][0]
        self.assertEqual(account["status"], "COMPLETE", account.get("execution_control"))
        self.assertEqual(account["metrics"]["run_attempts"], 1)
        self.assertEqual(account["metrics"]["completed_runs"], 1)
        self.assertTrue(any(e["kind"] == "DUNGEON_SELECTION" for e in account["events"]))
        self.assertFalse(any(e["reason"] == "NOT_APPLIED" for e in account["events"]))
        self.assertEqual({c["domain"]: c["status"] for c in account["coverage"]
                          if c["domain"] in {"initial_crystals", "monthly_pass"}},
                         {"initial_crystals": "MEASURED", "monthly_pass": "MEASURED"})
        self.assertEqual(account["initial_state"]["resources"]["wallet"]["dimension_crystal"], 22)
        self.assertFalse(any("could not be applied" in warning for warning in account["warnings"]))
        ledger = account_ledger(account)
        self.assertEqual(ledger["status"], "PASS", ledger["reconciliation"])
        self.assertEqual(account["metrics"]["in_progress_activities"], 0)
        snapshot.verify()


if __name__ == "__main__":
    unittest.main()
