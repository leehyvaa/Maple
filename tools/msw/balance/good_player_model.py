"""Fast expected-value content sizing for a competent player.

This model intentionally does not replay combat or mutate product state.  It
uses source-authored XP tables plus pre-retention cargo observed from real
runtime expeditions, then applies an explicit safe-escape probability.  Its
purpose is content-length planning, not certification of the automatic AI.
"""
from __future__ import annotations

import gzip
import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .catalog_snapshot import CatalogSnapshot, InputError, read_json, write_json
from .report import write_csv
from .scenario_schema import validate_scenario


DAY_MS = 86_400_000
MINUTE_MS = 60_000
GRADE_ALIASES = {"LOWER": "LOW", "INTERMEDIATE": "MID", "UPPER": "HIGH", "HIGHEST": "TOP"}


def _settlement_rules(snapshot: CatalogSnapshot) -> tuple[dict[str, int], list[int], dict[str, int]]:
    resource_weights: dict[str, int] = {}
    equipment_exp: list[int] = []
    for row in snapshot.rows("SettlementRuleData"):
        if row.get("ruleId") == "RESOURCE_EXP_WEIGHTS":
            resource_weights = {str(k): int(v) for k, v in json.loads(row["jsonValue"]).items()}
        elif row.get("ruleId") == "EQUIPMENT_EXP_BY_LEVEL":
            equipment_exp = [int(v) for v in json.loads(row["jsonValue"])]
    grade_exp: dict[str, int] = {}
    grade_rows = sorted(snapshot.rows("SettlementProgressionGradeData"),
                        key=lambda row: int(row.get("sortOrder", 0) or 0))
    default_grade_exp = None
    for row in grade_rows:
        if str(row.get("enabled", "true")).lower() != "true":
            continue
        value = int(row["skillStoneExperience"])
        if default_grade_exp is None:
            default_grade_exp = value
        grade_exp[str(row["grade"]).upper()] = value
        for alias in str(row.get("aliasesCsv", "")).split(","):
            if alias:
                grade_exp[alias.upper()] = value
    if default_grade_exp is not None:
        # Mirrors ResourceEconomyCatalogLogic.NormalizeSettlementGrade: empty or
        # unknown grades resolve to the configured lowest settlement grade.
        grade_exp[""] = default_grade_exp
    if not resource_weights or not equipment_exp or not grade_exp:
        raise InputError("Good-player model requires settlement XP catalogs")
    return resource_weights, equipment_exp, grade_exp


def _level_curve(snapshot: CatalogSnapshot) -> dict[int, int]:
    result = {int(row["level"]): int(row["requiredExp"]) for row in snapshot.rows("LevelGrowthData")}
    if not result or max(result) < 10 or result.get(10) != 0:
        raise InputError("LevelGrowthData does not expose the expected Lv1..10 curve")
    return result


def _number_rule(snapshot: CatalogSnapshot, rule_id: str) -> int:
    for row in snapshot.rows("SettlementRuleData"):
        if row.get("ruleId") == rule_id:
            return int(row["numberValue"])
    raise InputError(f"Missing SettlementRuleData rule {rule_id}")


def _settlement_json_rule(snapshot: CatalogSnapshot, rule_id: str) -> dict[str, Any]:
    for row in snapshot.rows("SettlementRuleData"):
        if row.get("ruleId") == rule_id:
            value = row.get("jsonValue")
            return json.loads(value) if value else {}
    raise InputError(f"Missing SettlementRuleData rule {rule_id}")


def _player_resource_rule(snapshot: CatalogSnapshot, rule_id: str) -> int:
    for row in snapshot.rows("PlayerResourceRuleData"):
        if row.get("ruleId") == rule_id:
            return int(row["numberValue"])
    raise InputError(f"Missing PlayerResourceRuleData rule {rule_id}")


def _item_xp(item: dict[str, Any], equipment_exp: list[int], grade_exp: dict[str, int]) -> int:
    quantity = max(0, int(item.get("quantity", 1) or 0))
    if quantity == 0:
        return 0
    if isinstance(item.get("experienceValue"), (int, float)) and not isinstance(item.get("experienceValue"), bool):
        return max(0, int(item["experienceValue"])) * quantity
    kind = str(item.get("kind", ""))
    if kind == "SKILL_STONE":
        return grade_exp.get(str(item.get("grade", "")).upper(), grade_exp.get("", 0)) * quantity
    if kind == "EQUIPMENT":
        level = int(item.get("itemLevel", item.get("minLevel", 1)) or 1)
        level = max(1, min(len(equipment_exp), level))
        return equipment_exp[level - 1] * quantity
    return 0


def _is_monster_skill_stone(item: dict[str, Any]) -> bool:
    if str(item.get("kind", "")) != "SKILL_STONE":
        return False
    skill_id = str(item.get("skillId", "") or "")
    template_id = str(item.get("templateId", "") or "")
    return skill_id.startswith("skill_monster_") or template_id.startswith("skill_stone.skill_monster_")


def _resource_xp(resources: dict[str, Any], weights: dict[str, int]) -> int:
    return sum(max(0, int(resources.get(resource_id, 0) or 0)) * weight
               for resource_id, weight in weights.items())


def _post_retention_xp_sources(xp_sources: dict[str, Any], weights: dict[str, int],
                               equipment_exp: list[int], grade_exp: dict[str, int]) -> int:
    resources = dict(xp_sources.get("walletRewards") or {})
    for row in (xp_sources.get("manaSettlement") or {}).get("rows", []) or []:
        if isinstance(row, dict):
            resources[str(row.get("resourceId", ""))] = int(row.get("quantity", 0) or 0)
    return _resource_xp(resources, weights) + sum(
        _item_xp(item, equipment_exp, grade_exp)
        for item in xp_sources.get("items", []) or [] if isinstance(item, dict))


