"""Deterministic player policy decisions for the offline account simulator.

This module never mutates account state.  It only turns state exported by the
runtime adapter into actions that the adapter may validate and execute.  When
the exported state is too weak to make a defensible choice, the policy returns
a delay reason instead of inventing a reward, item score, skill score, or win
probability.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any, Iterable


ACTIVE_JOB_STATES = {"RUNNING", "READY"}
LEGACY_AUTO_DIRECTIVES = {"SAFE", "FAST", "TREASURE", "BOSS"}
# AutoExplorationPolicyCatalogLogic:GetCanonicalStrategyIds() is the authored
# strategy-plan contract used by current auto exploration.  These are not
# AutoDirectiveData rows, but the product explicitly accepts them at the same
# simulation entry point (IsAcceptedSimulationDirective).
CANONICAL_AUTO_STRATEGIES = {
    "BOSS", "MONSTER_HUNT", "TREASURE", "TREASURE_HUNTER", "BALANCE", "PARTY_HUNT",
}
AUTO_DIRECTIVES = LEGACY_AUTO_DIRECTIVES | CANONICAL_AUTO_STRATEGIES
FIVE_THEME_PREFIXES = (
    "MAT_FOREST_ESSENCE",
    "MAT_RUINS_ESSENCE",
    "MAT_SNOW_ESSENCE",
    "MAT_LAVA_ESSENCE",
    "MAT_UNDERWATER_ESSENCE",
)


@dataclass(frozen=True)
class PolicyAction:
    kind: str
    params: dict[str, Any]
    domain: str
    reason: str
    resource_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _characters(state: dict[str, Any]) -> list[dict[str, Any]]:
    """Accept the common exported character envelopes without guessing data."""
    direct = state.get("characters")
    if isinstance(direct, list):
        return [row for row in direct if isinstance(row, dict)]
    if isinstance(direct, dict):
        nested = direct.get("characters")
        if isinstance(nested, list):
            return [row for row in nested if isinstance(row, dict)]
        return [row for key, row in direct.items()
                if key != "schemaVersion" and isinstance(row, dict) and row.get("characterId")]
    data = _dict(state.get("characterData"))
    nested = data.get("characters")
    if isinstance(nested, list):
        return [row for row in nested if isinstance(row, dict)]
    if isinstance(nested, dict):
        return [row for key, row in nested.items()
                if key != "schemaVersion" and isinstance(row, dict) and row.get("characterId")]
    return []


def _jobs(state: dict[str, Any]) -> list[dict[str, Any]]:
    candidates: list[Any] = []
    for key in ("facility", "facilityState", "lifecycle", "pending", "pendingJobs", "jobs"):
        value = state.get(key)
        if isinstance(value, dict):
            candidates.append(value.get("jobs", value if key == "jobs" else None))
            lifecycle = value.get("lifecycle")
            if isinstance(lifecycle, dict):
                candidates.append(lifecycle.get("jobs"))
    # PendingJobs.jobs contains exploration jobs; lifecycle.jobs is a separate
    # collection. An empty exploration mapping must not mask READY promotions.
    result = []
    seen: set[tuple[str, str]] = set()
    for candidate in candidates:
        entries = candidate.items() if isinstance(candidate, dict) else enumerate(candidate) if isinstance(candidate, list) else ()
        for key, row in entries:
            if key == "schemaVersion" or not isinstance(row, dict):
                continue
            copied = dict(row)
            copied.setdefault("jobId", str(key))
            identity = (str(copied["jobId"]), str(copied.get("kind", copied.get("jobKind", ""))))
            if identity not in seen:
                result.append(copied)
                seen.add(identity)
    return result


def _inventory_entries(state: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("inventory", "inventoryData"):
        value = state.get(key)
        if isinstance(value, list):
            return [row for row in value if isinstance(row, dict)]
        if isinstance(value, dict):
            for nested_key in ("items", "equipment", "entries"):
                nested = value.get(nested_key)
                if isinstance(nested, list):
                    return [row for row in nested if isinstance(row, dict)]
                if isinstance(nested, dict):
                    result = []
                    for item_key, row in nested.items():
                        if item_key == "schemaVersion" or not isinstance(row, dict):
                            continue
                        copied = dict(row)
                        copied.setdefault("itemInstanceId", str(item_key))
                        result.append(copied)
                    return result
    return []


def _inventory_stackables(state: dict[str, Any]) -> dict[str, Any] | None:
    for key in ("inventory", "inventoryData"):
        value = state.get(key)
        if isinstance(value, dict) and isinstance(value.get("stackables"), dict):
            return value["stackables"]
    return None


def _wallets(state: dict[str, Any]) -> Iterable[dict[str, Any]]:
    for container in (state, _dict(state.get("resources")), _dict(state.get("resourceData"))):
        wallet = container.get("wallet") if isinstance(container, dict) else None
        if isinstance(wallet, dict):
            yield wallet
        balances = container.get("balances") if isinstance(container, dict) else None
        if isinstance(balances, dict):
            yield balances


def resource_amount(state: dict[str, Any], resource_id: str) -> int | None:
    """Return an observed balance, or None when the state does not expose it."""
    resources = state.get("resources", state.get("resourceData"))
    if resource_id == "gold" and isinstance(resources, dict):
        gold = resources.get("gold")
        if isinstance(gold, (int, float)):
            return int(gold)
        if "gold" in resources:
            return None
    found = False
    total = 0
    wallet_exposed = False
    for wallet in _wallets(state):
        wallet_exposed = True
        if resource_id in wallet and isinstance(wallet[resource_id], (int, float)):
            found = True
            total = max(total, int(wallet[resource_id]))
    stackables = _inventory_stackables(state)
    if stackables is not None:
        if resource_id in stackables:
            amount = stackables[resource_id]
            return int(amount) if isinstance(amount, (int, float)) else None
        if resource_id.startswith("MAT_") or resource_id.lower() in {
                "mastery_stone", "engraving_scroll_chaos", "engraving_refine_stone"}:
            return 0
    for entry in _inventory_entries(state):
        item_id = entry.get("itemId", entry.get("resourceId", entry.get("templateId")))
        if item_id == resource_id:
            amount = entry.get("amount", entry.get("quantity", entry.get("count", 1)))
            if isinstance(amount, (int, float)):
                found = True
                total += int(amount)
    if found:
        return total
    # Wallet payloads are sparse ledgers; an absent known wallet key has zero balance.
    if wallet_exposed and resource_id in {
            "dimension_crystal", "expedition_token", "scout_ticket", "scout_instant_ticket",
            "promotion_speed_ticket", "inheritance_booster", "appearance_token", "rename_token"}:
        return 0
    return None


def promotion_requirements(snapshot: Any, promotion: int) -> dict[str, Any] | None:
    """Read the actual five-material promotion recipe from LifecycleJobData."""
    try:
        row = next(row for row in snapshot.rows("LifecycleJobData")
                   if row.get("ruleId") == f"PROMOTE_{promotion}")
    except (StopIteration, KeyError, ValueError):
        return None
    costs: dict[str, int] = {}
    for index in range(1, 6):
        item = row.get(f"cost{index}Id", "")
        raw = row.get(f"cost{index}Amount", "")
        if not item:
            continue
        try:
            amount = int(raw)
        except (TypeError, ValueError):
            return None
        costs[item] = amount
    try:
        return {
            "promotion": promotion,
            "duration_ms": int(row.get("durationMs", "0")),
            "gold_cost": int(row.get("goldCost", "0")),
            "costs": costs,
        }
    except (TypeError, ValueError):
        return None


def _max_character_level(snapshot: Any) -> int | None:
    try:
        levels = [int(row["level"]) for row in snapshot.rows("LevelGrowthData")]
    except (KeyError, TypeError, ValueError):
        return None
    return max(levels) if levels else None


def promotion_level_cap(snapshot: Any, promotion: int) -> int | None:
    """Level a character must reach before promoting from `promotion` (continuous 1..max scale)."""
    try:
        for row in snapshot.rows("PromotionProgressionData"):
            if int(row["promotion"]) == int(promotion) and str(row.get("enabled", "true")).lower() == "true":
                cap = row.get("levelCap")
                if cap not in (None, ""):
                    return int(cap)
    except (KeyError, TypeError, ValueError):
        pass
    # Fixtures without per-tier caps keep the single max-level gate.
    return _max_character_level(snapshot)


def _max_promotion(snapshot: Any) -> int | None:
    try:
        promotions = [int(row["promotion"]) for row in snapshot.rows("PromotionProgressionData")
                      if str(row.get("enabled", "true")).lower() == "true"]
    except (KeyError, TypeError, ValueError):
        # The last authored PROMOTE_n job advances n -> n+1.
        try:
            promotions = [int(row["promotion"]) + 1 for row in snapshot.rows("LifecycleJobData")
                          if row.get("jobKind") == "PROMOTE" and str(row.get("promotion", "")).isdigit()]
        except (KeyError, TypeError, ValueError):
            return None
    return max(promotions) if promotions else None


def _policy_kind(snapshot: Any, profile: dict[str, Any]) -> str | None:
    maintenance = _dict(profile.get("maintenance"))
    value = str(profile.get("growth_policy", maintenance.get("growth_policy", "BALANCED"))).upper()
    try:
        authored = {str(row.get("policyId", "")).upper() for row in snapshot.rows("GrowthPolicyData")
                    if str(row.get("policyId", ""))}
    except (KeyError, ValueError):
        authored = set()
    if value in authored:
        return value
    return None


def _pending_offers(character: dict[str, Any]) -> list[dict[str, Any]]:
    pending = _dict(character.get("pendingLevelUps"))
    offers = pending.get("offersById")
    rows: list[dict[str, Any]] = []
    if isinstance(offers, list):
        rows = [row for row in offers if isinstance(row, dict)]
    elif isinstance(offers, dict):
        for offer_id, row in offers.items():
            if offer_id == "schemaVersion" or not isinstance(row, dict):
                continue
            copy = dict(row)
            copy.setdefault("offerId", offer_id)
            rows.append(copy)
    return sorted((row for row in rows if row.get("state", "PENDING") in {"PENDING", "SKILL_CHOICE"}),
                  key=lambda row: (int(row.get("level", 0) or 0), str(row.get("offerId", ""))))


def _pending_skill_choice(character: dict[str, Any]) -> tuple[str, list[dict[str, Any]]] | None:
    """Return only a choice with actual candidate records; never synthesize candidates."""
    for offer in _pending_offers(character):
        result = _dict(offer.get("result"))
        candidates = offer.get("skillChoices", offer.get("skills", offer.get("candidates")))
        if not candidates and str(offer.get("state", "")).upper() == "SKILL_CHOICE":
            candidates = list(result.get("generalSkillCandidates", []))
            inherited = result.get("inheritedSkillId")
            if inherited:
                candidates.append(inherited)
        if isinstance(candidates, list) and candidates:
            rows = []
            for candidate in candidates:
                if isinstance(candidate, str):
                    rows.append({"skillId": candidate})
                elif isinstance(candidate, dict):
                    rows.append(candidate)
            if rows:
                return str(offer.get("offerId", "")), rows
    pending = _dict(character.get("pendingSkillChoice"))
    candidates = pending.get("candidates")
    if pending and isinstance(candidates, list) and candidates:
        return str(pending.get("offerId", "")), [row if isinstance(row, dict) else {"skillId": row}
                                                    for row in candidates]
    return None


def _choose_measured_candidate(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Choose only when the runtime exported a comparable numeric utility/power."""
    scored: list[tuple[float, str, dict[str, Any]]] = []
    for row in candidates:
        score = row.get("powerScore", row.get("utilityScore"))
        skill_id = str(row.get("skillId", row.get("id", "")))
        if skill_id and isinstance(score, (int, float)):
            scored.append((float(score), skill_id, row))
    if len(scored) != len(candidates) or not scored:
        return None
    scored.sort(key=lambda item: (-item[0], item[1]))
    return scored[0][2]


