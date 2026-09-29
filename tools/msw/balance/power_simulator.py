"""Virtual battles, controlled effects and power calibration. Run with --help."""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import math
import random
import statistics as st
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

from .catalog_snapshot import CatalogSnapshot, canonical
from .power_host import PowerHost

ROOT = Path(__file__).resolve().parents[3]
STATS = ("str", "agi", "int", "vit", "sense", "luck")
GRADES = ("COMMON", "RARE", "EPIC", "LEGENDARY", "ULTIMATE")


def base_build(style, stat=10):
    return {"character": {"templateId": "starter_guardian" if style == "physical" else "starter_mage",
            "level": 20, "promotion": 4, "potential": 300, "stats": dict.fromkeys(STATS, stat),
            "uniqueSkillId": "unique_v2_vitality", "uniqueSkillLevel": 1, "personalityTag": "",
            "skillSlots": {f"slot{i}": "" for i in range(1, 6)}},
        "equipment": {"weapon": "wp_sword_1302000" if style == "physical" else "wp_staff_1382000"}}


def build_suite(host, *, quick=False, stat=10):
    """Cross both attack styles; change only the stated factor from its baseline."""
    builds = []
    equipment = [r for r in host.rows("EquipmentCatalogData")
                 if r["enabled"] == "true" and r["slot"] == "WEAPON" and r["dropEnabled"] == "true"]
    # Current character normalization migrates every retired SkillCatalog slot
    # into a monster book. Use the actual acquisition pool, never old labels on
    # a silently migrated loadout.
    skills = [r for r in host.rows("MonsterSkillData") if r.get("acquisitionEnabled") == "true"]
    unique = [r for r in host.rows("UniqueSkillEvolutionData") if r.get("enabled") == "true"]
    chain = [next(r["skillId"] for r in skills if r["grade"]==grade) for grade in GRADES]
    if quick:
        equipment = [r for r in equipment if int(r["level"]) in (1, 5, 10)]
        skills = [next(r for r in skills if r["grade"] == grade) for grade in GRADES]
        unique = unique[:5]
    for style in ("physical", "magic"):
        base = base_build(style, stat)
        baseline = f"base:{style}"

        def add(kind, key, grade, build, label, **extra):
            builds.append({"id": f"{kind}:{style}:{key}", "kind": kind, "key": key, "grade": str(grade),
                "style": style, "label": label, "baseline": baseline, "build": build, **extra})

        builds.append({"id": baseline, "kind": "baseline", "key": style, "grade": "BASE", "style": style,
                       "label": style + " 기준", "baseline": baseline, "build": base})
        for key in STATS:
            b = copy.deepcopy(base)
            b["character"]["stats"][key] += 5
            add("stat", key, "STAT", b, key.upper() + " +5", units=5)
        for row in equipment:
            b = copy.deepcopy(base)
            b["equipment"]["weapon"] = row["templateId"]
            add("weapon", row["templateId"], row["level"], b, row["displayName"],
                source={"table": "EquipmentCatalogData", "selector": {"templateId": row["templateId"]},
                        "column": "attack", "old_value": row["attack"]})
        for row in skills:
            b = copy.deepcopy(base)
            b["character"]["skillSlots"]["slot1"] = row["skillId"]
            add("skill", row["skillId"], row["grade"], b, row["displayName"],
                parameters=json.loads(row["parametersJson"]), skill_kind=row["kind"])
        # Each ordered chain is explicit. More slots are measured as a marginal
        # addition to this chain, not a universal fixed value per slot.
        for count in range(1, 6):
            b = copy.deepcopy(base)
            b["character"]["skillSlots"].update({f"slot{i+1}": key for i, key in enumerate(chain[:count])})
            add("count", str(count), str(count), b, f"스킬 {count}개", chain=chain[:count])
        for row in unique:
            b = copy.deepcopy(base)
            family = row.get("familyId", row.get("skillId", ""))
            stage = int(row["stage"])
            b["character"]["uniqueSkillId"] = row.get("stageSkillId") or family
            b["character"]["uniqueSkillLevel"] = stage
            add("unique", b["character"]["uniqueSkillId"], GRADES[stage-1], b,
                row.get("displayName") or family, stage=stage)
    return builds


