"""Descriptive mLua reference battles for mathematically balanced equipment.

No candidate is selected on these seeds. Small seed counts have no confidence
interval and do not certify win-rate growth. Old opponents/support definitions
are held fixed while only the focal item's actual effect is changed.
"""
from __future__ import annotations
import argparse
import concurrent.futures as cf
import hashlib
import json
import random
from pathlib import Path

from . import power_balance as engine
from .power_balance_measure import digest
from .power_balance_report import dump_csv

STATE={}


def initialize(source,work,identity,records,seeds,source_hashes):
    for relative, expected in source_hashes.items():
        if hashlib.sha256((Path(source)/relative).read_bytes()).hexdigest()!=expected:
            raise ValueError("Reference source changed before worker initialization: "+relative)
    engine.initialize(source,work)
    STATE.update(work=Path(work),identity=identity,records=records,seeds=seeds,
                 targets={t["id"]:t for t in engine.DESIGN.targets})


def job(identifier):
    path=STATE["work"]/"results"/(identifier+".json")
    if path.exists():
        stored=json.loads(path.read_text(encoding="utf-8"))
        if stored["identity"]!=STATE["identity"]: raise ValueError("Stale reference result")
        return stored["summary"]
    record=STATE["records"][identifier]; target=STATE["targets"][identifier]
    if target["row"]!=record["before_row"]: raise ValueError("Reference input is not the pre-change item")
    before=engine.METER.new_battles
    old=engine.evaluate(target,packages=("solo",),seeds=STATE["seeds"],mode=3)
    new=engine.evaluate(target,record["after_row"],packages=("solo",),seeds=STATE["seeds"],mode=3)
    summary={"id":identifier,"name":target["label"],"slot":target["slot"],"level":target["tier"],
             "before_solo_pp":old["solo"]["contribution"],"after_solo_pp":new["solo"]["contribution"],
             "difference_pp":new["solo"]["contribution"]-old["solo"]["contribution"],
             "seeds":len(STATE["seeds"]),"saturated_contexts":new["solo"]["saturated_contexts"],
             "actual_new_battles":engine.METER.new_battles-before}
    engine.METER.host.verify()
    engine.save(path,{"identity":STATE["identity"],"summary":summary,"before":old,"after":new,
                      "seeds":STATE["seeds"],"confidence_interval":None,"descriptive_only":True})
    return summary


def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument("--source",required=True,type=Path)
    parser.add_argument("--evidence",required=True,type=Path)
    parser.add_argument("--work",required=True,type=Path)
    parser.add_argument("--workers",default=4,type=int)
    parser.add_argument("--seed-salt",default=202609271051,type=int)
    parser.add_argument("--exclude-seeds-from",nargs="*",type=Path,default=[])
    parser.add_argument("--ids",nargs="+",help="Explicit subset of the published evidence to compare")
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[3]
    if args.work.resolve().is_relative_to(root) or not 1<=args.workers<=8: raise SystemExit("External work and 1-8 workers required")
    records=json.loads(args.evidence.read_text(encoding="utf-8"))["records"]
    records={r["after"]["id"]:r for r in records}
    if args.ids:
        missing=set(args.ids)-set(records)
        if missing: raise SystemExit("Unknown reference targets: "+repr(sorted(missing)))
        records={key:records[key] for key in sorted(set(args.ids))}
    excluded=set()
    for previous in args.exclude_seeds_from:
        excluded.update(json.loads(previous.read_text(encoding="utf-8"))["seeds"])
    candidates=random.Random(args.seed_salt).sample(range(1_200_000_000,2_100_000_000),1000)
    seeds=[s for s in candidates if s not in excluded][:8]
    source_hashes={p.relative_to(args.source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted((args.source/"RootDesk/MyDesk").rglob("*")) if p.is_file() and p.suffix in (".mlua",".csv")}
    manifest={"evidence_sha256":hashlib.sha256(args.evidence.read_bytes()).hexdigest(),"seeds":seeds,
              "source_hashes":source_hashes,"source_integrity":"CHECKED_BEFORE_WORKER_AND_AFTER_EVERY_JOB",
              "seed_salt":args.seed_salt,"excluded_seed_count":len(excluded),
              "target_ids":sorted(records),
              "mode":3,"package":"solo","descriptive_only":True,"confidence_interval":None,
              "selection_on_these_seeds":False}
    identity=digest(manifest)
    path=args.work/"manifest.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8"))["identity"]!=identity:
        raise SystemExit("Reference run changed; choose a new work directory")
    engine.save(path,{"identity":identity,**manifest})
    initialize(args.source,args.work,identity,records,seeds,source_hashes)
    engine.save(args.work/"reference-population.json",engine.METER.reference_specs)
    engine.METER.close()
    errors=[]; completed=[]
    with cf.ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,
            initargs=(str(args.source),str(args.work),identity,records,seeds,source_hashes)) as pool:
        futures={pool.submit(job,identifier):identifier for identifier in records}
        for future in cf.as_completed(futures):
            try:
                item=future.result(); completed.append(item)
                print(json.dumps({"completed":len(completed),"total":len(records),**item},ensure_ascii=False),flush=True)
            except Exception as exc:
                errors.append({"id":futures[future],"error":repr(exc)}); print(errors[-1],flush=True)
    dump_csv(args.work/"reference.csv",sorted(completed,key=lambda r:(r["slot"],r["level"],r["id"])))
    engine.save(args.work/"verification.json",{"expected":len(records),"completed":len(completed),"errors":errors,
                "new_battles_in_completed_records":sum(r["actual_new_battles"] for r in completed),
                "descriptive_only":True,"win_growth_verified":False,"maker_verified":False})
    if errors: raise SystemExit(1)


if __name__=="__main__":main()
