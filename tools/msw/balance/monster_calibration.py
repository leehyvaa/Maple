"""Recommended-power ladder and monster calibration against the authored combat rules.

Every party snapshot, encounter and battle comes from production mLua through
DungeonBenchHost. The host chooses only legal growth states and candidate stat factors.

Ladder (design guideline, 2026-09-28):
- The entry state of a grade is a party that fully farmed the previous grade: the promotion
  that grade's bosses unlock, its retained absolute entry level, the previous grade's top drop level on every slot, and
  the modal level-up skill grade of that promotion with one slot one grade higher.
- That entry state's matching power is the grade's FOREST recommended power; the other four
  themes split the gap to the next grade's FOREST in fifths. TOP uses the end state (promotion 4,
  level 50, level 10 gear, ultimate + legendary skills) as its upper bound.

Targets:
- NORMAL: 3-monster encounters back to back without healing; mean cleared about 2.5
  (win 2 in a row nearly always, the 3rd about half the time).
- ELITE: two elites at full HP, party win rate about 0.6.
- BOSS: one squad retries with the boss HP carried; attempt power 100% / light injury /
  heavy injury. Killed by the 3rd attempt about 0.7, rarely by the 1st.
- HIDDEN / DIMENSIONAL: the same attempt profile needs 1.5x / 2x the recommended power.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
from pathlib import Path
from typing import Any

from .dungeon_combat_bench import DungeonBenchHost, FULL_HP_BP, STAT_KEYS

THEMES = ("FOREST", "SNOW", "LAVA", "UNDERWATER", "RUINS")
GRADES = ("LOW", "MID", "UP", "TOP")
GRADE_ORDER = {"LOW": 1, "MID": 2, "UP": 3, "TOP": 4}
GRADE_PREFIX = {"LOW": "DUN_LOW_", "MID": "DUN_MID_", "UP": "DUN_UP_", "TOP": "DUN_TOP_"}
# promotion, level, gear level on every slot, slot grades (slot1..n).
# LifecycleJobData: PROMOTE_0 (0->1) costs only gold and is instant, so it happens inside the LOW
# grade. PROMOTE_1/2/3 need the LOW/MID/UP boss essences, so MID/UP/TOP are entered right after
# promotion 2/3/4 at retained levels 20/30/40. Each grade is a list of segments (one promotion each): starting
# slots, the grade's modal level-up skills to grow toward, and the gear level reached by its end.
# Entry slots = the farming promotion's modal grade with one slot a grade higher (design guideline).
GRADE_SEGMENTS = {
    "LOW": [{"promotion": 0, "slots": [], "grow_slots": ["COMMON"], "gear_end": 2},
            {"promotion": 1, "slots": ["COMMON"], "grow_slots": ["RARE", "RARE"], "gear_end": 3}],
    "MID": [{"promotion": 2, "slots": ["EPIC", "RARE", "RARE"], "grow_slots": ["LEGENDARY", "EPIC", "EPIC"],
             "gear_end": 6}],
    "UP": [{"promotion": 3, "slots": ["LEGENDARY", "EPIC", "EPIC", "EPIC"], "grow_slots": ["LEGENDARY"] * 4,
            "gear_end": 8}],
    "TOP": [{"promotion": 4, "slots": ["LEGENDARY"] * 5,
             "grow_slots": ["ULTIMATE"] + ["LEGENDARY"] * 4, "gear_end": 10}],
}
ENTRY_GEAR = {"LOW": 1, "MID": 3, "UP": 6, "TOP": 8}
ENTRY = {grade: {"promotion": segs[0]["promotion"], "level": max(1, segs[0]["promotion"] * 10), "gear": ENTRY_GEAR[grade],
                 "slots": list(segs[0]["slots"])} for grade, segs in GRADE_SEGMENTS.items()}
ENTRY["END"] = {"promotion": 4, "level": 50, "gear": 10, "slots": ["ULTIMATE"] + ["LEGENDARY"] * 4}
GRADE_RANK = {"COMMON": 1, "RARE": 2, "EPIC": 3, "LEGENDARY": 4, "ULTIMATE": 5}
INJURY_SEQUENCE = ("NONE", "LIGHT", "HEAVY")


class CalibrationHost(DungeonBenchHost):
    def __init__(self, root: Path, initial: dict[str, Any]):
        super().__init__(root)
        self.initial = initial
        self.equipment = [r for r in self.rows("EquipmentCatalogData") if r["enabled"] == "true"]
        self.skills = [r for r in self.rows("MonsterSkillData") if r.get("acquisitionEnabled") == "true"]
        self.slot_rules = sorted((r for r in self.rows("SkillSlotUnlockData") if r["enabled"] == "true"),
                                 key=lambda r: int(r["minPromotion"]))
        self.potential_gain = [(int(r["minPotential"]), int(r["maxPotentialExclusive"]),
                                (int(r.get("minGain") or r["gain"]) + int(r["gain"])) // 2)
                               for r in self.rows("PotentialGrowthData")]
        lifecycle = self.rows("CharacterLifecycleRuleData")[0]
        self.potential_cap = int(lifecycle["promotionPotentialCap"])
        self.dungeon_rows = {d["dungeon_id"]: d for d in self.dungeons()}
        self.level_caps = {int(r['promotion']): int(r['levelCap'])
                           for r in self.rows('PromotionProgressionData') if r['enabled'] == 'true'}

    # ---- growth state -------------------------------------------------------------------------
    def _gain(self, potential: int) -> int:
        return next((g for lo, hi, g in self.potential_gain if lo <= potential < hi), 0)

    def ability(self, char: dict[str, Any], promotion: int, level: int) -> tuple[int, int]:
        """Stat sum after the product's +2 per level (capped by potential) and promotion potential gains."""
        ability = int(char.get("ability") or sum(int(v) for v in char["stats"].values()))
        potential = int(char.get("potential", ability))
        previous_level = int(char.get('level', 1))
        initial_promotion = int(char.get('promotion', 0))
        entry_level = self.level_caps[promotion - 1] if promotion else 1
        if promotion < initial_promotion or not max(previous_level, entry_level) <= level <= self.level_caps[promotion]:
            raise ValueError(f'Unreachable continuous growth state: promotion={promotion}, level={level}')
        for stage in range(initial_promotion, promotion):
            cap = self.level_caps[stage]
            ability = min(potential, ability + 2 * (cap - previous_level))
            potential = min(self.potential_cap, potential + self._gain(potential))
            previous_level = cap
        return min(potential, ability + 2 * (level - previous_level)), potential

    def slot_permissions(self, promotion: int) -> list[dict[str, bool]]:
        result = []
        for index, row in enumerate(self.slot_rules, start=1):
            if promotion >= int(row["minPromotion"]):
                result.append({"active": row["activeAllowed"] == "true", "top": row["topAllowed"] == "true"})
        return result

    def pick_skills(self, promotion: int, grades: list[str], rng: random.Random) -> dict[str, str]:
        """Assign requested grades to legal slots; passive-only slots take the best passive not above the grade."""
        permissions = self.slot_permissions(promotion)
        slots = {f"slot{i}": "" for i in range(1, 6)}
        used: set[str] = set()
        ordered = sorted(grades, key=lambda g: -GRADE_RANK[g])
        active_slots = [i for i, p in enumerate(permissions, 1) if p["active"]]
        passive_slots = [i for i, p in enumerate(permissions, 1) if not p["active"]]
        # Ultimate needs the top slot (slot5); the remaining high grades fill active slots first.
        assignment: dict[int, str] = {}
        for grade in ordered:
            if grade == "ULTIMATE":
                top = next((i for i in active_slots if permissions[i - 1]["top"] and i not in assignment), None)
                if top is not None:
                    assignment[top] = grade
                    continue
                grade = "LEGENDARY"
            free_active = [i for i in active_slots if i not in assignment and not permissions[i - 1]["top"]] \
                or [i for i in active_slots if i not in assignment]
            free_passive = [i for i in passive_slots if i not in assignment]
            target = free_active[0] if free_active else (free_passive[0] if free_passive else None)
            if target is not None:
                assignment[target] = grade
        for index, grade in sorted(assignment.items()):
            kind = "ACTIVE" if permissions[index - 1]["active"] else "PASSIVE"
            pool = []
            for rank in range(GRADE_RANK[grade], 0, -1):
                pool = [r for r in self.skills if r["kind"] == kind and GRADE_RANK[r["grade"]] == rank
                        and r["skillId"] not in used]
                if pool:
                    break
            if pool:
                pick = rng.choice(sorted(pool, key=lambda r: r["skillId"]))["skillId"]
                used.add(pick)
                slots[f"slot{index}"] = pick
        return slots

    def gear_item(self, slot: str, level: int, magic: bool) -> str:
        pool = [r for r in self.equipment if r["slot"] == slot.upper() and int(r["level"]) <= level]
        if slot == "weapon":
            pool = [r for r in pool if r["damageType"] == ("magic" if magic else "physical")
                    and r["dropEnabled"] == "true"]
        best = max(int(r["level"]) for r in pool)
        return sorted((r for r in pool if int(r["level"]) == best), key=lambda r: r["templateId"])[0]["templateId"]

    def squad(self, state: dict[str, Any], *, seed: int = 1, injury: str = "NONE") -> list[dict[str, Any]]:
        rng = random.Random(seed * 7919 + state["promotion"] * 131 + state["level"])
        chars = self.initial["characters"]["characters"]
        members = []
        for char in chars:
            cid = char["characterId"]
            target, potential = self.ability(char, state["promotion"], state["level"])
            base = char["stats"]
            base_sum = sum(int(base[k]) for k in STAT_KEYS)
            stats = {k: int(base[k]) * target // base_sum for k in STAT_KEYS}
            order = sorted(STAT_KEYS, key=lambda k: -int(base[k]))
            index = 0
            while sum(stats.values()) < target:
                stats[order[index % len(order)]] += 1
                index += 1
            magic = char.get("attackType") == "MAGICAL"
            gear_levels = state.get("gear_by_char", {}).get(cid) or {s: state["gear"] for s in ("weapon", "armor", "accessory")}
            gear = {slot: self.gear_item(slot, gear_levels[slot], magic) for slot in ("weapon", "armor", "accessory")}
            character = dict(char)
            character.update({"level": state["level"], "promotion": state["promotion"], "stats": stats,
                              "ability": target, "potential": potential,
                              "uniqueSkillLevel": min(5, state["promotion"] + 1),
                              "skillSlots": self.pick_skills(state["promotion"], (state.get("slots_by_char") or {}).get(cid, state["slots"]), rng),
                              "skillSlotMetadata": None,
                              "injury": {"severity": injury, "healCompleteAtUtcMs": 0}})
            members.append(self.member({"character": character, "equipment": gear}, cid))
        return members

    def power(self, state: dict[str, Any], seeds: int = 4) -> float:
        # Skill picks are random within a grade; grade scores are fixed, so power is seed-independent.
        return float(sum(int(m.get("uninjuredPower", m.get("power", 0)) or 0) for m in self.squad(state, seed=1)))


def state_copy(state: dict[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(state))


# ---- battles -----------------------------------------------------------------------------------
BATTLE_LUA = r'''
    local state = _HeadlessCombatLogic:InitializeBattleState(calSquad, calEncounter, calSeed)
    assert(state ~= nil and not state.invalid, "invalid calibration state")
    if calBossHp ~= nil then
        for _, unit in ipairs(state.units) do
            if unit.team ~= "PARTY" and unit.boss == true then unit.hp = math.max(1, math.min(unit.maxHp, calBossHp)) end
        end
    end
    local outcome = _HeadlessCombatLogic:RunBattleTickLoop(state)
    local result = {winner=outcome.winner, endTick=outcome.endTick, members={}, monsters={}}
    for _, unit in ipairs(state.units) do
        if unit.team == "PARTY" then
            result.members[unit.characterId or unit.id] = {hp=math.max(0, unit.hp), maxHp=unit.maxHp}
        else
            local casts = 0
            for _, value in pairs(unit.cooldownUntil or {}) do
                if type(value) == "number" and value > 0 then casts = casts + 1 end
            end
            table.insert(result.monsters, {id=unit.monsterId or unit.id, hp=math.max(0, unit.hp), maxHp=unit.maxHp,
                boss=unit.boss == true, skills=#(unit.skills or {}), casts=casts, castKey=unit.monsterCastKey or "",
                hits=unit.monsterHitSerial or 0})
        end
    end
    return result
'''


def battle(host: CalibrationHost, squad: list[dict[str, Any]], encounter: dict[str, Any], seed: int,
           boss_hp: int | None = None) -> dict[str, Any]:
    g = host.lua.globals()
    g.calSquad = host.table(squad)
    g.calEncounter = host.table(encounter)
    g.calSeed = seed
    g.calBossHp = boss_hp
    result = host.plain(host.lua.execute(BATTLE_LUA))
    # Replay cue budget overflow only drops presentation cues; combat state is unaffected.
    host.errors[:] = [e for e in host.errors if "CUE_BUDGET_EXHAUSTED" not in e]
    if host.errors:
        raise RuntimeError("Authored battle error: " + " | ".join(host.errors[-8:]))
    return result


def scale_monsters(encounter: dict[str, Any], hp_factor, attack_factor=None, *,
                   species: dict[str, float] | None = None, roles: dict[str, float] | None = None) -> dict[str, Any]:
    """Candidate stat factor on the built encounter; equals scaling the authored base hp/attack
    because the builder, tiers and debuffs are all multiplicative (up to integer rounding).
    ``species`` multiplies per monsterId (already-fitted base factors); ``roles`` multiplies
    per selection role tag (ELITE entry debuff candidate)."""
    attack_factor = hp_factor if attack_factor is None else attack_factor
    for monster in encounter.get("monsters", []):
        extra = (species or {}).get(monster.get("monsterId", ""), 1.0)
        extra *= (roles or {}).get(monster.get("calRole", ""), 1.0)
        for key, factor in (("maxHp", hp_factor), ("hp", hp_factor), ("attack", attack_factor),
                            ("magic", attack_factor)):
            if monster.get(key) is not None:
                monster[key] = max(1, int(round(monster[key] * factor * extra)))
    return encounter


def build_encounter(host: CalibrationHost, dungeon_id: str, role: str, seed: int,
                    explicit: str = "") -> dict[str, Any]:
    d = host.dungeon_rows[dungeon_id]
    kind = role
    encounter = host.plain(host.call("DungeonCombatCatalogLogic", "BuildDungeonCombatEncounter",
                                     dungeon_id, kind, seed, d["grade_order"], d["theme"], explicit, False))
    encounter = host.plain(host.call("DungeonExplorationRulesLogic", "ApplyRunBossTierForGrade",
                                     encounter, {}, kind, d["grade_order"]))
    # BossSkillLoadoutPolicyLogic.ApplyToEncounter keyed by the run's catalog dungeon. The host has no
    # DungeonCatalogLogic.GetDungeon, so the same two policy calls are made with the known dungeon.
    policy = "BossSkillLoadoutPolicyLogic"
    for monster in encounter.get("monsters", []):
        if monster.get("boss") is not True:
            continue
        if kind in ("HIDDEN_BOSS", "DIMENSIONAL_BOSS"):
            ids = [e["skillId"] for e in (host.plain(host.call(policy, "ResolveTierSkills", monster["monsterId"],
                                                               d["grade_order"])) or [])]
            if ids:
                monster["bossSkillIds"] = ids
        elif kind == "BOSS":
            excluded = {"skill_monster_" + r["monsterId"]: True for r in host.rows("DungeonMonsterPoolData")
                        if r["dungeonId"] == dungeon_id and r["monsterRole"] == "BOSS"}
            extra = host.call(policy, "ResolveExtraSkillId", dungeon_id, d["grade_order"], seed, excluded)
            if extra:
                monster["bossExtraSkillId"] = str(extra)
    if not encounter.get("monsters"):
        raise RuntimeError(f"Empty encounter {dungeon_id}/{role}")
    return encounter


def tier_boss_id(host: CalibrationHost, dungeon_id: str, role: str) -> str:
    table = "DungeonHiddenBossPoolData" if role == "HIDDEN_BOSS" else "DungeonDimensionalBossPoolData"
    rows = [r for r in host.rows(table) if r["dungeonId"] == dungeon_id]
    return max(rows, key=lambda r: int(r.get("weight", 1) or 1))["monsterId"] if rows else ""


def cached_encounter(host, dungeon_id, role, seed, explicit=""):
    cache = host.__dict__.setdefault("_encounter_cache", {})
    key = (dungeon_id, role, seed, explicit)
    if key not in cache:
        encounter = build_encounter(host, dungeon_id, role, seed, explicit)
        for monster in encounter["monsters"]:
            monster["calRole"] = role
        cache[key] = json.dumps(encounter)
    return json.loads(cache[key])


def normal_chain(host, squad, dungeon_id, seeds, sc, chain=4):
    cleared_runs, casts = [], 0
    for seed in range(1, seeds + 1):
        hp = {m["characterId"]: FULL_HP_BP for m in squad}
        cleared = 0
        for step in range(chain):
            alive = [dict(m, currentHpBp=hp[m["characterId"]]) for m in squad if hp[m["characterId"]] > 0]
            if not alive:
                break
            enc = scale_monsters(cached_encounter(host, dungeon_id, "NORMAL", 7919 * seed + 131 * step + 17), **sc)
            result = battle(host, alive, enc, 104729 * seed + 31 * step + 11)
            casts += sum(m["casts"] for m in result["monsters"])
            for cid, s in result["members"].items():
                hp[cid] = int(FULL_HP_BP * s["hp"] / max(1, s["maxHp"]))
            if result["winner"] != "PARTY":
                break
            cleared += 1
        cleared_runs.append(cleared)
    return {"mean_cleared": statistics.mean(cleared_runs), "casts": casts,
            "p2": sum(c >= 2 for c in cleared_runs) / seeds, "p3": sum(c >= 3 for c in cleared_runs) / seeds}


def elite_win(host, squad, dungeon_id, seeds, sc):
    wins, monsters, casts = 0, 0, 0
    for seed in range(1, seeds + 1):
        enc = scale_monsters(cached_encounter(host, dungeon_id, "ELITE", 7919 * seed + 13), **sc)
        monsters += len(enc["monsters"])
        result = battle(host, [dict(m, currentHpBp=FULL_HP_BP) for m in squad], enc, 104729 * seed + 7)
        casts += sum(m["casts"] for m in result["monsters"])
        wins += result["winner"] == "PARTY"
    return {"win": wins / seeds, "elites_per_node": monsters / seeds, "casts": casts}


def boss_attempts(host, squads_by_injury, dungeon_id, role, seeds, sc, explicit=""):
    """One squad retries; boss HP carries; attempt k uses squads_by_injury[k] at full HP."""
    kill_by = [0, 0, 0]
    casts = 0
    for seed in range(1, seeds + 1):
        enc0 = scale_monsters(cached_encounter(host, dungeon_id, role, 7919 * seed + 13, explicit), **sc)
        boss_hp = None
        for attempt, squad in enumerate(squads_by_injury):
            enc = json.loads(json.dumps(enc0))
            result = battle(host, [dict(m, currentHpBp=FULL_HP_BP) for m in squad], enc,
                            104729 * seed + 7 + 977 * attempt, boss_hp)
            boss = next((m for m in result["monsters"] if m["boss"]), result["monsters"][0])
            casts += boss["casts"]
            if result["winner"] == "PARTY" or boss["hp"] <= 0:
                for k in range(attempt, 3):
                    kill_by[k] += 1
                break
            boss_hp = boss["hp"]
    return {f"kill_by_{k + 1}": kill_by[k] / seeds for k in range(3)} | {"boss_casts": casts}

def bisect_factor(metric, target, lo=0.3, hi=3.0, steps=7, decreasing=True):
    """metric(f) decreases with f (stronger monsters). Returns f with metric(f) ~ target."""
    for _ in range(steps):
        mid = (lo * hi) ** 0.5
        value = metric(mid)
        if (value > target) == decreasing:
            lo = mid
        else:
            hi = mid
    return (lo * hi) ** 0.5


def upgrade_path(host: CalibrationHost, grade: str) -> list[dict[str, Any]]:
    """Legal in-grade progression from this grade's entry to just before the gating promotion.
    Per promotion segment: absolute retained entry level -> current cap, gear toward the segment's end level, skills toward the
    promotion's modal grade; the three tracks advance interleaved in proportion to their length."""
    chars = [c["characterId"] for c in host.initial["characters"]["characters"]]
    gear_level = ENTRY_GEAR[grade]
    gear_by_char = {cid: {s: gear_level for s in ("weapon", "armor", "accessory")} for cid in chars}
    path: list[dict[str, Any]] = []
    for segment in GRADE_SEGMENTS[grade]:
        slots = list(segment["slots"]) + [""] * (len(segment["grow_slots"]) - len(segment["slots"]))
        promotion = segment['promotion']
        entry_level = host.level_caps[promotion - 1] if promotion else 1
        current = {"promotion": promotion, "level": entry_level, "gear": gear_level,
                   "gear_by_char": json.loads(json.dumps(gear_by_char)), "slots": [s for s in slots if s]}
        tracks: dict[str, list] = {"level": list(range(entry_level + 1, host.level_caps[promotion] + 1)), "gear": [], "skill": []}
        for level in range(gear_level + 1, segment["gear_end"] + 1):
            for slot in ("weapon", "armor", "accessory"):
                for cid in chars:
                    tracks["gear"].append((cid, slot, level))
        slots_by_char = {cid: list(slots) for cid in chars}
        current["slots_by_char"] = {cid: [s for s in slots if s] for cid in chars}
        for index, goal in enumerate(segment["grow_slots"]):
            rank = GRADE_RANK.get(slots[index], 0)
            for step in range(rank + 1 if rank else GRADE_RANK[goal], GRADE_RANK[goal] + 1):
                for cid in chars:
                    tracks["skill"].append((cid, index, next(g for g, r in GRADE_RANK.items() if r == step)))
        path.append(state_copy(current))
        done = {name: 0 for name in tracks}
        while any(done[n] < len(t) for n, t in tracks.items()):
            name = min((n for n, t in tracks.items() if done[n] < len(t)),
                       key=lambda n: (done[n] + 1) / len(tracks[n]))
            step = tracks[name][done[name]]
            done[name] += 1
            if name == "level":
                current["level"] = step
            elif name == "gear":
                cid, slot, level = step
                current["gear_by_char"][cid][slot] = level
            else:
                cid, index, grade_name = step
                slots_by_char[cid][index] = grade_name
                current["slots_by_char"][cid] = [s for s in slots_by_char[cid] if s]
            path.append(state_copy(current))
        gear_level = segment["gear_end"]
        gear_by_char = current["gear_by_char"]
    return path


def ladder(host: CalibrationHost) -> dict[str, Any]:
    entry_power = {grade: host.power(ENTRY[grade]) for grade in GRADES + ("END",)}
    ceiling = {grade: host.power(upgrade_path(host, grade)[-1]) for grade in GRADES}
    order = GRADES + ("END",)
    recommended = {}
    for i, grade in enumerate(GRADES):
        low, high = entry_power[grade], entry_power[order[i + 1]]
        for t, theme in enumerate(THEMES):
            # A theme cannot ask for more than the grade's pre-promotion ceiling: the gating
            # promotion needs this grade's boss essences, so it is never available here.
            quintile = min(low + (high - low) * t / 5, ceiling[grade])
            recommended[GRADE_PREFIX[grade] + theme] = int(quintile // 50 * 50)
    return {"entry_power": entry_power, "path_ceiling": ceiling, "recommended": recommended}


def party_for(host: CalibrationHost, grade: str, target: float) -> tuple[dict[str, Any], float]:
    """First state on the in-grade path whose power reaches the target (or the closest one)."""
    best, best_gap = None, None
    for state in upgrade_path(host, grade):
        power = host.power(state)
        gap = abs(power - target)
        if best_gap is None or gap < best_gap:
            best, best_gap, best_power = state, gap, power
    return best, best_power


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".")
    parser.add_argument("--reference-account", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--stage", default="ladder",
                        choices=("ladder", "normal", "elite", "boss", "hidden", "dimensional"))
    parser.add_argument("--work", default="", help="directory holding ladder.json and prior stage results")
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--seeds", type=int, default=8)
    parser.add_argument("--validate-seeds", type=int, default=16)
    parser.add_argument("--dungeons", default="")
    parser.add_argument("--validate-only", action="store_true", help="measure current data at factor 1.0")
    args = parser.parse_args(argv)
    if args.stage != "ladder":
        return run_stage(args)
    initial = json.loads(Path(args.reference_account).read_text(encoding="utf-8"))["initial_state"]
    host = CalibrationHost(Path(args.root), initial)
    result = ladder(host)
    parties = {}
    for dungeon_id, rec in result["recommended"].items():
        grade = next(g for g, p in GRADE_PREFIX.items() if dungeon_id.startswith(p))
        state, power = party_for(host, grade, rec)
        parties[dungeon_id] = {"recommended": rec, "party_power": power, "state": state}
    result["parties"] = parties
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"entry_power": result["entry_power"], "path_ceiling": result["path_ceiling"],
                      "recommended": result["recommended"],
                      "party_power": {k: v["party_power"] for k, v in parties.items()}}, indent=1))
    return 0


