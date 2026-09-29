"""Danger-equivalent power per dungeon under a good-player EV scenario.

For each dungeon, finds the party power at which the escape model's battle factor equals LOW_FOREST's
factor at exactly its recommended power, and the power where the factor reaches 0.8.
equivalent / recommended close to 1.0 means the recommended power matches the dungeon's real danger.

Usage: python -B grade_equivalence.py --snapshot <snap> [--scenario <ev scenario>] [--ceiling 7070,8420]
"""
import argparse, csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.good_player_model import _dungeon_clear_rate


def solve(ev, dungeon, target):
    lo, hi = 0.1 * dungeon["recommended_power"], 3.0 * dungeon["recommended_power"]
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if _dungeon_clear_rate(ev, dungeon, mid) >= target else (mid, hi)
    return hi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True, type=Path)
    ap.add_argument("--scenario", type=Path, default=ROOT / "tools/msw/balance/scenarios/ev_profiles_365.json")
    ap.add_argument("--ceiling", default="", help="comma-separated party powers to report factors at")
    args = ap.parse_args()
    ev = json.loads(args.scenario.read_text(encoding="utf-8"))["ev_model"]
    rows = [r for r in csv.DictReader(open(args.snapshot / "RootDesk/MyDesk/Data/Catalogs/DungeonCatalogData.csv",
                                           encoding="utf-8-sig"))
            if r.get("enabled", "true").lower() == "true" and r["grade"].upper() != "MUTATION"]
    dungeons = [{"dungeon_id": r["dungeonId"], "grade": r["grade"], "grade_order": int(r["gradeOrder"]),
                 "recommended_power": int(r["recommendedPower"])} for r in rows]
    anchor = next(d for d in dungeons if d["dungeon_id"] == "DUN_LOW_FOREST")
    target = _dungeon_clear_rate(ev, anchor, anchor["recommended_power"])
    ceilings = [float(v) for v in args.ceiling.split(",") if v]
    print(f"anchor factor (LOW_FOREST at recommended) = {target:.3f}")
    for d in dungeons:
        eq = solve(ev, d, target)
        line = (f"{d['dungeon_id']:<20} rec {d['recommended_power']:>6}  equivalent {eq:>7.0f}  "
                f"ratio {eq / d['recommended_power']:.3f}  factor0.8_at {solve(ev, d, 0.8):>7.0f}")
        for power in ceilings:
            line += f"  @{power:.0f}={_dungeon_clear_rate(ev, d, power):.3f}"
        print(line)


if __name__ == "__main__":
    main()
