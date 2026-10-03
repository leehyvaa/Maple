"""Strict, dependency-free validation of reproducible analysis scenarios."""
from __future__ import annotations

import copy
import math
import re
from typing import Any
from .catalog_snapshot import InputError, canonical, digest
from .player_policies import AUTO_DIRECTIVES

TARGET_KINDS = {"RUNS", "RUN_COUNT", "EXPEDITION_RUNS", "DUNGEON_CLEARS", "DUNGEON_CLEAR_COUNT",
                "DUNGEON_BOSS_CLEAR", "RESOURCE_AT_LEAST", "CURRENCY_AT_LEAST", "EXPEDITION_LEVEL",
                "CHARACTER_LEVEL", "CHARACTER_PROMOTION", "LEAGUE_TIER", "SKILL_BUILD", "ENGRAVING_BUILD",
                "STABLE_FARM", "STATE_VALUE"}
ROOT_KEYS = {"schema_version", "id", "description", "horizon_days", "seed", "count", "profiles", "targets",
             "timing", "assumptions", "start_utc_ms", "runtime", "energy_exchange", "report_days",
             "paired_initial_conditions", "max_events_per_account", "fail_on_unsupported", "calendar_timezone_offset_minutes",
             "ev_model"}
PROFILE_KEYS = {"id", "description", "login_windows", "monthly_pass", "initial_crystals", "energy_exchanges_per_day",
                "policy", "target_dungeon_id", "maintenance", "skill_priority", "equipment_policy",
                "engraving_targets", "monthly_world_coin_budget", "initial_world_coin_budget", "purchase_policy",
                "league_matches_per_day", "league_recharges_per_day", "absent_days", "weekend_login_windows",
                "initial_state", "evidence", "promotion_policy", "dungeon_policy", "scheduled_actions", "growth_policy",
                "ev_model"}
EV_GRADES = {"LOW", "MID", "HIGH", "TOP"}
EV_ROOT_KEYS = {"evidence", "clear_curve", "escape_model", "min_clear_rate", "material_min_clear_rate", "run_minutes_by_grade",
                "plateau_days", "plateau_power_pct", "expedition_level_milestones", "reserve_squad", "boss_attempt", "mining"}
EV_PROFILE_KEYS = {"reference_profile_id", "failure_reference_profile_id", "daily_play_minutes", "energy_purchase_bundles_per_day",
                   "daily_crystal_income", "min_clear_rate", "engraving", "escape_base", "monthly_pass_renew",
                   "combat_power_multiplier", "boss_join_attempts", "boss_min_kill_rate", "daily_refine_stones",
                   "daily_meso", "mining_activities_per_run", "farm_materials_while_leveling"}


def _curve(value: Any, name: str) -> None:
    if not isinstance(value, list) or len(value) < 2:
        raise InputError(f"{name} must list at least two [power_ratio, clear_rate] points")
    previous = None
    for point in value:
        if not isinstance(point, list) or len(point) != 2:
            raise InputError(f"{name} points must be [power_ratio, clear_rate]")
        ratio = _finite(point[0], f"{name}.power_ratio", 0, 100)
        clear = _finite(point[1], f"{name}.clear_rate", 0, 1)
        if previous is not None and (ratio <= previous[0] or clear < previous[1]):
            raise InputError(f"{name} must be sorted by ratio with a non-decreasing clear rate")
        previous = (ratio, clear)


def _falling_curve(value: Any, name: str) -> None:
    # A lost battle ends the run more often the weaker the party is, so the share never rises with the ratio.
    if not isinstance(value, list) or len(value) < 2:
        raise InputError(f"{name} must list at least two [power_ratio, share] points")
    previous = None
    for point in value:
        if not isinstance(point, list) or len(point) != 2:
            raise InputError(f"{name} points must be [power_ratio, share]")
        ratio = _finite(point[0], f"{name}.power_ratio", 0, 100)
        share = _finite(point[1], f"{name}.share", 0, 1)
        if previous is not None and (ratio <= previous[0] or share > previous[1]):
            raise InputError(f"{name} must be sorted by ratio with a non-increasing share")
        previous = (ratio, share)


