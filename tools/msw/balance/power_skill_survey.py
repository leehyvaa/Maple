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
import html
import json
import statistics as st
from pathlib import Path

from . import power_balance as engine
from .power_balance_candidate_round import seed_partition
from .power_balance_measure import CONTEXTS, bootstrap_ci, digest, stripped_build, summarize_pairs
from .power_balance_report import dump_csv
from .power_balance_design import BalanceDesign, PACKAGES
from .power_unique_stage_compare import freeze_source, save

STATE = {}


class SurveyDesign(BalanceDesign):
    """Broader, predeclared packages plus partners from current authored tags."""
    FAMILY_LABELS = {"생명": "vitality", "철벽": "bulwark", "연격": "flurry", "서리": "frost",
                     "점화": "ignition", "전격": "lightning", "맹독": "venom", "그림자": "shadow",
                     "공명": "resonance", "중력": "gravity"}

    def __init__(self, host):
        super().__init__(host, copy.deepcopy(PACKAGES))
        self.authored = {}
        skills = sorted(self.designer.skills, key=lambda row: row["skillId"])
        for row in skills:
            tag = row["synergy"].split(" / ")[0]
            if not tag.startswith("S") or not tag[1:].isdigit():
                continue
            partners = [r["skillId"].removeprefix("skill_monster_") for r in skills
                        if r["skillId"] != row["skillId"] and r["synergy"].split(" / ")[0] == tag]
            if not partners:
                continue
            for label, family in self.FAMILY_LABELS.items():
                if label not in row["synergy"]:
                    continue
                name = "authored:" + row["skillId"] + ":" + family
                self.packages[name] = (family, tuple(partners[:2]))
                self.authored.setdefault(row["skillId"], []).append(name)

    def candidates(self, target):
        return (*PACKAGES, *self.authored.get(target["id"], ()))