def estimate_safe_xp(terminal: dict[str, Any], *, resource_weights: dict[str, int],
                     equipment_exp: list[int], grade_exp: dict[str, int]) -> dict[str, Any]:
    """Estimate 100%-retention XP from source evidence without inventing drops."""
    xp_sources = terminal.get("xpCargoSources") if isinstance(terminal.get("xpCargoSources"), dict) else {}
    pre_resources = xp_sources.get("preRetentionRecoveredResources")
    pre_items = xp_sources.get("preRetentionRecoveredItems")
    if not isinstance(pre_resources, dict) or not isinstance(pre_items, list):
        raise InputError("Reference expedition lacks pre-retention XP evidence; rerun it with the current analyzer")
    actual_xp = int(terminal.get("expPerCharacter", 0) or 0)
    post_component = _post_retention_xp_sources(xp_sources, resource_weights, equipment_exp, grade_exp)
    residual = max(0, actual_xp - post_component)
    pre_resource_xp = _resource_xp(pre_resources, resource_weights)
    pre_equipment_xp = sum(_item_xp(item, equipment_exp, grade_exp) for item in pre_items
                           if isinstance(item, dict) and item.get("kind") == "EQUIPMENT")
    pre_skill_xp = sum(_item_xp(item, equipment_exp, grade_exp) for item in pre_items
                       if isinstance(item, dict) and item.get("kind") == "SKILL_STONE")
    pre_monster_skill_xp = sum(_item_xp(item, equipment_exp, grade_exp) for item in pre_items
                               if isinstance(item, dict) and _is_monster_skill_stone(item))
    pre_other_skill_xp = max(0, pre_skill_xp - pre_monster_skill_xp)
    pre_other_item_xp = sum(_item_xp(item, equipment_exp, grade_exp) for item in pre_items
                            if isinstance(item, dict) and item.get("kind") not in {"EQUIPMENT", "SKILL_STONE"})
    promotion_material_units = sum(max(0, int(item.get("quantity", 1) or 0)) for item in pre_items
                                   if isinstance(item, dict)
                                   and str(item.get("templateId", "")).startswith("MAT_")
                                   and "_ESSENCE" in str(item.get("templateId", "")))
    full_component = pre_resource_xp + pre_equipment_xp + pre_skill_xp + pre_other_item_xp
    return {
        "actual_xp": actual_xp,
        "post_retention_resource_item_xp": post_component,
        "non_retention_component": residual,
        "full_retention_resource_item_xp": full_component,
        "pre_retention_resource_xp": pre_resource_xp,
        "pre_retention_equipment_xp": pre_equipment_xp,
        "pre_retention_skill_stone_xp": pre_skill_xp,
        "pre_retention_monster_skill_stone_xp": pre_monster_skill_xp,
        "pre_retention_non_monster_skill_stone_xp": pre_other_skill_xp,
        "pre_retention_other_item_xp": pre_other_item_xp,
        "pre_retention_promotion_material_units": promotion_material_units,
        "safe_exit_xp": full_component + residual,
        "retained_bp": xp_sources.get("retainedBp"),
        "ungraded_skill_stones": sum(int(item.get("quantity", 1) or 0) for item in pre_items
                                      if isinstance(item, dict) and item.get("kind") == "SKILL_STONE"
                                      and not str(item.get("grade", ""))),
    }


def _trace_role_kills(terminal: dict[str, Any], snapshot: CatalogSnapshot | None = None,
                      dungeon_id: str = "") -> dict[str, int]:
    """Count only actually recorded player defeats, preserving observed encounter roles."""
    result = {"NORMAL": 0, "ELITE": 0, "BOSS": 0}
    monster_roles: dict[str, str] = {}
    if snapshot is not None and dungeon_id:
        for pool_row in snapshot.rows("DungeonMonsterPoolData"):
            if str(pool_row.get("dungeonId", "")) != dungeon_id:
                continue
            role = str(pool_row.get("monsterRole", "")).upper()
            if role in result:
                monster_roles[str(pool_row.get("monsterId", ""))] = role
    trace = terminal.get("battleTrace") if isinstance(terminal.get("battleTrace"), list) else []
    for row in trace:
        if not isinstance(row, dict) or row.get("isPlayerParty") is not True:
            continue
        defeated = row.get("defeatedMonsterIds")
        if not isinstance(defeated, list):
            continue
        kind = str(row.get("encounterKind", "")).upper()
        fallback_role = "BOSS" if "BOSS" in kind else "ELITE" if kind == "ELITE" else "NORMAL"
        for monster_id in defeated:
            if not isinstance(monster_id, str) or not monster_id:
                continue
            result[monster_roles.get(monster_id, fallback_role)] += 1
    return result


def _iter_reference_expeditions(reference: Path):
    manifest_path = reference / "cohort_manifest.json"
    if not manifest_path.is_file():
        raise InputError("Good-player reference must be a completed cohort directory")
    manifest = read_json(manifest_path)
    if manifest.get("status") != "COMPLETE_WITH_DECLARED_ASSUMPTIONS":
        raise InputError("Good-player reference cohort must be complete")
    for job in manifest.get("jobs", []):
        descriptor = (manifest.get("committed") or {}).get(job["job_id"])
        if not isinstance(descriptor, dict):
            raise InputError("Reference cohort has an uncommitted planned account")
        event_path = reference / descriptor["directory"] / "events.jsonl.gz"
        with gzip.open(event_path, "rt", encoding="utf-8") as stream:
            for line in stream:
                event = json.loads(line)["event"]
                if event.get("kind") == "EXPEDITION" and event.get("delta") == 1:
                    yield job, event


def build_reference_rows(snapshot: CatalogSnapshot, reference: Path, safe_escape_probability: float) -> list[dict[str, Any]]:
    resource_weights, equipment_exp, grade_exp = _settlement_rules(snapshot)
    mana_rates = {str(k): int(v) for k, v in _settlement_json_rule(snapshot, "MANA_STONE_EXCHANGE_RATES").items()}
    rows = []
    for job, event in _iter_reference_expeditions(reference):
        details = event.get("details") if isinstance(event.get("details"), dict) else {}
        terminal = details.get("terminal") if isinstance(details.get("terminal"), dict) else {}
        estimate = estimate_safe_xp(terminal, resource_weights=resource_weights,
                                    equipment_exp=equipment_exp, grade_exp=grade_exp)
        xp_sources = terminal.get("xpCargoSources") if isinstance(terminal.get("xpCargoSources"), dict) else {}
        pre_resources = xp_sources.get("preRetentionRecoveredResources") \
            if isinstance(xp_sources.get("preRetentionRecoveredResources"), dict) else {}
        pre_mana_gold = sum(max(0, int(pre_resources.get(resource_id, 0) or 0)) * rate
                            for resource_id, rate in mana_rates.items())
        expected = safe_escape_probability * estimate["safe_exit_xp"] + (1.0 - safe_escape_probability) * estimate["actual_xp"]
        dungeon_id = str(event.get("resource_id", "") or "")
        role_kills = _trace_role_kills(terminal, snapshot, dungeon_id)
        rows.append({
            "job_id": job["job_id"], "profile_id": job["profile_id"], "replica": job["replica"],
            "dungeon_id": dungeon_id,
            "outcome_code": terminal.get("outcomeCode"), "exit_code": terminal.get("exitCode"),
            "monster_battles": terminal.get("playerMonsterBattleCount"),
            "monster_kills": terminal.get("playerMonsterKills"),
            "reward_eligible_kills": terminal.get("playerRewardEligibleMonsterKills"),
            "repeat_kills": terminal.get("playerRepeatMonsterKills"),
            "normal_kills": role_kills["NORMAL"], "elite_kills": role_kills["ELITE"],
            "boss_kills": role_kills["BOSS"],
            **estimate, "pre_retention_mana_gold": pre_mana_gold,
            "expected_xp_80_safe": expected,
        })
    if not rows:
        raise InputError("Reference cohort has no completed expedition settlements")
    return rows


def _reference_initial_state(reference: Path, profile_id: str) -> dict[str, Any]:
    manifest = read_json(reference / "cohort_manifest.json")
    for job in manifest.get("jobs", []):
        if job.get("profile_id") != profile_id:
            continue
        descriptor = (manifest.get("committed") or {}).get(job["job_id"])
        if not isinstance(descriptor, dict):
            continue
        account = read_json(reference / descriptor["directory"] / "account.json")
        state = account.get("initial_state")
        if isinstance(state, dict):
            return state
    raise InputError(f"Reference cohort lacks initial state for profile {profile_id}")


