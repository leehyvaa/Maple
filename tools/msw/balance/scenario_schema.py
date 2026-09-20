"""Strict, dependency-free validation of reproducible analysis scenarios."""
from __future__ import annotations

import copy
import math
import re
from typing import Any
from .catalog_snapshot import InputError, canonical, digest

TARGET_KINDS = {"RUNS", "RUN_COUNT", "EXPEDITION_RUNS", "DUNGEON_CLEARS", "DUNGEON_CLEAR_COUNT",
                "DUNGEON_BOSS_CLEAR", "RESOURCE_AT_LEAST", "CURRENCY_AT_LEAST", "EXPEDITION_LEVEL",
                "CHARACTER_LEVEL", "CHARACTER_PROMOTION", "LEAGUE_TIER", "SKILL_BUILD", "ENGRAVING_BUILD",
                "STABLE_FARM", "STATE_VALUE"}
ROOT_KEYS = {"schema_version", "id", "description", "horizon_days", "seed", "count", "profiles", "targets",
             "timing", "assumptions", "start_utc_ms", "runtime", "energy_exchange", "report_days",
             "paired_initial_conditions", "max_events_per_account", "fail_on_unsupported"}
PROFILE_KEYS = {"id", "description", "login_windows", "monthly_pass", "initial_crystals", "energy_exchanges_per_day",
                "policy", "target_dungeon_id", "maintenance", "skill_priority", "equipment_policy",
                "engraving_targets", "monthly_world_coin_budget", "initial_world_coin_budget", "purchase_policy",
                "league_matches_per_day", "league_recharges_per_day", "absent_days", "weekend_login_windows",
                "initial_state", "evidence", "promotion_policy", "dungeon_policy", "scheduled_actions", "growth_policy"}
TARGET_KEYS = {"id", "label", "kind", "value", "at_least", "amount", "tier_id", "path", "character_id",
               "dungeon_id", "resource_id", "skill_ids", "mastery_level", "slot", "options", "min_tier",
               "min_win_rate", "sample_count", "character_count", "requirements", "description"}


def _object(value: Any, name: str, allowed: set[str] | None = None) -> dict:
    if not isinstance(value, dict):
        raise InputError(f"{name} must be an object")
    if allowed is not None and set(value) - allowed:
        raise InputError(f"Unknown {name} fields: {sorted(set(value) - allowed)}")
    return value