def _validate_ev_root(value: Any, known_dungeons: set[str] | None = None) -> None:
    ev = _object(value, "ev_model", EV_ROOT_KEYS)
    if not isinstance(ev.get("evidence"), str) or not ev["evidence"].strip():
        raise InputError("ev_model.evidence must name the bench/measurement behind the curve and times")
    if "clear_curve" in ev:
        curve = _object(ev["clear_curve"], "ev_model.clear_curve", {"metric", "default", "by_grade", "by_dungeon"})
        _curve(curve.get("default"), "clear_curve.default")
        by_grade = _object(curve.get("by_grade", {}), "clear_curve.by_grade", EV_GRADES)
        for grade, points in by_grade.items():
            _curve(points, f"clear_curve.by_grade.{grade}")
        for dungeon, points in _object(curve.get('by_dungeon', {}), 'clear_curve.by_dungeon', known_dungeons).items():
            _identifier(dungeon, 'clear_curve.by_dungeon.id')
            _curve(points, f'clear_curve.by_dungeon.{dungeon}')
    if "escape_model" in ev:
        model = _object(ev["escape_model"], "ev_model.escape_model",
                        {"win_curves", "battles_per_run", "loss_failure_share", "loss_failure_curve", "evidence"})
        _finite(model.get("loss_failure_share", 1), "escape_model.loss_failure_share", 0, 1)
        if "loss_failure_curve" in model:
            _falling_curve(model["loss_failure_curve"], "escape_model.loss_failure_curve")
        counts = _object(model.get("battles_per_run"), "escape_model.battles_per_run")
        curves = _object(model.get("win_curves"), "escape_model.win_curves")
        for role, count in counts.items():
            _finite(count, f"escape_model.battles_per_run.{role}", 0, 1000)
            if role not in curves:
                raise InputError(f"escape_model.win_curves lacks role {role}")
        for role, curve in curves.items():
            curve = _object(curve, f"escape_model.win_curves.{role}", {"default", "by_grade", "by_dungeon"})
            _curve(curve.get("default"), f"win_curves.{role}.default")
            for grade, points in _object(curve.get("by_grade", {}), f"win_curves.{role}.by_grade", EV_GRADES).items():
                _curve(points, f"win_curves.{role}.by_grade.{grade}")
            for dungeon, points in _object(curve.get('by_dungeon', {}), f'win_curves.{role}.by_dungeon', known_dungeons).items():
                _identifier(dungeon, f'win_curves.{role}.by_dungeon.id')
                _curve(points, f'win_curves.{role}.by_dungeon.{dungeon}')
    if "reserve_squad" in ev:
        reserve = _object(ev["reserve_squad"], "ev_model.reserve_squad", {"power_ratio", "evidence"})
        if not isinstance(reserve.get("evidence"), str) or not reserve["evidence"].strip():
            raise InputError("ev_model.reserve_squad.evidence must say why a second squad is available")
        _finite(reserve.get("power_ratio", 1), "ev_model.reserve_squad.power_ratio", 0.01, 10)
    if "boss_attempt" in ev:
        boss = _object(ev["boss_attempt"], "ev_model.boss_attempt",
                       {"kill_curve", "min_kill_rate", "attempt_seconds_by_grade", "failed_escape", "failure_recovery_minutes", "evidence"})
        if not isinstance(boss.get("evidence"), str) or not boss["evidence"].strip():
            raise InputError("ev_model.boss_attempt.evidence must name the boss retry bench")
        curve = _object(boss.get("kill_curve"), "boss_attempt.kill_curve", {"default", "by_grade", "by_dungeon"})
        _curve(curve.get("default"), "boss_attempt.kill_curve.default")
        for grade, points in _object(curve.get("by_grade", {}), "boss_attempt.kill_curve.by_grade", EV_GRADES).items():
            _curve(points, f"boss_attempt.kill_curve.by_grade.{grade}")
        for dungeon, points in _object(curve.get('by_dungeon', {}), 'boss_attempt.kill_curve.by_dungeon', known_dungeons).items():
            _identifier(dungeon, 'boss_attempt.kill_curve.by_dungeon.id')
            _curve(points, f'boss_attempt.kill_curve.by_dungeon.{dungeon}')
        _finite(boss.get("min_kill_rate", 0.5), "boss_attempt.min_kill_rate", 0, 1)
        _finite(boss.get("failed_escape", 0), "boss_attempt.failed_escape", 0, 1)
        _finite(boss.get("failure_recovery_minutes", 0), "boss_attempt.failure_recovery_minutes", 0, 1440)
        seconds = _object(boss.get("attempt_seconds_by_grade", {}), "boss_attempt.attempt_seconds_by_grade", EV_GRADES)
        for grade, entry in seconds.items():
            _object(entry, f"boss_attempt.attempt_seconds_by_grade.{grade}", {"kill", "fail"})
            _finite(entry.get("kill"), f"boss_attempt.attempt_seconds_by_grade.{grade}.kill", 0, 86400)
            _finite(entry.get("fail"), f"boss_attempt.attempt_seconds_by_grade.{grade}.fail", 0, 86400)
    if "mining" in ev:
        mining = _object(ev["mining"], "ev_model.mining",
                         {"activities_per_run", "stage_share", "score_fraction", "seconds_per_activity", "evidence"})
        if not isinstance(mining.get("evidence"), str) or not mining["evidence"].strip():
            raise InputError("ev_model.mining.evidence must say where the mining count per run comes from")
        _finite(mining.get("activities_per_run"), "ev_model.mining.activities_per_run", 0, 100)
        shares = _object(mining.get("stage_share", {"1": 1}), "ev_model.mining.stage_share", {"1", "2", "3"})
        if not shares or abs(sum(_finite(v, f"ev_model.mining.stage_share.{k}", 0, 1) for k, v in shares.items()) - 1) > 1e-6:
            raise InputError("ev_model.mining.stage_share must sum to 1")
        _finite(mining.get("score_fraction", 1), "ev_model.mining.score_fraction", 0, 1)
        _finite(mining.get("seconds_per_activity", 0), "ev_model.mining.seconds_per_activity", 0, 3600)
    for field in ("min_clear_rate", "material_min_clear_rate"):
        if field in ev:
            _finite(ev[field], f"ev_model.{field}", 0, 1)
    if "run_minutes_by_grade" in ev:
        table = _object(ev["run_minutes_by_grade"], "run_minutes_by_grade", EV_GRADES | {"DEFAULT"})
        for grade, entry in table.items():
            if isinstance(entry, dict):
                _object(entry, f"run_minutes_by_grade.{grade}", {"escape", "fail"})
                _finite(entry.get("escape"), f"run_minutes_by_grade.{grade}.escape", 0.01, 1440)
                _finite(entry.get("fail"), f"run_minutes_by_grade.{grade}.fail", 0.01, 1440)
            else:
                _finite(entry, f"run_minutes_by_grade.{grade}", 0.01, 1440)
    if "plateau_days" in ev:
        _integer(ev["plateau_days"], "ev_model.plateau_days", 1, 3650)
    if "plateau_power_pct" in ev:
        _finite(ev["plateau_power_pct"], "ev_model.plateau_power_pct", 0, 1000)
    if "expedition_level_milestones" in ev:
        levels = ev["expedition_level_milestones"]
        if not isinstance(levels, list) or not levels:
            raise InputError("expedition_level_milestones must be a nonempty list")
        for level in levels:
            _integer(level, "expedition_level_milestones entry", 2, 100000)