def _grade_rules(snapshot: CatalogSnapshot) -> dict[str, dict[str, Any]]:
    result = {}
    for row in snapshot.rows("SettlementProgressionGradeData"):
        if str(row.get("enabled", "true")).lower() != "true":
            continue
        grade = str(row["grade"]).upper()
        result[grade] = {
            "equipment_chance": int(row["normalEquipmentChanceBp"]) / 10000.0,
            "level_weights": json.loads(row["equipmentLevelWeightsJson"]),
            "slot_weights": json.loads(row["equipmentSlotWeightsJson"]),
        }
        for alias in str(row.get("aliasesCsv", "")).split(","):
            if alias:
                result[alias.upper()] = result[grade]
    return result


def _equipment_rows(snapshot: CatalogSnapshot) -> list[dict[str, Any]]:
    rows = []
    for source in snapshot.rows("EquipmentCatalogData"):
        if str(source.get("enabled", "true")).lower() != "true" or str(source.get("dropEnabled", "true")).lower() == "false":
            continue
        rows.append({"template_id": str(source["templateId"]), "slot": str(source["slot"]).upper(),
                     "level": int(source["level"]), "power": float(source["powerScore"]),
                     "family": _weapon_family(str(source["templateId"]))})
    return rows


def _weapon_family(template_id: str) -> str:
    lowered = template_id.lower()
    for family, tokens in (("SWORD", ("sword", "blade", "greatsword", "katana")),
                           ("STAFF", ("staff", "wand", "rod", "focus")),
                           ("BOW", ("bow",)), ("DAGGER", ("dagger", "twinblade")),
                           ("SPEAR", ("spear",)), ("HAMMER", ("mace", "hammer"))):
        if any(token in lowered for token in tokens):
            return family
    return "OTHER"


def _equipment_drop_distribution(snapshot: CatalogSnapshot, grade: str) -> list[dict[str, Any]]:
    rules = _grade_rules(snapshot)
    rule = rules.get(GRADE_ALIASES.get(grade.upper(), grade.upper())) or rules.get(grade.upper())
    if rule is None:
        raise InputError(f"No equipment distribution for dungeon grade {grade}")
    equipment = _equipment_rows(snapshot)
    slot_total = sum(int(row["weight"]) for row in rule["slot_weights"])
    level_total = sum(int(row["weight"]) for row in rule["level_weights"])
    result = []
    for slot_row in rule["slot_weights"]:
        slot = str(slot_row["slot"]).upper()
        slot_p = int(slot_row["weight"]) / slot_total
        by_slot = [row for row in equipment if row["slot"] == slot]
        for level_row in rule["level_weights"]:
            wanted = int(level_row["level"])
            eligible = [row for row in by_slot if row["level"] <= wanted]
            if not eligible:
                continue
            best_level = max(row["level"] for row in eligible)
            pool = [row for row in eligible if row["level"] == best_level]
            if not pool:
                continue
            p = slot_p * int(level_row["weight"]) / level_total / len(pool)
            for row in pool:
                result.append({**row, "probability": p})
    return result


def _mean_equipment_xp(snapshot: CatalogSnapshot, grade: str, equipment_exp: list[int]) -> float:
    return sum(row["probability"] * equipment_exp[max(1, min(len(equipment_exp), row["level"])) - 1]
               for row in _equipment_drop_distribution(snapshot, grade))


def _poisson_capped_expectation(lam: float, cap: int) -> float:
    if cap <= 0:
        return 0.0
    if lam <= 0:
        return 0.0
    # E[min(N,cap)] for N~Poisson(lam); cap is only 1..3 here.
    probability = math.exp(-lam)
    expected = 0.0
    cumulative = probability
    for k in range(1, cap):
        probability *= lam / k
        expected += k * probability
        cumulative += probability
    expected += cap * max(0.0, 1.0 - cumulative)
    return expected


def _expected_top_slot_power(initial: list[float], counts: dict[float, float], capacity: int) -> float:
    thresholds = sorted({float(v) for v in initial} | {float(v) for v in counts if counts[v] > 0})
    if not thresholds:
        return 0.0
    total = 0.0
    previous = 0.0
    for threshold in thresholds:
        fixed = sum(value >= threshold for value in initial)
        lam = sum(count for power, count in counts.items() if power >= threshold)
        occupied = min(capacity, fixed) + _poisson_capped_expectation(lam, max(0, capacity - fixed))
        total += (threshold - previous) * occupied
        previous = threshold
    return total


def _initial_power_context(state: dict[str, Any]) -> dict[str, Any]:
    chars = (state.get("characters") or {}).get("characters", [])
    inventory = state.get("inventory") or {}
    items = inventory.get("items") or {}
    equipped = inventory.get("equippedByCharacter") or {}
    stat_power = sum(sum(int(value or 0) for value in (row.get("stats") or {}).values()) * 10
                     for row in chars if isinstance(row, dict))
    unique_power = sum(20 for row in chars if isinstance(row, dict) and str(row.get("uniqueSkillId", "")))
    initial_slots = {"ARMOR": [], "ACCESSORY": []}
    weapons = []
    for row in chars:
        character_id = str(row.get("characterId", ""))
        slots = equipped.get(character_id) or {}
        for field, slot in (("armor", "ARMOR"), ("accessory", "ACCESSORY")):
            item = items.get(slots.get(field, "")) or {}
            initial_slots[slot].append(float(item.get("powerScore", 0) or 0))
        weapon = items.get(slots.get("weapon", "")) or {}
        weapons.append({"character_id": character_id, "family": _weapon_family(str(weapon.get("templateId", ""))),
                        "power": float(weapon.get("powerScore", 0) or 0)})
    growth_members = [{"character_id": str(row.get("characterId", "")),
                       "ability": int(row.get("ability", 0) or 0),
                       "potential": int(row.get("potential", 0) or 0)}
                      for row in chars if isinstance(row, dict)]
    return {"base_stat_power": stat_power, "unique_power": unique_power,
            "initial_slots": initial_slots, "weapons": weapons,
            "growth_members": growth_members}


def _expected_equipment_power(context: dict[str, Any], expected_counts: dict[tuple[str, str, float], float]) -> float:
    total = 0.0
    for slot in ("ARMOR", "ACCESSORY"):
        counts: dict[float, float] = defaultdict(float)
        for (drop_slot, _family, power), count in expected_counts.items():
            if drop_slot == slot:
                counts[power] += count
        total += _expected_top_slot_power(context["initial_slots"][slot], counts, len(context["initial_slots"][slot]))
    for weapon in context["weapons"]:
        counts = defaultdict(float)
        for (slot, family, power), count in expected_counts.items():
            if slot == "WEAPON" and family == weapon["family"]:
                counts[power] += count
        total += _expected_top_slot_power([weapon["power"]], counts, 1)
    return total


def _dungeons(snapshot: CatalogSnapshot) -> list[dict[str, Any]]:
    rows = [{"dungeon_id": str(row["dungeonId"]), "grade": str(row["grade"]),
             "grade_order": int(row["gradeOrder"]), "theme": str(row["themeId"]),
             "recommended_power": int(row["recommendedPower"])}
            for row in snapshot.rows("DungeonCatalogData")
            if str(row.get("enabled", "true")).lower() == "true" and str(row.get("grade", "")).upper() != "MUTATION"]
    return sorted(rows, key=lambda row: (row["recommended_power"], row["dungeon_id"]))


def _observed_role_kill_totals(samples: list[dict[str, Any]]) -> dict[str, float]:
    return {
        role: sum(max(0.0, float(row.get(field, 0) or 0)) for row in samples)
        for role, field in (("NORMAL", "normal_kills"), ("ELITE", "elite_kills"), ("BOSS", "boss_kills"))
    }


