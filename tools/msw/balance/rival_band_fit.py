"""Measure dungeon rival bands against the recommended-power squad. Run with --help.

Rivals are built exactly like a dungeon match without public snapshots:
RivalSquadGenerationLogic.BuildSquad(reference = the player's squad, recommended x band%),
then ManualExplorationEncounterDomainLogic.BuildRivalCombatEncounter and the production battle.
Reports the rival's win rate against the player squad at each tested percent, and the rival
squad's own consecutive NORMAL progress (same metric as the player squad).
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .monster_calibration import FULL_HP_BP, battle, party_for
from .monster_pace_fit import progress
from .stat_power_probe import ROOT, ProbeHost

_H = {}


def measure(job):
    if "h" not in _H:
        _H["h"] = ProbeHost(ROOT)
    host = _H["h"]
    did, percent = job["dungeon"], job["percent"]
    d = host.dungeon_rows[did]
    state, _ = party_for(host, did.split("_")[1], d["recommended_power"])
    squad = host.build_squad(state)
    target = round(d["recommended_power"] * percent / 100)
    wins, rival_progress, powers = [], [], []
    for seed in range(1, job["seeds"] + 1):
        rival = host.plain(host.call("RivalSquadGenerationLogic", "BuildSquad", squad, target,
                                     seed * 7919, f"probe:{did}:{seed}"))
        if not rival.get("combatants"):
            continue
        powers.append(rival["power"])
        enc = host.plain(host.call("ManualExplorationEncounterDomainLogic", "BuildRivalCombatEncounter",
                                   rival["combatants"]))
        r = battle(host, [dict(m, currentHpBp=FULL_HP_BP) for m in squad], enc, 104729 * seed + 5)
        wins.append(0 if r["winner"] == "PARTY" else 1)
        if job.get("pve") and seed <= job["pve"]:
            members = [dict(c, characterId=c.get("characterId") or f"rival-{i}") for i, c in enumerate(rival["combatants"])]
            rival_progress.append(progress(host, members, did, 1.0, [seed]))
    return {"dungeon": did, "percent": percent, "rival_win": st.mean(wins) if wins else None,
            "n": len(wins), "rival_power": st.mean(powers) if powers else None,
            "rival_normal_progress": st.mean(rival_progress) if rival_progress else None}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--percents", type=int, nargs="+", default=[85, 100, 115])
    p.add_argument("--seeds", type=int, default=12)
    p.add_argument("--pve", type=int, default=0, help="also run rival NORMAL chains for the first N seeds")
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args(argv)
    host = ProbeHost(ROOT)
    jobs = [{"dungeon": d, "percent": pc, "seeds": args.seeds, "pve": args.pve}
            for d in sorted(host.dungeon_rows, key=lambda d: host.dungeon_rows[d]["recommended_power"])
            for pc in args.percents]
    with ProcessPoolExecutor(args.workers) as ex:
        rows = list(ex.map(measure, jobs))
    args.out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for pc in args.percents:
        sel = [r for r in rows if r["percent"] == pc and r["rival_win"] is not None]
        pv = [r["rival_normal_progress"] for r in sel if r["rival_normal_progress"] is not None]
        print(f"{pc}%: rival win mean {st.mean(r['rival_win'] for r in sel):.2f} "
              f"(min {min(r['rival_win'] for r in sel):.2f}, max {max(r['rival_win'] for r in sel):.2f})"
              + (f" rival normal progress {st.mean(pv):.2f}" if pv else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
