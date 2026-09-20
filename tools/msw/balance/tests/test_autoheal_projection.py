"""Actual natural injury/heal boundaries; fault injection is a negative only.

No balances, injuries, job states, rewards or source return values are fabricated.
The negative removes a host method after dependency installation to reproduce the
previous post-commit fault; that account is never recovered or included as gameplay.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.msw.balance import domain_actions
from tools.msw.balance.execution_control import AccountExecutionControl, GuardedAdapter
from tools.msw.balance.fast_runtime_adapter import FastRuntimeAdapter
from tools.msw.balance.runtime_adapter import RuntimeAdapter


SNAPSHOT = Path(__file__).resolve().parents[1] / "runs/baseline_inputs"
LOGIN_MS = 32400000
HEAL_MS = 32700000


def _scenario(fast: bool) -> dict:
    runtime = {"max_commands": 256, "fast_json": True, "source_recipe_cache": True}
    if fast:
        runtime.update(mode="BULK_FAST", quality="PREVIEW", max_reference_battles=256)
    return {"start_utc_ms": 1789830000000, "runtime": runtime}


def _characters(state: dict) -> dict:
    rows = state["characters"]["characters"]
    return {row["characterId"]: row for row in rows}


def _jobs(state: dict) -> dict:
    return {key: row for key, row in state["pending"]["lifecycle"]["jobs"].items()
            if isinstance(row, dict)}


def _actual_host(adapter: RuntimeAdapter, handle) -> dict:
    state = adapter._handle_state(handle)
    with adapter._modules.scope():
        g = state.last_case.lua.globals()
        return {"logical": adapter._settlement._current_payloads(g),
                "durable": {str(k): str(v) for k, v in g.cycleRecords.items()}}


class NaturalAutohealProjectionTests(unittest.TestCase):
    def _injured_account(self, fast: bool):
        adapter = (FastRuntimeAdapter if fast else RuntimeAdapter)(SNAPSHOT, _scenario(fast))
        handle = adapter.create_account(11, {"id": "free", "initial_crystals": 0, "monthly_pass": False})
        self.assertTrue(adapter.call_action(handle, "LOGIN", {}, LOGIN_MS)["ok"])
        match = adapter.execute_league_match(handle, "FAST", LOGIN_MS, online_until_ms=HEAL_MS)
        self.assertTrue(match["ok"], match)
        before = adapter.export_state(handle)
        heavy = [row for row in _characters(before).values() if row["injury"]["severity"] == "HEAVY"]
        self.assertEqual(len(heavy), 1, "seed 11 must obtain its injury from the actual league battle")
        self.assertFalse(_jobs(before))
        return adapter, handle, heavy[0]["characterId"]

    def _natural_heal_cycle(self, fast: bool) -> dict:
        adapter, handle, character_id = self._injured_account(fast)
        before = adapter.export_state(handle)
        gold = before["resources"]["gold"]
        params = {"character_id": character_id, "severity": "HEAVY", "operation_id": "natural-heal-start"}
        start = adapter.call_action(handle, "START_HEAL", params, HEAL_MS)
        self.assertTrue(start["ok"], start)
        self.assertTrue(start["authoritative"], start)
        running = adapter.export_state(handle)
        jobs = _jobs(running)
        self.assertEqual(len(jobs), 1)
        job_id, job = next(iter(jobs.items()))
        self.assertEqual(job["state"], "RUNNING")
        self.assertEqual(job["kind"], "HEAL_HEAVY")
        self.assertEqual(job["characterId"], character_id)
        self.assertEqual(job["goldCostSnapshot"], 0)
        self.assertEqual(job["costSnapshot"], {})
        self.assertEqual(running["resources"]["gold"], gold)
        stored = json.loads(_actual_host(adapter, handle)["durable"]["PendingJobs"])
        self.assertEqual(stored["lifecycle"]["jobs"][job_id], job)

        same = adapter.call_action(handle, "START_HEAL", params, HEAL_MS)
        self.assertTrue(same["ok"], same)
        same_state = adapter.export_state(handle)
        self.assertEqual(_jobs(same_state), jobs, "same receipt must not create a second treatment")
        self.assertEqual(same_state["resources"]["gold"], gold)

        busy = adapter.call_action(handle, "START_HEAL", {**params, "operation_id": "different-start"}, HEAL_MS)
        self.assertFalse(busy["ok"], busy)
        self.assertEqual(busy["code"], "CHARACTER_BUSY")
        instant = adapter.call_action(handle, "INSTANT_HEAL", {
            "job_id": job_id, "operation_id": "unaffordable-instant"}, HEAL_MS)
        self.assertGreater(job["instantGoldCost"], gold)
        self.assertFalse(instant["ok"], instant)
        self.assertEqual(instant["code"], "GOLD_LOW")
        rejected = adapter.export_state(handle)
        self.assertEqual(rejected["resources"]["gold"], gold)
        self.assertEqual(_jobs(rejected), jobs)
        self.assertEqual(_characters(rejected)[character_id]["injury"]["severity"], "HEAVY")

        due = HEAL_MS + int(job["completeAtUtcMs"]) - int(job["startedAtUtcMs"])
        self.assertGreater(due, HEAL_MS)
        early_query = adapter.call_action(handle, "GET_LIFECYCLE", {}, due - 1)
        self.assertTrue(early_query["ok"], early_query)
        self.assertEqual(_jobs(adapter.export_state(handle))[job_id]["state"], "RUNNING")
        early_claim = adapter.call_action(handle, "CLAIM_LIFECYCLE_JOB", {
            "job_id": job_id, "operation_id": "natural-heal-claim"}, due - 1)
        self.assertFalse(early_claim["ok"], early_claim)
        self.assertEqual(early_claim["code"], "JOB_NOT_READY")
        self.assertEqual(_characters(adapter.export_state(handle))[character_id]["injury"]["severity"], "HEAVY")

        ready = adapter.call_action(handle, "GET_LIFECYCLE", {}, due)
        self.assertTrue(ready["ok"], ready)
        self.assertEqual(_jobs(adapter.export_state(handle))[job_id]["state"], "READY")
        durable_ready = json.loads(_actual_host(adapter, handle)["durable"]["PendingJobs"])
        self.assertEqual(durable_ready["lifecycle"]["jobs"][job_id]["state"], "READY")
        claim = adapter.call_action(handle, "CLAIM_LIFECYCLE_JOB", {
            "job_id": job_id, "operation_id": "natural-heal-claim"}, due)
        self.assertTrue(claim["ok"], claim)
        healed = adapter.export_state(handle)
        self.assertEqual(_jobs(healed)[job_id]["state"], "CLAIMED")
        self.assertEqual(_characters(healed)[character_id]["injury"]["severity"], "NONE")
        self.assertEqual(healed["resources"]["gold"], gold)
        claimed_logical = {k: json.loads(v) for k, v in adapter._handle_state(handle).logical.items()}
        for op in ("natural-heal-claim", "different-claim-after-completion"):
            duplicate = adapter.call_action(handle, "CLAIM_LIFECYCLE_JOB", {
                "job_id": job_id, "operation_id": op}, due)
            self.assertTrue(duplicate["ok"], duplicate)
            self.assertEqual({k: json.loads(v) for k, v in adapter._handle_state(handle).logical.items()},
                             claimed_logical, "a second claim must not mutate any of the 13 domains")

        resumed = adapter.execute_expedition(handle, "DUN_LOW_FOREST", "FAST", due + 1,
                                             online_until_ms=due + 600001)
        self.assertTrue(resumed["ok"], resumed)
        self.assertTrue(resumed["completed"], resumed)
        self.assertFalse(adapter._handle_state(handle).host_state_unknown)
        return {"logical": {k: json.loads(v) for k, v in adapter._handle_state(handle).logical.items()},
                "terminal": resumed["terminal"], "ready_at_ms": due,
                "guid_counter": adapter._handle_state(handle).engine_context["guidCounter"]}

    def test_natural_heal_deadline_duplicates_and_redispatch_match_exact(self):
        """Actual seed/profile inputs; no injected resources, injuries or jobs."""
        exact = self._natural_heal_cycle(False)
        light = self._natural_heal_cycle(True)
        self.assertEqual(len(exact["logical"]), 13)
        self.assertEqual(light, exact)

    def test_post_commit_projection_fault_poison_preserves_only_last_verified(self):
        """SYNTHETIC_DEPENDENCY_FAULT_ONLY; never a natural successful account."""
        raw, handle, character_id = self._injured_account(True)
        control = AccountExecutionControl()
        guarded = GuardedAdapter(raw, control)
        verified = guarded.export_state(handle)
        verified_logical = dict(raw._handle_state(handle).logical)
        before = _actual_host(raw, handle)
        original_install = domain_actions._install_action_dependencies

        def remove_projection_after_real_install(adapter, case, application):
            original_install(adapter, case, application)
            if application == "FacilityJobApplicationLogic":
                # Recreate only the absent host method, not a fabricated game result.
                case.lua.globals()._PlayerDBManagerComponent.BuildClientSnapshotJson = None

        params = {"character_id": character_id, "severity": "HEAVY", "operation_id": "fault-heal-start"}
        with patch.object(domain_actions, "_install_action_dependencies", remove_projection_after_real_install):
            failed = guarded.call_action(handle, "START_HEAL", params, HEAL_MS)
        self.assertEqual(failed["status"], "ERROR_HOST_BOUNDARY")
        self.assertEqual(failed["failureMethod"], "BuildClientSnapshotJson")
        self.assertFalse(failed["statePreserved"])
        self.assertTrue(raw._handle_state(handle).host_state_unknown)
        self.assertTrue(control.host_state_unknown)
        actual = _actual_host(raw, handle)
        self.assertNotEqual(before["durable"]["PendingJobs"], actual["durable"]["PendingJobs"])
        committed = json.loads(actual["durable"]["PendingJobs"])["lifecycle"]
        self.assertTrue(committed["appliedOps"]["fault-heal-start"])
        self.assertEqual(committed["jobs"]["JOB_1"]["state"], "RUNNING")
        self.assertEqual(json.loads(actual["durable"]["Resources"])["gold"], verified["resources"]["gold"])
        self.assertEqual(raw._handle_state(handle).logical, verified_logical)
        observed = guarded.export_state(handle)
        self.assertEqual(observed["observation_status"], "LAST_VERIFIED_BEFORE_HOST_ERROR")
        self.assertEqual(observed["pending"], verified["pending"])
        self.assertFalse(_jobs(observed), "last verified observation must not claim post-error authority")
        self.assertEqual(guarded.call_action(handle, "START_HEAL", params, HEAL_MS)["code"],
                         "ACCOUNT_EXECUTION_STOPPED")
        self.assertEqual(raw.call_action(handle, "START_HEAL", params, HEAL_MS)["code"],
                         "ACCOUNT_HOST_STATE_UNKNOWN")
        self.assertEqual(raw.execute_expedition(handle, "DUN_LOW_FOREST", "FAST", HEAL_MS)["code"],
                         "ACCOUNT_HOST_STATE_UNKNOWN")
        self.assertEqual(_actual_host(raw, handle), actual, "all poison gates must block before another source mutation")


if __name__ == "__main__":
    unittest.main()
