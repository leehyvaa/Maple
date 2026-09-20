"""Deterministic player policy decisions for the offline account simulator.

This module never mutates account state.  It only turns state exported by the
runtime adapter into actions that the adapter may validate and execute.  When
the exported state is too weak to make a defensible choice, the policy returns
a delay reason instead of inventing a reward, item score, skill score, or win
probability.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable


ACTIVE_JOB_STATES = {"RUNNING", "READY"}
AUTO_DIRECTIVES = {"SAFE", "FAST", "TREASURE", "BOSS"}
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
    for candidate in candidates:
        if isinstance(candidate, list):
            return [row for row in candidate if isinstance(row, dict)]
        if isinstance(candidate, dict):
            result = []
            for key, row in candidate.items():
                if key == "schemaVersion" or not isinstance(row, dict):
                    continue
                copied = dict(row)
                copied.setdefault("jobId", str(key))
                result.append(copied)
            return result
    return []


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


def _policy_kind(profile: dict[str, Any]) -> str:
    maintenance = _dict(profile.get("maintenance"))
    value = str(profile.get("growth_policy", maintenance.get("growth_policy", "BALANCED"))).upper()
    if value in {"BALANCED", "OFFENSE", "DEFENSE"}:
        return value
    return "BALANCED"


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


def _replacement_slot(character: dict[str, Any], profile: dict[str, Any]) -> str | None:
    slots = _dict(character.get("skillSlots"))
    for index in range(1, 6):
        slot = f"slot{index}"
        if slots.get(slot, "") == "":
            return slot
    priority = profile.get("skill_priority", [])
    if isinstance(priority, list) and priority:
        rank = {str(skill_id): index for index, skill_id in enumerate(priority)}
        candidates = []
        for index in range(1, 6):
            slot = f"slot{index}"
            skill_id = str(slots.get(slot, ""))
            candidates.append((rank.get(skill_id, len(rank) + index), index, slot))
        candidates.sort(reverse=True)
        return candidates[0][2]
    return "slot1"


def _equipment_catalog(snapshot: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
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
    source_id = str(row.get("sourceItemId", ""))
    if source_id.isdigit() and len(source_id) >= 3:
        return "SOURCE_CATEGORY_" + source_id[:3]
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
            actions.append(PolicyAction(
                "SWAP_EQUIPMENT" if current_id else "EQUIP_ITEM",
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
    policy_kind = _policy_kind(profile)

    # READY promotion jobs must be claimed before another start can be attempted for that character.
    if auto_promote:
        for job in _claimable_promotion_jobs(state):
            job_id = str(job.get("jobId", ""))
            if job_id:
                actions.append(PolicyAction("CLAIM_LIFECYCLE_JOB", {"job_id": job_id}, "promotion",
                                            "PROMOTION_JOB_READY", job_id))

    busy = _busy_character_ids(state)
    max_level = _max_character_level(snapshot)
    max_promotion = _max_promotion(snapshot)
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
                        replace_slot = _replacement_slot(character, profile)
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
                    actions.append(PolicyAction(
                        "RESOLVE_LEVEL_UP",
                        {"character_id": character_id, "offer_id": str(offer.get("offerId", "")),
                         "policy": policy_kind},
                        "growth", "PENDING_LEVEL_UP", str(offer.get("offerId", ""))))
            # Product StartJob rejects any pending level-up; never queue promotion behind it in this pass.
            continue

        promotion = int(character.get("promotion", character.get("rank", 0)) or 0)
        if (auto_promote and max_level is not None and int(character.get("level", 0) or 0) >= max_level
                and (max_promotion is None or promotion < max_promotion)):
            if character_id in busy or str(character.get("runLockId", "")):
                delays.append({"domain": "promotion", "reason": "CHARACTER_BUSY",
                               "character_id": character_id})
            else:
                delay = _promotion_material_delay(snapshot, state, character)
                if delay is not None:
                    delays.append(delay)
                else:
                    actions.append(PolicyAction(
                        "START_PROMOTION", {"character_id": character_id}, "promotion",
                        "MAX_LEVEL_AND_RECIPE_AVAILABLE", character_id))

    if auto_equip:
        actions.extend(_equipment_actions(snapshot, state, profile))

    # Engraving and inheritance affect random/choice-bearing product state.  If an exported pending
    # decision exists but no measured utility is supplied, make that delay visible rather than pick.
    for key, domain in (("pendingEngraving", "engraving"), ("pendingInheritance", "inheritance")):
        pending = state.get(key)
        if pending:
            delays.append({"domain": domain, "reason": f"{domain.upper()}_DECISION_PENDING",
                           "details": pending if isinstance(pending, (str, int, float, bool)) else "EXPORTED_STATE"})

    return {"actions": [action.to_dict() for action in actions], "delays": delays,
            "at_ms": int(now_ms)}
