"""Virtual-clock account progression simulator backed by the real runtime adapter.

The runtime adapter owns all game mutations.  This loop records before/after
exported state, applies player time constraints, and emits an evidence-labelled
ledger.  It never recreates reward rolls, XP, level energy, league standings, or
paid entitlement mutation in Python.
"""
from __future__ import annotations

import copy
import importlib
import json
import math
from dataclasses import dataclass
from typing import Any, Iterable

try:
    from .player_policies import AUTO_DIRECTIVES, plan_maintenance, resource_amount
except ImportError:  # pragma: no cover - direct-file execution support
    from player_policies import AUTO_DIRECTIVES, plan_maintenance, resource_amount


DAY_MS = 86_400_000
MINUTE_MS = 60_000
MAX_MAINTENANCE_ACTIONS_PER_WINDOW = 32
AUTHORITATIVE_ROOTS = ("resources", "characters", "inventory", "core", "league", "pending")


class SimulationInputError(ValueError):
    pass


@dataclass
class _Coverage:
    domain: str
    status: str
    source: str
    detail: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"domain": self.domain, "status": self.status, "source": self.source,
                "detail": self.detail}


def _copy_json(value: Any) -> Any:
    """Enforce the adapter contract: exported state must actually be JSON data."""
    try:
        return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))
    except (TypeError, ValueError) as exc:
        raise SimulationInputError(f"runtime_adapter.export_state returned non-JSON state: {exc}") from exc


def _runtime_adapter(snapshot: Any, scenario: dict[str, Any]) -> Any:
    module = importlib.import_module(f"{__package__}.runtime_adapter" if __package__ else "runtime_adapter")
    cls = getattr(module, "RuntimeAdapter", None)
    if cls is None:
        raise SimulationInputError("runtime_adapter.RuntimeAdapter is unavailable")
    return cls(snapshot.root, scenario)