def _choose_skill_candidate(character: dict[str, Any], candidates: list[dict[str, Any]],
                            profile: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    offered = [(str(row.get("skillId", row.get("id", ""))), row) for row in candidates]
    offered = [(skill_id, row) for skill_id, row in offered if skill_id]
    if not offered:
        return None, "NO_EXPORTED_SKILL_CANDIDATES"
    priority = profile.get("skill_priority", [])
    if isinstance(priority, list):
        by_id = {skill_id: row for skill_id, row in offered}
        for skill_id in priority:
            if str(skill_id) in by_id:
                return by_id[str(skill_id)], "PROFILE_SKILL_PRIORITY"
    return offered[0][1], "FIRST_OFFERED_FALLBACK"


def _skill_definition(snapshot: Any, skill_id: str) -> dict[str, Any] | None:
    if not skill_id:
        return None
    try:
        rows = snapshot.rows("SkillCatalogData")
    except (KeyError, ValueError):
        return None
    for row in rows:
        legacy_alias = str(row.get("legacyAlias", ""))
        if (str(row.get("skillId", "")) == skill_id or (legacy_alias != "" and legacy_alias == skill_id)) \
                and str(row.get("enabled", "true")).lower() == "true":
            return row
    return _monster_skill_definition(snapshot, skill_id)


def _monster_skill_definition(snapshot: Any, skill_id: str) -> dict[str, Any] | None:
    """SkillDefinitionCatalogLogic also registers every MonsterSkillData row (alias MONSTER_<monsterId>,
    requirements={}); level-up offers draw from these, so the policy must resolve them the same way."""
    try:
        rows = snapshot.rows("MonsterSkillData")
    except (KeyError, ValueError):
        return None
    for row in rows:
        monster_id = str(row.get("monsterId", ""))
        canonical = str(row.get("skillId", ""))
        if not canonical.startswith("skill_monster_") or not monster_id:
            continue
        if skill_id in (canonical, "MONSTER_" + monster_id):
            return {"skillId": canonical, "legacyAlias": "MONSTER_" + monster_id,
                    "kind": str(row.get("kind", "")).upper(), "grade": str(row.get("grade", "")).upper(),
                    "requirementsJson": "", "enabled": "true"}
    return None


def _canonical_skill_id(snapshot: Any, skill_id: str) -> str:
    definition = _skill_definition(snapshot, skill_id)
    return str(definition.get("skillId", "")) if definition is not None else ""


def _skill_requirements(definition: dict[str, Any]) -> dict[str, Any] | None:
    raw = definition.get("requirementsJson", "")
    if raw in (None, ""):
        return {}
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str):
        return None
    try:
        decoded = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return None
    return decoded if isinstance(decoded, dict) else None


