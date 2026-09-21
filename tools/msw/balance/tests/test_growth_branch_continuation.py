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
        expeditions = [e for e in account["events"] if e["kind"] == "EXPEDITION" and e["delta"] == 1]
        dungeons = sorted({e["resource_id"] for e in expeditions})
        state_deltas = [e for e in account["events"] if e["kind"] == "STATE_DELTA"]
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
        self.assertGreaterEqual(len(expeditions), 2)
        for event in expeditions:
            result = event.get("details", {}).get("result", {})
            self.assertTrue(event.get("source"), event)
            self.assertIn(result.get("status"), {"OK", "COMPLETE", "SUCCESS"}, result)

        level_paths = {
            e["resource_id"] for e in state_deltas
            if e.get("reason") == "EXPEDITION"
            and e["resource_id"].startswith("characters.characters.")
            and e["resource_id"].endswith(".level")
            and e.get("details", {}).get("before") == 1
            and e.get("details", {}).get("after") == 10
        }
        self.assertEqual(len(level_paths), 3, level_paths)
        self.assertTrue(any(
            e.get("reason") == "EXPEDITION" and e["resource_id"] == "resources.gold" and e["delta"] >= 5000
            for e in state_deltas
        ))
        self.assertTrue(any(
            e.get("reason") == "RESOLVE_SKILL_CHOICE" and ".skillSlots." in e["resource_id"]
            and not e.get("details", {}).get("before") and e.get("details", {}).get("after")
            for e in state_deltas
        ))
        self.assertTrue(any(
            e.get("reason") == "START_PROMOTION" and e["resource_id"] == "resources.gold" and e["delta"] == -5000
            for e in state_deltas
        ))
        promotion_deltas = [
            e for e in state_deltas
            if e.get("reason") == "CLAIM_LIFECYCLE_JOB" and e["resource_id"].endswith(".promotion")
            and e.get("details", {}).get("before") == 0 and e.get("details", {}).get("after") == 1
        ]
        self.assertGreaterEqual(len(promotion_deltas), 1, promotion_deltas)
        selection_reasons = [e.get("reason") for e in account["events"] if e["kind"] == "DUNGEON_SELECTION"]
        self.assertIn("FRONTIER_ADVANCE_OBSERVED_CLEAR_RATE", selection_reasons)
        self.assertGreater(len(dungeons), 1)
        self.assertFalse(any(
            e["kind"] == "DELAY" and e.get("reason") == "PROMOTION_EXPEDITION_RESERVE"
            for e in account["events"]
        ))


if __name__ == "__main__":
    unittest.main()
