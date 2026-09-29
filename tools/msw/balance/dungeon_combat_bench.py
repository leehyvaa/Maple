"""PvE win-rate bench: authored squads versus authored dungeon encounters.

Every combat number comes from the production mLua (character snapshot, encounter
builder, headless tick loop). The host only chooses *which* legal growth state to
build and which encounter roles to sample. It answers the question the expected-
value model cannot: "at this party power, how often does the party actually win in
dungeon X?" — the power->clear-rate curve.

Host limitations (reported in the output, never hidden):
- Boss tier empowerment that needs a live run environment is not applied.
- Chained fights carry HP only; ambush, theme actions and WAIT recovery are absent.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import statistics
from pathlib import Path
from typing import Any

from .power_host import PowerHost

STAT_KEYS = ("str", "agi", "int", "vit", "sense", "luck")
ROLES = ("NORMAL", "ELITE", "BOSS")
FULL_HP_BP = 10000


class DungeonBenchHost(PowerHost):
    """PowerHost without the PvP capability widening: monsters stay authored."""

    def __init__(self, root: Path, *, cell_overrides: dict[str, dict[str, dict[str, str]]] | None = None):
        # {dataset: {primary key value: {column: value}}} — in-memory candidate only, never written.
        self.cell_overrides = cell_overrides or {}
        super().__init__(root, verify_each_snapshot=False, gates={})

    def rows(self, name):
        rows = super().rows(name)
        patch = self.cell_overrides.get(name)
        if not patch:
            return rows
        key = next(iter(rows[0])) if rows else ""
        unknown = set(patch) - {row[key] for row in rows}
        if unknown:
            raise ValueError(f"{name} override keys not found: {sorted(unknown)}")
        return [dict(row, **patch.get(row[key], {})) for row in rows]

    def dungeons(self) -> list[dict[str, Any]]:
        rows = [r for r in self.rows("DungeonCatalogData") if r.get("enabled", "true") == "true"]
        return [{"dungeon_id": r["dungeonId"], "grade": r["grade"], "grade_order": int(r["gradeOrder"]),
                 "theme": r["themeId"], "recommended_power": int(r["recommendedPower"])} for r in rows]

    def encounter(self, dungeon: dict[str, Any], role: str, seed: int) -> dict[str, Any]:
        result = self.call("DungeonCombatCatalogLogic", "BuildDungeonCombatEncounter",
                           dungeon["dungeon_id"], role, seed, dungeon["grade_order"], dungeon["theme"], "", False)
        encounter = self.plain(result)
        if not encounter.get("monsters"):
            raise RuntimeError(f"Empty encounter {dungeon['dungeon_id']}/{role}")
        return encounter

    def member(self, build: dict[str, Any], character_id: str) -> dict[str, Any]:
        snapshot = self.snapshot(build)
        snapshot["characterId"] = character_id
        return snapshot

    def battle(self, squad: list[dict[str, Any]], encounter: dict[str, Any], seed: int) -> dict[str, Any]:
        g = self.lua.globals()
        g.benchSquad = self.table(squad)
        g.benchEncounter = self.table(encounter)
        g.benchSeed = seed
        result = self.lua.execute('''
            local state = _HeadlessCombatLogic:InitializeBattleState(benchSquad, benchEncounter, benchSeed)
            assert(state ~= nil and not state.invalid, "invalid bench state")
            local outcome = _HeadlessCombatLogic:RunBattleTickLoop(state)
            local result = {winner=outcome.winner, endTick=outcome.endTick, members={}}
            for _,unit in ipairs(state.units) do
                if unit.team == "PARTY" then
                    result.members[unit.characterId or unit.id] = {hp=math.max(0, unit.hp), maxHp=unit.maxHp}
                end
            end
            return result
        ''')
        if self.errors:
            raise RuntimeError("Authored battle error: " + " | ".join(self.errors[-8:]))
        return self.plain(result)


def _catalog_rows(host: DungeonBenchHost, name: str) -> list[dict[str, str]]:
    return host.rows(name)


def plateau_squad_builds(host: DungeonBenchHost, initial: dict[str, Any], *, level: int, promotion: int,
                         ability: dict[str, int] | int, gear_level: int, skill_grades: list[str],
                         weapon_source: str = "drop") -> list[tuple[str, dict[str, Any]]]:
    """Grow the reference starter roster to one legal growth state.

    Stats scale the template distribution up to ``ability`` (the potential-capped
    stat sum). Gear uses the best catalog item of ``gear_level`` in each slot;
    drop weapons are the maple items actually in the drop table.
    """
    chars = initial["characters"]["characters"]
    items = initial["inventory"]["items"]
    equipped = initial["inventory"]["equippedByCharacter"]
    equipment = [r for r in _catalog_rows(host, "EquipmentCatalogData") if r["enabled"] == "true"]
    skills = [r for r in _catalog_rows(host, "MonsterSkillData") if r.get("acquisitionEnabled") == "true"]
    builds = []
    for char in chars:
        cid = char["characterId"]
        base = char["stats"]
        base_sum = sum(int(base[k]) for k in STAT_KEYS)
        target = ability[cid] if isinstance(ability, dict) else int(ability)
        stats = {k: int(base[k]) * target // base_sum for k in STAT_KEYS}
        order = sorted(STAT_KEYS, key=lambda k: -int(base[k]))
        index = 0
        while sum(stats.values()) < target:
            stats[order[index % len(order)]] += 1
            index += 1
        starter_weapon = items[equipped[cid]["weapon"]]
        magic = char.get("attackType") == "MAGICAL"
        gear = {}
        for slot in ("weapon", "armor", "accessory"):
            pool = [r for r in equipment if r["slot"] == slot.upper() and int(r["level"]) <= gear_level]
            if slot == "weapon":
                want = "magic" if magic else "physical"
                pool = [r for r in pool if r["damageType"] == want
                        and (r["dropEnabled"] == "true") == (weapon_source == "drop")]
            if not pool:
                gear[slot] = items[equipped[cid][slot]]["templateId"]
                continue
            best = max(pool, key=lambda r: (int(r["level"]), int(r["powerScore"])))
            gear[slot] = best["templateId"] if gear_level > 1 else items[equipped[cid][slot]]["templateId"]
        if gear_level <= 1:
            gear["weapon"] = starter_weapon["templateId"]
        slots = {f"slot{i}": "" for i in range(1, 6)}
        used = set()
        for i, grade in enumerate(skill_grades, start=1):
            pick = next((r["skillId"] for r in skills if r["grade"] == grade and r["kind"] == "ACTIVE"
                         and r["skillId"] not in used), "")
            used.add(pick)
            slots[f"slot{i}"] = pick
        character = {k: v for k, v in char.items()}
        character.update({"level": level, "promotion": promotion, "stats": stats,
                          "uniqueSkillLevel": min(5, promotion + 1), "skillSlots": slots,
                          "potential": max(int(char.get("potential", 0)), target)})
        builds.append((cid, {"character": character, "equipment": gear}))
    return builds


def run_bench(host: DungeonBenchHost, squad: list[dict[str, Any]], dungeons: list[dict[str, Any]], *,
              seeds: int, chain: int) -> list[dict[str, Any]]:
    """Per dungeon: isolated full-HP win rate per role, and a NORMAL chain with HP carried."""
    rows = []
    for dungeon in dungeons:
        row: dict[str, Any] = {**dungeon}
        for role in ROLES:
            wins, ticks, hp_left = 0, [], []
            for seed in range(1, seeds + 1):
                encounter = host.encounter(dungeon, role, 7919 * seed + 13)
                result = host.battle([dict(m, currentHpBp=FULL_HP_BP) for m in squad], encounter, 104729 * seed + 7)
                won = result["winner"] == "PARTY"
                wins += won
                ticks.append(result["endTick"])
                members = result["members"].values()
                hp_left.append(sum(m["hp"] for m in members) / max(1, sum(m["maxHp"] for m in members)))
            row[f"{role.lower()}_win"] = wins / seeds
            row[f"{role.lower()}_hp_left"] = round(statistics.mean(hp_left), 3)
            row[f"{role.lower()}_ticks"] = round(statistics.mean(ticks), 1)
        # Consecutive NORMAL fights: no recovery between battles, as in a supply-bound run.
        survived = []
        for seed in range(1, seeds + 1):
            hp = {m["characterId"]: FULL_HP_BP for m in squad}
            cleared = 0
            for step in range(chain):
                alive = [dict(m, currentHpBp=hp[m["characterId"]]) for m in squad if hp[m["characterId"]] > 0]
                if not alive:
                    break
                encounter = host.encounter(dungeon, "NORMAL", 7919 * seed + 131 * step + 17)
                result = host.battle(alive, encounter, 104729 * seed + 31 * step + 11)
                for cid, state in result["members"].items():
                    hp[cid] = int(FULL_HP_BP * state["hp"] / max(1, state["maxHp"]))
                if result["winner"] != "PARTY":
                    break
                cleared += 1
            survived.append(cleared)
        row["chain_mean_cleared"] = round(statistics.mean(survived), 2)
        row["chain_full_clear"] = sum(c >= chain for c in survived) / seeds
        rows.append(row)
    return rows


RIVAL_BANDS = (("LOW", 4), ("SIMILAR", 2), ("HIGH", 2))


def run_rival_bench(host: DungeonBenchHost, squad: list[dict[str, Any]], power: int, ratios: list[float], *,
                    seeds: int, profile: str = "default") -> list[dict[str, Any]]:
    """Full-HP win rate against authored generated rivals of each power band.

    Dungeon rivals are anchored to the dungeon's recommended power, so a party at
    ``ratio`` x recommended meets rivals built from anchor = power / ratio.
    ``profile="reference"`` builds them from this squad as the matched user growth
    profile (skills and equipment bonuses copied), as live matching does when public
    snapshots exist; ``default`` uses the stat-only NPC template.
    """
    template = None
    if profile == "reference":
        template = host.plain(host.call("AsyncSnapshotLogic", "BuildNpcReferenceTemplate",
                                        [{"combatants": squad}], [], 1))
    rows = []
    for ratio in ratios:
        anchor = max(1, round(power / ratio))
        for band, options in RIVAL_BANDS:
            for ordinal in range(1, options + 1):
                wins, rival_power = 0, 0
                for seed in range(1, seeds + 1):
                    rival = host.plain(host.call("AsyncSnapshotLogic", "BuildGeneratedBandSnapshot",
                                                 template, anchor, band, ordinal, seed))
                    rival_power = int(rival.get("power", 0) or sum(int(c.get("power", 0) or 0)
                                                                   for c in rival.get("combatants", [])))
                    encounter = host.plain(host.call("ManualExplorationEncounterDomainLogic",
                                                     "BuildRivalCombatEncounter", rival["combatants"]))
                    result = host.battle([dict(m, currentHpBp=FULL_HP_BP) for m in squad], encounter,
                                         104729 * seed + 97 * ordinal + 5)
                    wins += result["winner"] == "PARTY"
                rows.append({"profile": profile, "power_ratio": ratio, "party_power": power,
                             "anchor_power": anchor, "band": band,
                             "option": ordinal, "rival_power": rival_power,
                             "rival_to_party": round(rival_power / max(1, power), 3), "win": wins / seeds})
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[3]))
    parser.add_argument("--reference-account", required=True, help="cohort account.json with initial_state")
    parser.add_argument("--states", required=True, help="JSON list of growth states")
    parser.add_argument("--dungeons", default="", help="comma-separated dungeon ids (default: all)")
    parser.add_argument("--seeds", type=int, default=24)
    parser.add_argument("--chain", type=int, default=4)
    parser.add_argument("--overrides", default="", help="JSON {dataset: {key: {column: value}}} candidate cells")
    parser.add_argument("--rival-ratios", default="",
                        help="comma-separated party/recommended ratios; measures generated rival bands instead")
    parser.add_argument("--rival-profile", choices=("default", "reference"), default="default")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    overrides = json.loads(Path(args.overrides).read_text(encoding="utf-8")) if args.overrides else None
    host = DungeonBenchHost(Path(args.root), cell_overrides=overrides)
    initial = json.loads(Path(args.reference_account).read_text(encoding="utf-8"))["initial_state"]
    states = json.loads(Path(args.states).read_text(encoding="utf-8"))
    if args.rival_ratios:
        ratios = [float(v) for v in args.rival_ratios.split(",") if v]
        rival_rows = []
        for state in states:
            builds = plateau_squad_builds(host, initial, **state["build"])
            squad = [host.member(build, cid) for cid, build in builds]
            power = sum(int(m.get("power", 0) or 0) for m in squad)
            for row in run_rival_bench(host, squad, power, ratios, seeds=args.seeds, profile=args.rival_profile):
                row["state"] = state["id"]
                rival_rows.append(row)
                print(f"{state['id']:<18} ratio={row['power_ratio']:.2f} {row['band']:<7}#{row['option']} "
                      f"rival/party={row['rival_to_party']:.2f} win={row['win']:.2f}", flush=True)
        host.verify()
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "rival_bench.json").write_text(json.dumps(rival_rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return 0
    wanted = {d for d in args.dungeons.split(",") if d}
    dungeons = [d for d in host.dungeons() if not wanted or d["dungeon_id"] in wanted]
    report = {"schema_version": 1, "overrides": overrides or {}, "limitations": [
        "Boss run-environment tier empowerment is not applied.",
        "Chains carry HP only; no WAIT/REST recovery, ambush or theme actions."], "states": []}
    table = io.StringIO()
    writer = None
    for state in states:
        builds = plateau_squad_builds(host, initial, **state["build"])
        squad = [host.member(build, cid) for cid, build in builds]
        power = sum(int(m.get("power", 0) or 0) for m in squad)
        rows = run_bench(host, squad, dungeons, seeds=args.seeds, chain=args.chain)
        for row in rows:
            row["state"] = state["id"]
            row["party_power"] = power
            row["power_ratio"] = round(power / row["recommended_power"], 3)
            if writer is None:
                writer = csv.DictWriter(table, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
        report["states"].append({"id": state["id"], "build": state["build"], "party_power": power,
                                 "member_power": [m.get("power") for m in squad], "rows": rows})
        print(state["id"], "power", power, flush=True)
        for row in rows:
            print(f"  {row['dungeon_id']:<20} rec={row['recommended_power']:>5} ratio={row['power_ratio']:.2f} "
                  f"N={row['normal_win']:.2f} E={row['elite_win']:.2f} B={row['boss_win']:.2f} "
                  f"chain={row['chain_mean_cleared']:.2f}/{args.chain}", flush=True)
    host.verify()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "bench.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "bench.csv").write_text(table.getvalue(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
