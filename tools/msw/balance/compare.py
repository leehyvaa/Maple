"""Paired-seed what-if comparison and explicit, auditable design goals."""
from __future__ import annotations

import math
import statistics
from pathlib import Path

from .catalog_snapshot import InputError, write_json
from .metrics import finite, percentile
from .report import write_csv


def evaluate_goals(report: dict, goals: dict | None) -> list[dict]:
    if goals is None:
        return []
    if not isinstance(goals, dict) or type(goals.get("schema_version")) is not int or goals["schema_version"] != 1:
        raise InputError("Design goals require schema_version 1")
    rows = goals.get("goals")
    if not isinstance(rows, list) or not rows:
        raise InputError("goals must contain a nonempty list")
    seen, results = set(), []
    for goal in rows:
        allowed = {"id", "profile_id", "target_id", "metric", "statistic", "day", "operator", "value", "min", "max", "priority", "rationale"}
        if not isinstance(goal, dict) or set(goal) - allowed:
            raise InputError("Unknown design goal fields")
        identity = goal.get("id")
        if not isinstance(identity, str) or not identity or identity in seen:
            raise InputError("Unique goal id required")
        seen.add(identity)
        if goal.get("priority", "hard") not in {"hard", "soft"}:
            raise InputError("Goal priority must be hard or soft")
        profile = next((p for p in report["summary"]["profiles"] if p["profile_id"] == goal.get("profile_id")), None)
        if profile is None:
            raise InputError(f"Goal {identity} names an absent profile")
        statistic = goal.get("statistic", "p50_days")
        value, reason = None, "METRIC_UNAVAILABLE"
        target = next((t for t in profile["targets"] if t["target_id"] == goal.get("target_id")), None)
        if target is not None:
            if target["unknown"]:
                reason = "TARGET_EXECUTION_UNKNOWN"
            elif statistic in {"p10_days", "p50_days", "p90_days"}:
                value = target[statistic]
                reason = "QUANTILE_BEYOND_HORIZON" if value is None else "OBSERVED"
            elif statistic == "attainment_fraction":
                row = next((r for r in target["attainment"] if r["day"] == goal.get("day")), None)
                if row is not None:
                    value, reason = row["fraction"], "OBSERVED"
            else:
                raise InputError(f"Unsupported target statistic: {statistic}")
        elif goal.get("metric"):
            metric = profile["metrics"].get(goal["metric"])
            if profile.get("incomplete_account_count", 0) or (metric and metric.get("unknown", 0)):
                reason = "INCOMPLETE_METRIC_POPULATION"
            elif metric and statistic in {"mean", "p10", "p50", "p90"}:
                value = metric[statistic]
                reason = "OBSERVED"
        else:
            raise InputError(f"Goal {identity} must name an existing target or metric")
        operator = goal.get("operator", "<=")
        if operator not in {"<=", ">=", "between"}:
            raise InputError("Goal operator must be <=, >= or between")
        bounds = [goal.get("min"), goal.get("max")] if operator == "between" else [goal.get("value")]
        if any(not finite(v) for v in bounds) or (operator == "between" and bounds[0] > bounds[1]):
            raise InputError("Goal bounds must be explicit finite values in increasing order")
        if value is None:
            status, violation = "UNKNOWN", None
        else:
            if operator == "<=":
                violation = max(0, value - bounds[0])
            elif operator == ">=":
                violation = max(0, bounds[0] - value)
            else:
                violation = max(0, bounds[0] - value, value - bounds[1])
            status = "PASS" if violation == 0 else "FAIL"
        conditional = any((account.get("fidelity") or {}).get("conditional_on_model")
                          for account in report.get("accounts", []))
        needs_validation = conditional and report.get("fidelity_manifest", {}).get("accuracy_status") != "VALIDATED"
        observed_status = status
        if needs_validation and status in {"PASS", "FAIL"}:
            status, reason = "UNVALIDATED", "MODEL_ACCURACY_NOT_ESTABLISHED"
        results.append({"goal_id": identity, "definition": goal, "value": value,
                        **({"conditional_observed_status": observed_status, "validation_required": True}
                           if needs_validation else {}),
                        "status": status, "violation": violation, "evidence": reason,
                        "priority": goal.get("priority", "hard")})
    return results


def _accounts(report):
    result = {}
    for account in report.get("accounts", []):
        key = (account["profile_id"], account["seed"])
        if key in result:
            raise InputError("Report contains duplicate profile/seed identity")
        result[key] = account
    return result


