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
from .catalog_snapshot import CatalogSnapshot, canonical, read_json, write_json
from .compare import compare_reports, write_comparison
from .report import tool_hashes
from .search import run_sweep
from .reproducibility import verify_repeated_baseline, fingerprint

ROOT = Path(__file__).resolve().parent


def observed_state_changed(event: dict) -> bool:
    """A changed skill ID has numeric delta=0, but is a real state mutation.

    Require actual before/after observations, not an action count or a claimed
    numeric delta. Canonical JSON also distinguishes absent/null from zero and
    booleans from numerically equal integers without inventing economic flows.
    """
    details = event.get("details")
    return (event.get("kind") == "STATE_DELTA" and isinstance(details, dict)
            and "before" in details and "after" in details
            and canonical(details["before"]) != canonical(details["after"]))


def _observations(report: dict) -> dict:
    return {"status": report["status"], "snapshot_id": report["snapshot_id"],
            "scenario_hash": report["scenario_hash"],
            "host_elapsed_seconds": report["execution"]["host_elapsed_seconds"],
            "accounts": [{"profile_id": a["profile_id"], "seed": a["seed"], "status": a["status"],
                          "completed_runs": a["metrics"].get("completed_runs"),
                          "in_progress": a["metrics"].get("in_progress_activities"),
                          "ledger": a.get("resource_ledger", {}).get("status"),
                          "initial_coverage": {c["domain"]: c["status"] for c in a.get("coverage", [])
                                               if c["domain"] in {"initial_crystals", "monthly_pass"}},
                          "control": a.get("execution_control"),
                          "target_status": a.get("milestone_status")}
                         for a in report["accounts"]]}