def _normalize_attack_type(value: Any) -> str:
    lowered = str(value or "").lower()
    if lowered in {"magical", "magic"}:
        return "magic"
    if lowered in {"physical", "phys"}:
        return "physical"
    return lowered


def _equipped_items_for_character(state: dict[str, Any], character_id: str) -> list[dict[str, Any]]:
    by_id = {str(item.get("itemInstanceId", item.get("instanceId", ""))): item
             for item in _inventory_entries(state)}
    slots = _equipped_by_character(state).get(character_id, {})
    return [by_id[item_id] for item_id in (str(value) for value in slots.values()) if item_id in by_id]


def _skill_context(snapshot: Any, state: dict[str, Any], character: dict[str, Any]) -> dict[str, Any]:
    """Mirror the server's exported eligibility inputs without inventing combat power."""
    stats = {key: float(_dict(character.get("stats")).get(key, 0) or 0)
             for key in ("str", "agi", "int", "vit", "sense", "luck")}
    attack_type = _normalize_attack_type(character.get("weaponDamageType", character.get("attackType", "")))
    weapon_range = character.get("weaponRange", 0)
    try:
        weapon_range = float(weapon_range or 0)
    except (TypeError, ValueError):
        weapon_range = 0.0
    try:
        milli = float(snapshot.value("CombatRuntimeRuleData", "ruleId", "MILLI_PER_WORLD_UNIT", "numberValue"))
    except (AttributeError, KeyError, TypeError, ValueError):
        milli = 1000.0
    equipment_context = _dict(character.get("equipmentBonuses"))
    if equipment_context:
        for key in stats:
            raw = equipment_context.get(key, 0)
            if isinstance(raw, (int, float)) and not isinstance(raw, bool):
                stats[key] += float(raw)
        candidate_type = _normalize_attack_type(equipment_context.get("attackType", ""))
        if candidate_type:
            attack_type = candidate_type
        raw_range = equipment_context.get("rangeMilli", 0)
        if isinstance(raw_range, (int, float)) and not isinstance(raw_range, bool) and raw_range > 0 and milli > 0:
            weapon_range = float(raw_range) / milli
    role = " ".join(str(character.get(key, "")) for key in
                    ("roleLabel", "templateId", "characterId", "roleTag")).lower()
    if not attack_type:
        if "mage" in role or "magic" in role:
            attack_type = "magic"
        elif any(token in role for token in ("guardian", "scout", "physical")):
            attack_type = "physical"
    if weapon_range <= 0 and milli > 0:
        fallback_rule = ""
        if "scout" in role or "ranged" in role:
            fallback_rule = "SKILL_SCOUT_FALLBACK_RANGE_MILLI"
        elif attack_type == "magic":
            fallback_rule = "SKILL_MAGIC_FALLBACK_RANGE_MILLI"
        elif attack_type == "physical":
            fallback_rule = "SKILL_PHYSICAL_FALLBACK_RANGE_MILLI"
        if fallback_rule:
            try:
                weapon_range = float(snapshot.value("CombatRuntimeRuleData", "ruleId", fallback_rule,
                                                   "numberValue")) / milli
            except (AttributeError, KeyError, TypeError, ValueError):
                pass
    for item in _equipped_items_for_character(state, str(character.get("characterId", ""))):
        bonuses = _dict(item.get("bonuses"))
        for key in stats:
            raw = bonuses.get(key, 0)
            if isinstance(raw, (int, float)) and not isinstance(raw, bool):
                stats[key] += float(raw)
        for socket in _list(item.get("engravingSockets")):
            if not isinstance(socket, dict) or socket.get("occupied") is not True:
                continue
            option = str(socket.get("optionType", "")).upper()
            stat = option[5:].lower() if option.startswith("STAT_") else option.lower()
            value = socket.get("value", 0)
            if stat in stats and isinstance(value, (int, float)) and not isinstance(value, bool):
                stats[stat] += float(value)
        if str(item.get("slot", "")).upper() != "WEAPON":
            continue
        candidate_type = _normalize_attack_type(bonuses.get("attackType", item.get("attackType", "")))
        if candidate_type:
            attack_type = candidate_type
        raw_range = bonuses.get("rangeMilli", item.get("rangeMilli", 0))
        if isinstance(raw_range, (int, float)) and not isinstance(raw_range, bool) and raw_range > 0:
            weapon_range = float(raw_range) / milli if milli > 0 else 0.0
    return {"stats": stats, "weaponDamageType": attack_type, "weaponRange": weapon_range}


def _meets_skill_requirements(snapshot: Any, state: dict[str, Any], character: dict[str, Any],
                              definition: dict[str, Any]) -> bool:
    requirements = _skill_requirements(definition)
    if requirements is None:
        return False
    context = _skill_context(snapshot, state, character)
    required_type = requirements.get("weapon_damage_type")
    if required_type is not None and context["weaponDamageType"] != str(required_type).lower():
        return False
    minimum_range = requirements.get("weapon_range_min")
    maximum_range = requirements.get("weapon_range_max")
    if isinstance(minimum_range, (int, float)) and context["weaponRange"] < float(minimum_range):
        return False
    if isinstance(maximum_range, (int, float)) and context["weaponRange"] > float(maximum_range):
        return False
    for stat in ("str", "agi", "int", "vit", "sense", "luck"):
        minimum = requirements.get(f"{stat}_min")
        if isinstance(minimum, (int, float)) and context["stats"][stat] < float(minimum):
            return False
    any_minimum = requirements.get("any_stat_min")
    if isinstance(any_minimum, dict) and any_minimum:
        passed = any(isinstance(minimum, (int, float))
                     and context["stats"].get(str(stat), 0.0) >= float(minimum)
                     for stat, minimum in any_minimum.items())
        if not passed:
            return False
    return True


