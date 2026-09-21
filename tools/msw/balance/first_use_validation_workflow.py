"""Bounded first-use level-design validation on fixed source inputs.

This workflow is intentionally conservative.  It uses the frozen baseline source
snapshot, a three-profile two-day prefix of the natural auto-heal scenario, and EXACT host
execution only.  Source overlays are analysis inputs; they are never promoted to
operational recommendations and never reuse a frozen battle bank across a changed
source snapshot.
"""
from __future__ import annotations

import argparse
import copy
import sys
import time
from pathlib import Path
from typing import Any, Callable

from .__main__ import new_output, run_once
from .agent_interface import create_pack
from .catalog_snapshot import CatalogSnapshot, InputError, canonical, digest, write_json
from .compare import compare_reports, write_comparison
from .report import tool_hashes
from .reproducibility import fingerprint, verify_repeated_baseline
from .search import run_sweep
from .validation_workflow import audit_report


ROOT = Path(__file__).resolve().parent
BASELINE_ROOT = ROOT / "runs/baseline_inputs"
BASELINE_SNAPSHOT_ID = "327805e6ac4bfc6880ee0a4663e366b085dc5ce623b43d19102b654eba7aae62"

RunFn = Callable[[CatalogSnapshot, dict[str, Any], Path], dict[str, Any]]


def _hash_json(value: Any) -> str:
    return digest(canonical(value).encode("utf-8"))


def first_use_scenario() -> dict[str, Any]:
    """Return the smallest meaningful natural first-use scenario.

    Initial crystals, login windows, target dungeon and policy behavior mirror the
    already recorded natural-week sensitivity input.  Only horizon/report days are
    reduced to a two-day prefix so next-day heal/lifecycle settlement can be observed
    without calling this a seven-day validation.  Runtime fidelity is EXACT so a
    source overlay cannot inherit a stale frozen bank.
    """
    return {
        "schema_version": 1,
        "id": "first_use_natural_week_autoheal_exact",
        "description": (
            "고정 baseline 입력의 3프로필 natural autoheal 2일 prefix first-use 검증. "
            "원래 7일 입력에서 horizon/report days만 줄이고 초기 재화·접속시간·던전·행동 정책을 유지한다. "
            "7일 전체 검증으로 해석하지 않으며 EXACT 실행만 사용한다. "
            "에너지 입장 비용 overlay는 민감도 분석 입력이며 운영 권고가 아니다."
        ),
        "horizon_days": 2,
        "seed": 11,
        "count": 1,
        "start_utc_ms": 1789830000000,
        "paired_initial_conditions": True,
        "fail_on_unsupported": True,
        "max_events_per_account": 100000,
        "energy_exchange": {
            "enabled": True,
            "crystal_cost": 1,
            "energy_gain": 100,
            "evidence": "USER_REQUESTED_SCENARIO_RULE_NOT_VERIFIED_PRODUCT_FEATURE",
            "mode": "SCENARIO_RULE",
        },
        "timing": {
            "assumed_run_minutes": 5,
            "active_fraction": 0.5,
            "maintenance_minutes": 0,
            "league_run_minutes": 5,
            "evidence": "DECLARED_BOUNDED_VALIDATION_PLAYTIME_ASSUMPTION_NOT_MEASURED_USER_TIME",
        },
        "runtime": {
            "mode": "EXACT",
            "max_commands": 256,
            "fast_json": True,
        },
        "profiles": [
            {
                "id": "free",
                "login_windows": [{"start_minute": 540, "duration_minutes": 15}],
                "monthly_pass": False,
                "initial_crystals": 0,
                "energy_exchanges_per_day": 0,
                "league_matches_per_day": 1,
                "policy": "FAST",
                "target_dungeon_id": "DUN_LOW_FOREST",
                "maintenance": {
                    "auto_skill": True,
                    "auto_promote": True,
                    "auto_equip": False,
                    "auto_heal": True,
                },
            },
            {
                "id": "energy_budget",
                "login_windows": [{"start_minute": 540, "duration_minutes": 15}],
                "monthly_pass": True,
                "initial_crystals": 20,
                "energy_exchanges_per_day": 1,
                "league_matches_per_day": 1,
                "policy": "FAST",
                "target_dungeon_id": "DUN_LOW_FOREST",
                "maintenance": {
                    "auto_skill": True,
                    "auto_promote": True,
                    "auto_equip": False,
                    "auto_heal": True,
                },
                "evidence": "기존 예시의 유한 결정 20개와 월정액 보유 조건. 실제 지출금액이나 반복 결제를 가정하지 않는다.",
            },
            {
                "id": "engraving_budget",
                "login_windows": [{"start_minute": 540, "duration_minutes": 15}],
                "monthly_pass": True,
                "initial_crystals": 200,
                "energy_exchanges_per_day": 1,
                "league_matches_per_day": 1,
                "policy": "FAST",
                "target_dungeon_id": "DUN_LOW_FOREST",
                "maintenance": {
                    "auto_skill": True,
                    "auto_promote": True,
                    "auto_equip": False,
                    "auto_heal": True,
                    "auto_engrave": True,
                    "auto_inherit": True,
                },
                "engraving_targets": [{
                    "character_id": "char-guardian",
                    "slot": "WEAPON",
                    "socket_index": 1,
                    "option_type": "STAT_STR",
                    "min_tier": "T3",
                    "protect_downgrade": True,
                }],
                "purchase_policy": {"reserve_crystals": 20},
                "evidence": "기존 예시의 유한 결정 200개. 원본 메소·주문서·소켓·준비금 조건을 그대로 검사한다.",
            },
        ],
        "targets": [
            {"id": "settlement_6", "kind": "RUNS", "value": 6},
            {"id": "level_2", "kind": "CHARACTER_LEVEL", "value": 2},
            {"id": "expedition_2", "kind": "EXPEDITION_LEVEL", "value": 2},
            {"id": "promotion_1", "kind": "CHARACTER_PROMOTION", "value": 1},
            {"id": "diamond", "kind": "LEAGUE_TIER", "tier_id": "DIAMOND"},
        ],
        "report_days": [1, 2],
    }


