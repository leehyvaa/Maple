"""Explicit numerical candidate rounds on frozen mLua inputs and disjoint seeds.

The JSON plan lives outside the project. It declares target IDs, desired measured
contributions and parameter patches, never fake battle results. A development
round selects the row AND the named synergy before independent validation. The
existing paired 3v3 meter, authored catalog limits and no-skill controls are used.
No production effects, seeds, historical reports or reference inputs are mutated.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import copy
import hashlib
import json
import random
from pathlib import Path

from tools.msw import mlua_test_harness

from . import power_balance as engine
from .power_balance_measure import bootstrap_ci, digest
from .power_unique_stage_compare import freeze_source, save

STATE = {}


def seed_partition(plan):
    """Pin reproducible partitions; reject overlap with every prior built-in round."""
    from .power_balance_refine import DEV_SEEDS, FINAL_SEEDS, FINAL_AUX_SEEDS
    from .power_unique_stage_compare import DEVELOPMENT, FINAL, AUXILIARY
    old = set(engine.TRAIN_SEEDS + engine.VALIDATION_SEEDS + engine.AUXILIARY_SEEDS
              + DEV_SEEDS + FINAL_SEEDS + FINAL_AUX_SEEDS + DEVELOPMENT + FINAL + AUXILIARY)
    old.update(plan.get("excluded_seeds", []))
    rng = random.Random(int(plan["seed_salt"]))
    selected = rng.sample(range(10_000_000, 2_100_000_000), 1000)
    available = [s for s in selected if s not in old]
    counts = (int(plan.get("development_count", 12)), int(plan.get("validation_count", 48)),
              int(plan.get("auxiliary_count", 8)))
    if not 8 <= counts[0] <= 128 or not 24 <= counts[1] <= 256 or not 4 <= counts[2] <= 64:
        raise ValueError("Insufficient or excessive seed counts")
    a, b, c = counts
    return {"development": available[:a], "validation": available[a:a+b], "auxiliary": available[a+b:a+b+c]}


def patched_row(target, candidate):
    """Change declared existing effect fields only; catalog validation remains on."""
    row = copy.deepcopy(target["row"])
    if set(candidate) - {"name", "parameters", "cells"}:
        raise ValueError("Unknown candidate fields")
    if "parameters" in candidate:
        if target["kind"] not in ("unique", "slot"):
            raise ValueError("Skill parameters on an equipment target")
        parameters = json.loads(row["parametersJson"])
        for key, value in candidate["parameters"].items():
            if key not in parameters or isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("Not an existing numerical skill parameter: " + key)
            parameters[key] = value
        row["parametersJson"] = json.dumps(parameters, ensure_ascii=False, separators=(",", ":"))
    allowed = {"attack", "physicalReduction", "magicReduction", "elementResistJson", "optionsJson"}
    for key, value in candidate.get("cells", {}).items():
        if target["kind"] != "equipment" or key not in allowed or key not in row:
            raise ValueError("Disallowed equipment field: " + key)
        row[key] = str(value)
    return row


def initialize(source, work, plan, identity, seeds):
    engine.initialize(source, work)
    STATE.update(work=Path(work), identity=identity, plan=plan, seeds=seeds,
                 targets={t["id"]: t for t in engine.DESIGN.targets})


def select_development(trials, desired):
    # The whole choice, including the synergy package, is made on development.
    valid = [r for r in trials if r["score"] is not None]
    if not valid:
        raise ValueError("No identifiable development contribution")
    return min(valid, key=lambda r: (abs(r["score"] - desired), r["name"] != "unchanged"))


def budget_fields(spec, target):
    """Keep estimated exploration credit distinct from the measured combat target."""
    desired = float(spec["desired_pp"])
    total = float(spec.get("total_value_target_pp", desired))
    utility = copy.deepcopy(spec.get("exploration_reservation"))
    if not 0 <= desired <= total < float("inf") or total <= 0:
        raise ValueError("Invalid total/combat budget")
    if utility is None:
        if total != desired or desired <= 0:
            raise ValueError("Exploration credit requires explicit reservation evidence")
    else:
        share = float(utility["reserved_fraction"])
        if target["kind"] not in ("equipment", "slot", "unique") or not 0 <= share <= 1:
            raise ValueError("Invalid utility reservation")
        if target["kind"] != "equipment" and (utility.get("scope") != "NONCOMBAT_ONLY"
                or not utility.get("valuation_method") or not utility.get("valued_effects")):
            raise ValueError("Skill utility requires explicit noncombat-effect valuation, not low combat performance")
        if abs(total * (1 - share) - desired) > 1e-8 * max(1, total):
            raise ValueError("Combat target disagrees with reserved exploration credit")
    return {"combat_target": desired, "total_value_target": total, "utility": utility}


def tuning_job(spec):
    target = STATE["targets"][spec["id"]]
    work = STATE["work"]
    budgets = budget_fields(spec, target)
    trials = []
    options = [{"name": "unchanged"}] + spec["candidates"]
    seen = set()
    for candidate in options:
        row = patched_row(target, candidate)
        fingerprint = digest(row)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        file = work / "trials" / target["id"] / (digest(candidate)[:16] + ".json")
        if file.exists():
            trial = json.loads(file.read_text(encoding="utf-8"))
            if trial["round_identity"] != STATE["identity"] or trial["row"] != row:
                raise ValueError("Stale candidate trial")
        else:
            before = engine.METER.new_battles
            packages = engine.evaluate(target, row, seeds=STATE["seeds"]["development"])
            trial = {"round_identity": STATE["identity"], "name": candidate["name"], "row": row,
                     "packages": packages, **engine.scoring(packages),
                     "new_battles": engine.METER.new_battles - before}
            save(file, trial)
        trials.append(trial)
        print(json.dumps({"phase": "trial", "id": target["id"], "name": trial["name"],
                          "score": trial["score"], "solo": trial["standalone"],
                          "selected": trial["selected"]}, ensure_ascii=False), flush=True)
    best = select_development(trials, spec["desired_pp"])
    baseline = next(t for t in trials if t["name"] == "unchanged")
    previous = None
    if spec.get("previous_id"):
        previous_target = STATE["targets"][spec["previous_id"]]
        packages = engine.evaluate(previous_target, seeds=STATE["seeds"]["development"])
        previous = {"target": previous_target, **engine.scoring(packages)}
    result = {**best, "target": target, "round_identity": STATE["identity"],
              **budgets, "fit_status": "EXPLICIT_NUMERIC_DEVELOPMENT_SELECTION",
              "development_seeds": STATE["seeds"]["development"],
              "baseline_selection": {k: baseline[k] for k in ("score", "standalone", "high", "selected")},
              "previous_selection": previous, "stage": "TRAINING_CANDIDATE",
              "trials": [{k: t[k] for k in ("name", "score", "standalone", "high", "selected", "row")} for t in trials]}
    engine.METER.host.verify()
    engine.save(work / "fit-results" / (target["id"] + ".json"), result)
    return {"id": target["id"], "chosen": best["name"], "before": baseline["score"],
            "score": best["score"], "target": spec["desired_pp"]}


def measure_final(target, row, selected):
    names = tuple(dict.fromkeys(("solo", selected)))
    packages = engine.evaluate(target, row, names, STATE["seeds"]["validation"], 3, 500)
    solo = packages["solo"]["seed_contributions"]
    high = packages[selected]["seed_contributions"]
    blocks = [.7 * s + .3 * h for s, h in zip(solo, high)]
    synergy = bootstrap_ci([h-s for s, h in zip(solo, high)], 500)
    scored = engine.scoring(packages, selected)
    reproduced = selected == "solo" or synergy[0] > 0
    reproducible_blocks = blocks if reproduced else solo
    return {**scored, "packages": packages, "score_seed_blocks": blocks,
            "score_ci95": bootstrap_ci(blocks, 500), "synergy_gain_ci95": synergy,
            "synergy_reproduced_conservative": reproduced,
            "reproducible_score": scored["score"] if reproduced else scored["standalone"],
            "reproducible_score_seed_blocks": reproducible_blocks,
            "reproducible_score_ci95": bootstrap_ci(reproducible_blocks, 500),
            "provisional": selected != "solo" and not reproduced}


def validation_job(spec):
    target = STATE["targets"][spec["id"]]
    fit = json.loads((STATE["work"] / "fit-results" / (target["id"] + ".json")).read_text(encoding="utf-8"))
    if fit["round_identity"] != STATE["identity"]:
        raise ValueError("Stale development selection")
    before = engine.METER.new_battles
    measured = measure_final(target, fit["row"], fit["selected"])
    baseline = measure_final(target, None, fit["baseline_selection"]["selected"])
    delta = [b-a for a,b in zip(baseline["score_seed_blocks"], measured["score_seed_blocks"])]
    previous = fit["previous_selection"]
    if previous is not None:
        previous = measure_final(previous["target"], None, previous["selected"])
    names = tuple(dict.fromkeys(("solo", fit["selected"])))
    auxiliary = engine.evaluate(target, fit["row"], names, STATE["seeds"]["auxiliary"], 1)
    result = {**fit, **measured, "round_identity": STATE["identity"],
              "baseline_independent": baseline, "previous_stage_independent": previous,
              "difference_pp": measured["score"]-baseline["score"],
              "difference_ci95": bootstrap_ci(delta, 500), "auxiliary_1v1": auxiliary,
              "seed_blocks": len(STATE["seeds"]["validation"]),
              "auxiliary_seed_blocks": len(STATE["seeds"]["auxiliary"]),
              "maker_verified": False, "stage": "INDEPENDENT_HOST_VALIDATION",
              "new_battles": engine.METER.new_battles - before}
    engine.METER.host.verify()
    engine.save(STATE["work"] / "validation-results" / (target["id"] + ".json"), result)
    return {"id": target["id"], "before": baseline["score"], "score": measured["score"],
            "target": spec["desired_pp"], "difference_ci95": result["difference_ci95"],
            "provisional": measured["provisional"], "new_battles": result["new_battles"]}


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--stage", choices=("tune", "validate"), required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    root, work = args.root.resolve(), args.work.resolve()
    if work.is_relative_to(root) or root.is_relative_to(work) or args.plan.resolve().is_relative_to(root):
        raise SystemExit("Plans, raw copies and temporary measurements belong outside the project")
    if not 1 <= args.workers <= 8:
        raise SystemExit("Invalid worker count")
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    seeds = seed_partition(plan)
    source = work / "input"
    hashes = freeze_source(root, source)
    names = ("power_balance_candidate_round.py", "power_balance.py", "power_balance_measure.py",
             "power_balance_design.py", "power_unique_stage_compare.py", "power_calibration_host.py",
             "power_host.py", "power_sampling.py")
    policies = {n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in names}
    policies["mlua_test_harness.py"] = hashlib.sha256(Path(mlua_test_harness.__file__).read_bytes()).hexdigest()
    identity = digest({"source": hashes, "plan": plan, "seeds": seeds, "policies": policies})
    manifest = work / "round-manifest.json"
    if manifest.exists() and json.loads(manifest.read_text(encoding="utf-8"))["identity"] != identity:
        raise SystemExit("Round changed; preserve this run and choose a new work directory")
    save(manifest, {"identity": identity, "plan": plan, "seeds": seeds, "policies": policies})
    initialize(source, work, plan, identity, seeds)
    specs = plan["targets"]
    if len({s["id"] for s in specs}) != len(specs):
        raise ValueError("Duplicate target IDs")
    folder = "fit-results" if args.stage == "tune" else "validation-results"
    pending = []
    for spec in specs:
        if spec["id"] not in STATE["targets"] or spec["desired_pp"] < 0:
            raise ValueError("Unknown target or nonpositive target budget")
        path = work / folder / (spec["id"] + ".json")
        if path.exists():
            if not args.resume or json.loads(path.read_text(encoding="utf-8"))["round_identity"] != identity:
                raise ValueError("Use matching --resume for existing results")
        else:
            pending.append(spec)
    save(work / "reference-population.json", {"opponents": engine.METER.reference_specs, "threats": engine.METER.threats})
    engine.METER.close()
    errors = []
    job = tuning_job if args.stage == "tune" else validation_job
    with cf.ProcessPoolExecutor(max_workers=args.workers, initializer=initialize,
            initargs=(str(source), str(work), plan, identity, seeds)) as pool:
        futures = {pool.submit(job, s): s["id"] for s in pending}
        for future in cf.as_completed(futures):
            try:
                print(json.dumps({"phase": args.stage, **future.result()}, ensure_ascii=False), flush=True)
            except Exception as exc:
                error = {"id": futures[future], "error": repr(exc)}
                errors.append(error)
                print(json.dumps(error, ensure_ascii=False), flush=True)
    save(work / (args.stage + "-completion.json"), {"identity": identity,
        "expected": len(specs), "completed_this_invocation": len(pending)-len(errors), "errors": errors})
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
