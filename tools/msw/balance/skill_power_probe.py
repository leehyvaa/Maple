"""Fast slot-skill power screen: solo 70% + synergy-high 30%, 1v1 and 3v3. Run with --help.

Metric: mirror duels (same seeds, sides swapped) between the build with the target and the
same build without it; the score is the end-of-battle HP-fraction margin, a continuous value
that needs few seeds. Calibration: +k main stat and +k VIT on the same base measured the same
way; one main or VIT point is worth 18 display power (the equipment display scale), so a skill's
margin converts to display-power units directly comparable with stats and equipment.

Synergy high: two partner skills sharing the target's synergy code are equipped on both sides,
then the target is added to one side. If that is lower than solo, solo is the high point.
Fast screening only: no selection over many packages, no confidence certification.
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import statistics as st
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STATS = ("str", "agi", "int", "vit", "sense", "luck")
GRADES = ("COMMON", "RARE", "EPIC", "LEGENDARY", "ULTIMATE")
DISPLAY_PER_POINT = 18
WEAPON = {"physical": "wp_sword_1302009", "magic": "wp_staff_1382019"}  # level 5 drop weapons


def base_build(style, stat):
    stats = dict.fromkeys(STATS, stat)
    return {"character": {"templateId": "starter_guardian" if style == "physical" else "starter_mage",
            "level": 40, "promotion": 4, "potential": 300, "stats": stats,
            "uniqueSkillId": "unique_v2_vitality", "uniqueSkillLevel": 1, "personalityTag": "",
            "skillSlots": {f"slot{i}": "" for i in range(1, 6)}},
            "equipment": {"weapon": WEAPON[style], "armor": "ar_bulwark_plate"}}


def slot_for(skill, used):
    if skill["grade"] == "ULTIMATE":
        order = ["slot5"]
    elif skill["kind"] == "PASSIVE":
        order = ["slot2", "slot4"]
    else:
        order = ["slot1", "slot3", "slot5"]
    return next((s for s in order if s not in used), None)


def equip(build, skills):
    build = copy.deepcopy(build)
    used = set()
    for skill in skills:
        slot = slot_for(skill, used)
        if slot is None:
            return None
        used.add(slot)
        build["character"]["skillSlots"][slot] = skill["skillId"]
    return build


def synergy_code(row):
    return (row.get("synergy") or "").split("/")[0].strip()


def partners(target, pool):
    code = synergy_code(target)
    if not code:
        return []
    rank = GRADES.index(target["grade"])
    same = [r for r in pool if r["skillId"] != target["skillId"] and synergy_code(r) == code
            and r["grade"] != "ULTIMATE"]
    same.sort(key=lambda r: (abs(GRADES.index(r["grade"]) - rank), r["skillId"]))
    chosen = []
    for r in same:
        if equip(base_build("physical", 10), [target] + chosen + [r]) is not None:
            chosen.append(r)
        if len(chosen) == 2:
            break
    return chosen


_W = {}


def _host():
    if "host" not in _W:
        from .power_host import PowerHost
        _W["host"] = PowerHost(ROOT)
    return _W["host"]


def margin(host, focal, opponent, seed, mode, companions):
    total = 0.0
    for left, right, sign in ((focal, opponent, 1), (opponent, focal, -1)):
        result = host.duel(left, right, seed, mode, companions)
        frac = {}
        for team in ("PARTY", "MONSTER"):
            units = [u for u in result["units"] if u["team"] == team]
            frac[team] = sum(max(0, u["hp"]) for u in units) / max(1, sum(u["maxHp"] for u in units))
        total += sign * (frac["PARTY"] - frac["MONSTER"])
    return total / 2


def _job(job):
    host = _host()
    snap = lambda b: host.snapshot(b)
    companions = [snap(base_build("physical", job["stat"])), snap(base_build("magic", job["stat"]))]
    focal, opponent = snap(job["focal"]), snap(job["opponent"])
    out = {}
    for mode in (1, 3):
        values = [margin(host, focal, opponent, seed, mode, companions if mode == 3 else None)
                  for seed in job["seeds"]]
        out[mode] = st.mean(values)
    return job["id"], out


def plan(pool, stat, seeds, ids=None):
    jobs, meta = [], {}
    for style in ("physical", "magic"):
        base = base_build(style, stat)
        main = "str" if style == "physical" else "int"
        for k in (3, 6):
            b = copy.deepcopy(base)
            b["character"]["stats"][main] += k
            b["character"]["stats"]["vit"] += k
            jobs.append({"id": f"cal|{style}|{k}", "focal": b, "opponent": base, "stat": stat, "seeds": seeds})
        for row in pool:
            if ids and row["skillId"] not in ids:
                continue
            solo = equip(base, [row])
            jobs.append({"id": f"S|{style}|{row['skillId']}", "focal": solo, "opponent": base, "stat": stat, "seeds": seeds})
            support = partners(row, pool)
            meta[row["skillId"]] = [r["skillId"] for r in support]
            if support:
                with_t, without = equip(base, support + [row]), equip(base, support)
                if with_t is not None and without is not None:
                    jobs.append({"id": f"H|{style}|{row['skillId']}", "focal": with_t, "opponent": without,
                                 "stat": stat, "seeds": seeds})
    return jobs, meta


def summarize(pool, results, meta):
    cal = {}
    for style in ("physical", "magic"):
        for mode in (1, 3):
            pts = [(2 * k * DISPLAY_PER_POINT, results[f"cal|{style}|{k}"][mode]) for k in (3, 6)]
            # display = slope * margin, least squares through the origin.
            slope = sum(d * m for d, m in pts) / max(1e-9, sum(m * m for _, m in pts))
            cal[(style, mode)] = slope
    rows = []
    for row in pool:
        sid = row["skillId"]
        if f"S|physical|{sid}" not in results:
            continue
        solo, high = [], []
        for style in ("physical", "magic"):
            for mode in (1, 3):
                s = results[f"S|{style}|{sid}"][mode] * cal[(style, mode)]
                h = results.get(f"H|{style}|{sid}", {}).get(mode)
                h = s if h is None else max(s, h * cal[(style, mode)])
                solo.append(s)
                high.append(h)
        S, H = st.mean(solo), st.mean(high)
        rows.append({"skillId": sid, "name": row["displayName"], "grade": row["grade"], "kind": row["kind"],
                     "S": round(S, 1), "H": round(H, 1), "C": round(0.7 * S + 0.3 * H, 1),
                     "partners": meta.get(sid, [])})
    return cal, rows


def load_pool():
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv"
    return [r for r in csv.DictReader(path.open(encoding="utf-8-sig")) if r["acquisitionEnabled"] == "true"]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--stat", type=int, default=15)
    p.add_argument("--seeds", type=int, default=6)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--ids", nargs="*")
    args = p.parse_args(argv)
    started = time.monotonic()
    pool = load_pool()
    jobs, meta = plan(pool, args.stat, list(range(1, args.seeds + 1)), set(args.ids or []))
    print(f"jobs {len(jobs)}", flush=True)
    results = {}
    with ProcessPoolExecutor(args.workers) as ex:
        for i, (jid, out) in enumerate(ex.map(_job, jobs, chunksize=2)):
            results[jid] = out
            if i % 40 == 0:
                print(f"  {i+1}/{len(jobs)} {time.monotonic()-started:.0f}s", flush=True)
    cal, rows = summarize(pool, results, meta)
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"stat": args.stat, "seeds": args.seeds, "display_per_point": DISPLAY_PER_POINT,
              "calibration": {f"{s}|{m}": v for (s, m), v in cal.items()}, "rows": rows,
              "raw": results, "elapsed_sec": round(time.monotonic() - started)}
    (args.out / "skill_probe.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for g in GRADES:
        cs = [r["C"] for r in rows if r["grade"] == g]
        if cs:
            print(f"{g:<10} n={len(cs):<3} median C={st.median(cs):7.1f} mean={st.mean(cs):7.1f} min={min(cs):7.1f} max={max(cs):7.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
