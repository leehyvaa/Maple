"""Reproducible bounded end-to-end analysis workflow (never writes game data).

Run after freezing balance implementation files. These tiny cohorts establish
integration evidence, not precision of a population or a diamond progression date.
"""
from __future__ import annotations

import argparse
import collections
import time
from pathlib import Path

from .__main__ import new_output, run_once
from .agent_interface import create_pack
from .catalog_snapshot import CatalogSnapshot, read_json, write_json
from .compare import compare_reports, write_comparison
from .report import tool_hashes
from .search import run_sweep

ROOT = Path(__file__).resolve().parent


def _observations(report: dict) -> dict:
    return {"status": report["status"], "snapshot_id": report["snapshot_id"],
            "scenario_hash": report["scenario_hash"],
            "host_elapsed_seconds": report["execution"]["host_elapsed_seconds"],
            "accounts": [{"profile_id": a["profile_id"], "seed": a["seed"], "status": a["status"],
                          "completed_runs": a["metrics"].get("completed_runs"),
                          "in_progress": a["metrics"].get("in_progress_activities"),
                          "ledger": a.get("resource_ledger", {}).get("status"),
                          "control": a.get("execution_control"),
                          "target_status": a.get("milestone_status")}
                         for a in report["accounts"]]}


def run_workflow(output: Path) -> dict:
    before = tool_hashes()
    started = time.perf_counter()
    baseline_inputs = CatalogSnapshot(ROOT / "runs/baseline_inputs")
    scenarios = ROOT / "scenarios"
    scenario = read_json(scenarios / "validation_profiles.json")
    results = {"status": "RUNNING", "scope": "BOUNDED_HOST_INTEGRATION_NOT_POPULATION_VALIDATION",
               "original_snapshot_id": baseline_inputs.snapshot_id, "tool_source_hashes": before,
               "phases": {}, "checks": {}}

    def record(name: str, value: dict) -> None:
        results["phases"][name] = value
        write_json(output / "workflow_progress.json", results)
        print(f"{name}: {value.get('status', 'RECORDED')}", flush=True)

    baseline = run_once(baseline_inputs, scenario, new_output(output / "baseline"))
    record("baseline", _observations(baseline))
    candidate_inputs = baseline_inputs.apply_overlay(read_json(scenarios / "continuation_energy_overlay.json"),
                                                      new_output(output / "candidate_inputs"))
    candidate = run_once(candidate_inputs, scenario, new_output(output / "candidate"))
    record("candidate", _observations(candidate))
    comparison = compare_reports(baseline, candidate, read_json(scenarios / "continuation_goals.json"))
    write_comparison(comparison, new_output(output / "comparison"))
    record("comparison", {"status": comparison["status"], "paired_accounts": comparison["paired_accounts"],
                          "candidate_goals": comparison["candidate_goals"]})
    intent = (scenarios / "continuation_intent.txt").read_text(encoding="utf-8-sig")
    pack = create_pack(baseline_inputs, baseline, intent, new_output(output / "agent_pack"))
    record("agent_pack", pack)

    sweep = run_sweep(baseline_inputs, read_json(scenarios / "continuation_sweep_account.json"),
                      read_json(scenarios / "continuation_sweep.json"), new_output(output / "sweep"), run_once)
    record("bounded_sweep", sweep)

    # Deliberately separate diagnostic rule changes from unchanged-input cohorts.
    branch_inputs = baseline_inputs.apply_overlay(read_json(scenarios / "continuation_growth_branch_overlay.json"),
                                                   new_output(output / "branch_validation_inputs"))
    branch = run_once(branch_inputs, read_json(scenarios / "continuation_growth_branch.json"),
                      new_output(output / "branch_validation"))
    successful_actions = collections.Counter()
    selected_dungeons = set()
    state_deltas = collections.Counter()
    for account in branch["accounts"]:
        for event in account["events"]:
            details = event.get("details", {})
            if event["kind"] == "ACTION" and details.get("result", {}).get("ok") is True:
                successful_actions[details.get("action", "UNKNOWN")] += 1
            if event["kind"] == "EXPEDITION" and event.get("delta") == 1:
                selected_dungeons.add(event["resource_id"])
            if event["kind"] == "STATE_DELTA" and event.get("delta"):
                state_deltas[event.get("reason", "UNKNOWN")] += 1
    branch_observations = {**_observations(branch), "classification": "ANALYSIS_OVERLAY_BRANCH_VALIDATION_ONLY",
                           "successful_source_actions": dict(successful_actions),
                           "nonempty_state_deltas_by_action": dict(state_deltas),
                           "actual_settled_dungeons": sorted(selected_dungeons)}
    record("branch_validation", branch_observations)
    write_json(output / "branch_validation" / "branch_evidence.json", branch_observations)

    all_core_accounts = baseline["accounts"] + candidate["accounts"]
    checks = {
        "core_accounts_completed": all(a["status"] == "COMPLETE" for a in all_core_accounts),
        "core_ledgers_reconciled": all(a.get("resource_ledger", {}).get("status") == "PASS" for a in all_core_accounts),
        "paired_tool_hashes_equal": baseline["execution"]["tool_source_hashes"] == candidate["execution"]["tool_source_hashes"],
        "explicit_candidate_goals_pass": all(g["status"] == "PASS" for g in comparison["candidate_goals"]),
        "two_candidate_sweep_executed": len(sweep["candidates"]) == 2 and all(c["status"] == "FEASIBLE" for c in sweep["candidates"]),
        "branch_account_completed": all(a["status"] == "COMPLETE" for a in branch["accounts"]),
        "branch_source_levelup_nonempty": successful_actions["RESOLVE_LEVEL_UP"] > 0 and state_deltas["RESOLVE_LEVEL_UP"] > 0,
        "branch_source_skillchoice_nonempty": successful_actions["RESOLVE_SKILL_CHOICE"] > 0 and state_deltas["RESOLVE_SKILL_CHOICE"] > 0,
        "branch_source_promotion_nonempty": successful_actions["START_PROMOTION"] > 0 and state_deltas["START_PROMOTION"] > 0,
        "branch_multiple_actual_dungeons": len(selected_dungeons) > 1,
    }
    baseline_inputs.verify()
    checks["code_remained_frozen"] = before == tool_hashes()
    results.update({"checks": checks,
                    "status": "PASS_BOUNDED_INTEGRATION" if all(checks.values()) else "FAIL_OR_UNEXERCISED_BOUNDARY",
                    "host_elapsed_seconds": time.perf_counter() - started,
                    "limitations": ["One seeded account per profile; not a reliable population P90 estimate.",
                                    "Human timing and paid-currency prices are not measured.",
                                    "No full season, playoff or diamond route is asserted by this workflow.",
                                    "Accelerated branch input is not a current-balance or player cohort.",
                                    "Net state changes do not establish gross intra-action resource transfers."]})
    write_json(output / "workflow_result.json", results)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    output = new_output(args.out)
    try:
        result = run_workflow(output)
    except Exception as exc:
        write_json(output / "workflow_failure.json", {"status": "FAILED_NO_OVERALL_ESTIMATE", "type": type(exc).__name__,
                                                      "detail": str(exc)[:2000]})
        raise
    print(result["status"], flush=True)
    return 0 if result["status"] == "PASS_BOUNDED_INTEGRATION" else 4


if __name__ == "__main__":
    raise SystemExit(main())
