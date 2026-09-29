"""Rebuild the good-player EV scenario (escape model, phi curve, run minutes) from measured inputs.

Usage:
  python -B build_scenario.py --snapshot <snap> --work <dir> --start-power <P> [--base <scenario>] [--out <scenario>]

<dir> must hold (see Docs/plan/User_Simulator_EV_Handoff_20260927.md):
  curves.json                      build_curves.py output of the monster bench
  bench_rival/rival_bench.json     rival bench at party = recommended power (--rival-ratios 1.0)
  esc_forest_<STRATEGY>.json       DUN_LOW_FOREST batches for the six strategies
  esc_ruins_MONSTER_HUNT.json      DUN_LOW_RUINS MONSTER_HUNT batch
  phi_<DUNGEON>.json               MONSTER_HUNT batches of the start party in harder dungeons
  boss_curve.json                  (optional) boss_retry_bench.py output -> ev_model.boss_attempt
<P> is the start party power in EV-model units (good-player summary `reserve_squad_power`).
"""
import argparse, csv, json, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
GRADE_OF = {"LOWER": "LOW", "INTERMEDIATE": "MID", "UPPER": "HIGH", "HIGHEST": "TOP"}
STRATEGIES = ("MONSTER_HUNT", "BALANCE", "BOSS", "PARTY_HUNT", "TREASURE", "TREASURE_HUNTER")
# Human rival contact per run: the AI avoids most rivals; a person meets one every few runs (declared).
RIVAL_PER_RUN = 0.3
# Real-time model: manual command 2.5 s (declared), auto step 1.25 s + 0.15 s RTT, 0.35 step/turn (traced),
# 30 s entry/result overhead, grades scale by portOpenTick, failed runs last 0.8 x an escape.
MANUAL_SEC_PER_STEP, AUTO_SEC_PER_STEP, OVERHEAD_SEC, FAIL_SHARE, STEPS_PER_TURN = 2.5, 1.4, 30.0, 0.8, 0.35
PORT = {"LOW": 360, "MID": 420, "HIGH": 480, "TOP": 540}
LOW_ESCAPE_TARGET = 0.80


def interp(points, x):
    pts = sorted(points)
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def rows_of(path):
    return [r for r in json.loads(path.read_text(encoding="utf-8"))["rows"] if r.get("ok")]


def role_count(rows, role):
    return sum(v for r in rows for k, v in (r.get("battles") or {}).items() if k.startswith(role.upper() + ":")) / len(rows)


BOSS_GRADE = {"LOW": "LOW", "MID": "MID", "UP": "HIGH", "TOP": "TOP"}
BOSS_MIN_KILL = 0.5  # declared: a player retries a boss only when the 3-attempt plan usually succeeds
COMBAT_STEP_SEC = 0.05


