"""Fit one monster strength factor per dungeon so its recommended-power squad clears ~3.5
consecutive NORMAL fights without recovery (3 wins, loses the 4th). Run with --help.

The squad is the natural growth state closest to the dungeon's recommended power (monster
calibration growth path, weapon family follows str/int). The factor multiplies monster HP and
attack together; applying it to every role of the dungeon keeps the existing elite/boss/hidden/
dimensional calibration relative to NORMAL. Fast screen: 16 seeds, 7 bisection steps.
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .monster_calibration import FULL_HP_BP, battle, cached_encounter, party_for, scale_monsters
from .stat_power_probe import ROOT, ProbeHost

_H = {}


def progress(host, squad, did, factor, seeds, cap=6):
    values = []
    for seed in seeds:
        hp = {m["characterId"]: FULL_HP_BP for m in squad}
        total = 0.0
        for step in range(cap):
            alive = [dict(m, currentHpBp=hp[m["characterId"]]) for m in squad if hp[m["characterId"]] > 0]
            if not alive:
                break
            enc = scale_monsters(cached_encounter(host, did, "NORMAL", 7919 * seed + 131 * step + 17), factor)
            r = battle(host, alive, enc, 104729 * seed + 31 * step + 11)
            for cid, s in r["members"].items():
                hp[cid] = int(FULL_HP_BP * s["hp"] / max(1, s["maxHp"]))
            if r["winner"] != "PARTY":
                left = sum(m["hp"] for m in r["monsters"])
                total += 1 - left / max(1, sum(m["maxHp"] for m in r["monsters"]))
                break
            total += 1
        values.append(total)
    return st.mean(values)


def fit(did):
    if "h" not in _H:
        _H["h"] = ProbeHost(ROOT)
    host = _H["h"]
    d = host.dungeon_rows[did]
    state, power = party_for(host, did.split("_")[1], d["recommended_power"])
    squad = host.build_squad(state)
    seeds = list(range(1, 17))
    lo, hi = 0.3, 4.0
    trace = []
    for _ in range(7):
        mid = (lo * hi) ** 0.5
        value = progress(host, squad, did, mid, seeds)
        trace.append((round(mid, 4), round(value, 3)))
        if value > 3.5:
            lo = mid
        else:
            hi = mid
    factor = (lo * hi) ** 0.5
    return {"dungeon": did, "recommended": d["recommended_power"], "squad_power": power,
            "factor": round(factor, 4), "trace": trace, "base": round(progress(host, squad, did, 1.0, seeds), 3)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args(argv)
    host = ProbeHost(ROOT)
    dungeons = sorted(host.dungeon_rows, key=lambda d: host.dungeon_rows[d]["recommended_power"])
    with ProcessPoolExecutor(args.workers) as ex:
        rows = list(ex.map(fit, dungeons))
    args.out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        print(f"{r['dungeon']:<20} rec={r['recommended']:>5} squad={r['squad_power']:>7.0f} now={r['base']:.2f} factor={r['factor']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
