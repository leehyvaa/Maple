"""Actual connected branch coverage under a labelled diagnostic catalog overlay."""
from __future__ import annotations

import collections
import unittest
from pathlib import Path

from tools.msw.balance.account_simulator import simulate
from tools.msw.balance.catalog_snapshot import CatalogSnapshot, read_json, write_json
from tools.msw.balance.report import sanitized
from tools.msw.balance.resource_ledger import account_ledger
from tools.msw.balance.scenario_schema import validate_scenario

ROOT = Path(__file__).resolve().parents[1]


class ActualGrowthBranchTests(unittest.TestCase):
    def test_source_rewards_drive_level_skill_promotion_and_next_dungeon(self):
        snapshot_path = ROOT / "runs/continuation_growth_branch_inputs_01"
        if not snapshot_path.exists():
            CatalogSnapshot(ROOT / "runs/baseline_inputs").apply_overlay(
                read_json(ROOT / "scenarios/continuation_growth_branch_overlay.json"), snapshot_path)
        snapshot = CatalogSnapshot(snapshot_path)
        scenario = validate_scenario(read_json(ROOT / "scenarios/continuation_growth_branch.json"), snapshot)
        result = simulate(snapshot, scenario)
        account = result["accounts"][0]
        counts = collections.Counter(e.get("details", {}).get("action") for e in account["events"]
                                     if e["kind"] == "ACTION" and e.get("details", {}).get("result", {}).get("ok"))
        dungeons = sorted({e["resource_id"] for e in account["events"] if e["kind"] == "EXPEDITION" and e["delta"] == 1})
        ledger = account_ledger(account)
        target = ROOT / "runs/continuation_growth_branch_diagnostic.json"
        counter = 1
        while target.exists():
            counter += 1
            target = target.with_name(f"continuation_growth_branch_diagnostic_{counter}.json")
        write_json(target, sanitized({"classification": "DIAGNOSTIC_OVERLAY_NOT_CURRENT_BALANCE_COHORT",
                    "snapshot_id": snapshot.snapshot_id, "account": account, "source_action_counts": dict(counts),
                    "settled_dungeons": dungeons, "ledger": ledger}))
        boundaries = [e.get("details", {}).get("result") for e in account["events"]
                      if e.get("details", {}).get("result", {}).get("status") == "ERROR_HOST_BOUNDARY"]
        self.assertEqual(account["status"], "COMPLETE", {"control": account["execution_control"], "boundaries": boundaries})
        self.assertEqual(ledger["status"], "PASS", ledger["reconciliation"])
        self.assertGreater(counts["RESOLVE_LEVEL_UP"], 0)
        self.assertGreater(counts["RESOLVE_SKILL_CHOICE"], 0)
        self.assertGreater(counts["START_PROMOTION"], 0)
        self.assertGreater(len(dungeons), 1)


if __name__ == "__main__":
    unittest.main()
