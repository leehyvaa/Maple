"""Fast expected-value content sizing for a competent player.

This model intentionally does not replay combat or mutate product state.  It
uses source-authored XP tables plus activity receipts observed from real
runtime expeditions (legacy snapshots retain cargo XP), then applies an explicit safe-escape probability. Its
purpose is content-length planning, not certification of the automatic AI.
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .catalog_snapshot import CatalogSnapshot, InputError, read_json, write_json
from .cohort_runner import file_hash, iter_account_events, verify_commit
from .report import write_csv
from .scenario_schema import validate_scenario


DAY_MS = 86_400_000
MINUTE_MS = 60_000
GAME_DAY_OFFSET_MS = 18_000_000
GRADE_ALIASES = {"LOWER": "LOW", "INTERMEDIATE": "MID", "UPPER": "HIGH", "HIGHEST": "TOP"}


def _uses_activity_xp(snapshot: CatalogSnapshot) -> bool:
    rows = snapshot.rows("SettlementProgressionGradeData")
    return bool(rows and "miningExpMin" in rows[0])


def _expected_activity_xp(snapshot: CatalogSnapshot, dungeon: dict[str, Any], samples: list[dict[str, Any]],
                          retained: bool = False) -> float:
    """Reweight observed activity counts; never infer experience from recovered cargo."""
    grade = GRADE_ALIASES.get(dungeon["grade"].upper(), dungeon["grade"].upper())
    monsters = {row["monsterId"]: row for row in snapshot.rows("MonsterFullData")}
    pool = [row for row in snapshot.rows("DungeonMonsterPoolData") if row["dungeonId"] == dungeon["dungeon_id"]]
    role_values = {}
    for role in ("NORMAL", "ELITE"):
        choices = [row for row in pool if row["monsterRole"] == role]
        weight = sum(float(row["weight"]) for row in choices)
        role_values[role] = sum(float(row["weight"]) * int(monsters[row["monsterId"]]["experience" + grade])
                                for row in choices) / weight if weight else 0
    grades = {row["grade"]: row for row in snapshot.rows("SettlementProgressionGradeData")}
    dungeon_grades = {row["dungeonId"]: GRADE_ALIASES.get(row["grade"], row["grade"])
                      for row in snapshot.rows("DungeonCatalogData")}
    target = grades[grade]
    total = 0.0
    for sample in samples:
        source = grades[dungeon_grades[sample["dungeon_id"]]]
        mining_scale = (int(target["miningExpMin"]) + int(target["miningExpMax"])) / max(
            1, int(source["miningExpMin"]) + int(source["miningExpMax"]))
        boss_scale = int(target["bossExpStandard"]) / max(1, int(source["bossExpStandard"]))
        xp = (float(sample.get("normal_kills", 0)) * role_values["NORMAL"]
              + float(sample.get("elite_kills", 0)) * role_values["ELITE"]
              + float(sample.get("mining_xp", 0)) * mining_scale
              + float(sample.get("boss_xp", 0)) * boss_scale)
        total += xp * (float(sample["retained_bp"]) / 10000 if retained else 1)
    return total / max(1, len(samples))


def _settlement_rules(snapshot: CatalogSnapshot) -> tuple[dict[str, int], list[int], dict[str, int]]:
    if _uses_activity_xp(snapshot):
        return {}, [0] * 10, {"": 0, "LOW": 0, "MID": 0, "HIGH": 0, "TOP": 0}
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


def _json_rule(snapshot: CatalogSnapshot, rule_id: str) -> Any:
    for row in snapshot.rows("SettlementRuleData"):
        if row.get("ruleId") == rule_id:
            return json.loads(row.get("jsonValue") or "null")
    return None


def _boss_essence_model(snapshot: CatalogSnapshot, dungeon: dict[str, Any]) -> tuple[str, float]:
    """Mirror SettlementRewardPolicyLogic.AppendBossEssenceDrop for the dungeon's own grade and theme.

    Returns the essence template and expected units per defeated normal boss (quantity plus
    bonus chance).  Essences are boss-only, so MonsterDropData never carries them.
    """
    grade = str(dungeon.get("grade", "")).upper()
    theme = str(dungeon.get("theme", "")).upper()
    rule = (_json_rule(snapshot, "BOSS_ESSENCE_DROP") or {}).get("BOSS")
    if not rule:
        return "", 0.0
    for row in snapshot.rows("SettlementProgressionGradeData"):
        aliases = {str(row.get("grade", "")).upper(), *[a.upper() for a in str(row.get("aliasesCsv", "")).split(",") if a]}
        if grade not in aliases:
            continue
        items = json.loads(row.get("bossEssenceItemsJson") or "{}")
        template_id = str(items.get(theme, ""))
        if not template_id:
            return "", 0.0
        units = float(rule.get("quantity", 1) or 1) + max(0, int(rule.get("bonusChanceBp", 0) or 0)) / 10000.0
        return template_id, units
    return "", 0.0


def _theme_drop_multiplier(snapshot: CatalogSnapshot, dungeon: dict[str, Any]) -> float:
    """THEME_DROP_RATE_BP multiplier applied at runtime to skill-stone and per-kill equipment chances."""
    table = _json_rule(snapshot, "THEME_DROP_RATE_BP") or {}
    return max(0, int(table.get(str(dungeon.get("theme", "")).upper(), 10000) or 10000)) / 10000.0


def _level_curve(snapshot: CatalogSnapshot) -> dict[int, int]:
    result = {int(row["level"]): int(row["requiredExp"]) for row in snapshot.rows("LevelGrowthData")}
    if (not result or max(result) < 10 or result.get(max(result)) != 0
            or sorted(result) != list(range(1, max(result) + 1))):
        raise InputError("LevelGrowthData does not expose a contiguous Lv1..max curve")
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


def _exploration_numeric_rule(snapshot: CatalogSnapshot, rule_id: str) -> int:
    for row in snapshot.rows("ExplorationNumericRuleData"):
        if row.get("ruleId") == rule_id:
            return int(row["value"])
    raise InputError(f"Missing ExplorationNumericRuleData rule {rule_id}")


def _commerce_rule(snapshot: CatalogSnapshot, rule_id: str) -> int:
    for row in snapshot.rows("CommerceRuleData"):
        if row.get("ruleId") == rule_id:
            return int(row["integerValue"])
    raise InputError(f"Missing CommerceRuleData rule {rule_id}")


def _monthly_pass_terms(snapshot: CatalogSnapshot) -> dict[str, int]:
    product = next((row for row in snapshot.rows("ShopProductData")
                    if row.get("productId") == "CASH_MONTHLY_PASS"
                    and str(row.get("enabled", "true")).lower() == "true"
                    and row.get("grantKind") == "MONTHLY"), None)
    if product is None:
        raise InputError("monthly_pass profile requires enabled CASH_MONTHLY_PASS")
    duration_ms = int(product.get("grantDurationMs", 0) or 0)
    if duration_ms <= 0:
        raise InputError("CASH_MONTHLY_PASS must have positive grantDurationMs")
    return {
        "duration_ms": duration_ms,
        "daily_crystals": _commerce_rule(snapshot, "MONTHLY_DAILY_CRYSTAL_QUANTITY"),
        "meso_multiplier_bp": _commerce_rule(snapshot, "MONTHLY_MESO_MULTIPLIER_BP"),
    }


def _game_day_index(now_ms: int) -> int:
    # Mirrors UtcSchedulePolicyLogic.GetGameDayIndex for Unix-epoch timestamps.
    return (max(0, int(now_ms)) + GAME_DAY_OFFSET_MS) // DAY_MS


def _apply_monthly_daily_grant(balance: int, now_ms: int, expires_at_ms: int,
                               last_grant_day: int, daily_quantity: int) -> tuple[int, int, int]:
    day = _game_day_index(now_ms)
    if int(expires_at_ms) <= int(now_ms) or last_grant_day >= day:
        return balance, last_grant_day, 0
    quantity = max(0, int(daily_quantity))
    return balance + quantity, day, quantity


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
    receipt = xp_sources.get("experienceSettlement") or {}
    if receipt.get("ruleVersion") == "dungeon-activity-xp-v1":
        total = int(receipt["accumulated"])
        granted = int(receipt["granted"])
        if granted != total * int(receipt["retainedBp"]) // 10000 or granted != int(terminal["expPerCharacter"]):
            raise InputError("활동 경험치 누적값과 탈출 정산값이 일치하지 않습니다")
        return {"actual_xp": granted, "safe_exit_xp": total, "retained_bp": receipt["retainedBp"],
                "mining_xp": int(receipt["mining"]), "monster_xp": int(receipt["monster"]),
                "boss_xp": int(receipt["boss"]), "non_retention_component": 0,
                "pre_retention_resource_xp": 0, "pre_retention_equipment_xp": 0,
                "pre_retention_skill_stone_xp": 0, "ungraded_skill_stones": 0,
                "experience_rule": "dungeon-activity-xp-v1"}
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


def _player_won_battle_kill_counts(terminal: dict[str, Any]) -> list[int]:
    result = []
    trace = terminal.get("battleTrace") if isinstance(terminal.get("battleTrace"), list) else []
    for row in trace:
        if not isinstance(row, dict) or row.get("isPlayerParty") is not True:
            continue
        if str(row.get("winner", "")).upper() != "PARTY":
            continue
        defeated = row.get("defeatedMonsterIds")
        if isinstance(defeated, list):
            count = sum(1 for monster_id in defeated if isinstance(monster_id, str) and monster_id)
            if count > 0:
                result.append(count)
    return result


def _infer_repeat_battle_count(terminal: dict[str, Any]) -> float:
    """Infer repeated wins from exact replay kill groups; use an observed-ratio fallback only if ambiguous."""
    counts = _player_won_battle_kill_counts(terminal)
    wins = max(0, int(terminal.get("playerMonsterBattleWins", len(counts)) or 0))
    repeat_kills = max(0, int(terminal.get("playerRepeatMonsterKills", 0) or 0))
    total_kills = max(0, int(terminal.get("playerMonsterKills", sum(counts)) or 0))
    if repeat_kills <= 0 or wins <= 0:
        return 0.0
    if total_kills > 0 and repeat_kills >= total_kills:
        return float(wins)
    # Each authored repeat flag belongs to a whole monster battle, so solve against
    # the real per-battle defeated groups exported by the replay fallback.
    possibilities: dict[int, set[int]] = {0: {0}}
    for count in counts:
        updated = {key: set(value) for key, value in possibilities.items()}
        for subtotal, battle_counts in possibilities.items():
            key = subtotal + count
            if key <= repeat_kills:
                updated.setdefault(key, set()).update(value + 1 for value in battle_counts)
        possibilities = updated
    exact = possibilities.get(repeat_kills, set())
    if len(exact) == 1:
        return float(next(iter(exact)))
    # Ambiguous/truncated traces stay grounded in the observed repeat-kill share.
    return float(wins) * repeat_kills / max(1, total_kills)


def _split_battle_resource_units(snapshot: CatalogSnapshot, total_units: int) -> dict[str, float]:
    resource_ids = ("low_mana_stone", "mid_mana_stone", "high_mana_stone")
    weights = (
        _exploration_numeric_rule(snapshot, "MANUAL_ITEM_BATTLE_LOW_MANA_WEIGHT_BP"),
        _exploration_numeric_rule(snapshot, "MANUAL_ITEM_BATTLE_MID_MANA_WEIGHT_BP"),
        _exploration_numeric_rule(snapshot, "MANUAL_ITEM_BATTLE_HIGH_MANA_WEIGHT_BP"),
    )
    total_weight = sum(weights)
    if total_weight <= 0:
        raise InputError("Manual battle mana weights must be positive")
    units = max(0, int(total_units))
    floors = [units * weight // total_weight for weight in weights]
    remainders = [units * weight % total_weight for weight in weights]
    remaining = units - sum(floors)
    # Product SplitBattleResourceUnits says exact ties favor rarer stones.
    order = sorted(range(len(resource_ids)), key=lambda index: (remainders[index], index), reverse=True)
    for index in order[:remaining]:
        floors[index] += 1
    return {resource_id: float(quantity) for resource_id, quantity in zip(resource_ids, floors)}


def _battle_resource_bundle(snapshot: CatalogSnapshot, reward_bp: int) -> dict[str, float]:
    full_bp = _exploration_numeric_rule(snapshot, "MANUAL_BP_FULL")
    min_units = _exploration_numeric_rule(snapshot, "MANUAL_MIN_REWARD_UNITS")
    base_units = _exploration_numeric_rule(snapshot, "MANUAL_ITEM_REWARD_UNITS_PER_ELIGIBLE_NODE")
    total_units = max(min_units, math.floor(base_units * max(0, int(reward_bp)) / max(1, full_bp)))
    return _split_battle_resource_units(snapshot, total_units)


# ManualRewardSummaryDomainLogic.BuildMiningResourceBundleWithDungeon: ORE mining mana by dungeon gradeOrder.
# Chances scale with floor(stageRewardBp x (1 - obstacle penalty)) / full; guaranteed quantities do not.
MINING_MANA = {
    1: (("low_mana_stone", 3, 5000), ("mid_mana_stone", 0, 500)),
    2: (("mid_mana_stone", 2, 0), ("low_mana_stone", 1, 5000), ("high_mana_stone", 0, 200)),
    3: (("mid_mana_stone", 4, 5000), ("high_mana_stone", 0, 500)),
    4: (("high_mana_stone", 1, 0), ("mid_mana_stone", 1, 0), ("high_mana_stone", 0, 1000)),
}
MINING_STAGE_FIELDS = {1: "stage1RewardBp", 2: "stage2RewardBp", 3: "stage3RewardBp"}


def _uses_individual_mana_drops(snapshot: CatalogSnapshot) -> bool:
    """The 2026-09-29 economy adds the battle-bundle drop chance with the individual-drop and mining tables.
    Individual drops read SettlementRuleData.MONSTER_MANA_DROP_BY_TIER; a snapshot without it is rejected."""
    return any(row.get("ruleId") == "MANUAL_ITEM_BATTLE_MANA_DROP_CHANCE_BP"
               for row in snapshot.rows("ExplorationNumericRuleData"))


def _table_expectation(table, ratio_bp: int, full_bp: int) -> dict[str, float]:
    result: dict[str, float] = defaultdict(float)
    if ratio_bp <= 0:
        return result
    for resource_id, guaranteed, chance_bp in table:
        # Lua: roll < math.floor(chance x ratio), roll uniform in [0, full).
        chance = min(full_bp, math.floor(chance_bp * ratio_bp / full_bp)) / full_bp
        result[resource_id] += guaranteed + chance
    return result


def _monster_mana_tiers(snapshot: CatalogSnapshot) -> dict[int, tuple]:
    """SettlementRuleData.MONSTER_MANA_DROP_BY_TIER: tier -> ((resource, guaranteed, chance bp), ...)."""
    raw = _settlement_json_rule(snapshot, "MONSTER_MANA_DROP_BY_TIER")
    return {int(tier): tuple((str(row["resourceId"]), int(row["quantity"]), int(row["chanceBp"])) for row in rows)
            for tier, rows in raw.items()}


def _monster_mana_tier(source_grade_order: int, dungeon_grade_order: int, role: str) -> int:
    """ManaStoneGradeUpDropPolicyLogic.ResolveMonsterManaTier: the monster's own grade, and an elite node is
    worth one grade above the dungeon (its species is a normal monster one dungeon grade up)."""
    node_tier = int(dungeon_grade_order) + (1 if str(role).upper() == "ELITE" else 0)
    return max(1, int(source_grade_order or 1), node_tier)


def _monster_mana_per_kill(tiers: dict[int, tuple], tier: int, reward_bp: int, full_bp: int) -> dict[str, float]:
    while tier > 1 and tier not in tiers:
        tier -= 1
    return dict(_table_expectation(tiers.get(tier, ()), min(full_bp, max(0, int(reward_bp))), full_bp))


def _role_monster_mana_per_kill(snapshot: CatalogSnapshot, dungeon: dict[str, Any], role: str, reward_bp: int,
                                full_bp: int, tiers: dict[int, tuple]) -> dict[str, float]:
    """Pool-weighted per-kill mana of one encounter role in the target dungeon."""
    grade_order = int(dungeon["grade_order"])
    monsters = {str(row.get("monsterId", "")): row for row in snapshot.rows("MonsterFullData")}
    role_pool = [row for row in snapshot.rows("DungeonMonsterPoolData")
                 if str(row.get("dungeonId", "")) == dungeon["dungeon_id"]
                 and str(row.get("monsterRole", "")).upper() == role and int(row.get("weight", 0) or 0) > 0]
    weights = [(int(row["weight"]), int((monsters.get(str(row["monsterId"])) or {}).get("sourceGradeOrder", 0)
                                        or grade_order)) for row in role_pool] or [(1, grade_order)]
    total_weight = sum(weight for weight, _ in weights)
    result: dict[str, float] = defaultdict(float)
    for weight, source_order in weights:
        tier = _monster_mana_tier(source_order, grade_order, role)
        for resource_id, quantity in _monster_mana_per_kill(tiers, tier, reward_bp, full_bp).items():
            result[resource_id] += weight / total_weight * quantity
    return dict(result)


def _mining_grade_rule(snapshot: CatalogSnapshot, grade_order: int) -> dict[str, Any]:
    rows = sorted(snapshot.rows("ExplorationGradeRuleData"), key=lambda row: str(row.get("gradeId", "")))
    by_id = {str(row.get("gradeId", "")).upper(): row for row in rows}
    grade_id = {1: "LOWER", 2: "MIDDLE", 3: "UPPER", 4: "HIGHEST"}[max(1, min(4, int(grade_order)))]
    if grade_id not in by_id:
        raise InputError(f"ExplorationGradeRuleData lacks {grade_id}")
    return by_id[grade_id]


def _expected_mining_mana(snapshot: CatalogSnapshot, grade_order: int, stage_share: dict[int, float]) -> dict[str, float]:
    """Expected mana of one completed ORE mining activity (no obstacle penalty) over the declared stage mix."""
    full_bp = _exploration_numeric_rule(snapshot, "MANUAL_BP_FULL")
    rule = _mining_grade_rule(snapshot, grade_order)
    table = MINING_MANA[max(1, min(4, int(grade_order)))]
    result: dict[str, float] = defaultdict(float)
    for stage, share in stage_share.items():
        stage_bp = int(rule[MINING_STAGE_FIELDS[max(1, min(3, int(stage)))]])
        for resource_id, quantity in _table_expectation(table, stage_bp, full_bp).items():
            result[resource_id] += share * quantity
    return dict(result)


def _mining_plan(ev: dict[str, Any], profile_ev: dict[str, Any]) -> dict[str, Any] | None:
    """Declared human ORE mining per run (the MONSTER_HUNT reference AI does not mine)."""
    mining = ev.get("mining")
    if not mining:
        return None
    activities = float(profile_ev.get("mining_activities_per_run", mining["activities_per_run"]))
    shares = {int(stage): float(share) for stage, share in (mining.get("stage_share") or {"1": 1.0}).items()}
    return {"activities_per_run": activities, "stage_share": shares,
            "score_fraction": float(mining.get("score_fraction", 1.0)),
            "seconds_per_activity": float(mining.get("seconds_per_activity", 0.0))}


def _expected_mining_xp(snapshot: CatalogSnapshot, dungeon: dict[str, Any], score_fraction: float) -> float:
    """DungeonExperienceLogic.RecordMining: uniform miningExpMin..Max x (1 + min(2000, maxBonusBp) x score)."""
    grade = GRADE_ALIASES.get(dungeon["grade"].upper(), dungeon["grade"].upper())
    row = {r["grade"]: r for r in snapshot.rows("SettlementProgressionGradeData")}[grade]
    base = (int(row["miningExpMin"]) + int(row["miningExpMax"])) / 2.0
    bonus_bp = min(2000, int(row["miningExpMaxBonusBp"])) * max(0.0, min(1.0, score_fraction))
    return base * (10000 + bonus_bp) / 10000


def _expected_target_mana_resources(snapshot: CatalogSnapshot, dungeon: dict[str, Any], *,
                                    observed_full_reward_battles: float,
                                    observed_repeat_battles: float,
                                    observed_reward_eligible_kills: float,
                                    observed_role_kills: dict[str, float],
                                    observed_repeat_kills: float = 0.0,
                                    mining: dict[str, Any] | None = None,
                                    by_source: dict[str, dict[str, float]] | None = None) -> dict[str, float]:
    """Project authored battle mana to a target dungeon without copying LOW_FOREST cargo.

    by_source (optional) receives the split into battle_bundle / monster / mining."""
    full_bp = _exploration_numeric_rule(snapshot, "MANUAL_BP_FULL")
    repeat_bp = _exploration_numeric_rule(snapshot, "MANUAL_MONSTER_REPEAT_REWARD_BP")
    individual = _uses_individual_mana_drops(snapshot)
    parts: dict[str, dict[str, float]] = {"battle_bundle": defaultdict(float), "monster": defaultdict(float),
                                          "mining": defaultdict(float)}
    # ManualRewardSummaryDomainLogic.RollBattleManaDrop gates the per-battle bundle (0 since 2026-09-29).
    bundle_chance = (min(full_bp, max(0, _exploration_numeric_rule(snapshot, "MANUAL_ITEM_BATTLE_MANA_DROP_CHANCE_BP")))
                     / full_bp if individual else 1.0)
    if bundle_chance > 0:
        for resource_id, quantity in _battle_resource_bundle(snapshot, full_bp).items():
            parts["battle_bundle"][resource_id] += bundle_chance * max(0.0, observed_full_reward_battles) * quantity
        for resource_id, quantity in _battle_resource_bundle(snapshot, repeat_bp).items():
            parts["battle_bundle"][resource_id] += bundle_chance * max(0.0, observed_repeat_battles) * quantity

    pool = [row for row in snapshot.rows("DungeonMonsterPoolData")
            if str(row.get("dungeonId", "")) == dungeon["dungeon_id"]]
    monsters = {str(row.get("monsterId", "")): row for row in snapshot.rows("MonsterFullData")}
    role_total = sum(max(0.0, float(value)) for value in observed_role_kills.values())
    role_shares = {role: max(0.0, float(value)) / role_total for role, value in observed_role_kills.items()} \
        if role_total > 0 else {"NORMAL": 1.0}
    if individual:
        # Every monster of a won battle rolls its tier table (own grade; elite node = dungeon grade + 1);
        # repeat battles scale the chances.
        tiers = _monster_mana_tiers(snapshot)
        kills_by_bp = ((full_bp, max(0.0, observed_reward_eligible_kills)), (repeat_bp, max(0.0, observed_repeat_kills)))
        for role, role_share in role_shares.items():
            for reward_bp, kills in kills_by_bp:
                for resource_id, quantity in _role_monster_mana_per_kill(
                        snapshot, dungeon, role, reward_bp, full_bp, tiers).items():
                    parts["monster"][resource_id] += kills * role_share * quantity
        if mining and mining["activities_per_run"] > 0:
            for resource_id, quantity in _expected_mining_mana(
                    snapshot, int(dungeon["grade_order"]), mining["stage_share"]).items():
                parts["mining"][resource_id] += mining["activities_per_run"] * quantity
    else:
        grade_up_chance = _exploration_numeric_rule(snapshot, "MANA_STONE_GRADE_UP_DROP_CHANCE_BP") / max(1, full_bp)
        for role, role_share in role_shares.items():
            role_pool = [row for row in pool if str(row.get("monsterRole", "")).upper() == role]
            if not role_pool or role_share <= 0:
                continue
            pool_weight = sum(max(0, int(row.get("weight", 0) or 0)) for row in role_pool)
            if pool_weight <= 0:
                continue
            for row in role_pool:
                weight = max(0, int(row.get("weight", 0) or 0)) / pool_weight
                monster = monsters.get(str(row.get("monsterId", ""))) or {}
                grade_order = int(monster.get("sourceGradeOrder", 0) or 0)
                resource_id = "mid_mana_stone" if grade_order == 1 else "high_mana_stone" if grade_order == 2 else ""
                if resource_id:
                    parts["monster"][resource_id] += (max(0.0, observed_reward_eligible_kills)
                                                      * role_share * weight * grade_up_chance)
    result: dict[str, float] = defaultdict(float)
    for source, resources in parts.items():
        for resource_id, quantity in resources.items():
            result[resource_id] += quantity
        if by_source is not None:
            by_source[source] = dict(resources)
    return dict(result)


def _validated_reference_manifest(reference: Path) -> dict[str, Any]:
    manifest_path = reference / "cohort_manifest.json"
    if not manifest_path.is_file():
        raise InputError("Good-player reference must be a completed cohort directory")
    manifest = read_json(manifest_path)
    if manifest.get("status") != "COMPLETE_WITH_DECLARED_ASSUMPTIONS":
        raise InputError("Good-player reference cohort must be complete")
    jobs = manifest.get("jobs")
    committed = manifest.get("committed")
    if not isinstance(jobs, list) or not jobs or not isinstance(committed, dict):
        raise InputError("Reference cohort must contain planned jobs and committed shards")
    for job in jobs:
        if not isinstance(job, dict) or not isinstance(job.get("job_id"), str) or not job["job_id"]:
            raise InputError("Reference cohort contains an invalid planned job")
        descriptor = committed.get(job["job_id"])
        if not isinstance(descriptor, dict):
            raise InputError("Reference cohort has an uncommitted planned account")
        directory = descriptor.get("directory")
        files = descriptor.get("files")
        event_count = descriptor.get("event_count")
        if not isinstance(directory, str) or not directory.strip():
            raise InputError("Reference cohort committed shard requires a directory")
        if not isinstance(files, dict) or any(
                not isinstance(files.get(name), str) or not files[name].strip()
                for name in ("account.json", "events.jsonl.gz")):
            raise InputError("Reference cohort committed shard requires account and event hashes")
        if isinstance(event_count, bool) or not isinstance(event_count, int) or event_count < 0:
            raise InputError("Reference cohort committed shard requires a nonnegative event_count")
        verify_commit(reference, descriptor)
    return manifest


def _reference_manifest_identity(reference: Path) -> tuple[dict[str, Any], str]:
    manifest_path = reference / "cohort_manifest.json"
    if not manifest_path.is_file():
        raise InputError("Good-player reference must be a completed cohort directory")
    manifest_hash = file_hash(manifest_path)
    manifest = _validated_reference_manifest(reference)
    if not manifest_path.is_file() or file_hash(manifest_path) != manifest_hash:
        raise InputError("Reference cohort manifest changed during validation")
    return manifest, manifest_hash


def _verify_reference_unchanged(reference: Path, expected_manifest_hash: str) -> dict[str, Any]:
    manifest_path = reference / "cohort_manifest.json"
    if not manifest_path.is_file() or file_hash(manifest_path) != expected_manifest_hash:
        raise InputError("Reference cohort manifest changed during projection")
    manifest = _validated_reference_manifest(reference)
    if not manifest_path.is_file() or file_hash(manifest_path) != expected_manifest_hash:
        raise InputError("Reference cohort manifest changed during projection")
    return manifest


def _iter_reference_expeditions(reference: Path, manifest: dict[str, Any] | None = None):
    manifest = manifest if manifest is not None else _validated_reference_manifest(reference)
    for job in manifest["jobs"]:
        descriptor = manifest["committed"][job["job_id"]]
        for event in iter_account_events(reference, descriptor):
            if event.get("kind") == "EXPEDITION" and event.get("delta") == 1:
                yield job, event


def build_reference_rows(snapshot: CatalogSnapshot, reference: Path, safe_escape_probability: float,
                         reference_manifest: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    reference_manifest = reference_manifest if reference_manifest is not None else _validated_reference_manifest(reference)
    if _uses_activity_xp(snapshot):
        if reference_manifest.get("contract", {}).get("snapshot_id") != snapshot.snapshot_id:
            raise InputError("활동 경험치 기준 자료와 현재 DB가 다릅니다. 변경한 DB로 실제 탐험 기준 자료를 다시 생성하세요.")
    resource_weights, equipment_exp, grade_exp = _settlement_rules(snapshot)
    mana_rates = {str(k): int(v) for k, v in _settlement_json_rule(snapshot, "MANA_STONE_EXCHANGE_RATES").items()}
    rows = []
    for job, event in _iter_reference_expeditions(reference, reference_manifest):
        details = event.get("details") if isinstance(event.get("details"), dict) else {}
        terminal = details.get("terminal") if isinstance(details.get("terminal"), dict) else {}
        result = details.get("result") if isinstance(details.get("result"), dict) else {}
        if not terminal and result.get("code") == "EPHEMERAL_ABANDONED_ON_DISCONNECT":
            # EPHEMERAL_RUN_V1: a run still in progress at logout is abandoned by the product.
            # It spent entry energy but has no terminal hunt sample to project.
            continue
        if _uses_activity_xp(snapshot) and (terminal.get("xpCargoSources", {}).get("experienceSettlement", {})
                                         .get("ruleVersion") != "dungeon-activity-xp-v1"):
            raise InputError("이전 전리품 환산 방식의 결과입니다. 활동 경험치 방식으로 기준 시뮬레이션을 다시 실행하세요.")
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
        repeat_battles = _infer_repeat_battle_count(terminal)
        monster_battle_wins = max(0, int(terminal.get("playerMonsterBattleWins", 0) or 0))
        applied_keys = ((xp_sources.get("dungeonExperience") or {}).get("appliedKeys")) or {}
        mining_activities = sum(1 for key in applied_keys if str(key).startswith("mining:"))
        rows.append({
            "job_id": job["job_id"], "profile_id": job["profile_id"], "replica": job["replica"],
            "dungeon_id": dungeon_id,
            "outcome_code": terminal.get("outcomeCode"), "exit_code": terminal.get("exitCode"),
            "monster_battles": terminal.get("playerMonsterBattleCount"),
            "monster_battle_wins": monster_battle_wins,
            "monster_kills": terminal.get("playerMonsterKills"),
            "reward_eligible_kills": terminal.get("playerRewardEligibleMonsterKills"),
            "repeat_kills": terminal.get("playerRepeatMonsterKills"),
            "full_reward_battles": max(0.0, monster_battle_wins - repeat_battles),
            "repeat_battles": repeat_battles,
            "normal_kills": role_kills["NORMAL"], "elite_kills": role_kills["ELITE"],
            "boss_kills": role_kills["BOSS"], "mining_activities": mining_activities,
            **estimate, "pre_retention_mana_gold": pre_mana_gold,
            "expected_xp_80_safe": expected,
        })
    if not rows:
        raise InputError("Reference cohort has no completed expedition settlements")
    return rows


def _reference_initial_state(reference: Path, profile_id: str,
                             reference_manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    manifest = reference_manifest if reference_manifest is not None else _validated_reference_manifest(reference)
    for job in manifest.get("jobs", []):
        if job.get("profile_id") != profile_id:
            continue
        descriptor = (manifest.get("committed") or {}).get(job["job_id"])
        if not isinstance(descriptor, dict):
            continue
        verify_commit(reference, descriptor)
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


def _power_score_table(snapshot: CatalogSnapshot) -> dict[str, int]:
    """SkillPowerScoreData keyed like SkillGrowthRuleCatalogLogic.PowerScores ("KIND:KEY", upper-case)."""
    table: dict[str, int] = {}
    for row in snapshot.rows("SkillPowerScoreData"):
        if str(row.get("enabled", "true")).lower() != "true":
            continue
        key = f"{str(row.get('sourceKind', '')).upper()}:{str(row.get('sourceKey', '')).upper()}"
        table[key] = int(row["powerScore"])
    return table


def _stat_point_score(power_scores: dict[str, int]) -> int:
    """GetPowerScore("STAT_POINT", "ANY"); the product returns 0 for a missing key."""
    return int(power_scores.get("STAT_POINT:ANY", 0))


def _weighted_stat_score(stats: dict[str, Any], power_scores: dict[str, int]) -> int:
    """Mirror SkillGrowthRuleCatalogLogic.ComputeStatPowerScore; legacy catalogs keep STAT_POINT:ANY."""
    if "STAT_POINT:MAIN" not in power_scores:
        return sum(int(value or 0) for value in stats.values()) * _stat_point_score(power_scores)
    value = {key: int(stats.get(key, 0) or 0) for key in ("str", "int", "vit", "agi", "sense", "luck")}
    return (max(value["str"], value["int"]) * int(power_scores["STAT_POINT:MAIN"])
            + value["vit"] * int(power_scores.get("STAT_POINT:VIT", 0))
            + (min(value["str"], value["int"]) + value["agi"] + value["sense"] + value["luck"])
            * int(power_scores.get("STAT_POINT:MINOR", 0)))


def _equipment_slot_level_score(power_scores: dict[str, int], slot: str, level: Any) -> int:
    """GetEquipmentSlotLevelScore: slot-level mean, never the item's saved individual powerScore cache."""
    key = str(slot or "").upper()
    if key not in {"WEAPON", "ARMOR", "ACCESSORY"}:
        return 0
    try:
        value = float(level)
    except (TypeError, ValueError):
        return 0
    if value != math.floor(value) or value < 1 or value > 10:
        return 0
    numeric = int(value)
    return int(power_scores.get(f"EQUIPMENT_{key}_LEVEL:{numeric}", 0))


