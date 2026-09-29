"""Compare two authored unique stages, without fitting on the final seed set.

The existing fixed-population meter runs actual mLua battles. Each stage chooses
its named synergy package on development seeds, then keeps that choice fixed.
Definitions are snapshotted outside the project; previous balance runs are never
rewritten. Functional fixtures, native Maker verification and win-rate evidence
remain separate. This tool does not publish effects or change displayed power.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import random
import statistics as st
from pathlib import Path

from . import power_balance as engine
from .power_balance_measure import PROTOCOL, bootstrap_ci, digest
from .power_balance_report import dump_csv

DEVELOPMENT = tuple(random.Random(20260927051).sample(range(2200000, 2100000000), 8))
FINAL = tuple(random.Random(20260927052).sample(range(2200000, 2100000000), 24))
AUXILIARY = tuple(random.Random(20260927053).sample(range(2200000, 2100000000), 6))
STATE = {}


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    temporary.replace(path)


def freeze_source(root, destination):
    """Create-only snapshot; never refresh an existing experiment in place."""
    manifest = destination / "snapshot-manifest.json"
    if destination.exists():
        if not manifest.exists():
            raise ValueError("Incomplete snapshot; preserve it and choose a new work directory")
        hashes = json.loads(manifest.read_text(encoding="utf-8"))["files"]
        for relative, expected in hashes.items():
            if hashlib.sha256((destination / relative).read_bytes()).hexdigest() != expected:
                raise ValueError("Frozen input changed: " + relative)
        return hashes
    files = sorted(p for p in (root / "RootDesk/MyDesk").rglob("*")
                   if p.is_file() and p.suffix in (".mlua", ".csv"))
    if not files:
        raise ValueError("No authored input files")
    destination.mkdir(parents=True)
    hashes = {}
    for source in files:
        relative = source.relative_to(root).as_posix()
        raw = source.read_bytes()
        hashes[relative] = hashlib.sha256(raw).hexdigest()
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    for relative, expected in hashes.items():
        if hashlib.sha256((root / relative).read_bytes()).hexdigest() != expected:
            raise ValueError("Source changed during snapshot: " + relative)
    save(manifest, {"source": str(root), "files": hashes})
    return hashes


def initialize(source, work, identity, earlier, later):
    engine.initialize(source, work)
    STATE.update(work=Path(work), identity=identity, earlier=earlier, later=later,
                 targets={(t["family"], t["tier"]): t for t in engine.DESIGN.targets
                          if t["kind"] == "unique"})


def stage_measurement(target, selected):
    names = tuple(dict.fromkeys(("solo", selected)))
    packages = engine.evaluate(target, packages=names, seeds=FINAL, bootstrap=200)
    auxiliary = engine.evaluate(target, packages=names, seeds=AUXILIARY, mode=1)
    solo = packages["solo"]["seed_contributions"]
    high = packages[selected]["seed_contributions"]
    blocks = [.7 * a + .3 * b for a, b in zip(solo, high)]
    synergy = bootstrap_ci([b - a for a, b in zip(solo, high)])
    return {**engine.scoring(packages, selected), "score_seed_blocks": blocks,
            "score_ci95": bootstrap_ci(blocks), "packages": packages,
            "synergy_gain_ci95": synergy,
            "synergy_reproduced": selected == "solo" or synergy[0] > 0,
            "auxiliary_1v1": {**engine.scoring(auxiliary, selected), "packages": auxiliary}}


def compare_family(family):
    meter = engine.METER
    new_before, reused_before = meter.new_battles, meter.reused_battles
    earlier, later = STATE["earlier"], STATE["later"]
    path = STATE["work"] / "development" / (family + ".json")
    if path.exists():
        development = json.loads(path.read_text(encoding="utf-8"))
        if development["identity"] != STATE["identity"]:
            raise ValueError("Stale development selection: " + family)
    else:
        development = {"identity": STATE["identity"], "seeds": list(DEVELOPMENT), "stages": {}}
        for stage in (earlier, later):
            target = STATE["targets"][family, stage]
            packages = engine.evaluate(target, seeds=DEVELOPMENT)
            development["stages"][str(stage)] = {**engine.scoring(packages), "packages": packages}
        save(path, development)
    print(json.dumps({"phase": "development_fixed", "family": family,
                      "selected": {s: v["selected"] for s, v in development["stages"].items()}}), flush=True)
    measured = {str(stage): stage_measurement(STATE["targets"][family, stage],
                development["stages"][str(stage)]["selected"]) for stage in (earlier, later)}
    before, after = measured[str(earlier)], measured[str(later)]
    delta = [b - a for a, b in zip(before["score_seed_blocks"], after["score_seed_blocks"])]
    ratio = after["score"] / before["score"] if before["score"] > 0 else None
    reasons = []
    if before["score"] <= 0:
        reasons.append("EARLIER_CONTRIBUTION_NONPOSITIVE_RATIO_UNDEFINED")
    if after["score"] <= 0:
        reasons.append("LATER_POSITIVE_CONTRIBUTION_NOT_OBSERVED")
    if not after["synergy_reproduced"]:
        reasons.append("SELECTED_HIGH_NOT_REPRODUCED")
    if after["score"] < before["score"]:
        reasons.append("LOWER_OBSERVED_SCORE_THAN_EARLIER_STAGE")
    meter.host.verify()
    row = {"family": family, "name": STATE["targets"][family, later]["label"],
           "earlier_stage": earlier, "later_stage": later,
           "earlier_solo_pp": before["standalone"], "later_solo_pp": after["standalone"],
           "earlier_high_pp": before["high"], "later_high_pp": after["high"],
           "earlier_score_pp": before["score"], "later_score_pp": after["score"],
           "difference_pp": st.mean(delta), "difference_ci95_low": bootstrap_ci(delta)[0],
           "difference_ci95_high": bootstrap_ci(delta)[1], "observed_ratio": ratio,
           "later_high_reproduced": after["synergy_reproduced"],
           "later_auxiliary_1v1_pp": after["auxiliary_1v1"]["score"],
           "review_reasons": ";".join(reasons)}
    record = {"identity": STATE["identity"], "protocol": PROTOCOL, "summary": row,
              "targets": {str(s): STATE["targets"][family, s] for s in (earlier, later)},
              "development": development, "final_seeds": list(FINAL), "auxiliary_seeds": list(AUXILIARY),
              "measured": measured, "new_battles": meter.new_battles - new_before,
              "cache_hits": meter.reused_battles - reused_before, "maker_verified": False}
    save(STATE["work"] / "results" / (family + ".json"), record)
    return row


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--earlier", type=int, default=4)
    parser.add_argument("--later", type=int, default=5)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    root, work = args.root.resolve(), args.work.resolve()
    if work.is_relative_to(root) or root.is_relative_to(work):
        raise SystemExit("The experiment must be separate from the live project")
    if not 1 <= args.earlier < args.later <= 5 or not 1 <= args.workers <= 8:
        raise SystemExit("Invalid stage or worker count")
    from .power_balance_refine import DEV_SEEDS, FINAL_SEEDS, FINAL_AUX_SEEDS
    older = set(engine.TRAIN_SEEDS + engine.VALIDATION_SEEDS + engine.AUXILIARY_SEEDS
                + DEV_SEEDS + FINAL_SEEDS + FINAL_AUX_SEEDS)
    all_seeds = DEVELOPMENT + FINAL + AUXILIARY
    if len(set(all_seeds)) != len(all_seeds) or older.intersection(all_seeds):
        raise AssertionError("Development/final/previous seed partitions overlap")
    source = work / "input"
    hashes = freeze_source(root, source)
    tools = ("power_unique_stage_compare.py", "power_balance.py", "power_balance_design.py",
             "power_balance_measure.py", "power_calibration_host.py", "power_host.py", "power_sampling.py")
    protocol = {"source_hash": digest(hashes), "protocol": PROTOCOL,
                "tools": {n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in tools},
                "earlier": args.earlier, "later": args.later, "development_seeds": list(DEVELOPMENT),
                "final_seeds": list(FINAL), "auxiliary_seeds": list(AUXILIARY), "weights": [.7, .3]}
    identity = digest(protocol)
    manifest = work / "manifest.json"
    if manifest.exists() and json.loads(manifest.read_text(encoding="utf-8"))["identity"] != identity:
        raise SystemExit("Experiment inputs changed; retain the existing run and choose a new work directory")
    save(manifest, {"identity": identity, **protocol})
    initialize(source, work, identity, args.earlier, args.later)
    families = sorted({family for family, stage in STATE["targets"] if stage == args.later})
    save(work / "reference-population.json", {"opponents": engine.METER.reference_specs,
                                             "threats": engine.METER.threats})
    engine.METER.close()
    pending = []
    for family in families:
        path = work / "results" / (family + ".json")
        if path.exists():
            if not args.resume or json.loads(path.read_text(encoding="utf-8"))["identity"] != identity:
                raise SystemExit("Existing family result requires matching --resume: " + family)
        else:
            pending.append(family)
    errors = []
    with cf.ProcessPoolExecutor(max_workers=args.workers, initializer=initialize,
            initargs=(str(source), str(work), identity, args.earlier, args.later)) as pool:
        futures = {pool.submit(compare_family, family): family for family in pending}
        for future in cf.as_completed(futures):
            try:
                print(json.dumps({"phase": "final", **future.result()}, ensure_ascii=False), flush=True)
            except Exception as exc:
                errors.append({"family": futures[future], "error": repr(exc)})
                print(json.dumps(errors[-1], ensure_ascii=False), flush=True)
    results = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((work / "results").glob("*.json"))]
    dump_csv(work / "comparison.csv", [r["summary"] for r in results])
    save(work / "verification.json", {"identity": identity, "completed_families": len(results),
         "expected_families": len(families), "errors": errors, "maker_verified": False,
         "balance_goal_verified": False, "limitations": [
             "고정 상대군·문맥의 관측 기여도이며 전체 게임 전투력이 아님",
             "음수/0인 4단계 기여도에서 1.5배 성장률을 만들어내지 않음",
             "시드 블록 구간은 고정 콘텐츠의 시드 변동만 반영",
             "기능 검사·설계 반영과 전체 밸런스 목표 달성은 별도 판정"]})
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
