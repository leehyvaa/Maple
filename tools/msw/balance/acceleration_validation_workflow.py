"""Bounded real-source vertical integration, not W2/W3 or model-accuracy acceptance.

Collect natural battles, freeze once, reuse them in the existing account loop,
then compare process-count and committed-account recovery. Never modify an
account's inventory, level, pending job, reward or source catalog to make it pass.
"""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from .catalog_snapshot import CatalogSnapshot, InputError, read_json
from .cohort_runner import atomic_json, verify_commit
from .report import tool_hashes

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[2]


def _command(output: Path, steps: list[dict[str, Any]], name: str, arguments: list[str],
             expected_exit: int = 0) -> None:
    command = [sys.executable, "-B", "-X", "utf8", "-m", "tools.msw.balance", *arguments]
    started = time.perf_counter()
    with (output / (name + ".log")).open("x", encoding="utf-8") as log:
        process = subprocess.run(command, cwd=PROJECT, stdout=log, stderr=subprocess.STDOUT,
                                 encoding="utf-8", errors="replace", check=False)
    steps.append({"name": name, "command": command, "exit_code": process.returncode,
                  "expected_exit": expected_exit, "wall_seconds": time.perf_counter() - started})
    atomic_json(output / "workflow_progress.json", {"status": "RUNNING", "steps": steps})
    if process.returncode != expected_exit:
        raise InputError(f"{name} exited {process.returncode}; see its recorded log")