def _validate_ev_profile(value: Any, identity: str) -> None:
    ev = _object(value, f"{identity}.ev_model", EV_PROFILE_KEYS)
    for field in ("reference_profile_id", "failure_reference_profile_id"):
        if field not in ev:
            continue
        reference = ev[field]
        if isinstance(reference, list):
            if not 1 <= len(reference) <= 50 or len(set(map(str, reference))) != len(reference):
                raise InputError(f"{identity}.ev_model.{field} list must hold 1..50 distinct ids")
            for item in reference:
                _identifier(item, f"{identity}.ev_model.{field} entry")
        else:
            _identifier(reference, f"{identity}.ev_model.{field}")
    if "daily_play_minutes" in ev:
        _finite(ev["daily_play_minutes"], f"{identity}.ev_model.daily_play_minutes", 1, 1440)
    for field in ("energy_purchase_bundles_per_day", "daily_crystal_income"):
        if field in ev:
            _integer(ev[field], f"{identity}.ev_model.{field}", 0, 1000000)
    for field in ("min_clear_rate", "escape_base", "boss_min_kill_rate"):
        if field in ev:
            _finite(ev[field], f"{identity}.ev_model.{field}", 0, 1)
    if "combat_power_multiplier" in ev:
        _finite(ev["combat_power_multiplier"], f"{identity}.ev_model.combat_power_multiplier", 0.5, 3)
    if "daily_refine_stones" in ev:
        _finite(ev["daily_refine_stones"], f"{identity}.ev_model.daily_refine_stones", 0, 100)
    if "daily_meso" in ev:
        _finite(ev["daily_meso"], f"{identity}.ev_model.daily_meso", 0, 100_000_000)
    if "mining_activities_per_run" in ev:
        _finite(ev["mining_activities_per_run"], f"{identity}.ev_model.mining_activities_per_run", 0, 100)
    if "boss_join_attempts" in ev:
        _finite(ev["boss_join_attempts"], f"{identity}.ev_model.boss_join_attempts", 1, 10)
    for field in ("monthly_pass_renew", "farm_materials_while_leveling"):
        if field in ev and not isinstance(ev[field], bool):
            raise InputError(f"{identity}.ev_model.{field} must be boolean")
    if "engraving" in ev:
        engraving = _object(ev["engraving"], f"{identity}.ev_model.engraving",
                            {"tier", "sockets", "sockets_per_day", "start_day", "evidence"})
        _identifier(engraving.get("tier"), "engraving.tier")
        _integer(engraving.get("sockets"), "engraving.sockets", 1, 1000)
        _integer(engraving.get("sockets_per_day"), "engraving.sockets_per_day", 1, 1000)
        _integer(engraving.get("start_day", 1), "engraving.start_day", 1, 3650)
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
    if "calendar_timezone_offset_minutes" in source:
        _integer(source["calendar_timezone_offset_minutes"], "calendar_timezone_offset_minutes", -720, 840)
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
            if "start_utc_ms" not in source:
                raise InputError("weekend_login_windows requires an explicit start_utc_ms calendar date")
        for field in ("initial_crystals", "energy_exchanges_per_day", "monthly_world_coin_budget", "initial_world_coin_budget", "league_matches_per_day", "league_recharges_per_day"):
            if field in profile:
                _integer(profile[field], f"{identity}.{field}", 0, 1000000000)
        if "monthly_pass" in profile and not isinstance(profile["monthly_pass"], bool):
            raise InputError("monthly_pass must be boolean")
        if "ev_model" in profile:
            _validate_ev_profile(profile["ev_model"], identity)
            engraving = profile["ev_model"].get("engraving")
            if engraving and snapshot is not None and engraving["tier"] not in {
                    r["tier"] for r in snapshot.rows("EngravingRuleData")}:
                raise InputError("ev_model.engraving.tier is not in EngravingRuleData")
        dungeon = profile.get("target_dungeon_id")
        if not isinstance(dungeon, str) or not dungeon:
            raise InputError("target_dungeon_id is required")
        if known_dungeons is not None and dungeon not in known_dungeons:
            raise InputError(f"Unknown dungeon {dungeon}; no nearest-dungeon fallback")
        if "dungeon_policy" in profile:
            _object(profile["dungeon_policy"], "dungeon_policy",
                    {"mode", "min_clear_samples", "min_clear_rate", "retreat_after_failures"})
            from .dungeon_policy import _policy_parameters
            try:
                _policy_parameters(profile)
            except ValueError as exc:
                raise InputError(str(exc)) from exc
        if "promotion_policy" in profile:
            promotion = _object(profile["promotion_policy"], "promotion_policy",
                                {"mode", "min_available_for_expedition"})
            if promotion.get("mode", "SEQUENTIAL") not in {"SEQUENTIAL", "PARALLEL"}:
                raise InputError("promotion_policy.mode must be SEQUENTIAL or PARALLEL")
            _integer(promotion.get("min_available_for_expedition", 3),
                     "promotion_policy.min_available_for_expedition", 1, 100)
        for field in ("monthly_world_coin_budget", "initial_world_coin_budget"):
            if profile.get(field, 0):
                raise InputError(f"{field} requires a verified SKU/price-to-crystal mapping, which is not supplied; "
                                 "use a labelled finite initial_crystals scenario instead")
        if profile.get("initial_state"):
            raise InputError("Arbitrary initial_state restoration is not verified against the 13 source domains; "
                             "do not mix invented account state into authored-play samples")
        if "maintenance" in profile:
            maintenance = _object(profile["maintenance"], "maintenance", {"auto_skill", "auto_promote", "auto_equip", "auto_heal", "auto_engrave", "auto_inherit", "auto_claim_objectives", "auto_scout", "auto_dismantle"})
            if any(not isinstance(v, bool) for v in maintenance.values()):
                raise InputError("maintenance flags must be boolean")
        if "policy" in profile and profile["policy"] not in AUTO_DIRECTIVES:
            raise InputError("Exploration policy must be an authored legacy directive or canonical auto strategy id")
        if "scheduled_actions" in profile:
            if not isinstance(profile["scheduled_actions"], list) or len(profile["scheduled_actions"]) > 1000:
                raise InputError("scheduled_actions must be a list with at most 1000 actions")
            for action in profile["scheduled_actions"]:
                _object(action, "scheduled action", {"day", "minute", "kind", "params", "repeat_daily", "repeat_every_days", "repeat_count"})
                _integer(action.get("day", 0), "action.day", 0, source["horizon_days"] - 1)
                _integer(action.get("minute", 0), "action.minute", 0, 1439)
                _identifier(action.get("kind"), "action.kind")
                _object(action.get("params", {}), "action.params")
                if "repeat_daily" in action and not isinstance(action["repeat_daily"], bool):
                    raise InputError("repeat_daily must be boolean")
                if "repeat_every_days" in action:
                    _integer(action["repeat_every_days"], "action.repeat_every_days", 1, source["horizon_days"])
                if "repeat_count" in action:
                    _integer(action["repeat_count"], "action.repeat_count", 1, 3650)
                if "repeat_daily" in action and "repeat_every_days" in action:
                    raise InputError("Use one repetition form, not two conflicting forms")
        if "growth_policy" in profile:
            _identifier(profile["growth_policy"], "growth_policy")
            if snapshot is not None and profile["growth_policy"] not in {r["policyId"] for r in snapshot.rows("GrowthPolicyData")}:
                raise InputError("Growth policy must exist in GrowthPolicyData")
        if "skill_priority" in profile and (not isinstance(profile["skill_priority"], list) or any(not isinstance(v, str) for v in profile["skill_priority"])):
            raise InputError("skill_priority must be a list of actual skill identifiers")
        if "skill_priority" in profile:
            priority = profile["skill_priority"]
            if len(priority) != len(set(priority)):
                raise InputError("skill_priority cannot contain duplicate identifiers")
            if snapshot is not None:
                enabled_skills = {r["skillId"] for r in snapshot.rows("SkillCatalogData")
                                  if str(r.get("enabled", "true")).lower() == "true"}
                if set(priority) - enabled_skills:
                    raise InputError("skill_priority contains a skill absent from the enabled snapshot catalog")
        if "equipment_policy" in profile:
            equipment = _object(profile["equipment_policy"], "equipment_policy",
                                {"mode", "same_weapon_family", "stat_weights"})
            if equipment.get("mode", "HIGHEST_LEVEL_SAME_FAMILY") not in {"HIGHEST_LEVEL_SAME_FAMILY", "STAT_HEURISTIC"}:
                raise InputError("Unknown equipment_policy.mode")
            if "same_weapon_family" in equipment and type(equipment["same_weapon_family"]) is not bool:
                raise InputError("equipment_policy.same_weapon_family must be boolean")
            weights = _object(equipment.get("stat_weights", {}), "equipment_policy.stat_weights")
            for key, value in weights.items():
                _finite(value, f"stat_weights.{key}", -1000000, 1000000)
            if equipment.get("mode") == "STAT_HEURISTIC" and not weights:
                raise InputError("STAT_HEURISTIC requires explicit stat_weights, not a fabricated combat power")
        if "engraving_targets" in profile:
            if not isinstance(profile["engraving_targets"], list) or len(profile["engraving_targets"]) > 100:
                raise InputError("engraving_targets must contain at most 100 explicit socket goals")
            seen_sockets = set()
            for target in profile["engraving_targets"]:
                _object(target, "engraving target", {"character_id", "slot", "socket_index", "option_type", "min_tier", "protect_downgrade"})
                _identifier(target.get("character_id"), "engraving character_id")
                _integer(target.get("socket_index", 1), "socket_index", 1, 3)
                if target.get("slot", "WEAPON") not in {"WEAPON", "ARMOR", "ACCESSORY"}:
                    raise InputError("Unknown engraving equipment slot")
                key = (target["character_id"], target.get("slot", "WEAPON"), target.get("socket_index", 1))
                if key in seen_sockets:
                    raise InputError("Duplicate engraving socket target")
                seen_sockets.add(key)
                if "protect_downgrade" in target and not isinstance(target["protect_downgrade"], bool):
                    raise InputError("protect_downgrade must be boolean")
                if snapshot is not None:
                    ranks = {r["tier"] for r in snapshot.rows("EngravingRuleData")}
                    options = {(r["slot"], r["optionType"]) for r in snapshot.rows("EngravingOptionPoolData") if r.get("enabled") != "false"}
                    if target.get("min_tier") not in ranks or (target.get("slot", "WEAPON"), target.get("option_type")) not in options:
                        raise InputError("Engraving target is not in the actual slot/option/tier catalogs")
        if "purchase_policy" in profile:
            policy = _object(profile["purchase_policy"], "purchase_policy", {"reserve_crystals"})
            _integer(policy.get("reserve_crystals", 0), "reserve_crystals", 0, 1000000000)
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
        if target.get("requirements") is not None:
            raise InputError("Generic target.requirements is not executable; use explicit skill_ids/options and supported conditions")
        if target.get("kind") == "SKILL_BUILD" and "path" not in target:
            if not isinstance(target.get("skill_ids"), list) or not target["skill_ids"]:
                raise InputError("SKILL_BUILD requires a nonempty skill_ids list")
            for skill in target["skill_ids"]:
                if isinstance(skill, str):
                    if not skill:
                        raise InputError("Empty skill identifier")
                else:
                    _object(skill, "skill_ids entry", {"skill_id", "min_mastery", "slot"})
                    if not isinstance(skill.get("skill_id"), str) or not skill["skill_id"]:
                        raise InputError("skill_ids entry requires a nonempty skill_id")
                    if "min_mastery" in skill:
                        _integer(skill["min_mastery"], "skill.min_mastery", 0, 100000)
        if "character_count" in target:
            _integer(target["character_count"], "target.character_count", 1, 30)
        if "sample_count" in target:
            _integer(target["sample_count"], "target.sample_count", 1, 10000)
        if "min_win_rate" in target:
            _finite(target["min_win_rate"], "target.min_win_rate", 0, 1)
        if "mastery_level" in target:
            _integer(target["mastery_level"], "target.mastery_level", 1, 10)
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
        if exchange.get("enabled") and exchange.get("mode") != "SCENARIO_RULE":
            raise InputError("No product energy-exchange entry point is verified; enabled exchange requires SCENARIO_RULE")
    if "ev_model" in source:
        _validate_ev_root(source["ev_model"], known_dungeons)
    if "report_days" in source:
        if not isinstance(source["report_days"], list):
            raise InputError("report_days must be a list")
        for day in source["report_days"]:
            _integer(day, "report_days entry", 1, source["horizon_days"])
    if "runtime" in source:
        config = _object(source["runtime"], "runtime", {"max_commands", "cache_entries", "profile_json_callers", "fast_json", "verify_json",
                                                        "mode", "quality", "kernel_bank", "max_reference_battles",
                                                        "source_recipe_cache"})
        from .fidelity import execution_mode, QUALITIES
        mode = execution_mode(source)
        if "quality" in config and (not isinstance(config["quality"], str) or config["quality"] not in QUALITIES):
            raise InputError("runtime.quality must be PREVIEW or VALIDATED")
        fast_options = {"quality", "kernel_bank", "max_reference_battles", "source_recipe_cache"} & set(config)
        if mode == "EXACT" and fast_options:
            raise InputError("EXACT does not consume battle models or model budgets; remove fast-only options")
        if "kernel_bank" in config and (not isinstance(config["kernel_bank"], str) or not config["kernel_bank"].strip()):
            raise InputError("runtime.kernel_bank must be a nonempty frozen bank path")
        if "max_reference_battles" in config:
            _integer(config["max_reference_battles"], "runtime.max_reference_battles", 0, 100000)
        if "max_commands" in config:
            _integer(config["max_commands"], "runtime.max_commands", 1, 4096)
        if "cache_entries" in config:
            _integer(config["cache_entries"], "runtime.cache_entries", 1, 100000)
        for option in ("profile_json_callers", "fast_json", "verify_json", "source_recipe_cache"):
            if option in config and type(config[option]) is not bool:
                raise InputError(f"runtime.{option} must be boolean")
        if config.get("verify_json") and not config.get("fast_json"):
            raise InputError("runtime.verify_json requires runtime.fast_json")
    canonical(source)  # Also rejects non-JSON objects and nested non-finite numbers.
    return source


def scenario_hash(scenario: dict) -> str:
    return digest(canonical(scenario).encode("utf-8"))