def _expected_dungeon_loot_projection(snapshot: CatalogSnapshot, dungeon: dict[str, Any], *,
                                       observed_reward_eligible_kills: float,
                                       observed_monster_battles: float,
                                       observed_role_kills: dict[str, float],
                                       grade_exp: dict[str, int]) -> dict[str, Any]:
    """Project authored BASE monster drops without creating any additional kill budget.

    Encounter intensity is anchored to the reference sample.  DungeonMonsterPoolData
    changes only which authored monster receives that already-observed kill budget;
    MonsterDropData supplies the corresponding chance, quantity and grade gate.
    MonsterEncounterPoolData is intentionally excluded because the checked-in rows
    are event START_MONSTER_ENCOUNTER pools, not the normal dungeon combat pool.
    """
    observed_kills = max(0.0, float(observed_reward_eligible_kills))
    observed_battles = max(0.0, float(observed_monster_battles))
    if observed_kills <= 0 or observed_battles <= 0:
        return {
            "source_kills": 0.0,
            "kills_per_battle": 0.0,
            "expected_skill_stone_xp": 0.0,
            "expected_materials": {},
            "expected_drop_units": 0.0,
        }

    kills_per_battle = observed_kills / observed_battles
    # Keeping both observed quantities in the calculation makes the provenance
    # explicit while algebraically preserving the measured kill count exactly.
    kill_budget = min(observed_kills, observed_battles * kills_per_battle)
    pools: dict[str, list[dict[str, Any]]] = defaultdict(list)
    dungeon_id = str(dungeon["dungeon_id"])
    for row in snapshot.rows("DungeonMonsterPoolData"):
        if str(row.get("dungeonId", "")) != dungeon_id:
            continue
        role = str(row.get("monsterRole", "")).upper()
        if role in {"NORMAL", "ELITE", "BOSS"}:
            pools[role].append({"monster_id": str(row["monsterId"]), "weight": int(row["weight"])})

    drops_by_monster: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in snapshot.rows("MonsterDropData"):
        if str(row.get("dropContext", "")).upper() != "BASE":
            continue
        drops_by_monster[str(row["monsterId"])].append(row)

    role_total = sum(max(0.0, float(observed_role_kills.get(role, 0.0) or 0.0))
                     for role in ("NORMAL", "ELITE", "BOSS"))
    role_shares = ({"NORMAL": 1.0, "ELITE": 0.0, "BOSS": 0.0} if role_total <= 0 else {
        role: max(0.0, float(observed_role_kills.get(role, 0.0) or 0.0)) / role_total
        for role in ("NORMAL", "ELITE", "BOSS")
    })

    material_units: dict[str, float] = defaultdict(float)
    skill_xp = 0.0
    drop_units = 0.0
    source_kills = 0.0
    grade_order = int(dungeon["grade_order"])
    monster_skill_xp = float(grade_exp.get("", 0))
    for role, role_share in role_shares.items():
        pool = pools.get(role) or []
        if role_share <= 0 or not pool:
            continue
        total_weight = sum(max(0, int(row["weight"])) for row in pool)
        if total_weight <= 0:
            continue
        role_kills = kill_budget * role_share
        source_kills += role_kills
        for monster in pool:
            monster_kills = role_kills * int(monster["weight"]) / total_weight
            for entry in drops_by_monster.get(monster["monster_id"], []):
                if int(entry.get("minGradeOrder", 1) or 1) > grade_order:
                    continue
                chance = max(0, min(10000, int(entry.get("chanceBp", 0) or 0))) / 10000.0
                minimum = max(1, int(entry.get("minQuantity", 1) or 1))
                maximum = max(minimum, int(entry.get("maxQuantity", minimum) or minimum))
                units = monster_kills * chance * ((minimum + maximum) / 2.0)
                drop_units += units
                kind = str(entry.get("itemKind", ""))
                template_id = str(entry.get("itemTemplateId", ""))
                if kind == "SKILL_STONE" and role != "BOSS":
                    # MonsterDropData materializes these items without a grade, so
                    # settlement XP uses the product's configured lowest-grade fallback.
                    # Boss skill stones additionally depend on contribution bands; without
                    # a target-dungeon contribution sample, omitting them is conservative.
                    skill_xp += units * monster_skill_xp
                elif kind == "MATERIAL" and template_id.startswith("MAT_") and "_ESSENCE" in template_id:
                    material_units[template_id] += units

    return {
        "source_kills": source_kills,
        "kills_per_battle": kills_per_battle,
        "expected_skill_stone_xp": skill_xp,
        "expected_materials": dict(material_units),
        "expected_drop_units": drop_units,
    }


def _expected_run_xp(safe_exit_xp: float, observed_failure_xp: float,
                     safe_escape_probability: float) -> float:
    return (safe_escape_probability * max(0.0, float(safe_exit_xp))
            + (1.0 - safe_escape_probability) * max(0.0, float(observed_failure_xp)))


def _choose_dungeon(dungeons: list[dict[str, Any]], party_power: float) -> dict[str, Any]:
    eligible = [row for row in dungeons if row["recommended_power"] <= party_power]
    return eligible[-1] if eligible else dungeons[0]


def _promotion_multipliers(snapshot: CatalogSnapshot) -> dict[int, int]:
    return {int(row["promotion"]): int(row["requiredExpMultiplierBp"])
            for row in snapshot.rows("PromotionProgressionData")
            if str(row.get("enabled", "true")).lower() == "true"}


def _promotion_jobs(snapshot: CatalogSnapshot) -> dict[int, dict[str, Any]]:
    result = {}
    for row in snapshot.rows("LifecycleJobData"):
        if str(row.get("jobKind", "")).upper() != "PROMOTE":
            continue
        promotion = int(row["promotion"])
        costs = {}
        for index in range(1, 6):
            resource_id = str(row.get(f"cost{index}Id", "") or "")
            amount = int(row.get(f"cost{index}Amount", 0) or 0)
            if resource_id and amount > 0:
                costs[resource_id] = amount
        result[promotion] = {"duration_ms": int(row["durationMs"]), "gold_cost": int(row["goldCost"]),
                             "costs": costs}
    return result


def _promotion_required_exp(base: int, promotion: int, multipliers: dict[int, int]) -> int:
    return int(math.ceil((base * multipliers[promotion] / 10000.0) / 10.0) * 10)


def _apply_expected_character_xp(level: int, exp: float, overflow: float, promotion: int, gain: float,
                                 level_curve: dict[int, int], multipliers: dict[int, int]) -> tuple[int, float, float, list[int]]:
    max_promotion = max(multipliers)
    gained_levels = []
    if level >= 10:
        if promotion < max_promotion:
            cap = _promotion_required_exp(level_curve[1], promotion + 1, multipliers)
            overflow = min(float(cap), overflow + max(0.0, gain))
        return level, 0.0, overflow, gained_levels
    exp += max(0.0, gain)
    while level < 10:
        required = _promotion_required_exp(level_curve[level], promotion, multipliers)
        if exp + 1e-9 < required:
            break
        exp -= required
        level += 1
        gained_levels.append(level)
    if level >= 10:
        if promotion < max_promotion:
            cap = _promotion_required_exp(level_curve[1], promotion + 1, multipliers)
            overflow = min(float(cap), overflow + exp)
        exp = 0.0
    return level, exp, overflow, gained_levels