# ---- stages ------------------------------------------------------------------------------------
TARGETS = {"normal": 2.5, "elite": 0.6, "boss": 0.7, "hidden": 0.7, "dimensional": 0.7}
TIER_POWER_PERCENT = {"hidden": 150, "dimensional": 200}
_WORKER: dict[str, Any] = {}


def _worker_init(root: str, reference: str, work: str) -> None:
    initial = json.loads(Path(reference).read_text(encoding="utf-8"))["initial_state"]
    _WORKER["host"] = CalibrationHost(Path(root), initial)
    _WORKER["ladder"] = json.loads((Path(work) / "ladder.json").read_text(encoding="utf-8"))
    _WORKER["work"] = Path(work)


def _load_stage(work: Path, name: str) -> dict[str, Any]:
    return json.loads((work / f"cal_{name}.json").read_text(encoding="utf-8"))


def species_factors(work: Path, host: CalibrationHost) -> dict[str, float]:
    """Fitted normal factor per species: a species is NORMAL in exactly one dungeon (checked);
    TOP-only elite species follow their TOP dungeon's normal factor."""
    normal = _load_stage(work, "normal")["dungeons"]
    factors: dict[str, float] = {}
    pool = host.rows("DungeonMonsterPoolData")
    for row in pool:
        if row["monsterRole"] == "NORMAL":
            if row["monsterId"] in factors and factors[row["monsterId"]] != normal[row["dungeonId"]]["factor"]:
                raise ValueError("species is NORMAL in two dungeons: " + row["monsterId"])
            factors[row["monsterId"]] = normal[row["dungeonId"]]["factor"]
    for row in pool:
        if row["monsterRole"] == "ELITE" and row["monsterId"] not in factors:
            factors[row["monsterId"]] = normal[row["dungeonId"]]["factor"]
    return factors


