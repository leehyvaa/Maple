"""Deterministic dungeon selection from authored catalogs and observed run history.

``choose_dungeon`` is a pure policy helper for the account simulator.  It does
not mutate state, award resources, estimate rewards, or invent a win chance.
The returned contract is always ``{dungeon_id, reason, evidence, details}``.

``MATERIALS_THEN_FRONTIER`` first examines the next authored promotion recipe
for one priority level-10 character whose pending growth is resolved.  Shared
balances are read with :func:`player_policies.resource_amount`, so three
characters needing the same recipe do not multiply the shared cost by three.
Material sources are accepted only through exact Dungeon*Pool -> monsterId ->
MonsterDropData joins, with dropContext and minGradeOrder enforced.  When no
promotion material is missing, frontier movement uses only observed ``cleared``
booleans from completed exploration history.  ``recommendedPower`` is used only
as a deterministic catalog sort key, never as a success probability.

Integration note: the account simulator should call this function immediately
before dispatching an exploration and pass its accumulated completed-run
history.  It should persist the returned reason/evidence in reports, but the
runtime adapter remains the authority that validates and executes the chosen
dungeon.
"""
from __future__ import annotations

from typing import Any

from .player_policies import resource_amount


DEFAULT_MIN_CLEAR_SAMPLES = 3
DEFAULT_MIN_CLEAR_RATE = 0.8
DEFAULT_RETREAT_AFTER_FAILURES = 2
POLICY_MODES = {"FIXED", "MATERIALS_THEN_FRONTIER"}