def _unique_power(snapshot: CatalogSnapshot, promotion: int, member_count: int) -> int:
    level = min(5, promotion + 1)
    for row in snapshot.rows("SkillPowerScoreData"):
        if row.get("sourceKind") == "UNIQUE_LEVEL" and int(row.get("sourceKey", 0) or 0) == level:
            return int(row["powerScore"]) * member_count
    return 0


def _slot_unlock_count(snapshot: CatalogSnapshot, promotion: int) -> int:
    unlocked = 0
    for row in sorted(snapshot.rows("SkillSlotUnlockData"), key=lambda item: int(item["minPromotion"])):
        if str(row.get("enabled", "true")).lower() != "true":
            continue
        if promotion >= int(row["minPromotion"]):
            unlocked = int(row["slotCount"])
    return unlocked


def _minimum_slot_skill_power(snapshot: CatalogSnapshot, promotion: int) -> int:
    grade_rows = [row for row in snapshot.rows("SkillGradeRollData")
                  if str(row.get("enabled", "true")).lower() == "true"
                  and int(row["promotion"]) == promotion]
    if not grade_rows:
        return 0
    grade_rows.sort(key=lambda row: int(row["sortOrder"]))
    grade = str(grade_rows[0]["grade"]).upper()
    for row in snapshot.rows("SkillPowerScoreData"):
        if row.get("sourceKind") == "SLOT_GRADE" and str(row.get("sourceKey", "")).upper() == grade:
            return int(row["powerScore"])
    return 0


def _level_skill_chance(snapshot: CatalogSnapshot, level: int) -> float:
    for row in snapshot.rows("LevelGrowthData"):
        if int(row["level"]) == level:
            return float(row.get("generalSkillChance", 0) or 0) / 100.0
    return 0.0


def _advance_skill_state(snapshot: CatalogSnapshot, distribution: dict[tuple[int, tuple[int, ...]], float],
                         promotion: int, resolved_level: int) -> dict[tuple[int, tuple[int, ...]], float]:
    """Expected auto-skill state using authored offer chance/fail-streak and a conservative minimum grade."""
    unlocked = _slot_unlock_count(snapshot, promotion)
    offered_power = _minimum_slot_skill_power(snapshot, promotion)
    base = _level_skill_chance(snapshot, resolved_level)
    result: dict[tuple[int, tuple[int, ...]], float] = defaultdict(float)
    for (fail_streak, slots), probability in distribution.items():
        bonus = 0.20 if fail_streak >= 3 else 0.10 if fail_streak >= 2 else 0.0
        success = min(1.0, max(0.0, base + bonus))
        result[(min(3, fail_streak + 1), slots)] += probability * (1.0 - success)
        if success <= 0:
            continue
        updated = list(slots)
        target = None
        for index in range(unlocked):
            if updated[index] <= 0:
                target = index
                break
        if target is None and unlocked > 0:
            target = 0  # DEFAULT_REPLACEMENT_SLOT_INDEX = 1.
        if target is not None:
            updated[target] = max(updated[target], offered_power)
        result[(0, tuple(updated))] += probability * success
    return dict(result)


def _expected_slot_skill_power(distribution: dict[tuple[int, tuple[int, ...]], float]) -> float:
    return sum(probability * sum(slots) for (_fail, slots), probability in distribution.items())


def _potential_gain(snapshot: CatalogSnapshot, potential: int) -> int:
    for row in snapshot.rows("PotentialGrowthData"):
        if int(row["minPotential"]) <= potential < int(row["maxPotentialExclusive"]):
            return int(row["gain"])
    return 0


def _apply_level_stat_points(growth_members: list[dict[str, Any]], gained_levels: int) -> int:
    """Return total new stat points; total gain is deterministic even though stat names are RNG-selected."""
    gained = 0
    for _ in range(max(0, gained_levels)):
        for member in growth_members:
            room = max(0, int(member["potential"]) - int(member["ability"]))
            points = min(2, room)
            member["ability"] += points
            gained += points
    return gained


def _theme_material_prefix(theme: str) -> str:
    normalized = "UNDERWATER" if theme.upper() == "CANYON" else theme.upper()
    return f"MAT_{normalized}_ESSENCE"


def _material_requirement(resource_id: str) -> tuple[str, int]:
    value = resource_id.upper()
    if not value.startswith("MAT_") or "_ESSENCE" not in value:
        return "", 0
    middle = value[len("MAT_"):value.index("_ESSENCE")]
    theme = "CANYON" if middle == "UNDERWATER" else middle
    if value.endswith("_UP"):
        return theme, 3
    if value.endswith("_MID"):
        return theme, 2
    return theme, 1


def _choose_material_farm_dungeon(dungeons: list[dict[str, Any]], party_power: float,
                                  materials: dict[str, float], job: dict[str, Any],
                                  member_count: int) -> dict[str, Any] | None:
    deficits = []
    for resource_id, per_member in job.get("costs", {}).items():
        required = per_member * member_count
        missing = max(0.0, required - materials.get(resource_id, 0.0))
        if missing <= 1e-9:
            continue
        theme, min_grade_order = _material_requirement(resource_id)
        if not theme:
            continue
        candidates = [row for row in dungeons
                      if row["theme"].upper() == theme and row["grade_order"] >= min_grade_order
                      and row["recommended_power"] <= party_power]
        if not candidates:
            continue
        deficits.append((missing / max(1.0, required), missing, candidates[-1]["recommended_power"], candidates[-1]))
    if not deficits:
        return None
    deficits.sort(key=lambda row: (-row[0], -row[1], -row[2], row[3]["dungeon_id"]))
    return deficits[0][3]


def _session_start_minute(profile: dict[str, Any]) -> int:
    windows = profile.get("login_windows") or []
    return int(windows[0].get("start_minute", 540)) if windows else 540


def _session_has_energy(energy: float, energy_cost: int) -> bool:
    """A competent-player session continues until the current energy is exhausted."""
    return energy + 1e-9 >= energy_cost


def _advance_expedition_account_progression(account_level: int, account_xp: int, *,
                                            award: int, step: int) -> tuple[int, int, int]:
    """Apply authored expedition XP and return same-session level energy reward."""
    before = account_level
    account_xp += award
    while account_xp >= account_level * step:
        account_xp -= account_level * step
        account_level += 1
    return account_level, account_xp, (account_level - before) * 100


def _promotion_completes_before_day_end(complete_at_ms: int, day_end_ms: int) -> bool:
    """Promotion completion is available only once its authored wait has elapsed."""
    return complete_at_ms < day_end_ms