def candidate_overlay(snapshot_id: str, value: int = 9) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "base_snapshot_id": snapshot_id,
        "intent": (
            f"에너지 입장 비용 10→{value} 단일 변수 민감도. 운영 변경 권고가 아니며 "
            "같은 신규 계정·seed·행동 정책의 실제 source 실행만 비교한다."
        ),
        "changes": [{
            "table": "PlayerResourceRuleData",
            "selector": {"ruleId": "ENERGY_COST_PER_EXPEDITION"},
            "column": "numberValue",
            "old_value": "10",
            "new_value": value,
            "rationale": "보상·초기재화·부상 상태를 바꾸지 않는 단일 입장 비용 민감도 입력.",
        }],
    }


def first_use_goals() -> dict[str, Any]:
    goals: list[dict[str, Any]] = []
    for profile_id in ("free", "energy_budget", "engraving_budget"):
        goals.append({
            "id": f"{profile_id}_online_jobs_settle",
            "profile_id": profile_id,
            "metric": "in_progress_activities",
            "statistic": "mean",
            "operator": "<=",
            "value": 0,
            "priority": "hard",
            "rationale": "2일 prefix 종료 시 실제 online job이 미정산으로 남지 않는지 관측한다.",
        })
        goals.append({
            "id": f"{profile_id}_six_settlements_observed",
            "profile_id": profile_id,
            "target_id": "settlement_6",
            "statistic": "attainment_fraction",
            "day": 2,
            "operator": ">=",
            "value": 1,
            "priority": "soft",
            "rationale": "2일 prefix에서 6회 실제 정산 도달을 관측하는 진단 목표이며 미달성도 관측 결과로 남긴다.",
        })
        goals.append({
            "id": f"{profile_id}_promotion_observed",
            "profile_id": profile_id,
            "target_id": "promotion_1",
            "statistic": "attainment_fraction",
            "day": 2,
            "operator": ">=",
            "value": 1,
            "priority": "soft",
            "rationale": "2일 prefix의 승급 관측 여부를 기록하되 workflow 합격 조건으로 강제하지 않는다.",
        })
    return {"schema_version": 1, "goals": goals}


