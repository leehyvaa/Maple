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
import inspect
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass
from typing import Any, Iterable

try:
    from .player_policies import AUTO_DIRECTIVES, plan_maintenance, resource_amount
    from .dungeon_policy import choose_dungeon
    from .execution_control import AccountExecutionControl, GuardedAdapter, BoundedEvents
except ImportError:  # pragma: no cover - direct-file execution support
    from player_policies import AUTO_DIRECTIVES, plan_maintenance, resource_amount
    from dungeon_policy import choose_dungeon
    from execution_control import AccountExecutionControl, GuardedAdapter, BoundedEvents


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
    from .fidelity import execution_mode
    fast = execution_mode(scenario) != "EXACT"
    name = "fast_runtime_adapter" if fast else "runtime_adapter"
    module = importlib.import_module(f"{__package__}.{name}" if __package__ else name)
    cls = getattr(module, "FastRuntimeAdapter" if fast else "RuntimeAdapter", None)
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
    return (any(token in metadata_tokens for token in lowered)
            or any(token.startswith("pending") for token in lowered)
            or any(token.endswith("receipt") or token.endswith("receipts") for token in lowered))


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
                    "authoritative", "statePreserved", "expeditionIndex", "failureMethod", "failureDependency",
                    "failureLine", "failureBoundary", "claimed", "failed", "crystals_spent", "energy_granted",
                    "monthly_crystals", "mutated", "changed", "duplicate", "completed",
                    "outcome_method", "accounting_method", "evidence_level"):
            if key in result and isinstance(result[key], (str, int, float, bool, type(None))):
                safe[key] = result[key]
        if isinstance(result.get("modelTransition"), dict):
            safe["modelTransition"] = _copy_json(result["modelTransition"])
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
    if result.get("ok") is False or result.get("authoritative") is False:
        return False
    if str(result.get("status", "")).upper() in {"PAUSED_ONLINE_WINDOW", "RUNNING", "PENDING", "ERROR_HOST_BOUNDARY", "ERROR", "UNSUPPORTED"}:
        return False
    if result.get("ok") is True:
        return True
    status = str(result.get("status", "")).upper()
    return status in {"OK", "COMPLETE", "SUCCESS"} and result.get("authoritative", True) is not False


def _configured_action_completed(kind: str, result: dict[str, Any]) -> bool:
    """An accepted scenario input is not an authoritative game outcome.

    INITIAL_PROFILE and the explicitly configured energy exchange intentionally
    carry authoritative=False. Accept their successful host transaction without
    relabelling them as product features, rewards or expedition completions.
    """
    if _result_completed(result):
        return True
    codes = {"INITIAL_PROFILE": {"OK_SCENARIO_INITIAL_PROFILE", "DUPLICATE"},
             "ENERGY_EXCHANGE": {"OK_SCENARIO_RULE", "DUPLICATE"}}
    return (kind in codes and result.get("ok") is True and _result_supported(result)
            and result.get("source") == "SCENARIO_INITIAL_OR_EXCHANGE"
            and result.get("status") == "OK" and result.get("code") in codes[kind])


def _execution_completed(result: dict[str, Any], *, allow_model: bool = False) -> bool:
    """Original success or an explicit conditional model settlement, not an override."""
    from .fidelity import model_completed
    return _result_completed(result) or (allow_model and model_completed(result))


def _result_supported(result: dict[str, Any]) -> bool:
    return (result.get("supported", True) is not False
            and str(result.get("status", "")).upper() != "UNSUPPORTED"
            and result.get("code") != "UNSUPPORTED")


def _explicit_dungeon_clear(result: dict[str, Any]) -> bool | None:
    """A single combat winner is not an expedition's terminal outcome."""
    if type(result.get("cleared")) is bool:
        return result["cleared"]
    terminal = result.get("terminal")
    if isinstance(terminal, dict) and type(terminal.get("cleared")) is bool:
        return terminal["cleared"]
    return None


def _explicit_boss_clear(result: dict[str, Any]) -> bool | None:
    """Only an authored terminal boss observation may satisfy the boss target.

    A boss may have been killed before a later failed escape. Conversely a
    BOSS directive/stop reason is not a kill. Preserve unavailable evidence.
    """
    terminal = result.get("terminal")
    if not isinstance(terminal, dict):
        return None
    if "playerBossClear" in terminal:
        return terminal["playerBossClear"] if type(terminal["playerBossClear"]) is bool else None
    for key in ("bossDefeated", "bossCleared"):
        if type(terminal.get(key)) is bool:
            return terminal[key]
    return None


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


def _source_elapsed_time(state: dict[str, Any], source_timestamp: Any) -> int | None:
    """Convert a source timestamp only with an explicitly exported clock mapping."""
    clock = state.get("clock")
    if not isinstance(clock, dict) or isinstance(source_timestamp, bool) or not isinstance(source_timestamp, (int, float)):
        return None
    source_now, elapsed = clock.get("source_utc_ms"), clock.get("elapsed_ms")
    if not isinstance(source_now, (int, float)) or not isinstance(elapsed, (int, float)):
        return None
    return int(source_timestamp - (source_now - elapsed))


def _execute_online(adapter: Any, name: str, args: tuple, until_ms: int) -> dict[str, Any]:
    """Pass the explicit online deadline to implementations supporting that contract.

    Small legacy test adapters have no source command clock. Their signature is
    kept usable for isolated unit tests; actual RuntimeAdapter supports deadlines.
    """
    raw = adapter.raw if isinstance(adapter, GuardedAdapter) else adapter
    raw_method = getattr(raw, name)
    kwargs = {"online_until_ms": until_ms} if "online_until_ms" in inspect.signature(raw_method).parameters else {}
    return getattr(adapter, name)(*args, **kwargs)


def _wait_for_progress(adapter: Any, handle: Any, snapshot: Any, state: dict[str, Any], now_ms: int,
                       end_ms: int, events: list[dict[str, Any]], tracker: Any) -> tuple[dict[str, Any], int | None]:
    next_ms = _next_resource_or_job_time(snapshot, state, now_ms)
    if next_ms is None or next_ms >= end_ms:
        return state, None
    tracker.advance(next_ms, events)
    events.append(_event(next_ms, "WAIT", "account", "", 0, "OBSERVED_RESOURCE_OR_JOB_TIMER",
                         "source:nextRechargeAtUtcMs_or_completeAtUtcMs",
                         {"from_ms": now_ms, "duration_ms": next_ms - now_ms, "online": True}))
    before = state
    result, _ = _call_action(adapter, handle, "LOGIN", {}, next_ms)
    state = _export(adapter, handle)
    events.extend(_state_diff_events(before, state, next_ms, "ONLINE_TIMER_REFRESH"))
    tracker.sync(state, next_ms)
    events.append(_event(next_ms, "ACTION", "account", "", 0, "ONLINE_TIMER_REFRESH",
                         "runtime_adapter:LOGIN", {"result": _safe_result(result)}))
    return state, next_ms


def _next_resource_or_job_time(snapshot: Any, state: dict[str, Any], now_ms: int) -> int | None:
    """Choose an observable future wake-up, never a guessed success or free reward."""
    from .player_policies import _jobs
    times = []
    for job in _jobs(state):
        if job.get("state") == "RUNNING":
            due = _source_elapsed_time(state, job.get("completeAtUtcMs"))
            if due is not None and due > now_ms:
                times.append(due)
    energy = _energy_view(state) or {}
    cost = _catalog_int(snapshot, "PlayerResourceRuleData", "ruleId", "ENERGY_COST_PER_EXPEDITION", "numberValue")
    interval = _catalog_int(snapshot, "PlayerResourceRuleData", "ruleId", "ENERGY_RECHARGE_INTERVAL_MS", "numberValue")
    current = energy.get("current")
    due = _source_elapsed_time(state, energy.get("nextRechargeAtUtcMs"))
    if (cost is not None and interval and isinstance(current, (int, float)) and current < cost
            and due is not None and energy.get("nextRechargeAtUtcMs", 0) > 0):
        affordable = due + max(0, int(cost - current) - 1) * interval
        if affordable > now_ms:
            times.append(affordable)
    return min(times) if times else None


def _observed_dispatch_blockers(state: dict[str, Any], energy_cost: int | None) -> list[dict[str, Any]]:
    """Policy waits from observed state; these are not fabricated source replies."""
    from .player_policies import _busy_character_ids, _pending_offers
    blockers = []
    current = (_energy_view(state) or {}).get("current")
    if energy_cost is not None and isinstance(current, (int, float)) and current < energy_cost:
        blockers.append({"domain": "energy", "reason": "OBSERVED_INSUFFICIENT_ENTRY_ENERGY",
                         "current": current, "required": energy_cost})
    roster = (state.get("roster") or {}).get("squads")
    if isinstance(roster, dict):
        active = next((s for s in roster.get("squads", []) if isinstance(s, dict)
                       and s.get("squadId") == roster.get("activeSquadId")), None)
        if isinstance(active, dict):
            selected = set(active.get("memberIds") or [])
            busy = _busy_character_ids(state)
            for character in _all_characters(state):
                identity = character.get("characterId")
                if identity not in selected:
                    continue
                if identity in busy or character.get("runLockId"):
                    blockers.append({"domain": "availability", "reason": "SELECTED_CHARACTER_JOB_LOCKED",
                                     "character_id": identity})
                elif _pending_offers(character):
                    blockers.append({"domain": "growth", "reason": "SELECTED_CHARACTER_GROWTH_CHOICE_PENDING",
                                     "character_id": identity})
                elif (character.get("injury") or {}).get("severity") == "HEAVY":
                    blockers.append({"domain": "availability", "reason": "SELECTED_CHARACTER_HEAVY_INJURY",
                                     "character_id": identity})
    return blockers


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
        source_due = _source_elapsed_time(state, energy.get("nextRechargeAtUtcMs"))
        if self.current < self.maximum and source_due is not None and energy.get("nextRechargeAtUtcMs", 0) > 0:
            self.next_due_ms = source_due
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
            if previous < self.maximum:
                self.cap_remainder_ms = 0
        elif previous >= self.maximum or self.next_due_ms is None:
            self.next_due_ms = self.last_ms + self.interval
            self.cap_remainder_ms = 0
        source_due = _source_elapsed_time(state, energy.get("nextRechargeAtUtcMs"))
        if observed < self.maximum and source_due is not None and energy.get("nextRechargeAtUtcMs", 0) > 0:
            self.next_due_ms = source_due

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
        authored = set()
    # Current product source accepts both persisted AutoDirectiveData ids and
    # canonical strategy-plan ids such as MONSTER_HUNT.  Do not incorrectly
    # reject a canonical strategy just because it is intentionally absent from
    # the legacy CSV table.
    if policy not in authored and policy not in AUTO_DIRECTIVES:
        return None, f"RUN_POLICY_INVALID_{policy}"
    return policy, "AUTHORED_AUTO_DIRECTIVE" if policy in authored else "AUTHORED_CANONICAL_AUTO_STRATEGY"


