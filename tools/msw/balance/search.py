"""Bounded explicit parameter search; no monotonicity assumption or live edits."""
from __future__ import annotations
import itertools
from pathlib import Path
from .catalog_snapshot import InputError, write_json
from .compare import evaluate_goals, compare_reports, write_comparison
from .scenario_schema import validate_scenario


def candidate_overlays(snapshot, plan):
    if not isinstance(plan, dict) or plan.get("schema_version") != 1:
        raise InputError("Search plan requires schema_version 1")
    if set(plan) - {"schema_version", "intent", "parameters", "goals", "max_candidates"}:
        raise InputError("Unknown search-plan fields")
    parameters = plan.get("parameters", [])
    if not parameters or len(parameters) > 6:
        raise InputError("Search needs 1..6 explicit source parameters")
    maximum = plan.get("max_candidates", 16)
    if type(maximum) is not int or not 1 <= maximum <= 32:
        raise InputError("max_candidates must be 1..32")
    count = 1
    for parameter in parameters:
        if not isinstance(parameter.get("values"), list) or not parameter["values"]:
            raise InputError("Each parameter needs explicit candidate values")
        count *= len(parameter["values"])
    if count > maximum:
        raise InputError(f"Grid has {count} candidates, exceeding explicit limit {maximum}")
    for values in itertools.product(*(p["values"] for p in parameters)):
        changes = []
        for parameter, value in zip(parameters, values):
            changes.append({key: val for key, val in parameter.items() if key != "values"} | {"new_value": value})
        yield {"schema_version": 1, "base_snapshot_id": snapshot.snapshot_id,
               "intent": plan.get("intent", "Explicit bounded parameter comparison"), "changes": changes}


def run_sweep(snapshot, scenario, plan, output: Path, run_once):
    scenario = validate_scenario(scenario, snapshot)
    candidates = list(candidate_overlays(snapshot, plan))
    goals = plan.get("goals")
    if goals is None:
        raise InputError("Search requires explicit measurable goals; natural-language intent alone is not a threshold")
    results = []
    baseline_path = output / "baseline"
    baseline_path.mkdir(parents=True, exist_ok=True)
    baseline = run_once(snapshot, scenario, baseline_path)
    baseline_goals = evaluate_goals(baseline, goals)
    for index, overlay in enumerate(candidates):
        folder = output / f"candidate_{index:03d}"
        folder.mkdir(parents=True, exist_ok=False)
        write_json(folder / "overlay.json", overlay)
        try:
            candidate = snapshot.apply_overlay(overlay, folder / "inputs")
            report_path = folder / "result"
            report_path.mkdir()
            report = run_once(candidate, scenario, report_path)
            comparison = compare_reports(baseline, report, goals)
            write_comparison(comparison, folder / "comparison")
            evaluated = evaluate_goals(report, goals)
            hard = [g for g in evaluated if g["priority"] == "hard"]
            incomplete = any(a.get("status") != "COMPLETE" for a in report.get("accounts", []))
            if incomplete or any(g["status"] == "UNKNOWN" for g in evaluated):
                status = "UNKNOWN"
            elif any(g["status"] == "UNVALIDATED" for g in evaluated):
                # A conditional model estimate is neither a certified improvement
                # nor a demonstrated infeasible design. Preserve the missing evidence.
                status = "UNVALIDATED"
            else:
                status = "FEASIBLE" if all(g["status"] == "PASS" for g in hard) else "INFEASIBLE"
            results.append({"index": index, "snapshot_id": candidate.snapshot_id, "status": status,
                            "changes": overlay["changes"], "goals": evaluated, "report": f"candidate_{index:03d}/result/report.json",
                            "report_status": report["status"],
                            "independent_validation_required": status == "UNVALIDATED",
                            "feasibility_scope": "ONLY_EXPLICIT_GOALS_NOT_ALL_GAME_DESIGN_TARGETS"})
        except (InputError, ValueError, RuntimeError) as exc:
            results.append({"index": index, "status": "FAILED_NO_ESTIMATE", "type": type(exc).__name__,
                            "detail": str(exc)[:1000], "changes": overlay["changes"]})
        write_json(output / "search_progress.json", {"candidates": results, "expected_count": len(candidates)})
    snapshot.verify()
    result = {"schema_version": 1, "status": "SEARCH_FINISHED", "original_intent": plan.get("intent", ""),
              "baseline_goals": baseline_goals, "candidates": results,
              "feasible_candidate_indexes": [r["index"] for r in results if r["status"] == "FEASIBLE"],
              "unvalidated_candidate_indexes": [r["index"] for r in results if r["status"] == "UNVALIDATED"],
              "automatic_source_changes": False, "unknown_is_not_success": True}
    write_json(output / "search_result.json", result)
    return result