def isotonic_decreasing(values):
    blocks = []
    for index, value in enumerate(values):
        blocks.append([value, 1, [index]])
        while len(blocks) > 1 and blocks[-2][0] < blocks[-1][0]:
            b, a = blocks.pop(), blocks.pop()
            blocks.append([(a[0]*a[1]+b[0]*b[1])/(a[1]+b[1]), a[1]+b[1], a[2]+b[2]])
    out = [0.] * len(values)
    for value, _, indices in blocks:
        for index in indices:
            out[index] = value
    return out


def equivalent_power(powers, rates):
    """Invert the monotone reference ladder at 50%; never extrapolate."""
    curve = isotonic_decreasing(rates)
    if curve[0] < .5:
        return None, "BELOW_ANCHORS", curve
    if curve[-1] > .5:
        return None, "ABOVE_ANCHORS", curve
    exact = [p for p, r in zip(powers, curve) if abs(r-.5) < 1e-12]
    if exact:
        return st.mean(exact), "BRACKETED", curve
    for i in range(len(curve)-1):
        if curve[i] > .5 > curve[i+1]:
            fraction = (curve[i]-.5)/(curve[i]-curve[i+1])
            return powers[i] + fraction*(powers[i+1]-powers[i]), "BRACKETED", curve
    return None, "UNIDENTIFIED", curve


def summarize_curve(records, anchor_powers, seeds):
    # One resampling unit is a seed block containing all opponents and both
    # sides. Side-swapped battles are correlated, never counted as independent.
    seed_curves = []
    for seed in seeds:
        by_level = defaultdict(list)
        for row in records:
            if row["seed"] == seed:
                by_level[row["anchor_level"]].append(row["score"])
        seed_curves.append([st.mean(by_level[level]) for level in sorted(anchor_powers)])
    powers = [anchor_powers[level] for level in sorted(anchor_powers)]
    rates = [st.mean(column) for column in zip(*seed_curves)]
    power, status, curve = equivalent_power(powers, rates)
    rng = random.Random(20260926)
    boot = []
    for _ in range(200):
        sampled = [rng.choice(seed_curves) for _ in seeds]
        estimate, _, _ = equivalent_power(powers, [st.mean(c) for c in zip(*sampled)])
        if estimate is not None:
            boot.append(estimate)
    boot.sort()
    ci = [boot[int((len(boot)-1)*.025)], boot[int((len(boot)-1)*.975)]] if len(boot) >= 190 else None
    return {"equivalent_power": power, "identification": status, "power_ci95": ci,
            "bootstrap_bracketed_fraction": len(boot)/200, "anchor_powers": powers,
            "raw_curve": rates, "monotone_curve": curve,
            "score_rate": st.mean(r["score"] for r in records),
            "draw_rate": st.mean(r["draw"] for r in records), "battles": len(records),
            "seed_blocks": len(seeds), "evidence": "PRELIMINARY" if len(seeds)<20 else "HOST_SAMPLE",
            "side_gap": st.mean(r["score"] for r in records if r["side"] == "left")
                        - st.mean(r["score"] for r in records if r["side"] == "right")}