def _skill_build_value(state: dict[str, Any], target: dict[str, Any], snapshot: Any = None) -> bool | None:
    rows = _all_characters(state)
    if not rows:
        return None
    character_id = str(target.get("character_id", target.get("characterId", "")))
    if character_id:
        rows = [row for row in rows if str(row.get("characterId", "")) == character_id]
    required = [requirement for requirement in target.get("skill_ids", []) if requirement]
    if not required:
        return None
    required_count = int(target.get("character_count", 1) or 1)
    minimum_mastery = int(target.get("mastery_level", 1) or 1)
    exact_slot = str(target.get("slot", ""))
    matched = 0
    for character in rows:
        if character.get("retired") is True or _character_busy_sources(state, character):
            continue
        slots = character.get("skillSlots")
        if not isinstance(slots, dict):
            continue
        metadata = character.get("skillSlotMetadata") if isinstance(character.get("skillSlotMetadata"), dict) else {}
        found_all = True
        for requirement in required:
            skill_id = str(requirement.get("skill_id", "")) if isinstance(requirement, dict) else str(requirement)
            # Per-skill conditions supplement the build-wide constraints.
            skill_mastery = max(minimum_mastery, int(requirement.get("min_mastery", 1))) if isinstance(requirement, dict) else minimum_mastery
            skill_slot = str(requirement.get("slot", "")) if isinstance(requirement, dict) else ""
            matching_slots = [slot for slot, equipped in slots.items() if equipped == skill_id]
            if exact_slot:
                matching_slots = [slot for slot in matching_slots if slot == exact_slot]
            if skill_slot:
                matching_slots = [slot for slot in matching_slots if slot == skill_slot]
            if snapshot is not None:
                from .player_policies import _slot_accepts_skill
                matching_slots = [slot for slot in matching_slots
                                  if _slot_accepts_skill(snapshot, character, skill_id, slot, state)]
            if not matching_slots:
                found_all = False
                break
            if skill_mastery > 1:
                levels = []
                for slot in matching_slots:
                    entry = metadata.get(slot)
                    if isinstance(entry, dict) and isinstance(entry.get("masteryLevel"), (int, float)):
                        levels.append(int(entry["masteryLevel"]))
                if not levels or max(levels) < skill_mastery:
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
        candidates = [item for item in candidates if str(item.get("itemInstanceId", "")) in equipped_ids]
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
        # Keep all viable assignments across the equipment's three sockets:
        # a broad requirement must not consume a later exact-tier/index match.
        assignments: set[frozenset[int]] = {frozenset()}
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
            matching_indices = []
            for index, socket in enumerate(occupied):
                if str(socket.get("optionType", "")) != option:
                    continue
                tier = str(socket.get("tier", "")).upper()
                if tier not in tier_ranks:
                    continue
                if minimum and tier_ranks[tier] < tier_ranks[minimum]:
                    continue
                if isinstance(requirement, dict):
                    minimum_value = requirement.get("min_value")
                    if minimum_value is not None and (not isinstance(socket.get("value"), (int, float))
                                                       or socket["value"] < minimum_value):
                        continue
                    if requirement.get("socket_index") is not None and socket.get("socketIndex") != requirement["socket_index"]:
                        continue
                matching_indices.append(index)
            assignments = {used | {index} for used in assignments
                           for index in matching_indices if index not in used}
            if not assignments:
                ok = False
                break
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
        count = metrics["dungeon_clears"].get(dungeon, 0)
        required = target.get("value", target.get("at_least", 1))
        if isinstance(required, (int, float)) and count >= required:
            return count
        if any(r.get("dungeon_id") == dungeon and r.get("cleared") is None for r in metrics.get("run_history", [])):
            return None
        return count
    if kind == "DUNGEON_BOSS_CLEAR":
        dungeon = str(target.get("dungeon_id", target.get("dungeonId", "")))
        count = metrics.get("boss_clears", {}).get(dungeon, 0)
        required = target.get("value", target.get("at_least", 1))
        if isinstance(required, (int, float)) and count >= required:
            return count
        if any(r.get("dungeon_id") == dungeon and r.get("boss_cleared") is None for r in metrics.get("run_history", [])):
            return None
        return count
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
        count = int(target.get("character_count", 1))
        return sorted(values, reverse=True)[count - 1] if count > 0 and len(values) >= count else None
    if kind == "LEAGUE_TIER":
        for candidate in ("league.season.tierId", "league.tierId", "leagueData.season.tierId"):
            value = _value_at_path(state, candidate)
            if isinstance(value, str):
                return value
        return None
    if kind == "SKILL_BUILD":
        return _skill_build_value(state, target, snapshot)
    if kind == "ENGRAVING_BUILD":
        return _engraving_build_value(snapshot, state, target)
    if kind == "STABLE_FARM":
        dungeon = str(target.get("dungeon_id", ""))
        history = [r for r in metrics.get("run_history", []) if not dungeon or r.get("dungeon_id") == dungeon]
        sample_count = int(target.get("sample_count", target.get("value", 0)) or 0)
        if sample_count < 1:
            return None
        if len(history) < sample_count:
            return False
        recent = history[-sample_count:]
        if any(not isinstance(row.get("cleared"), bool) for row in recent):
            return None
        minimum = float(target.get("min_win_rate", 1.0))
        return sum(row["cleared"] for row in recent) / sample_count >= minimum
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


def _character_busy_sources(state: dict[str, Any], character: dict[str, Any]) -> list[str]:
    character_id = str(character.get("characterId", ""))
    sources: list[str] = []
    if str(character.get("runLockId", "")):
        sources.append("RUN_LOCK")
    from .player_policies import _jobs
    rows = _jobs(state)
    for job in rows:
        if str(job.get("characterId", "")) != character_id:
            continue
        state_name = str(job.get("state", "")).upper()
        if state_name in {"RUNNING", "READY"}:
            kind = str(job.get("kind", job.get("jobKind", "JOB"))).upper() or "JOB"
            sources.append(f"LIFECYCLE_{kind}_{state_name}")
    return sorted(set(sources))


def _engraving_socket_projection(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, dict):
        sockets = [value for key, value in raw.items()
                   if key != "schemaVersion" and isinstance(value, dict)]
    elif isinstance(raw, list):
        sockets = [value for value in raw if isinstance(value, dict)]
    else:
        return []
    result = []
    for socket in sockets:
        result.append({
            "socket_index": socket.get("socketIndex"),
            "option_type": socket.get("optionType"),
            "tier": socket.get("tier"),
            "value": socket.get("value"),
            "occupied": socket.get("occupied") is True,
        })
    result.sort(key=lambda row: int(row.get("socket_index") or 0))
    return result


def _equipped_item_projection(state: dict[str, Any], character_id: str) -> tuple[dict[str, str], dict[str, Any]]:
    inventory = state.get("inventory")
    if not isinstance(inventory, dict):
        return {}, {}
    equipped = inventory.get("equippedByCharacter")
    slots = equipped.get(character_id) if isinstance(equipped, dict) else None
    if not isinstance(slots, dict):
        return {}, {}
    items = inventory.get("items")
    if not isinstance(items, dict):
        items = {}
    ids: dict[str, str] = {}
    projected: dict[str, Any] = {}
    for slot in ("weapon", "armor", "accessory"):
        item_id = str(slots.get(slot, ""))
        ids[slot] = item_id
        if not item_id:
            continue
        item = items.get(item_id)
        if not isinstance(item, dict):
            continue
        projected[slot] = {
            "item_instance_id": item_id,
            "template_id": str(item.get("templateId", "")),
            "equipment_level": item.get("equipmentLevel", item.get("itemLevel")),
            "engraving_sockets": _engraving_socket_projection(item.get("engravingSockets")),
        }
    return ids, projected


def _skill_slot_metadata_projection(character: dict[str, Any]) -> dict[str, Any]:
    metadata = character.get("skillSlotMetadata")
    if not isinstance(metadata, dict):
        return {}
    result: dict[str, Any] = {}
    for index in range(1, 6):
        slot = f"slot{index}"
        entry = metadata.get(slot)
        if not isinstance(entry, dict):
            continue
        result[slot] = {
            "skill_id": str(entry.get("skillId", "")),
            "mastery_level": entry.get("masteryLevel"),
            "mastery_exp": entry.get("masteryExp"),
            "source": entry.get("source"),
            "grade": entry.get("grade"),
            "inherited_level": entry.get("inheritedLevel"),
        }
    return result


