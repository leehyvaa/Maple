"""Normal-boss retry curve for the EV model's `boss_attempt` input.

Usage: python -B boss_retry_bench.py <file-with-reference-account-path> <calibration-work-dir> <out.json>

<calibration-work-dir> holds monster_calibration's ladder.json. One squad at PCT% of the dungeon's
recommended power retries the normal boss 3 times (injury NONE -> LIGHT -> HEAVY) with boss HP carried,
like `monster_calibration --stage boss`. Records kill-by-attempt rates and the median attempt length.
"""
import json, statistics, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
import tools.msw.balance.monster_calibration as mc

PCTS = (60, 75, 90, 100, 110, 125, 150)
SEEDS = 16


def job(args):
    ref, work, d, pct = args
    mc._worker_init(".", open(ref).read().strip(), work)
    h = mc._WORKER["host"]
    squads = mc._squads(h, d, pct)
    kill = [0, 0, 0]
    ticks = []
    for seed in range(1, SEEDS + 1):
        enc0 = mc.cached_encounter(h, d, "BOSS", 7919 * seed + 13, "")
        boss_hp = None
        for attempt, squad in enumerate(squads):
            enc = json.loads(json.dumps(enc0))
            r = mc.battle(h, [dict(m, currentHpBp=mc.FULL_HP_BP) for m in squad], enc,
                          104729 * seed + 7 + 977 * attempt, boss_hp)
            ticks.append(int(r.get("endTick") or 0))
            boss = next((m for m in r["monsters"] if m["boss"]), r["monsters"][0])
            if r["winner"] == "PARTY" or boss["hp"] <= 0:
                for k in range(attempt, 3):
                    kill[k] += 1
                break
            boss_hp = boss["hp"]
    return {"dungeon": d, "pct": pct, "kill_by_1": kill[0] / SEEDS, "kill_by_2": kill[1] / SEEDS,
            "kill_by_3": kill[2] / SEEDS, "attempt_ticks_median": statistics.median(ticks), "attempts": len(ticks)}


if __name__ == "__main__":
    ref, work, out = sys.argv[1], sys.argv[2], sys.argv[3]
    mc._worker_init(".", open(ref).read().strip(), work)
    dungeons = sorted(mc._WORKER["host"].dungeon_rows)
    rows = []
    with ProcessPoolExecutor(10) as ex:
        for row in ex.map(job, [(ref, work, d, p) for d in dungeons for p in PCTS]):
            rows.append(row)
            print(json.dumps(row), flush=True)
    Path(out).write_text(json.dumps(rows, indent=1), encoding="utf-8")
