"""Resumable item/skill balance runs with immutable sources and independent seeds.

python -B -X utf8 -m tools.msw.balance.power_balance --work OUTSIDE_PROJECT
  --source FROZEN_SOURCE --stage baseline|fit|validate --workers 4
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import copy
import json
import math
import os
import statistics as st
import time
from pathlib import Path

from .power_balance_design import BalanceDesign, exploration_budget
from .power_balance_fit import bounds, candidate_row
from .power_balance_measure import CapacityMeter, PROTOCOL, bootstrap_ci, digest, summarize_pairs
from .power_calibration_host import CalibrationHost

TRAIN_SEEDS = (831001, 831002, 831003, 831004)
VALIDATION_SEEDS = tuple(range(941001, 941025))
AUXILIARY_SEEDS = tuple(range(951001, 951007))
METER = None
DESIGN = None
WORK = None
SOURCE = None


def save(path, value):
    if isinstance(value, dict) and value.get("stage") in ("TRAINING_BASELINE", "TRAINING_CANDIDATE", "INDEPENDENT_HOST_VALIDATION"):
        value["measurement_identity"] = METER.source_id
        value["protocol"] = PROTOCOL
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    temporary.replace(path)


def initialize(source, work):
    global METER, DESIGN, WORK, SOURCE
    SOURCE, WORK = Path(source), Path(work)
    METER = CapacityMeter(SOURCE, WORK)
    DESIGN = BalanceDesign(METER.host)


def read_result(folder, identifier):
    result = json.loads((WORK / folder / (identifier + ".json")).read_text(encoding="utf-8"))
    if result.get("protocol") != PROTOCOL or result.get("measurement_identity") != METER.source_id:
        raise ValueError("Stale measurement identity: " + identifier)
    return result


def evaluate(target, row=None, packages=None, seeds=TRAIN_SEEDS, mode=3, bootstrap=0, hints=None):
    host = CalibrationHost(SOURCE, row_overrides=DESIGN.override(target, row)) if row is not None else METER.host
    results = {}
    for package in packages or ("solo", *DESIGN.candidates(target)):
        pairs = []
        for style, budget in DESIGN.contexts(target):
            context = f"{style}-{budget}"
            treatment, control = DESIGN.pair(target, style, budget, package, host)
            prior_pairs = (hints or {}).get(package, {}).get("pairs", [])
            prior = next((p for p in prior_pairs if p["context"] == context), {})
            pairs.append({"context": context,
                          "treatment": METER.curve(treatment, context, seeds, mode, prior.get("treatment")),
                          "control": METER.curve(control, context, seeds, mode, prior.get("control"))})
        results[package] = {**summarize_pairs(pairs, bootstrap=bootstrap), "pairs": pairs}
    if host is not METER.host:
        host.verify()
    return results


def scoring(packages, selected=None):
    standalone = packages["solo"]["contribution"]
    identified = {k: v["contribution"] for k, v in packages.items() if v["contribution"] is not None}
    if selected is None:
        selected = max(identified, key=identified.get) if identified else "solo"
    high = packages[selected]["contribution"]
    return {"standalone": standalone, "high": high, "selected": selected,
            "score": .7 * standalone + .3 * high if standalone is not None and high is not None else None}


def baseline_job(target):
    started, before = time.monotonic(), METER.new_battles
    packages = evaluate(target)
    utility = exploration_budget(METER.host, target["row"]) if target["kind"] == "equipment" else None
    result = {"target": target, "packages": packages, **scoring(packages), "utility": utility,
              "seed_blocks": len(TRAIN_SEEDS), "stage": "TRAINING_BASELINE",
              "new_battles": METER.new_battles - before, "seconds": time.monotonic() - started}
    save(WORK / "baseline-results" / (target["id"] + ".json"), result)
    return {k: result[k] for k in ("score", "standalone", "high", "selected", "new_battles", "seconds")}


def fit_job(target):
    started, before = time.monotonic(), METER.new_battles
    baseline = read_result("baseline-results", target["id"])
    anchors = json.loads((WORK / "anchors.json").read_text(encoding="utf-8"))
    group = target["slot"]
    growth, maximum = (1.2, 10) if target["kind"] == "equipment" else (1.5, 5)
    total_target = anchors[group]["capacity_anchor"] / growth ** (maximum - target["tier"])
    reserved = (baseline.get("utility") or {}).get("reserved_fraction", 0)
    desired = total_target * (1 - reserved)
    selected = baseline["selected"]
    packages_to_test = ("solo", *DESIGN.candidates(target))
    initial_parameter = 0.0 if target["slot"] == "ACCESSORY" else 1.0
    trials = [{"value": initial_parameter, "row": target["row"], "score": baseline["score"],
               "packages": {k: baseline["packages"][k] for k in packages_to_test}}]
    seen = {digest(target["row"])}
    low, high = bounds(target)
    status = "SEARCHED"
    if baseline["score"] is None:
        status = "BASELINE_UNIDENTIFIED"
    elif target["slot"] == "ACCESSORY" and baseline["score"] >= desired:
        status = "NO_RESIDUAL_COMBAT_BUDGET"
    else:
        def search(reach=None, iterations=7):
            nonlocal status
            value = max(low, min(high, desired / max(.05, baseline["score"])))
            local = [trials[0]] if reach is None else []
            if reach is not None: value = 1.0
            if target["slot"] == "ACCESSORY": value = max(5, (desired - baseline["score"]) * 10)
            grid = (5, 15, 40, 100, 250, 600, 2000, 10000) if target["slot"] == "ACCESSORY" else (.01, .1, .25, .5, 1, 2, 4, 10, 20)
            for _ in range(iterations):
                row = candidate_row(target, value)
                if reach is not None: row["rangeBonusCells"] = str(reach)
                fingerprint = digest(row)
                if fingerprint in seen:
                    alternatives = []
                    for possibility in grid:
                        alternative = candidate_row(target, possibility)
                        if reach is not None: alternative["rangeBonusCells"] = str(reach)
                        if digest(alternative) not in seen: alternatives.append((possibility, alternative))
                    if not alternatives:
                        status = "QUANTIZED_OR_PARAMETER_BOUND"
                        break
                    value, row = min(alternatives, key=lambda a: abs(a[0] - value))
                    fingerprint = digest(row)
                seen.add(fingerprint)
                result = evaluate(target, row, packages_to_test, hints=baseline["packages"])
                score = scoring(result)["score"]
                trial = {"value": value, "row": row, "score": score, "packages": result}
                trials.append(trial)
                local.append(trial)
                if score is None:
                    status = "CANDIDATE_UNIDENTIFIED"
                    break
                if abs(score - desired) <= max(.075, desired * .035):
                    status = "TRAINING_TARGET_NEAR"
                    return True
                valid = sorted((t for t in local if t["score"] is not None), key=lambda t: t["value"])
                below = [t for t in valid if t["score"] < desired]
                above = [t for t in valid if t["score"] > desired]
                if below and above:
                    a = min(below, key=lambda t: abs(t["score"] - desired))
                    b = min(above, key=lambda t: abs(t["score"] - desired))
                    if a["value"] >= b["value"]:
                        # Preserve non-monotone observations; search an untested
                        # point instead of assuming a fictional monotone response.
                        status = "NONMONOTONE_RESPONSE"
                        value = a["value"]
                    else:
                        fraction = max(.2, min(.8, (desired - a["score"]) / (b["score"] - a["score"])))
                        value = a["value"] + fraction * (b["value"] - a["value"])
                elif below:
                    value = min(high, max(value * 2, value + (10 if target["slot"] == "ACCESSORY" else .1)))
                else:
                    value = max(low, value * .5)
            return False

        near = search()
        original_range = int(target["row"].get("rangeBonusCells") or 0)
        if not near and target["slot"] == "WEAPON" and original_range > 0:
            best_so_far = min(trials, key=lambda t: abs(t["score"] - desired))
            if best_so_far["score"] > desired * 1.10:
                # Ranged magic retains at least two cells; item IDs, attack class,
                # cadence and visual geometry are never rewritten for this search.
                minimum_range = 1 if target["row"]["damageType"] == "magic" else 0
                for reach in range(original_range - 1, minimum_range - 1, -1):
                    if search(reach, 5): break
    valid = [t for t in trials if t["score"] is not None]
    best = min(valid, key=lambda t: abs(t["score"] - desired)) if valid else trials[0]
    # Reselect only on the tuning seed partition, before any validation. Save
    # this decision; the holdout job cannot clamp or reselect it.
    final_packages = evaluate(target, best["row"], hints=baseline["packages"])
    result = {"target": target, "row": best["row"], "parameter": best["value"], "fit_status": status,
              "total_value_target": total_target, "combat_target": desired, "utility": baseline.get("utility"),
              "trials": [{"value": t["value"], "score": t["score"],
                          "rangeBonusCells": t["row"].get("rangeBonusCells")} for t in trials],
              "packages": final_packages, **scoring(final_packages), "stage": "TRAINING_CANDIDATE",
              "new_battles": METER.new_battles - before, "seconds": time.monotonic() - started}
    save(WORK / "fit-results" / (target["id"] + ".json"), result)
    return {k: result[k] for k in ("score", "combat_target", "fit_status", "new_battles", "seconds")}


def validation_job(target):
    started, before = time.monotonic(), METER.new_battles
    fit = read_result("fit-results", target["id"])
    selected = fit["selected"]
    packages = tuple(dict.fromkeys(("solo", selected)))
    main = evaluate(target, fit["row"], packages, VALIDATION_SEEDS, 3, 200, fit["packages"])
    auxiliary = evaluate(target, fit["row"], packages, AUXILIARY_SEEDS, 1, 0)
    scores = scoring(main, selected)
    # The same resampled seed block contains both packages and their controls.
    # This respects pairing rather than comparing two unrelated CI endpoints.
    solo_ci, high_ci = main["solo"]["ci95"], main[selected]["ci95"]
    solo_blocks = main["solo"]["seed_contributions"]
    high_blocks = main[selected]["seed_contributions"]
    synergy_ci = bootstrap_ci([h - s for s, h in zip(solo_blocks, high_blocks)])
    final_blocks = [.7 * s + .3 * h for s, h in zip(solo_blocks, high_blocks)]
    reproduced = selected == "solo" or synergy_ci[0] > 0
    result = {"target": target, "row": fit["row"], "packages": main, "auxiliary_1v1": auxiliary,
              **scores, "combat_target": fit["combat_target"], "total_value_target": fit["total_value_target"],
              "utility": fit["utility"], "fit_status": fit["fit_status"],
              "synergy_reproduced_conservative": reproduced,
              "synergy_gain_ci95": synergy_ci, "score_ci95": bootstrap_ci(final_blocks),
              "score_seed_blocks": final_blocks,
              "provisional": not reproduced or scores["score"] is None or solo_ci is None or high_ci is None,
              "seed_blocks": len(VALIDATION_SEEDS), "auxiliary_seed_blocks": len(AUXILIARY_SEEDS),
              "stage": "INDEPENDENT_HOST_VALIDATION", "maker_verified": False,
              "new_battles": METER.new_battles - before, "seconds": time.monotonic() - started}
    save(WORK / "validation-results" / (target["id"] + ".json"), result)
    return {k: result[k] for k in ("score", "combat_target", "provisional", "new_battles", "seconds")}


def make_anchors(work, targets, groups=None):
    anchors_path = work / "anchors.json"
    anchors = json.loads(anchors_path.read_text(encoding="utf-8")) if anchors_path.exists() else {}
    for group in groups or ("WEAPON", "ARMOR", "ACCESSORY", "SLOT", "UNIQUE"):
        candidates = []
        maximum = 10 if group in ("WEAPON", "ARMOR", "ACCESSORY") else 5
        for target in targets:
            if target["slot"] != group: continue
            path = work / "baseline-results" / (target["id"] + ".json")
            if not path.exists(): raise ValueError("Missing anchor measurement: " + str(path))
            result = json.loads(path.read_text(encoding="utf-8"))
            if result.get("protocol") != PROTOCOL: raise ValueError("Stale protocol: " + str(path))
            share = (result.get("utility") or {}).get("reserved_fraction", 0)
            if result["score"] is not None and result["score"] > 0 and share < 1:
                candidates.append({"id": target["id"], "tier": target["tier"], "combat": result["score"], "utility_share": share,
                                   "total_value": result["score"] / (1 - share) *
                                       (1.2 if maximum == 10 else 1.5) ** (maximum - target["tier"])})
        if not candidates: raise ValueError("No positive measured anchor: " + group)
        anchor_tier = max(c["tier"] for c in candidates)
        candidates = [c for c in candidates if c["tier"] == anchor_tier]
        anchors[group] = {"capacity_anchor": st.median(c["total_value"] for c in candidates), "members": candidates,
                          "anchor_tier": anchor_tier, "maximum_tier": maximum,
                          "fallback_from_combat_empty_top_tier": anchor_tier != maximum,
                          "definition": "highest existing tier with positive observed contribution; normalize to maximum tier only if combat-empty"}
    save(work / "anchors.json", anchors)
    return anchors


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--stage", choices=("baseline", "anchors", "fit", "validate"), required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--ids", nargs="*")
    parser.add_argument("--groups", nargs="*", choices=("WEAPON", "ARMOR", "ACCESSORY", "SLOT", "UNIQUE"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[3]
    if args.work.resolve().is_relative_to(project): raise SystemExit("Temporary work must be outside the project")
    args.work.mkdir(parents=True, exist_ok=True)
    h = CalibrationHost(args.source)
    targets = BalanceDesign(h).targets
    if args.stage == "anchors":
        print(json.dumps(make_anchors(args.work, targets, args.groups), ensure_ascii=False, indent=2))
        return
    if args.groups: targets = [t for t in targets if t["slot"] in args.groups]
    if args.ids:
        missing = set(args.ids) - {t["id"] for t in targets}
        if missing: raise SystemExit("Unknown target IDs: " + repr(sorted(missing)))
        targets = [t for t in targets if t["id"] in args.ids]
    if args.limit: targets = targets[:args.limit]
    folder = {"baseline": "baseline-results", "fit": "fit-results", "validate": "validation-results"}[args.stage]
    manifest = {"schema": 1, "stage": args.stage, "source": str(args.source.resolve()), "targets": [t["id"] for t in targets],
                "train_seeds": TRAIN_SEEDS, "validation_seeds": VALIDATION_SEEDS, "auxiliary_seeds": AUXILIARY_SEEDS,
                "workers": args.workers, "metric": PROTOCOL, "weights": [.7, .3]}
    save(args.work / (args.stage + "-manifest.json"), manifest)
    if args.resume:
        identity_meter = CapacityMeter(args.source, args.work)
        missing = []
        for t in targets:
            path = args.work / folder / (t["id"] + ".json")
            if not path.exists():
                missing.append(t)
            else:
                old = json.loads(path.read_text(encoding="utf-8"))
                if old.get("protocol") != PROTOCOL or old.get("measurement_identity") != identity_meter.source_id:
                    raise SystemExit("Refusing to reuse stale result; choose a new work folder: " + str(path))
        save(args.work / "reference-population.json", {"protocol": PROTOCOL, "source_id": identity_meter.source_id,
            "opponents": identity_meter.reference_specs, "threats": identity_meter.threats})
        identity_meter.close()
        targets = missing
    job = {"baseline": baseline_job, "fit": fit_job, "validate": validation_job}[args.stage]
    errors = []
    with cf.ProcessPoolExecutor(max_workers=args.workers, initializer=initialize, initargs=(str(args.source), str(args.work))) as pool:
        jobs = {pool.submit(job, target): target["id"] for target in targets}
        for count, future in enumerate(cf.as_completed(jobs), 1):
            identifier = jobs[future]
            try:
                result = future.result()
                print(json.dumps({"completed": count, "total": len(jobs), "id": identifier, **result}, ensure_ascii=False), flush=True)
            except Exception as exc:
                errors.append({"id": identifier, "error": repr(exc)})
                print(json.dumps({"id": identifier, "error": repr(exc)}, ensure_ascii=False), flush=True)
    save(args.work / (args.stage + "-completion.json"), {"completed_jobs": len(targets) - len(errors), "errors": errors})
    if errors: raise SystemExit(1)


if __name__ == "__main__":
    main()