def _daily_state_snapshot(state: dict[str, Any], time_ms: int) -> dict[str, Any]:
    resources = state.get("resources") if isinstance(state.get("resources"), dict) else {}
    energy = _energy_view(state) or {}
    characters: list[dict[str, Any]] = []
    for character in sorted(_all_characters(state), key=lambda row: str(row.get("characterId", ""))):
        character_id = str(character.get("characterId", ""))
        equipped_item_ids, equipped_items = _equipped_item_projection(state, character_id)
        busy_sources = _character_busy_sources(state, character)
        row: dict[str, Any] = {
            "character_id": character_id,
            "level": character.get("level"),
            "promotion": character.get("promotion", character.get("rank")),
            "exp": character.get("exp"),
            "overflow_exp": character.get("overflowExp"),
            "ability": character.get("ability"),
            "potential": character.get("potential"),
            "stats": copy.deepcopy(character.get("stats", {})) if isinstance(character.get("stats"), dict) else {},
            "grade": character.get("grade", character.get("uniqueSkillGrade")),
            "unique_skill_id": str(character.get("uniqueSkillId", "")),
            "unique_skill_grade": character.get("uniqueSkillGrade"),
            "unique_skill_level": character.get("uniqueSkillLevel"),
            "growth_policy": copy.deepcopy(character.get("growthPolicy", {}))
                if isinstance(character.get("growthPolicy"), dict) else character.get("growthPolicy"),
            "skill_slots": copy.deepcopy(character.get("skillSlots", {}))
                if isinstance(character.get("skillSlots"), dict) else {},
            "skill_slot_metadata": _skill_slot_metadata_projection(character),
            "injury": copy.deepcopy(character.get("injury", {}))
                if isinstance(character.get("injury"), dict) else character.get("injury"),
            "run_lock_id": str(character.get("runLockId", "")),
            "run_locked": bool(str(character.get("runLockId", ""))),
            "busy": bool(busy_sources),
            "busy_sources": busy_sources,
            "equipped_item_ids": equipped_item_ids,
            "equipped_items": equipped_items,
        }
        # Combat power is copied only when the authoritative state already exposes it.  No
        # equipment/stat summation is performed in the balance simulator.
        for source_key, output_key in (("power", "combat_power"),
                                       ("combatPower", "combat_power"),
                                       ("uninjuredPower", "uninjured_power")):
            value = character.get(source_key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                row[output_key] = value
        pending = character.get("pendingLevelUps")
        if isinstance(pending, dict):
            row["pending_level_ups"] = int(pending.get("count", 0) or 0)
        characters.append(row)
    return {
        "time_ms": int(time_ms),
        "energy": {"current": energy.get("current"), "max": energy.get("max"),
                   "next_recharge_source_utc_ms": energy.get("nextRechargeAtUtcMs"),
                   "next_recharge_elapsed_ms": _source_elapsed_time(state, energy.get("nextRechargeAtUtcMs"))
                       if energy.get("nextRechargeAtUtcMs", 0) else None},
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
                     energy_tracker: _EnergyOpportunityTracker,
                     action_budget: dict[str, int] | None = None, *,
                     until_ms: int | None = None, maintenance_ms: int = 0,
                     observation_callback: Any = None) -> tuple[dict[str, Any], int]:
    attempted: set[str] = set()
    emitted_delays: set[str] = set()
    completed_actions = 0
    for _ in range(MAX_MAINTENANCE_ACTIONS_PER_WINDOW):
        if isinstance(adapter, GuardedAdapter) and adapter.control.halted:
            break
        action_ms = now_ms + completed_actions * maintenance_ms
        if until_ms is not None and (action_ms >= until_ms or action_ms + maintenance_ms > until_ms):
            break
        if action_budget is not None and action_budget.get("remaining", 0) <= 0:
            _append_delay_events(events, [{"domain": "maintenance", "reason": "AUTO_ACTION_SAFETY_CAP_REACHED",
                                           "limit": 128}], now_ms)
            break
        planned = plan_maintenance(snapshot, state, profile, action_ms)
        for delay in planned["delays"]:
            signature = json.dumps(delay, sort_keys=True, ensure_ascii=False, default=str)
            if signature not in emitted_delays:
                _append_delay_events(events, [delay], action_ms)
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
        if action_budget is not None:
            action_budget["remaining"] = max(0, action_budget.get("remaining", 0) - 1)
        before = state
        result, supported = _call_action(adapter, handle, action["kind"], action["params"], action_ms)
        state = _export(adapter, handle)
        events.extend(_state_diff_events(before, state, action_ms, action["kind"]))
        energy_tracker.sync(state, action_ms)
        events.append(_event(action_ms, "ACTION", action["domain"], action.get("resource_id", ""),
                             1 if _result_completed(result) else 0,
                             str(result.get("code", result.get("status", action["reason"]))),
                             "runtime_adapter:call_action" if supported else "runtime_adapter:unsupported",
                             {"action": action["kind"], "result": _safe_result(result),
                              "policy_reason": action["reason"]}))
        if callable(observation_callback) and not (isinstance(adapter, GuardedAdapter) and adapter.control.halted):
            observation_callback(state, action_ms)
        # A rejected action also occupies the explicitly assumed management time.
        # Never execute a whole maintenance batch at one clock and charge it later.
        completed_actions += 1
        if supported and _result_completed(result) and action["kind"] in {"START_PROMOTION", "START_HEAL", "START_SCOUT"}:
            # A newly created zero-duration job can become READY immediately.
            # Permit a fresh source refresh; do not replay the start operation.
            attempted = {key for key in attempted if not key.startswith("GET_LIFECYCLE:")}
        if not supported:
            continue
    return state, completed_actions


def _profile_setup_evidence(snapshot: Any, before_state: dict[str, Any], state: dict[str, Any],
                            profile: dict[str, Any], setup_result: dict[str, Any] | None,
                            events: list[dict[str, Any]], warnings: list[str]) -> list[_Coverage]:
    result: list[_Coverage] = []
    requested_crystals = int(profile.get("initial_crystals", 0) or 0)
    before_crystals = resource_amount(before_state, "dimension_crystal")
    observed_crystals = resource_amount(state, "dimension_crystal")
    requested_monthly = profile.get("monthly_pass") is True
    # create_account may already have performed the idempotent initial action.
    # Its captured before/after evidence, not a second grant expectation, is the
    # initial endowment boundary. No resource is credited here.
    initial_evidence = state.get("initialProfileEvidence", {})
    captured = isinstance(initial_evidence, dict) and bool(initial_evidence)
    missing_evidence: list[str] = []
    inconsistent_evidence: list[str] = []
    if captured:
        count_fields = ("balance_before", "balance_after", "scenario_initial_crystals",
                        "initial_monthly_daily_crystals")
        missing_evidence.extend(field for field in count_fields
                                if type(initial_evidence.get(field)) is not int
                                or initial_evidence[field] < 0)
        if "balance_before" not in missing_evidence:
            before_crystals = initial_evidence["balance_before"]
        if "scenario_initial_crystals" not in missing_evidence and initial_evidence["scenario_initial_crystals"] != requested_crystals:
            inconsistent_evidence.append("CAPTURED_ENDOWMENT_DIFFERS_FROM_PROFILE")
        if "balance_after" not in missing_evidence and initial_evidence["balance_after"] != observed_crystals:
            inconsistent_evidence.append("CAPTURED_BALANCE_DIFFERS_FROM_OBSERVED_SETUP_STATE")
    elif setup_result is not None and setup_result.get("code") == "DUPLICATE":
        missing_evidence.append("DUPLICATE_WITHOUT_ORIGINAL_GRANT_OBSERVATION")
    try:
        monthly_daily = int(snapshot.value(
            "CommerceRuleData", "ruleId", "MONTHLY_DAILY_CRYSTAL_QUANTITY", "integerValue")) if requested_monthly else 0
    except (AttributeError, KeyError, TypeError, ValueError):
        monthly_daily = None if requested_monthly else 0
    if monthly_daily is None or monthly_daily < 0:
        missing_evidence.append("AUTHORED_MONTHLY_INTEGER_VALUE_UNAVAILABLE")
        monthly_daily = None
    if (captured and "initial_monthly_daily_crystals" not in missing_evidence
            and monthly_daily is not None and initial_evidence["initial_monthly_daily_crystals"] != monthly_daily):
        inconsistent_evidence.append("CAPTURED_MONTHLY_GRANT_DIFFERS_FROM_AUTHORED_RULE")
    setup_ok = setup_result is None or _configured_action_completed("INITIAL_PROFILE", setup_result)
    expected_after = None
    if before_crystals is not None and monthly_daily is not None and setup_ok:
        expected_after = before_crystals + requested_crystals + monthly_daily
    if not setup_ok or inconsistent_evidence:
        crystal_status = "NOT_APPLIED"
    elif observed_crystals is None or expected_after is None or missing_evidence:
        crystal_status = "UNKNOWN"
    elif requested_crystals == 0 and not requested_monthly and observed_crystals == expected_after:
        crystal_status = "NOT_REQUESTED"
    elif observed_crystals == expected_after:
        crystal_status = "MEASURED"
    else:
        crystal_status = "NOT_APPLIED"
    if crystal_status == "NOT_APPLIED":
        warnings.append("Initial profile crystal mutation differs from the authored endowment plus monthly day-0 grant")
    elif crystal_status == "UNKNOWN":
        warnings.append("Initial profile evidence is incomplete: " + ", ".join(missing_evidence or ["SETUP_BALANCE_UNAVAILABLE"]))
    result.append(_Coverage("initial_crystals", crystal_status, "RuntimeAdapter.export_state",
                            "setup before/after balance compared with authored scenario and monthly grant"))
    events.append(_event(0, "PROFILE_CONFIG", "economy", "dimension_crystal", 0,
                         crystal_status, "runtime_adapter:export_state",
                         {"requested": requested_crystals, "before": before_crystals,
                          "monthly_day0": monthly_daily, "expected_after": expected_after,
                          "observed": observed_crystals,
                          "captured_evidence": copy.deepcopy(initial_evidence) if captured else None,
                          "missing_evidence": missing_evidence, "inconsistent_evidence": inconsistent_evidence,
                          "monthly_rule_column": "CommerceRuleData.integerValue",
                          "profile_application": state.get("profileApplication")}))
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
        if row.get("repeat_daily") is True:
            every = 1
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
    completed = supported and _configured_action_completed(action["kind"], result)
    events.append(_event(event_ms, "SCHEDULED_ACTION", "account", action["kind"],
                         1 if completed else 0,
                         str(result.get("code", result.get("status", "UNKNOWN"))),
                         "runtime_adapter:call_action" if supported else "runtime_adapter:unsupported",
                         {"kind": action["kind"], "params": action["params"],
                          "scheduled_day": action["day"], "scheduled_minute": action["minute"],
                          "adapter_call_ms": call_ms, "result": _safe_result(result)}))
    return state, completed, supported


def _refresh_energy_boundary(adapter: Any, handle: Any, state: dict[str, Any], now_ms: int,
                             events: list[dict[str, Any]], energy_tracker: _EnergyOpportunityTracker) -> dict[str, Any]:
    before = state
    result, supported = _call_action(adapter, handle, "REFRESH_ENERGY", {}, now_ms)
    state = _export(adapter, handle)
    if supported:
        events.extend(_state_diff_events(before, state, now_ms, "REFRESH_ENERGY"))
        events.append(_event(now_ms, "CLOCK_REFRESH", "economy", "energy", 0,
                             str(result.get("code", result.get("status", "OK"))),
                             "runtime_adapter:call_action", _safe_result(result)))
    energy_tracker.sync(state, now_ms)
    return state


def _sync_run_energy(before: dict[str, Any], after: dict[str, Any], tracker: _EnergyOpportunityTracker,
                     start_ms: int, end_ms: int, energy_cost: int,
                     events: list[dict[str, Any]], day_stats: dict[str, Any]) -> None:
    before_energy = _energy_view(before) or {}
    after_energy = _energy_view(after) or {}
    before_current = before_energy.get("current")
    after_current = after_energy.get("current")
    if (isinstance(before_current, (int, float)) and isinstance(after_current, (int, float))
            and after_current <= before_current):
        tracker.sync(after, start_ms)
    else:
        day_stats["energy_cap_loss"] += tracker.spend(energy_cost, start_ms, events)
    day_stats["energy_cap_loss"] += tracker.advance(end_ms, events)
    tracker.sync(after, end_ms)


def _simulate_account(snapshot: Any, adapter: Any, scenario: dict[str, Any], profile: dict[str, Any],
                      profile_index: int, replica: int, coverage: list[_Coverage],
                      warnings: list[str], *, event_sink_factory: Any = None,
                      simulation_work_budget: int | None = None) -> dict[str, Any]:
    warning_start = len(warnings)
    control = AccountExecutionControl(fail_on_unsupported=scenario.get("fail_on_unsupported", False))
    if simulation_work_budget is not None:
        if type(simulation_work_budget) is not int or simulation_work_budget < 1:
            raise SimulationInputError("simulation_work_budget must be a positive integer")
        control.max_work_units = simulation_work_budget
    adapter = GuardedAdapter(adapter, control)
    seed = _profile_seed(int(scenario.get("seed", 0)), profile_index, replica,
                         scenario.get("paired_initial_conditions", True) is not False)
    try:
        handle = adapter.create_account(seed, copy.deepcopy(profile))
        context_method = getattr(adapter, "set_analysis_context", None)
        if callable(context_method):
            context_method(handle, root_seed=int(scenario.get("seed", 0)), replica=replica)
    except Exception as exc:
        control.stop("ERROR_HOST_BOUNDARY", "INITIALIZATION_" + type(exc).__name__.upper(), 0, host_unknown=True)
        target_ids = [str(t["id"]) for t in scenario.get("targets", []) if t.get("id")]
        return {"status": "INCOMPLETE", "profile_id": str(profile["id"]), "seed": seed, "replica": replica,
                "execution_control": control.describe(), "final_state_status": "UNKNOWN_INITIALIZATION_BOUNDARY",
                "events": [_event(0, "EXECUTION_STOP", "account", "", 0, control.reason, "runtime_adapter:create_account",
                                  {"statePreserved": False})], "daily": [], "metrics": {}, "final_state": {},
                "milestones": {key: None for key in target_ids}, "milestone_status": {key: "UNKNOWN" for key in target_ids},
                "coverage": [_Coverage("bootstrap", "ERROR", "runtime_adapter:create_account", control.reason).as_dict()],
                "warnings": ["Account initialization failed; no player outcome is estimated"]}
    state = _export(adapter, handle)
    setup_before_state = copy.deepcopy(state)
    from .resource_ledger import balance_snapshot
    opening_balances = balance_snapshot(setup_before_state)
    setup_result: dict[str, Any] | None = None
    events: Any = (event_sink_factory(control) if event_sink_factory is not None else
                   BoundedEvents(control, int(scenario.get("max_events_per_account", 100000))))
    captured = state.get("initialProfileEvidence")
    if (isinstance(captured, dict) and type(captured.get("balance_before")) is int
            and type(captured.get("balance_after")) is int):
        opening_balances["resources.wallet.dimension_crystal"] = captured["balance_before"]
        amount = captured.get("balance_after", captured["balance_before"]) - captured["balance_before"]
        if amount:
            events.append(_event(0, "STATE_DELTA", "economy", "resources.wallet.dimension_crystal", amount,
                                 "INITIAL_PROFILE", "runtime_adapter:initialProfileEvidence",
                                 {"before": captured["balance_before"], "after": captured.get("balance_after"),
                                  "scenario_initial_crystals": captured.get("scenario_initial_crystals"),
                                  "monthly_day0": captured.get("initial_monthly_daily_crystals"),
                                  "evidence": captured.get("evidence")}))
    account_coverage = [copy.deepcopy(entry) for entry in coverage]
    if int(profile.get("initial_crystals", 0) or 0) > 0 or profile.get("monthly_pass") is True:
        before = state
        setup_result, setup_supported = _call_action(adapter, handle, "INITIAL_PROFILE", {}, 0)
        state = _export(adapter, handle)
        events.extend(_state_diff_events(before, state, 0, "INITIAL_PROFILE"))
        events.append(_event(0, "ACTION", "account", str(profile.get("id", "")),
                             1 if _configured_action_completed("INITIAL_PROFILE", setup_result) else 0,
                             str(setup_result.get("code", setup_result.get("status", "UNKNOWN"))),
                             "runtime_adapter:call_action" if setup_supported else "runtime_adapter:unsupported",
                             {"action": "INITIAL_PROFILE", "result": _safe_result(setup_result),
                              "scenario_endowment": True}))
        if not setup_supported or not _configured_action_completed("INITIAL_PROFILE", setup_result):
            warnings.append("Initial profile endowment/entitlement could not be applied by the runtime adapter")
    account_coverage.extend(_profile_setup_evidence(
        snapshot, setup_before_state, state, profile, setup_result, events, warnings))
    # A profile whose requested starting conditions could not be verified is not
    # a valid member of a baseline/candidate cohort. Do not simulate it as free.
    initial_state = copy.deepcopy(state)
    if any(entry.domain in {"initial_crystals", "monthly_pass"}
           and entry.status in {"UNKNOWN", "NOT_APPLIED"} for entry in account_coverage):
        control.stop("INCOMPLETE", "INITIAL_PROFILE_UNVERIFIED", 0,
                     evidence={"domains": [entry.domain for entry in account_coverage
                                           if entry.status in {"UNKNOWN", "NOT_APPLIED"}]})
    targets = [target for target in scenario.get("targets", []) if isinstance(target, dict)]
    milestones: dict[str, int | None] = {str(target.get("id")): None for target in targets if target.get("id")}
    metrics: dict[str, Any] = {"completed_runs": 0, "run_attempts": 0, "dungeon_clears": {},
                               "league_match_attempts": 0, "league_matches_completed": 0,
                               "league_planned_unknown": 0,
                               "boss_clears": {}, "stable_completed_runs": 0,
                               "max_stable_completed_runs": 0, "run_history": []}
    _mark_milestones(snapshot, state, targets, milestones, metrics, 0)
    def observe_maintenance(observed_state, at_ms):
        _mark_milestones(snapshot, observed_state, targets, milestones, metrics, at_ms)

    timing = scenario["timing"]
    assumed_run_ms = max(1, int(float(timing["assumed_run_minutes"]) * MINUTE_MS))
    active_fraction = float(timing.get("active_fraction", 1.0))
    maintenance_ms = max(0, int(float(timing.get("maintenance_minutes", 0) or 0) * MINUTE_MS))
    league_run_ms = max(1, int(float(timing.get("league_run_minutes", timing["assumed_run_minutes"])) * MINUTE_MS))
    horizon_days = int(scenario["horizon_days"])
    ordinary_windows = profile.get("login_windows", [])
    scheduled = _scheduled_actions(profile, horizon_days)
    scheduled_done: set[tuple[int, int]] = set()
    scheduled_kinds = {str(action.get("kind", "")).upper() for action in scheduled}
    maintenance_cfg = profile.get("maintenance") if isinstance(profile.get("maintenance"), dict) else {}
    has_investment_policy = bool(profile.get("engraving_targets")) and (
        maintenance_cfg.get("auto_engrave") is True or maintenance_cfg.get("auto_inherit") is True)
    if profile.get("purchase_policy"):
        account_coverage.append(_Coverage("purchase_policy", "AVAILABLE", "profile.purchase_policy.reserve_crystals",
                                          "Shared reserve applies to automatic energy, ticket and engraving spending"))
    if maintenance_cfg.get("auto_engrave") is True and not has_investment_policy and not (scheduled_kinds & {
            "PREPARE_CHAOS_ENGRAVING", "RESOLVE_CHAOS_ENGRAVING", "TARGETED_ENGRAVING", "REFINE_ENGRAVING"}):
        warnings.append("auto_engrave has no automatic chooser; no engraving resources are spent without scheduled actions")
        account_coverage.append(_Coverage("auto_engrave", "UNMODELED_POLICY", "profile.maintenance",
                                          "Explicit engraving actions are required"))
    if maintenance_cfg.get("auto_inherit") is True and not has_investment_policy and "INHERIT_ENGRAVING" not in scheduled_kinds:
        warnings.append("auto_inherit has no automatic chooser; inheritance remains unmodeled without a scheduled action")
        account_coverage.append(_Coverage("auto_inherit", "UNMODELED_POLICY", "profile.maintenance",
                                          "Explicit inheritance actions are required"))
    if has_investment_policy:
        account_coverage.append(_Coverage("investment_policy", "AVAILABLE", "investment_policy.plan_investment",
            "Explicit preferred option/tier, finite currency and protected-refine/inheritance fees; actual actions decide success"))
    for option in ("monthly_world_coin_budget", "initial_world_coin_budget", "initial_state"):
        if profile.get(option):
            warnings.append(f"Profile option {option} is not connected; use finite initial_crystals and explicit supported actions")
            account_coverage.append(_Coverage(option, "UNSUPPORTED", "scenario.profile", "Configured option was not silently applied"))
    run_policy, run_policy_reason = _run_policy(snapshot, profile)
    if run_policy is None:
        warnings.append(f"Profile {profile.get('id')} has invalid AutoDirective policy; expeditions are not dispatched")
        account_coverage.append(_Coverage("run_policy", "ERROR", "AutoDirectiveData", run_policy_reason))
    else:
        account_coverage.append(_Coverage("run_policy", "SUPPORTED", "AutoDirectiveData", run_policy))
    league_per_day = int(profile.get("league_matches_per_day", 0) or 0)
    league_method = getattr(adapter, "execute_league_match", None)
    if league_per_day > 0:
        league_status = "AVAILABLE" if callable(league_method) else "UNSUPPORTED"
        account_coverage.append(_Coverage("league", league_status, "RuntimeAdapter.execute_league_match",
                                          f"requested_matches_per_day={league_per_day}"))
        if not callable(league_method):
            warnings.append("League matches requested but RuntimeAdapter.execute_league_match is unavailable; league outcomes remain UNKNOWN")
    else:
        account_coverage.append(_Coverage("league", "NOT_REQUESTED", "scenario.profile", "league_matches_per_day=0"))
    daily: list[dict[str, Any]] = []
    energy_tracker = _EnergyOpportunityTracker(snapshot, state, 0)
    clock_floor_ms = 0
    pending_activity: dict[str, Any] | None = None
    expedition_energy_cost = _catalog_int(snapshot, "PlayerResourceRuleData", "ruleId",
                                           "ENERGY_COST_PER_EXPEDITION", "numberValue") or 0

    for day in range(horizon_days):
        if control.halted:
            break
        calendar_start = scenario.get("start_utc_ms")
        weekend = False
        if isinstance(calendar_start, int):
            calendar_date = datetime.fromtimestamp(calendar_start / 1000, timezone.utc) + timedelta(
                days=day, minutes=int(scenario.get("calendar_timezone_offset_minutes", 540)))
            weekend = calendar_date.weekday() >= 5
        windows = sorted(profile.get("weekend_login_windows", ordinary_windows) if weekend else ordinary_windows,
                         key=lambda row: int(row.get("start_minute", 0)))
        auto_action_budget = {"remaining": 128}
        day_start_ms = day * DAY_MS
        observed_start_ms = max(day_start_ms, clock_floor_ms)
        day_stats = {"day": day, "login_windows": 0, "run_attempts": 0, "completed_runs": 0,
                     "league_match_attempts": 0, "league_matches_completed": 0,
                     "league_planned_unknown": 0,
                     "online_window_ms": 0, "simulated_run_time_ms": 0, "assumed_active_ms": 0,
                     "runtime_elapsed_ms": 0, "energy_cap_loss": 0,
                     "start_snapshot": _daily_state_snapshot(state, observed_start_ms)}
        energy_exchanges_remaining = int(profile.get("energy_exchanges_per_day", 0) or 0)
        league_matches_remaining = league_per_day
        league_recharges_remaining = int(profile.get("league_recharges_per_day", 0) or 0)
        if day in set(profile.get("absent_days", [])):
            for action in scheduled:
                key = (action["source_index"], action["time_ms"])
                if action["day"] == day and key not in scheduled_done:
                    scheduled_done.add(key)
                    events.append(_event(action["time_ms"], "DELAY", "account", action["kind"], 0,
                                         "SCHEDULED_ACTION_ABSENT_DAY", "scenario.scheduled_actions",
                                         {"day": day, "minute": action["minute"]}))
            day_end_ms = (day + 1) * DAY_MS
            refresh_ms = max(day_end_ms, clock_floor_ms)
            day_stats["energy_cap_loss"] += energy_tracker.advance(refresh_ms, events)
            state = _refresh_energy_boundary(adapter, handle, state, refresh_ms, events, energy_tracker)
            clock_floor_ms = refresh_ms
            day_stats["boundary_delay_ms"] = refresh_ms - day_end_ms
            day_stats["end_snapshot"] = _daily_state_snapshot(state, refresh_ms)
            _mark_milestones(snapshot, state, targets, milestones, metrics, refresh_ms)
            daily.append(day_stats)
            continue
        for window_index, window in enumerate(windows):
            if control.halted:
                break
            start_ms = day * DAY_MS + int(window["start_minute"]) * MINUTE_MS
            duration_ms = int(window["duration_minutes"]) * MINUTE_MS
            end_ms = start_ms + duration_ms
            day_stats["login_windows"] += 1
            day_stats["online_window_ms"] += duration_ms

            effective_start_ms = max(start_ms, clock_floor_ms)
            if effective_start_ms >= end_ms:
                events.append(_event(end_ms, "DELAY", "account", str(profile.get("id", "")), 0,
                                     "LOGIN_WINDOW_OVERRUN", "virtual_clock",
                                     {"planned_start_ms": start_ms, "available_until_ms": end_ms,
                                      "clock_floor_ms": clock_floor_ms}))
                continue

            day_stats["energy_cap_loss"] += energy_tracker.advance(effective_start_ms, events)

            before = state
            login_result, login_supported = _call_action(
                adapter, handle, "LOGIN", {"day": day, "window_index": window_index}, effective_start_ms)
            state = _export(adapter, handle)
            events.extend(_state_diff_events(before, state, effective_start_ms, "LOGIN"))
            energy_tracker.sync(state, effective_start_ms)
            events.append(_event(effective_start_ms, "LOGIN", "account", str(profile.get("id", "")), 1,
                                 str(login_result.get("code", "OK")),
                                 "runtime_adapter:call_action" if login_supported else "runtime_adapter:unsupported",
                                 {**_safe_result(login_result), "planned_start_ms": start_ms}))
            if not login_supported and profile.get("monthly_pass") is True:
                warnings.append("Monthly-pass login grant could not be verified because LOGIN action is unsupported")
            cursor_ms = effective_start_ms
            window_scheduled = [action for action in scheduled
                                if start_ms <= action["time_ms"] < end_ms
                                and (action["source_index"], action["time_ms"]) not in scheduled_done]
            while (window_scheduled and window_scheduled[0]["time_ms"] <= cursor_ms
                   and cursor_ms < end_ms and cursor_ms + maintenance_ms <= end_ms and not control.halted
                   and pending_activity is None):
                action = window_scheduled.pop(0)
                key = (action["source_index"], action["time_ms"])
                state, completed_action, _ = _execute_scheduled_action(
                    adapter, handle, state, action, cursor_ms, cursor_ms, events, energy_tracker)
                scheduled_done.add(key)
                if completed_action:
                    cursor_ms += maintenance_ms
                    day_stats["assumed_active_ms"] += maintenance_ms
            maintenance_count = 0
            if pending_activity is None:
                state, maintenance_count = _run_maintenance(adapter, handle, snapshot, state, profile, cursor_ms,
                                                            events, energy_tracker, auto_action_budget,
                                                            until_ms=end_ms, maintenance_ms=maintenance_ms,
                                                            observation_callback=observe_maintenance)
            if maintenance_count:
                cursor_ms += maintenance_count * maintenance_ms
                day_stats["assumed_active_ms"] += maintenance_count * maintenance_ms

            # Exchanges are explicit scenario transactions, not verified product
            # features. The adapter alone mutates the finite wallet and energy.
            while (energy_exchanges_remaining > 0 and cursor_ms < end_ms
                   and cursor_ms + maintenance_ms <= end_ms and not control.halted and pending_activity is None):
                before = state
                exchange_cfg = scenario.get("energy_exchange", {})
                exchange_cfg = exchange_cfg if isinstance(exchange_cfg, dict) else {}
                exchange_mode = str(exchange_cfg.get("mode", "PRODUCT_VALIDATED")).upper()
                reserve = int((profile.get("purchase_policy") or {}).get("reserve_crystals", 0))
                crystal_balance = resource_amount(state, "dimension_crystal")
                exchange_cost = exchange_cfg.get("crystal_cost")
                if (reserve > 0 and isinstance(crystal_balance, int) and isinstance(exchange_cost, int)
                        and crystal_balance - exchange_cost < reserve):
                    events.append(_event(cursor_ms, "DELAY", "economy", "dimension_crystal", 0,
                                         "ENERGY_EXCHANGE_CRYSTAL_RESERVE", "profile.purchase_policy",
                                         {"owned": crystal_balance, "reserve": reserve, "cost": exchange_cost}))
                    break
                action_kind = "ENERGY_EXCHANGE"
                params = {"exchange_units": 1}
                result, supported = _call_action(adapter, handle, action_kind, params, cursor_ms)
                state = _export(adapter, handle)
                events.extend(_state_diff_events(before, state, cursor_ms, action_kind))
                energy_tracker.sync(state, cursor_ms)
                events.append(_event(cursor_ms, "ACTION", "economy", "energy",
                                     1 if _configured_action_completed(action_kind, result) else 0,
                                     str(result.get("code", result.get("status", "UNKNOWN"))),
                                     "runtime_adapter:call_action" if supported else "runtime_adapter:unsupported",
                                     {"action": action_kind, "intent": "scenario.energy_exchanges_per_day", "mode": exchange_mode,
                                      "product_rule": False,
                                      "scenario_evidence": str(exchange_cfg.get("evidence", "")),
                                      "result": _safe_result(result)}))
                if not supported:
                    warnings.append("Energy exchange intent is unsupported by the runtime adapter")
                    break
                energy_exchanges_remaining -= 1
                if _configured_action_completed(action_kind, result):
                    cursor_ms += maintenance_ms
                    day_stats["assumed_active_ms"] += maintenance_ms
                else:
                    break

            while cursor_ms < end_ms and not control.halted:
                next_scheduled = window_scheduled[0] if window_scheduled else None
                is_league_activity = (pending_activity["kind"] == "LEAGUE" if pending_activity is not None
                                      else league_matches_remaining > 0)
                planned_activity_ms = (int(pending_activity["remaining_user_ms"]) if pending_activity is not None
                                       else league_run_ms if is_league_activity else assumed_run_ms)
                if (pending_activity is None and next_scheduled is not None
                        and next_scheduled["time_ms"] < cursor_ms + planned_activity_ms):
                    event_ms = max(cursor_ms, next_scheduled["time_ms"])
                    if event_ms + maintenance_ms > end_ms:
                        break
                    action = window_scheduled.pop(0)
                    key = (action["source_index"], action["time_ms"])
                    state, completed_action, _ = _execute_scheduled_action(
                        adapter, handle, state, action, event_ms, event_ms, events, energy_tracker)
                    scheduled_done.add(key)
                    cursor_ms = event_ms + (maintenance_ms if completed_action else 0)
                    if completed_action:
                        day_stats["assumed_active_ms"] += maintenance_ms
                    continue
                if pending_activity is None and cursor_ms + planned_activity_ms > end_ms:
                    break
                if run_policy is None:
                    if next_scheduled is not None:
                        cursor_ms = max(cursor_ms, next_scheduled["time_ms"])
                        continue
                    break

                if is_league_activity:
                    resumed = pending_activity is not None
                    if not resumed:
                        league_matches_remaining -= 1
                        metrics["league_match_attempts"] += 1
                        day_stats["league_match_attempts"] += 1
                    if not callable(league_method):
                        unknown_end = cursor_ms + league_run_ms
                        metrics["league_planned_unknown"] += 1
                        day_stats["league_planned_unknown"] += 1
                        events.append(_event(
                            unknown_end, "LEAGUE_MATCH", "league", "", 0,
                            "LEAGUE_RUNTIME_UNAVAILABLE", "scenario+runtime_adapter:unavailable",
                            {"started_at_ms": cursor_ms, "user_time_ms": league_run_ms,
                             "user_time_source": "scenario.timing.league_run_minutes",
                             "status": "UNKNOWN"}))
                        day_stats["assumed_active_ms"] += int(league_run_ms * active_fraction)
                        cursor_ms = unknown_end
                        continue

                    before = state
                    result = _execute_online(adapter, "execute_league_match", (handle, run_policy, int(cursor_ms)), end_ms)
                    result_dict = result if isinstance(result, dict) else {"ok": bool(result)}
                    state = _export(adapter, handle)
                    supported = _result_supported(result_dict)
                    completed = supported and _execution_completed(result_dict,
                        allow_model=(scenario.get("runtime") or {}).get("mode", "EXACT") != "EXACT")
                    actual_elapsed = result_dict.get("elapsed_ms")
                    if isinstance(actual_elapsed, (int, float)) and actual_elapsed >= 0:
                        day_stats["runtime_elapsed_ms"] += int(actual_elapsed)
                    source_timing = result_dict.get("timing") if isinstance(result_dict.get("timing"), dict) else {}
                    paused = result_dict.get("status") == "PAUSED_ONLINE_WINDOW"
                    source_completed_ms = source_timing.get("completedAtMs", source_timing.get("pausedAtMs"))
                    if not isinstance(source_completed_ms, (int, float)):
                        source_completed_ms = cursor_ms
                    declared_end_ms = cursor_ms + planned_activity_ms
                    event_ms = end_ms if paused else max(declared_end_ms, int(source_completed_ms)) if completed else cursor_ms
                    account_clock_advance_ms = max(0, event_ms - cursor_ms) if completed or paused else 0
                    declared_user_ms = (max(0, end_ms - cursor_ms) if paused
                                        else planned_activity_ms if completed else 0)
                    if completed and resumed and declared_user_ms == 0:
                        declared_user_ms = min(account_clock_advance_ms, max(0, end_ms - cursor_ms))
                    engine_overrun_ms = (max(0, int(source_completed_ms) - (cursor_ms + declared_user_ms))
                                         if completed else 0)
                    if completed or paused:
                        _sync_run_energy(before, state, energy_tracker, cursor_ms, event_ms,
                                         0 if resumed else expedition_energy_cost, events, day_stats)
                        day_stats["simulated_run_time_ms"] += declared_user_ms
                        day_stats["assumed_active_ms"] += int(declared_user_ms * active_fraction)
                    if completed:
                        metrics["league_matches_completed"] += 1
                        day_stats["league_matches_completed"] += 1
                        pending_activity = None
                    elif not paused:
                        energy_tracker.sync(state, cursor_ms)
                    events.extend(_state_diff_events(before, state, event_ms, "LEAGUE_MATCH"))
                    terminal = result_dict.get("terminal") if isinstance(result_dict.get("terminal"), dict) else {}
                    before_energy = _energy_view(before)
                    after_energy = _energy_view(state)
                    progression_evidence = (terminal.get("expeditionProgression")
                                            if isinstance(terminal.get("expeditionProgression"), dict) else {})
                    growth_before = [{
                        "character_id": str(row.get("characterId", "")),
                        "level": row.get("level"), "promotion": row.get("promotion", row.get("rank")),
                        "exp": row.get("exp"), "overflow_exp": row.get("overflowExp"),
                        "pending_level_ups": int((row.get("pendingLevelUps") or {}).get("count", 0) or 0)
                            if isinstance(row.get("pendingLevelUps"), dict) else 0,
                    } for row in sorted(_all_characters(before), key=lambda item: str(item.get("characterId", "")))]
                    growth_after = [{
                        "character_id": str(row.get("characterId", "")),
                        "level": row.get("level"), "promotion": row.get("promotion", row.get("rank")),
                        "exp": row.get("exp"), "overflow_exp": row.get("overflowExp"),
                        "pending_level_ups": int((row.get("pendingLevelUps") or {}).get("count", 0) or 0)
                            if isinstance(row.get("pendingLevelUps"), dict) else 0,
                    } for row in sorted(_all_characters(state), key=lambda item: str(item.get("characterId", "")))]
                    events.append(_event(
                        event_ms, "LEAGUE_MATCH", "league", "", 1 if completed else 0,
                        str(result_dict.get("code", result_dict.get("status", "UNKNOWN"))),
                        str(result_dict.get("source", "runtime_adapter:execute_league_match")),
                         {"result": _safe_result(result_dict), "started_at_ms": cursor_ms,
                          "user_time_ms": declared_user_ms, "account_clock_advance_ms": account_clock_advance_ms,
                          "engine_overrun_ms": engine_overrun_ms,
                          "time_model_status": "ENGINE_OVERRAN_DECLARED_USER_DURATION" if engine_overrun_ms > 0 else "DECLARED_USER_DURATION_WITHIN_ENGINE_CLOCK",
                          "resumed": resumed, "paused": paused,
                         "user_time_source": "scenario.timing.league_run_minutes",
                          "runtime_elapsed_ms": actual_elapsed if isinstance(actual_elapsed, (int, float)) else None,
                          "source_completed_at_ms": int(source_completed_ms),
                          "source_timing": source_timing, "terminal": result_dict.get("terminal"),
                          "energy_evidence": {
                              "configured_entry_cost": expedition_energy_cost,
                              "before": before_energy.get("current"), "after": after_energy.get("current"),
                              "observed_net_delta": ((after_energy.get("current") or 0) - (before_energy.get("current") or 0))
                                  if isinstance(before_energy.get("current"), (int, float))
                                  and isinstance(after_energy.get("current"), (int, float)) else None,
                              "level_energy_granted": progression_evidence.get("energyGranted", 0),
                          },
                          "growth_evidence": {
                              "exp_per_character": terminal.get("expPerCharacter"),
                              "expedition_progression_receipt": copy.deepcopy(progression_evidence),
                              "expedition_level_before": _expedition_level(before),
                              "expedition_level_after": _expedition_level(state),
                              "characters_before": growth_before, "characters_after": growth_after,
                          },
                          "host_timing_ms": result_dict.get("hostTimingMs"),
                          "source_assertions": result_dict.get("sourceAssertions")}))
                    _mark_milestones(snapshot, state, targets, milestones, metrics, event_ms)
                    if paused:
                        pending_activity = {"kind": "LEAGUE", "remaining_user_ms": max(0, planned_activity_ms - declared_user_ms)}
                        cursor_ms = end_ms
                        break
                    if completed:
                        state, maintenance_count = _run_maintenance(
                            adapter, handle, snapshot, state, profile, event_ms, events, energy_tracker,
                            auto_action_budget, until_ms=end_ms, maintenance_ms=maintenance_ms,
                            observation_callback=observe_maintenance)
                        cursor_ms = event_ms + maintenance_count * maintenance_ms
                        day_stats["assumed_active_ms"] += maintenance_count * maintenance_ms
                        _mark_milestones(snapshot, state, targets, milestones, metrics, cursor_ms)
                    elif result_dict.get("code") == "LEAGUE_TICKET_EMPTY" and league_recharges_remaining > 0:
                        recharge_cost = _catalog_int(snapshot, "LeagueRuleData", "ruleKey", "TICKET_RECHARGE_COST", "value")
                        reserve = int((profile.get("purchase_policy") or {}).get("reserve_crystals", 0))
                        balance = resource_amount(state, "dimension_crystal")
                        if (recharge_cost is not None and balance is not None and balance - recharge_cost >= reserve
                                and cursor_ms + maintenance_ms <= end_ms):
                            before_recharge = state
                            recharge, recharge_supported = _call_action(adapter, handle, "RECHARGE_LEAGUE_TICKET", {}, cursor_ms)
                            state = _export(adapter, handle)
                            events.extend(_state_diff_events(before_recharge, state, cursor_ms, "RECHARGE_LEAGUE_TICKET"))
                            events.append(_event(cursor_ms, "ACTION", "league", "ticket", 0,
                                str(recharge.get("code", "UNKNOWN")), "runtime_adapter:RECHARGE_LEAGUE_TICKET",
                                {"action": "RECHARGE_LEAGUE_TICKET", "result": _safe_result(recharge),
                                 "configured_daily_purchase_limit": profile.get("league_recharges_per_day"),
                                 "source_cost": recharge_cost, "crystal_reserve": reserve}))
                            league_recharges_remaining -= 1
                            cursor_ms += maintenance_ms
                            day_stats["assumed_active_ms"] += maintenance_ms
                            if recharge_supported and _result_completed(recharge):
                                league_matches_remaining += 1
                        else:
                            events.append(_event(cursor_ms, "DELAY", "league", "dimension_crystal", 0,
                                "LEAGUE_RECHARGE_RESERVE_OR_TIME", "profile+LeagueRuleData", {}))
                            league_recharges_remaining = 0
                    elif not supported:
                        metrics["league_planned_unknown"] += 1
                        day_stats["league_planned_unknown"] += 1
                        league_matches_remaining = 0
                    continue

                resumed = pending_activity is not None
                blockers = [] if resumed else _observed_dispatch_blockers(state, expedition_energy_cost)
                if blockers:
                    _append_delay_events(events, blockers, cursor_ms)
                    state, wake_ms = _wait_for_progress(adapter, handle, snapshot, state, cursor_ms, end_ms,
                                                       events, energy_tracker)
                    if wake_ms is None:
                        break
                    state, count = _run_maintenance(adapter, handle, snapshot, state, profile, wake_ms, events,
                        energy_tracker, auto_action_budget, until_ms=end_ms, maintenance_ms=maintenance_ms,
                        observation_callback=observe_maintenance)
                    cursor_ms = wake_ms + count * maintenance_ms
                    day_stats["assumed_active_ms"] += count * maintenance_ms
                    continue
                selection = ({"dungeon_id": pending_activity["dungeon_id"], "reason": "RESUME_SAME_AUTHORED_JOB",
                              "evidence": "PREVIOUS_PAUSED_EXPEDITION", "details": {}}
                             if resumed else choose_dungeon(snapshot, state, profile, metrics["run_history"]))
                dungeon_id = str(selection["dungeon_id"])
                events.append(_event(cursor_ms, "DUNGEON_SELECTION", "exploration", dungeon_id, 0,
                                     selection["reason"], "dungeon_policy:actual_catalog_and_observed_history",
                                     {"evidence": selection["evidence"], "details": selection["details"]}))
                policy = run_policy
                if not dungeon_id:
                    warnings.append(f"Profile {profile.get('id')} has no target_dungeon_id")
                    break
                if policy is None:
                    break
                before = state
                result = _execute_online(adapter, "execute_expedition", (handle, dungeon_id, policy, int(cursor_ms)), end_ms)
                result_dict = result if isinstance(result, dict) else {"ok": bool(result)}
                state = _export(adapter, handle)
                if not resumed:
                    metrics["run_attempts"] += 1
                    day_stats["run_attempts"] += 1
                actual_elapsed = result_dict.get("elapsed_ms")
                if isinstance(actual_elapsed, (int, float)) and actual_elapsed >= 0:
                    day_stats["runtime_elapsed_ms"] += int(actual_elapsed)
                completed = _execution_completed(result_dict,
                    allow_model=(scenario.get("runtime") or {}).get("mode", "EXACT") != "EXACT")
                cleared = _explicit_dungeon_clear(result_dict) if completed else None
                boss_cleared = _explicit_boss_clear(result_dict) if completed else None
                source_timing = result_dict.get("timing") if isinstance(result_dict.get("timing"), dict) else {}
                paused = result_dict.get("status") == "PAUSED_ONLINE_WINDOW"
                source_completed_ms = source_timing.get("completedAtMs", source_timing.get("pausedAtMs"))
                if not isinstance(source_completed_ms, (int, float)):
                    source_completed_ms = cursor_ms
                declared_end_ms = cursor_ms + planned_activity_ms
                event_ms = end_ms if paused else max(declared_end_ms, int(source_completed_ms)) if completed else cursor_ms
                account_clock_advance_ms = max(0, event_ms - cursor_ms) if completed or paused else 0
                declared_user_ms = (max(0, end_ms - cursor_ms) if paused
                                    else planned_activity_ms if completed else 0)
                if completed and resumed and declared_user_ms == 0:
                    declared_user_ms = min(account_clock_advance_ms, max(0, end_ms - cursor_ms))
                engine_overrun_ms = (max(0, int(source_completed_ms) - (cursor_ms + declared_user_ms))
                                     if completed else 0)
                if completed or paused:
                    _sync_run_energy(before, state, energy_tracker, cursor_ms, event_ms,
                                     0 if resumed else expedition_energy_cost, events, day_stats)
                    day_stats["simulated_run_time_ms"] += declared_user_ms
                    day_stats["assumed_active_ms"] += int(declared_user_ms * active_fraction)
                else:
                    energy_tracker.sync(state, cursor_ms)
                events.extend(_state_diff_events(before, state, event_ms, "EXPEDITION"))
                if completed:
                    pending_activity = None
                    metrics["completed_runs"] += 1
                    day_stats["completed_runs"] += 1
                    metrics["stable_completed_runs"] = metrics["stable_completed_runs"] + 1 if cleared else 0
                    metrics["max_stable_completed_runs"] = max(metrics["max_stable_completed_runs"],
                                                                metrics["stable_completed_runs"])
                    metrics["run_history"].append({"dungeon_id": dungeon_id, "time_ms": event_ms,
                        "cleared": cleared,
                        "boss_cleared": boss_cleared})
                else:
                    metrics["stable_completed_runs"] = 0
                if cleared:
                    metrics["dungeon_clears"][dungeon_id] = metrics["dungeon_clears"].get(dungeon_id, 0) + 1
                if boss_cleared:
                    metrics["boss_clears"][dungeon_id] = metrics["boss_clears"].get(dungeon_id, 0) + 1
                source = str(result_dict.get("source", "runtime_adapter:execute_expedition"))
                terminal = result_dict.get("terminal") if isinstance(result_dict.get("terminal"), dict) else {}
                before_energy = _energy_view(before)
                after_energy = _energy_view(state)
                progression_evidence = (terminal.get("expeditionProgression")
                                        if isinstance(terminal.get("expeditionProgression"), dict) else {})
                growth_before = [{
                    "character_id": str(row.get("characterId", "")),
                    "level": row.get("level"),
                    "promotion": row.get("promotion", row.get("rank")),
                    "exp": row.get("exp"),
                    "overflow_exp": row.get("overflowExp"),
                    "pending_level_ups": int((row.get("pendingLevelUps") or {}).get("count", 0) or 0)
                        if isinstance(row.get("pendingLevelUps"), dict) else 0,
                } for row in sorted(_all_characters(before), key=lambda item: str(item.get("characterId", "")))]
                growth_after = [{
                    "character_id": str(row.get("characterId", "")),
                    "level": row.get("level"),
                    "promotion": row.get("promotion", row.get("rank")),
                    "exp": row.get("exp"),
                    "overflow_exp": row.get("overflowExp"),
                    "pending_level_ups": int((row.get("pendingLevelUps") or {}).get("count", 0) or 0)
                        if isinstance(row.get("pendingLevelUps"), dict) else 0,
                } for row in sorted(_all_characters(state), key=lambda item: str(item.get("characterId", "")))]
                events.append(_event(event_ms, "EXPEDITION", "exploration", dungeon_id,
                                     1 if completed else 0, str(result_dict.get("code", result_dict.get("status", "UNKNOWN"))), source,
                                     {"result": _safe_result(result_dict), "started_at_ms": cursor_ms,
                                      "user_time_ms": declared_user_ms, "account_clock_advance_ms": account_clock_advance_ms,
                                      "engine_overrun_ms": engine_overrun_ms,
                                      "time_model_status": "ENGINE_OVERRAN_DECLARED_USER_DURATION" if engine_overrun_ms > 0 else "DECLARED_USER_DURATION_WITHIN_ENGINE_CLOCK",
                                      "resumed": resumed, "paused": paused,
                                      "user_time_source": "scenario.timing.assumed_run_minutes",
                                      "runtime_elapsed_ms": actual_elapsed if isinstance(actual_elapsed, (int, float)) else None,
                                      "source_completed_at_ms": int(source_completed_ms),
                                      "explicit_dungeon_clear": cleared, "explicit_boss_clear": boss_cleared,
                                      "source_timing": source_timing, "terminal": result_dict.get("terminal"),
                                      "energy_evidence": {
                                          "configured_entry_cost": expedition_energy_cost,
                                          "before": before_energy.get("current"),
                                          "after": after_energy.get("current"),
                                          "observed_net_delta": ((after_energy.get("current") or 0) - (before_energy.get("current") or 0))
                                              if isinstance(before_energy.get("current"), (int, float))
                                              and isinstance(after_energy.get("current"), (int, float)) else None,
                                          "level_energy_granted": progression_evidence.get("energyGranted", 0),
                                      },
                                      "growth_evidence": {
                                          "exp_per_character": terminal.get("expPerCharacter"),
                                          "expedition_progression_receipt": copy.deepcopy(progression_evidence),
                                          "expedition_level_before": _expedition_level(before),
                                          "expedition_level_after": _expedition_level(state),
                                          "characters_before": growth_before,
                                          "characters_after": growth_after,
                                      },
                                      "host_timing_ms": result_dict.get("hostTimingMs"),
                                      "source_assertions": result_dict.get("sourceAssertions")}))
                _mark_milestones(snapshot, state, targets, milestones, metrics, event_ms)
                if paused:
                    pending_activity = {"kind": "EXPEDITION", "dungeon_id": dungeon_id, "policy": policy,
                                        "remaining_user_ms": max(0, planned_activity_ms - declared_user_ms)}
                    cursor_ms = end_ms
                    break
                if completed:
                    state, maintenance_count = _run_maintenance(adapter, handle, snapshot, state, profile, event_ms,
                                                                events, energy_tracker, auto_action_budget,
                                                                until_ms=end_ms, maintenance_ms=maintenance_ms,
                                                                observation_callback=observe_maintenance)
                    cursor_ms = event_ms + maintenance_count * maintenance_ms
                    day_stats["assumed_active_ms"] += maintenance_count * maintenance_ms
                    _mark_milestones(snapshot, state, targets, milestones, metrics, cursor_ms)
                if not _result_supported(result_dict) or control.halted:
                    break
                if not completed:
                    state, wake_ms = _wait_for_progress(adapter, handle, snapshot, state, cursor_ms, end_ms,
                                                       events, energy_tracker)
                    if wake_ms is not None:
                        state, count = _run_maintenance(adapter, handle, snapshot, state, profile, wake_ms,
                            events, energy_tracker, auto_action_budget, until_ms=end_ms, maintenance_ms=maintenance_ms,
                            observation_callback=observe_maintenance)
                        cursor_ms = wake_ms + count * maintenance_ms
                        day_stats["assumed_active_ms"] += count * maintenance_ms
                        continue
                    break

            clock_floor_ms = max(clock_floor_ms, cursor_ms)
            if control.halted:
                break
            day_stats["energy_cap_loss"] += energy_tracker.advance(end_ms, events)
            if not control.halted:
                _mark_milestones(snapshot, state, targets, milestones, metrics, max(end_ms, clock_floor_ms))
        if control.halted:
            day_stats["observation_status"] = "PARTIAL_DAY"
            day_stats["end_snapshot"] = _daily_state_snapshot(state, control.last_verified_at_ms)
            daily.append(day_stats)
            break
        for action in scheduled:
            key = (action["source_index"], action["time_ms"])
            if action["day"] == day and key not in scheduled_done:
                scheduled_done.add(key)
                events.append(_event(action["time_ms"], "DELAY", "account", action["kind"], 0,
                                     "SCHEDULED_ACTION_OUTSIDE_LOGIN_WINDOW", "scenario.scheduled_actions",
                                     {"day": day, "minute": action["minute"]}))
        day_end_ms = (day + 1) * DAY_MS
        refresh_ms = max(day_end_ms, clock_floor_ms)
        day_stats["energy_cap_loss"] += energy_tracker.advance(refresh_ms, events)
        state = _refresh_energy_boundary(adapter, handle, state, refresh_ms, events, energy_tracker)
        clock_floor_ms = refresh_ms
        day_stats["boundary_delay_ms"] = refresh_ms - day_end_ms
        day_stats["end_snapshot"] = _daily_state_snapshot(state, refresh_ms)
        _mark_milestones(snapshot, state, targets, milestones, metrics, refresh_ms)
        daily.append(day_stats)

    horizon_ms = max(horizon_days * DAY_MS, clock_floor_ms)
    metrics["in_progress_activities"] = int(pending_activity is not None)
    metrics["energy_net_expedition_outflow"] = -sum(e["delta"] for e in events
        if e.get("kind") == "STATE_DELTA" and e.get("reason") == "EXPEDITION"
        and e.get("resource_id") == "resources.energy.current" and e["delta"] < 0)
    metrics["energy_entry_spend_observed"] = sum(
        int((e.get("details") or {}).get("energy_evidence", {}).get("configured_entry_cost", 0) or 0)
        for e in events if e.get("kind") == "EXPEDITION"
        and (e.get("details") or {}).get("resumed") is not True
        and isinstance((e.get("details") or {}).get("energy_evidence"), dict)
        and (e.get("details") or {}).get("result", {}).get("ok") is True)
    metrics["expedition_level_energy_granted"] = sum(
        int((e.get("details") or {}).get("energy_evidence", {}).get("level_energy_granted", 0) or 0)
        for e in events if e.get("kind") in {"EXPEDITION", "LEAGUE_MATCH"}
        and isinstance((e.get("details") or {}).get("energy_evidence"), dict))
    if not control.halted:
        _mark_milestones(snapshot, state, targets, milestones, metrics, horizon_ms)
    supported_target_kinds = {
        "RUNS", "RUN_COUNT", "EXPEDITION_RUNS", "DUNGEON_CLEARS", "DUNGEON_CLEAR_COUNT",
        "DUNGEON_BOSS_CLEAR", "RESOURCE_AT_LEAST", "CURRENCY_AT_LEAST", "EXPEDITION_LEVEL",
        "CHARACTER_LEVEL", "CHARACTER_PROMOTION", "LEAGUE_TIER", "SKILL_BUILD",
        "ENGRAVING_BUILD", "STABLE_FARM",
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
                kind = str(target.get("kind", "")).upper()
                known_kind = bool(target.get("path")) or kind in supported_target_kinds
                if kind == "LEAGUE_TIER":
                    league_progress = any(
                        event.get("kind") == "LEAGUE_MATCH"
                        and event.get("source") != "scenario+runtime_adapter:unavailable"
                        and isinstance(event.get("details"), dict)
                        and isinstance(event["details"].get("result"), dict)
                        and event["details"]["result"].get("supported", True) is not False
                        and str(event["details"]["result"].get("status", "")).upper() != "UNSUPPORTED"
                        for event in events)
                    milestone_status[target_id] = "CENSORED" if league_progress and observable is not None else "UNKNOWN"
                else:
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
    crystal_spend = -sum(event["delta"] for event in events
                         if event.get("kind") == "STATE_DELTA"
                         and event.get("resource_id") == "resources.wallet.dimension_crystal"
                         and isinstance(event.get("delta"), (int, float)) and event["delta"] < 0)
    if int(profile.get("initial_crystals", 0) or 0) > 0 and crystal_spend == 0:
        warnings.append("Initial crystal budget remained unspent; this profile has no measured spending effect")
        account_coverage.append(_Coverage("spending_policy", "NO_MEASURED_SPEND", "runtime_adapter:export_state",
                                          "Use scheduled_actions or explicit scenario energy exchange to spend finite budget"))
    account_warnings = sorted(set(warnings[warning_start:]))
    failed_boundary = control.halted or any(
        isinstance(event.get("details"), dict)
        and isinstance(event["details"].get("result"), dict)
        and (str(event["details"]["result"].get("status", "")).upper() in {"UNSUPPORTED", "ERROR_HOST_BOUNDARY"}
             or event["details"]["result"].get("supported") is False)
        for event in events)
    incomplete_policy = any(entry.status in {"UNSUPPORTED", "UNMODELED_POLICY", "NOT_APPLIED", "ERROR"}
                            for entry in account_coverage)
    if failed_boundary or incomplete_policy:
        for target_id in milestone_status:
            if milestone_status[target_id] != "REACHED":
                milestone_status[target_id] = "UNKNOWN"
    from .fidelity import account_evidence, execution_mode
    fidelity = account_evidence(events, scenario) if execution_mode(scenario) != "EXACT" else None
    if fidelity is not None:
        provider = getattr(adapter, "battle_provider", None)
        fidelity["configured_kernel_bank_id"] = getattr(provider, "bank_id", None)
        if provider is not None:
            from .battle_kernel import MODEL_VERSION
            fidelity["model_version"] = MODEL_VERSION
    if fidelity and fidelity["conditional_on_model"]:
        account_coverage = [_Coverage(entry.domain, "MODELLED" if entry.domain == "expedition" else entry.status,
                                     entry.source, entry.detail) for entry in account_coverage]
    finish_context = getattr(adapter, "finish_analysis_context", None)
    analysis_performance = finish_context(handle) if callable(finish_context) else None
    return {
        "status": "INCOMPLETE" if failed_boundary or incomplete_policy else "COMPLETE",
        **({"hostTimingMs": {"battle_statistics": analysis_performance}}
           if analysis_performance is not None else {}),
        **({"fidelity": fidelity, "milestone_evidence": {
            key: fidelity["evidence_level"] if value is None or fidelity["first_modelled_at_ms"] is None
                or value >= fidelity["first_modelled_at_ms"] else "EXACT_HOST"
            for key, value in milestones.items()}} if fidelity is not None else {}),
        "execution_control": control.describe(),
        "final_state_status": "LAST_VERIFIED_BEFORE_HOST_ERROR" if control.host_state_unknown else
                              "PARTIAL_OBSERVATION" if control.halted else "OBSERVED_AT_HORIZON",
        "profile_id": str(profile["id"]),
        "seed": seed,
        "replica": replica,
        "events": events,
        "opening_balances": opening_balances,
        "initial_state": initial_state,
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


def simulate(snapshot: Any, scenario: dict[str, Any], *, adapter_override: Any = None) -> dict[str, Any]:
    """Simulate each profile ``count`` times on a virtual clock.

    ``count`` is the number of deterministic replicas per profile.  Product
    mutations come only from ``RuntimeAdapter``.  Scenario timing controls user
    availability and is labelled as an assumption; adapter ``elapsed_ms`` is
    retained separately as runtime/source elapsed evidence.
    """
    _validate_minimal_scenario(scenario)
    if not hasattr(snapshot, "root") or not callable(getattr(snapshot, "rows", None)):
        raise SimulationInputError("snapshot must provide root and rows(name)")
    adapter = _runtime_adapter(snapshot, scenario) if adapter_override is None else adapter_override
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
                                       "DUNGEON_CLEAR_COUNT", "DUNGEON_BOSS_CLEAR", "RESOURCE_AT_LEAST",
                                       "CURRENCY_AT_LEAST", "EXPEDITION_LEVEL", "CHARACTER_LEVEL",
                                       "CHARACTER_PROMOTION", "LEAGUE_TIER", "SKILL_BUILD",
                                       "ENGRAVING_BUILD", "STABLE_FARM"
                                   } and not target.get("path")})
    if unknown_target_kinds:
        warnings.append("Unsupported target kinds remain UNKNOWN: " + ", ".join(unknown_target_kinds))
        coverage.append(_Coverage("targets", "PARTIAL", "account_simulator", "Unknown target kinds are never inferred"))
    expedition_statuses = {
        entry["status"] for account in accounts for entry in account.get("coverage", [])
        if entry.get("domain") == "expedition"
    }
    aggregate_expedition = ("MODELLED" if "MODELLED" in expedition_statuses else "MEASURED" if "MEASURED" in expedition_statuses
                            else "UNSUPPORTED" if expedition_statuses == {"UNSUPPORTED"}
                            else "NOT_OBSERVED")
    coverage = [_Coverage(entry.domain, aggregate_expedition if entry.domain == "expedition" else entry.status,
                          entry.source, entry.detail) for entry in coverage]
    statistics_method = getattr(adapter, "battle_statistics", None)
    performance = ({"battle_statistics": statistics_method(),
                    "logical_expedition_count": sum(row.get("metrics", {}).get("completed_runs", 0) for row in accounts),
                    "logical_league_match_count": sum(row.get("metrics", {}).get("league_matches_completed", 0) for row in accounts),
                    "completed_accounts": sum(row.get("status") == "COMPLETE" for row in accounts),
                    "error_accounts": sum(row.get("status") != "COMPLETE" for row in accounts)}
                   if callable(statistics_method) else None)
    return {"accounts": accounts, "coverage": [entry.as_dict() for entry in coverage],
            "warnings": sorted(set(warnings)), **({"performance": performance} if performance is not None else {})}