def audit_report(report: dict) -> dict[str, bool]:
    """Required evidence cannot be hidden by COMPLETE or a balanced net ledger."""
    accounts = report.get("accounts", [])
    return {
        "nonempty_accounts": bool(accounts),
        "accounts_completed": bool(accounts) and all(a.get("status") == "COMPLETE" for a in accounts),
        "required_initial_evidence": bool(accounts) and all(
            {c["domain"]: c["status"] for c in a.get("coverage", []) if c["domain"] in {"initial_crystals", "monthly_pass"}}
            .keys() == {"initial_crystals", "monthly_pass"}
            and all(c["status"] in {"MEASURED", "NOT_REQUESTED"} for c in a.get("coverage", [])
                    if c["domain"] in {"initial_crystals", "monthly_pass"}) for a in accounts),
        "no_host_unknown": all(not a.get("execution_control", {}).get("host_state_unknown", False)
                               and not a.get("final_state", {}).get("hostStateUnknown", False) for a in accounts),
        "no_unseeded_source_reseed": all(not a.get("final_state", {}).get("nativeRandom", {})
                                         .get("nondeterministic_source_reseed", False) for a in accounts),
        "ledgers_reconciled": bool(accounts) and all(a.get("resource_ledger", {}).get("status") == "PASS" for a in accounts),
        "no_required_coverage_gap": all(c.get("status") not in {
            "UNKNOWN", "UNSUPPORTED", "NOT_APPLIED", "ERROR", "UNMODELED_POLICY"}
            for a in accounts for c in a.get("coverage", [])),
    }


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
    repeated = run_once(baseline_inputs, scenario, new_output(output / "baseline_repeat"))
    record("baseline_repeat", _observations(repeated))
    replay = verify_repeated_baseline(baseline, repeated)
    write_json(output / "baseline_replay_check.json", replay)
    record("baseline_replay", replay)
    candidate_inputs = baseline_inputs.apply_overlay(read_json(scenarios / "continuation_energy_overlay.json"),
                                                      new_output(output / "candidate_inputs"))
    candidate = run_once(candidate_inputs, scenario, new_output(output / "candidate"))
    record("candidate", _observations(candidate))
    comparison = compare_reports(baseline, candidate, read_json(scenarios / "continuation_goals.json"))
    comparison["baseline_repeat_validation"] = {"status": replay["status"],
                                                "evidence_file": "../baseline_replay_check.json",
                                                "sha256": fingerprint(replay)}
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
    meaningful_changes = {"settlement_character_levels": set(), "skill_choice_slots": 0,
                          "promotion_costs": 0, "promotion_claims": 0}
    for account in branch["accounts"]:
        for event in account["events"]:
            details = event.get("details", {})
            if event["kind"] == "ACTION" and details.get("result", {}).get("ok") is True:
                successful_actions[details.get("action", "UNKNOWN")] += 1
            if event["kind"] == "EXPEDITION" and event.get("delta") == 1:
                selected_dungeons.add(event["resource_id"])
            if observed_state_changed(event):
                state_deltas[event.get("reason", "UNKNOWN")] += 1
            if event["kind"] == "STATE_DELTA":
                path, reason = event.get("resource_id", ""), event.get("reason", "")
                if reason == "EXPEDITION" and path.endswith(".level") and path.startswith("characters.characters.") and event.get("delta", 0) > 0:
                    meaningful_changes["settlement_character_levels"].add(path)
                if reason == "RESOLVE_SKILL_CHOICE" and ".skillSlots." in path and details.get("after") and details.get("after") != details.get("before"):
                    meaningful_changes["skill_choice_slots"] += 1
                if reason == "START_PROMOTION" and path == "resources.gold" and event.get("delta", 0) < 0:
                    meaningful_changes["promotion_costs"] += 1
                if reason == "CLAIM_LIFECYCLE_JOB" and path.endswith(".promotion") and event.get("delta", 0) > 0:
                    meaningful_changes["promotion_claims"] += 1
    meaningful_changes["settlement_character_levels"] = sorted(meaningful_changes["settlement_character_levels"])
    branch_observations = {**_observations(branch), "classification": "ANALYSIS_OVERLAY_BRANCH_VALIDATION_ONLY",
                           "successful_source_actions": dict(successful_actions),
                           "nonempty_state_deltas_by_action": dict(state_deltas),
                           "meaningful_source_state_changes": meaningful_changes,
                           "actual_settled_dungeons": sorted(selected_dungeons)}
    record("branch_validation", branch_observations)
    write_json(output / "branch_validation" / "branch_evidence.json", branch_observations)

    all_core_accounts = baseline["accounts"] + repeated["accounts"] + candidate["accounts"]
    checks = {
        "core_accounts_completed": all(a["status"] == "COMPLETE" for a in all_core_accounts),
        "core_ledgers_reconciled": all(a.get("resource_ledger", {}).get("status") == "PASS" for a in all_core_accounts),
        "paired_tool_hashes_equal": baseline["execution"]["tool_source_hashes"] == candidate["execution"]["tool_source_hashes"],
        "identical_baseline_replayed": replay["status"] == "PASS_IDENTICAL_BASELINE_REPLAY",
        "paired_meaningful_initial_states": comparison["input_contract"]["same_initial_states"],
        "core_required_evidence_verified": all(all(audit_report(r).values()) for r in (baseline, repeated, candidate)),
        "explicit_candidate_goals_evaluated": bool(comparison["candidate_goals"]) and all(g["status"] in {"PASS", "FAIL"} for g in comparison["candidate_goals"]),
        "two_candidate_sweep_executed": len(sweep["candidates"]) == 2 and all(c["status"] in {"FEASIBLE", "INFEASIBLE"} for c in sweep["candidates"]),
        "branch_account_completed": all(a["status"] == "COMPLETE" for a in branch["accounts"]),
        "branch_source_levelup_nonempty": successful_actions["RESOLVE_LEVEL_UP"] > 0 and state_deltas["RESOLVE_LEVEL_UP"] > 0,
        "branch_source_skillchoice_nonempty": successful_actions["RESOLVE_SKILL_CHOICE"] > 0 and state_deltas["RESOLVE_SKILL_CHOICE"] > 0,
        "branch_source_promotion_nonempty": successful_actions["START_PROMOTION"] > 0 and state_deltas["START_PROMOTION"] > 0,
        "branch_three_source_level_changes": len(meaningful_changes["settlement_character_levels"]) >= 3,
        "branch_skill_slot_changed": meaningful_changes["skill_choice_slots"] > 0,
        "branch_promotion_cost_and_completion": meaningful_changes["promotion_costs"] > 0 and meaningful_changes["promotion_claims"] > 0,
        "branch_required_evidence_verified": all(audit_report(branch).values()),
        "branch_multiple_actual_dungeons": len(selected_dungeons) > 1,
    }
    baseline_inputs.verify()
    checks["code_remained_frozen"] = before == tool_hashes()
    results.update({"checks": checks,
                    "status": "PASS_BOUNDED_INTEGRATION" if all(checks.values()) else "FAIL_OR_UNEXERCISED_BOUNDARY",
                    "host_elapsed_seconds": time.perf_counter() - started,
                    "candidate_acceptance": "PASS_EXPLICIT_DIAGNOSTIC_GOALS" if all(g["status"] == "PASS" for g in comparison["candidate_goals"]) else "REJECTED_BY_EXPLICIT_GOALS",
                    "limitations": ["One seeded account per profile; not a reliable population P90 estimate.",
                                    "Human timing and paid-currency prices are not measured.",
                                    "No full season, playoff or diamond route is asserted by this workflow.",
                                    "Accelerated branch input is not a current-balance or player cohort.",
                                    "Net state changes do not establish gross intra-action resource transfers."]})
    write_json(output / "workflow_result.json", results)
    write_json(output / "workflow_progress.json", results)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    output = new_output(args.out)
    try:
        result = run_workflow(output)
    except Exception as exc:
        failure = {"status": "FAILED_NO_OVERALL_ESTIMATE", "type": type(exc).__name__, "detail": str(exc)[:2000]}
        write_json(output / "workflow_failure.json", failure)
        progress_file = output / "workflow_progress.json"
        progress = read_json(progress_file) if progress_file.exists() else {}
        progress.update(failure)
        write_json(output / "workflow_result.json", progress)
        write_json(progress_file, progress)
        raise
    print(result["status"], flush=True)
    return 0 if result["status"] == "PASS_BOUNDED_INTEGRATION" else 4


if __name__ == "__main__":
    raise SystemExit(main())