def _equipment_rows(snapshot: CatalogSnapshot) -> list[dict[str, Any]]:
    power_scores = _power_score_table(snapshot)
    rows = []
    for source in snapshot.rows("EquipmentCatalogData"):
        if str(source.get("enabled", "true")).lower() != "true" or str(source.get("dropEnabled", "true")).lower() == "false":
            continue
        slot = str(source["slot"]).upper()
        level = int(source["level"])
        rows.append({"template_id": str(source["templateId"]), "slot": slot,
                     "level": level, "power": float(_equipment_slot_level_score(power_scores, slot, level)),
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


def _initial_power_context(state: dict[str, Any], power_scores: dict[str, int]) -> dict[str, Any]:
    """Starting party power in CharacterDataSupportLogic matching-power units.

    Stats use STAT_POINT:ANY, unique skills use UNIQUE_LEVEL:<uniqueSkillLevel>, and equipped
    items use the slot-level table (PlayerInventorySupportLogic ignores the saved item cache).
    """
    chars = [row for row in (state.get("characters") or {}).get("characters", []) if isinstance(row, dict)]
    inventory = state.get("inventory") or {}
    items = inventory.get("items") or {}
    equipped = inventory.get("equippedByCharacter") or {}
    stat_point = _stat_point_score(power_scores)
    if "STAT_POINT:MAIN" in power_scores:
        # Growth keeps each member's point mix, so gained points are valued at the starting weighted mean.
        weighted = sum(_weighted_stat_score(row.get("stats") or {}, power_scores) for row in chars)
        points = sum(sum(int(value or 0) for value in (row.get("stats") or {}).values()) for row in chars)
        stat_point = weighted / points if points else 0
    unique_maximum = max([1] + [int(key.split(":", 1)[1]) for key in power_scores
                                if key.startswith("UNIQUE_LEVEL:") and key.split(":", 1)[1].isdigit()])
    stat_power = sum(_weighted_stat_score(row.get("stats") or {}, power_scores) for row in chars)
    unique_power = sum(
        int(power_scores.get(
            f"UNIQUE_LEVEL:{max(1, min(unique_maximum, int(row.get('uniqueSkillLevel', 1) or 1)))}", 0))
        for row in chars if str(row.get("uniqueSkillId", "")))
    initial_slots = {"ARMOR": [], "ACCESSORY": []}
    weapons = []
    for row in chars:
        character_id = str(row.get("characterId", ""))
        slots = equipped.get(character_id) or {}
        for field, slot in (("armor", "ARMOR"), ("accessory", "ACCESSORY")):
            item = items.get(slots.get(field, "")) or {}
            initial_slots[slot].append(float(_equipment_slot_level_score(
                power_scores, item.get("slot", ""), item.get("equipmentLevel", 1)) if item else 0))
        weapon = items.get(slots.get("weapon", "")) or {}
        weapons.append({"character_id": character_id, "family": _weapon_family(str(weapon.get("templateId", ""))),
                        "power": float(_equipment_slot_level_score(
                            power_scores, weapon.get("slot", ""), weapon.get("equipmentLevel", 1)) if weapon else 0)})
    growth_members = [{"character_id": str(row.get("characterId", "")),
                       "ability": int(row.get("ability", 0) or 0),
                       "potential": int(row.get("potential", 0) or 0)}
                      for row in chars]
    return {"base_stat_power": stat_power, "unique_power": unique_power, "stat_point_score": stat_point,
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
            "expected_engraving_scrolls": 0.0,
            "expected_refine_stones": 0.0,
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
    engraving_scrolls = 0.0
    refine_stones = 0.0
    source_kills = 0.0
    grade_order = int(dungeon["grade_order"])
    monster_skill_xp = float(grade_exp.get("", 0))
    theme_multiplier = _theme_drop_multiplier(snapshot, dungeon)
    essence_template, essence_per_boss = _boss_essence_model(snapshot, dungeon)
    for role, role_share in role_shares.items():
        pool = pools.get(role) or []
        if role_share <= 0 or not pool:
            continue
        total_weight = sum(max(0, int(row["weight"])) for row in pool)
        if total_weight <= 0:
            continue
        role_kills = kill_budget * role_share
        source_kills += role_kills
        if role == "BOSS" and essence_template:
            # Promotion essence: boss-only, run grade/theme (SettlementRewardPolicyLogic.AppendBossEssenceDrop).
            material_units[essence_template] += role_kills * essence_per_boss
            drop_units += role_kills * essence_per_boss
        for monster in pool:
            monster_kills = role_kills * int(monster["weight"]) / total_weight
            for entry in drops_by_monster.get(monster["monster_id"], []):
                if int(entry.get("minGradeOrder", 1) or 1) > grade_order:
                    continue
                chance_bp = max(0, min(10000, int(entry.get("chanceBp", 0) or 0)))
                if str(entry.get("itemKind", "")) == "SKILL_STONE":
                    chance_bp = min(10000, int(chance_bp * theme_multiplier))
                chance = chance_bp / 10000.0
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
                elif kind == "CONSUMABLE" and template_id.startswith("engraving_scroll"):
                    engraving_scrolls += units
                elif kind == "CONSUMABLE" and template_id == "engraving_refine_stone":
                    refine_stones += units

    return {
        "source_kills": source_kills,
        "kills_per_battle": kills_per_battle,
        "expected_skill_stone_xp": skill_xp,
        "expected_materials": dict(material_units),
        "expected_drop_units": drop_units,
        "expected_engraving_scrolls": engraving_scrolls,
        "expected_refine_stones": refine_stones,
    }


def _engraving_tiers(snapshot: CatalogSnapshot) -> list[tuple[float, float]]:
    """(probability, powerScore) per tier in rank order, as RollEngravingTier draws them."""
    rows = sorted((row for row in snapshot.rows("EngravingRuleData")
                   if str(row.get("enabled", "true")).lower() == "true"), key=lambda row: int(row["rank"]))
    total = sum(int(row["probabilityBp"]) for row in rows) or 1
    return [(int(row["probabilityBp"]) / total, float(row["powerScore"])) for row in rows]


def _engraving_occupied_sockets(scrolls: float, sockets: int) -> float:
    """Only a chaos scroll fills an empty socket (a refine stone needs an occupied one), empty sockets first."""
    return max(0.0, min(float(sockets), scrolls))


def _expected_drop_engraving_power(tiers: list[tuple[float, float]], rolls: float, sockets: int,
                                   refines: float = 0.0) -> float:
    """Expected engraving power of ``rolls`` chaos scrolls plus ``refines`` refine stones.

    A chaos scroll fills an empty socket first; once all are filled it rerolls one and the player keeps
    the better result (APPLY_CANDIDATE / KEEP_PREVIOUS). A refine stone only rerolls an occupied socket and
    never lowers its power (protected, or unprotected on a minimum-power socket). An occupied socket with n
    keep-best rolls holds tier k with probability F(k)^n - F(k-1)^n; n >= 1 by construction, so a fraction of
    a scroll fills only that fraction of a socket instead of every socket."""
    occupied = _engraving_occupied_sockets(rolls, sockets)
    if occupied <= 0:
        return 0.0
    per_socket = (occupied + max(0.0, rolls - sockets) + max(0.0, refines)) / occupied
    expected, cumulative = 0.0, 0.0
    for probability, power in tiers:
        below = cumulative
        cumulative = min(1.0, cumulative + probability)
        expected += power * (cumulative ** per_socket - below ** per_socket)
    return expected * occupied


def _minimum_power_band_share(tiers: list[tuple[float, float]], scrolls: float, sockets: int,
                              refines: float) -> float:
    """Probability an occupied socket still sits in the lowest power band, where a refine cannot lose power."""
    occupied = _engraving_occupied_sockets(scrolls, sockets)
    if occupied <= 0 or not tiers:
        return 0.0
    lowest = min(power for _probability, power in tiers)
    low_cumulative = min(1.0, sum(probability for probability, power in tiers if power <= lowest))
    per_socket = (occupied + max(0.0, scrolls - sockets) + max(0.0, refines)) / occupied
    return low_cumulative ** per_socket


def _expected_run_xp(safe_exit_xp: float, observed_failure_xp: float,
                     safe_escape_probability: float) -> float:
    return (safe_escape_probability * max(0.0, float(safe_exit_xp))
            + (1.0 - safe_escape_probability) * max(0.0, float(observed_failure_xp)))


def _choose_dungeon(dungeons: list[dict[str, Any]], party_power: float) -> dict[str, Any]:
    eligible = [row for row in dungeons if row["recommended_power"] <= party_power]
    return eligible[-1] if eligible else dungeons[0]


def _promotion_level_caps(snapshot: CatalogSnapshot) -> dict[int, int]:
    """Level cap unlocked by each promotion tier on the continuous Lv1..max scale."""
    return {int(row["promotion"]): int(row["levelCap"])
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


def _apply_expected_character_xp(level: int, exp: float, overflow: float, promotion: int, gain: float,
                                 level_curve: dict[int, int], level_caps: dict[int, int]) -> tuple[int, float, float, list[int]]:
    """Mirror SettlementRewardPolicyLogic: XP at the tier level cap is discarded, never banked."""
    cap = min(max(level_curve), level_caps[promotion])
    gained_levels = []
    if level >= cap:
        return level, 0.0, 0.0, gained_levels
    exp += max(0.0, gain)
    while level < cap:
        required = level_curve[level]
        if required <= 0 or exp + 1e-9 < required:
            break
        exp -= required
        level += 1
        gained_levels.append(level)
    if level >= cap:
        exp = 0.0
    return level, exp, 0.0, gained_levels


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
                                  member_count: int, is_eligible=None, exact_grade: bool = False) -> dict[str, Any] | None:
    """``exact_grade``: essences are boss-only and a boss drops only its own grade's essence
    (SettlementRewardPolicyLogic.AppendBossEssenceDrop), so a higher grade of the theme cannot supply it."""
    is_eligible = is_eligible or (lambda row: row["recommended_power"] <= party_power)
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
                      if row["theme"].upper() == theme
                      and (row["grade_order"] == min_grade_order if exact_grade else row["grade_order"] >= min_grade_order)
                      and is_eligible(row)]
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


def _session_starts(scenario: dict[str, Any], profile: dict[str, Any]):
    """Yield validated daily session starts using the account simulator's calendar rules."""
    ordinary_windows = profile.get("login_windows") or []
    calendar_start = scenario.get("start_utc_ms")
    start_ms = int(calendar_start or 0)
    absent_days = set(profile.get("absent_days", []))
    for day in range(int(scenario["horizon_days"])):
        if day in absent_days:
            continue
        weekend = False
        if isinstance(calendar_start, int):
            calendar_date = datetime.fromtimestamp(calendar_start / 1000, timezone.utc) + timedelta(
                days=day, minutes=int(scenario.get("calendar_timezone_offset_minutes", 540)))
            weekend = calendar_date.weekday() >= 5
        windows = profile.get("weekend_login_windows", ordinary_windows) if weekend else ordinary_windows
        for window in sorted(windows or [], key=lambda row: int(row.get("start_minute", 0))):
            yield day, start_ms + day * DAY_MS + int(window["start_minute"]) * MINUTE_MS


def _session_has_energy(energy: float, energy_cost: int) -> bool:
    """A competent-player session continues until the current energy is exhausted."""
    return energy + 1e-9 >= energy_cost


def _optional_rule(snapshot: CatalogSnapshot, table: str, rule_id: str, column: str = "numberValue") -> int | None:
    for row in snapshot.rows(table):
        if row.get("ruleId") == rule_id and str(row.get(column, "")).strip() != "":
            return int(row[column])
    return None


def _refine_gold_costs(snapshot: CatalogSnapshot) -> tuple[float, float]:
    """(unprotected, protected) total refine meso prices (SkillEconomyCatalogLogic.GetRefineGoldCost).

    0 disables that mode, as the product refuses a missing price; both 0 when the snapshot lacks the table."""
    try:
        return (float(_optional_rule(snapshot, "SkillSystemRuleData", "ENGRAVING_REFINE_GOLD_COST") or 0),
                float(_optional_rule(snapshot, "SkillSystemRuleData", "ENGRAVING_PROTECTED_REFINE_GOLD_COST") or 0))
    except InputError:
        return 0.0, 0.0


def _expected_refine_gold_cost(costs: tuple[float, float], low_band_share: float) -> float:
    """Meso per refine of a player who never lowers power: unprotected only on a minimum-band socket."""
    unprotected, protected = costs
    if protected <= 0:
        return 0.0
    if unprotected <= 0:
        return protected
    share = min(1.0, max(0.0, low_band_share))
    return share * min(unprotected, protected) + (1.0 - share) * protected


def _expedition_level_rules(snapshot: CatalogSnapshot) -> dict[str, int | str]:
    """Mirror ExpeditionProgressionDomainLogic.RequiredXp; old catalogs keep the L x STEP curve."""
    step = _number_rule(snapshot, "EXPEDITION_LEVEL_XP_STEP")
    base = _optional_rule(snapshot, "SettlementRuleData", "EXPEDITION_LEVEL_XP_BASE")
    if base is None:
        return {"mode": "LEGACY_LEVEL_TIMES_STEP", "step": step}
    return {"mode": "BASE_PLUS_STEP_SOFT_CAP", "base": base, "step": step,
            "early": _expedition_early_xp(snapshot),
            "soft_cap": _optional_rule(snapshot, "SettlementRuleData", "EXPEDITION_LEVEL_SOFT_CAP") or 0,
            "multiplier_bp": _optional_rule(snapshot, "SettlementRuleData",
                                            "EXPEDITION_LEVEL_POST_CAP_MULTIPLIER_BP") or 10000,
            "basis_points": _optional_rule(snapshot, "SettlementRuleData", "BASIS_POINTS") or 10000}


def _expedition_early_xp(snapshot: CatalogSnapshot) -> list[int]:
    """EXPEDITION_LEVEL_EARLY_XP (2026-10-11): XP to leave levels 1..N; older catalogs have none."""
    for row in snapshot.rows("SettlementRuleData"):
        if row.get("ruleId") == "EXPEDITION_LEVEL_EARLY_XP" and str(row.get("enabled", "true")).strip() != "false":
            raw = str(row.get("jsonValue", "")).strip()
            return [int(value) for value in json.loads(raw)] if raw else []
    return []


def _expedition_required_xp(level: int, rules: dict[str, int | str]) -> int:
    if rules["mode"] == "LEGACY_LEVEL_TIMES_STEP":
        return max(1, level * int(rules["step"]))
    early = rules.get("early") or []
    if 1 <= level <= len(early):
        return max(1, int(early[level - 1]))
    required = int(rules["base"]) + int(rules["step"]) * level
    if int(rules["soft_cap"]) > 0 and level >= int(rules["soft_cap"]):
        required = required * int(rules["multiplier_bp"]) // max(1, int(rules["basis_points"]))
    return max(1, required)


def _advance_expedition_account_progression(account_level: int, account_xp: int, *,
                                            award: int, step: int,
                                            rules: dict[str, int | str] | None = None) -> tuple[int, int, int]:
    """Apply authored expedition XP and return the uncapped same-session level energy reward."""
    rules = rules or {"mode": "LEGACY_LEVEL_TIMES_STEP", "step": step}
    before = account_level
    account_xp += award
    while account_xp >= _expedition_required_xp(account_level, rules):
        account_xp -= _expedition_required_xp(account_level, rules)
        account_level += 1
    return account_level, account_xp, (account_level - before) * 100


def _apply_level_energy(energy: float, raw_grant: int, hold_max: int | None) -> float:
    """Mirror ExpeditionProgressionDomainLogic.ApplyLevelEnergy: never lowers energy, clamps to the hold cap."""
    if raw_grant <= 0:
        return energy
    if hold_max is None:
        return energy + raw_grant
    return max(energy, min(float(hold_max), energy + raw_grant))


def _purchasable_energy_bundles(energy: float, crystals: int, *, requested: int, amount: int,
                                crystal_cost: int, hold_max: int, reserve: int = 0) -> int:
    """Mirror PlayerResourceSupportLogic.SupportPurchaseEnergy limits: hold cap and crystal balance."""
    if requested <= 0 or amount <= 0 or crystal_cost <= 0:
        return 0
    room = max(0, int((hold_max - energy) // amount))
    affordable = max(0, (crystals - reserve) // crystal_cost)
    return max(0, min(requested, room, affordable))


def _normalized_grade(grade: str) -> str:
    return GRADE_ALIASES.get(grade.upper(), grade.upper())


def _interpolate_curve(points: list[list[float]], ratio: float) -> float:
    ordered = sorted((float(x), float(y)) for x, y in points)
    if ratio <= ordered[0][0]:
        return ordered[0][1]
    for (x0, y0), (x1, y1) in zip(ordered, ordered[1:]):
        if ratio <= x1:
            return y0 + (y1 - y0) * (ratio - x0) / (x1 - x0)
    return ordered[-1][1]


def _dungeon_curve_rate(curve: dict[str, Any], dungeon_id: str, grade: str, ratio: float) -> float:
    """Do not promote an unmeasured weak party using a stronger party's first sample."""
    measured = (curve.get('by_dungeon') or {}).get(dungeon_id)
    if measured and ratio < float(measured[0][0]):
        return 0.0
    points = measured or (curve.get('by_grade') or {}).get(grade) or curve['default']
    return _interpolate_curve(points, ratio)


def _escape_battle_factor(model: dict[str, Any], grade: str, ratio: float, dungeon_id: str = '') -> float:
    """Camping-aware survival factor: every battle starts near full HP after WAIT recovery.

    factor = PRODUCT over roles of (1 - loss_failure_share x (1 - full_hp_win(ratio))) ^ battles_per_run

    `loss_failure_curve` (ratio -> share) replaces the scalar share when present: an outmatched party
    that loses is wiped and routed, while a matched party usually retreats and keeps exploring.
    """
    share = float(model.get("loss_failure_share", 1.0))
    if model.get("loss_failure_curve"):
        share = _interpolate_curve(model["loss_failure_curve"], ratio)
    factor = 1.0
    for role, count in (model.get("battles_per_run") or {}).items():
        curve = (model.get("win_curves") or {}).get(role)
        if not curve or float(count) <= 0:
            continue
        loss = 1.0 - _dungeon_curve_rate(curve, dungeon_id, grade, ratio)
        factor *= max(0.0, 1.0 - share * loss) ** float(count)
    return factor


def _has_clear_gate(ev: dict[str, Any]) -> bool:
    return bool(ev.get("escape_model") or ev.get("clear_curve"))


def _effective_ratio(ev: dict[str, Any], dungeon: dict[str, Any], party_power: float) -> float:
    """Displayed power / recommended, scaled by the profile's declared synergy multiplier: a skilled
    player's real combat strength exceeds the power score shown (skill combos, placement, focus fire)."""
    multiplier = float(ev.get("combat_power_multiplier", 1.0) or 1.0)
    return party_power * multiplier / max(1.0, float(dungeon["recommended_power"]))


def _boss_kill_rate(ev: dict[str, Any], dungeon: dict[str, Any], party_power: float) -> float | None:
    """Declared human boss plan: one squad retries the run's normal boss up to 3 times (boss HP
    carries inside the dungeon instance, injuries NONE->LIGHT->HEAVY). Returns P(kill by attempt 3).

    `join_attempts` n > 1 models a skilled player who also joins AI parties already fighting the boss
    (independent extra chances): P = 1 - (1 - k)^n."""
    boss = ev.get("boss_attempt")
    if not boss:
        return None
    ratio = _effective_ratio(ev, dungeon, party_power)
    curve = boss["kill_curve"]
    kill = max(0.0, min(1.0, _dungeon_curve_rate(curve, dungeon.get('dungeon_id', ''),
                                              _normalized_grade(dungeon['grade']), ratio)))
    joins = max(1.0, float(boss.get("join_attempts", 1) or 1))
    return 1.0 - (1.0 - kill) ** joins


def _boss_attempt_seconds(ev: dict[str, Any], grade: str, kill: float) -> float:
    table = (ev.get("boss_attempt") or {}).get("attempt_seconds_by_grade") or {}
    entry = table.get(_normalized_grade(grade))
    if not entry:
        return 0.0
    return kill * float(entry["kill"]) + (1.0 - kill) * float(entry["fail"])


def _boss_failure_recovery_minutes(ev: dict[str, Any], kill: float | None) -> float:
    """Expected calendar wait after a failed boss plan; this is not active play time."""
    if kill is None:
        return 0.0
    duration = float((ev.get("boss_attempt") or {}).get("failure_recovery_minutes", 0))
    return duration * (1.0 - max(0.0, min(1.0, kill)))


def _consume_boss_recovery_hazard(pending_minutes: float, ev: dict[str, Any],
                                  kill: float | None) -> tuple[float, float]:
    """Accumulate expected failed plans; one full failure closes a login session for treatment.

    This deterministic EV scheduling approximation avoids an endless session fed by
    energy regenerating during fractional treatment waits. It does not invent a
    native battle outcome or claim to model every injury case.
    """
    duration = float((ev.get("boss_attempt") or {}).get("failure_recovery_minutes", 0))
    pending = pending_minutes + _boss_failure_recovery_minutes(ev, kill)
    if duration > 0 and pending + 1e-9 >= duration:
        return max(0.0, pending - duration), duration
    return pending, 0.0


def _dungeon_clear_rate(ev: dict[str, Any], dungeon: dict[str, Any], party_power: float) -> float | None:
    """Power-ratio clear factor (escape model or bench curve); None keeps the legacy power gate."""
    ratio = _effective_ratio(ev, dungeon, party_power)
    grade = _normalized_grade(dungeon["grade"])
    if ev.get("escape_model"):
        return _escape_battle_factor(ev["escape_model"], grade, ratio, dungeon.get('dungeon_id', ''))
    curve = ev.get("clear_curve")
    if not curve:
        return None
    return _dungeon_curve_rate(curve, dungeon.get('dungeon_id', ''), grade, ratio)


def _dungeon_is_eligible(ev: dict[str, Any], dungeon: dict[str, Any], party_power: float,
                         min_clear: float) -> bool:
    clear = _dungeon_clear_rate(ev, dungeon, party_power)
    if clear is None:
        return dungeon["recommended_power"] <= party_power
    return clear + 1e-9 >= min_clear


def _choose_dungeon_by_clear(dungeons: list[dict[str, Any]], party_power: float, ev: dict[str, Any],
                             min_clear: float) -> dict[str, Any]:
    """Highest recommended dungeon whose measured clear rate meets the bar, else the safest one."""
    if not _has_clear_gate(ev):
        return _choose_dungeon(dungeons, party_power)
    eligible = [row for row in dungeons if _dungeon_is_eligible(ev, row, party_power, min_clear)]
    if eligible:
        return eligible[-1]
    return max(dungeons, key=lambda row: (_dungeon_clear_rate(ev, row, party_power), -row["recommended_power"]))


def _run_minutes(ev: dict[str, Any], scenario: dict[str, Any], grade: str, escape_probability: float) -> float:
    table = ev.get("run_minutes_by_grade") or {}
    entry = table.get(_normalized_grade(grade), table.get("DEFAULT"))
    if entry is None:
        return float(scenario["timing"]["assumed_run_minutes"])
    if isinstance(entry, dict):
        return escape_probability * float(entry["escape"]) + (1.0 - escape_probability) * float(entry["fail"])
    return float(entry)


def _engraving_power(snapshot: CatalogSnapshot, engraving: dict[str, Any] | None, day: int) -> float:
    """Declared T-tier engraving budget: sockets fill at a fixed daily pace; power per socket from EngravingRuleData."""
    if not engraving:
        return 0.0
    per_socket = next((int(row["powerScore"]) for row in snapshot.rows("EngravingRuleData")
                       if row.get("tier") == engraving["tier"]), 0)
    active_days = max(0, day - int(engraving.get("start_day", 1)) + 1)
    return float(min(int(engraving["sockets"]), active_days * int(engraving["sockets_per_day"])) * per_socket)


def _growth_bottleneck(*, char_level: int, level_cap: int, promotion: int, max_promotion: int, promotion_active: bool,
                       promotion_job: dict[str, Any] | None, gold: float, materials: dict[str, float],
                       member_count: int, dungeons: list[dict[str, Any]], frontier: dict[str, Any],
                       is_material_eligible) -> str:
    """Name what currently stops the next growth step, for the plateau report."""
    if promotion_active:
        return "PROMOTION_WAIT"
    if char_level < level_cap:
        return "CHARACTER_XP"
    if promotion < max_promotion and promotion_job is not None:
        missing = sorted(resource_id for resource_id, amount in promotion_job.get("costs", {}).items()
                         if materials.get(resource_id, 0.0) + 1e-9 < amount * member_count)
        locked = [resource_id for resource_id in missing
                  if _choose_material_farm_dungeon(dungeons, 0.0, materials,
                                                   {"costs": {resource_id: promotion_job["costs"][resource_id]}},
                                                   member_count, is_material_eligible) is None]
        if locked:
            return "PROMOTION_MATERIAL_LOCKED:" + "|".join(locked)
        if missing:
            return "PROMOTION_MATERIAL_FARMING:" + "|".join(missing)
        if gold + 1e-9 < int(promotion_job["gold_cost"]) * member_count:
            return "PROMOTION_GOLD"
    if not any(row["recommended_power"] > frontier["recommended_power"] for row in dungeons):
        return "CONTENT_END"
    return "POWER_FOR_NEXT_DUNGEON"


def _daily_timeline(daily: dict[int, dict[str, Any]], horizon_days: int) -> list[dict[str, Any]]:
    """One row per calendar day; days without play carry the previous end state forward."""
    result = []
    previous: dict[str, Any] = {}
    for day in range(1, horizon_days + 1):
        row = dict(daily.get(day) or {"day": day, "sessions": 0, "runs": 0, "play_ms": 0,
                                      "energy_bundles_purchased": 0, "crystals_spent": 0,
                                      "session_end_reason": "NO_SESSION"})
        row.setdefault("reserve_runs", 0)
        for key, value in previous.items():
            row.setdefault(key, value)
        if row["runs"] == 0 and previous.get("bottleneck") == "PROMOTION_WAIT":
            row["bottleneck"] = "PROMOTION_WAIT"
        row["play_minutes"] = round(row.pop("play_ms") / MINUTE_MS, 3)
        previous = {key: value for key, value in row.items()
                    if key not in {"day", "sessions", "runs", "reserve_runs", "play_minutes", "energy_bundles_purchased",
                                   "crystals_spent", "session_end_reason"}}
        result.append(row)
    return result


def _plateaus(timeline: list[dict[str, Any]], min_days: int, power_pct: float) -> list[dict[str, Any]]:
    """Consecutive days with no frontier/promotion/character-level step and under power_pct party power growth."""
    segments = []
    start = None
    for index, row in enumerate(timeline):
        if "party_power" not in row:
            continue
        if start is None:
            start = index
            continue
        anchor = timeline[start]
        grew = (row.get("frontier_recommended_power", 0) > anchor.get("frontier_recommended_power", 0)
                or row.get("promotion", 0) > anchor.get("promotion", 0)
                or (row.get("character_level", 0) > anchor.get("character_level", 0)
                    and row.get("promotion", 0) == anchor.get("promotion", 0))
                or row["party_power"] >= anchor["party_power"] * (1.0 + power_pct / 100.0))
        if grew:
            if index - start >= min_days:
                segments.append((start, index - 1))
            start = index
    if start is not None and len(timeline) - start >= min_days:
        segments.append((start, len(timeline) - 1))
    result = []
    for first, last in segments:
        window = timeline[first:last + 1]
        reasons = defaultdict(int)
        for row in window:
            reasons[str(row.get("bottleneck", ""))] += 1
        result.append({"start_day": window[0]["day"], "end_day": window[-1]["day"], "days": len(window),
                       "play_minutes": round(sum(row["play_minutes"] for row in window), 3),
                       "party_power_start": window[0]["party_power"], "party_power_end": window[-1]["party_power"],
                       "frontier_dungeon_id": window[-1].get("frontier_dungeon_id"),
                       "promotion": window[-1].get("promotion"),
                       "dominant_bottleneck": max(reasons.items(), key=lambda item: item[1])[0]})
    return result


def _promotion_completes_before_day_end(complete_at_ms: int, day_end_ms: int) -> bool:
    """Promotion completion is available only once its authored wait has elapsed."""
    return complete_at_ms < day_end_ms


def _apply_skilled_player_overrides(ev: dict[str, Any], profile_ev: dict[str, Any]) -> dict[str, Any]:
    """Per-profile skill assumptions layered on the shared EV model without mutating it:
    `combat_power_multiplier` (real/displayed power), `boss_join_attempts` (extra boss chances by
    joining AI parties), `boss_min_kill_rate` (boss plan threshold used for essence farming)."""
    keys = ("combat_power_multiplier", "boss_join_attempts", "boss_min_kill_rate")
    if not any(key in profile_ev for key in keys):
        return ev
    result = dict(ev)
    if "combat_power_multiplier" in profile_ev:
        result["combat_power_multiplier"] = float(profile_ev["combat_power_multiplier"])
    if ev.get("boss_attempt") and ("boss_join_attempts" in profile_ev or "boss_min_kill_rate" in profile_ev):
        boss = dict(ev["boss_attempt"])
        if "boss_join_attempts" in profile_ev:
            boss["join_attempts"] = float(profile_ev["boss_join_attempts"])
        if "boss_min_kill_rate" in profile_ev:
            boss["min_kill_rate"] = float(profile_ev["boss_min_kill_rate"])
        result["boss_attempt"] = boss
    return result


def _reference_samples(reference_rows: list[dict[str, Any]], reference_ref: str | list[str],
                       *, failed_only: bool = False) -> tuple[str, list[dict[str, Any]]]:
    """Select explicitly named observations without mixing control activity into hunting intensity."""
    ids = None if reference_ref == "ALL" else (
        {str(reference_ref)} if isinstance(reference_ref, str) else {str(item) for item in reference_ref})
    label = reference_ref if isinstance(reference_ref, str) else ",".join(sorted(ids))
    samples = [row for row in reference_rows if (ids is None or row["profile_id"] in ids)
               and (not failed_only or str(row.get("outcome_code", "")).upper() == "FAILED")]
    if not samples:
        kind = "observed failure" if failed_only else "reference"
        raise InputError(f"No {kind} expeditions for profile {label}")
    return label, samples


def project_profile(snapshot: CatalogSnapshot, scenario: dict[str, Any], profile: dict[str, Any],
                    reference_rows: list[dict[str, Any]], safe_escape_probability: float,
                    reference: Path, reference_manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    ev = scenario.get("ev_model") or {}
    profile_ev = profile.get("ev_model") or {}
    ev = _apply_skilled_player_overrides(ev, profile_ev)
    # One reference profile id, "ALL", or a list of ids (e.g. only the hunting profiles of a mixed cohort).
    reference_ref = profile_ev.get("reference_profile_id", profile["id"])
    reference_profile_id, samples = _reference_samples(reference_rows, reference_ref)
    mean_safe_xp = sum(float(row["safe_exit_xp"]) for row in samples) / len(samples)
    # A successful hunting cohort measures activity intensity; a separately declared
    # control cohort can measure real failed-settlement retention without diluting it.
    failure_ref = profile_ev.get("failure_reference_profile_id", reference_ref)
    failure_profile_id, failure_samples = _reference_samples(reference_rows, failure_ref, failed_only=True)
    success_samples = [row for row in samples if str(row.get("outcome_code", "")).upper() != "FAILED"]
    mean_failure_xp = sum(float(row["actual_xp"]) for row in failure_samples) / len(failure_samples)
    mean_kills = sum(float(row.get("monster_kills") or 0) for row in samples) / len(samples)
    mean_battles = sum(float(row.get("monster_battles") or 0) for row in samples) / len(samples)
    mean_full_reward_battles = sum(float(row.get("full_reward_battles") or 0) for row in samples) / len(samples)
    mean_repeat_battles = sum(float(row.get("repeat_battles") or 0) for row in samples) / len(samples)
    mean_repeat_kills = sum(float(row.get("repeat_kills") or 0) for row in samples) / len(samples)
    mean_sample_mining = sum(float(row.get("mining_activities") or 0) for row in samples) / len(samples)
    mining_plan = _mining_plan(ev, profile_ev)
    # Only mining beyond what the reference AI already did adds activity XP (its mining XP is in the samples).
    extra_mining = max(0.0, mining_plan["activities_per_run"] - mean_sample_mining) if mining_plan else 0.0
    mean_eligible_kills = sum(float(row.get("reward_eligible_kills") or 0) for row in samples) / len(samples)
    mean_ungraded_stones = sum(float(row.get("ungraded_skill_stones") or 0) for row in samples) / len(samples)
    mean_reference_nondungeon_xp = sum(
        float(row.get("non_retention_component", 0) or 0)
        + float(row.get("pre_retention_non_monster_skill_stone_xp", 0) or 0)
        + float(row.get("pre_retention_other_item_xp", 0) or 0)
        for row in samples) / len(samples)
    observed_role_kills = _observed_role_kill_totals(samples)
    mean_retained_bp = sum(float(row.get("retained_bp") or 0) for row in failure_samples) / len(failure_samples)
    party_reward = next((row for row in snapshot.rows("SettlementRewardData") if row.get("outcome") == "PARTY"), None)
    base_gold = int(party_reward.get("baseGold", 0) or 0) if isinstance(party_reward, dict) else 0
    retention_factor = safe_escape_probability + (1.0 - safe_escape_probability) * (mean_retained_bp / 10000.0)
    resource_weights, equipment_exp, grade_exp = _settlement_rules(snapshot)
    mana_rates = {str(k): int(v) for k, v in _settlement_json_rule(snapshot, "MANA_STONE_EXCHANGE_RATES").items()}
    grade_rules = _grade_rules(snapshot)
    dungeons = _dungeons(snapshot)
    # Source catalogs and selected receipts are fixed for this projection. Reweight
    # their activity once per dungeon, rather than deep-copying catalogs every run.
    uses_activity_xp = _uses_activity_xp(snapshot)
    activity_xp_by_dungeon = ({row["dungeon_id"]: (
        _expected_activity_xp(snapshot, row, success_samples or samples),
        _expected_activity_xp(snapshot, row, failure_samples, retained=True)) for row in dungeons}
        if uses_activity_xp else {})
    drop_kill_cap = _number_rule(snapshot, "NORMAL_DROP_KILL_CAP")
    projected_eligible_kills = min(float(drop_kill_cap), max(0.0, mean_eligible_kills))
    initial_state = _reference_initial_state(
        reference, samples[0]["profile_id"],
        reference_manifest)
    power_context = _initial_power_context(initial_state, _power_score_table(snapshot))
    initial_equipment_power = sum(power_context["initial_slots"]["ARMOR"] + power_context["initial_slots"]["ACCESSORY"]) \
        + sum(row["power"] for row in power_context["weapons"])
    level_curve = _level_curve(snapshot)
    promotion_level_caps = _promotion_level_caps(snapshot)
    promotion_jobs = _promotion_jobs(snapshot)
    member_count = len((initial_state.get("characters") or {}).get("characters", [])) or 3
    energy_cap = _player_resource_rule(snapshot, "ENERGY_MAX")
    recharge_ms = _player_resource_rule(snapshot, "ENERGY_RECHARGE_INTERVAL_MS")
    energy_cost = _player_resource_rule(snapshot, "ENERGY_COST_PER_EXPEDITION")
    account_xp_award = _number_rule(snapshot, "EXPEDITION_SETTLEMENT_XP")
    account_step = _number_rule(snapshot, "EXPEDITION_LEVEL_XP_STEP")
    account_rules = _expedition_level_rules(snapshot)
    hold_max = _optional_rule(snapshot, "PlayerResourceRuleData", "ENERGY_HOLD_MAX")
    purchase_amount = _optional_rule(snapshot, "PlayerResourceRuleData", "ENERGY_PURCHASE_AMOUNT")
    purchase_cost = _optional_rule(snapshot, "PlayerResourceRuleData", "ENERGY_PURCHASE_CRYSTAL_COST")
    purchase_bundles_per_day = int(profile_ev.get("energy_purchase_bundles_per_day", 0) or 0)
    if purchase_bundles_per_day and (hold_max is None or purchase_amount is None or purchase_cost is None):
        raise InputError("energy_purchase_bundles_per_day requires the product ENERGY_HOLD_MAX/PURCHASE rules")
    reserve_crystals = int((profile.get("purchase_policy") or {}).get("reserve_crystals", 0) or 0)
    daily_crystal_income = int(profile_ev.get("daily_crystal_income", 0) or 0)
    # Refine stones from daily missions / league (declared); monster-drop stones come on top.
    daily_refine_stones = float(profile_ev.get("daily_refine_stones", 0) or 0)
    refine_stone_income_total = 0.0
    # Daily-mission meso (declared: DAILY_REWARD_40 needs login + 3 clears) paid on each played day.
    daily_meso = float(profile_ev.get("daily_meso", 0) or 0)
    meso_income = defaultdict(float)
    daily_play_cap_ms = (int(round(float(profile_ev["daily_play_minutes"]) * MINUTE_MS))
                         if "daily_play_minutes" in profile_ev else None)
    min_clear = float(profile_ev.get("min_clear_rate", ev.get("min_clear_rate", 0.8)))
    # Player (or AI strategy) escape skill when the fights themselves are won; defaults to the CLI value.
    escape_base = float(profile_ev.get("escape_base", safe_escape_probability))
    monthly_renew = profile_ev.get("monthly_pass_renew") is True
    material_min_clear = float(ev.get("material_min_clear_rate", min_clear))
    boss_plan = ev.get("boss_attempt") or None
    boss_plan_min_kill = float(boss_plan.get("min_kill_rate", 0.5)) if boss_plan else None
    boss_failed_escape = float(boss_plan.get("failed_escape", 0.0)) if boss_plan else 0.0
    # Off by default: essences are farmed only at Lv10. On, a player who already needs the next
    # promotion's essences hunts those bosses while still levelling (boss runs carry run XP too).
    farm_while_leveling = profile_ev.get("farm_materials_while_leveling") is True
    boss_attempt_runs = 0
    boss_expected_kills = 0.0
    boss_recovery_minutes = 0.0
    pending_recovery_minutes = 0.0
    engraving = profile_ev.get("engraving")
    level_milestones = sorted(int(v) for v in ev.get("expedition_level_milestones", [10, 20, 30, 50, 100]))
    run_ms = int(round(float(scenario["timing"]["assumed_run_minutes"]) * MINUTE_MS))
    start_ms = int(scenario.get("start_utc_ms", 0))
    horizon_end_ms = start_ms + int(scenario["horizon_days"]) * DAY_MS
    monthly_terms = _monthly_pass_terms(snapshot) if profile.get("monthly_pass") is True else None
    monthly_expires_at_ms = start_ms + monthly_terms["duration_ms"] if monthly_terms is not None else 0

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
    slot_skill_power = _expected_slot_skill_power(skill_distribution) * member_count
    run_count = 0
    milestones: dict[str, Any] = {"level2": None, "level5": None, "level9": None, "level10": None}
    account_level_energy_total = 0
    playtime_ms = 0
    crystals = int(profile.get("initial_crystals", 0) or 0)
    monthly_last_grant_day = -1
    monthly_crystals_granted = 0
    if monthly_terms is not None:
        crystals, monthly_last_grant_day, granted_monthly = _apply_monthly_daily_grant(
            crystals, start_ms, monthly_expires_at_ms, monthly_last_grant_day, monthly_terms["daily_crystals"])
        monthly_crystals_granted += granted_monthly
    exchange_rule = scenario.get("energy_exchange") or {}
    expected_equipment_counts: dict[tuple[str, str, float], float] = defaultdict(float)
    static_reward_cache: dict[str, tuple] = {}
    equipment_power = float(initial_equipment_power)
    dungeon_transitions = []
    previous_dungeon = None
    promotion_events = []
    active_promotion_job: dict[str, Any] | None = None
    materials: dict[str, float] = defaultdict(float)
    gold = 0.0
    max_promotion = max(promotion_level_caps)
    expected_xp_total = 0.0
    rows = []
    exchange_day = -1
    energy_exchanges_remaining = 0
    purchase_day = -1
    purchase_bundles_remaining = 0
    energy_bundles_purchased = 0
    purchase_crystals_spent = 0
    crystal_income_total = 0
    daily: dict[int, dict[str, Any]] = {}
    level_milestone_hits: dict[str, Any] = {}
    grade_first_entry: dict[str, Any] = {}
    engraving_power = 0.0

    # A promoting character cannot be dispatched (GetExpeditionEligibility), so without a reserve squad the
    # account idles for the whole job; with one, a starter-strength trio keeps spending energy meanwhile.
    reserve_rule = ev.get("reserve_squad")
    reserve_power = None
    reserve_runs = 0
    # Engraving scrolls drop from monsters (MonsterDropData); weapon/armor/accessory x 3 sockets per member.
    drop_engraving = bool(ev)
    engraving_tiers = _engraving_tiers(snapshot) if drop_engraving else []
    engraving_sockets = member_count * 3 * 3
    engraving_rolls = 0.0  # chaos scrolls only; refine stones are counted in refine_rolls
    refine_gold_costs = _refine_gold_costs(snapshot)
    refine_stock = 0.0
    refine_rolls = 0.0
    refine_meso_spent = 0.0

    def day_row(day_number: int) -> dict[str, Any]:
        return daily.setdefault(day_number, {"day": day_number, "sessions": 0, "runs": 0, "play_ms": 0,
                                             "energy_bundles_purchased": 0, "crystals_spent": 0,
                                             "session_end_reason": ""})

    def complete_promotion(day_number: int, at_ms: int) -> None:
        nonlocal promotion, char_level, char_exp, char_overflow, career_levelups
        nonlocal stat_points_gained_total, skill_distribution, active_promotion_job
        previous_rank = promotion
        promotion += 1
        for member in growth_members:
            member["potential"] = min(100, int(member["potential"]) + _potential_gain(snapshot, int(member["potential"])))
        # Promotion keeps the continuous level and opens the next tier's cap; no XP was banked.
        char_exp, char_overflow = 0.0, 0.0
        overflow_levels: list[int] = []
        promotion_events.append({"kind": "PROMOTION_COMPLETE", "promotion_from": previous_rank,
                                 "promotion_to": promotion, "day": day_number,
                                 "time_ms": at_ms, "playtime_ms": playtime_ms,
                                 "overflow_levels": overflow_levels})
        active_promotion_job = None

    for day, current_time in _session_starts(scenario, profile):
        if current_time < previous_time:
            # A spend-all-energy session may cover a later scheduled login.
            # Do not rewind the clock or grant that login's resources twice.
            continue
        day_end = start_ms + (day + 1) * DAY_MS
        today = day_row(day + 1)
        if purchase_day != day:
            purchase_day = day
            purchase_bundles_remaining = purchase_bundles_per_day
            crystals += daily_crystal_income
            crystal_income_total += daily_crystal_income
            refine_stock += daily_refine_stones
            refine_stone_income_total += daily_refine_stones
            gold += daily_meso
            meso_income["daily_mission"] += daily_meso
        if monthly_terms is not None:
            while monthly_renew and monthly_expires_at_ms <= current_time:
                # A renewing subscriber buys the next pass the moment the previous one lapses.
                monthly_expires_at_ms += monthly_terms["duration_ms"]
            crystals, monthly_last_grant_day, granted_monthly = _apply_monthly_daily_grant(
                crystals, current_time, monthly_expires_at_ms, monthly_last_grant_day, monthly_terms["daily_crystals"])
            monthly_crystals_granted += granted_monthly
        if active_promotion_job is not None:
            complete_at = int(active_promotion_job["complete_at_ms"])
            if complete_at <= current_time:
                complete_promotion(day + 1, current_time)
            elif reserve_rule is None:
                if not _promotion_completes_before_day_end(complete_at, day_end):
                    continue
                current_time = complete_at
                complete_promotion(day + 1, current_time)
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
        if day != exchange_day:
            energy_exchanges_remaining = int(profile.get("energy_exchanges_per_day", 0) or 0)
            exchange_day = day
        if exchange_rule.get("enabled") is True:
            cost = int(exchange_rule.get("crystal_cost", 0) or 0)
            gain = int(exchange_rule.get("energy_gain", 0) or 0)
            if cost > 0 and gain > 0 and energy_exchanges_remaining > 0:
                exchanges = min(energy_exchanges_remaining, crystals // cost)
                energy_exchanges_remaining -= exchanges
                crystals -= exchanges * cost
                energy += exchanges * gain

        session_runs = 0
        today["sessions"] += 1
        # Only complete expeditions belong to the observation period. This also
        # bounds sessions whose regeneration replenishes their entire entry cost.
        while True:
                if not _session_has_energy(energy, energy_cost):
                    bundles = _purchasable_energy_bundles(
                        energy, crystals, requested=purchase_bundles_remaining,
                        amount=purchase_amount or 0, crystal_cost=purchase_cost or 0,
                        hold_max=hold_max or 0, reserve=reserve_crystals)
                    if bundles <= 0:
                        today["session_end_reason"] = "ENERGY"
                        break
                    purchase_bundles_remaining -= bundles
                    crystals -= bundles * int(purchase_cost)
                    energy += bundles * int(purchase_amount)
                    energy_bundles_purchased += bundles
                    purchase_crystals_spent += bundles * int(purchase_cost)
                    today["energy_bundles_purchased"] += bundles
                    today["crystals_spent"] += bundles * int(purchase_cost)
                    recharge_credit_ms = 0

                if active_promotion_job is not None and current_time >= int(active_promotion_job["complete_at_ms"]):
                    complete_promotion(day + 1, current_time)
                # Level and gear power use the same source units as product matching power.
                stat_power = (power_context["base_stat_power"]
                              + stat_points_gained_total * power_context["stat_point_score"])
                engraving_power = max(_engraving_power(snapshot, engraving, day + 1),
                                      _expected_drop_engraving_power(engraving_tiers, engraving_rolls, engraving_sockets,
                                                                     refine_rolls))
                party_power = (stat_power + _unique_power(snapshot, promotion, member_count)
                               + slot_skill_power + equipment_power + engraving_power)
                if reserve_power is None:
                    # The reserve trio is scouted at starter strength: the main party's power before any growth.
                    reserve_power = party_power * float(reserve_rule.get("power_ratio", 1.0)) if reserve_rule else 0.0
                main_power = party_power
                reserve_run = active_promotion_job is not None
                if reserve_run:
                    party_power = reserve_power
                dungeon_reason = "HIGHEST_RECOMMENDED_POWER" if not _has_clear_gate(ev) else "HIGHEST_MEETING_CLEAR_RATE"
                if reserve_run:
                    dungeon_reason = "RESERVE_SQUAD_DURING_PROMOTION"
                dungeon = _choose_dungeon_by_clear(dungeons, party_power, ev, min_clear)
                boss_kill = None
                if ((char_level >= promotion_level_caps[promotion] or farm_while_leveling) and promotion < max_promotion
                        and active_promotion_job is None):
                    promotion_job = promotion_jobs.get(promotion)
                    if boss_plan_min_kill is not None:
                        # Essences are boss-only: farm where the declared 3-attempt boss plan succeeds often enough.
                        material_eligible = (lambda row, power=party_power:
                                             (_boss_kill_rate(ev, row, power) or 0.0) + 1e-9 >= boss_plan_min_kill
                                             and _dungeon_is_eligible(ev, row, power, material_min_clear))
                    else:
                        material_eligible = (lambda row, power=party_power:
                                             _dungeon_is_eligible(ev, row, power, material_min_clear))
                    material_dungeon = (_choose_material_farm_dungeon(
                        dungeons, party_power, materials, promotion_job, member_count, material_eligible,
                        exact_grade=boss_plan_min_kill is not None)
                        if promotion_job is not None else None)
                    if material_dungeon is not None:
                        dungeon = material_dungeon
                        dungeon_reason = "PROMOTION_MATERIAL_DEFICIT"
                        if boss_plan_min_kill is not None and not reserve_run:
                            boss_kill = _boss_kill_rate(ev, dungeon, party_power)
                clear_rate = _dungeon_clear_rate(ev, dungeon, party_power)
                run_escape_probability = (escape_base if clear_rate is None else escape_base * clear_rate)
                base_escape_probability = run_escape_probability
                if boss_kill is not None:
                    # A kill opens the central gate; after three losses the heavily injured squad is routed.
                    run_escape_probability *= boss_kill + (1.0 - boss_kill) * boss_failed_escape
                run_ms = int(round(_run_minutes(ev, scenario, dungeon["grade"], run_escape_probability) * MINUTE_MS))
                if boss_kill is not None:
                    run_ms += int(round(_boss_attempt_seconds(ev, dungeon["grade"], boss_kill) * 1000))
                if mining_plan:
                    run_ms += int(round(mining_plan["activities_per_run"] * mining_plan["seconds_per_activity"] * 1000))
                next_pending_recovery, recovery_minutes = _consume_boss_recovery_hazard(pending_recovery_minutes, ev, boss_kill)
                recovery_ms = int(round(recovery_minutes * MINUTE_MS))
                if current_time + run_ms > horizon_end_ms:
                    today["session_end_reason"] = "HORIZON"
                    break
                if daily_play_cap_ms is not None and today["play_ms"] + run_ms > daily_play_cap_ms:
                    today["session_end_reason"] = "DAILY_TIME_CAP"
                    break
                before_energy = energy
                pending_recovery_minutes = next_pending_recovery
                energy -= energy_cost
                run_count += 1
                session_runs += 1
                normalized_entry_grade = _normalized_grade(dungeon["grade"])
                if normalized_entry_grade not in grade_first_entry:
                    grade_first_entry[normalized_entry_grade] = {
                        "day": day + 1, "run": run_count, "playtime_ms": playtime_ms,
                        "dungeon_id": dungeon["dungeon_id"], "party_power": round(party_power, 3)}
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
                dungeon_key = dungeon["dungeon_id"]
                if dungeon_key not in static_reward_cache:
                    # Frozen catalogs and reference activity budgets do not change per run.
                    loot_projection = _expected_dungeon_loot_projection(
                        snapshot, dungeon,
                        observed_reward_eligible_kills=projected_eligible_kills,
                        observed_monster_battles=mean_battles,
                        observed_role_kills=observed_role_kills,
                        grade_exp=grade_exp,
                    )
                    mana_by_source: dict[str, dict[str, float]] = {}
                    target_mana_resources = _expected_target_mana_resources(
                        snapshot, dungeon,
                        observed_full_reward_battles=mean_full_reward_battles,
                        observed_repeat_battles=mean_repeat_battles,
                        observed_reward_eligible_kills=projected_eligible_kills,
                        observed_role_kills=observed_role_kills,
                        observed_repeat_kills=mean_repeat_kills,
                        mining=mining_plan,
                        by_source=mana_by_source,
                    )
                    target_resource_xp = sum(target_mana_resources.get(resource_id, 0.0) * weight
                                             for resource_id, weight in resource_weights.items())
                    equip_xp = projected_eligible_kills * grade_rule["equipment_chance"] \
                        * _mean_equipment_xp(snapshot, normalized_grade, equipment_exp)
                    safe_xp = (mean_reference_nondungeon_xp + target_resource_xp
                               + loot_projection["expected_skill_stone_xp"] + equip_xp)
                    static_reward_cache[dungeon_key] = (loot_projection, target_mana_resources,
                                                         mana_by_source, safe_xp, target_resource_xp)
                loot_projection, target_mana_resources, mana_by_source, safe_xp, target_resource_xp = static_reward_cache[dungeon_key]
                unsafe_xp = mean_failure_xp
                if uses_activity_xp:
                    # Escaped runs hunt until the port opens; use escaped samples when the reference has them.
                    safe_xp, unsafe_xp = activity_xp_by_dungeon[dungeon["dungeon_id"]]
                    if extra_mining > 0:
                        # Declared human mining the reference AI skipped; a failed run keeps the mean retained share.
                        mining_xp = extra_mining * _expected_mining_xp(snapshot, dungeon, mining_plan["score_fraction"])
                        safe_xp += mining_xp
                        unsafe_xp += mining_xp * mean_retained_bp / 10000.0
                run_xp = _expected_run_xp(safe_xp, unsafe_xp, run_escape_probability)
                run_retention_factor = (run_escape_probability
                                        + (1.0 - run_escape_probability) * (mean_retained_bp / 10000.0))
                gained_levels = []
                if reserve_run:
                    # Reserve members level on their own; the main party's growth is untouched (conservative).
                    reserve_runs += 1
                else:
                    expected_xp_total += run_xp
                    # Every participating member receives the same expected settlement XP.
                    # Growth uses the authored continuous curve; XP at the tier cap is discarded.
                    char_level, char_exp, char_overflow, gained_levels = _apply_expected_character_xp(
                        char_level, char_exp, char_overflow, promotion, run_xp,
                        level_curve, promotion_level_caps)
                career_levelups += len(gained_levels)
                stat_points_gained_total += _apply_level_stat_points(growth_members, len(gained_levels))
                for resolved_level in gained_levels:
                    skill_distribution = _advance_skill_state(snapshot, skill_distribution, promotion, resolved_level)
                if gained_levels:
                    slot_skill_power = _expected_slot_skill_power(skill_distribution) * member_count
                for reached_level in gained_levels:
                    key = f"level{reached_level}"
                    if key in milestones and milestones[key] is None:
                        milestones[key] = {"run": run_count, "day": day + 1,
                                           "promotion": promotion,
                                           "time_ms": current_time + run_ms,
                                           "playtime_ms": playtime_ms + run_ms}

                level_before = account_level
                account_level, account_xp, raw_granted = _advance_expedition_account_progression(
                    account_level, account_xp, award=account_xp_award, step=account_step, rules=account_rules)
                granted = 0
                if raw_granted:
                    energy_after_grant = _apply_level_energy(energy, raw_granted, hold_max)
                    granted = energy_after_grant - energy
                    energy = energy_after_grant
                    account_level_energy_total += granted
                    if energy >= energy_cap:
                        recharge_credit_ms = 0
                for milestone_level in level_milestones:
                    if level_before < milestone_level <= account_level:
                        level_milestone_hits[f"expedition_level{milestone_level}"] = {
                            "day": day + 1, "run": run_count, "playtime_ms": playtime_ms + run_ms}

                expected_equipment_rolls = projected_eligible_kills * grade_rule["equipment_chance"] * run_retention_factor
                for drop in _equipment_drop_distribution(snapshot, normalized_grade):
                    expected_equipment_counts[(drop["slot"], drop["family"], drop["power"])] += \
                        expected_equipment_rolls * drop["probability"]
                equipment_power = _expected_equipment_power(power_context, expected_equipment_counts)

                boss_essence_template = ""
                if boss_kill is not None:
                    boss_essence_template, essence_per_boss = _boss_essence_model(snapshot, dungeon)
                    boss_attempt_runs += 1
                    boss_expected_kills += boss_kill
                    if boss_essence_template:
                        # The kill puts the essence in the bag; it is kept on escape or by the failure retention.
                        kept = base_escape_probability + (1.0 - base_escape_probability) * (mean_retained_bp / 10000.0)
                        materials[boss_essence_template] += boss_kill * essence_per_boss * kept
                for resource_id, full_retention_units in loot_projection["expected_materials"].items():
                    if resource_id == boss_essence_template:
                        continue  # the declared boss plan replaces the cohort's boss-kill share for this run
                    materials[resource_id] += full_retention_units * run_retention_factor
                if drop_engraving:
                    engraving_rolls += loot_projection["expected_engraving_scrolls"] * run_retention_factor

                target_mana_gold = sum(target_mana_resources.get(resource_id, 0.0) * rate
                                       for resource_id, rate in mana_rates.items())
                meso_multiplier_bp = (monthly_terms["meso_multiplier_bp"]
                                      if monthly_terms is not None and current_time < monthly_expires_at_ms else 10000)
                meso_scale = run_retention_factor * meso_multiplier_bp / 10000.0
                gold += (target_mana_gold + base_gold) * meso_scale
                meso_income["base_gold"] += base_gold * meso_scale
                for source, resources in mana_by_source.items():
                    meso_income["mana_" + source] += meso_scale * sum(
                        resources.get(resource_id, 0.0) * rate for resource_id, rate in mana_rates.items())
                refine_gold_cost = _expected_refine_gold_cost(refine_gold_costs, _minimum_power_band_share(
                    engraving_tiers, engraving_rolls, engraving_sockets, refine_rolls))
                if drop_engraving and refine_gold_cost > 0:
                    # Refine: 1 stone + meso -> one keep-best reroll of an occupied socket (unprotected only
                    # where it cannot lose power). Stones wait until a chaos scroll has filled a socket. The
                    # next promotion's meso cost is kept in reserve so refining never delays a promotion.
                    refine_stock += loot_projection.get("expected_refine_stones", 0.0) * run_retention_factor
                    next_job = promotion_jobs.get(promotion) if promotion < max_promotion else None
                    reserve_gold = float(next_job["gold_cost"] * member_count) if next_job else 0.0
                    refines = (min(refine_stock, max(0.0, gold - reserve_gold) / refine_gold_cost)
                               if engraving_rolls >= 1.0 else 0.0)
                    if refines > 0:
                        refine_stock -= refines
                        gold -= refines * refine_gold_cost
                        refine_meso_spent += refines * refine_gold_cost
                        refine_rolls += refines

                promotion_started = None
                if (promotion < max_promotion and char_level >= promotion_level_caps[promotion]
                        and active_promotion_job is None):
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
                            meso_income["spent_promotion"] += needed_gold
                            for resource_id, amount in needed_materials.items():
                                materials[resource_id] -= amount
                            complete_at = current_time + run_ms + recovery_ms + int(job["duration_ms"])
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
                                char_exp, char_overflow = 0.0, 0.0
                                overflow_levels = []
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
                    "expected_mana_resource_xp": round(target_resource_xp, 6),
                    "expected_mana_resources": {key: round(value, 6) for key, value in target_mana_resources.items()},
                    "expected_monster_drop_material_units": round(sum(loot_projection["expected_materials"].values()), 6),
                    "projected_reward_eligible_kills": round(loot_projection["source_kills"], 6),
                    "character_level": char_level, "character_exp": round(char_exp, 6),
                    "character_overflow_exp": round(char_overflow, 6), "promotion": promotion,
                    "expected_equipment_power": round(equipment_power, 3),
                    "expected_slot_skill_power_party": round(slot_skill_power, 3),
                    "expected_gold": round(gold, 3),
                    "energy_before": before_energy, "energy_after": energy,
                    "expedition_level": account_level, "expedition_xp": account_xp,
                    "level_energy_granted": granted,
                    "monthly_meso_multiplier_bp": meso_multiplier_bp,
                    "clear_rate": None if clear_rate is None else round(clear_rate, 4),
                    "run_escape_probability": round(run_escape_probability, 4),
                    "run_minutes": round(run_ms / MINUTE_MS, 3),
                    "boss_failure_recovery_minutes": round(recovery_minutes, 3),
                    "engraving_power": round(engraving_power, 3),
                    "energy_bundles_purchased_total": energy_bundles_purchased,
                    "squad": "RESERVE" if reserve_run else "MAIN",
                })
                current_time += run_ms + recovery_ms
                boss_recovery_minutes += recovery_minutes
                playtime_ms += run_ms
                today["runs"] += 1
                today["reserve_runs"] = today.get("reserve_runs", 0) + (1 if reserve_run else 0)
                today["play_ms"] += run_ms
                frontier = _choose_dungeon_by_clear(dungeons, main_power, ev, min_clear)
                today.update({
                    "party_power": round(main_power, 3), "frontier_dungeon_id": frontier["dungeon_id"],
                    "frontier_recommended_power": frontier["recommended_power"],
                    "frontier_clear_rate": (None if _dungeon_clear_rate(ev, frontier, main_power) is None
                                            else round(_dungeon_clear_rate(ev, frontier, main_power), 4)),
                    "character_level": char_level, "promotion": promotion,
                    "expedition_level": account_level, "gold": round(gold, 3), "crystals": crystals,
                    "energy_end": energy,
                    "bottleneck": _growth_bottleneck(
                        char_level=char_level, level_cap=promotion_level_caps[promotion],
                        promotion=promotion, max_promotion=max_promotion,
                        promotion_active=active_promotion_job is not None,
                        promotion_job=promotion_jobs.get(promotion), gold=gold, materials=materials,
                        member_count=member_count, dungeons=dungeons, frontier=frontier,
                        is_material_eligible=lambda row, power=main_power: _dungeon_is_eligible(
                            ev, row, power, material_min_clear) and (
                            boss_plan_min_kill is None
                            or (_boss_kill_rate(ev, row, power) or 0.0) + 1e-9 >= boss_plan_min_kill)),
                })
                if active_promotion_job is not None and reserve_rule is None:
                    today["session_end_reason"] = "PROMOTION_STARTED"
                # Natural regeneration continues while the player is actively running expeditions.
                if energy < energy_cap:
                    recharge_credit_ms += run_ms + recovery_ms
                    gained = recharge_credit_ms // recharge_ms
                    if gained:
                        energy = min(float(energy_cap), energy + gained)
                        recharge_credit_ms -= gained * recharge_ms
                        if energy >= energy_cap:
                            recharge_credit_ms = 0
                previous_time = current_time
                if recovery_ms > 0:
                    today["energy_end"] = energy
                    today["session_end_reason"] = "BOSS_INJURY_RECOVERY"
                    break
                if active_promotion_job is not None and reserve_rule is None:
                    break

    final_slot_skill_power = slot_skill_power
    final_stat_power = (power_context["base_stat_power"]
                        + stat_points_gained_total * power_context["stat_point_score"])
    final_party_power = (final_stat_power + _unique_power(snapshot, promotion, member_count)
                         + final_slot_skill_power + equipment_power + engraving_power)
    timeline = _daily_timeline(daily, int(scenario["horizon_days"]))
    for row in timeline:
        row["profile_id"] = profile["id"]
    played_days = [row for row in timeline if row["runs"] > 0]
    ev_summary = {
        "reference_profile_id": reference_profile_id,
        "reference_expeditions": len(samples),
        "failure_reference_profile_id": failure_profile_id,
        "failure_reference_expeditions": len(failure_samples),
        "clear_gate": ("CAMPING_ESCAPE_MODEL" if ev.get("escape_model") else "BENCH_CLEAR_CURVE")
        if _has_clear_gate(ev) else "RECOMMENDED_POWER",
        "min_clear_rate": min_clear if _has_clear_gate(ev) else None,
        "material_min_clear_rate": material_min_clear if _has_clear_gate(ev) else None,
        "expedition_level_rule": account_rules["mode"],
        "daily_play_minutes_cap": profile_ev.get("daily_play_minutes"),
        "played_days": len(played_days),
        "mean_daily_play_minutes": round(sum(row["play_minutes"] for row in played_days)
                                         / max(1, len(played_days)), 3),
        "mean_daily_runs": round(sum(row["runs"] for row in played_days) / max(1, len(played_days)), 3),
        "mean_run_escape_probability": round(sum(row["run_escape_probability"] for row in rows)
                                             / max(1, len(rows)), 4),
        "session_end_reasons": {reason: sum(1 for row in played_days if row["session_end_reason"] == reason)
                                for reason in sorted({row["session_end_reason"] for row in played_days})},
        "drop_engraving_scrolls": round(engraving_rolls, 3) if drop_engraving else None,
        "engraving_occupied_sockets": (round(_engraving_occupied_sockets(engraving_rolls, engraving_sockets), 3)
                                       if drop_engraving else None),
        "engraving_refine_rolls": round(refine_rolls, 3) if drop_engraving else None,
        "engraving_refine_meso_spent": round(refine_meso_spent, 3) if drop_engraving else None,
        "engraving_refine_stones_unspent": round(refine_stock, 3) if drop_engraving else None,
        "engraving_refine_stones_daily_income": round(refine_stone_income_total, 3),
        # Meso ledger: income by source (mana split battle_bundle / monster / mining) and sinks.
        "meso_income_by_source": {key: round(value, 3) for key, value in sorted(meso_income.items())
                                  if not key.startswith("spent_")},
        "meso_spent_promotion": round(meso_income["spent_promotion"], 3),
        "mining_activities_per_run": mining_plan["activities_per_run"] if mining_plan else 0.0,
        "combat_power_multiplier": float(ev.get("combat_power_multiplier", 1.0) or 1.0),
        "boss_join_attempts": float((boss_plan or {}).get("join_attempts", 1) or 1) if boss_plan else None,
        "reserve_squad_runs": reserve_runs if reserve_rule else None,
        "boss_attempt_runs": boss_attempt_runs if boss_plan else None,
        "boss_failure_recovery_minutes": round(boss_recovery_minutes, 3) if boss_plan else None,
        "boss_expected_kills": round(boss_expected_kills, 3) if boss_plan else None,
        "reserve_squad_power": round(reserve_power, 3) if reserve_rule and reserve_power else None,
        "energy_bundles_purchased": energy_bundles_purchased,
        "purchase_crystals_spent": purchase_crystals_spent,
        "crystal_income_total": crystal_income_total,
        "final_engraving_power": round(engraving_power, 3),
        "expedition_level_milestones": {f"expedition_level{level}": level_milestone_hits.get(
            f"expedition_level{level}") for level in level_milestones},
        "promotion_complete_days": {f"promotion{row['promotion_to']}": row["day"]
                                    for row in promotion_events if row["kind"] == "PROMOTION_COMPLETE"},
        "grade_first_entry": grade_first_entry,
        "plateaus": _plateaus(timeline, int(ev.get("plateau_days", 5)), float(ev.get("plateau_power_pct", 3))),
    }
    return {
        "profile_id": profile["id"], "reference_run_count": len(samples),
        "ev_model": ev_summary,
        "daily_rows": timeline,
        "safe_escape_probability": safe_escape_probability,
        "mean_observed_failure_xp": mean_failure_xp, "reference_mean_safe_exit_xp": mean_safe_xp,
        "mean_expected_xp_per_run": round(
            _expected_run_xp(mean_safe_xp, mean_failure_xp, safe_escape_probability), 6),
        "projected_mean_expected_xp_per_run": (round(expected_xp_total / (run_count - reserve_runs), 6)
                                               if run_count > reserve_runs else 0.0),
        "mean_monster_battles": mean_battles,
        "mean_full_reward_battles": round(mean_full_reward_battles, 6),
        "mean_repeat_battles": round(mean_repeat_battles, 6),
        "mean_reward_eligible_kills": mean_eligible_kills,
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
        "remaining_crystals": crystals,
        "monthly_pass_modelled": monthly_terms is not None,
        "monthly_pass_daily_crystals_granted": monthly_crystals_granted,
        "monthly_pass_expires_at_ms": monthly_expires_at_ms if monthly_terms is not None else None,
        "monthly_pass_meso_multiplier_bp": monthly_terms["meso_multiplier_bp"] if monthly_terms is not None else 10000,
        "total_playtime_ms": playtime_ms,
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
    reference_manifest, reference_manifest_hash = _reference_manifest_identity(reference)
    reference_rows = build_reference_rows(snapshot, reference, safe_escape_probability, reference_manifest)
    profiles = [project_profile(snapshot, scenario, profile, reference_rows, safe_escape_probability, reference,
                                reference_manifest)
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
        "injury_downtime_modelled": float((scenario.get("ev_model", {}).get("boss_attempt") or {}).get("failure_recovery_minutes", 0)) > 0,
        "injury_downtime_scope": "BOSS_PLAN_FAILURE_ONLY; successful retries and ordinary-fight injuries remain approximations",
        "combat_replayed_per_projection_run": False,
        "source_reward_numbers_invented": False,
        "notes": [
            "Monster hunting intensity comes from actual runtime reference expeditions before retention.",
            "The 80% safe-exit assumption changes retention only; it does not fabricate kills or drops.",
            "활동 경험치 규칙에서는 실제 처치 관측량과 대상 던전의 몬스터별 경험치를 사용합니다. 자원·장비·스킬석은 경험치를 주지 않습니다.",
            "Target-dungeon monster drops use DungeonMonsterPoolData weights plus MonsterDropData chance/quantity/grade gates while preserving the observed reference battle and reward-eligible-kill budget; event-only MonsterEncounterPoolData is not extrapolated across dungeons.",
            "활동 경험치의 실패 분기는 실패 표본의 처치량과 각 표본의 탈출 보존율을 대상 던전 경험치에 적용합니다.",
            "채광·보스의 등급 간 예측은 기준 표본 경험치에 DB 등급별 기본값 비율을 적용한 근사이며 전투 재실행 결과가 아닙니다.",
            "Login-window duration is ignored: each play session spends all currently available energy, including same-session +100 expedition-level rewards.",
            "Only expeditions completing within the observation horizon are projected; a continuing session skips overlapping later login windows instead of rewinding the clock.",
            "Equipment upgrades use the authored normal-equipment chance, slot/level weights and EquipmentCatalogData powerScore as an expected-inventory approximation.",
            "Before every run, the model selects the highest-recommended-power enabled dungeon that the current expected party power meets.",
            "General slot-skill matching power is included as an expected-value projection using authored slot unlocks, level offer chance/fail-streak rules, and the conservative minimum offered grade.",
            "Profiles with monthly_pass=true receive the authored purchase-day/daily crystal grants until expiry and the authored regular-exploration meso multiplier while active.",
            "Engraving maintenance/upgrade power is not projected by this specialized growth-sizing model; the engraving_budget label therefore does not imply engraving-inclusive matching power.",
            "Promotion costs use three members' authored gold/material requirements; competent-player scheduling assumes the three member jobs share one authored duration in parallel.",
            "Promotion keeps the continuous level, opens the next tier level cap, and increases unique-skill matching power; XP earned at a tier cap is discarded.",
        ],
        "profiles": [{k: v for k, v in row.items() if k not in {"run_rows", "daily_rows"}} for row in profiles],
    }
    if scenario.get("ev_model"):
        report["ev_model"] = {
            "evidence": scenario["ev_model"]["evidence"],
            "notes": [
                "ev_model가 있으면 위의 '권장 전투력 이상이면 진입' 규칙 대신, 전투 벤치로 측정한 전투력 비율→클리어율 곡선에서 최소 클리어율을 넘는 가장 높은 던전을 고릅니다.",
                "탐험 1회의 탈출 확률은 CLI safe_escape_probability(플레이어 탈출 실력) × 곡선 클리어율입니다. 보존율·장비·재료·골드도 탐험별 탈출 확률로 계산합니다.",
                "탐험 1회 시간은 run_minutes_by_grade(등급별 탈출/실패 시간)를 탈출 확률로 가중합니다. daily_play_minutes가 있으면 그날 누적 플레이 시간이 상한을 넘기 전에 멈춥니다.",
                "에너지 구매는 제품 규칙 ENERGY_PURCHASE_AMOUNT/CRYSTAL_COST/ENERGY_HOLD_MAX를 따르며, 에너지가 떨어졌을 때 그날 남은 묶음 수·보유 결정·보유 상한 안에서 삽니다.",
                "각인은 선언한 등급(T7 등)의 소켓당 EngravingRuleData.powerScore를 하루 sockets_per_day씩 채우는 예산 가정이며 비용·실패는 계산하지 않습니다.",
                "정체 구간은 최전선 던전 상승·승급·레벨업이 없고 파티 전투력 증가가 plateau_power_pct 미만인 날이 plateau_days 이상 이어진 구간입니다.",
            ],
        }
    # Do not publish mixed inputs under the original content-addressed snapshot ID.
    snapshot.verify()
    _verify_reference_unchanged(reference, reference_manifest_hash)
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "good_player_report.json", report)
    write_csv(output / "reference_runs.csv", reference_rows)
    write_csv(output / "profile_summary.csv", report["profiles"])
    write_csv(output / "progression_timeline.csv", [run for profile in profiles for run in profile["run_rows"]])
    if scenario.get("ev_model"):
        write_csv(output / "daily_timeline.csv", [row for profile in profiles for row in profile["daily_rows"]])
    return report