def sweep_plan(snapshot_id: str) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "intent": "입장 비용 9와 8의 bounded EXACT 민감도. 운영 권고나 단조성 가정을 만들지 않는다.",
        "max_candidates": 2,
        "parameters": [{
            "table": "PlayerResourceRuleData",
            "selector": {"ruleId": "ENERGY_COST_PER_EXPEDITION"},
            "column": "numberValue",
            "old_value": "10",
            "values": [9, 8],
            "rationale": "같은 3프로필 natural autoheal·seed·EXACT 실행의 제한된 단일 변수 탐색.",
        }],
        "goals": first_use_goals(),
    }


def first_use_intent() -> str:
    return (
        "초반 성장·플레이타임·에너지 병목을 실제 계정 흐름으로 관측하고, 입장 에너지 비용 10→9의 "
        "민감도를 같은 seed와 행동 정책에서 확인한다. 9/8 bounded sweep은 탐색 자료이며 운영 권고가 아니다. "
        "모든 유저의 승급을 합격 조건으로 삼지 않고 정상 병목, 실제 정산, 원장 보존과 UNKNOWN 여부를 함께 본다."
    )


def require_first_use_exact(scenario: dict[str, Any]) -> None:
    runtime = scenario.get("runtime") or {}
    if runtime.get("mode", "EXACT") != "EXACT":
        raise InputError("First-use validation accepts EXACT execution only")
    forbidden = {"kernel_bank", "quality", "max_reference_battles", "source_recipe_cache"} & set(runtime)
    if forbidden:
        raise InputError("EXACT first-use input cannot consume a frozen/model runtime option: " + ",".join(sorted(forbidden)))


def _meaningful_action_count(account: dict[str, Any]) -> int:
    source_actions = {
        "CLAIM_LIFECYCLE_JOB",
        "RESOLVE_LEVEL_UP",
        "RESOLVE_SKILL_CHOICE",
        "RESOLVE_CHAOS_ENGRAVING",
        "EQUIP_ITEM",
        "INHERIT_ENGRAVING",
    }

    def completed_result(event: dict[str, Any]) -> bool:
        result = (event.get("details") or {}).get("result") or {}
        if result.get("ok") is not True or result.get("supported", True) is False:
            return False
        if result.get("duplicate") is True or result.get("statePreserved") is True:
            return False
        if result.get("mutated") is False:
            return False
        return True

    total = 0
    for event in account.get("events", []):
        if (event.get("kind") in {"EXPEDITION", "LEAGUE_MATCH"}
                and event.get("delta") == 1 and completed_result(event)):
            total += 1
            continue
        if event.get("kind") == "ACTION":
            action = str((event.get("details") or {}).get("action") or "")
            if event.get("delta") == 1 and action in source_actions and completed_result(event):
                total += 1
    return total


def _normal_bottleneck_count(report: dict[str, Any]) -> int:
    count = 0
    for account in report.get("accounts", []):
        for event in account.get("events", []):
            if event.get("kind") != "DELAY":
                continue
            reason = str(event.get("reason") or "").upper()
            if not reason or reason in {"OK", "NONE"}:
                continue
            if any(token in reason for token in ("HOST", "UNKNOWN", "UNSUPPORTED", "ERROR")):
                continue
            count += 1
    return count


def audit_first_use_report(report: dict[str, Any]) -> dict[str, Any]:
    accounts = report.get("accounts", [])
    base = audit_report(report)
    meaningful = {f"{a.get('profile_id')}:{a.get('seed')}": _meaningful_action_count(a) for a in accounts}
    completed_runs = {f"{a.get('profile_id')}:{a.get('seed')}": int((a.get("metrics") or {}).get("completed_runs") or 0)
                      for a in accounts}
    fidelity = report.get("fidelity_manifest") or {}
    exact_accounts = bool(accounts) and all(
        not (a.get("fidelity") or {}).get("conditional_on_model", False)
        and (a.get("fidelity") or {}).get("evidence_level", "EXACT_HOST") == "EXACT_HOST"
        for a in accounts
    )
    checks = {
        **base,
        "exact_execution": fidelity.get("execution_mode", "EXACT") == "EXACT" and exact_accounts,
        "meaningful_source_actions": bool(meaningful) and all(value > 0 for value in meaningful.values()),
        "actual_end_to_end_settlement": bool(completed_runs) and all(value > 0 for value in completed_runs.values()),
    }
    return {
        "status": "PASS_FIRST_USE_REPORT_GATE" if all(checks.values()) else "FAIL_FIRST_USE_REPORT_GATE",
        "checks": checks,
        "meaningful_source_actions": meaningful,
        "completed_runs": completed_runs,
        "normal_bottlenecks": _normal_bottleneck_count(report),
    }