def annotate(rows):
    lookup = {(r["mode"], r["id"]): r for r in rows}
    for row in rows:
        baseline = lookup[(row["mode"], row["baseline"])]
        power, base = row["equivalent_power"], baseline["equivalent_power"]
        delta = None if power is None or base is None else power-base
        row["measured_delta"] = delta
        row["current_delta"] = row["current_power"] - baseline["current_power"]
        row["candidate_points"] = None if delta is None else delta/row.get("units", 1)
        row["power_gap_pct"] = None if power is None else 100*(power/row["current_power"]-1)
        row["outlier"] = "INSUFFICIENT_PEERS"
        row["tuning_candidate"] = None
        if row["kind"] == "count" and int(row["key"]) > 1:
            previous = lookup.get((row["mode"], f"count:{row['style']}:{int(row['key'])-1}"))
            row["marginal_slot_points"] = None if power is None or previous is None or previous["equivalent_power"] is None else power-previous["equivalent_power"]
    groups = defaultdict(list)
    for row in rows:
        if row["kind"] in ("skill", "unique", "weapon", "monster_skill") and row["equivalent_power"] is not None:
            groups[(row["mode"], row["kind"], row["grade"], row["style"])].append(row)
    summaries = []
    for key, group in groups.items():
        values = [r["measured_delta"] for r in group if r["measured_delta"] is not None]
        if not values:
            continue
        median = st.median(values)
        mad = st.median(abs(v-median) for v in values)
        summaries.append(dict(zip(("mode", "kind", "grade", "style"), key), count=len(values),
                              mean_points=st.mean(values), median_points=median, mad=mad))
        for row in group:
            if row["measured_delta"] is None:
                continue
            row["peer_median_points"], row["peer_mad"] = median, mad
            if len(values) < 5:
                continue
            # A floor avoids calling tiny differences an outlier when MAD is 0.
            distance = row["measured_delta"]-median
            threshold = max(3*1.4826*mad, .1*row["current_power"])
            row["outlier"] = "HIGH" if distance>threshold else "LOW" if distance < -threshold else "NORMAL"
            if row["outlier"] in ("HIGH", "LOW"):
                row["tuning_candidate"] = {"status": "UNTESTED_HYPOTHESIS", "step_pct": -5 if distance>0 else 5,
                    "reason": "등급·공격방식 내 중앙값 방향으로 효과 수치를 5% 변경한 별도 입력을 재대전. 탐험 전용 효과는 제외."}
    return summaries