def _accounts(output: Path, manifest: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for descriptor in manifest["committed"].values():
        if descriptor.get("status") != "COMPLETE" or not descriptor.get("directory"):
            raise InputError("Natural integration contains an incomplete or missing account")
        verify_commit(output, descriptor)
        result.append(read_json(output / descriptor["directory"] / "account.json"))
    return result


def run_validation(output: Path, *, snapshot_root: Path = ROOT / "runs/baseline_inputs") -> dict[str, Any]:
    from .__main__ import new_output
    output = new_output(output)
    output.mkdir(parents=True, exist_ok=True)
    snapshot = CatalogSnapshot(snapshot_root)
    snapshot.verify()
    original_tools = tool_hashes()
    steps: list[dict[str, Any]] = []
    start = time.perf_counter()
    try:
        source_scenario = read_json(ROOT / "scenarios/acceleration_vertical.json")
        source_path = output / "source_scenario.json"
        atomic_json(source_path, source_scenario)
        _command(output, steps, "01_precompute", ["battle-precompute", "--snapshot", str(snapshot.root),
            "--scenario", str(source_path), "--out", str(output / "precompute")])
        bank = read_json(output / "precompute/kernel_manifest.json")
        if bank["status"] != "COLLECTED_NOT_VALIDATED" or bank["logical_expedition_count"] < 2:
            raise InputError("Natural collector did not finish two connected original settlements")
        bank_path = (output / "precompute" / bank["kernel_bank"]).resolve()
        fast = copy.deepcopy(source_scenario)
        fast["runtime"].update(mode="BULK_FAST", quality="VALIDATED", kernel_bank=str(bank_path))
        fast_path = output / "frozen_scenario.json"
        atomic_json(fast_path, fast)
        _command(output, steps, "02_frozen_account", ["cohort", "--snapshot", str(snapshot.root),
            "--scenario", str(fast_path), "--out", str(output / "frozen_account"), "--workers", "1"])
        frozen = read_json(output / "frozen_account/cohort_manifest.json")
        frozen_accounts = _accounts(output / "frozen_account", frozen)
        frozen_perf = read_json(output / "frozen_account/performance.json")
        if frozen["logical_expedition_count"] < 2 or frozen_perf["kernel_reuses"] < 1:
            raise InputError("Frozen bank was not actually reused in connected account expeditions")
        if frozen_perf["reference_battle_calls"] != 0:
            raise InputError("Same input frozen replay required unexpected new source battles")
        source_accounts = read_json(output / "precompute/source_accounts/report.json")["accounts"]
        if len(source_accounts) != len(frozen_accounts):
            raise InputError("Source/frozen account populations differ")
        from .reproducibility import semantic_value
        for left, right in zip(source_accounts, frozen_accounts):
            for field in ("initial_state", "final_state", "milestones", "milestone_status", "daily"):
                if semantic_value(left.get(field)) != semantic_value(right.get(field)):
                    raise InputError("Source/frozen connected account differs: " + field)
            if right["resource_ledger"]["status"] != "PASS":
                raise InputError("Frozen account resource conservation failed")
        # Independent replicas exercise both frozen hits and unsupported-cell source fallback.
        parity = read_json(ROOT / "scenarios/acceleration_worker_parity.json")
        parity["runtime"].update(mode="BULK_FAST", quality="VALIDATED", kernel_bank=str(bank_path))
        parity_path = output / "worker_scenario.json"
        atomic_json(parity_path, parity)
        common = ["cohort", "--snapshot", str(snapshot.root), "--scenario", str(parity_path)]
        recovered_path = output / "recovered"
        _command(output, steps, "03_partial", [*common, "--out", str(recovered_path),
            "--workers", "1", "--max-accounts", "1"], expected_exit=4)
        partial = read_json(recovered_path / "cohort_manifest.json")
        if partial["finished_accounts"] != 1 or partial["status"] != "PAUSED_COHORT_WORK_BUDGET":
            raise InputError("Explicit cohort work boundary was not observed")
        atomic_json(output / "recovery_parent_before_chaos.json", partial)
        first_commit = copy.deepcopy(partial["committed"])
        # Simulate only the manifest crash window. Game state/shard content stays immutable.
        partial["committed"] = {}
        partial["chaos_validation"] = "SHARD_COMMIT_BEFORE_PARENT_MANIFEST_ONLY"
        atomic_json(recovered_path / "cohort_manifest.json", partial)
        _command(output, steps, "04_resume", [*common, "--out", str(recovered_path), "--workers", "1", "--resume"])
        recovered = read_json(recovered_path / "cohort_manifest.json")
        _accounts(recovered_path, recovered)
        for key, row in first_commit.items():
            if recovered["committed"].get(key) != row:
                raise InputError("Recovery replaced or repeated an already committed account")
        parallel_path = output / "parallel"
        _command(output, steps, "05_parallel", [*common, "--out", str(parallel_path), "--workers", "2"])
        parallel = read_json(parallel_path / "cohort_manifest.json")
        _accounts(parallel_path, parallel)
        hashes = lambda value: {key: row["semantic_sha256"] for key, row in value["committed"].items()}
        if hashes(recovered) != hashes(parallel):
            raise InputError("Worker count or committed-account recovery changed semantic account results")
        if original_tools != tool_hashes():
            raise InputError("Analysis code changed during integration validation")
        snapshot.verify()
        result = {"schema_version": 1, "status": "PASS_BOUNDED_ACCELERATION_INTEGRATION",
                  "snapshot_id": snapshot.snapshot_id, "tool_source_hashes": original_tools,
                  "kernel_bank_id": bank["kernel_bank_id"], "steps": steps,
                  "source_precompute_expeditions": bank["logical_expedition_count"],
                  "frozen_account_expeditions": frozen["logical_expedition_count"],
                  "frozen_battle_reuses": frozen_perf["kernel_reuses"],
                  "frozen_reference_battle_calls": frozen_perf["reference_battle_calls"],
                  "account_state_daily_milestones_equal": True,
                  "resource_conservation": "PASS",
                  "worker_1_resume_worker_2_hashes_equal": True,
                  "replica_semantic_hashes": hashes(parallel),
                  "resume_scope": "COMMITTED_ACCOUNTS_AND_PARENT_MANIFEST_CRASH_WINDOW",
                  "mid_account_native_resume": "NOT_IMPLEMENTED",
                  "independent_empirical_accuracy": "NOT_EVALUATED",
                  "warm_10x_acceptance": "NOT_EVALUATED",
                  "W2_W3_acceptance": "NOT_RUN",
                  "total_wall_seconds": time.perf_counter() - start}
        atomic_json(output / "workflow_result.json", result)
        return result
    except Exception as exc:
        atomic_json(output / "workflow_result.json", {"status": "FAILED_BOUNDED_ACCELERATION_INTEGRATION",
            "type": type(exc).__name__, "reason": str(exc), "steps": steps,
            "total_wall_seconds": time.perf_counter() - start})
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--snapshot", default=str(ROOT / "runs/baseline_inputs"))
    arguments = parser.parse_args(argv)
    try:
        result = run_validation(Path(arguments.out), snapshot_root=Path(arguments.snapshot))
        print(result["status"])
        return 0
    except (InputError, ValueError, OSError, RuntimeError) as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
