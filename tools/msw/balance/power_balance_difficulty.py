"""Isolate shared-skill PvE effects from concurrent monster/economy edits.

Three conditions use the same frozen authored dungeon encounters and seeds:
original party/original monsters, original party/rebalanced monster skills,
and rebalanced party/rebalanced monster skills. No symmetric PvP gate is used.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import copy
import hashlib
import json
import statistics as st
from pathlib import Path

from .dungeon_combat_bench import DungeonBenchHost
from .power_balance import save
from .power_balance_design import BalanceDesign
from .power_balance_measure import PROTOCOL, bootstrap_ci, stripped_build
from .power_balance_report import dump_csv
from .power_calibration_host import CalibrationHost, _HOOKS
from .power_host import PowerHost
from .power_sampling import Designer

SEEDS = tuple(range(971001, 971025))
DIFFICULTY_HOSTS = None
SQUADS = None


class DifficultyHost(DungeonBenchHost):
    def __init__(self, source, row_overrides=None):
        self.row_overrides = copy.deepcopy(row_overrides or {})
        PowerHost.__init__(self, Path(source), verify_each_snapshot=False, gates={})
        self.lua.execute(_HOOKS)

    def rows(self, name):
        original = PowerHost.rows(self, name)
        return copy.deepcopy(self.row_overrides.get(name, original))

    freeze = CalibrationHost.freeze


def full_overrides(host, work, identifiers=None):
    design = BalanceDesign(host)
    candidates = {}
    fits = {}
    targets = design.targets
    if identifiers is not None:
        requested = set(identifiers)
        if not requested or not requested.issubset({t["id"] for t in targets}):
            raise ValueError("Unknown or empty partial difficulty target scope")
        targets = [t for t in targets if t["id"] in requested]
    for target in targets:
        path = work / "fit-results" / (target["id"] + ".json")
        if not path.exists(): raise ValueError("Missing fitted effect: " + target["id"])
        fit = json.loads(path.read_text(encoding="utf-8"))
        if fit.get("protocol") != PROTOCOL: raise ValueError("Stale fit: " + target["id"])
        fits[target["id"]] = fit
    for name, key in (("EquipmentCatalogData", "templateId"), ("MonsterSkillData", "skillId"), ("UniqueSkillEvolutionData", "stageSkillId")):
        candidates[name] = [fits[r[key]]["row"] if r[key] in fits else r for r in host.rows(name)]
    return candidates


def plateau_builds(host, budget, gear_level):
    designer = Designer(host, {"design_seed": 20260927})
    equipment = host.rows("EquipmentCatalogData")
    result = []
    for index, style in enumerate(("physical", "physical", "magic")):
        build = stripped_build(style, budget)
        build["equipment"]["weapon"] = designer.weapon_map[(style, gear_level)]
        for slot in ("ARMOR", "ACCESSORY"):
            pool = [r for r in equipment if r["slot"] == slot and r["enabled"] == "true" and int(r["level"]) <= gear_level]
            chosen = max(pool, key=lambda r: (int(r["level"]), int(r["powerScore"]), r["templateId"]))
            build["equipment"][slot.lower()] = chosen["templateId"]
        family = ("flurry", "bulwark", "resonance")[index]
        unique = f"unique_v2_{family}_s{min(5, (gear_level + 1) // 2)}"
        build["character"].update(uniqueSkillId=unique, equippedUniqueSkillId=unique, uniqueSkillLevel=5)
        build = designer.place(build, "skill_monster_mon_orange_mushroom")
        if build is None: raise ValueError("Illegal baseline plateau")
        result.append(build)
    return result


def initialize(source, work, identifiers=None):
    global DIFFICULTY_HOSTS, SQUADS
    original = DifficultyHost(source)
    overrides = full_overrides(original, Path(work), identifiers)
    monster_only = DifficultyHost(source, {"MonsterSkillData": overrides["MonsterSkillData"]})
    combined = DifficultyHost(source, overrides)
    DIFFICULTY_HOSTS = {"baseline": original, "monster_only": monster_only, "combined": combined}
    SQUADS = {}
    for budget, level in ((4, 1), (12, 3), (28, 6), (56, 10)):
        builds = plateau_builds(original, budget, level)
        old, new = [], []
        for index, build in enumerate(builds):
            for host, snapshots in ((original, old), (combined, new)):
                snapshot = host.freeze(build, suppress_fallback=False)
                snapshot["characterId"] = f"difficulty-member-{index + 1}"
                snapshots.append(snapshot)
        SQUADS[f"stats-{budget}-gear-{level}"] = {"baseline": old, "monster_only": old, "combined": new,
                                                     "builds": builds}


def run_job(job):
    dungeon, plateau, role = job
    original = DIFFICULTY_HOSTS["baseline"]
    records = []
    for seed in SEEDS:
        encounter = original.encounter(dungeon, role, seed)
        outcomes = {}
        for label, host in DIFFICULTY_HOSTS.items():
            result = host.battle(SQUADS[plateau][label], encounter, seed + 100000)
            members = result["members"].values()
            outcomes[label] = {"win": int(result["winner"] == "PARTY"), "ticks": result["endTick"],
                               "hp_fraction": sum(m["hp"] for m in members) / max(1, sum(m["maxHp"] for m in members))}
        records.append({"encounter_seed": seed, "combat_seed": seed + 100000, "encounter": encounter, "outcomes": outcomes})
    row = {**dungeon, "plateau": plateau, "role": role, "seeds": len(SEEDS), "battle_count": len(SEEDS) * 3}
    for label in DIFFICULTY_HOSTS:
        row[label + "_win_rate"] = st.mean(r["outcomes"][label]["win"] for r in records)
        row[label + "_hp_fraction"] = st.mean(r["outcomes"][label]["hp_fraction"] for r in records)
    for label in ("monster_only", "combined"):
        changes = [100 * (r["outcomes"][label]["win"] - r["outcomes"]["baseline"]["win"]) for r in records]
        row[label + "_win_change_pp"] = st.mean(changes)
        ci = bootstrap_ci(changes)
        row[label + "_win_change_ci95_low"], row[label + "_win_change_ci95_high"] = ci
    row["saturated_baseline"] = row["baseline_win_rate"] in (0., 1.)
    return {"summary": row, "records": records, "party_builds": SQUADS[plateau]["builds"]}


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--ids", nargs="+", help="Explicitly test only these candidate effects; other effects stay at baseline")
    parser.add_argument("--grade-orders", nargs="+", type=int, help="Explicitly limit authored dungeon grades")
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[3]
    if args.work.resolve().is_relative_to(project):
        raise SystemExit("Difficulty work must be outside the project")
    if args.workers < 1:
        raise SystemExit("Workers must be positive")
    source = DifficultyHost(args.source)
    selected = source.dungeons()
    if args.grade_orders is not None:
        grades = set(args.grade_orders)
        if not grades.issubset({d["grade_order"] for d in selected}):
            raise SystemExit("Unknown dungeon grade scope")
        selected = [d for d in selected if d["grade_order"] in grades]
    selected_ids = set(args.ids) if args.ids is not None else None
    full_overrides(source, args.work, selected_ids)
    scope = {"ids": sorted(selected_ids) if selected_ids is not None else None,
             "dungeons": [d["dungeon_id"] for d in selected]}
    name = "difficulty"
    if selected_ids is not None or args.grade_orders is not None:
        name += "-partial-" + hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()[:12]
    destination = args.work / name
    destination.mkdir(parents=True, exist_ok=True)
    inputs = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((args.work / "fit-results").glob("*.json"))
              if selected_ids is None or p.stem in selected_ids}
    if selected_ids is None and len(inputs) != 228: raise SystemExit("All 228 selected candidates are required without --ids")
    if selected_ids is not None and len(inputs) != len(selected_ids): raise SystemExit("Incomplete explicitly selected candidates")
    identity = {"source": str(args.source.resolve()), "fits": inputs, "seeds": list(SEEDS), "protocol": PROTOCOL,
                "scope": scope, "all_effects_included": selected_ids is None,
                "pvp_symmetry_gates": False, "tools": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                   (Path(__file__), Path(__file__).with_name("dungeon_combat_bench.py"), Path(__file__).with_name("power_host.py"))}}
    manifest = destination / "manifest.json"
    if manifest.exists() and json.loads(manifest.read_text(encoding="utf-8")) != identity:
        raise SystemExit("Difficulty inputs changed; preserve this run and choose a new work directory")
    save(manifest, identity)
    jobs = []
    for dungeon in selected:
        for plateau in ("stats-4-gear-1", "stats-12-gear-3", "stats-28-gear-6", "stats-56-gear-10"):
            for role in ("NORMAL", "ELITE", "BOSS"):
                filename = f"{dungeon['dungeon_id']}--{plateau}--{role}.json"
                if not args.resume or not (destination / filename).exists(): jobs.append(((dungeon, plateau, role), filename))
    with cf.ProcessPoolExecutor(max_workers=args.workers, initializer=initialize,
            initargs=(str(args.source), str(args.work), sorted(selected_ids) if selected_ids is not None else None)) as pool:
        futures = {pool.submit(run_job, job): name for job, name in jobs}
        for count, future in enumerate(cf.as_completed(futures), 1):
            result = future.result()
            save(destination / futures[future], result)
            print(json.dumps({"completed": count, "total": len(futures), **result["summary"]}, ensure_ascii=False), flush=True)
    rows = [json.loads(path.read_text(encoding="utf-8"))["summary"] for path in sorted(destination.glob("*--*.json"))]
    dump_csv(destination / "difficulty.csv", rows)
    source.verify()
    save(destination / "verification.json", {"rows": len(rows), "battles": sum(r["battle_count"] for r in rows),
         "scope": scope, "all_effects_included": selected_ids is None,
         "maker_verified": False, "pvp_symmetry_gates": False, "changed_domain": "shared skill and selected equipment/unique effects only",
         "limitations": ["동시에 진행 중인 다른 작업의 몬스터 HP/공격력·경제·자동탐험 변경은 포함하지 않음",
             "실제 Maker가 아니라 동결 정본을 읽는 mLua 호스트", "보스 run-environment 강화 미적용",
             "연속 탐험의 회복·보급·기믹·탈출 정책이 아니라 독립 전투 난이도 비교"]})


if __name__ == "__main__":
    main()