def run(root, output, *, seeds, quick=False, stat=10, modes=(1, 3), suite=None, progress=print):
    output = Path(output)
    if output.exists():
        raise ValueError("출력 폴더는 새 경로여야 합니다: " + str(output))
    if not seeds or len(set(seeds)) != len(seeds) or any(type(s) is not int or not 1<=s<2**31 for s in seeds):
        raise ValueError("seeds must be distinct positive integers")
    if not modes or len(set(modes))!=len(modes) or any(m not in (1,3) for m in modes):
        raise ValueError("modes must contain 1 and/or 3")
    tool_paths = [Path(__file__), Path(__file__).with_name("power_host.py"), Path(__file__).with_name("power_report.py"),
                  ROOT / "tools/msw/mlua_test_harness.py"]
    tool_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in tool_paths}
    host = PowerHost(root)
    builds = suite if suite is not None else build_suite(host, quick=quick, stat=stat)
    validate_suite(builds)
    anchors = []
    anchor_powers = defaultdict(list)
    for level in (4, 7, 10, 14, 20, 32, 64):
        for style in ("physical", "magic"):
            snapshot = host.snapshot(base_build(style, level))
            anchors.append({"level": level, "style": style, "snapshot": snapshot})
            anchor_powers[level].append(snapshot["power"])
    anchor_powers = {k: st.mean(v) for k,v in anchor_powers.items()}
    background = host.snapshot(base_build("physical", stat))
    host.lua.globals().powerBackground = host.table(background)
    rows, matches, snapshots = [], [], {}
    total = len(builds)*len(modes)*len(anchors)*len(seeds)*2
    progress(f"{len(builds)} builds / {total} battles / {len(seeds)} seed blocks")
    for i, build in enumerate(builds):
        snapshot = host.snapshot(build["build"])
        requested = build["build"]["character"].get("skillSlots", {})
        if any(snapshot["skillSlots"].get(k) != v for k,v in requested.items()):
            raise ValueError(f"Source normalized away requested slots: {build['id']}")
        snapshots[build["id"]] = snapshot
        for mode in modes:
            observations = []
            for anchor in anchors:
                for seed in seeds:
                    for side in ("left", "right"):
                        left, right = (snapshot, anchor["snapshot"]) if side=="left" else (anchor["snapshot"], snapshot)
                        result = host.duel(left, right, seed, mode)
                        focal_team = "PARTY" if side=="left" else "MONSTER"
                        focal = next(u for u in result["units"] if u["id"] == ("C01" if side=="left" else "R01"))
                        record = {"build_id": build["id"], "mode": f"{mode}v{mode}", "anchor_level": anchor["level"],
                            "anchor_style": anchor["style"], "seed": seed, "side": side,
                            "score": result["score"] if side=="left" else 1-result["score"], "draw": result["draw"],
                            "source_winner": result["winner"], "ticks": result["endTick"],
                            "rng_draws": result["rngDraws"], "focal_damage": focal["damage"],
                            "focal_healing": focal["healing"], "focal_casts": focal["casts"],
                            "focal_hp": focal["hp"], "focal_team": focal_team}
                        observations.append(record)
                        matches.append(record)
            rows.append({k:v for k,v in build.items() if k!="build"} | {"mode": f"{mode}v{mode}",
                "current_power": snapshot["power"], "breakdown": snapshot["matchingPowerBreakdown"],
                **summarize_curve(observations, anchor_powers, seeds)})
        if i % 5 == 0 or i==len(builds)-1:
            progress(f"{i+1}/{len(builds)} builds, {len(matches)}/{total} battles")
    groups = annotate(rows)
    host.verify()
    report = {"schema_version": 1, "status": "COMPLETED_HOST_ANALYSIS", "native_msw_verified": False,
        "seeds": seeds, "stat_context": stat, "quick": quick, "battle_count": len(matches),
        "source_id": hashlib.sha256(canonical(host.inputs).encode()).hexdigest(),
        "inputs": host.inputs, "host_adaptations": host.adaptations,
        "rows": rows, "grades": groups, "builds": builds, "snapshots": snapshots,
        "anchors": anchors, "background": background,
        "limitations": ["호스트 PvP 실험. Maker 전투 결과와의 동등성은 인증하지 않음.",
            "적 진영의 캐릭터 MP·고유 스킬·원거리 AI 허용만 분석 메모리에서 확장.",
            "시간 초과·동시 전멸은 무승부 0.5. 양 진영 교대 결과를 같은 seed 블록으로 묶음.",
            "등가 전투력은 검·지팡이 기준 스탯 사다리에 대한 50% 득점 지점. 절대적인 정답 아님.",
            "3v3는 동일한 기준 동료 2명의 기여가 포함된 교체 실험. 모든 팀 조합을 대표하지 않음.",
            "무기 level 1~10, 스킬 grade·고유 stage를 따로 비교. 탐험·경제 가치와 획득 난이도는 미평가.",
            "스킬 개수는 명시된 한 가지 장착 순서. 다른 조합의 개당 가치로 일반화 금지.",
            "신뢰구간은 선택한 시드 표본의 변동만 표현. 기준 사다리 밖은 숫자를 외삽하지 않음.",
            "게임 점수·데이터 자동 반영 없음. ±5%는 재검증할 가설이며 보정 효과를 검증한 값이 아님."]}
    report["tool_hashes"] = tool_hashes
    from .power_report import render
    html = render(report)
    host.verify()
    if tool_hashes != {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in tool_paths}:
        raise ValueError("Analysis tool changed during execution; output not published")
    output.mkdir(parents=True)
    (output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (output / "index.html").write_text(html, encoding="utf-8")
    (output / "suite.json").write_text(json.dumps(builds, ensure_ascii=False, indent=2), encoding="utf-8")
    with zipfile.ZipFile(output / "input_sources.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for relative in host.inputs:
            archive.write(host.root / relative, relative)
    (output / "scenario.json").write_text(json.dumps({"seeds": seeds, "stat": stat, "modes": list(modes), "quick": quick,
        "skill_pool": "MonsterSkillData.acquisitionEnabled"}, indent=2), encoding="utf-8")
    for name, data in (("matches", matches), ("contributions", rows), ("grades", groups)):
        keys = list(dict.fromkeys(k for r in data for k in r))
        with (output / (name+".csv")).open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=keys)
            writer.writeheader()
            for record in data:
                writer.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict,list)) else v for k,v in record.items()})
    return report