def boss_attempt_model(rows):
    """boss_retry_bench rows -> monotone P(kill by attempt 3) by power ratio and grade, plus attempt time."""
    def curve(selected):
        by_pct = {}
        for r in selected:
            by_pct.setdefault(r["pct"], []).append(r)
        points, best = [], 0.0
        for pct in sorted(by_pct):
            best = max(best, statistics.mean(r["kill_by_3"] for r in by_pct[pct]))
            points.append([round(pct / 100, 3), round(best, 3)])
        return points

    def seconds(selected):
        at_rec = [r for r in selected if r["pct"] == 100] or selected
        k1 = statistics.mean(r["kill_by_1"] for r in at_rec)
        k2 = statistics.mean(r["kill_by_2"] for r in at_rec)
        k3 = max(1e-9, statistics.mean(r["kill_by_3"] for r in at_rec))
        attempt = statistics.median(r["attempt_ticks_median"] for r in selected) * COMBAT_STEP_SEC
        kill_attempts = (1 * k1 + 2 * (k2 - k1) + 3 * (k3 - k2)) / k3
        return {"kill": round(kill_attempts * attempt, 1), "fail": round(3 * attempt, 1)}

    by_grade = {}
    times = {}
    for prefix, grade in BOSS_GRADE.items():
        selected = [r for r in rows if r["dungeon"].split("_")[1] == prefix]
        if selected:
            by_grade[grade] = curve(selected)
            times[grade] = seconds(selected)
    return {"kill_curve": {"default": curve(rows), "by_grade": by_grade},
            "min_kill_rate": BOSS_MIN_KILL, "attempt_seconds_by_grade": times, "failed_escape": 0.0,
            "evidence": (f"boss_retry_bench: {len({r['dungeon'] for r in rows})} dungeons x "
                         f"{sorted({r['pct'] for r in rows})}% recommended power x 16 seeds; "
                         "one squad, 3 attempts NONE/LIGHT/HEAVY injury, boss HP carried in the dungeon instance. "
                         f"Declared: retry only when P(kill)>={BOSS_MIN_KILL}, routed after 3 losses (failed_escape 0), "
                         "boss activity XP and post-run injury treatment ignored (conservative).")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True, type=Path)
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--start-power", required=True, type=float)
    ap.add_argument("--base", type=Path, default=ROOT / "tools/msw/balance/scenarios/ev_profiles_365.json")
    ap.add_argument("--out", type=Path, default=ROOT / "tools/msw/balance/scenarios/ev_profiles_365.json")
    args = ap.parse_args()
    work = args.work
    curves = json.loads((work / "curves.json").read_text(encoding="utf-8"))
    dungeons = {r["dungeonId"]: {"grade": GRADE_OF.get(r["grade"], r["grade"]), "rec": int(r["recommendedPower"])}
                for r in csv.DictReader(open(args.snapshot / "RootDesk/MyDesk/Data/Catalogs/DungeonCatalogData.csv",
                                             encoding="utf-8-sig"))}

    # Rival curve: the bench's rival shape shifted so ratio 1.0 equals the measured slot-average win.
    rival_rows = json.loads((work / "bench_rival" / "rival_bench.json").read_text(encoding="utf-8"))
    slot = {"LOW": 4, "SIMILAR": 2, "HIGH": 1}
    by_band = {b: statistics.mean(r["win"] for r in rival_rows if r["band"] == b) for b in slot}
    rival_at_1 = sum(slot[b] * by_band[b] for b in slot) / sum(slot.values())
    base_rival = curves["win_curves"].get("rival", {}).get("default") or [[0.5, 0.0], [1.0, rival_at_1], [1.5, 1.0]]
    shift = rival_at_1 - interp(base_rival, 1.0)
    rival_curve = [[x, round(min(1.0, max(0.0, y + shift)), 3)] for x, y in base_rival]

    hunt = rows_of(work / "esc_forest_MONSTER_HUNT.json") + rows_of(work / "esc_forest_BALANCE.json") \
        + rows_of(work / "esc_ruins_MONSTER_HUNT.json")
    normal, elite = role_count(hunt, "normal"), role_count(hunt, "elite")
    losses = sum(v for r in hunt for k, v in (r.get("battles") or {}).items() if not k.endswith(":PARTY"))
    battle_fails = sum(1 for r in hunt if r["outcome"] != "SUCCESS" and r.get("battles"))
    phi = round(battle_fails / max(1, losses), 3)
    battles_per_run = {"normal": round(normal, 2), "elite": round(elite, 2), "rival": RIVAL_PER_RUN}

    def model_escape(grade, ratio, share, counts):
        f = 1.0
        for role, count in counts.items():
            c = curves["win_curves"][role]
            pts = (c.get("by_grade") or {}).get(grade) or c["default"]
            f *= max(0.0, 1 - share * (1 - interp(pts, ratio))) ** count
        return f

    # Loss->failure share by power ratio: invert the model per dungeon, then a run-weighted
    # non-increasing fit (pool-adjacent-violators on the reversed ratio axis).
    groups = {"DUN_LOW_FOREST": rows_of(work / "esc_forest_MONSTER_HUNT.json"),
              "DUN_LOW_RUINS": rows_of(work / "esc_ruins_MONSTER_HUNT.json")}
    for path in sorted(work.glob("phi_*.json")):
        groups[path.stem[4:]] = rows_of(path)
    phi_table, points = {}, []
    for dungeon, rows in groups.items():
        ratio = args.start_power / dungeons[dungeon]["rec"]
        grade = dungeons[dungeon]["grade"]
        counts = {role: role_count(rows, role) for role in ("normal", "elite")}
        observed = sum(r["outcome"] == "SUCCESS" for r in rows) / len(rows)
        target = min(max(observed, 0.5 / len(rows)), 1 - 0.5 / len(rows))
        if model_escape(grade, ratio, 0.0, counts) <= target:
            share = 0.0
        elif model_escape(grade, ratio, 1.0, counts) >= target:
            share = 1.0
        else:
            lo, hi = 0.0, 1.0
            for _ in range(60):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if model_escape(grade, ratio, mid, counts) > target else (lo, mid)
            share = (lo + hi) / 2
        phi_table[dungeon] = {"ratio": round(ratio, 3), "grade": grade, "runs": len(rows), "escape": round(observed, 3),
                              "battles": {k: round(v, 2) for k, v in counts.items()}, "fitted_share": round(share, 3)}
        points.append([ratio, share, len(rows)])
    blocks = []
    for x, y, w in sorted(points, reverse=True):
        blocks.append([x * w, y * w, w])
        while len(blocks) > 1 and blocks[-2][1] / blocks[-2][2] > blocks[-1][1] / blocks[-1][2]:
            b = blocks.pop()
            a = blocks[-1]
            a[0] += b[0]; a[1] += b[1]; a[2] += b[2]
    phi_curve = []
    for a, b, w in sorted(blocks, key=lambda blk: blk[0] / blk[2]):
        point = [round(a / w, 3), round(b / w, 3)]
        if not phi_curve or point[0] > phi_curve[-1][0]:
            phi_curve.append(point)
    model = {"win_curves": {"normal": curves["win_curves"]["normal"], "elite": curves["win_curves"]["elite"],
                            "rival": {"default": rival_curve}},
             "battles_per_run": battles_per_run, "loss_failure_share": phi}
    if len(phi_curve) >= 2:
        model["loss_failure_curve"] = phi_curve

    def factor(grade, ratio):
        # Same formula as good_player_model._escape_battle_factor, including the rival role.
        share = interp(phi_curve, ratio) if len(phi_curve) >= 2 else phi
        f = 1.0
        for role, count in battles_per_run.items():
            c = model["win_curves"][role]
            pts = (c.get("by_grade") or {}).get(grade) or c["default"]
            f *= max(0.0, 1 - share * (1 - interp(pts, ratio))) ** count
        return f

    human_base = round(min(1.0, LOW_ESCAPE_TARGET / factor("LOW", 1.0)), 3)
    ai_base = {}
    for name in STRATEGIES:
        rows = rows_of(work / f"esc_forest_{name}.json")
        nav = sum(1 for r in rows if r["outcome"] != "SUCCESS" and not r.get("battles"))
        ai_base[name] = {"escape_base": round(1 - nav / len(rows), 3),
                         "observed_escape": round(sum(r["outcome"] == "SUCCESS" for r in rows) / len(rows), 3),
                         "runs": len(rows), "mean_kills": round(statistics.mean(r["kills"] or 0 for r in rows), 2)}

    ticks = curves["battle_ticks_median"]
    esc_turns = statistics.median(r["turns"] for r in hunt if r["outcome"] == "SUCCESS")
    steps_low = esc_turns * STEPS_PER_TURN
    run_minutes, auto_minutes = {}, {}
    for grade, port in PORT.items():
        scale = port / PORT["LOW"]
        battle_s = scale * (normal * ticks[grade]["normal"] + elite * ticks[grade]["elite"]) * 0.05
        manual = (steps_low * scale * MANUAL_SEC_PER_STEP + battle_s + OVERHEAD_SEC) / 60
        auto = (steps_low * scale * AUTO_SEC_PER_STEP + battle_s + OVERHEAD_SEC) / 60
        run_minutes[grade] = {"escape": round(manual, 2), "fail": round(manual * FAIL_SHARE, 2)}
        auto_minutes[grade] = {"escape": round(auto, 2), "fail": round(auto * FAIL_SHARE, 2)}

    evidence = {
        "snapshot": str(args.snapshot), "start_power": args.start_power,
        "rival": f"rival bench at party=recommended: LOW {by_band['LOW']:.3f} / SIMILAR {by_band['SIMILAR']:.3f} / HIGH {by_band['HIGH']:.3f}",
        "battles_per_run": f"{len(hunt)} authored runs (LOW_FOREST MONSTER_HUNT+BALANCE, LOW_RUINS MONSTER_HUNT); rival {RIVAL_PER_RUN}/run declared",
        "loss_failure_share": f"{battle_fails} battle-caused failures / {losses} lost battles",
        "loss_failure_by_dungeon": phi_table, "human_escape_base": f"LOW ratio 1.0 escapes {LOW_ESCAPE_TARGET}",
        "ai_escape_base": ai_base, "auto_run_minutes_by_grade": auto_minutes,
        "time": f"manual {MANUAL_SEC_PER_STEP}s/command, auto {AUTO_SEC_PER_STEP}s/step, {OVERHEAD_SEC:.0f}s overhead, "
                f"{STEPS_PER_TURN} step/turn, LOW escape {esc_turns} turns, portOpenTick scaling, battle ticks x 50ms",
    }
    scenario = json.loads(args.base.read_text(encoding="utf-8"))
    ev = dict(scenario["ev_model"])
    ev.pop("clear_curve", None)
    boss_path = work / "boss_curve.json"
    if boss_path.is_file():
        ev["boss_attempt"] = boss_attempt_model(json.loads(boss_path.read_text(encoding="utf-8")))
        evidence["boss_attempt"] = ev["boss_attempt"]["evidence"]
    ev["escape_model"] = dict(model, evidence=f"dungeon_combat_bench + authored camping escape batches; details in {args.out.stem}.evidence.json")
    ev["run_minutes_by_grade"] = run_minutes
    ev["reserve_squad"] = {"power_ratio": 1.0, "evidence": "StarterRosterData 3 starters + LifecycleFacilityData scout 1 slot/6h; "
                           "reserve fields starter-strength power (spare drops cover its gear), its own growth ignored"}
    ev["evidence"] = (f"win curves: dungeon_combat_bench; battles/run and phi curve: authored camping AI runs; human escape_base "
                      f"{human_base} sets LOW ratio 1.0 escape to {LOW_ESCAPE_TARGET}; details in {args.out.stem}.evidence.json")
    scenario["ev_model"] = ev
    scenario["timing"] = {"assumed_run_minutes": run_minutes["LOW"]["escape"], "evidence": "FALLBACK_ONLY_run_minutes_by_grade_PREFERRED"}
    for profile in scenario["profiles"]:
        profile["ev_model"] = dict(profile.get("ev_model") or {}, escape_base=human_base)
    args.out.with_name(args.out.stem + ".evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=1), encoding="utf-8")
    args.out.write_text(json.dumps(scenario, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"phi_curve": phi_curve, "phi_table": phi_table, "battles": battles_per_run, "human_base": human_base,
                      "rival_at_1": round(rival_at_1, 3), "ai": ai_base, "run_minutes": run_minutes}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