def _int(value: Any, name: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise SimulationInputError(f"{name} must be an integer >= {minimum}")
    return value


def _number(value: Any, name: str, *, minimum: float = 0.0, maximum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise SimulationInputError(f"{name} must be a finite number")
    result = float(value)
    if result < minimum or (maximum is not None and result > maximum):
        raise SimulationInputError(f"{name} outside supported range")
    return result


def _validate_minimal_scenario(scenario: dict[str, Any]) -> None:
    if not isinstance(scenario, dict) or scenario.get("schema_version") != 1:
        raise SimulationInputError("scenario.schema_version must be 1")
    _int(scenario.get("horizon_days"), "horizon_days", minimum=1)
    _int(scenario.get("seed", 0), "seed")
    _int(scenario.get("count", 1), "count", minimum=1)
    profiles = scenario.get("profiles")
    if not isinstance(profiles, list) or not profiles:
        raise SimulationInputError("scenario.profiles must be a non-empty list")
    timing = scenario.get("timing")
    if not isinstance(timing, dict):
        raise SimulationInputError("scenario.timing is required")
    _number(timing.get("assumed_run_minutes"), "timing.assumed_run_minutes", minimum=0.001)
    _number(timing.get("active_fraction", 1.0), "timing.active_fraction", minimum=0.0, maximum=1.0)
    for index, profile in enumerate(profiles):
        if not isinstance(profile, dict) or not str(profile.get("id", "")):
            raise SimulationInputError(f"profiles[{index}].id is required")
        windows = profile.get("login_windows")
        if not isinstance(windows, list):
            raise SimulationInputError(f"profiles[{index}].login_windows must be a list")
        for offset, window in enumerate(windows):
            if not isinstance(window, dict):
                raise SimulationInputError(f"profiles[{index}].login_windows[{offset}] invalid")
            start = _int(window.get("start_minute"), "login window start_minute")
            duration = _int(window.get("duration_minutes"), "login window duration_minutes", minimum=1)
            if start >= 1440 or start + duration > 1440:
                raise SimulationInputError("login windows must fit inside one virtual day")


def _event(time_ms: int, kind: str, domain: str, resource_id: str, delta: int | float,
           reason: str, source: str, details: Any = None) -> dict[str, Any]:
    return {"time_ms": int(time_ms), "kind": kind, "domain": domain,
            "resource_id": str(resource_id), "delta": delta, "reason": str(reason),
            "source": str(source), "details": {} if details is None else details}


def _walk_numeric(value: Any, path: tuple[str, ...] = ()) -> Iterable[tuple[tuple[str, ...], float | int]]:
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        yield path, value
    elif isinstance(value, dict):
        for key in sorted(value):
            yield from _walk_numeric(value[key], path + (str(key),))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk_numeric(item, path + (str(index),))


def _walk_scalars(value: Any, path: tuple[str, ...] = ()) -> Iterable[tuple[tuple[str, ...], Any]]:
    if isinstance(value, dict):
        for key in sorted(value):
            yield from _walk_scalars(value[key], path + (str(key),))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _walk_scalars(item, path + (str(index),))
    elif value is None or isinstance(value, (str, bool, int, float)):
        yield path, value


def _stable_character_projection(value: Any) -> Any:
    """Key character arrays by characterId so roster reordering is not a growth delta."""
    if isinstance(value, list):
        rows = [row for row in value if isinstance(row, dict)]
        if rows and len(rows) == len(value) and all(str(row.get("characterId", "")) for row in rows):
            return {str(row["characterId"]): _stable_character_projection(row) for row in rows}
        return [_stable_character_projection(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _stable_character_projection(item) for key, item in value.items()}
    return value


def _authoritative_projection(state: Any) -> Any:
    if not isinstance(state, dict) or not any(root in state for root in AUTHORITATIVE_ROOTS):
        return _stable_character_projection(state)
    projected = {root: copy.deepcopy(state.get(root)) for root in AUTHORITATIVE_ROOTS if root in state}
    if "characters" in projected:
        projected["characters"] = _stable_character_projection(projected["characters"])
    return projected


def _ledger_metadata_path(path: tuple[str, ...]) -> bool:
    lowered = [token.lower() for token in path]
    if lowered and lowered[0] == "pending":
        return True
    metadata_tokens = {
        "schemaversion", "dataversion", "appliedops", "appliedoporder", "financialops", "financialoporder",
        "energyspendamounts", "energyrefunds", "mutationconfigs", "receipt", "receipts",
        "operationid", "clientactionid", "settlementid", "runid", "jobid", "ownerprofilecode",
        "createdatutcms", "updatedatutcms", "lastdailygrantday", "expiresatutcms",
    }
    return any(token in metadata_tokens for token in lowered)


def _zero_based_balance_path(path: tuple[str, ...]) -> bool:
    lowered = [token.lower() for token in path]
    return "wallet" in lowered or "stackables" in lowered or (len(lowered) >= 2 and lowered[-1] == "gold")


def _domain_for_path(path: str) -> str:
    lowered = path.lower()
    if "league" in lowered or "ticket" in lowered:
        return "league"
    if "character" in lowered or ".exp" in lowered or "promotion" in lowered or "level" in lowered:
        return "growth"
    if "equipment" in lowered or "inventory" in lowered:
        return "equipment"
    if "skill" in lowered:
        return "skill"
    if "engraving" in lowered:
        return "engraving"
    if "wallet" in lowered or "gold" in lowered or "energy" in lowered or "resource" in lowered:
        return "economy"
    return "account"


def _state_diff_events(before: Any, after: Any, now_ms: int, reason: str) -> list[dict[str, Any]]:
    # RuntimeAdapter.export_state intentionally exposes convenience projections such as
    # top-level wallet/roster/progression in addition to their authoritative domains.  Diffing
    # both would double-count currency, XP and equipment.  Prefer the actual persisted domains.
    before = _authoritative_projection(before)
    after = _authoritative_projection(after)
    before_scalars = {path: value for path, value in _walk_scalars(before)}
    after_scalars = {path: value for path, value in _walk_scalars(after)}
    events: list[dict[str, Any]] = []
    for path in sorted(set(before_scalars) | set(after_scalars)):
        if _ledger_metadata_path(path):
            continue
        old, new = before_scalars.get(path), after_scalars.get(path)
        if old == new:
            continue
        path_text = ".".join(path)
        if (isinstance(old, (int, float)) and not isinstance(old, bool)
                and isinstance(new, (int, float)) and not isinstance(new, bool)):
            delta: int | float = new - old
        elif old is None and isinstance(new, (int, float)) and not isinstance(new, bool) and _zero_based_balance_path(path):
            delta = new
        elif new is None and isinstance(old, (int, float)) and not isinstance(old, bool) and _zero_based_balance_path(path):
            delta = -old
        else:
            delta = 0
        events.append(_event(now_ms, "STATE_DELTA", _domain_for_path(path_text), path_text,
                             delta, reason, "runtime_adapter:export_state",
                             {"before": old, "after": new}))
    return events


def _safe_result(result: Any) -> dict[str, Any]:
    if isinstance(result, dict):
        safe: dict[str, Any] = {}
        for key in ("ok", "code", "supported", "elapsed_ms", "status", "mode", "source", "reason",
                    "authoritative", "statePreserved", "expeditionIndex"):
            if key in result and isinstance(result[key], (str, int, float, bool, type(None))):
                safe[key] = result[key]
        return safe
    return {"value": str(result)[:160]}


def _export(adapter: Any, handle: Any) -> dict[str, Any]:
    state = adapter.export_state(handle)
    if not isinstance(state, dict):
        raise SimulationInputError("runtime_adapter.export_state must return a JSON object")
    return _copy_json(state)


def _call_action(adapter: Any, handle: Any, kind: str, params: dict[str, Any], now_ms: int) -> tuple[dict[str, Any], bool]:
    method = getattr(adapter, "call_action", None)
    if not callable(method):
        return {"supported": False, "code": "CALL_ACTION_UNAVAILABLE"}, False
    result = method(handle, kind, copy.deepcopy(params), int(now_ms))
    result_dict = result if isinstance(result, dict) else {"ok": bool(result)}
    supported = (result_dict.get("supported", True) is not False
                 and str(result_dict.get("status", "")).upper() != "UNSUPPORTED"
                 and result_dict.get("code") != "UNSUPPORTED")
    return result_dict, supported


def _result_completed(result: dict[str, Any]) -> bool:
    if result.get("ok") is True:
        return True
    status = str(result.get("status", "")).upper()
    return status in {"OK", "COMPLETE", "SUCCESS"} and result.get("authoritative", True) is not False


def _result_supported(result: dict[str, Any]) -> bool:
    return (result.get("supported", True) is not False
            and str(result.get("status", "")).upper() != "UNSUPPORTED"
            and result.get("code") != "UNSUPPORTED")


def _explicit_dungeon_clear(result: dict[str, Any]) -> bool:
    """Count a clear only when the authored result explicitly says so."""
    if result.get("cleared") is True:
        return True
    outcome = result.get("outcome")
    if not isinstance(outcome, dict):
        return False
    if outcome.get("cleared") is True or str(outcome.get("winner", "")).upper() == "PARTY":
        return True
    return str(outcome.get("outcome", outcome.get("result", ""))).upper() in {"WIN", "VICTORY", "CLEAR", "CLEARED"}


def _explicit_boss_clear(result: dict[str, Any]) -> bool:
    outcome = result.get("outcome")
    if not isinstance(outcome, dict) or not _explicit_dungeon_clear(result):
        return False
    if outcome.get("bossDefeated") is True or outcome.get("bossCleared") is True:
        return True
    for key in ("stopReason", "terminalReason", "endReason", "exitCode", "terminalState"):
        value = str(outcome.get(key, "")).upper()
        if "BOSS" in value:
            return True
    run = outcome.get("run")
    if isinstance(run, dict):
        if run.get("bossDefeated") is True:
            return True
        for key in ("stopReason", "terminalReason", "state"):
            if "BOSS" in str(run.get(key, "")).upper():
                return True
    return False


def _energy_view(state: dict[str, Any]) -> dict[str, Any] | None:
    containers = [state, state.get("resources"), state.get("resourceData")]
    for container in containers:
        if not isinstance(container, dict):
            continue
        energy = container.get("energy")
        if isinstance(energy, dict) and isinstance(energy.get("current"), (int, float)):
            return energy
    return None


def _catalog_int(snapshot: Any, table: str, row_key: str, key: str, column: str) -> int | None:
    try:
        return int(snapshot.value(table, row_key, key, column))
    except (AttributeError, KeyError, TypeError, ValueError):
        return None


class _EnergyOpportunityTracker:
    """Track natural-recovery opportunities without mutating authoritative energy."""

    def __init__(self, snapshot: Any, state: dict[str, Any], now_ms: int = 0) -> None:
        self.interval = _catalog_int(snapshot, "PlayerResourceRuleData", "ruleId",
                                     "ENERGY_RECHARGE_INTERVAL_MS", "numberValue") or 0
        catalog_max = _catalog_int(snapshot, "PlayerResourceRuleData", "ruleId", "ENERGY_MAX", "numberValue")
        energy = _energy_view(state) or {}
        self.maximum = int(energy.get("max", catalog_max or 0) or 0)
        self.current = int(energy.get("current", 0) or 0)
        self.last_ms = int(now_ms)
        self.next_due_ms: int | None = None if self.current >= self.maximum else self.last_ms + self.interval
        self.cap_remainder_ms = 0

    def advance(self, to_ms: int, events: list[dict[str, Any]]) -> int:
        to_ms = int(to_ms)
        if self.interval <= 0 or self.maximum <= 0 or to_ms <= self.last_ms:
            self.last_ms = max(self.last_ms, to_ms)
            return 0
        lost = 0
        if self.current >= self.maximum:
            total = self.cap_remainder_ms + (to_ms - self.last_ms)
            lost, self.cap_remainder_ms = divmod(total, self.interval)
        else:
            next_due = self.next_due_ms or (self.last_ms + self.interval)
            if to_ms >= next_due:
                needed = max(0, self.maximum - self.current)
                cap_at = next_due + max(0, needed - 1) * self.interval
                if to_ms >= cap_at:
                    self.current = self.maximum
                    self.next_due_ms = None
                    lost, self.cap_remainder_ms = divmod(to_ms - cap_at, self.interval)
                else:
                    gained = 1 + (to_ms - next_due) // self.interval
                    self.current = min(self.maximum, self.current + gained)
                    self.next_due_ms = next_due + gained * self.interval
        self.last_ms = to_ms
        if lost:
            events.append(_event(to_ms, "ENERGY_CAP_LOSS", "economy", "energy", 0,
                                 "NATURAL_REGEN_OPPORTUNITY_AT_OR_ABOVE_CAP",
                                 "derived:PlayerResourceRuleData.ENERGY_RECHARGE_INTERVAL_MS",
                                 {"lost_units": int(lost), "interval_ms": self.interval,
                                  "energy_max": self.maximum,
                                  "measurement": "REGEN_OPPORTUNITY_EQUIVALENT_NOT_CURRENCY"}))
        return int(lost)

    def sync(self, state: dict[str, Any], at_ms: int) -> None:
        energy = _energy_view(state)
        if energy is None:
            self.last_ms = int(at_ms)
            return
        previous = self.current
        observed = int(energy.get("current", previous) or 0)
        self.maximum = int(energy.get("max", self.maximum) or self.maximum)
        self.current = observed
        self.last_ms = int(at_ms)
        if observed >= self.maximum:
            self.next_due_ms = None
            self.cap_remainder_ms = 0
        elif previous >= self.maximum or self.next_due_ms is None:
            self.next_due_ms = self.last_ms + self.interval
            self.cap_remainder_ms = 0

    def spend(self, amount: int, at_ms: int, events: list[dict[str, Any]]) -> int:
        lost = self.advance(at_ms, events)
        if amount <= 0 or self.maximum <= 0:
            return lost
        was_capped = self.current >= self.maximum
        self.current = max(0, self.current - int(amount))
        if self.current < self.maximum and (was_capped or self.next_due_ms is None):
            self.next_due_ms = int(at_ms) + self.interval
            self.cap_remainder_ms = 0
        return lost


def _value_at_path(state: Any, path: str) -> Any:
    current = state
    for token in path.split(".") if path else []:
        if isinstance(current, dict) and token in current:
            current = current[token]
        elif isinstance(current, list) and token.isdigit() and int(token) < len(current):
            current = current[int(token)]
        else:
            return None
    return current


def _all_characters(state: dict[str, Any]) -> list[dict[str, Any]]:
    for value in (state.get("characters"), state.get("characterData")):
        if isinstance(value, list):
            return [row for row in value if isinstance(row, dict)]
        if isinstance(value, dict):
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


def _run_policy(snapshot: Any, profile: dict[str, Any]) -> tuple[str | None, str]:
    raw = profile.get("policy")
    policy = "SAFE" if raw in (None, "") else str(raw).upper()
    try:
        authored = {str(row.get("directiveId", "")).upper() for row in snapshot.rows("AutoDirectiveData")}
    except (KeyError, ValueError):
        authored = set(AUTO_DIRECTIVES)
    if policy not in authored:
        return None, f"RUN_POLICY_INVALID_{policy}"
    return policy, "AUTHORED_AUTO_DIRECTIVE"


def _skill_build_value(state: dict[str, Any], target: dict[str, Any]) -> bool | None:
    rows = _all_characters(state)
    if not rows:
        return None
    character_id = str(target.get("character_id", target.get("characterId", "")))
    if character_id:
        rows = [row for row in rows if str(row.get("characterId", "")) == character_id]
    required = [str(skill_id) for skill_id in target.get("skill_ids", []) if str(skill_id)]
    if not required:
        return None
    required_count = int(target.get("character_count", 1) or 1)
    minimum_mastery = int(target.get("mastery_level", 1) or 1)
    exact_slot = str(target.get("slot", ""))
    matched = 0
    for character in rows:
        slots = character.get("skillSlots")
        if not isinstance(slots, dict):
            continue
        metadata = character.get("skillSlotMetadata") if isinstance(character.get("skillSlotMetadata"), dict) else {}
        found_all = True
        for skill_id in required:
            matching_slots = [slot for slot, equipped in slots.items() if equipped == skill_id]
            if exact_slot:
                matching_slots = [slot for slot in matching_slots if slot == exact_slot]
            if not matching_slots:
                found_all = False
                break
            if minimum_mastery > 1:
                levels = []
                for slot in matching_slots:
                    entry = metadata.get(slot)
                    if isinstance(entry, dict) and isinstance(entry.get("masteryLevel"), (int, float)):
                        levels.append(int(entry["masteryLevel"]))
                if not levels or max(levels) < minimum_mastery:
                    found_all = False
                    break
        if found_all:
            matched += 1
    return matched >= required_count


def _engraving_tier_ranks(snapshot: Any) -> dict[str, int]:
    try:
        rows = snapshot.rows("EngravingRuleData")
    except (KeyError, ValueError):
        return {}
    ranks: dict[str, int] = {}
    for row in rows:
        tier = str(row.get("tier", "")).upper()
        try:
            rank = int(row.get("rank", ""))
        except (TypeError, ValueError):
            return {}
        if tier:
            ranks[tier] = rank
    return ranks


def _engraving_build_value(snapshot: Any, state: dict[str, Any], target: dict[str, Any]) -> bool | None:
    inventory = state.get("inventory")
    if not isinstance(inventory, dict):
        return None
    items = inventory.get("items")
    if not isinstance(items, (dict, list)):
        return None
    candidates = []
    if isinstance(items, dict):
        candidates = [row for key, row in items.items() if key != "schemaVersion" and isinstance(row, dict)
                      and row.get("kind") == "EQUIPMENT"]
    else:
        candidates = [row for row in items if isinstance(row, dict) and row.get("kind") == "EQUIPMENT"]
    character_id = str(target.get("character_id", target.get("characterId", "")))
    if character_id:
        equipped = inventory.get("equippedByCharacter") if isinstance(inventory.get("equippedByCharacter"), dict) else {}
        equipped_ids = set()
        slots = equipped.get(character_id)
        if isinstance(slots, dict):
            equipped_ids = {str(item_id) for item_id in slots.values() if item_id}
        candidates = [item for item in candidates
                      if str(item.get("boundCharacterId", "")) == character_id
                      or str(item.get("itemInstanceId", "")) in equipped_ids]
    slot_filter = str(target.get("slot", "")).upper()
    if slot_filter:
        candidates = [item for item in candidates if str(item.get("slot", "")).upper() == slot_filter]
    requirements = target.get("options", [])
    if isinstance(requirements, str):
        requirements = [requirements]
    if not isinstance(requirements, list):
        return None
    tier_ranks = _engraving_tier_ranks(snapshot)
    global_min_tier = str(target.get("min_tier", "")).upper()
    if global_min_tier and global_min_tier not in tier_ranks:
        return None
    for item in candidates:
        sockets = item.get("engravingSockets")
        if not isinstance(sockets, list):
            continue
        occupied = [socket for socket in sockets if isinstance(socket, dict) and socket.get("occupied") is True]
        ok = True
        used: set[int] = set()
        for requirement in requirements:
            if isinstance(requirement, str):
                option = requirement
                minimum = global_min_tier
            elif isinstance(requirement, dict):
                option = str(requirement.get("optionType", requirement.get("option", "")))
                minimum = str(requirement.get("min_tier", requirement.get("tier", global_min_tier))).upper()
            else:
                ok = False
                break
            if minimum and minimum not in tier_ranks:
                return None
            match_index = None
            for index, socket in enumerate(occupied):
                if index in used or str(socket.get("optionType", "")) != option:
                    continue
                tier = str(socket.get("tier", "")).upper()
                if tier not in tier_ranks:
                    continue
                if minimum and tier_ranks[tier] < tier_ranks[minimum]:
                    continue
                match_index = index
                break
            if match_index is None:
                ok = False
                break
            used.add(match_index)
        if ok and requirements:
            return True
    return False


def _target_value(snapshot: Any, state: dict[str, Any], target: dict[str, Any], metrics: dict[str, Any]) -> Any:
    path = target.get("path")
    if isinstance(path, str) and path:
        return _value_at_path(state, path)
    kind = str(target.get("kind", "")).upper()
    if kind in {"RUNS", "RUN_COUNT", "EXPEDITION_RUNS"}:
        return metrics["completed_runs"]
    if kind in {"DUNGEON_CLEARS", "DUNGEON_CLEAR_COUNT"}:
        dungeon = str(target.get("dungeon_id", target.get("dungeonId", "")))
        return metrics["dungeon_clears"].get(dungeon, 0)
    if kind == "DUNGEON_BOSS_CLEAR":
        dungeon = str(target.get("dungeon_id", target.get("dungeonId", "")))
        return metrics.get("boss_clears", {}).get(dungeon, 0)
    if kind in {"RESOURCE_AT_LEAST", "CURRENCY_AT_LEAST"}:
        return resource_amount(state, str(target.get("resource_id", target.get("resourceId", ""))))
    if kind == "EXPEDITION_LEVEL":
        for candidate in ("resources.expeditionProgression.level", "resourceData.expeditionProgression.level",
                          "core.expeditionProgression.level", "expeditionProgression.level"):
            value = _value_at_path(state, candidate)
            if isinstance(value, (int, float)):
                return value
        return None
    if kind in {"CHARACTER_LEVEL", "CHARACTER_PROMOTION"}:
        key = "level" if kind == "CHARACTER_LEVEL" else "promotion"
        character_id = str(target.get("character_id", target.get("characterId", "")))
        rows = _all_characters(state)
        if character_id:
            rows = [row for row in rows if str(row.get("characterId", "")) == character_id]
        values = [row.get(key) for row in rows if isinstance(row.get(key), (int, float))]
        return max(values) if values else None
    if kind == "LEAGUE_TIER":
        for candidate in ("league.season.tierId", "league.tierId", "leagueData.season.tierId"):
            value = _value_at_path(state, candidate)
            if isinstance(value, str):
                return value
        return None
    if kind == "SKILL_BUILD":
        return _skill_build_value(state, target)
    if kind == "ENGRAVING_BUILD":
        return _engraving_build_value(snapshot, state, target)
    if kind == "STABLE_FARM":
        required = int(target.get("value", target.get("at_least", target.get("amount", 0))) or 0)
        return metrics.get("max_stable_completed_runs", 0) >= required if required > 0 else None
    return None


def _target_reached(snapshot: Any, state: dict[str, Any], target: dict[str, Any], metrics: dict[str, Any]) -> bool:
    value = _target_value(snapshot, state, target, metrics)
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    expected = target.get("value", target.get("at_least", target.get("amount", target.get("tier_id"))))
    if isinstance(value, (int, float)) and isinstance(expected, (int, float)):
        return value >= expected
    return expected is not None and value == expected


def _mark_milestones(snapshot: Any, state: dict[str, Any], targets: list[dict[str, Any]], milestones: dict[str, int | None],
                     metrics: dict[str, Any], now_ms: int) -> None:
    for target in targets:
        target_id = str(target.get("id", ""))
        if target_id and milestones.get(target_id) is None and _target_reached(snapshot, state, target, metrics):
            milestones[target_id] = int(now_ms)


def _append_delay_events(events: list[dict[str, Any]], delays: list[dict[str, Any]], now_ms: int) -> None:
    for delay in delays:
        events.append(_event(now_ms, "DELAY", str(delay.get("domain", "growth")),
                             str(delay.get("character_id", "")), 0,
                             str(delay.get("reason", "UNKNOWN")), "player_policies:exported_state", delay))


def _profile_seed(base: int, profile_index: int, replica: int, paired: bool = True) -> int:
    # The same replica seed is deliberately reused across profiles so free/paid policy comparisons
    # see the same authored RNG stream.  Runtime profile metadata remains part of the account id.
    return base + replica if paired else base + profile_index * 1_000_003 + replica


def _inventory_stackables(state: dict[str, Any]) -> dict[str, Any]:
    inventory = state.get("inventory")
    if isinstance(inventory, dict) and isinstance(inventory.get("stackables"), dict):
        return copy.deepcopy(inventory["stackables"])
    return {}


def _expedition_level(state: dict[str, Any]) -> int | None:
    for path in ("resources.expeditionProgression.level", "resources.progression.level",
                 "core.expeditionProgression.level", "core.progression.expeditionLevel"):
        value = _value_at_path(state, path)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return int(value)
    return None


def _daily_state_snapshot(state: dict[str, Any], time_ms: int) -> dict[str, Any]:
    resources = state.get("resources") if isinstance(state.get("resources"), dict) else {}
    energy = _energy_view(state) or {}
    characters: list[dict[str, Any]] = []
    for character in sorted(_all_characters(state), key=lambda row: str(row.get("characterId", ""))):
        row: dict[str, Any] = {
            "character_id": str(character.get("characterId", "")),
            "level": character.get("level"),
            "promotion": character.get("promotion", character.get("rank")),
            "exp": character.get("exp"),
            "overflow_exp": character.get("overflowExp"),
            "stats": copy.deepcopy(character.get("stats", {})) if isinstance(character.get("stats"), dict) else {},
        }
        mastery = {key: copy.deepcopy(value) for key, value in character.items() if "mastery" in str(key).lower()}
        if mastery:
            row["mastery"] = mastery
        pending = character.get("pendingLevelUps")
        if isinstance(pending, dict):
            row["pending_level_ups"] = int(pending.get("count", 0) or 0)
        characters.append(row)
    return {
        "time_ms": int(time_ms),
        "energy": {"current": energy.get("current"), "max": energy.get("max")},
        "gold": resources.get("gold"),
        "wallet": copy.deepcopy(resources.get("wallet", {})) if isinstance(resources.get("wallet"), dict) else {},
        "stackables": _inventory_stackables(state),
        "expedition_level": _expedition_level(state),
        "characters": characters,
    }


def _monthly_pass_observed(state: dict[str, Any]) -> bool | None:
    resources = state.get("resources")
    if not isinstance(resources, dict):
        return None
    convenience = resources.get("convenience")
    if not isinstance(convenience, dict):
        return None
    monthly = convenience.get("monthlyPass")
    if not isinstance(monthly, dict):
        return None
    expiry = monthly.get("expiresAtUtcMs", 0)
    return isinstance(expiry, (int, float)) and expiry > 0


def _run_maintenance(adapter: Any, handle: Any, snapshot: Any, state: dict[str, Any],
                     profile: dict[str, Any], now_ms: int, events: list[dict[str, Any]],
                     energy_tracker: _EnergyOpportunityTracker) -> tuple[dict[str, Any], int]:
    attempted: set[str] = set()
    emitted_delays: set[str] = set()
    completed_actions = 0
    for _ in range(MAX_MAINTENANCE_ACTIONS_PER_WINDOW):
        planned = plan_maintenance(snapshot, state, profile, now_ms)
        for delay in planned["delays"]:
            signature = json.dumps(delay, sort_keys=True, ensure_ascii=False, default=str)
            if signature not in emitted_delays:
                _append_delay_events(events, [delay], now_ms)
                emitted_delays.add(signature)
        candidate = None
        for action in planned["actions"]:
            signature = action["kind"] + ":" + json.dumps(action["params"], sort_keys=True,
                                                           ensure_ascii=False, default=str)
            if signature not in attempted:
                candidate = (signature, action)
                break
        if candidate is None:
            break
        signature, action = candidate
        attempted.add(signature)
        before = state
        result, supported = _call_action(adapter, handle, action["kind"], action["params"], now_ms)
        state = _export(adapter, handle)
        events.extend(_state_diff_events(before, state, now_ms, action["kind"]))
        energy_tracker.sync(state, now_ms)
        events.append(_event(now_ms, "ACTION", action["domain"], action.get("resource_id", ""),
                             1 if _result_completed(result) else 0,
                             str(result.get("code", result.get("status", action["reason"]))),
                             "runtime_adapter:call_action" if supported else "runtime_adapter:unsupported",
                             {"action": action["kind"], "result": _safe_result(result),
                              "policy_reason": action["reason"]}))
        if supported and _result_completed(result):
            completed_actions += 1
        if not supported:
            continue
    return state, completed_actions


def _profile_setup_evidence(state: dict[str, Any], profile: dict[str, Any],
                            events: list[dict[str, Any]], warnings: list[str]) -> list[_Coverage]:
    result: list[_Coverage] = []
    requested_crystals = int(profile.get("initial_crystals", 0) or 0)
    observed_crystals = resource_amount(state, "dimension_crystal")
    if observed_crystals is None:
        crystal_status = "UNKNOWN"
    elif observed_crystals == requested_crystals:
        crystal_status = "MEASURED"
    else:
        crystal_status = "NOT_APPLIED"
        warnings.append("Requested initial_crystals differs from runtime-exported balance")
    result.append(_Coverage("initial_crystals", crystal_status, "RuntimeAdapter.export_state",
                            "scenario request compared with exported balance"))
    events.append(_event(0, "PROFILE_CONFIG", "economy", "dimension_crystal", 0,
                         crystal_status, "runtime_adapter:export_state",
                         {"requested": requested_crystals, "observed": observed_crystals,
                          "profile_application": state.get("profileApplication")}))
    requested_monthly = profile.get("monthly_pass") is True
    observed_monthly = _monthly_pass_observed(state)
    if not requested_monthly:
        monthly_status = "NOT_REQUESTED"
    elif observed_monthly is True:
        monthly_status = "MEASURED"
    elif observed_monthly is False:
        monthly_status = "NOT_APPLIED"
        warnings.append("Requested monthly_pass is inactive in runtime-exported state")
    else:
        monthly_status = "UNKNOWN"
        warnings.append("Requested monthly_pass is not exposed by runtime-exported state")
    result.append(_Coverage("monthly_pass", monthly_status, "RuntimeAdapter.export_state",
                            "scenario request compared with exported entitlement state"))
    return result


def _scheduled_actions(profile: dict[str, Any], horizon_days: int) -> list[dict[str, Any]]:
    source = profile.get("scheduled_actions", [])
    if source is None:
        return []
    if not isinstance(source, list):
        raise SimulationInputError("profile.scheduled_actions must be a list")
    result: list[dict[str, Any]] = []
    for index, row in enumerate(source):
        if not isinstance(row, dict):
            raise SimulationInputError(f"scheduled_actions[{index}] must be an object")
        day = _int(row.get("day"), f"scheduled_actions[{index}].day")
        minute = _int(row.get("minute"), f"scheduled_actions[{index}].minute")
        if day >= horizon_days or minute >= 1440:
            raise SimulationInputError("scheduled action lies outside scenario horizon/day")
        kind = str(row.get("kind", "")).upper()
        params = row.get("params", {})
        if not kind or not isinstance(params, dict):
            raise SimulationInputError("scheduled action needs kind and object params")
        every = row.get("repeat_every_days")
        count = row.get("repeat_count")
        if every is None:
            days = [day]
        else:
            every = _int(every, f"scheduled_actions[{index}].repeat_every_days", minimum=1)
            count = horizon_days if count is None else _int(count, f"scheduled_actions[{index}].repeat_count", minimum=1)
            days = []
            cursor = day
            while cursor < horizon_days and len(days) < count:
                days.append(cursor)
                cursor += every
        for action_day in days:
            result.append({"day": action_day, "minute": minute, "kind": kind,
                           "params": copy.deepcopy(params), "source_index": index,
                           "time_ms": action_day * DAY_MS + minute * MINUTE_MS})
    result.sort(key=lambda row: (row["time_ms"], row["source_index"]))
    return result


def _execute_scheduled_action(adapter: Any, handle: Any, state: dict[str, Any], action: dict[str, Any],
                              call_ms: int, event_ms: int, events: list[dict[str, Any]],
                              energy_tracker: _EnergyOpportunityTracker) -> tuple[dict[str, Any], bool, bool]:
    before = state
    result, supported = _call_action(adapter, handle, action["kind"], action["params"], call_ms)
    state = _export(adapter, handle)
    events.extend(_state_diff_events(before, state, event_ms, action["kind"]))
    energy_tracker.sync(state, event_ms)
    completed = supported and _result_completed(result)
    events.append(_event(event_ms, "SCHEDULED_ACTION", "account", action["kind"],
                         1 if completed else 0,
                         str(result.get("code", result.get("status", "UNKNOWN"))),
                         "runtime_adapter:call_action" if supported else "runtime_adapter:unsupported",
                         {"kind": action["kind"], "params": action["params"],
                          "scheduled_day": action["day"], "scheduled_minute": action["minute"],
                          "adapter_call_ms": call_ms, "result": _safe_result(result)}))
    return state, completed, supported


def _simulate_account(snapshot: Any, adapter: Any, scenario: dict[str, Any], profile: dict[str, Any],
                      profile_index: int, replica: int, coverage: list[_Coverage],
                      warnings: list[str]) -> dict[str, Any]:
    warning_start = len(warnings)
    seed = _profile_seed(int(scenario.get("seed", 0)), profile_index, replica,
                         scenario.get("paired_initial_conditions", True) is not False)
    handle = adapter.create_account(seed, copy.deepcopy(profile))
    state = _export(adapter, handle)
    events: list[dict[str, Any]] = []
    account_coverage = [copy.deepcopy(entry) for entry in coverage]
    if int(profile.get("initial_crystals", 0) or 0) > 0 or profile.get("monthly_pass") is True:
        before = state
        setup_result, setup_supported = _call_action(adapter, handle, "INITIAL_PROFILE", {}, 0)
        state = _export(adapter, handle)
        events.extend(_state_diff_events(before, state, 0, "INITIAL_PROFILE"))
        events.append(_event(0, "ACTION", "account", str(profile.get("id", "")),
                             1 if _result_completed(setup_result) else 0,
                             str(setup_result.get("code", setup_result.get("status", "UNKNOWN"))),
                             "runtime_adapter:call_action" if setup_supported else "runtime_adapter:unsupported",
                             {"action": "INITIAL_PROFILE", "result": _safe_result(setup_result),
                              "scenario_endowment": True}))
        if not setup_supported or not _result_completed(setup_result):
            warnings.append("Initial profile endowment/entitlement could not be applied by the runtime adapter")
    account_coverage.extend(_profile_setup_evidence(state, profile, events, warnings))
    targets = [target for target in scenario.get("targets", []) if isinstance(target, dict)]
    milestones: dict[str, int | None] = {str(target.get("id")): None for target in targets if target.get("id")}
    metrics: dict[str, Any] = {"completed_runs": 0, "run_attempts": 0, "dungeon_clears": {},
                               "boss_clears": {}, "stable_completed_runs": 0,
                               "max_stable_completed_runs": 0}
    _mark_milestones(snapshot, state, targets, milestones, metrics, 0)

    timing = scenario["timing"]
    assumed_run_ms = max(1, int(float(timing["assumed_run_minutes"]) * MINUTE_MS))
    active_fraction = float(timing.get("active_fraction", 1.0))
    maintenance_ms = max(0, int(float(timing.get("maintenance_minutes", 0) or 0) * MINUTE_MS))
    horizon_days = int(scenario["horizon_days"])
    windows = sorted(profile.get("login_windows", []), key=lambda row: int(row.get("start_minute", 0)))
    scheduled = _scheduled_actions(profile, horizon_days)
    scheduled_done: set[tuple[int, int]] = set()
    run_policy, run_policy_reason = _run_policy(snapshot, profile)
    if run_policy is None:
        warnings.append(f"Profile {profile.get('id')} has invalid AutoDirective policy; expeditions are not dispatched")
        account_coverage.append(_Coverage("run_policy", "ERROR", "AutoDirectiveData", run_policy_reason))
    else:
        account_coverage.append(_Coverage("run_policy", "SUPPORTED", "AutoDirectiveData", run_policy))
    daily: list[dict[str, Any]] = []
    energy_tracker = _EnergyOpportunityTracker(snapshot, state, 0)
    expedition_energy_cost = _catalog_int(snapshot, "PlayerResourceRuleData", "ruleId",
                                           "ENERGY_COST_PER_EXPEDITION", "numberValue") or 0

    for day in range(horizon_days):
        day_stats = {"day": day, "login_windows": 0, "run_attempts": 0, "completed_runs": 0,
                     "online_window_ms": 0, "simulated_run_time_ms": 0, "assumed_active_ms": 0,
                     "runtime_elapsed_ms": 0, "energy_cap_loss": 0,
                     "start_snapshot": _daily_state_snapshot(state, day * DAY_MS)}
        energy_exchanges_remaining = int(profile.get("energy_exchanges_per_day", 0) or 0)
        if day in set(profile.get("absent_days", [])):
            for action in scheduled:
                key = (action["source_index"], action["time_ms"])
                if action["day"] == day and key not in scheduled_done:
                    scheduled_done.add(key)
                    events.append(_event(action["time_ms"], "DELAY", "account", action["kind"], 0,
                                         "SCHEDULED_ACTION_ABSENT_DAY", "scenario.scheduled_actions",
                                         {"day": day, "minute": action["minute"]}))
            day_end_ms = (day + 1) * DAY_MS
            day_stats["energy_cap_loss"] += energy_tracker.advance(day_end_ms, events)
            day_stats["end_snapshot"] = _daily_state_snapshot(state, day_end_ms)
            daily.append(day_stats)
            continue
        for window_index, window in enumerate(windows):
            start_ms = day * DAY_MS + int(window["start_minute"]) * MINUTE_MS
            duration_ms = int(window["duration_minutes"]) * MINUTE_MS
            end_ms = start_ms + duration_ms
            day_stats["login_windows"] += 1
            day_stats["online_window_ms"] += duration_ms

            day_stats["energy_cap_loss"] += energy_tracker.advance(start_ms, events)

            before = state
            login_result, login_supported = _call_action(
                adapter, handle, "LOGIN", {"day": day, "window_index": window_index}, start_ms)
            state = _export(adapter, handle)
            events.extend(_state_diff_events(before, state, start_ms, "LOGIN"))
            energy_tracker.sync(state, start_ms)
            events.append(_event(start_ms, "LOGIN", "account", str(profile.get("id", "")), 1,
                                 str(login_result.get("code", "OK")),
                                 "runtime_adapter:call_action" if login_supported else "runtime_adapter:unsupported",
                                 _safe_result(login_result)))
            if not login_supported and profile.get("monthly_pass") is True:
                warnings.append("Monthly-pass login grant could not be verified because LOGIN action is unsupported")
            cursor_ms = start_ms
            window_scheduled = [action for action in scheduled
                                if start_ms <= action["time_ms"] < end_ms
                                and (action["source_index"], action["time_ms"]) not in scheduled_done]
            while window_scheduled and window_scheduled[0]["time_ms"] <= cursor_ms:
                action = window_scheduled.pop(0)
                key = (action["source_index"], action["time_ms"])
                state, completed_action, _ = _execute_scheduled_action(
                    adapter, handle, state, action, cursor_ms, cursor_ms, events, energy_tracker)
                scheduled_done.add(key)
                if completed_action:
                    cursor_ms += maintenance_ms
                    day_stats["assumed_active_ms"] += maintenance_ms
            state, maintenance_count = _run_maintenance(adapter, handle, snapshot, state, profile, cursor_ms,
                                                        events, energy_tracker)
            if maintenance_count:
                cursor_ms += maintenance_count * maintenance_ms
                day_stats["assumed_active_ms"] += maintenance_count * maintenance_ms

            # Exchanges are a player budget/intention.  The adapter alone decides whether a real,
            # currently-authored exchange exists and whether the account can pay it.
            while energy_exchanges_remaining > 0:
                before = state
                exchange_cfg = scenario.get("energy_exchange", {})
                exchange_cfg = exchange_cfg if isinstance(exchange_cfg, dict) else {}
                exchange_mode = str(exchange_cfg.get("mode", "PRODUCT_VALIDATED")).upper()
                action_kind = "ENERGY_EXCHANGE"
                params = {"exchange_units": 1}
                result, supported = _call_action(adapter, handle, action_kind, params, cursor_ms)
                state = _export(adapter, handle)
                events.extend(_state_diff_events(before, state, cursor_ms, action_kind))
                energy_tracker.sync(state, cursor_ms)
                events.append(_event(cursor_ms, "ACTION", "economy", "energy",
                                     1 if _result_completed(result) else 0,
                                     str(result.get("code", result.get("status", "UNKNOWN"))),
                                     "runtime_adapter:call_action" if supported else "runtime_adapter:unsupported",
                                     {"intent": "scenario.energy_exchanges_per_day", "mode": exchange_mode,
                                      "product_rule": False,
                                      "scenario_evidence": str(exchange_cfg.get("evidence", "")),
                                      "result": _safe_result(result)}))
                if not supported:
                    warnings.append("Energy exchange intent is unsupported by the runtime adapter")
                    break
                energy_exchanges_remaining -= 1
                if _result_completed(result):
                    cursor_ms += maintenance_ms
                    day_stats["assumed_active_ms"] += maintenance_ms
                else:
                    break

            while cursor_ms < end_ms:
                next_scheduled = window_scheduled[0] if window_scheduled else None
                if next_scheduled is not None and next_scheduled["time_ms"] < cursor_ms + assumed_run_ms:
                    event_ms = max(cursor_ms, next_scheduled["time_ms"])
                    action = window_scheduled.pop(0)
                    key = (action["source_index"], action["time_ms"])
                    state, completed_action, _ = _execute_scheduled_action(
                        adapter, handle, state, action, event_ms, event_ms, events, energy_tracker)
                    scheduled_done.add(key)
                    cursor_ms = event_ms + (maintenance_ms if completed_action else 0)
                    if completed_action:
                        day_stats["assumed_active_ms"] += maintenance_ms
                    continue
                if cursor_ms + assumed_run_ms > end_ms:
                    break
                dungeon_id = str(profile.get("target_dungeon_id", ""))
                policy = run_policy
                if not dungeon_id or policy is None:
                    warnings.append(f"Profile {profile.get('id')} has no target_dungeon_id")
                    break
                before = state
                result = adapter.execute_expedition(handle, dungeon_id, policy, int(cursor_ms))
                result_dict = result if isinstance(result, dict) else {"ok": bool(result)}
                state = _export(adapter, handle)
                metrics["run_attempts"] += 1
                day_stats["run_attempts"] += 1
                actual_elapsed = result_dict.get("elapsed_ms")
                if isinstance(actual_elapsed, (int, float)) and actual_elapsed >= 0:
                    day_stats["runtime_elapsed_ms"] += int(actual_elapsed)
                completed = _result_completed(result_dict)
                cleared = completed and _explicit_dungeon_clear(result_dict)
                event_ms = cursor_ms + assumed_run_ms if completed else cursor_ms
                if completed:
                    before_energy = _energy_view(before) or {}
                    after_energy = _energy_view(state) or {}
                    before_current = before_energy.get("current")
                    after_current = after_energy.get("current")
                    if (isinstance(before_current, (int, float)) and isinstance(after_current, (int, float))
                            and after_current <= before_current):
                        # The exported post-run state already contains the dispatch debit.  Anchor it
                        # at run start, then let virtual time advance on the existing recharge cadence.
                        energy_tracker.sync(state, cursor_ms)
                    else:
                        # A settlement-side grant (notably expedition-level +100) can exceed the debit.
                        # Model only the authored dispatch cost at start and apply the exported net state at end.
                        day_stats["energy_cap_loss"] += energy_tracker.spend(
                            expedition_energy_cost, cursor_ms, events)
                    day_stats["energy_cap_loss"] += energy_tracker.advance(event_ms, events)
                    energy_tracker.sync(state, event_ms)
                    day_stats["simulated_run_time_ms"] += assumed_run_ms
                    day_stats["assumed_active_ms"] += int(assumed_run_ms * active_fraction)
                else:
                    energy_tracker.sync(state, cursor_ms)
                events.extend(_state_diff_events(before, state, event_ms, "EXPEDITION"))
                if completed:
                    metrics["completed_runs"] += 1
                    day_stats["completed_runs"] += 1
                if cleared:
                    metrics["dungeon_clears"][dungeon_id] = metrics["dungeon_clears"].get(dungeon_id, 0) + 1
                source = str(result_dict.get("source", "runtime_adapter:execute_expedition"))
                events.append(_event(event_ms, "EXPEDITION", "exploration", dungeon_id,
                                     1 if completed else 0, str(result_dict.get("code", result_dict.get("status", "UNKNOWN"))), source,
                                     {"result": _safe_result(result_dict), "started_at_ms": cursor_ms,
                                      "user_time_ms": assumed_run_ms if completed else 0,
                                      "user_time_source": "scenario.timing.assumed_run_minutes",
                                      "runtime_elapsed_ms": actual_elapsed if isinstance(actual_elapsed, (int, float)) else None,
                                      "explicit_dungeon_clear": cleared}))
                _mark_milestones(snapshot, state, targets, milestones, metrics, event_ms)
                if completed:
                    state = _run_maintenance(adapter, handle, snapshot, state, profile, event_ms,
                                             events, energy_tracker)
                    _mark_milestones(snapshot, state, targets, milestones, metrics, event_ms)
                    cursor_ms = event_ms
                if not _result_supported(result_dict) or result_dict.get("code") in {
                        "UNSUPPORTED", "ENERGY_EMPTY", "LOAD_NOT_READY", "CHARACTER_LEVELUP_PENDING",
                        "SKILL_CHOICE_PENDING"}:
                    break
                if not completed:
                    break

            day_stats["energy_cap_loss"] += energy_tracker.advance(end_ms, events)
            _mark_milestones(snapshot, state, targets, milestones, metrics, end_ms)
        day_end_ms = (day + 1) * DAY_MS
        day_stats["energy_cap_loss"] += energy_tracker.advance(day_end_ms, events)
        day_stats["end_snapshot"] = _daily_state_snapshot(state, day_end_ms)
        daily.append(day_stats)

    horizon_ms = horizon_days * DAY_MS
    _mark_milestones(snapshot, state, targets, milestones, metrics, horizon_ms)
    supported_target_kinds = {
        "RUNS", "RUN_COUNT", "EXPEDITION_RUNS", "DUNGEON_CLEARS", "DUNGEON_CLEAR_COUNT",
        "RESOURCE_AT_LEAST", "CURRENCY_AT_LEAST", "EXPEDITION_LEVEL", "CHARACTER_LEVEL",
        "CHARACTER_PROMOTION", "LEAGUE_TIER",
    }
    milestone_status: dict[str, str] = {}
    for target in targets:
        target_id = str(target.get("id", ""))
        if not target_id:
            continue
        if milestones.get(target_id) is not None:
            milestone_status[target_id] = "REACHED"
        else:
            try:
                observable = _target_value(snapshot, state, target, metrics)
                known_kind = bool(target.get("path")) or str(target.get("kind", "")).upper() in supported_target_kinds
                milestone_status[target_id] = "CENSORED" if known_kind and observable is not None else "UNKNOWN"
            except (KeyError, TypeError, ValueError):
                milestone_status[target_id] = "ERROR"
    expedition_events = [event for event in events if event["kind"] == "EXPEDITION"]
    if metrics["completed_runs"] > 0:
        expedition_status = "MEASURED"
    elif expedition_events and all(str(event["details"].get("result", {}).get("status", "")).upper() == "UNSUPPORTED"
                                   for event in expedition_events):
        expedition_status = "UNSUPPORTED"
    elif expedition_events:
        expedition_status = "NO_COMPLETED_RUN"
    else:
        expedition_status = "NOT_OBSERVED"
    account_coverage = [
        _Coverage(entry.domain, expedition_status if entry.domain == "expedition" else entry.status,
                  entry.source, entry.detail)
        for entry in account_coverage
    ]
    account_warnings = sorted(set(warnings[warning_start:]))
    return {
        "profile_id": str(profile["id"]),
        "seed": seed,
        "replica": replica,
        "events": events,
        "daily": daily,
        "milestones": milestones,
        "milestone_status": milestone_status,
        "final_state": state,
        "metrics": metrics,
        "timing": {"assumed_run_ms": assumed_run_ms, "active_fraction": active_fraction,
                   "runtime_elapsed_is_user_time": False},
        "coverage": [entry.as_dict() for entry in account_coverage],
        "warnings": account_warnings,
    }


def simulate(snapshot: Any, scenario: dict[str, Any]) -> dict[str, Any]:
    """Simulate each profile ``count`` times on a virtual clock.

    ``count`` is the number of deterministic replicas per profile.  Product
    mutations come only from ``RuntimeAdapter``.  Scenario timing controls user
    availability and is labelled as an assumption; adapter ``elapsed_ms`` is
    retained separately as runtime/source elapsed evidence.
    """
    _validate_minimal_scenario(scenario)
    if not hasattr(snapshot, "root") or not callable(getattr(snapshot, "rows", None)):
        raise SimulationInputError("snapshot must provide root and rows(name)")
    adapter = _runtime_adapter(snapshot, scenario)
    capabilities_method = getattr(adapter, "capabilities", None)
    capabilities = capabilities_method() if callable(capabilities_method) else {}
    action_caps = capabilities.get("actions", {}) if isinstance(capabilities, dict) else {}
    supported_actions = action_caps.get("supported", []) if isinstance(action_caps, dict) else []
    coverage = [
        _Coverage("catalog", "SUPPORTED", "CatalogSnapshot", "CSV values come from the fixed snapshot"),
        _Coverage("expedition", "AVAILABLE", "RuntimeAdapter.execute_expedition",
                  "Becomes MEASURED only after an authoritative completed run"),
        _Coverage("account_state", "MEASURED", "RuntimeAdapter.export_state",
                  "Ledger records JSON state differences; it never reapplies rewards"),
        _Coverage("domain_actions", "AVAILABLE" if supported_actions else "UNSUPPORTED",
                  "RuntimeAdapter.call_action", "Growth/login/league coverage follows adapter capabilities"),
        _Coverage("play_time", "ASSUMPTION", "scenario.timing",
                  "Login windows and assumed run minutes are scenario inputs, separate from runtime elapsed"),
    ]
    warnings: list[str] = []
    accounts: list[dict[str, Any]] = []
    for profile_index, profile in enumerate(scenario["profiles"]):
        for replica in range(int(scenario.get("count", 1))):
            accounts.append(_simulate_account(snapshot, adapter, scenario, profile,
                                              profile_index, replica, coverage, warnings))
    unknown_target_kinds = sorted({str(target.get("kind", "")) for target in scenario.get("targets", [])
                                   if isinstance(target, dict) and str(target.get("kind", "")).upper() not in {
                                       "RUNS", "RUN_COUNT", "EXPEDITION_RUNS", "DUNGEON_CLEARS",
                                       "DUNGEON_CLEAR_COUNT", "RESOURCE_AT_LEAST", "CURRENCY_AT_LEAST",
                                       "EXPEDITION_LEVEL", "CHARACTER_LEVEL", "CHARACTER_PROMOTION", "LEAGUE_TIER"
                                   } and not target.get("path")})
    if unknown_target_kinds:
        warnings.append("Unsupported target kinds remain UNKNOWN: " + ", ".join(unknown_target_kinds))
        coverage.append(_Coverage("targets", "PARTIAL", "account_simulator", "Unknown target kinds are never inferred"))
    expedition_statuses = {
        entry["status"] for account in accounts for entry in account.get("coverage", [])
        if entry.get("domain") == "expedition"
    }
    aggregate_expedition = ("MEASURED" if "MEASURED" in expedition_statuses
                            else "UNSUPPORTED" if expedition_statuses == {"UNSUPPORTED"}
                            else "NOT_OBSERVED")
    coverage = [_Coverage(entry.domain, aggregate_expedition if entry.domain == "expedition" else entry.status,
                          entry.source, entry.detail) for entry in coverage]
    return {"accounts": accounts, "coverage": [entry.as_dict() for entry in coverage],
            "warnings": sorted(set(warnings))}