def _integer(value: Any, name: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise InputError(f"{name} must be an integer in {low}..{high}")
    return value


def _finite(value: Any, name: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise InputError(f"{name} must be a finite number in {low}..{high}")
    return float(value)


def _identifier(value: Any, name: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", value):
        raise InputError(f"{name} must use 1..100 ASCII letters, digits, dots, underscores or hyphens")
    return value


def _windows(value: Any, name: str) -> None:
    if not isinstance(value, list) or len(value) > 24:
        raise InputError(f"{name} must be a list of at most 24 login windows")
    intervals = []
    for index, window in enumerate(value):
        _object(window, f"{name}[{index}]", {"start_minute", "duration_minutes"})
        start = _integer(window.get("start_minute"), f"{name}.start_minute", 0, 1439)
        duration = _integer(window.get("duration_minutes"), f"{name}.duration_minutes", 1, 1440)
        if start + duration > 1440:
            raise InputError("Split a midnight-crossing window into two day-local windows")
        intervals.append((start, start + duration))
    intervals.sort()
    if any(left[1] > right[0] for left, right in zip(intervals, intervals[1:])):
        raise InputError("Login windows must not overlap (otherwise time is double-counted)")


def validate_scenario(source: Any, snapshot: Any = None) -> dict:
    source = copy.deepcopy(_object(source, "scenario", ROOT_KEYS))
    _integer(source.get("schema_version"), "schema_version", 1, 1)
    _integer(source.get("horizon_days"), "horizon_days", 1, 3650)
    _integer(source.get("seed", 0), "seed", 0, 2147480000)
    _integer(source.get("count", 1), "count", 1, 10000)
    if source.get("id") is not None:
        _identifier(source["id"], "scenario.id")
    source.setdefault("seed", 0)
    source.setdefault("count", 1)
    source.setdefault("paired_initial_conditions", True)
    source.setdefault("fail_on_unsupported", True)
    source.setdefault("max_events_per_account", 100000)
    _integer(source["max_events_per_account"], "max_events_per_account", 100, 1000000)
    if "start_utc_ms" in source:
        _integer(source["start_utc_ms"], "start_utc_ms", 0, 4102444800000)
    for field in ("paired_initial_conditions", "fail_on_unsupported"):
        if not isinstance(source[field], bool):
            raise InputError(f"{field} must be boolean")
    timing = _object(source.get("timing"), "timing", {"assumed_run_minutes", "active_fraction", "maintenance_minutes", "evidence", "note", "league_run_minutes"})
    _finite(timing.get("assumed_run_minutes"), "assumed_run_minutes", 0.001, 1440)
    _finite(timing.get("active_fraction", 1), "active_fraction", 0, 1)
    if "maintenance_minutes" in timing:
        _finite(timing["maintenance_minutes"], "maintenance_minutes", 0, 1440)
    if "league_run_minutes" in timing:
        _finite(timing["league_run_minutes"], "league_run_minutes", 0.001, 1440)
    if not isinstance(timing.get("evidence"), str) or not timing["evidence"].strip():
        raise InputError("timing.evidence must say whether the duration is assumed or measured")
    profiles = source.get("profiles")
    if not isinstance(profiles, list) or not profiles or len(profiles) > 100:
        raise InputError("profiles must contain 1..100 profiles")
    profile_ids = set()
    known_dungeons = {r["dungeonId"] for r in snapshot.rows("DungeonCatalogData")} if snapshot else None
    for index, profile in enumerate(profiles):
        _object(profile, f"profile[{index}]", PROFILE_KEYS)
        identity = _identifier(profile.get("id"), f"profile[{index}].id")
        if identity in profile_ids:
            raise InputError("Duplicate profile id")
        profile_ids.add(identity)
        _windows(profile.get("login_windows"), f"{identity}.login_windows")
        if "weekend_login_windows" in profile:
            _windows(profile["weekend_login_windows"], f"{identity}.weekend_login_windows")
        for field in ("initial_crystals", "energy_exchanges_per_day", "monthly_world_coin_budget", "initial_world_coin_budget", "league_matches_per_day", "league_recharges_per_day"):
            if field in profile:
                _integer(profile[field], f"{identity}.{field}", 0, 1000000000)
        if "monthly_pass" in profile and not isinstance(profile["monthly_pass"], bool):
            raise InputError("monthly_pass must be boolean")
        dungeon = profile.get("target_dungeon_id")
        if not isinstance(dungeon, str) or not dungeon:
            raise InputError("target_dungeon_id is required")
        if known_dungeons is not None and dungeon not in known_dungeons:
            raise InputError(f"Unknown dungeon {dungeon}; no nearest-dungeon fallback")
        if "maintenance" in profile:
            maintenance = _object(profile["maintenance"], "maintenance", {"auto_skill", "auto_promote", "auto_equip", "auto_heal", "auto_engrave", "auto_inherit", "auto_claim_objectives", "auto_scout"})
            if any(not isinstance(v, bool) for v in maintenance.values()):
                raise InputError("maintenance flags must be boolean")
        if "policy" in profile and profile["policy"] not in {"SAFE", "FAST", "TREASURE", "BOSS"}:
            raise InputError("Exploration policy must be an actual AutoDirectiveData id, not a growth policy")
        if "scheduled_actions" in profile:
            if not isinstance(profile["scheduled_actions"], list) or len(profile["scheduled_actions"]) > 1000:
                raise InputError("scheduled_actions must be a list with at most 1000 actions")
            for action in profile["scheduled_actions"]:
                _object(action, "scheduled action", {"day", "minute", "kind", "params", "repeat_daily"})
                _integer(action.get("day", 0), "action.day", 0, source["horizon_days"] - 1)
                _integer(action.get("minute", 0), "action.minute", 0, 1439)
                _identifier(action.get("kind"), "action.kind")
                _object(action.get("params", {}), "action.params")
                if "repeat_daily" in action and not isinstance(action["repeat_daily"], bool):
                    raise InputError("repeat_daily must be boolean")
        if "skill_priority" in profile and (not isinstance(profile["skill_priority"], list) or any(not isinstance(v, str) for v in profile["skill_priority"])):
            raise InputError("skill_priority must be a list of actual skill identifiers")
        if "absent_days" in profile:
            if not isinstance(profile["absent_days"], list):
                raise InputError("absent_days must be a list")
            for day in profile["absent_days"]:
                _integer(day, "absent_days entry", 0, source["horizon_days"] - 1)
    targets = source.get("targets", [])
    if not isinstance(targets, list) or len(targets) > 200:
        raise InputError("targets must be a list of at most 200 explicit targets")
    seen = set()
    for index, target in enumerate(targets):
        _object(target, f"target[{index}]", TARGET_KEYS)
        identity = _identifier(target.get("id"), f"target[{index}].id")
        if identity in seen:
            raise InputError("Duplicate target id")
        seen.add(identity)
        kind = target.get("kind")
        if not isinstance(kind, str) or kind.upper() not in TARGET_KINDS:
            raise InputError(f"Unknown target kind: {kind}")
        target["kind"] = kind.upper()
        for field in ("value", "at_least", "amount"):
            if field in target and isinstance(target[field], (int, float, bool)):
                _finite(target[field], f"target.{field}", 0, 9007199254740991)
        if target["kind"] in {"SKILL_BUILD", "ENGRAVING_BUILD", "STABLE_FARM"} and not any(k in target for k in ("skill_ids", "options", "min_win_rate", "requirements", "path")):
            raise InputError(f"{target['kind']} requires an explicit build or success criterion")
    if "energy_exchange" in source:
        exchange = _object(source["energy_exchange"], "energy_exchange", {"enabled", "crystal_cost", "energy_gain", "evidence", "mode"})
        if not isinstance(exchange.get("enabled", False), bool):
            raise InputError("energy_exchange.enabled must be boolean")
        _integer(exchange.get("crystal_cost"), "energy_exchange.crystal_cost", 1, 100000)
        _integer(exchange.get("energy_gain"), "energy_exchange.energy_gain", 1, 100000)
        if not exchange.get("evidence"):
            raise InputError("The energy exchange needs explicit product or scenario evidence")
    if "report_days" in source:
        if not isinstance(source["report_days"], list):
            raise InputError("report_days must be a list")
        for day in source["report_days"]:
            _integer(day, "report_days entry", 1, source["horizon_days"])
    if "runtime" in source:
        _object(source["runtime"], "runtime")
    canonical(source)  # Also rejects non-JSON objects and nested non-finite numbers.
    return source


def scenario_hash(scenario: dict) -> str:
    return digest(canonical(scenario).encode("utf-8"))
