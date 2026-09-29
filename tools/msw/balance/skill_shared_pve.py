"""Targeted shared-skill PvE comparison using authored monster definitions.

The selected creatures form controlled three-monster packs, not sampled dungeon
populations. Both arms share the SAME unchanged player snapshots, geometry, RNG
and monster stats. Only validated monster-book parameters differ. This measures
the enemy-side consequence of a player skill change, not full expedition yield,
spawn frequency, supply attrition, hidden-boss empowerment or player adoption.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
import statistics as st
from pathlib import Path

from .dungeon_combat_bench import DungeonBenchHost
from .power_balance_measure import bootstrap_ci, digest
from .power_balance_report import dump_csv
from .power_simulator import base_build
from .power_unique_stage_compare import save

STATES = ((10, 1), (20, 4), (35, 7), (50, 10))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--candidate-work", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ids", nargs="+", required=True)
    parser.add_argument("--seeds", type=int, default=24)
    parser.add_argument("--seed-salt", type=int, default=202609273802)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    source = args.candidate_work / "input"
    if args.out.resolve().is_relative_to(root) or not 20 <= args.seeds <= 96:
        raise SystemExit("An external output directory and 20-96 seeds are required")
    if len(set(args.ids)) != len(args.ids):
        raise SystemExit("Duplicate target IDs")
    manifest = json.loads((args.candidate_work / "round-manifest.json").read_text(encoding="utf-8"))
    excluded = set(s for group in manifest["seeds"].values() for s in group)
    candidates = random.Random(args.seed_salt).sample(range(10_000_000, 2_100_000_000), 1000)
    seeds = [s for s in candidates if s not in excluded][:args.seeds]
    overrides, evidence = {}, {}
    for identifier in args.ids:
        path = args.candidate_work / "validation-results" / (identifier + ".json")
        record = json.loads(path.read_text(encoding="utf-8"))
        if record["round_identity"] != manifest["identity"] or record["stage"] != "INDEPENDENT_HOST_VALIDATION":
            raise ValueError("Stale/unvalidated skill candidate: " + identifier)
        if record["target"]["kind"] != "slot":
            raise ValueError("Only shared monster-book skills are supported")
        overrides[identifier] = {"parametersJson": record["row"]["parametersJson"]}
        evidence[identifier] = hashlib.sha256(path.read_bytes()).hexdigest()
    protocol = {"scope": "TARGETED_PVE_PACKS_NOT_FULL_EXPEDITIONS", "candidate_identity": manifest["identity"],
                "validation_hashes": evidence, "seeds": seeds, "states": STATES,
                "pack_size": 3, "player_changed_skills_equipped": False,
                "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    identity = digest(protocol)
    report = args.out / "manifest.json"
    if report.exists() and json.loads(report.read_text(encoding="utf-8"))["identity"] != identity:
        raise ValueError("PvE inputs changed; preserve the existing run")
    save(report, {"identity": identity, **protocol})
    before = DungeonBenchHost(source)
    after = DungeonBenchHost(source, cell_overrides={"MonsterSkillData": overrides})
    rows = before.rows("EquipmentCatalogData")
    dungeons = before.dungeons()
    themes = sorted({r["theme"] for r in dungeons})
    squads = {}
    for stat, gear_level in STATES:
        squad = []
        for index, style in enumerate(("physical", "magic", "physical")):
            build = base_build(style, stat)
            for slot in ("weapon", "armor"):
                pool = [r for r in rows if r["slot"] == slot.upper() and int(r["level"]) == gear_level]
                if slot == "weapon":
                    pool = [r for r in pool if r["dropEnabled"] == "true" and r["damageType"] == style]
                build["equipment"][slot] = sorted(pool, key=lambda r: r["templateId"])[0]["templateId"]
            # Unchanged COMMON skill; no revised skill can leak into the player arm.
            build["character"]["skillSlots"]["slot1"] = "skill_monster_mon_orange_mushroom"
            old = before.member(build, f"pve-member-{index}")
            new = after.member(build, f"pve-member-{index}")
            if old != new:
                raise ValueError("Changed parameters contaminated the player reference")
            squad.append(old)
        squads[stat] = squad
    results = []
    for identifier in args.ids:
        monster_id = identifier.removeprefix("skill_monster_")
        definition = before.call("DungeonCombatCatalogLogic", "MonsterDefinition", monster_id)
        if definition is None:
            raise ValueError("Missing authored monster: " + monster_id)
        for theme in themes:
            theme_rule = before.call("DungeonContentRepositoryLogic", "GetContentTheme", theme)
            monsters = []
            for index in range(1, 4):
                monster = before.plain(before.call("DungeonCombatCatalogLogic", "BuildDungeonMonsterFromDefinition",
                    definition, {"monsterId": monster_id, "monsterRole": definition.monsterKind},
                    index, definition.sourceGradeOrder, theme_rule.combatElement))
                monster["elementDefense"] = before.plain(before.call(
                    "DungeonCombatCatalogLogic", "BuildThemeElementDefense", theme, "NORMAL"))
                monsters.append(monster)
            encounter = {"kind": "NORMAL", "themeId": theme, "monsters": monsters}
            for stat, gear_level in STATES:
                path = args.out / "records" / f"{monster_id}-{theme}-{stat}.json"
                if path.exists():
                    record = json.loads(path.read_text(encoding="utf-8"))
                    if record["identity"] != identity:
                        raise ValueError("Mixed targeted PvE results")
                    results.append(record["summary"])
                    continue
                pairs = []
                for seed in seeds:
                    old = before.battle(copy.deepcopy(squads[stat]), copy.deepcopy(encounter), seed)
                    new = after.battle(copy.deepcopy(squads[stat]), copy.deepcopy(encounter), seed)
                    pairs.append({"seed": seed, "before": old, "after": new})
                old_scores = [100. if r["before"]["winner"] == "PARTY" else 0. for r in pairs]
                new_scores = [100. if r["after"]["winner"] == "PARTY" else 0. for r in pairs]
                delta = [b-a for a, b in zip(old_scores, new_scores)]
                interval = bootstrap_ci(delta, 300)
                summary = {"skill": identifier, "monster": monster_id, "theme": theme,
                    "reference_stat": stat, "gear_level": gear_level, "seed_count": len(seeds),
                    "before_win_percent": st.mean(old_scores), "after_win_percent": st.mean(new_scores),
                    "difference_pp": st.mean(delta), "difference_ci_low": interval[0], "difference_ci_high": interval[1],
                    "before_mean_ticks": st.mean(r["before"]["endTick"] for r in pairs),
                    "after_mean_ticks": st.mean(r["after"]["endTick"] for r in pairs),
                    "saturated": len(set(old_scores + new_scores)) == 1, "new_battles": 2*len(pairs)}
                before.verify(); after.verify()
                save(path, {"identity": identity, "summary": summary, "pairs": pairs})
                results.append(summary)
        print(json.dumps({"completed_skill": identifier, "completed_cells": len(results)}, ensure_ascii=False), flush=True)
    dump_csv(args.out / "comparison.csv", results)
    save(args.out / "verification.json", {"identity": identity, "expected_cells": len(args.ids)*len(themes)*len(STATES),
        "completed_cells": len(results), "actual_battles_in_records": sum(r["new_battles"] for r in results),
        "saturated_cells": sum(r["saturated"] for r in results), "errors": [], "maker_verified": False,
        "full_expedition_verified": False, "spawn_frequency_weighted": False, "player_reference_unchanged": True})


if __name__ == "__main__":
    main()
