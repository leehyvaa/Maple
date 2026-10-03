"""Fast exploratory skill screen. Never certifies final balance or confidence.

Uses two fixed stat contexts, four authored opponents, two seeds and at most two
support packages. Pure replay inspection publication is suppressed in this host;
actions, damage, mana, targeting, RNG and stack-proc cues remain authoritative.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import copy
import hashlib
import html
import json
import re
import sqlite3
import statistics as st
import time
from pathlib import Path

from .power_balance_design import BalanceDesign
from .power_balance_measure import CapacityMeter, digest, summarize_pairs
from .power_balance_report import dump_csv
from .power_skill_survey import SurveyDesign
from .power_unique_stage_compare import freeze_source, save
from tools.msw.mlua_test_harness import lower_compound_assignments, lower_continue

STATE = {}
CONTEXTS = (("physical", 20), ("magic", 20))
REFERENCE_INDICES = (1, 3, 5, 7)


def install_inspection_boundary(host, *, publish=False):
    """Guard projection-only op unions; optional tick publication for equivalence.

    For an old successful duel this guard takes exactly the original branch.
    A scalar op previously raised before any battle result could enter the cache.
    No actor data is mutated by the guard. Proc remains the authored method.
    """
    name = "CombatInspectionProjectionLogic"
    obj = host.load(name)
    text = host._read(host.paths[name])
    pattern = r"^([ \t]+)method\s+\w+\s+(\w+)\((.*?)\)\s*\n(.*?)^\1end\s*$"
    methods = {method: (params, body) for _, method, params, body in re.findall(pattern, text, re.M | re.S)}
    params, body = methods["Build"]
    old = "pairs(entry.op or entry)"
    guarded = 'pairs(type(entry.op)=="table" and entry.op or entry)'
    if body.count(old) == 1 and body.count(guarded) == 0:
        body = body.replace(old, guarded)
    elif body.count(old) == 0 and body.count(guarded) == 1:
        pass  # The same union guard is now authored in the game projection.
    else:
        raise ValueError("Inspection boundary source changed; review the new union handling")
    names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]
    body = lower_continue(lower_compound_assignments(body))
    obj["Build"] = host.lua.eval("function(self, " + ", ".join(names) + ")\n" + body + "\nend")
    if not publish:
        # Publish now returns the inspection cues for HeadlessCombatResultLogic to push; skipped = none.
        obj["Publish"] = host.lua.eval("function(self, units, cues, tick) return {} end")
    host.adaptations.append({"script": name, "method": "Build/Publish",
                            "purpose": "projection-only scalar-op guard; skip tick inspection" if not publish else "projection-only scalar-op guard"})


def packages_for(target, design):
    named = list(BalanceDesign.candidates(design, target))
    authored = design.authored.get(target["id"], ())
    support = [authored[0], named[0]] if authored else named
    return tuple(dict.fromkeys(("solo", *support)))


def initialize(source, work, identity, seeds):
    meter = CapacityMeter(source, work)
    install_inspection_boundary(meter.host)
    design = SurveyDesign(meter.host)
    meter.refs = {key: [value[i] for i in REFERENCE_INDICES] for key, value in meter.refs.items()}
    STATE.update(meter=meter, design=design, work=Path(work), identity=identity, seeds=seeds,
                 targets={t["id"]: t for t in design.targets if t["kind"] in ("slot", "unique")})


def measure(identifier):
    meter, design = STATE["meter"], STATE["design"]
    path = STATE["work"] / "results" / (identifier + ".json")
    if path.exists():
        record = json.loads(path.read_text(encoding="utf-8"))
        if record["identity"] != STATE["identity"]:
            raise ValueError("Mixed quick-screen identity")
        return record["summary"]
    started = time.monotonic()
    before, reused = meter.new_battles, meter.reused_battles
    target = STATE["targets"][identifier]
    names = packages_for(target, design)
    measured = {}
    for mode in (1, 3):
        packages = {}
        for package in names:
            pairs = []
            for style, budget in CONTEXTS:
                context = f"{style}-{budget}"
                treatment, control = design.pair(target, style, budget, package)
                pairs.append({"context": context, "equipped_skills": treatment["skillSlots"],
                              "treatment": meter.curve(treatment, context, STATE["seeds"], mode),
                              "control": meter.curve(control, context, STATE["seeds"], mode)})
            packages[package] = {**summarize_pairs(pairs), "pairs": pairs}
        selected = max(names, key=lambda name: packages[name]["contribution"])
        blocks = [.7*a + .3*b for a, b in zip(packages["solo"]["seed_contributions"], packages[selected]["seed_contributions"])]
        measured[str(mode)] = {"packages": packages, "selected": selected, "seed_blocks": blocks,
                              "standalone": packages["solo"]["contribution"],
                              "high": packages[selected]["contribution"], "score": st.mean(blocks)}
    blocks = [st.mean(measured[str(mode)]["seed_blocks"][i] for mode in (1, 3)) for i in range(len(STATE["seeds"]))]
    summary = {"id": identifier, "name": target["label"], "kind": target["kind"], "tier": target["tier"],
               "standalone": st.mean(r["standalone"] for r in measured.values()),
               "high": st.mean(r["high"] for r in measured.values()), "score": st.mean(blocks),
               "score_1v1_pp": measured["1"]["score"], "score_3v3_pp": measured["3"]["score"],
               "selected_1v1": measured["1"]["selected"], "selected_3v3": measured["3"]["selected"],
               "new_battles": meter.new_battles-before, "cache_reuses": meter.reused_battles-reused,
               "seconds": time.monotonic()-started, "confidence_interval": None,
               "high_independently_reproduced": False, "exploratory_only": True}
    meter.host.verify()
    save(path, {"identity": STATE["identity"], "target": target, "summary": summary,
                "modes": measured, "seed_blocks": blocks})
    return summary


def health_summary(record):
    """Continuous survivor-health signal when a small sample cannot flip wins."""
    if "modes" not in record:
        return {key:record["summary"].get(key) for key in ("health_score","health_1v1","health_3v3")}
    modes={}
    for mode, measured in record["modes"].items():
        values={}
        for name, package in measured["packages"].items():
            def mean_margin(curve):
                return st.mean(st.mean(block["margin"] for block in blocks) for blocks in curve["blocks"])
            values[name]=100*st.mean(mean_margin(pair["treatment"])-mean_margin(pair["control"]) for pair in package["pairs"])
        modes[mode]=.7*values["solo"]+.3*max(values.values())
    return {"health_score":st.mean(modes.values()),"health_1v1":modes.get("1"),"health_3v3":modes.get("3")}


def publish(work, out, identity, targets, errors=(), finished=False):
    records = []
    for target in targets:
        path = work / "results" / (target["id"] + ".json")
        if path.exists():
            record = json.loads(path.read_text(encoding="utf-8"))
            if record["identity"] != identity:
                raise ValueError("Mixed quick-screen output")
            records.append(record)
    rows = [{**copy.deepcopy(r["summary"]),**health_summary(r)} for r in records]
    groups = []
    for kind in ("slot", "unique"):
        for tier in range(1, 6):
            expected = sum(t["kind"]==kind and t["tier"]==tier for t in targets)
            members = [r for r in rows if r["kind"]==kind and r["tier"]==tier]
            complete = len(members)==expected
            average = st.mean(r["score"] for r in members) if members else None
            health_values=[r["health_score"] for r in members if r["health_score"] is not None]
            health_average=st.mean(health_values) if len(health_values)==len(members) and members else None
            groups.append({"kind":kind, "tier":tier, "expected":expected, "completed":len(members),
                           "complete_population":complete, "mean_pp":average,
                           "mean_health_margin_pp":health_average,
                           "nonpositive":sum(r["score"]<=0 for r in members)})
            for row in members:
                deviation = 100*(row["score"]/average-1) if complete and average and average>0 else None
                value=row["health_score"]
                health_deviation=100*(value/health_average-1) if complete and health_average and health_average>0 and value is not None else None
                gap=value-health_average if health_average is not None and value is not None else None
                # Near-zero grade means do not turn a tiny health fluctuation
                # into a practical outlier. Keep percentages as diagnostics.
                reason="NEGATIVE_HEALTH_CONTRIBUTION" if value is not None and value <= -1 else \
                    "LARGE_OVER_50_PERCENT" if health_deviation is not None and health_deviation>50 and gap>=1 else \
                    "LARGE_UNDER_50_PERCENT" if health_deviation is not None and health_deviation < -50 and gap<=-1 else ""
                row.update(grade_mean_deviation_percent=deviation,health_mean_deviation_percent=health_deviation,
                           health_gap_from_grade_mean_pp=gap,quick_review_reason=reason)
    status = "COMPLETE_QUICK_SCREEN" if finished and len(rows)==len(targets) and not errors else "FAILED" if finished else "RUNNING"
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((work / "quick-manifest.json").read_text(encoding="utf-8"))
    report = {"status":status, "identity":identity, "expected":len(targets), "completed":len(rows), "errors":list(errors),
              "manifest":manifest, "work":str(work), "items":rows, "grade_means":groups,
              "postprocessing_tool_hash":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "new_skill_battles":sum(r["new_battles"] for r in rows), "effects_modified":False,
              "final_balance_verified":False, "confidence_interval":None, "maker_full_pvp_parity_verified":False,
              "limitations":["Two seeds; high selected and measured on the same exploratory seeds",
                             "Two stat contexts, four authored opponents, at most two support packages",
                             "50% is a triage threshold, not the final 20% tolerance",
                             "Large relative health gaps also require at least one absolute health-margin point",
                             "Nonpositive grade means cannot define percentage targets",
                             "Tick replay inspection omitted; combat and stack-proc logic retained"]}
    previous = out / "report.json"
    if previous.exists() and json.loads(previous.read_text(encoding="utf-8"))["identity"] != identity:
        raise ValueError("Another experiment owns this output")
    save(previous, report)
    dump_csv(out / "skills.csv", rows)
    dump_csv(out / "grade-means.csv", groups)
    dump_csv(out / "large-outliers.csv", [r for r in rows if r["quick_review_reason"]])
    def cell(value):
        return "—" if value is None else f"{value:.2f}" if isinstance(value,float) else html.escape(str(value))
    body="".join("<tr>"+"".join(f"<td>{cell(row.get(key))}</td>" for key in
        ("name","kind","tier","score_1v1_pp","score_3v3_pp","health_1v1","health_3v3","health_score","health_gap_from_grade_mean_pp","quick_review_reason"))+"</tr>" for row in rows)
    page=f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>스킬 빠른 1차 측정</title>
<style>body{{font-family:system-ui;margin:24px;background:#101722;color:#e9eff8}}a{{color:#91baff}}table{{border-collapse:collapse;white-space:nowrap}}td,th{{padding:9px;border-bottom:1px solid #384357;text-align:right}}td:first-child{{text-align:left}}.table{{overflow:auto}}input{{padding:10px;width:280px}}</style>
<h1>스킬 빠른 1차 측정</h1><p>{status} · 완료 {len(rows)}/{len(targets)} · 새 전투 {report['new_skill_battles']:,}회</p>
<p>조정된 장비 고정 · 물리/마법 스탯20 · 1:1/3:3 · 상대4구성/양 진영 · 2시드 · 단독70%+탐색 조합30%</p>
<p>승패 변화가 작은 스킬은 양 팀의 남은 체력 비율 차이도 함께 봅니다. 우선 검토는 체력 기여의 등급 평균 대비 ±50% 초과와 절대 차이 1점 이상, 또는 체력 기여 −1점 이하입니다. 작은 표본의 탐색 결과이며 ±20% 최종 합격이나 고점 재현을 뜻하지 않습니다. 모든 가능한 조합의 전수조사가 아닙니다.</p>
<p><a href="report.json">결과 JSON</a> · <a href="skills.csv">전체 CSV</a> · <a href="large-outliers.csv">우선 검토 CSV</a></p><input id="q" placeholder="스킬 검색"><div class="table"><table><thead><tr><th>스킬</th><th>종류</th><th>등급</th><th>1:1 승점</th><th>3:3 승점</th><th>1:1 체력</th><th>3:3 체력</th><th>체력 기여</th><th>등급 평균 차이</th><th>우선 검토</th></tr></thead><tbody>{body}</tbody></table></div>
<script>document.querySelector('#q').oninput=e=>{{for(const r of document.querySelectorAll('tbody tr'))r.hidden=!r.textContent.toLowerCase().includes(e.target.value.toLowerCase())}};</script></html>'''
    temp=out/'index.tmp.html';temp.write_text(page,encoding='utf-8');temp.replace(out/'index.html')
    return report


def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--reference-work',type=Path,required=True)
    parser.add_argument('--work',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=8)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[3]
    work,reference=args.work.resolve(),args.reference_work.resolve()
    if work.is_relative_to(root) or root.is_relative_to(work) or not 1<=args.workers<=8:
        raise SystemExit('External work folder and 1-8 workers required')
    prior=json.loads((reference/'survey-manifest.json').read_text(encoding='utf-8'))
    for name in ('power_host.py','power_calibration_host.py','power_balance_measure.py'):
        if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()!=prior['policy_hashes'][name]:
            raise ValueError('Cache engine changed: '+name)
    hashes=freeze_source(reference/'input',work/'input')
    seeds=prior['seeds']['development'][:2]
    manifest={'source_hash':digest(hashes),'seeds':seeds,'contexts':CONTEXTS,'reference_indices':REFERENCE_INDICES,
              'weights':{'standalone':.7,'exploratory_high':.3},'reference_identity':prior['identity'],
              'inspection_boundary':'read-only scalar-op guard; no tick Publish; Proc retained',
              'tool_hash':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'triage_threshold_percent':50}
    identity=digest(manifest)
    manifest_path=work/'quick-manifest.json'
    if manifest_path.exists() and json.loads(manifest_path.read_text(encoding='utf-8'))['identity']!=identity:
        raise ValueError('Quick inputs changed; choose another work folder')
    save(manifest_path,{'identity':identity,**manifest})
    cache=work/'combat-cache.sqlite3'
    if not cache.exists():
        with sqlite3.connect('file:'+(reference/'combat-cache.sqlite3').as_posix()+'?mode=ro',uri=True) as old,sqlite3.connect(cache) as new:
            old.backup(new)
    initialize(work/'input',work,identity,seeds)
    meter=STATE['meter'];targets=list(STATE['targets'].values())
    population=json.loads((reference/'reference-population.json').read_text(encoding='utf-8'))
    if meter.reference_specs!=population['opponents'] or meter.threats!=population['threats']:
        raise ValueError('Frozen reference population changed')
    save(work/'reference-population.json',{'full_population':population,'selected_indices':REFERENCE_INDICES})
    meter.close()
    publish(work,args.out,identity,targets)
    errors=[]
    with cf.ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,
                               initargs=(work/'input',work,identity,seeds)) as pool:
        jobs={pool.submit(measure,t['id']):t['id'] for t in targets}
        for future in cf.as_completed(jobs):
            try:
                result=future.result();print(json.dumps(result,ensure_ascii=False),flush=True)
            except Exception as exc:
                errors.append({'id':jobs[future],'error':repr(exc)});print(json.dumps(errors[-1]),flush=True)
            publish(work,args.out,identity,targets,errors)
    save(work/'errors.json',errors)
    report=publish(work,args.out,identity,targets,errors,finished=True)
    print(json.dumps({k:report[k] for k in ('status','completed','expected','new_skill_battles')},ensure_ascii=False),flush=True)
    if errors:raise SystemExit(1)


if __name__=='__main__':
    main()