def _skill_slot_rules(snapshot: Any, promotion: int) -> tuple[int, dict[int, dict[str, bool]]] | None:
    try:
        rows = [row for row in snapshot.rows("SkillSlotUnlockData")
                if str(row.get("enabled", "true")).lower() == "true"]
    except (KeyError, ValueError):
        return None
    parsed = []
    for row in rows:
        try:
            parsed.append((int(row["minPromotion"]), int(row["slotCount"]),
                           str(row["activeAllowed"]).lower() == "true",
                           str(row["topAllowed"]).lower() == "true"))
        except (KeyError, TypeError, ValueError):
            return None
    parsed.sort()
    unlocked = max((count for minimum, count, _, _ in parsed if minimum <= promotion), default=0)
    permissions = {count: {"active": active, "top": top}
                   for _, count, active, top in parsed}
    return unlocked, permissions


def _skill_system_limit(snapshot: Any, rule_id: str, default: int) -> int:
    try:
        return int(snapshot.value("SkillSystemRuleData", "ruleId", rule_id, "numberValue"))
    except (AttributeError, KeyError, TypeError, ValueError):
        return default


def _slot_accepts_skill(snapshot: Any, character: dict[str, Any], skill_id: str, slot: str,
                        state: dict[str, Any] | None = None) -> bool:
    definition = _skill_definition(snapshot, skill_id)
    rules = _skill_slot_rules(snapshot, int(character.get("promotion", 0) or 0))
    if definition is None or rules is None or not slot.startswith("slot") or not slot[4:].isdigit():
        return False
    index = int(slot[4:])
    unlocked, permissions = rules
    if index < 1 or index > unlocked or index not in permissions:
        return False
    kind = str(definition.get("kind", "")).upper()
    grade = str(definition.get("grade", "")).upper()
    if state is not None and not _meets_skill_requirements(snapshot, state, character, definition):
        return False
    permission = permissions[index]
    if kind == "ACTIVE" and not permission["active"]:
        return False
    if grade == "ULTIMATE" and not permission["top"]:
        return False
    slots = _dict(character.get("skillSlots"))
    canonical = str(definition.get("skillId", ""))
    if any(other != slot and _canonical_skill_id(snapshot, str(equipped)) == canonical
           for other, equipped in slots.items()):
        return False
    active_count = 0
    top_count = 0
    for other, equipped in slots.items():
        if other == slot or not equipped:
            continue
        other_definition = _skill_definition(snapshot, str(equipped))
        if other_definition is None:
            continue
        if str(other_definition.get("kind", "")).upper() == "ACTIVE":
            active_count += 1
        if str(other_definition.get("grade", "")).upper() == "ULTIMATE":
            top_count += 1
    if kind == "ACTIVE" and active_count >= _skill_system_limit(snapshot, "MAX_EQUIPPED_ACTIVE", 3):
        return False
    if grade == "ULTIMATE" and top_count >= _skill_system_limit(snapshot, "MAX_EQUIPPED_TOP", 1):
        return False
    return True


def _replacement_slot(snapshot: Any, character: dict[str, Any], selected_skill_id: str,
                      profile: dict[str, Any], state: dict[str, Any] | None = None, *,
                      monotonic_priority: bool = False) -> str | None:
    slots = _dict(character.get("skillSlots"))
    rules = _skill_slot_rules(snapshot, int(character.get("promotion", 0) or 0))
    if rules is None:
        return None
    unlocked, _ = rules
    for index in range(1, unlocked + 1):
        slot = f"slot{index}"
        if slots.get(slot, "") == "" and _slot_accepts_skill(snapshot, character, selected_skill_id, slot, state):
            return slot
    eligible = [f"slot{index}" for index in range(1, unlocked + 1)
                if _slot_accepts_skill(snapshot, character, selected_skill_id, f"slot{index}", state)]
    if not eligible:
        return None
    priority = profile.get("skill_priority", [])
    if isinstance(priority, list) and priority:
        rank = {_canonical_skill_id(snapshot, str(skill_id)) or str(skill_id): index
                for index, skill_id in enumerate(priority)}
        selected = _canonical_skill_id(snapshot, selected_skill_id) or selected_skill_id
        selected_rank = rank.get(selected)
        candidates = []
        for slot in eligible:
            index = int(slot[4:])
            skill_id = _canonical_skill_id(snapshot, str(slots.get(slot, ""))) or str(slots.get(slot, ""))
            old_rank = rank.get(skill_id, len(rank) + index)
            if monotonic_priority and selected_rank is not None and old_rank <= selected_rank:
                continue
            candidates.append((old_rank, index, slot))
        if not candidates:
            return None
        candidates.sort(reverse=True)
        return candidates[0][2]
    if monotonic_priority:
        return None
    preferred = f"slot{_skill_system_limit(snapshot, 'DEFAULT_REPLACEMENT_SLOT_INDEX', 1)}"
    return preferred if preferred in eligible else eligible[0]


def _skill_grade_economy(snapshot: Any) -> dict[str, dict[str, Any]]:
    try:
        rows = snapshot.rows("SkillGradeEconomyData")
    except (KeyError, ValueError):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        if str(row.get("enabled", "true")).lower() != "true":
            continue
        grade = str(row.get("grade", "")).upper()
        if grade:
            result[grade] = row
    return result


def _plan_owned_skill_acquisition(snapshot: Any, state: dict[str, Any], profile: dict[str, Any]) -> PolicyAction | None:
    """Acquire one strictly improving profile-priority skill through authored inventory actions."""
    priority = profile.get("skill_priority")
    if not isinstance(priority, list) or not priority:
        return None
    stackables = _inventory_stackables(state)
    if stackables is None:
        return None
    economy = _skill_grade_economy(snapshot)
    busy = _busy_character_ids(state)
    characters = [character for character in _characters(state)
                  if character.get("retired") is not True
                  and not str(character.get("runLockId", ""))
                  and str(character.get("characterId", "")) not in busy
                  and not _pending_offers(character)]
    characters.sort(key=lambda row: str(row.get("characterId", "")))
    for raw_skill_id in priority:
        definition = _skill_definition(snapshot, str(raw_skill_id))
        if definition is None:
            continue
        skill_id = str(definition.get("skillId", ""))
        stone_id = f"skill_stone.{skill_id}"
        for character in characters:
            slots = _dict(character.get("skillSlots"))
            if any(_canonical_skill_id(snapshot, str(value)) == skill_id for value in slots.values() if value):
                continue
            slot = _replacement_slot(snapshot, character, skill_id, profile, state,
                                     monotonic_priority=True)
            if slot is None:
                continue
            character_id = str(character.get("characterId", ""))
            if isinstance(stackables.get(stone_id), (int, float)) and int(stackables[stone_id]) > 0:
                return PolicyAction("USE_SKILL_STONE",
                                    {"character_id": character_id, "skill_id": skill_id,
                                     "replace_slot": slot},
                                    "skill", "OWNED_SKILL_STONE_PRIORITY_UPGRADE", stone_id)
            grade = str(definition.get("grade", "")).upper()
            rule = economy.get(grade)
            if rule is None or str(rule.get("exchangeSkillId", "")) != skill_id:
                continue
            fragment_id = str(rule.get("fragmentId", ""))
            try:
                exchange_cost = int(rule.get("exchangeCost", 0) or 0)
            except (TypeError, ValueError):
                continue
            balance = stackables.get(fragment_id, 0)
            if (exchange_cost > 0 and isinstance(balance, (int, float)) and not isinstance(balance, bool)
                    and int(balance) >= exchange_cost):
                return PolicyAction("EXCHANGE_SKILL_FRAGMENTS",
                                    {"character_id": character_id, "grade": grade, "skill_id": skill_id},
                                    "skill", "FRAGMENT_EXCHANGE_FOR_PRIORITY_SKILL", fragment_id)
    return None


