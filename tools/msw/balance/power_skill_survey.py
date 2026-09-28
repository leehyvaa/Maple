"""A complete skill population with development-selected highs and held-out means.

This measures existing effects only. It never publishes a target growth curve as
an observed average, drops negative skills from a grade mean, or treats utility
as a convenient credit for a weak combat skill. Effects, references and seeds are
pinned outside the project. Candidate tuning needs its own later seed partition.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import copy
import hashlib
import json
import statistics as st
from pathlib import Path

from . import power_balance as engine
from .power_balance_candidate_round import seed_partition
from .power_balance_measure import CONTEXTS, bootstrap_ci, digest, stripped_build, summarize_pairs
from .power_balance_report import dump_csv
from .power_unique_stage_compare import freeze_source, save

STATE = {}


def initialize(source, work, identity, seeds):
    engine.initialize(source, work)
    STATE.update(work=Path(work), identity=identity, seeds=seeds,
                 targets={t["id"]: t for t in engine.DESIGN.targets if t["kind"] in ("slot", "unique")})


def measure_skill(identifier):
    target = STATE["targets"][identifier]
    work, identity, seeds = STATE["work"], STATE["identity"], STATE["seeds"]
    path = work / "results" / (identifier + ".json")
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old["identity"] != identity:
            raise ValueError("Stale skill survey: " + identifier)
        return old["summary"]
    count = engine.METER.new_battles
    development_path = work / "development" / (identifier + ".json")
    if development_path.exists():
        development = json.loads(development_path.read_text(encoding="utf-8"))
        if development["identity"] != identity:
            raise ValueError("Stale high selection")
    else:
        packages = engine.evaluate(target, seeds=seeds["development"])
        development = {"identity": identity, "target": target, "packages": packages,
                       **engine.scoring(packages), "seeds": seeds["development"]}
        save(development_path, development)
    selected = development["selected"]
    names = tuple(dict.fromkeys(("solo", selected)))
    packages = engine.evaluate(target, packages=names, seeds=seeds["validation"], bootstrap=300)
    solo, high = packages["solo"]["seed_contributions"], packages[selected]["seed_contributions"]
    blocks = [.7*a + .3*b for a, b in zip(solo, high)]
    synergy_ci = bootstrap_ci([b-a for a, b in zip(solo, high)], 300)
    score = engine.scoring(packages, selected)
    high_reproduced = selected == "solo" or synergy_ci[0] > 0
    # User-facing balance policy only gives the 30% synergy credit when the
    # independently held-out seed blocks reproduce a positive synergy gain.
    # Keep the raw 70:30 score for auditability, but never let an unreproduced
    # development high inflate a grade mean or the derived public grade score.
    reproducible_blocks = blocks if high_reproduced else solo
    reproducible_score = score["score"] if high_reproduced else score["standalone"]
    auxiliary = engine.evaluate(target, packages=names, seeds=seeds["auxiliary"], mode=1)
    summary = {"id": identifier, "name": target["label"], "kind": target["kind"], "tier": target["tier"],
               **score, "score_ci_low": bootstrap_ci(blocks, 300)[0],
               "score_ci_high": bootstrap_ci(blocks, 300)[1],
               "high_reproduced": high_reproduced,
               "reproducible_score": reproducible_score,
               "reproducible_score_ci_low": bootstrap_ci(reproducible_blocks, 300)[0],
               "reproducible_score_ci_high": bootstrap_ci(reproducible_blocks, 300)[1],
               "positive_score": reproducible_score > 0,
               "saturated_contexts": max(p["saturated_contexts"] for p in packages.values()),
               "new_battles": engine.METER.new_battles - count}
    engine.METER.host.verify()
    save(path, {"identity": identity, "target": target, "development": development,
                "packages": packages, "summary": summary, "score_seed_blocks": blocks,
                "reproducible_score_seed_blocks": reproducible_blocks,
                "synergy_gain_ci95": synergy_ci, "auxiliary": auxiliary,
                "seeds": seeds, "maker_verified": False})
    return summary


def stat_reference():
    """Local conversion: actual contribution of five primary points / five.

    It is a measured local reference, not a universal additive law. Its complete
    seed blocks and uncertainty stay in the report, separate from item mathematics.
    """
    path = STATE["work"] / "stat-reference.json"
    if path.exists():
        previous = json.loads(path.read_text(encoding="utf-8"))
        if previous["identity"] != STATE["identity"]:
            raise ValueError("Stale stat reference")
        return previous
    pairs = []
    before = engine.METER.new_battles
    for style, budget in CONTEXTS:
        context = f"{style}-{budget}"
        baseline = stripped_build(style, budget)
        raised = copy.deepcopy(baseline)
        raised["character"]["stats"]["str" if style == "physical" else "int"] += 5
        a = engine.METER.host.freeze(baseline, omit_unique=True)
        b = engine.METER.host.freeze(raised, omit_unique=True)
        pairs.append({"context": context,
                      "control": engine.METER.curve(a, context, STATE["seeds"]["validation"]),
                      "treatment": engine.METER.curve(b, context, STATE["seeds"]["validation"])})
    measured = summarize_pairs(pairs, bootstrap=300)
    blocks = [v/5 for v in measured["seed_contributions"]]
    result = {"identity": STATE["identity"], "pairs": pairs, "measured": measured,
              "points_per_stat": 10, "measured_pp_per_stat": st.mean(blocks),
              "pp_per_stat_ci95": bootstrap_ci(blocks, 300), "seed_blocks": blocks,
              "new_battles": engine.METER.new_battles - before, "local_conversion_only": True}
    save(path, result)
    return result


def summarize(work, identity, targets):
    records = []
    for target in targets:
        path = work / "results" / (target["id"] + ".json")
        if path.exists():
            record = json.loads(path.read_text(encoding="utf-8"))
            if record["identity"] != identity:
                raise ValueError("Mixed survey results")
            records.append(record)
    levels = []
    for kind in ("slot", "unique"):
        previous = None
        for tier in range(1, 6):
            expected = [t for t in targets if t["kind"] == kind and t["tier"] == tier]
            group = [r for r in records if r["target"]["kind"] == kind and r["target"]["tier"] == tier]
            if not expected:
                continue
            complete = len(expected) == len(group)
            values = [r["summary"].get("reproducible_score",
                      r["summary"]["score"] if r["summary"].get("high_reproduced", True)
                      else r["summary"]["standalone"]) for r in group]
            mean = st.mean(values) if values else None
            levels.append({"kind": kind, "tier": tier, "expected": len(expected), "completed": len(group),
                           "complete_population": complete, "mean_pp": mean,
                           "growth": mean/previous if complete and previous and previous > 0 else None,
                           "nonpositive": sum(v <= 0 for v in values),
                           "unreproduced_highs": sum(not r["summary"]["high_reproduced"] for r in group)})
            previous = mean if complete else None
    dump_csv(work / "skills.csv", [r["summary"] for r in records])
    dump_csv(work / "grade-means.csv", levels)
    save(work / "verification.json", {"identity": identity, "expected": len(targets), "completed": len(records),
         "all_complete": len(targets) == len(records), "new_skill_battles": sum(r["summary"]["new_battles"] for r in records),
         "grade_means": levels, "growth_verified": False, "maker_verified": False})
    return levels


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--kind", choices=("all", "slot", "unique"), default="all")
    parser.add_argument("--tiers", type=int, choices=range(1, 6), nargs="+",
                        help="Measure complete selected grades; never a handpicked subset of IDs")
    parser.add_argument("--comparison-round", type=Path,
                        help="Reuse a candidate round's frozen source and seed partitions for unchanged grade references")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--seed-salt", type=int, default=202609272701)
    args = parser.parse_args()
    root, work = args.root.resolve(), args.work.resolve()
    if work.is_relative_to(root) or root.is_relative_to(work) or not 1 <= args.workers <= 8:
        raise SystemExit("External working folder and 1-8 workers required")
    source = work / "input"
    comparison = None
    input_root = root
    if args.comparison_round:
        comparison_path = args.comparison_round.resolve()
        comparison = json.loads((comparison_path / "round-manifest.json").read_text(encoding="utf-8"))
        input_root = comparison_path / "input"
        seeds = comparison["seeds"]
        expected_seeds = seed_partition(comparison["plan"])
        if seeds != expected_seeds:
            raise ValueError("Comparison seed partitions no longer match the pinned plan")
    else:
        seeds = seed_partition({"seed_salt": args.seed_salt, "development_count": 8,
                                "validation_count": 24, "auxiliary_count": 6})
    hashes = freeze_source(input_root, source)
    if comparison is not None:
        pinned = json.loads((input_root / "snapshot-manifest.json").read_text(encoding="utf-8"))["files"]
        if hashes != pinned:
            raise ValueError("Grade reference does not match the candidate round's frozen source")
    tools = ("power_skill_survey.py", "power_balance.py", "power_balance_measure.py", "power_balance_design.py",
             "power_host.py", "power_calibration_host.py", "power_sampling.py")
    manifest = {"source_hash": digest(hashes), "seeds": seeds, "kind": args.kind,
                "policy_hashes": {n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in tools}}
    if args.tiers:
        manifest["tiers"] = sorted(set(args.tiers))
    if comparison is not None:
        manifest["comparison_round_identity"] = comparison["identity"]
    identity = digest(manifest)
    path = work / "survey-manifest.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8"))["identity"] != identity:
        raise SystemExit("Survey inputs changed; choose a new work directory")
    save(path, {"identity": identity, **manifest})
    initialize(source, work, identity, seeds)
    targets = [t for t in STATE["targets"].values()
               if (args.kind == "all" or t["kind"] == args.kind)
               and (not args.tiers or t["tier"] in args.tiers)]
    population = {"opponents": engine.METER.reference_specs, "threats": engine.METER.threats}
    if comparison is not None:
        pinned_population = json.loads((comparison_path / "reference-population.json").read_text(encoding="utf-8"))
        if population != pinned_population:
            raise ValueError("Different opponents/supports cannot be combined into a grade growth ratio")
    save(work / "reference-population.json", population)
    reference = stat_reference()
    engine.METER.close()
    print(json.dumps({"stat_pp_per_point": reference["measured_pp_per_stat"],
                      "ci95": reference["pp_per_stat_ci95"], "targets": len(targets)}), flush=True)
    errors = []
    # Grade-five anchors finish first, but all rows remain in their grade means.
    targets.sort(key=lambda t: (-t["tier"], t["kind"], t["id"]))
    with cf.ProcessPoolExecutor(max_workers=args.workers, initializer=initialize,
             initargs=(str(source), str(work), identity, seeds)) as pool:
        futures = {pool.submit(measure_skill, target["id"]): target["id"] for target in targets}
        for future in cf.as_completed(futures):
            try:
                print(json.dumps(future.result(), ensure_ascii=False), flush=True)
            except Exception as exc:
                errors.append({"id": futures[future], "error": repr(exc)})
                print(json.dumps(errors[-1]), flush=True)
    print(json.dumps(summarize(work, identity, targets), ensure_ascii=False, indent=2))
    save(work / "errors.json", errors)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