def project_profile(snapshot: CatalogSnapshot, scenario: dict[str, Any], profile: dict[str, Any],
                    reference_rows: list[dict[str, Any]], safe_escape_probability: float,
                    reference: Path) -> dict[str, Any]:
    samples = [row for row in reference_rows if row["profile_id"] == profile["id"]]
    if not samples:
        raise InputError(f"No reference expeditions for profile {profile['id']}")
    mean_safe_xp = sum(float(row["safe_exit_xp"]) for row in samples) / len(samples)
    failure_samples = [row for row in samples if str(row.get("outcome_code", "")).upper() == "FAILED"]
    if not failure_samples:
        raise InputError(f"No observed failure expeditions for profile {profile['id']}")
    mean_failure_xp = sum(float(row["actual_xp"]) for row in failure_samples) / len(failure_samples)
    mean_kills = sum(float(row.get("monster_kills") or 0) for row in samples) / len(samples)
    mean_battles = sum(float(row.get("monster_battles") or 0) for row in samples) / len(samples)
    mean_eligible_kills = sum(float(row.get("reward_eligible_kills") or 0) for row in samples) / len(samples)
    mean_ungraded_stones = sum(float(row.get("ungraded_skill_stones") or 0) for row in samples) / len(samples)
    mean_reference_nondungeon_xp = sum(
        float(row.get("non_retention_component", 0) or 0)
        + float(row.get("pre_retention_resource_xp", 0) or 0)
        + float(row.get("pre_retention_non_monster_skill_stone_xp", 0) or 0)
        + float(row.get("pre_retention_other_item_xp", 0) or 0)
        for row in samples) / len(samples)
    observed_role_kills = _observed_role_kill_totals(samples)
    mean_retained_bp = sum(float(row.get("retained_bp") or 0) for row in failure_samples) / len(failure_samples)
    mean_safe_mana_gold = sum(float(row.get("pre_retention_mana_gold") or 0) for row in samples) / len(samples)
    party_reward = next((row for row in snapshot.rows("SettlementRewardData") if row.get("outcome") == "PARTY"), None)
    base_gold = int(party_reward.get("baseGold", 0) or 0) if isinstance(party_reward, dict) else 0
    retention_factor = safe_escape_probability + (1.0 - safe_escape_probability) * (mean_retained_bp / 10000.0)
    expected_gold_per_run = (mean_safe_mana_gold + base_gold) * retention_factor

    _, equipment_exp, grade_exp = _settlement_rules(snapshot)
    grade_rules = _grade_rules(snapshot)
    dungeons = _dungeons(snapshot)
    drop_kill_cap = _number_rule(snapshot, "NORMAL_DROP_KILL_CAP")
    projected_eligible_kills = min(float(drop_kill_cap), max(0.0, mean_eligible_kills))
    initial_state = _reference_initial_state(reference, profile["id"])
    power_context = _initial_power_context(initial_state)
    initial_equipment_power = sum(power_context["initial_slots"]["ARMOR"] + power_context["initial_slots"]["ACCESSORY"]) \
        + sum(row["power"] for row in power_context["weapons"])
    level_curve = _level_curve(snapshot)
    promotion_multipliers = _promotion_multipliers(snapshot)
    promotion_jobs = _promotion_jobs(snapshot)
    member_count = len((initial_state.get("characters") or {}).get("characters", [])) or 3
    energy_cap = _player_resource_rule(snapshot, "ENERGY_MAX")
    recharge_ms = _player_resource_rule(snapshot, "ENERGY_RECHARGE_INTERVAL_MS")
    energy_cost = _player_resource_rule(snapshot, "ENERGY_COST_PER_EXPEDITION")
    account_xp_award = _number_rule(snapshot, "EXPEDITION_SETTLEMENT_XP")
    account_step = _number_rule(snapshot, "EXPEDITION_LEVEL_XP_STEP")
    run_ms = int(round(float(scenario["timing"]["assumed_run_minutes"]) * MINUTE_MS))
    start_ms = int(scenario.get("start_utc_ms", 0))

    energy = float(energy_cap)
    recharge_credit_ms = 0
    previous_time = start_ms
    account_level, account_xp = 1, 0
    char_level, char_exp, char_overflow = 1, 0.0, 0.0
    promotion = 0
    career_levelups = 0
    stat_points_gained_total = 0
    growth_members = [dict(row) for row in power_context["growth_members"]]
    skill_distribution: dict[tuple[int, tuple[int, ...]], float] = {(0, (0, 0, 0, 0, 0)): 1.0}
    run_count = 0
    milestones: dict[str, Any] = {"level2": None, "level5": None, "level9": None, "level10": None}
    account_level_energy_total = 0
    playtime_ms = 0
    crystals = int(profile.get("initial_crystals", 0) or 0)
    exchange_rule = scenario.get("energy_exchange") or {}
    expected_equipment_counts: dict[tuple[str, str, float], float] = defaultdict(float)
    equipment_power = float(initial_equipment_power)
    dungeon_transitions = []
    previous_dungeon = None
    promotion_events = []
    active_promotion_job: dict[str, Any] | None = None
    materials: dict[str, float] = defaultdict(float)
    gold = 0.0
    max_promotion = max(promotion_multipliers)
    expected_xp_total = 0.0
    rows = []
    for day in range(int(scenario["horizon_days"])):
        if day in set(profile.get("absent_days", [])):
            continue
        current_time = start_ms + day * DAY_MS + _session_start_minute(profile) * MINUTE_MS
        day_end = start_ms + (day + 1) * DAY_MS
        if active_promotion_job is not None:
            complete_at = int(active_promotion_job["complete_at_ms"])
            if not _promotion_completes_before_day_end(complete_at, day_end):
                continue
            current_time = max(current_time, complete_at)
            previous_rank = promotion
            promotion += 1
            for member in growth_members:
                member["potential"] = min(100, int(member["potential"]) + _potential_gain(snapshot, int(member["potential"])))
            char_level = 1
            char_exp = char_overflow
            char_overflow = 0.0
            char_level, char_exp, char_overflow, overflow_levels = _apply_expected_character_xp(
                char_level, char_exp, char_overflow, promotion, 0.0, level_curve, promotion_multipliers)
            career_levelups += len(overflow_levels)
            stat_points_gained_total += _apply_level_stat_points(growth_members, len(overflow_levels))
            for resolved_level in overflow_levels:
                skill_distribution = _advance_skill_state(snapshot, skill_distribution, promotion, resolved_level)
            promotion_events.append({"kind": "PROMOTION_COMPLETE", "promotion_from": previous_rank,
                                     "promotion_to": promotion, "day": day + 1,
                                     "time_ms": current_time, "playtime_ms": playtime_ms,
                                     "overflow_levels": overflow_levels})
            active_promotion_job = None
        elapsed = max(0, current_time - previous_time)
        if energy < energy_cap:
            recharge_credit_ms += elapsed
            gained = recharge_credit_ms // recharge_ms
            if gained:
                energy = min(float(energy_cap), energy + gained)
                recharge_credit_ms -= gained * recharge_ms
                if energy >= energy_cap:
                    recharge_credit_ms = 0
        else:
            recharge_credit_ms = 0
        previous_time = current_time

        exchanges = 0
        if exchange_rule.get("enabled") is True:
            per_day = int(profile.get("energy_exchanges_per_day", 0) or 0)
            cost = int(exchange_rule.get("crystal_cost", 0) or 0)
            gain = int(exchange_rule.get("energy_gain", 0) or 0)
            if cost > 0 and gain > 0:
                exchanges = min(per_day, crystals // cost)
                crystals -= exchanges * cost
                energy += exchanges * gain

        session_runs = 0
        while _session_has_energy(energy, energy_cost):
                before_energy = energy
                energy -= energy_cost
                run_count += 1
                session_runs += 1

                # Level and gear power use the same source units as product matching power.
                stat_power = power_context["base_stat_power"] + stat_points_gained_total * 10
                slot_skill_power = _expected_slot_skill_power(skill_distribution) * member_count
                party_power = (stat_power + _unique_power(snapshot, promotion, member_count)
                               + slot_skill_power + equipment_power)
                dungeon_reason = "HIGHEST_RECOMMENDED_POWER"
                dungeon = _choose_dungeon(dungeons, party_power)
                if char_level >= 10 and promotion < max_promotion and active_promotion_job is None:
                    promotion_job = promotion_jobs.get(promotion)
                    material_dungeon = (_choose_material_farm_dungeon(
                        dungeons, party_power, materials, promotion_job, member_count)
                        if promotion_job is not None else None)
                    if material_dungeon is not None:
                        dungeon = material_dungeon
                        dungeon_reason = "PROMOTION_MATERIAL_DEFICIT"
                if previous_dungeon != dungeon["dungeon_id"]:
                    dungeon_transitions.append({"run": run_count, "day": day + 1,
                                                "playtime_ms": playtime_ms,
                                                "dungeon_id": dungeon["dungeon_id"], "grade": dungeon["grade"],
                                                "recommended_power": dungeon["recommended_power"],
                                                "party_power": round(party_power, 3),
                                                "reason": dungeon_reason})
                    previous_dungeon = dungeon["dungeon_id"]
                normalized_grade = GRADE_ALIASES.get(dungeon["grade"].upper(), dungeon["grade"].upper())
                grade_rule = grade_rules[normalized_grade]
                loot_projection = _expected_dungeon_loot_projection(
                    snapshot, dungeon,
                    observed_reward_eligible_kills=projected_eligible_kills,
                    observed_monster_battles=mean_battles,
                    observed_role_kills=observed_role_kills,
                    grade_exp=grade_exp,
                )
                equip_xp = projected_eligible_kills * grade_rule["equipment_chance"] \
                    * _mean_equipment_xp(snapshot, normalized_grade, equipment_exp)
                safe_xp = mean_reference_nondungeon_xp + loot_projection["expected_skill_stone_xp"] + equip_xp
                unsafe_xp = mean_failure_xp
                run_xp = _expected_run_xp(safe_xp, unsafe_xp, safe_escape_probability)
                expected_xp_total += run_xp

                # Every participating member receives the same expected settlement XP.
                # Growth uses the authored promotion multiplier and Lv10 overflow contract.
                char_level, char_exp, char_overflow, gained_levels = _apply_expected_character_xp(
                    char_level, char_exp, char_overflow, promotion, run_xp,
                    level_curve, promotion_multipliers)
                career_levelups += len(gained_levels)
                stat_points_gained_total += _apply_level_stat_points(growth_members, len(gained_levels))
                for resolved_level in gained_levels:
                    skill_distribution = _advance_skill_state(snapshot, skill_distribution, promotion, resolved_level)
                for reached_level in gained_levels:
                    key = f"level{reached_level}"
                    if key in milestones and milestones[key] is None:
                        milestones[key] = {"run": run_count, "day": day + 1,
                                           "promotion": promotion,
                                           "time_ms": current_time + run_ms,
                                           "playtime_ms": playtime_ms + run_ms}

                account_level, account_xp, granted = _advance_expedition_account_progression(
                    account_level, account_xp, award=account_xp_award, step=account_step)
                if granted:
                    energy += granted
                    account_level_energy_total += granted
                    if energy >= energy_cap:
                        recharge_credit_ms = 0

                expected_equipment_rolls = projected_eligible_kills * grade_rule["equipment_chance"] * retention_factor
                for drop in _equipment_drop_distribution(snapshot, normalized_grade):
                    expected_equipment_counts[(drop["slot"], drop["family"], drop["power"])] += \
                        expected_equipment_rolls * drop["probability"]
                equipment_power = _expected_equipment_power(power_context, expected_equipment_counts)

                for resource_id, full_retention_units in loot_projection["expected_materials"].items():
                    materials[resource_id] += full_retention_units * retention_factor

                # Mana-derived meso remains calibrated to the reference run. Promotion
                # materials above come from the target dungeon's authored monster table.
                gold += expected_gold_per_run

                promotion_started = None
                if char_level >= 10 and promotion < max_promotion and active_promotion_job is None:
                    job = promotion_jobs.get(promotion)
                    if job is not None:
                        needed_gold = job["gold_cost"] * member_count
                        needed_materials = {resource_id: amount * member_count
                                            for resource_id, amount in job["costs"].items()}
                        affordable = gold + 1e-9 >= needed_gold and all(
                            materials[resource_id] + 1e-9 >= amount
                            for resource_id, amount in needed_materials.items())
                        if affordable:
                            gold -= needed_gold
                            for resource_id, amount in needed_materials.items():
                                materials[resource_id] -= amount
                            complete_at = current_time + run_ms + int(job["duration_ms"])
                            promotion_started = {"kind": "PROMOTION_START", "promotion_from": promotion,
                                                 "promotion_to": promotion + 1, "day": day + 1,
                                                 "time_ms": current_time + run_ms,
                                                 "playtime_ms": playtime_ms + run_ms,
                                                 "complete_at_ms": complete_at,
                                                 "gold_cost_party": needed_gold,
                                                 "material_costs_party": needed_materials}
                            promotion_events.append(promotion_started)
                            active_promotion_job = {"complete_at_ms": complete_at}
                            if int(job["duration_ms"]) == 0:
                                previous_rank = promotion
                                promotion += 1
                                for member in growth_members:
                                    member["potential"] = min(100, int(member["potential"]) + _potential_gain(snapshot, int(member["potential"])))
                                char_level = 1
                                char_exp = char_overflow
                                char_overflow = 0.0
                                char_level, char_exp, char_overflow, overflow_levels = _apply_expected_character_xp(
                                    char_level, char_exp, char_overflow, promotion, 0.0,
                                    level_curve, promotion_multipliers)
                                career_levelups += len(overflow_levels)
                                stat_points_gained_total += _apply_level_stat_points(growth_members, len(overflow_levels))
                                for resolved_level in overflow_levels:
                                    skill_distribution = _advance_skill_state(snapshot, skill_distribution, promotion, resolved_level)
                                promotion_events.append({"kind": "PROMOTION_COMPLETE",
                                                         "promotion_from": previous_rank,
                                                         "promotion_to": promotion, "day": day + 1,
                                                         "time_ms": current_time + run_ms,
                                                         "playtime_ms": playtime_ms + run_ms,
                                                         "overflow_levels": overflow_levels})
                                active_promotion_job = None

                rows.append({
                    "profile_id": profile["id"], "run": run_count, "day": day + 1,
                    "session_run": session_runs, "time_ms": current_time + run_ms,
                    "playtime_ms": playtime_ms + run_ms,
                    "dungeon_id": dungeon["dungeon_id"], "dungeon_grade": dungeon["grade"],
                    "dungeon_reason": dungeon_reason,
                    "recommended_power": dungeon["recommended_power"], "party_power": round(party_power, 3),
                    "expected_character_xp": round(run_xp, 6), "safe_exit_xp": round(safe_xp, 6),
                    "unsafe_observed_failure_xp": round(unsafe_xp, 6),
                    "expected_monster_skill_stone_xp": round(loot_projection["expected_skill_stone_xp"], 6),
                    "expected_monster_drop_material_units": round(sum(loot_projection["expected_materials"].values()), 6),
                    "projected_reward_eligible_kills": round(loot_projection["source_kills"], 6),
                    "character_level": char_level, "character_exp": round(char_exp, 6),
                    "character_overflow_exp": round(char_overflow, 6), "promotion": promotion,
                    "expected_equipment_power": round(equipment_power, 3),
                    "expected_slot_skill_power_party": round(_expected_slot_skill_power(skill_distribution) * member_count, 3),
                    "expected_gold": round(gold, 3),
                    "energy_before": before_energy, "energy_after": energy,
                    "expedition_level": account_level, "expedition_xp": account_xp,
                    "level_energy_granted": granted,
                })
                current_time += run_ms
                playtime_ms += run_ms
                # Natural regeneration continues while the player is actively running expeditions.
                if energy < energy_cap:
                    recharge_credit_ms += run_ms
                    gained = recharge_credit_ms // recharge_ms
                    if gained:
                        energy = min(float(energy_cap), energy + gained)
                        recharge_credit_ms -= gained * recharge_ms
                        if energy >= energy_cap:
                            recharge_credit_ms = 0
                previous_time = current_time
                if active_promotion_job is not None:
                    break

    final_slot_skill_power = _expected_slot_skill_power(skill_distribution) * member_count
    final_stat_power = power_context["base_stat_power"] + stat_points_gained_total * 10
    final_party_power = (final_stat_power + _unique_power(snapshot, promotion, member_count)
                         + final_slot_skill_power + equipment_power)
    return {
        "profile_id": profile["id"], "reference_run_count": len(samples),
        "safe_escape_probability": safe_escape_probability,
        "mean_observed_failure_xp": mean_failure_xp, "reference_mean_safe_exit_xp": mean_safe_xp,
        "mean_expected_xp_per_run": round(
            _expected_run_xp(mean_safe_xp, mean_failure_xp, safe_escape_probability), 6),
        "projected_mean_expected_xp_per_run": round(expected_xp_total / run_count, 6) if run_count else 0.0,
        "mean_monster_battles": mean_battles, "mean_reward_eligible_kills": mean_eligible_kills,
        "projected_reward_eligible_kills_per_run": projected_eligible_kills,
        "mean_monster_kills": mean_kills, "projected_runs": run_count,
        "mean_ungraded_skill_stones": mean_ungraded_stones,
        "final_character_level": char_level, "final_character_exp": round(char_exp, 6),
        "final_character_overflow_exp": round(char_overflow, 6), "final_promotion": promotion,
        "career_levelups_per_character": career_levelups,
        "stat_points_gained_party": stat_points_gained_total,
        "final_expected_slot_skill_power_party": round(final_slot_skill_power, 3),
        "final_member_ability_potential": [{"character_id": row["character_id"],
                                             "ability": row["ability"], "potential": row["potential"]}
                                            for row in growth_members],
        "first_level2": milestones["level2"], "first_level5": milestones["level5"],
        "first_level9": milestones["level9"], "first_level10": milestones["level10"],
        "final_expedition_level": account_level, "final_expedition_xp": account_xp,
        "final_energy": energy, "level_energy_granted_total": account_level_energy_total,
        "remaining_crystals": crystals, "total_playtime_ms": playtime_ms,
        "total_playtime_minutes": round(playtime_ms / MINUTE_MS, 3),
        "total_playtime_hours": round(playtime_ms / (60 * MINUTE_MS), 3),
        "initial_party_power": round(power_context["base_stat_power"] + power_context["unique_power"] + initial_equipment_power, 3),
        "final_party_power": round(final_party_power, 3),
        "final_expected_equipment_power": round(equipment_power, 3),
        "final_expected_gold": round(gold, 3),
        "final_expected_materials": {key: round(value, 3) for key, value in sorted(materials.items())},
        "dungeon_transitions": dungeon_transitions,
        "promotion_material_detours": [row for row in dungeon_transitions
                                       if row.get("reason") == "PROMOTION_MATERIAL_DEFICIT"],
        "promotion_events": promotion_events,
        "promotion_projection": "THREE_MEMBER_EXPECTED_COST_PARALLEL_DURATION_MODEL",
        "run_rows": rows,
    }


def run_good_player_model(snapshot: CatalogSnapshot, scenario_source: dict[str, Any], reference: Path,
                          output: Path, safe_escape_probability: float = 0.8) -> dict[str, Any]:
    if not math.isfinite(safe_escape_probability) or not 0 <= safe_escape_probability <= 1:
        raise InputError("safe_escape_probability must be within 0..1")
    scenario = validate_scenario(scenario_source, snapshot)
    snapshot.verify()
    reference_rows = build_reference_rows(snapshot, reference, safe_escape_probability)
    profiles = [project_profile(snapshot, scenario, profile, reference_rows, safe_escape_probability, reference)
                for profile in scenario["profiles"]]
    report = {
        "schema_version": 1,
        "status": "GOOD_PLAYER_EXPECTED_VALUE_MODEL",
        "snapshot_id": snapshot.snapshot_id,
        "reference_cohort": str(reference.resolve()),
        "scenario_id": scenario.get("id"),
        "safe_escape_probability": safe_escape_probability,
        "assumption": "GOOD_PLAYER_CONTENT_SIZING_ASSUMPTION",
        "safe_escape_outcome": "100_PERCENT_RETENTION",
        "unsafe_outcome": "REFERENCE_SETTLEMENT_OBSERVED_FAILURE",
        "injury_downtime_modelled": False,
        "combat_replayed_per_projection_run": False,
        "source_reward_numbers_invented": False,
        "notes": [
            "Monster hunting yield comes from actual runtime reference expeditions before retention.",
            "The 80% safe-exit assumption changes retention only; it does not fabricate kills or drops.",
            "Target-dungeon monster drops use DungeonMonsterPoolData weights plus MonsterDropData chance/quantity/grade gates while preserving the observed reference battle and reward-eligible-kill budget; event-only MonsterEncounterPoolData is not extrapolated across dungeons.",
            "The unsafe 20% branch uses the observed failed-reference XP expectation directly instead of scaling each target dungeon's safe-exit XP.",
            "Skill stones whose carried item grade is empty use the product's lowest settlement-grade fallback (LOW, currently 60 XP).",
            "Login-window duration is ignored: each play session spends all currently available energy, including same-session +100 expedition-level rewards.",
            "Equipment upgrades use the authored normal-equipment chance, slot/level weights and EquipmentCatalogData powerScore as an expected-inventory approximation.",
            "Before every run, the model selects the highest-recommended-power enabled dungeon that the current expected party power meets.",
            "General slot-skill matching power is included as an expected-value projection using authored slot unlocks, level offer chance/fail-streak rules, and the conservative minimum offered grade.",
            "Promotion costs use three members' authored gold/material requirements; competent-player scheduling assumes the three member jobs share one authored duration in parallel.",
            "Promotion resets level but preserves accumulated stat growth, increases unique-skill matching power, and consumes bounded Lv10 overflow on completion.",
        ],
        "profiles": [{k: v for k, v in row.items() if k != "run_rows"} for row in profiles],
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "good_player_report.json", report)
    write_csv(output / "reference_runs.csv", reference_rows)
    write_csv(output / "profile_summary.csv", report["profiles"])
    write_csv(output / "progression_timeline.csv", [run for profile in profiles for run in profile["run_rows"]])
    return report