def _goal_statuses_are_observed(comparison: dict[str, Any]) -> bool:
    goals = comparison.get("candidate_goals", [])
    return bool(goals) and all(goal.get("status") in {"PASS", "FAIL"} for goal in goals)


def run_workflow(
    output: Path,
    *,
    snapshot_root: Path = BASELINE_ROOT,
    run_fn: RunFn = run_once,
    sweep_fn: Callable[..., dict[str, Any]] = run_sweep,
    pack_fn: Callable[..., dict[str, Any]] = create_pack,
    snapshot_factory: Callable[[Path], CatalogSnapshot] = CatalogSnapshot,
    tool_hash_fn: Callable[[], dict[str, str]] = tool_hashes,
) -> dict[str, Any]:
    output = new_output(output)
    snapshot = snapshot_factory(snapshot_root)
    snapshot.verify()
    if snapshot_root.resolve() == BASELINE_ROOT.resolve() and snapshot.snapshot_id != BASELINE_SNAPSHOT_ID:
        raise InputError("Fixed baseline snapshot id changed; recapture/review before first-use validation")

    scenario = first_use_scenario()
    require_first_use_exact(scenario)
    overlay = candidate_overlay(snapshot.snapshot_id, 9)
    goals = first_use_goals()
    search = sweep_plan(snapshot.snapshot_id)
    intent = first_use_intent()
    original_tools = tool_hash_fn()
    if not original_tools:
        raise InputError("First-use validation requires nonempty tool source hashes")

    inputs = output / "inputs"
    inputs.mkdir(parents=True, exist_ok=False)
    write_json(inputs / "scenario.json", scenario)
    write_json(inputs / "candidate_energy_10_to_9.json", overlay)
    write_json(inputs / "goals.json", goals)
    write_json(inputs / "sweep_9_8.json", search)
    (inputs / "intent.txt").write_text(intent, encoding="utf-8")

    hashes = {
        "baseline_snapshot_id": snapshot.snapshot_id,
        "baseline_manifest_sha256": _hash_json(snapshot.manifest),
        "scenario_sha256": _hash_json(scenario),
        "candidate_overlay_sha256": _hash_json(overlay),
        "goals_sha256": _hash_json(goals),
        "sweep_plan_sha256": _hash_json(search),
        "intent_sha256": digest(intent.encode("utf-8")),
        "tool_source_hashes": original_tools,
        "model_hashes": {},
        "model_hash_status": "NOT_APPLICABLE_EXACT_MODE_NO_MODEL_OR_FROZEN_BANK_CONSUMED",
    }
    write_json(output / "input_hashes.json", hashes)

    started = time.perf_counter()
    timings: list[dict[str, Any]] = []
    gates: dict[str, dict[str, Any]] = {}
    run_index = 0

    def execute_report(name: str, source: CatalogSnapshot, settings: dict[str, Any], target: Path) -> dict[str, Any]:
        nonlocal run_index
        require_first_use_exact(settings)
        temperature = "COLD_FIRST_ACCOUNT_RUN" if run_index == 0 else "WARM_SAME_PROCESS_SUBSEQUENT_RUN"
        phase_started = time.perf_counter()
        report = run_fn(source, copy.deepcopy(settings), new_output(target))
        elapsed = time.perf_counter() - phase_started
        gate = audit_first_use_report(report)
        timings.append({
            "name": name,
            "temperature_class": temperature,
            "temperature_scope": "WORKFLOW_PROCESS_ORDER_ONLY_NOT_A_SPEEDUP_BENCHMARK",
            "wall_seconds": elapsed,
            "reported_host_elapsed_seconds": (report.get("execution") or {}).get("host_elapsed_seconds"),
            "api_returned": True,
        })
        gates[name] = gate
        run_index += 1
        if gate["status"] != "PASS_FIRST_USE_REPORT_GATE":
            failed = sorted(key for key, value in gate["checks"].items() if not value)
            raise InputError(f"{name} failed first-use report gate: {failed}")
        return report

    progress: dict[str, Any] = {
        "schema_version": 1,
        "status": "RUNNING",
        "scope": "BOUNDED_FIRST_USE_EXACT_LEVEL_DESIGN_VALIDATION",
        "hashes": hashes,
        "timings": timings,
        "report_gates": gates,
        "workflow_exit_code": None,
    }

    def persist() -> None:
        write_json(output / "workflow_progress.json", progress)

    try:
        baseline = execute_report("baseline", snapshot, scenario, output / "baseline")
        progress["baseline_snapshot_id"] = baseline["snapshot_id"]
        persist()

        candidate_inputs = snapshot.apply_overlay(overlay, new_output(output / "candidate_inputs"))
        if candidate_inputs.snapshot_id == snapshot.snapshot_id:
            raise InputError("Candidate overlay did not change the source snapshot identity")
        candidate = execute_report("candidate_10_to_9", candidate_inputs, scenario, output / "candidate")
        progress["candidate_snapshot_id"] = candidate["snapshot_id"]
        persist()

        repeated = execute_report("baseline_repeat", snapshot, scenario, output / "baseline_repeat")
        baseline_replay = verify_repeated_baseline(baseline, repeated)
        write_json(output / "baseline_replay_check.json", baseline_replay)
        if baseline_replay.get("status") != "PASS_IDENTICAL_BASELINE_REPLAY":
            raise InputError("Independent baseline replay was not semantically identical")
        progress["baseline_replay"] = baseline_replay
        persist()

        comparison = compare_reports(baseline, candidate, goals)
        comparison["baseline_repeat_validation"] = {
            "status": baseline_replay["status"],
            "sha256": fingerprint(baseline_replay),
            "evidence_file": "../baseline_replay_check.json",
        }
        write_comparison(comparison, new_output(output / "comparison"))
        if not _goal_statuses_are_observed(comparison):
            raise InputError("Candidate goals contain UNKNOWN/UNVALIDATED or were not evaluated")
        progress["comparison_status"] = comparison["status"]
        persist()

        sweep_call = 0

        def swept_run(source: CatalogSnapshot, settings: dict[str, Any], target: Path) -> dict[str, Any]:
            nonlocal sweep_call
            name = f"sweep_report_{sweep_call:02d}"
            sweep_call += 1
            return execute_report(name, source, settings, target)

        sweep = sweep_fn(snapshot, copy.deepcopy(scenario), search, new_output(output / "sweep"), swept_run)
        candidate_statuses = [row.get("status") for row in sweep.get("candidates", [])]
        if len(candidate_statuses) != 2 or any(status not in {"FEASIBLE", "INFEASIBLE"} for status in candidate_statuses):
            raise InputError("Bounded sweep produced failed, UNKNOWN or UNVALIDATED candidate evidence")
        progress["sweep_statuses"] = candidate_statuses
        persist()

        refinement_inputs = snapshot.apply_overlay(overlay, new_output(output / "refinement_inputs"))
        if refinement_inputs.snapshot_id != candidate_inputs.snapshot_id:
            raise InputError("Independent refinement overlay did not reproduce the candidate source snapshot")
        refinement = execute_report("candidate_10_to_9_refinement", refinement_inputs, scenario,
                                    output / "candidate_refinement")
        refinement_replay = verify_repeated_baseline(candidate, refinement)
        write_json(output / "candidate_refinement_replay_check.json", refinement_replay)
        if refinement_replay.get("status") != "PASS_IDENTICAL_BASELINE_REPLAY":
            raise InputError("Independent EXACT candidate refinement did not replay identically")
        refinement_comparison = compare_reports(baseline, refinement, goals)
        write_comparison(refinement_comparison, new_output(output / "refinement_comparison"))
        if not _goal_statuses_are_observed(refinement_comparison):
            raise InputError("Refinement goals contain UNKNOWN/UNVALIDATED evidence")
        progress["candidate_refinement_replay"] = refinement_replay
        persist()

        pack = pack_fn(snapshot, baseline, intent, new_output(output / "agent_pack"))
        if pack.get("status") != "READY_FOR_EVIDENCE_BASED_AGENT_REVIEW":
            raise InputError("Agent pack did not preserve evidence-based review contract")
        progress["agent_pack"] = pack

        snapshot.verify()
        if original_tools != tool_hash_fn():
            raise InputError("Analysis implementation changed during first-use validation")

        all_core_gates = [gates[name] for name in ("baseline", "candidate_10_to_9", "baseline_repeat",
                                                    "candidate_10_to_9_refinement")]
        checks = {
            "fixed_baseline_snapshot": snapshot.snapshot_id == BASELINE_SNAPSHOT_ID,
            "three_natural_autoheal_profiles": len(scenario["profiles"]) == 3
                and all(profile.get("maintenance", {}).get("auto_heal") is True for profile in scenario["profiles"]),
            "initial_crystals_preserved": [profile["initial_crystals"] for profile in scenario["profiles"]] == [0, 20, 200],
            "exact_only_no_model_bank": scenario["runtime"]["mode"] == "EXACT"
                and not ({"kernel_bank", "quality", "max_reference_battles", "source_recipe_cache"} & set(scenario["runtime"])),
            "core_reports_pass_gate": all(gate["status"] == "PASS_FIRST_USE_REPORT_GATE" for gate in all_core_gates),
            "normal_bottleneck_observed": any(gate["normal_bottlenecks"] > 0 for gate in all_core_gates),
            "baseline_replay_exact": baseline_replay["status"] == "PASS_IDENTICAL_BASELINE_REPLAY",
            "candidate_refinement_exact": refinement_replay["status"] == "PASS_IDENTICAL_BASELINE_REPLAY",
            "candidate_goals_observed": _goal_statuses_are_observed(comparison),
            "refinement_goals_observed": _goal_statuses_are_observed(refinement_comparison),
            "bounded_sweep_exact_results": len(candidate_statuses) == 2
                and all(status in {"FEASIBLE", "INFEASIBLE"} for status in candidate_statuses),
            "candidate_source_changed_without_bank_reuse": candidate_inputs.snapshot_id != snapshot.snapshot_id,
            "agent_pack_connected": pack.get("snapshot_id") == snapshot.snapshot_id,
            "tool_sources_remained_frozen": original_tools == tool_hash_fn(),
        }
        status = "PASS_BOUNDED_FIRST_USE_EXACT_VALIDATION" if all(checks.values()) else "FAIL_OR_UNEXERCISED_FIRST_USE_BOUNDARY"
        exit_code = 0 if status.startswith("PASS_") else 4
        result = {
            "schema_version": 1,
            "status": status,
            "scope": progress["scope"],
            "hashes": hashes,
            "checks": checks,
            "report_gates": gates,
            "timings": timings,
            "workflow_exit_code": exit_code,
            "candidate_interpretation": "EXACT_SENSITIVITY_EVIDENCE_NOT_AN_OPERATIONAL_RECOMMENDATION",
            "candidate_goal_results": comparison["candidate_goals"],
            "sweep_candidate_statuses": candidate_statuses,
            "refinement_goal_results": refinement_comparison["candidate_goals"],
            "agent_pack": pack,
            "total_wall_seconds": time.perf_counter() - started,
            "limitations": [
                "Three seeded accounts over a two-day prefix are bounded first-use evidence, not a seven-day or population estimate.",
                "The 10→9 and 9/8 energy-cost overlays are sensitivity inputs, not recommended live values.",
                "Promotion attainment is reported as a goal result but is not required for workflow acceptance.",
                "EXACT mode consumes no model or frozen battle bank, so model hashes are explicitly not applicable.",
                "Cold/warm labels record process order only and are not a speedup benchmark.",
            ],
        }
        write_json(output / "workflow_result.json", result)
        write_json(output / "workflow_progress.json", result)
        return result
    except Exception as exc:
        failure = {
            **progress,
            "status": "FAILED_BOUNDED_FIRST_USE_EXACT_VALIDATION",
            "workflow_exit_code": 4,
            "type": type(exc).__name__,
            "reason": str(exc)[:2000],
            "total_wall_seconds": time.perf_counter() - started,
        }
        write_json(output / "workflow_result.json", failure)
        write_json(output / "workflow_progress.json", failure)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--snapshot", default=str(BASELINE_ROOT))
    args = parser.parse_args(argv)
    try:
        result = run_workflow(Path(args.out), snapshot_root=Path(args.snapshot))
        print(result["status"], flush=True)
        return int(result["workflow_exit_code"])
    except (InputError, ValueError, OSError, RuntimeError, AssertionError) as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