def validate_suite(builds):
    if not isinstance(builds, list) or not 1<=len(builds)<=2000:
        raise ValueError("suite must contain 1..2000 builds")
    ids = [b.get("id") for b in builds]
    if any(not isinstance(i,str) or not i for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("suite requires unique nonempty ids")
    for b in builds:
        if b.get("baseline") not in ids or b.get("style") not in ("physical","magic"):
            raise ValueError("suite baseline/style invalid")
        if b.get("kind") not in ("baseline","stat","weapon","skill","unique","count","monster_skill"):
            raise ValueError("suite kind invalid")
        if not all(k in b for k in ("key","grade","label","build")):
            raise ValueError("suite metadata missing")
        character=b["build"].get("character",{})
        stats=character.get("stats",{})
        if set(stats)!=set(STATS) or any(type(v) is not int or not 1<=v<=300 for v in stats.values()):
            raise ValueError("suite stats must be integer 1..300 for all six stats")
        if type(character.get("promotion")) is not int or not 0<=character["promotion"]<=4:
            raise ValueError("suite promotion must be 0..4")
        if type(character.get("level")) is not int or not 1<=character["level"]<=100:
            raise ValueError("suite level must be 1..100")
        if b.get("units",1)<=0:
            raise ValueError("suite units must be positive")
        if b["kind"]=="count" and str(b["key"]) not in ('1','2','3','4','5'):
            raise ValueError("count key must be 1..5")


def main():
    parser = argparse.ArgumentParser(description="실제 mLua 기반 전투력 가상 대전·기여도·이상치 분석")
    parser.add_argument("--snapshot", type=Path, help="기존 balance capture/overlay 스냅샷. 생략하면 현재 소스를 임시 동결")
    parser.add_argument("--source-root", type=Path, default=ROOT, help="입력 프로젝트 루트. input_sources.zip을 푼 폴더도 가능")
    parser.add_argument("--out", type=Path, required=True, help="새 결과 폴더")
    parser.add_argument("--seeds", type=int, default=8, help="독립 시드 블록 수 (1~100, 기본 8, 정밀 비교 20 이상)")
    parser.add_argument("--seed-start", type=int, default=1701)
    parser.add_argument("--stat", type=int, default=10, help="통제 기준의 각 스탯 (1~60)")
    parser.add_argument("--quick", action="store_true", help="등급별 대표 표본만 실행")
    parser.add_argument("--duel-only", action="store_true", help="1v1만 실행")
    parser.add_argument("--suite", type=Path, help="내보낸 suite.json을 편집해 사용자 구성 비교")
    args = parser.parse_args()
    if not 1<=args.seeds<=100 or not 1<=args.stat<=60 or not 1<=args.seed_start<=2**30-100:
        parser.error("seeds=1..100, stat=1..60, seed-start=1..1073741724")
    with tempfile.TemporaryDirectory(prefix="de-power-inputs-") as temporary:
        snapshot = CatalogSnapshot(args.snapshot) if args.snapshot else CatalogSnapshot.capture(args.source_root, Path(temporary)/"inputs")
        suite = json.loads(args.suite.read_text(encoding="utf-8-sig")) if args.suite else None
        result = run(snapshot.root, args.out, seeds=list(range(args.seed_start,args.seed_start+args.seeds)),
                     quick=args.quick, stat=args.stat, modes=(1,) if args.duel_only else (1,3),
                     suite=suite, progress=lambda x: print(x, flush=True))
        snapshot.verify()
    print(f"완료: {args.out / 'index.html'} ({result['battle_count']} battles)")


if __name__ == "__main__":
    main()