def initialize(source, work, identity, seeds, modes=(3,), all_packages=False):
    engine.initialize(source, work)
    if all_packages:
        engine.DESIGN = SurveyDesign(engine.METER.host)
    STATE.update(work=Path(work), identity=identity, seeds=seeds, modes=tuple(modes),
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
    count, reused_before = engine.METER.new_battles, engine.METER.reused_battles
    mode_records = {}
    for mode in STATE["modes"]:
        development_path = work / "development" / f"mode-{mode}" / (identifier + ".json")
        if development_path.exists():
            development = json.loads(development_path.read_text(encoding="utf-8"))
            if development["identity"] != identity:
                raise ValueError("Stale high selection")
        else:
            packages = engine.evaluate(target, seeds=seeds["development"], mode=mode)
            development = {"identity": identity, "target": target, "packages": packages,
                           **engine.scoring(packages), "seeds": seeds["development"], "mode": mode}
            save(development_path, development)
        selected = development["selected"]
        names = tuple(dict.fromkeys(("solo", selected)))
        packages = engine.evaluate(target, packages=names, seeds=seeds["validation"], mode=mode, bootstrap=300)
        solo, high = packages["solo"]["seed_contributions"], packages[selected]["seed_contributions"]
        blocks = [.7*a + .3*b for a, b in zip(solo, high)]
        synergy_ci = bootstrap_ci([b-a for a, b in zip(solo, high)], 300)
        score = engine.scoring(packages, selected)
        high_reproduced = selected == "solo" or (synergy_ci is not None and synergy_ci[0] > 0)
        mode_records[str(mode)] = {"development": development, "packages": packages, **score,
            "high_reproduced": high_reproduced, "score_seed_blocks": blocks,
            "reproducible_score_seed_blocks": blocks if high_reproduced else solo,
            "synergy_gain_ci95": synergy_ci}
    score, blocks, reproducible_blocks = combine_modes(mode_records)
    reproducible_score = st.mean(reproducible_blocks)
    auxiliary = engine.evaluate(target, packages=tuple(dict.fromkeys(("solo", mode_records[str(STATE["modes"][0])]["selected"]))),
                                seeds=seeds["auxiliary"], mode=1) if STATE["modes"] == (3,) else None
    summary = {"id": identifier, "name": target["label"], "kind": target["kind"], "tier": target["tier"],
               **score, "score_ci_low": bootstrap_ci(blocks, 300)[0],
               "score_ci_high": bootstrap_ci(blocks, 300)[1],
               "high_reproduced": all(r["high_reproduced"] for r in mode_records.values()),
               "reproducible_score": reproducible_score,
               "reproducible_score_ci_low": bootstrap_ci(reproducible_blocks, 300)[0],
               "reproducible_score_ci_high": bootstrap_ci(reproducible_blocks, 300)[1],
               "positive_score": reproducible_score > 0,
               "saturated_contexts": max(p["saturated_contexts"] for r in mode_records.values() for p in r["packages"].values()),
               "score_1v1_pp": st.mean(mode_records["1"]["reproducible_score_seed_blocks"]) if "1" in mode_records else None,
               "score_3v3_pp": st.mean(mode_records["3"]["reproducible_score_seed_blocks"]) if "3" in mode_records else None,
               "selected_1v1": mode_records.get("1", {}).get("selected"),
               "selected_3v3": mode_records.get("3", {}).get("selected"),
               "new_battles": engine.METER.new_battles - count,
               "cache_reuses": engine.METER.reused_battles - reused_before}
    engine.METER.host.verify()
    save(path, {"identity": identity, "target": target, "modes": mode_records,
                "summary": summary, "score_seed_blocks": blocks,
                "reproducible_score_seed_blocks": reproducible_blocks,
                "auxiliary": auxiliary,
                "seeds": seeds, "maker_verified": False})
    return summary


def combine_modes(records):
    """Equal mode weights; never take the better mode or hide a failed high."""
    n = len(next(iter(records.values()))["score_seed_blocks"])
    if any(len(r["score_seed_blocks"]) != n or len(r["reproducible_score_seed_blocks"]) != n for r in records.values()):
        raise ValueError("Unpaired mode blocks")
    raw = [st.mean(r["score_seed_blocks"][i] for r in records.values()) for i in range(n)]
    accepted = [st.mean(r["reproducible_score_seed_blocks"][i] for r in records.values()) for i in range(n)]
    score = {key: st.mean(r[key] for r in records.values()) for key in ("standalone", "high", "score")}
    score["selected"] = ";".join(f"{mode}:{r['selected']}" for mode, r in records.items())
    return score, raw, accepted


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
    for mode in STATE["modes"]:
        for style, budget in CONTEXTS:
            context = f"{style}-{budget}"
            baseline = stripped_build(style, budget)
            raised = copy.deepcopy(baseline)
            raised["character"]["stats"]["str" if style == "physical" else "int"] += 5
            a = engine.METER.host.freeze(baseline, omit_unique=True)
            b = engine.METER.host.freeze(raised, omit_unique=True)
            pairs.append({"context": context, "mode": mode,
                          "control": engine.METER.curve(a, context, STATE["seeds"]["validation"], mode),
                          "treatment": engine.METER.curve(b, context, STATE["seeds"]["validation"], mode)})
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


def publish_progress(out, work, identity, targets, errors=(), finished=False):
    """One live report; incomplete populations never acquire a pass verdict."""
    levels = summarize(work, identity, targets)
    summaries = []
    for target in targets:
        path = work / "results" / (target["id"] + ".json")
        if path.exists():
            record = json.loads(path.read_text(encoding="utf-8"))
            if record["identity"] != identity:
                raise ValueError("Mixed published survey")
            summaries.append(record["summary"])
    groups = {(g["kind"], g["tier"]): g for g in levels}
    for row in summaries:
        group = groups[row["kind"], row["tier"]]
        top = groups.get((row["kind"], 5), {})
        average = group["mean_pp"] if group["complete_population"] else None
        target = top["mean_pp"] / 1.5 ** (5-row["tier"]) if top.get("complete_population") and top["mean_pp"] > 0 else None
        row["grade_mean_deviation_percent"] = 100*(row["reproducible_score"]/average-1) if average and average > 0 else None
        row["growth_target_pp"] = target
        row["growth_target_deviation_percent"] = 100*(row["reproducible_score"]/target-1) if target else None
    status = "COMPLETE" if finished and len(summaries) == len(targets) and not errors else "FAILED" if finished else "RUNNING"
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((work / "survey-manifest.json").read_text(encoding="utf-8"))
    report = {"status": status, "identity": identity, "expected": len(targets), "completed": len(summaries),
              "errors": list(errors), "work": str(work), "manifest": manifest, "grade_means": levels,
              "new_skill_battles": sum(r["new_battles"] for r in summaries), "items": summaries,
              "effects_modified": False, "maker_full_pvp_parity_verified": False,
              "limitations": ["Named packages and authored-tag partners; not every possible loadout",
                              "Fixed opponent population and stat contexts; not live player distribution",
                              "Unique-suppressed counterfactuals isolate cumulative effects; not playable loadouts",
                              "Seed confidence intervals condition on selected packages and fixed content"]}
    existing = out / "report.json"
    if existing.exists() and json.loads(existing.read_text(encoding="utf-8"))["identity"] != identity:
        raise ValueError("Output belongs to another frozen survey")
    save(existing, report)
    dump_csv(out / "skills.csv", summaries)
    dump_csv(out / "grade-means.csv", levels)
    def cell(value):
        return "—" if value is None else f"{value:.3f}" if isinstance(value, float) else html.escape(str(value))
    body = "".join("<tr>" + "".join(f"<td>{cell(row.get(key))}</td>" for key in
        ("name", "kind", "tier", "score_1v1_pp", "score_3v3_pp", "standalone", "high", "reproducible_score", "growth_target_deviation_percent", "high_reproduced")) + "</tr>" for row in summaries)
    page = f'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>현재 스킬 밸런스 측정</title>
<style>body{{font-family:system-ui;margin:24px;background:#101722;color:#e9eff8}}table{{border-collapse:collapse;white-space:nowrap}}td,th{{padding:9px;border-bottom:1px solid #384357;text-align:right}}td:first-child,th:first-child{{text-align:left}}a{{color:#91baff}}input{{padding:10px;width:280px}}.table{{overflow:auto}}</style>
<h1>현재 스킬 밸런스 측정</h1><p>상태 {status} · 완료 {len(summaries)}/{len(targets)} · 완료 항목의 새 전투 {report['new_skill_battles']:,}회</p>
<p>조정된 장비 고정 · 물리/마법 × 스탯10/20/30 · 1:1/3:3 동일 비중 · 단독70% + 재현된 조합 기여30%</p>
<p>탐색8시드 / 독립 검증24시드. 아래 값은 승점 기여(pp)이며 게임 표시 전투력이 아닙니다. 등급 전체 완료 전에는 해당 등급 평균·성장 판정을 확정하지 않습니다. 후보 조합은 정해진 묶음과 데이터 시너지 태그에 따른 조합이며 모든 장착 조합의 전수조사는 아닙니다.</p>
<p><a href="report.json">상세 결과 JSON</a> · <a href="skills.csv">개별 결과 CSV</a> · <a href="grade-means.csv">등급 평균 CSV</a></p><input id="q" placeholder="스킬명 / 종류 / 등급 검색"><div class="table"><table><thead><tr><th>스킬</th><th>종류</th><th>등급</th><th>1:1</th><th>3:3</th><th>단독</th><th>선택 조합</th><th>평가</th><th>성장 목표 편차%</th><th>고점 재현</th></tr></thead><tbody>{body}</tbody></table></div>
<script>document.querySelector('#q').oninput=e=>{{for(const r of document.querySelectorAll('tbody tr'))r.hidden=!r.textContent.toLowerCase().includes(e.target.value.toLowerCase())}};</script></html>'''
    temporary = out / "index.tmp.html"
    temporary.write_text(page, encoding="utf-8")
    temporary.replace(out / "index.html")
    return report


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
    parser.add_argument("--modes", type=int, choices=(1, 3), nargs="+", default=[3])
    parser.add_argument("--all-packages", action="store_true", help="Four named packages plus current authored-tag partners")
    parser.add_argument("--out", type=Path, help="Live progress and final report folder")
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
                "policy_hashes": {n: hashlib.sha256(Path(__file__).with_name(n).read_bytes()).hexdigest() for n in tools},
                "modes": sorted(set(args.modes)), "all_packages": args.all_packages,
                "weights": {"standalone": .7, "reproduced_high": .3}, "protocol": engine.PROTOCOL}
    if args.tiers:
        manifest["tiers"] = sorted(set(args.tiers))
    if comparison is not None:
        manifest["comparison_round_identity"] = comparison["identity"]
    identity = digest(manifest)
    path = work / "survey-manifest.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8"))["identity"] != identity:
        raise SystemExit("Survey inputs changed; choose a new work directory")
    save(path, {"identity": identity, **manifest})
    modes = tuple(sorted(set(args.modes)))
    initialize(source, work, identity, seeds, modes, args.all_packages)
    targets = [t for t in STATE["targets"].values()
               if (args.kind == "all" or t["kind"] == args.kind)
               and (not args.tiers or t["tier"] in args.tiers)]
    population = {"opponents": engine.METER.reference_specs, "threats": engine.METER.threats}
    if comparison is not None:
        pinned_population = json.loads((comparison_path / "reference-population.json").read_text(encoding="utf-8"))
        if population != pinned_population:
            raise ValueError("Different opponents/supports cannot be combined into a grade growth ratio")
    save(work / "reference-population.json", population)
    plan = []
    for target in targets:
        packages = ("solo", *engine.DESIGN.candidates(target))
        for style, budget in engine.DESIGN.contexts(target):
            for package in packages:
                treatment, control = engine.DESIGN.pair(target, style, budget, package)
                requested = [] if package == "solo" else ["skill_monster_" + s for s in engine.DESIGN.packages[package][1]
                                                           if "skill_monster_" + s != target["id"]]
                plan.append({"id": target["id"], "context": f"{style}-{budget}", "package": package,
                             "treatment_fingerprint": digest(treatment), "control_fingerprint": digest(control),
                             "equipped_skills": treatment["skillSlots"], "requested_supports": requested,
                             "unplaced_supports": [s for s in requested if s not in treatment["skillSlots"].values()],
                             "target_present": target["kind"] == "unique" or target["id"] in treatment["skillSlots"].values()})
    save(work / "legal-package-plan.json", {"identity": identity, "rows": plan})
    if args.out:
        publish_progress(args.out, work, identity, targets)
    reference = stat_reference()
    engine.METER.close()
    print(json.dumps({"stat_pp_per_point": reference["measured_pp_per_stat"],
                      "ci95": reference["pp_per_stat_ci95"], "targets": len(targets)}), flush=True)
    errors = []
    # Grade-five anchors finish first, but all rows remain in their grade means.
    targets.sort(key=lambda t: (-t["tier"], t["kind"], t["id"]))
    with cf.ProcessPoolExecutor(max_workers=args.workers, initializer=initialize,
             initargs=(str(source), str(work), identity, seeds, modes, args.all_packages)) as pool:
        futures = {pool.submit(measure_skill, target["id"]): target["id"] for target in targets}
        for future in cf.as_completed(futures):
            try:
                print(json.dumps(future.result(), ensure_ascii=False), flush=True)
            except Exception as exc:
                errors.append({"id": futures[future], "error": repr(exc)})
                print(json.dumps(errors[-1]), flush=True)
            if args.out:
                publish_progress(args.out, work, identity, targets, errors)
    print(json.dumps(summarize(work, identity, targets), ensure_ascii=False, indent=2))
    save(work / "errors.json", errors)
    if args.out:
        publish_progress(args.out, work, identity, targets, errors, finished=True)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