def compare_reports(baseline: dict, candidate: dict, goals: dict | None = None,
                    *, comparison_kind: str = "STRICT") -> dict:
    if comparison_kind not in {"STRICT", "MODEL_BALANCE"}:
        raise InputError("Unknown comparison contract")
    if comparison_kind == "STRICT" and baseline.get("scenario_hash") != candidate.get("scenario_hash"):
        raise InputError("Paired balance comparison requires the exact same scenario, policies and seeds")
    if baseline.get("execution", {}).get("tool_source_hashes") != candidate.get("execution", {}).get("tool_source_hashes"):
        raise InputError("Tool implementation changed between runs; regenerate both baselines")
    from .reproducibility import paired_input_contract, paired_model_input_contract
    contract = paired_input_contract if comparison_kind == "STRICT" else paired_model_input_contract
    input_contract = contract(baseline, candidate)
    before, after = _accounts(baseline), _accounts(candidate)
    if not before or set(before) != set(after):
        raise InputError("Comparison requires matching, nonempty profile/seed populations")
    target_deltas = []
    for profile in baseline["summary"]["profiles"]:
        other = next(p for p in candidate["summary"]["profiles"] if p["profile_id"] == profile["profile_id"])
        for target in profile["targets"]:
            current = next(t for t in other["targets"] if t["target_id"] == target["target_id"])
            paired, became_reachable, stopped_reaching = [], 0, 0
            for key, old_account in before.items():
                if key[0] != profile["profile_id"]:
                    continue
                old_time = old_account.get("milestones", {}).get(target["target_id"])
                new_time = after[key].get("milestones", {}).get(target["target_id"])
                if finite(old_time) and finite(new_time):
                    paired.append((new_time - old_time) / 86400000)
                elif old_time is None and finite(new_time):
                    became_reachable += 1
                elif finite(old_time) and new_time is None:
                    stopped_reaching += 1
            valid = not target["unknown"] and not current["unknown"]
            population = target["population"]
            target_deltas.append({"profile_id": profile["profile_id"], "target_id": target["target_id"],
                                  "baseline_reached": target["reached"], "candidate_reached": current["reached"],
                                  "population": population, "status": "COMPARABLE" if valid else "UNKNOWN",
                                  "attainment_delta": (current["reached"] - target["reached"]) / population if valid else None,
                                  "p50_days_delta": current["p50_days"] - target["p50_days"]
                                  if finite(current["p50_days"]) and finite(target["p50_days"]) else None,
                                  "paired_both_reached_count": len(paired),
                                  "conditional_paired_mean_days_delta": statistics.fmean(paired) if paired else None,
                                  "conditional_paired_p90_days_delta": percentile(paired, .9),
                                  "became_reachable": became_reachable, "stopped_reaching": stopped_reaching,
                                  "note": "Paired time deltas condition on both runs reaching; population attainment retains all accounts."})
    metrics = []
    for profile in baseline["summary"]["profiles"]:
        other = next(p for p in candidate["summary"]["profiles"] if p["profile_id"] == profile["profile_id"])
        for name, old in profile["metrics"].items():
            new = other["metrics"].get(name)
            if new is not None:
                valid = not old.get("unknown", 0) and not new.get("unknown", 0)
                metrics.append({"profile_id": profile["profile_id"], "metric": name,
                                "baseline_mean": old["mean"], "candidate_mean": new["mean"],
                                "status": "COMPARABLE" if valid else "UNKNOWN",
                                "mean_delta": new["mean"] - old["mean"] if valid else None})
    economy_deltas = []
    for profile in baseline["summary"]["profiles"]:
        other = next(p for p in candidate["summary"]["profiles"] if p["profile_id"] == profile["profile_id"])
        for resource in sorted(set(profile["economy"]) | set(other["economy"])):
            old, new = profile["economy"].get(resource, {}), other["economy"].get(resource, {})
            valid = not profile.get("incomplete_account_count", 0) and not other.get("incomplete_account_count", 0)
            economy_deltas.append({"profile_id": profile["profile_id"], "resource_id": resource,
                                    "status": "COMPARABLE" if valid else "UNKNOWN",
                                    **{f"{field}_delta": new.get(field, 0) - old.get(field, 0) if valid else None
                                       for field in ("inflow", "outflow", "net")},
                                    "basis": "SAME_POPULATION_TOTAL_NET_RECORDED_STATE_CHANGES"})
    population_complete = all(str(a.get("status", "COMPLETE")) == "COMPLETE" for a in list(before.values()) + list(after.values()))
    conditional = any((account.get("fidelity") or {}).get("conditional_on_model")
                      for account in list(before.values()) + list(after.values()))
    return {"schema_version": 1, "status": "PREVIEW_COMPARISON" if conditional and population_complete else
            "PAIRED_COMPARISON" if population_complete and all(r["status"] == "COMPARABLE" for r in target_deltas) else "PARTIAL_COMPARISON",
            "comparison_kind": comparison_kind,
            **({"model_accuracy_status": "INDEPENDENT_VALIDATION_REQUIRED",
                "improvement_direction": "CONDITIONAL_NOT_CERTIFIED",
                "baseline_fidelity": baseline.get("fidelity_manifest"),
                "candidate_fidelity": candidate.get("fidelity_manifest")}
               if conditional else {}),
            "baseline_snapshot_id": baseline["snapshot_id"], "candidate_snapshot_id": candidate["snapshot_id"],
            "scenario_hash": baseline["scenario_hash"], "candidate_scenario_hash": candidate["scenario_hash"],
            "paired_accounts": len(before),
            "input_contract": input_contract,
            "target_deltas": target_deltas, "metric_deltas": metrics, "economy_deltas": economy_deltas,
            "baseline_goals": evaluate_goals(baseline, goals), "candidate_goals": evaluate_goals(candidate, goals)}


def write_comparison(result: dict, output: Path) -> None:
    write_json(output / "comparison.json", result)
    write_csv(output / "target_deltas.csv", result["target_deltas"])
    write_csv(output / "metric_deltas.csv", result["metric_deltas"])
    write_csv(output / "economy_deltas.csv", result.get("economy_deltas", []))
    write_csv(output / "goal_results.csv", result["candidate_goals"])