def _equipment_catalog(snapshot: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    source_categories: dict[str, str] = {}
    try:
        for source in snapshot.rows("WeaponSourceData"):
            source_id = str(source.get("sourceItemId", ""))
            category = str(source.get("weaponCategory", "")).upper()
            if source_id and category:
                source_categories[source_id] = category
    except (KeyError, ValueError):
        pass
    try:
        rows = snapshot.rows("EquipmentCatalogData")
    except (KeyError, ValueError):
        return result
    for row in rows:
        template_id = str(row.get("templateId", ""))
        if not template_id:
            continue
        typed = dict(row)
        for key in ("level", "powerScore", "attack"):
            try:
                typed[key] = float(row.get(key, "") or 0)
            except (TypeError, ValueError):
                typed[key] = 0.0
        source_id = str(row.get("sourceItemId", ""))
        if source_id in source_categories:
            typed["weaponCategory"] = source_categories[source_id]
        result[template_id] = typed
    return result


def _equipped_by_character(state: dict[str, Any]) -> dict[str, dict[str, str]]:
    inventory = _dict(state.get("inventory", state.get("inventoryData")))
    equipped = inventory.get("equippedByCharacter")
    if not isinstance(equipped, dict):
        return {}
    return {str(character_id): slots for character_id, slots in equipped.items()
            if character_id != "schemaVersion" and isinstance(slots, dict)}


def _weapon_family(item: dict[str, Any], catalog: dict[str, dict[str, Any]]) -> str:
    template_id = str(item.get("templateId", ""))
    row = catalog.get(template_id, {})
    source_category = str(row.get("weaponCategory", "")).upper()
    canonical = {
        "ONE_HANDED_SWORD": "SWORD", "TWO_HANDED_SWORD": "SWORD",
        "STAFF": "STAFF", "WAND": "STAFF",
        "ONE_HANDED_BLUNT_WEAPON": "HAMMER", "TWO_HANDED_BLUNT": "HAMMER",
        "ONE_HANDED_AXE": "AXE", "TWO_HANDED_AXE": "AXE",
    }
    if source_category:
        return canonical.get(source_category, source_category)
    lowered = template_id.lower()
    for family, tokens in (
        ("SWORD", ("sword", "blade", "greatsword", "katana")),
        ("STAFF", ("staff", "wand", "rod", "focus")),
        ("BOW", ("bow",)),
        ("DAGGER", ("dagger", "twinblade")),
        ("SPEAR", ("spear",)),
        ("HAMMER", ("mace", "hammer")),
    ):
        if any(token in lowered for token in tokens):
            return family
    bonuses = _dict(item.get("bonuses"))
    attack_type = str(bonuses.get("attackType", ""))
    weapon_type = str(bonuses.get("weaponType", ""))
    return f"{attack_type}:{weapon_type}" if attack_type or weapon_type else "UNKNOWN"


def _nested_number(value: dict[str, Any], dotted: str) -> float:
    current: Any = value
    for token in dotted.split("."):
        if not isinstance(current, dict):
            return 0.0
        current = current.get(token)
    if isinstance(current, bool) or not isinstance(current, (int, float)):
        return 0.0
    return float(current)


def _equipment_score(item: dict[str, Any], weights: dict[str, Any]) -> float:
    bonuses = _dict(item.get("bonuses"))
    score = 0.0
    for key, raw_weight in weights.items():
        if isinstance(raw_weight, bool) or not isinstance(raw_weight, (int, float)):
            continue
        if str(key).startswith("bonuses.") or key in item:
            value = _nested_number(item, str(key))
        else:
            value = _nested_number(bonuses, str(key))
        score += value * float(raw_weight)
    return score


AUTO_DISMANTLE_FREE_SLOTS = 20


def _has_engraving(item: dict[str, Any]) -> bool:
    engravings = item.get("engravings")
    rows = engravings.values() if isinstance(engravings, dict) else engravings if isinstance(engravings, list) else []
    return any(isinstance(row, dict) and any(value for key, value in row.items() if key != "schemaVersion")
               for row in rows)


def _dismantle_actions(state: dict[str, Any], keep: set[str] = frozenset(),
                       free_slots: int = AUTO_DISMANTLE_FREE_SLOTS) -> list[PolicyAction]:
    """Keep free equipment slots before the next expedition like a player clearing the bag: dismantle
    unequipped, unlocked, unengraved, decomposable equipment, weakest first. A settlement whose drops
    do not fit blocks with INVENTORY_FULL (SettlementLogic), which stops a heavy-play cohort account."""
    inventory = _dict(state.get("inventory", state.get("inventoryData")))
    capacity = int(inventory.get("capacity", 0) or 0)
    items = _inventory_entries(state)
    excess = len(items) - max(0, capacity - free_slots)
    if capacity <= 0 or excess <= 0:
        return []
    equipped = {str(item_id) for slots in _equipped_by_character(state).values()
                for key, item_id in slots.items() if key != "schemaVersion" and item_id}
    candidates = [item for item in items
                  if str(item.get("kind", "EQUIPMENT")).upper() == "EQUIPMENT"
                  and item.get("decomposable", True) is True and item.get("locked") is not True
                  and str(item.get("itemInstanceId", "")) not in equipped | set(keep)
                  and not _has_engraving(item)]
    candidates.sort(key=lambda item: (int(item.get("powerScore", 0) or 0), int(item.get("equipmentLevel", 0) or 0),
                                      str(item.get("itemInstanceId", ""))))
    return [PolicyAction("DISMANTLE_EQUIPMENT", {"item_instance_id": str(item["itemInstanceId"])},
                         "inventory", "KEEP_FREE_EQUIPMENT_SLOTS")
            for item in candidates[:excess]]


def _equipment_actions(snapshot: Any, state: dict[str, Any], profile: dict[str, Any]) -> list[PolicyAction]:
    policy = _dict(profile.get("equipment_policy"))
    mode = str(policy.get("mode", "HIGHEST_LEVEL_SAME_FAMILY")).upper()
    weights = policy.get("stat_weights", {})
    if mode == "STAT_HEURISTIC" and not isinstance(weights, dict):
        return []
    catalog = _equipment_catalog(snapshot)
    items = {str(item.get("itemInstanceId", item.get("instanceId", ""))): item
             for item in _inventory_entries(state)
             if str(item.get("itemInstanceId", item.get("instanceId", "")))}
    equipped = _equipped_by_character(state)
    actions: list[PolicyAction] = []
    for character in sorted(_characters(state), key=lambda row: str(row.get("characterId", ""))):
        character_id = str(character.get("characterId", ""))
        if not character_id:
            continue
        current_slots = equipped.get(character_id, {})
        for field, slot_name in (("weapon", "WEAPON"), ("armor", "ARMOR"), ("accessory", "ACCESSORY")):
            current_id = str(current_slots.get(field, ""))
            current = items.get(current_id)
            candidates = [item for item in items.values()
                          if str(item.get("slot", "")).upper() == slot_name
                          and str(item.get("boundCharacterId", "")) in {"", character_id}]
            if not candidates:
                continue
            if slot_name == "WEAPON" and policy.get("same_weapon_family", True) is True and current is not None:
                family = _weapon_family(current, catalog)
                if family != "UNKNOWN":
                    candidates = [item for item in candidates if _weapon_family(item, catalog) == family]
            if not candidates:
                continue
            if mode == "STAT_HEURISTIC":
                scored = [(_equipment_score(item, weights), int(item.get("equipmentLevel", 0) or 0),
                           str(item.get("itemInstanceId", "")), item) for item in candidates]
                scored.sort(key=lambda row: (-row[0], -row[1], row[2]))
                chosen = scored[0][3]
                current_score = _equipment_score(current, weights) if current is not None else float("-inf")
                if current is not None and scored[0][0] <= current_score:
                    continue
                reason = "EXPLICIT_STAT_WEIGHT_HEURISTIC"
            else:
                candidates.sort(key=lambda item: (-int(item.get("equipmentLevel", 0) or 0),
                                                  -float(item.get("powerScore", 0) or 0),
                                                  str(item.get("itemInstanceId", ""))))
                chosen = candidates[0]
                current_level = int(current.get("equipmentLevel", 0) or 0) if current is not None else -1
                if current is not None and int(chosen.get("equipmentLevel", 0) or 0) <= current_level:
                    continue
                reason = "HIGHEST_AVAILABLE_EQUIPMENT_LEVEL"
            chosen_id = str(chosen.get("itemInstanceId", ""))
            if not chosen_id or chosen_id == current_id:
                continue
            # This candidate pool deliberately contains only unbound or already-target-owned items.
            # Product SwapEquipment is for an item equipped by another character and rejects an
            # unbound source. EquipItem itself replaces the target's same-slot item atomically.
            actions.append(PolicyAction(
                "EQUIP_ITEM",
                {"character_id": character_id, "item_instance_id": chosen_id},
                "equipment", reason, chosen_id))
    return actions


def _busy_character_ids(state: dict[str, Any]) -> set[str]:
    busy: set[str] = set()
    for job in _jobs(state):
        if str(job.get("state", "")).upper() in ACTIVE_JOB_STATES:
            character_id = str(job.get("characterId", ""))
            if character_id:
                busy.add(character_id)
    return busy


def _claimable_promotion_jobs(state: dict[str, Any]) -> list[dict[str, Any]]:
    return sorted((job for job in _jobs(state)
                   if str(job.get("kind", job.get("jobKind", ""))).upper() == "PROMOTE"
                   and str(job.get("state", "")).upper() == "READY"),
                  key=lambda row: str(row.get("jobId", "")))


def _job_kind(job: dict[str, Any]) -> str:
    return str(job.get("kind", job.get("jobKind", ""))).upper()


def _claimable_jobs(state: dict[str, Any], kinds: set[str]) -> list[dict[str, Any]]:
    return sorted((job for job in _jobs(state)
                   if _job_kind(job) in kinds and str(job.get("state", "")).upper() == "READY"),
                  key=lambda row: str(row.get("jobId", "")))


def _lifecycle_refresh_needed(state: dict[str, Any], kinds: set[str], now_ms: int) -> bool:
    del now_ms
    for job in _jobs(state):
        if _job_kind(job) not in kinds or str(job.get("state", "")).upper() != "RUNNING":
            continue
        return True
    return False


def _promotion_policy(profile: dict[str, Any]) -> tuple[str, int]:
    raw = _dict(profile.get("promotion_policy"))
    mode = str(raw.get("mode", "SEQUENTIAL")).upper()
    if mode not in {"SEQUENTIAL", "PARALLEL"}:
        mode = "SEQUENTIAL"
    minimum = raw.get("min_available_for_expedition", 3)
    if isinstance(minimum, bool) or not isinstance(minimum, int) or minimum < 1:
        minimum = 3
    return mode, minimum


def _available_character_ids(state: dict[str, Any], *, excluding: str = "") -> set[str]:
    busy = _busy_character_ids(state)
    return {str(character.get("characterId", "")) for character in _characters(state)
            if str(character.get("characterId", ""))
            and str(character.get("characterId", "")) != excluding
            and character.get("retired") is not True
            and not str(character.get("runLockId", ""))
            and str(_dict(character.get("injury")).get("severity", "NONE")).upper() == "NONE"
            and str(character.get("characterId", "")) not in busy}


def _roster_capacity(snapshot: Any, state: dict[str, Any]) -> int | None:
    root = state.get("characters")
    meta = _dict(root.get("characterMeta")) if isinstance(root, dict) else {}
    try:
        rows = snapshot.rows("CharacterGenerationRuleData")
        values = {str(row.get("ruleId", "")): int(row.get("numberValue", 0) or 0) for row in rows}
        base = int(meta.get("rosterBaseCapacity", values.get("ROSTER_BASE_CAPACITY", 0)) or 0)
        max_extra = int(values.get("ROSTER_MAX_EXTRA_SLOTS", 0))
        extra = max(0, min(max_extra, int(meta.get("rosterExtraSlots", 0) or 0)))
    except (KeyError, TypeError, ValueError):
        return None
    capacity = base + extra
    return capacity if capacity > 0 else None


def _plan_auto_scout(snapshot: Any, state: dict[str, Any]) -> tuple[PolicyAction | None, dict[str, Any] | None]:
    lifecycle = _dict(_dict(state.get("pending")).get("lifecycle"))
    facilities = _dict(lifecycle.get("facilities"))
    active = [job for job in _jobs(state)
              if _job_kind(job) == "SCOUT" and str(job.get("state", "")).upper() in ACTIVE_JOB_STATES]
    scout_level = int(facilities.get("scout", 1) or 1)
    try:
        facility_row = next(row for row in snapshot.rows("LifecycleFacilityData")
                            if int(row.get("level", 0) or 0) == scout_level)
        scout_slots = int(facility_row.get("scoutSlots", 0) or 0)
    except (StopIteration, KeyError, TypeError, ValueError):
        scout_slots = 0
    if scout_slots < 1:
        return None, {"domain": "scout", "reason": "SCOUT_FACILITY_RULE_UNKNOWN",
                      "facility_level": scout_level}
    if len(active) >= scout_slots:
        return None, {"domain": "scout", "reason": "SCOUT_SLOTS_FULL",
                      "active_jobs": len(active), "slots": scout_slots}
    capacity = _roster_capacity(snapshot, state)
    current = sum(1 for character in _characters(state) if character.get("retired") is not True)
    if capacity is None:
        return None, {"domain": "scout", "reason": "ROSTER_CAPACITY_UNKNOWN"}
    if current + len(active) >= capacity:
        return None, {"domain": "scout", "reason": "ROSTER_CAPACITY_RESERVED",
                      "current": current, "reserved_scouts": len(active), "capacity": capacity}
    tickets = resource_amount(state, "scout_ticket")
    if tickets is not None and tickets < 1:
        return None, {"domain": "scout", "reason": "SCOUT_TICKET_LOW",
                      "missing": {"scout_ticket": {"owned": tickets, "required": 1}}}
    # The runtime chooses the first free authored scout slot when character_id is empty.
    return PolicyAction("START_SCOUT", {"character_id": ""}, "scout",
                        "AUTO_SCOUT_CAPACITY_AND_TICKET_AVAILABLE", "scout_ticket"), None


def _plan_auto_heal(state: dict[str, Any]) -> tuple[PolicyAction | None, dict[str, Any] | None]:
    busy = _busy_character_ids(state)
    active_clinic = sum(1 for job in _jobs(state)
                        if _job_kind(job) in {"HEAL_LIGHT", "HEAL_HEAVY"}
                        and str(job.get("state", "")).upper() in ACTIVE_JOB_STATES)
    if active_clinic >= 5:
        return None, {"domain": "heal", "reason": "CLINIC_FULL", "active_jobs": active_clinic}
    for character in sorted(_characters(state), key=lambda row: str(row.get("characterId", ""))):
        character_id = str(character.get("characterId", ""))
        if (not character_id or character.get("retired") is True or character_id in busy
                or str(character.get("runLockId", ""))):
            continue
        severity = str(_dict(character.get("injury")).get("severity", "NONE")).upper()
        if severity in {"HEAVY", "LIGHT"}:
            return PolicyAction("START_HEAL", {"character_id": character_id, "severity": severity}, "heal",
                                "AUTO_HEAL_" + severity + "_INJURY", character_id), None
    return None, None


def _promotion_material_delay(snapshot: Any, state: dict[str, Any], character: dict[str, Any]) -> dict[str, Any] | None:
    promotion = int(character.get("promotion", character.get("rank", 0)) or 0)
    recipe = promotion_requirements(snapshot, promotion)
    if recipe is None:
        return {"domain": "promotion", "reason": "PROMOTION_RECIPE_UNKNOWN",
                "character_id": str(character.get("characterId", "")), "promotion": promotion}
    missing: dict[str, dict[str, int]] = {}
    for resource_id, required in recipe["costs"].items():
        observed = resource_amount(state, resource_id)
        if observed is not None and observed < required:
            missing[resource_id] = {"required": required, "owned": observed}
    gold = resource_amount(state, "gold")
    if gold is not None and gold < recipe["gold_cost"]:
        missing["gold"] = {"required": recipe["gold_cost"], "owned": gold}
    if missing:
        return {"domain": "promotion", "reason": "PROMOTION_RESOURCES_LOW",
                "character_id": str(character.get("characterId", "")), "promotion": promotion,
                "missing": missing, "five_theme_recipe": len(recipe["costs"]) == 5}
    return None


def plan_maintenance(snapshot: Any, state: dict[str, Any], profile: dict[str, Any], now_ms: int) -> dict[str, Any]:
    """Return adapter actions and explicit reasons for choices that cannot be made yet."""
    actions: list[PolicyAction] = []
    delays: list[dict[str, Any]] = []
    maintenance = _dict(profile.get("maintenance"))
    auto_skill = maintenance.get("auto_skill", True) is True
    auto_promote = maintenance.get("auto_promote", True) is True
    auto_equip = maintenance.get("auto_equip", False) is True
    auto_heal = maintenance.get("auto_heal", False) is True
    auto_scout = maintenance.get("auto_scout", False) is True
    policy_kind = _policy_kind(snapshot, profile)

    if maintenance.get("auto_claim_objectives", False) is True:
        # ClaimAll itself refreshes actual progress and claims only source-eligible
        # non-choice rewards. The account executor deduplicates each action per
        # maintenance pass; rewards/counters are never synthesized here.
        for objective_kind in ("QUEST", "ACHIEVEMENT"):
            actions.append(PolicyAction("CLAIM_ALL_OBJECTIVES", {"objective_kind": objective_kind},
                                        "objectives", "CLAIM_SOURCE_ELIGIBLE_NONCHOICE_REWARDS"))

    lifecycle_kinds: set[str] = set()
    if auto_promote:
        lifecycle_kinds.add("PROMOTE")
    if auto_heal:
        lifecycle_kinds.update({"HEAL_LIGHT", "HEAL_HEAVY"})
    if auto_scout:
        lifecycle_kinds.add("SCOUT")
    if lifecycle_kinds and _lifecycle_refresh_needed(state, lifecycle_kinds, now_ms):
        actions.append(PolicyAction("GET_LIFECYCLE", {"scout_only": lifecycle_kinds == {"SCOUT"}},
                                    "lifecycle", "REFRESH_RUNNING_LIFECYCLE_JOBS"))

    # READY promotion jobs must be claimed before another start can be attempted for that character.
    if auto_promote:
        for job in _claimable_promotion_jobs(state):
            job_id = str(job.get("jobId", ""))
            if job_id:
                actions.append(PolicyAction("CLAIM_LIFECYCLE_JOB", {"job_id": job_id}, "promotion",
                                            "PROMOTION_JOB_READY", job_id))
    if auto_heal:
        for job in _claimable_jobs(state, {"HEAL_LIGHT", "HEAL_HEAVY"}):
            job_id = str(job.get("jobId", ""))
            if job_id:
                actions.append(PolicyAction("CLAIM_LIFECYCLE_JOB", {"job_id": job_id}, "heal",
                                            "HEAL_JOB_READY", job_id))
    if auto_scout:
        capacity = _roster_capacity(snapshot, state)
        current = sum(1 for character in _characters(state) if character.get("retired") is not True)
        for job in _claimable_jobs(state, {"SCOUT"}):
            job_id = str(job.get("jobId", ""))
            if capacity is not None and current >= capacity:
                delays.append({"domain": "scout", "reason": "ROSTER_CAPACITY_FULL_ON_CLAIM",
                               "job_id": job_id, "current": current, "capacity": capacity})
            elif job_id:
                actions.append(PolicyAction("CLAIM_LIFECYCLE_JOB", {"job_id": job_id}, "scout",
                                            "SCOUT_JOB_READY", job_id))

    if auto_heal:
        heal_action, heal_delay = _plan_auto_heal(state)
        if heal_action is not None:
            actions.append(heal_action)
        if heal_delay is not None:
            delays.append(heal_delay)

    if auto_skill:
        acquisition = _plan_owned_skill_acquisition(snapshot, state, profile)
        if acquisition is not None:
            actions.append(acquisition)

    busy = _busy_character_ids(state)
    max_level = _max_character_level(snapshot)
    max_promotion = _max_promotion(snapshot)
    promotion_mode, minimum_available = _promotion_policy(profile)
    active_promotions = [job for job in _jobs(state)
                         if _job_kind(job) == "PROMOTE"
                         and str(job.get("state", "")).upper() in ACTIVE_JOB_STATES]
    claimable_promotions = _claimable_promotion_jobs(state)
    for character in sorted(_characters(state), key=lambda row: str(row.get("characterId", ""))):
        character_id = str(character.get("characterId", ""))
        if not character_id or character.get("retired") is True:
            continue
        offers = _pending_offers(character)
        if offers:
            if not auto_skill:
                delays.append({"domain": "skill", "reason": "LEVEL_UP_CHOICE_PENDING",
                               "character_id": character_id, "count": len(offers)})
            else:
                skill_choice = _pending_skill_choice(character)
                if skill_choice is not None:
                    offer_id, candidates = skill_choice
                    selected, selection_reason = _choose_skill_candidate(character, candidates, profile)
                    if selected is None:
                        delays.append({"domain": "skill", "reason": selection_reason,
                                       "character_id": character_id, "offer_id": offer_id})
                    else:
                        replace_slot = _replacement_slot(
                            snapshot, character,
                            str(selected.get("skillId", selected.get("id", ""))), profile, state)
                        if replace_slot is None:
                            delays.append({"domain": "skill", "reason": "SKILL_REPLACEMENT_POLICY_REQUIRED",
                                           "character_id": character_id, "offer_id": offer_id})
                            continue
                        actions.append(PolicyAction(
                            "RESOLVE_SKILL_CHOICE",
                            {"character_id": character_id, "offer_id": offer_id,
                             "skill_id": str(selected.get("skillId", selected.get("id", ""))),
                             "replace_slot": replace_slot, "fragment_other": False},
                            "skill", selection_reason, offer_id))
                else:
                    offer = offers[0]
                    if policy_kind is None:
                        delays.append({"domain": "growth", "reason": "GROWTH_POLICY_INVALID",
                                       "character_id": character_id,
                                       "requested_policy": str(profile.get("growth_policy", "BALANCED"))})
                    else:
                        actions.append(PolicyAction(
                            "RESOLVE_LEVEL_UP",
                            {"character_id": character_id, "offer_id": str(offer.get("offerId", "")),
                             "policy": policy_kind},
                            "growth", "PENDING_LEVEL_UP", str(offer.get("offerId", ""))))
            # Product StartJob rejects any pending level-up; never queue promotion behind it in this pass.
            continue

        promotion = int(character.get("promotion", character.get("rank", 0)) or 0)
        level_cap = promotion_level_cap(snapshot, promotion) if max_level is not None else None
        if (auto_promote and level_cap is not None and int(character.get("level", 0) or 0) >= level_cap
                and (max_promotion is None or promotion < max_promotion)):
            promotion_recipe = promotion_requirements(snapshot, promotion)
            reserves_member = promotion_recipe is not None and promotion_recipe["duration_ms"] > 0
            available_after_start = len(_available_character_ids(state, excluding=character_id))
            if character_id in busy or str(character.get("runLockId", "")):
                delays.append({"domain": "promotion", "reason": "CHARACTER_BUSY",
                               "character_id": character_id})
            elif claimable_promotions:
                delays.append({"domain": "promotion", "reason": "CLAIM_READY_PROMOTION_FIRST",
                               "character_id": character_id})
            elif promotion_mode == "PARALLEL" and reserves_member and available_after_start < minimum_available:
                delays.append({"domain": "promotion", "reason": "PROMOTION_EXPEDITION_RESERVE",
                               "character_id": character_id,
                               "available_after_start": available_after_start,
                               "required_available": minimum_available})
            elif promotion_mode == "SEQUENTIAL" and active_promotions:
                delays.append({"domain": "promotion", "reason": "PROMOTION_SEQUENTIAL_ACTIVE",
                               "character_id": character_id,
                               "active_jobs": len(active_promotions)})
            else:
                delay = _promotion_material_delay(snapshot, state, character)
                if delay is not None:
                    delays.append(delay)
                else:
                    actions.append(PolicyAction(
                        "START_PROMOTION", {"character_id": character_id}, "promotion",
                        "MAX_LEVEL_AND_RECIPE_AVAILABLE", character_id))

    if auto_scout:
        scout_action, scout_delay = _plan_auto_scout(snapshot, state)
        if scout_action is not None:
            actions.append(scout_action)
        if scout_delay is not None:
            delays.append(scout_delay)

    # Investment decisions are selected from actual owned inventory, finite balances and explicit
    # profile engraving goals.  Keep this import lazy so the core account policy remains usable in
    # narrow tests that do not load the optional investment planner.
    try:
        from .investment_policy import plan_investment
    except ImportError:  # pragma: no cover - direct-file execution support
        from investment_policy import plan_investment
    investment = plan_investment(snapshot, state, profile)
    for raw in investment.get("actions", []):
        if not isinstance(raw, dict) or not str(raw.get("kind", "")):
            continue
        actions.append(PolicyAction(
            str(raw["kind"]), dict(raw.get("params", {})), str(raw.get("domain", "engraving")),
            str(raw.get("reason", "INVESTMENT_POLICY")), str(raw.get("resource_id", ""))))
    delays.extend(row for row in investment.get("delays", []) if isinstance(row, dict))

    # Equipment swaps happen after investment selection, so a target engraving bound to the current
    # build is not silently moved to another item before the authored engraving action can execute.
    if auto_equip and not investment.get("actions"):
        actions.extend(_equipment_actions(snapshot, state, profile))
    if maintenance.get("auto_dismantle", False) is True and not investment.get("actions"):
        # After equipment swaps are planned: items this pass is about to equip are still unequipped here.
        planned = {str(action.params.get("item_instance_id", "")) for action in actions}
        actions.extend(_dismantle_actions(state, keep=planned))

    # Engraving and inheritance affect random/choice-bearing product state.  If an exported pending
    # decision exists but no measured utility is supplied, make that delay visible rather than pick.
    for key, domain in (("pendingEngraving", "engraving"), ("pendingInheritance", "inheritance")):
        pending = state.get(key)
        if pending:
            delays.append({"domain": domain, "reason": f"{domain.upper()}_DECISION_PENDING",
                           "details": pending if isinstance(pending, (str, int, float, bool)) else "EXPORTED_STATE"})

    return {"actions": [action.to_dict() for action in actions], "delays": delays,
            "at_ms": int(now_ms)}
