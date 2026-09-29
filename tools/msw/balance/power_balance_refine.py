"""A separate tuning round after the first holdout exposed training overfit.

The old results are immutable. A declared subset of the old holdout is now
development data, NEVER final evidence. Final seeds are disjoint and selected
before this round writes a candidate. Actual mLua fights and paired controls are
unchanged; the parent run's full-input battle cache is reused, not its scores.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import copy
import hashlib
import json
import random
import time
from pathlib import Path

from . import power_balance as engine
from .power_balance_fit import bounds, candidate_row
from .power_balance_measure import PROTOCOL, bootstrap_ci, digest


DEV_SEEDS = tuple(engine.TRAIN_SEEDS) + tuple(engine.VALIDATION_SEEDS[:12])
FINAL_SEEDS = tuple(random.Random(2026092702).sample(range(1100000, 2100000000), 24))
FINAL_AUX_SEEDS = tuple(random.Random(2026092703).sample(range(1100000, 2100000000), 6))
ROUND = None
IDENTITY = None
ITERATIONS = 3


def initialize(source, work, destination, identity, iterations):
    global ROUND, IDENTITY, ITERATIONS
    engine.initialize(source, work)
    ROUND, IDENTITY, ITERATIONS = Path(destination), identity, iterations


def write_record(folder, identifier, record):
    record["refinement_identity"] = IDENTITY
    engine.save(ROUND / folder / (identifier + ".json"), record)


def tuning_identity(parent_fit):
    return digest({"target": parent_fit["target"], "row": parent_fit["row"],
                   "combat_target": parent_fit["combat_target"],
                   "measurement_identity": parent_fit["measurement_identity"]})


def tuning_job(target):
    start = time.monotonic()
    old = engine.read_result("fit-results", target["id"])
    old_base = engine.read_result("baseline-results", target["id"])
    before = engine.METER.new_battles
    baseline_packages = engine.evaluate(target, seeds=DEV_SEEDS)
    baseline = {**old_base, "packages": baseline_packages, **engine.scoring(baseline_packages),
                "seed_blocks": len(DEV_SEEDS), "development_seeds": list(DEV_SEEDS),
                "stage": "TRAINING_BASELINE", "new_battles": engine.METER.new_battles - before}
    write_record("baseline-results", target["id"], baseline)
    before = engine.METER.new_battles
    desired = old["combat_target"]
    trials = []
    seen = set()

    def observe(row, parameter, known=None):
        key = digest(row)
        if key in seen:
            return next(t for t in trials if digest(t["row"]) == key)
        packages = known or engine.evaluate(target, row, seeds=DEV_SEEDS)
        scored = engine.scoring(packages)
        trial = {"row": row, "value": parameter, "packages": packages, **scored}
        seen.add(key)
        trials.append(trial)
        return trial

    observe(target["row"], 0.0 if target["slot"] == "ACCESSORY" else 1.0, baseline_packages)
    current = observe(old["row"], old["parameter"])
    low, high = bounds(target)
    status = "DEVELOPMENT_REMEASURED"
    locked_accessory = target["slot"] == "ACCESSORY" and baseline["score"] >= desired
    for _ in range(ITERATIONS):
        valid = [t for t in trials if t["score"] is not None]
        if not valid:
            status = "NO_IDENTIFIABLE_SCORE"
            break
        current = min(valid, key=lambda t: abs(t["score"] - desired))
        if locked_accessory:
            status = "EXISTING_OPTIONS_EXCEED_RESIDUAL_BUDGET"
            break
        if abs(current["score"] - desired) <= max(.08, desired * .06):
            status = "DEVELOPMENT_TARGET_NEAR"
            break
        below = [t for t in valid if t["score"] < desired]
        above = [t for t in valid if t["score"] > desired]
        if below and above:
            a = min(below, key=lambda t: abs(t["score"] - desired))
            b = min(above, key=lambda t: abs(t["score"] - desired))
            if a["value"] < b["value"]:
                fraction = max(.2, min(.8, (desired - a["score"]) / (b["score"] - a["score"])))
                value = a["value"] + fraction * (b["value"] - a["value"])
            else:
                status = "NONMONOTONE_DEVELOPMENT_RESPONSE"
                value = current["value"] * (.7 if current["score"] > desired else 1.4)
        elif target["slot"] == "ACCESSORY":
            value = current["value"] + max(5., (desired - current["score"]) * 20)
        else:
            value = current["value"] * max(.35, min(3., desired / max(.05, current["score"])))
        value = min(high, max(low, value))
        row = candidate_row(target, value)
        if target["slot"] == "WEAPON":
            row["rangeBonusCells"] = current["row"]["rangeBonusCells"]
        if digest(row) in seen:
            status = "QUANTIZED_OR_PARAMETER_BOUND"
            break
        observe(row, value)
    valid = [t for t in trials if t["score"] is not None]
    best = min(valid, key=lambda t: abs(t["score"] - desired)) if valid else trials[0]
    result = {**old, "row": best["row"], "parameter": best["value"], "packages": best["packages"],
              **engine.scoring(best["packages"]), "fit_status": status,
              "parent_candidate_identity": tuning_identity(old),
              "development_seeds": list(DEV_SEEDS), "seed_blocks": len(DEV_SEEDS),
              "previous_holdout_reclassified_as_development": list(engine.VALIDATION_SEEDS[:12]),
              "trials": [{"value": t["value"], "score": t["score"], "selected": t["selected"],
                          "row": t["row"]} for t in trials],
              "stage": "TRAINING_CANDIDATE", "new_battles": engine.METER.new_battles - before,
              "seconds": time.monotonic() - start}
    write_record("fit-results", target["id"], result)
    return {"id": target["id"], "before": baseline["score"], "score": result["score"],
            "target": desired, "fit_status": status, "new_battles": result["new_battles"]}


def validation_job(target):
    before = engine.METER.new_battles
    fit = json.loads((ROUND / "fit-results" / (target["id"] + ".json")).read_text(encoding="utf-8"))
    if fit.get("refinement_identity") != IDENTITY:
        raise ValueError("Stale refinement candidate: " + target["id"])
    selected = fit["selected"]
    packages = tuple(dict.fromkeys(("solo", selected)))
    measured = engine.evaluate(target, fit["row"], packages, FINAL_SEEDS, 3, 200)
    original = engine.evaluate(target, None, packages, FINAL_SEEDS, 3, 200)
    auxiliary = engine.evaluate(target, fit["row"], packages, FINAL_AUX_SEEDS, 1)
    score = engine.scoring(measured, selected)
    before_score = engine.scoring(original, selected)
    solo = measured["solo"]["seed_contributions"]
    high = measured[selected]["seed_contributions"]
    blocks = [.7 * s + .3 * h for s, h in zip(solo, high)]
    synergy_ci = bootstrap_ci([h - s for s, h in zip(solo, high)])
    reproduced = selected == "solo" or synergy_ci[0] > 0
    result = {**fit, **score, "packages": measured, "auxiliary_1v1": auxiliary,
              "candidate_identity": digest(fit["row"]), "baseline_same_package": before_score,
              "baseline_same_package_records": original,
              "final_seeds": list(FINAL_SEEDS), "auxiliary_seeds": list(FINAL_AUX_SEEDS),
              "seed_blocks": len(FINAL_SEEDS), "auxiliary_seed_blocks": len(FINAL_AUX_SEEDS),
              "score_ci95": bootstrap_ci(blocks), "score_seed_blocks": blocks,
              "synergy_gain_ci95": synergy_ci, "synergy_reproduced_conservative": reproduced,
              "provisional": not reproduced, "maker_verified": False,
              "stage": "INDEPENDENT_HOST_VALIDATION", "new_battles": engine.METER.new_battles - before,
              "final_target_error_pp": abs(score["score"] - fit["combat_target"]),
              "baseline_target_error_pp": abs(before_score["score"] - fit["combat_target"])}
    write_record("validation-results", target["id"], result)
    return {"id": target["id"], "before": before_score["score"], "score": score["score"],
            "target": fit["combat_target"], "provisional": not reproduced,
            "new_battles": result["new_battles"]}


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--stage", choices=("tune", "validate"), required=True)
    parser.add_argument("--groups", nargs="+")
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[3]
    if args.work.resolve().is_relative_to(project):
        raise SystemExit("Refinement work must be outside the project")
    if args.workers < 1 or args.iterations < 0:
        raise SystemExit("Invalid worker/iteration count")
    old_seeds = set(engine.TRAIN_SEEDS + engine.VALIDATION_SEEDS + engine.AUXILIARY_SEEDS)
    if old_seeds.intersection(FINAL_SEEDS + FINAL_AUX_SEEDS) or set(FINAL_SEEDS).intersection(FINAL_AUX_SEEDS):
        raise AssertionError("Seed partitions overlap")
    engine.initialize(args.source, args.work)
    targets = engine.DESIGN.targets
    if args.groups:
        missing = set(args.groups) - {t["slot"] for t in targets}
        if missing:
            raise SystemExit("Unknown groups: " + repr(sorted(missing)))
        targets = [t for t in targets if t["slot"] in args.groups]
    if args.ids:
        missing = set(args.ids) - {t["id"] for t in targets}
        if missing:
            raise SystemExit("Unknown targets: " + repr(sorted(missing)))
        targets = [t for t in targets if t["id"] in args.ids]
    destination = args.work / "refined"
    identity_data = {"protocol": PROTOCOL, "source_identity": engine.METER.source_id,
                     "development_seeds": list(DEV_SEEDS), "final_seeds": list(FINAL_SEEDS),
                     "auxiliary_seeds": list(FINAL_AUX_SEEDS), "iterations": args.iterations,
                     "anchors": json.loads((args.work / "anchors.json").read_text(encoding="utf-8")),
                     "policy_hashes": {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                        for name in ("power_balance_refine.py", "power_balance.py", "power_balance_design.py", "power_balance_fit.py")}}
    identity = digest(identity_data)
    manifest = destination / "refinement-manifest.json"
    if manifest.exists() and json.loads(manifest.read_text(encoding="utf-8"))["identity"] != identity:
        raise SystemExit("Refinement policy changed; retain this round and select a new external work copy")
    engine.save(manifest, {"identity": identity, **identity_data})
    for name in ("anchors.json", "reference-population.json"):
        path = args.work / name
        if path.exists():
            engine.save(destination / name, json.loads(path.read_text(encoding="utf-8")))
    folder = "fit-results" if args.stage == "tune" else "validation-results"
    pending = []
    for target in targets:
        old = engine.read_result("fit-results", target["id"])
        output = destination / folder / (target["id"] + ".json")
        if args.resume and output.exists():
            record = json.loads(output.read_text(encoding="utf-8"))
            if record.get("refinement_identity") != identity or record.get("parent_candidate_identity") != tuning_identity(old):
                raise SystemExit("Stale refined result: " + target["id"])
        else:
            pending.append(target)
    engine.METER.close()
    job = tuning_job if args.stage == "tune" else validation_job
    errors = []
    with cf.ProcessPoolExecutor(max_workers=args.workers, initializer=initialize,
            initargs=(str(args.source), str(args.work), str(destination), identity, args.iterations)) as pool:
        jobs = {pool.submit(job, target): target["id"] for target in pending}
        for count, future in enumerate(cf.as_completed(jobs), 1):
            try:
                result = future.result()
                print(json.dumps({"completed": count, "total": len(jobs), **result}, ensure_ascii=False), flush=True)
            except Exception as exc:
                error = {"id": jobs[future], "error": repr(exc)}
                errors.append(error)
                print(json.dumps(error, ensure_ascii=False), flush=True)
    engine.save(destination / (args.stage + "-completion-" + digest([t["id"] for t in targets])[:12] + ".json"),
                {"targets": [t["id"] for t in targets], "completed_jobs": len(pending) - len(errors), "errors": errors})
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