def _squads(host, dungeon_id, percent=100):
    state = _WORKER["ladder"]["parties"][dungeon_id]["state"]
    squads = [host.squad(state, injury=injury) for injury in INJURY_SEQUENCE]
    if percent != 100:
        squads = [host.plain(host.call("AsyncSnapshotLogic", "ScaleCombatantsByPowerPercent", s, percent))["combatants"]
                  for s in squads]
    return squads


def _calibrate(task: tuple[str, str, int, int]) -> dict[str, Any]:
    stage, dungeon_id, seeds, validate, validate_only = task
    host: CalibrationHost = _WORKER["host"]
    work: Path = _WORKER["work"]
    target = TARGETS[stage]
    squads = _squads(host, dungeon_id, TIER_POWER_PERCENT.get(stage, 100))
    species = species_factors(work, host) if stage == "elite" and not validate_only else None
    explicit = tier_boss_id(host, dungeon_id, "HIDDEN_BOSS" if stage == "hidden" else "DIMENSIONAL_BOSS") \
        if stage in ("hidden", "dimensional") else ""
    role = {"boss": "BOSS", "hidden": "HIDDEN_BOSS", "dimensional": "DIMENSIONAL_BOSS"}.get(stage, "")

    def measure(factor: float, n: int) -> dict[str, Any]:
        if stage == "normal":
            return normal_chain(host, squads[0], dungeon_id, n, {"hp_factor": factor})
        if stage == "elite":
            return elite_win(host, squads[0], dungeon_id, n,
                             {"hp_factor": 1.0, "species": species, "roles": {"ELITE": factor}})
        return boss_attempts(host, squads, dungeon_id, role, n, {"hp_factor": factor}, explicit)

    key = {"normal": "mean_cleared", "elite": "win"}.get(stage, "kill_by_3")
    if validate_only:
        return {"dungeon_id": dungeon_id, "factor": 1.0, "target": target, "metric": key,
                "validated": measure(1.0, validate), "boss_id": explicit,
                "party_power": _WORKER["ladder"]["parties"][dungeon_id]["party_power"] * TIER_POWER_PERCENT.get(stage, 100) / 100}
    lo, hi = (0.15, 1.5) if stage == "elite" else (0.1, 10.0)
    for _ in range(8):
        mid = (lo * hi) ** 0.5
        if measure(mid, seeds)[key] > target:
            lo = mid
        else:
            hi = mid
    factor = round((lo * hi) ** 0.5, 4)
    return {"dungeon_id": dungeon_id, "factor": factor, "target": target, "metric": key,
            "validated": measure(factor, validate), "boss_id": explicit,
            "party_power": _WORKER["ladder"]["parties"][dungeon_id]["party_power"] * TIER_POWER_PERCENT.get(stage, 100) / 100}


def run_stage(args) -> int:
    from concurrent.futures import ProcessPoolExecutor
    work = Path(args.work)
    ladder_data = json.loads((work / "ladder.json").read_text(encoding="utf-8"))
    dungeons = [d for d in ladder_data["recommended"] if not args.dungeons or d in args.dungeons.split(",")]
    tasks = [(args.stage, d, args.seeds, args.validate_seeds, args.validate_only) for d in dungeons]
    results = {}
    with ProcessPoolExecutor(max_workers=args.workers, initializer=_worker_init,
                             initargs=(args.root, args.reference_account, str(work))) as pool:
        for result in pool.map(_calibrate, tasks):
            results[result["dungeon_id"]] = result
            print(json.dumps(result, ensure_ascii=False), flush=True)
    out = work / (f"val_{args.stage}.json" if args.validate_only else f"cal_{args.stage}.json")
    previous = json.loads(out.read_text(encoding="utf-8")) if out.is_file() and args.dungeons else {"dungeons": {}}
    previous["dungeons"].update(results)
    previous.update({"stage": args.stage, "seeds": args.seeds, "validate_seeds": args.validate_seeds})
    out.write_text(json.dumps(previous, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())





