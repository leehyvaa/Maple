"""Fit per-dungeon monster role factors against the recommended-power squad. Run with --help.

Targets (fast screen, bisection on one HP+attack factor per role, applied relative to the
current DUNGEON_ROLE_STAT_BP_JSON values):
- NORMAL: consecutive NORMAL fights without recovery, mean progress (wins + losing-fight monster
  HP fraction) = --normal-target (2.6: two wins reliably, the third one close). ELITE follows the
  NORMAL factor so the authored "upper-grade normals with a debuff" elite design is untouched.
- BOSS: one full-HP attempt removes --boss-target of the boss's HP (0.40).
- HIDDEN_BOSS / DIMENSIONAL_BOSS: 1.5x / 2x as strong as that boss, i.e. the same attempt removes
  boss-target / 1.5 and boss-target / 2 of their HP.
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .monster_calibration import (FULL_HP_BP, battle, build_encounter, party_for, scale_monsters,
                                  tier_boss_id)
from .monster_pace_fit import progress
from .stat_power_probe import ROOT, ProbeHost

_H = {}


def boss_removed(host, squad, did, role, factor, seeds):
    explicit = tier_boss_id(host, did, role) if role in ("HIDDEN_BOSS", "DIMENSIONAL_BOSS") else ""
    cache = host.__dict__.setdefault("_role_cache", {})
    values = []
    for seed in seeds:
        key = (did, role, seed)
        if key not in cache:
            cache[key] = json.dumps(build_encounter(host, did, role, 7919 * seed + 13, explicit))
        enc = scale_monsters(json.loads(cache[key]), factor)
        r = battle(host, [dict(m, currentHpBp=FULL_HP_BP) for m in squad], enc, 104729 * seed + 7)
        bosses = [m for m in r["monsters"] if m["boss"]] or r["monsters"]
        values.append(st.mean(1 - m["hp"] / max(1, m["maxHp"]) for m in bosses))
    return st.mean(values)


def bisect(metric, target, steps=7, lo=0.15, hi=6.0):
    trace = []
    for _ in range(steps):
        mid = (lo * hi) ** 0.5
        value = metric(mid)
        trace.append((round(mid, 4), round(value, 3)))
        if value > target:
            lo = mid
        else:
            hi = mid
    return (lo * hi) ** 0.5, trace


def fit(job):
    if "h" not in _H:
        _H["h"] = ProbeHost(ROOT)
    host = _H["h"]
    did = job["dungeon"]
    d = host.dungeon_rows[did]
    state, power = party_for(host, did.split("_")[1], d["recommended_power"])
    squad = host.build_squad(state)
    seeds = list(range(1, job["seeds"] + 1))
    out = {"dungeon": did, "recommended": d["recommended_power"], "squad_power": power}
    out["NORMAL"], out["NORMAL_trace"] = bisect(lambda f: progress(host, squad, did, f, seeds), job["normal"])
    for role, target in (("BOSS", job["boss"]), ("HIDDEN_BOSS", job["boss"] / 1.5),
                         ("DIMENSIONAL_BOSS", job["boss"] / 2)):
        out[role], out[role + "_trace"] = bisect(lambda f: boss_removed(host, squad, did, role, f, seeds), target)
    return out


def apply(fits):
    import csv
    import io
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv"
    raw = path.read_text(encoding="utf-8-sig")
    bom = path.read_bytes().startswith(b"\xef\xbb\xbf")
    rows = list(csv.reader(io.StringIO(raw)))
    col = rows[0].index("stringValue")
    for row in rows[1:]:
        if row and row[0] == "DUNGEON_ROLE_STAT_BP_JSON":
            data = json.loads(row[col])
            for fitted in fits:
                roles = data[fitted["dungeon"]]
                for role, factor in (("NORMAL", fitted["NORMAL"]), ("ELITE", fitted["NORMAL"]),
                                     ("BOSS", fitted["BOSS"]), ("HIDDEN_BOSS", fitted["HIDDEN_BOSS"]),
                                     ("DIMENSIONAL_BOSS", fitted["DIMENSIONAL_BOSS"])):
                    for key in ("hpBp", "attackBp"):
                        roles[role][key] = max(1, min(100000, int(round(roles[role][key] * factor))))
            row[col] = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    out = io.StringIO()
    csv.writer(out, lineterminator="\r\n" if "\r\n" in raw else "\n").writerows(rows)
    path.write_text(out.getvalue(), encoding="utf-8-sig" if bom else "utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seeds", type=int, default=12)
    p.add_argument("--normal-target", type=float, default=2.6)
    p.add_argument("--boss-target", type=float, default=0.40)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--apply", action="store_true", help="multiply the fitted factors into the role table")
    args = p.parse_args(argv)
    host = ProbeHost(ROOT)
    jobs = [{"dungeon": d, "seeds": args.seeds, "normal": args.normal_target, "boss": args.boss_target}
            for d in sorted(host.dungeon_rows, key=lambda d: host.dungeon_rows[d]["recommended_power"])]
    with ProcessPoolExecutor(args.workers) as ex:
        fits = list(ex.map(fit, jobs))
    args.out.write_text(json.dumps(fits, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in fits:
        print(f"{f['dungeon']:<20} normal x{f['NORMAL']:.3f} boss x{f['BOSS']:.3f} "
              f"hidden x{f['HIDDEN_BOSS']:.3f} dimensional x{f['DIMENSIONAL_BOSS']:.3f}")
    if args.apply:
        apply(fits)
        print("applied to DUNGEON_ROLE_STAT_BP_JSON")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
