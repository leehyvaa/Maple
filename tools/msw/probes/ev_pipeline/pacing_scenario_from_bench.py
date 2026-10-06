"""pacing_current_bench output -> good-player scenario curves (normal/elite win, boss 3-attempt kill, attempt time).

Usage:
  python -B pacing_scenario_from_bench.py --bench <bench.json> --base <scenario.json> --out <scenario.json>
      [--boss-bench <bench.json>] [--battles-normal N --battles-elite N --loss-failure-share F]
      [--loss-failure-curve '[[ratio, share], ...]']

Each dungeon's sampled power ratios become a monotone (isotonic) curve; everything else in the
base scenario (profiles, timing, escape base) is kept unless overridden on the command line.
"""
import argparse
import json
import statistics
from pathlib import Path

GRADE = {"LOW": "LOW", "MID": "MID", "UP": "HIGH", "TOP": "TOP"}
TICK_SECONDS = 0.05


def isotonic(points):
    blocks = []
    for x, y in sorted(points):
        blocks.append([x, y, 1])
        while len(blocks) > 1 and blocks[-2][1] > blocks[-1][1]:
            b = blocks.pop()
            a = blocks[-1]
            n = a[2] + b[2]
            a[0], a[1], a[2] = (a[0] * a[2] + b[0] * b[2]) / n, (a[1] * a[2] + b[1] * b[2]) / n, n
    return [[round(x, 4), round(y, 4)] for x, y, _ in blocks]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--bench", type=Path, required=True)
    p.add_argument("--base", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--boss-bench", type=Path, help="separate bench for boss curves (e.g. --boss-start-hp-bp shared boss)")
    p.add_argument("--battles-normal", type=float)
    p.add_argument("--battles-elite", type=float)
    p.add_argument("--loss-failure-share", type=float)
    p.add_argument("--loss-failure-curve", help="JSON [[ratio, share], ...] non-increasing; overrides the constant share")
    p.add_argument("--evidence", default="")
    args = p.parse_args(argv)
    bench = json.loads(args.bench.read_text(encoding="utf-8"))
    scenario = json.loads(args.base.read_text(encoding="utf-8"))
    ev = scenario["ev_model"]
    escape = ev["escape_model"]
    curves = {"normal": {}, "elite": {}, "boss": {}}
    attempt = {}
    for row in bench["rows"]:
        did = row["dungeon"]
        for role, key in (("normal", "NORMAL"), ("elite", "ELITE")):
            curves[role][did] = isotonic([(pt["ratio"], pt["win"][key]) for pt in row["points"]])
    boss_bench = json.loads(args.boss_bench.read_text(encoding="utf-8")) if args.boss_bench else bench
    for row in boss_bench["rows"]:
        did = row["dungeon"]
        curves["boss"][did] = isotonic([(pt["ratio"], pt["win"]["BOSS"]) for pt in row["points"]])
        grade = GRADE[did.split("_")[1]]
        attempt.setdefault(grade, []).extend(pt["ticks"]["BOSS"] * TICK_SECONDS for pt in row["points"])
    for role in ("normal", "elite"):
        escape["win_curves"][role]["by_dungeon"] = curves[role]
    ev["boss_attempt"]["kill_curve"]["by_dungeon"] = curves["boss"]
    ev["boss_attempt"]["attempt_seconds_by_grade"] = {
        g: {"kill": statistics.mean(v), "fail": statistics.mean(v)} for g, v in attempt.items()}
    if args.battles_normal is not None:
        escape["battles_per_run"]["normal"] = args.battles_normal
    if args.battles_elite is not None:
        escape["battles_per_run"]["elite"] = args.battles_elite
    if args.loss_failure_share is not None:
        escape["loss_failure_share"] = args.loss_failure_share
    if args.loss_failure_curve:
        escape["loss_failure_curve"] = json.loads(args.loss_failure_curve)
    if args.evidence:
        ev["evidence"] = args.evidence
    args.out.write_text(json.dumps(scenario, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