def _int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _number(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _characters(state: dict[str, Any]) -> list[dict[str, Any]]:
    for value in (state.get("characters"), state.get("characterData")):
        if isinstance(value, list):
            return [row for row in value if isinstance(row, dict)]
        if not isinstance(value, dict):
            continue
        nested = value.get("characters")
        if isinstance(nested, list):
            return [row for row in nested if isinstance(row, dict)]
        if isinstance(nested, dict):
            return [row for key, row in nested.items()
                    if key != "schemaVersion" and isinstance(row, dict)]
        if value is state.get("characters"):
            return [row for key, row in value.items()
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
    for candidate in candidates:
        if isinstance(candidate, list):
            return [row for row in candidate if isinstance(row, dict)]
        if isinstance(candidate, dict):
            return [row for key, row in candidate.items()
                    if key != "schemaVersion" and isinstance(row, dict)]
    return []


def _active_promotion_characters(state: dict[str, Any]) -> set[str]:
    active = set()
    for job in _jobs(state):
        kind = str(job.get("kind", job.get("jobKind", ""))).upper()
        status = str(job.get("state", "")).upper()
        character_id = str(job.get("characterId", ""))
        if kind == "PROMOTE" and status in {"RUNNING", "READY"} and character_id:
            active.add(character_id)
    return active


def _pending_growth_resolved(character: dict[str, Any]) -> bool:
    pending = character.get("pendingLevelUps")
    if not isinstance(pending, dict):
        return False
    count = pending.get("count", 0)
    if isinstance(count, bool) or not isinstance(count, (int, float)) or int(count) != 0:
        return False
    offers = pending.get("offersById", {})
    rows: list[Any]
    if isinstance(offers, list):
        rows = offers
    elif isinstance(offers, dict):
        rows = [row for key, row in offers.items() if key != "schemaVersion"]
    else:
        return False
    for row in rows:
        if isinstance(row, dict) and str(row.get("state", "PENDING")).upper() in {"PENDING", "SKILL_CHOICE"}:
            return False
    return True


def _promotion_recipe(snapshot: Any, promotion: int) -> dict[str, Any] | None:
    try:
        rows = snapshot.rows("LifecycleJobData")
    except (KeyError, ValueError):
        return None
    matches = [row for row in rows
               if str(row.get("jobKind", "")).upper() == "PROMOTE"
               and str(row.get("promotion", "")) == str(promotion)]
    if len(matches) != 1:
        return None
    row = matches[0]
    costs = []
    for slot in range(1, 6):
        resource_id = str(row.get(f"cost{slot}Id", ""))
        if not resource_id:
            continue
        raw_amount = row.get(f"cost{slot}Amount", "")
        try:
            amount = int(raw_amount)
        except (TypeError, ValueError):
            return None
        if amount < 0:
            return None
        costs.append({"slot": slot, "resource_id": resource_id, "required": amount})
    return {"rule_id": str(row.get("ruleId", f"PROMOTE_{promotion}")),
            "promotion": promotion, "costs": costs}


def _promotion_targets(snapshot: Any, state: dict[str, Any]) -> list[dict[str, Any]]:
    active = _active_promotion_characters(state)
    targets = []
    for character in _characters(state):
        character_id = str(character.get("characterId", ""))
        if (not character_id or character.get("retired") is True or character_id in active
                or _int(character.get("level")) < 10 or not _pending_growth_resolved(character)):
            continue
        promotion = _int(character.get("promotion", character.get("rank", 0)))
        recipe = _promotion_recipe(snapshot, promotion)
        if recipe is None:
            continue
        missing = []
        for cost in recipe["costs"]:
            owned = resource_amount(state, cost["resource_id"])
            if owned is not None and owned < cost["required"]:
                missing.append({**cost, "owned": owned, "shortage": cost["required"] - owned})
        targets.append({"character_id": character_id, "level": _int(character.get("level")),
                        "promotion": promotion, "recipe": recipe, "missing": missing})
    targets.sort(key=lambda row: (-row["promotion"], row["character_id"]))
    return targets


def _catalog(snapshot: Any) -> list[dict[str, Any]]:
    try:
        raw_rows = snapshot.rows("DungeonCatalogData")
    except (KeyError, ValueError):
        return []
    rows = []
    for raw in raw_rows:
        dungeon_id = str(raw.get("dungeonId", ""))
        if not dungeon_id or str(raw.get("enabled", "true")).lower() != "true":
            continue
        rows.append({"dungeon_id": dungeon_id,
                     "grade": str(raw.get("grade", "")),
                     "grade_order": _int(raw.get("gradeOrder"), 0),
                     "recommended_power": _int(raw.get("recommendedPower"), 0),
                     "theme_id": str(raw.get("themeId", ""))})
    rows.sort(key=lambda row: (row["grade_order"], row["recommended_power"], row["dungeon_id"]))
    return rows


def _history_rows(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for index, raw in enumerate(history):
        if not isinstance(raw, dict):
            continue
        dungeon_id = str(raw.get("dungeon_id", ""))
        if not dungeon_id:
            continue
        time_ms = raw.get("time_ms")
        rows.append({"dungeon_id": dungeon_id,
                     "cleared": raw.get("cleared") if type(raw.get("cleared")) is bool else None,
                     "boss_cleared": raw.get("boss_cleared") if type(raw.get("boss_cleared")) is bool else None,
                     "time_ms": _int(time_ms, index), "_index": index})
    rows.sort(key=lambda row: (row["time_ms"], row["_index"]))
    return rows


def _clear_stats(history: list[dict[str, Any]], dungeon_id: str) -> dict[str, Any]:
    observed = [row for row in history
                if row["dungeon_id"] == dungeon_id and type(row["cleared"]) is bool]
    wins = sum(1 for row in observed if row["cleared"] is True)
    samples = len(observed)
    boss_observed = [row for row in history
                     if row["dungeon_id"] == dungeon_id and type(row["boss_cleared"]) is bool]
    return {"samples": samples, "wins": wins,
            "clear_rate": wins / samples if samples else None,
            "boss_samples": len(boss_observed),
            "boss_clears": sum(1 for row in boss_observed if row["boss_cleared"] is True)}


def _trailing_failures(history: list[dict[str, Any]], dungeon_id: str) -> int:
    failures = 0
    for row in reversed(history):
        if row["dungeon_id"] != dungeon_id or type(row["cleared"]) is not bool:
            break
        if row["cleared"] is True:
            break
        failures += 1
    return failures


def _material_sources(snapshot: Any, catalog: list[dict[str, Any]], resource_id: str) -> list[dict[str, Any]]:
    catalog_by_id = {row["dungeon_id"]: row for row in catalog}
    memberships: dict[tuple[str, str], list[str]] = {}
    for table, context in (("DungeonMonsterPoolData", "BASE"),
                           ("DungeonDimensionalBossPoolData", "BASE"),
                           ("DungeonHiddenBossPoolData", "HIDDEN")):
        try:
            rows = snapshot.rows(table)
        except (KeyError, ValueError):
            continue
        for row in rows:
            dungeon_id = str(row.get("dungeonId", ""))
            monster_id = str(row.get("monsterId", ""))
            if dungeon_id in catalog_by_id and monster_id:
                memberships.setdefault((context, monster_id), []).append(f"{table}:{dungeon_id}")

    try:
        drops = snapshot.rows("MonsterDropData")
    except (KeyError, ValueError):
        return []
    by_dungeon: dict[str, dict[str, Any]] = {}
    for drop in drops:
        if str(drop.get("itemTemplateId", "")) != resource_id:
            continue
        context = str(drop.get("dropContext", "")).upper()
        monster_id = str(drop.get("monsterId", ""))
        if context not in {"BASE", "HIDDEN"} or not monster_id:
            continue
        min_grade = _int(drop.get("minGradeOrder"), 0)
        for membership in memberships.get((context, monster_id), []):
            table, dungeon_id = membership.split(":", 1)
            dungeon = catalog_by_id[dungeon_id]
            if dungeon["grade_order"] < min_grade:
                continue
            entry = by_dungeon.setdefault(dungeon_id, {
                "dungeon_id": dungeon_id,
                "grade_order": dungeon["grade_order"],
                "recommended_power": dungeon["recommended_power"],
                "joins": [],
            })
            join = {"pool_table": table, "monster_id": monster_id,
                    "drop_context": context, "min_grade_order": min_grade}
            if join not in entry["joins"]:
                entry["joins"].append(join)
    result = list(by_dungeon.values())
    result.sort(key=lambda row: (row["grade_order"], row["recommended_power"], row["dungeon_id"]))
    return result


def _frontier_choice(catalog: list[dict[str, Any]], target: str, history: list[dict[str, Any]],
                     min_samples: int, min_rate: float, retreat_after: int) -> dict[str, Any]:
    by_id = {row["dungeon_id"]: index for index, row in enumerate(catalog)}
    if target not in by_id:
        return {"dungeon_id": target, "reason": "FRONTIER_TARGET_NOT_IN_CATALOG",
                "evidence": {"target_in_enabled_catalog": False},
                "details": {"frontier": None}}

    start = by_id[target]
    current = start
    passed = []
    while current < len(catalog) - 1:
        row = catalog[current]
        stats = _clear_stats(history, row["dungeon_id"])
        if stats["samples"] < min_samples or stats["clear_rate"] is None or stats["clear_rate"] < min_rate:
            break
        passed.append({"dungeon_id": row["dungeon_id"], "stats": stats})
        current += 1

    current_row = catalog[current]
    current_stats = _clear_stats(history, current_row["dungeon_id"])
    trailing_failures = _trailing_failures(history, current_row["dungeon_id"])
    if current > start and trailing_failures >= retreat_after:
        previous_ids = set(row["dungeon_id"] for row in catalog[start:current])
        retreat = None
        for observed in reversed(history):
            if observed["cleared"] is True and observed["dungeon_id"] in previous_ids:
                retreat = observed["dungeon_id"]
                break
        if retreat is None:
            retreat = catalog[current - 1]["dungeon_id"]
        return {"dungeon_id": retreat, "reason": "FRONTIER_RETREAT_CONSECUTIVE_FAILURES",
                "evidence": {"observed_trailing_failures": trailing_failures,
                             "last_observed_prior_win": retreat, "current_stats": current_stats},
                "details": {"frontier": current_row, "passed": passed}}

    if current > start:
        reason = "FRONTIER_ADVANCE_OBSERVED_CLEAR_RATE"
    elif current_stats["samples"] < min_samples:
        reason = "FRONTIER_HOLD_INSUFFICIENT_CLEAR_SAMPLES"
    elif current_stats["clear_rate"] is not None and current_stats["clear_rate"] < min_rate:
        reason = "FRONTIER_HOLD_OBSERVED_CLEAR_RATE"
    elif current == len(catalog) - 1:
        reason = "FRONTIER_MAX_CATALOG_REACHED"
    else:
        reason = "FRONTIER_BASE_TARGET"
    return {"dungeon_id": current_row["dungeon_id"], "reason": reason,
            "evidence": {"current_stats": current_stats, "observed_trailing_failures": trailing_failures},
            "details": {"frontier": current_row, "passed": passed}}


def _policy_parameters(profile: dict[str, Any]) -> tuple[str, int, float, int]:
    raw = profile.get("dungeon_policy", {})
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ValueError("profile.dungeon_policy must be an object")
    mode = str(raw.get("mode", "FIXED")).upper()
    if mode not in POLICY_MODES:
        raise ValueError(f"Unsupported dungeon policy mode: {mode}")
    min_samples = raw.get("min_clear_samples", DEFAULT_MIN_CLEAR_SAMPLES)
    min_rate = raw.get("min_clear_rate", DEFAULT_MIN_CLEAR_RATE)
    retreat_after = raw.get("retreat_after_failures", DEFAULT_RETREAT_AFTER_FAILURES)
    if isinstance(min_samples, bool) or not isinstance(min_samples, int) or min_samples < 1:
        raise ValueError("dungeon_policy.min_clear_samples must be a positive integer")
    if (isinstance(min_rate, bool) or not isinstance(min_rate, (int, float))
            or not 0.0 <= float(min_rate) <= 1.0):
        raise ValueError("dungeon_policy.min_clear_rate must be in 0..1")
    if isinstance(retreat_after, bool) or not isinstance(retreat_after, int) or retreat_after < 1:
        raise ValueError("dungeon_policy.retreat_after_failures must be a positive integer")
    return mode, min_samples, float(min_rate), retreat_after


def choose_dungeon(snapshot: Any, state: dict[str, Any], profile: dict[str, Any],
                   history: list[dict[str, Any]]) -> dict[str, Any]:
    """Choose one dungeon using only source catalogs, account state and observed clears.

    Return fields:
      ``dungeon_id``: exact authored dungeon id to dispatch.
      ``reason``: stable machine-readable selection reason.
      ``evidence``: observed/catalog facts that justified the decision.
      ``details``: policy parameters and diagnostic context for reports/agents.
    """
    target = profile.get("target_dungeon_id")
    if not isinstance(target, str) or not target:
        raise ValueError("profile.target_dungeon_id is required")
    if not isinstance(state, dict) or not isinstance(history, list):
        raise ValueError("state must be an object and history must be a list")
    mode, min_samples, min_rate, retreat_after = _policy_parameters(profile)
    catalog = _catalog(snapshot)
    normalized_history = _history_rows(history)
    params = {"mode": mode, "min_clear_samples": min_samples, "min_clear_rate": min_rate,
              "retreat_after_failures": retreat_after}

    if mode == "FIXED":
        return {"dungeon_id": target, "reason": "FIXED_PROFILE_TARGET",
                "evidence": {"target_in_enabled_catalog": any(row["dungeon_id"] == target for row in catalog)},
                "details": {"parameters": params}}

    promotion_targets = _promotion_targets(snapshot, state)
    selected = promotion_targets[0] if promotion_targets else None
    unresolved: list[dict[str, Any]] = []
    resolved: list[dict[str, Any]] = []
    if selected is not None:
        for missing in selected["missing"]:
            sources = _material_sources(snapshot, catalog, missing["resource_id"])
            row = {**missing, "sources": sources}
            if sources:
                resolved.append(row)
            else:
                unresolved.append(row)

    common_details = {
        "parameters": params,
        "promotion_cost_scope": "ONE_PRIORITY_CHARACTER_NEXT_PROMOTION_SHARED_BALANCE_NO_MULTI_CHARACTER_SUM",
        "eligible_promotion_targets": promotion_targets,
        "selected_promotion_character_id": selected["character_id"] if selected else None,
        "unresolved_material_sources": unresolved,
    }
    if resolved:
        visit_counts = []
        for index, row in enumerate(resolved):
            source_ids = {source["dungeon_id"] for source in row["sources"]}
            visits = sum(1 for observed in normalized_history if observed["dungeon_id"] in source_ids)
            visit_counts.append((visits, index))
        _, cycle_index = min(visit_counts)
        material = resolved[cycle_index]
        source = material["sources"][0]
        return {"dungeon_id": source["dungeon_id"], "reason": "PROMOTION_MATERIAL_SHORTAGE",
                "evidence": {"resource_id": material["resource_id"], "required": material["required"],
                             "owned": material["owned"], "shortage": material["shortage"],
                             "candidate_source_count": len(material["sources"]),
                             "selected_exact_joins": source["joins"],
                             "unresolved_resources": [row["resource_id"] for row in unresolved]},
                "details": {**common_details, "material_cycle_index": cycle_index,
                            "material_source_visit_counts": [count for count, _ in visit_counts],
                            "material_target": material,
                            "catalog_sort": ["gradeOrder", "recommendedPower", "dungeonId"]}}

    frontier = _frontier_choice(catalog, target, normalized_history,
                                min_samples, min_rate, retreat_after)
    if selected is not None and selected["missing"] and unresolved:
        return {"dungeon_id": frontier["dungeon_id"], "reason": "PROMOTION_MATERIAL_SOURCE_UNRESOLVED",
                "evidence": {"unresolved_resources": [row["resource_id"] for row in unresolved],
                             "fallback_frontier_reason": frontier["reason"]},
                "details": {**common_details, "frontier_fallback": frontier}}
    return {"dungeon_id": frontier["dungeon_id"], "reason": frontier["reason"],
            "evidence": frontier["evidence"],
            "details": {**common_details, **frontier["details"]}}
