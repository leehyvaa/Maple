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
    full_component = _resource_xp(pre_resources, resource_weights) + sum(
        _item_xp(item, equipment_exp, grade_exp) for item in pre_items if isinstance(item, dict))
    return {
        "actual_xp": actual_xp,
        "post_retention_resource_item_xp": post_component,
        "non_retention_component": residual,
        "full_retention_resource_item_xp": full_component,
        "safe_exit_xp": full_component + residual,
        "retained_bp": xp_sources.get("retainedBp"),
        "ungraded_skill_stones": sum(int(item.get("quantity", 1) or 0) for item in pre_items
                                      if isinstance(item, dict) and item.get("kind") == "SKILL_STONE"
                                      and not str(item.get("grade", ""))),
    }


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
    rows = []
    for job, event in _iter_reference_expeditions(reference):
        details = event.get("details") if isinstance(event.get("details"), dict) else {}
        terminal = details.get("terminal") if isinstance(details.get("terminal"), dict) else {}
        estimate = estimate_safe_xp(terminal, resource_weights=resource_weights,
                                    equipment_exp=equipment_exp, grade_exp=grade_exp)
        expected = safe_escape_probability * estimate["safe_exit_xp"] + (1.0 - safe_escape_probability) * estimate["actual_xp"]
        rows.append({
            "job_id": job["job_id"], "profile_id": job["profile_id"], "replica": job["replica"],
            "exit_code": terminal.get("exitCode"), "monster_battles": terminal.get("playerMonsterBattleCount"),
            "monster_kills": terminal.get("playerMonsterKills"),
            "reward_eligible_kills": terminal.get("playerRewardEligibleMonsterKills"),
            "repeat_kills": terminal.get("playerRepeatMonsterKills"),
            **estimate, "expected_xp_80_safe": expected,
        })
    if not rows:
        raise InputError("Reference cohort has no completed expedition settlements")
    return rows


def _windows_for_day(profile: dict[str, Any], day: int, start_utc_ms: int) -> list[dict[str, Any]]:
    if day in set(profile.get("absent_days", [])):
        return []
    # Calendar start is already an explicit scenario assumption; weekend windows
    # are retained when authored, otherwise use the normal daily windows.
    weekday = datetime.fromtimestamp((start_utc_ms + day * DAY_MS) / 1000,
                                     tz=timezone.utc).weekday()
    if weekday >= 5 and profile.get("weekend_login_windows") is not None:
        return profile["weekend_login_windows"]
    return profile["login_windows"]


def project_profile(snapshot: CatalogSnapshot, scenario: dict[str, Any], profile: dict[str, Any],
                    reference_rows: list[dict[str, Any]], safe_escape_probability: float) -> dict[str, Any]:
    samples = [row for row in reference_rows if row["profile_id"] == profile["id"]]
    if not samples:
        raise InputError(f"No reference expeditions for profile {profile['id']}")
    mean_xp = sum(float(row["expected_xp_80_safe"]) for row in samples) / len(samples)
    mean_safe_xp = sum(float(row["safe_exit_xp"]) for row in samples) / len(samples)
    mean_actual_xp = sum(float(row["actual_xp"]) for row in samples) / len(samples)
    mean_kills = sum(float(row.get("monster_kills") or 0) for row in samples) / len(samples)
    mean_battles = sum(float(row.get("monster_battles") or 0) for row in samples) / len(samples)
    mean_ungraded_stones = sum(float(row.get("ungraded_skill_stones") or 0) for row in samples) / len(samples)

    level_curve = _level_curve(snapshot)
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
    char_level, char_exp = 1, 0.0
    run_count = 0
    milestones: dict[str, Any] = {"level2": None, "level5": None, "level9": None, "level10": None}
    account_level_energy_total = 0
    rows = []
    for day in range(int(scenario["horizon_days"])):
        for window in _windows_for_day(profile, day, start_ms):
            window_start = start_ms + day * DAY_MS + int(window["start_minute"]) * MINUTE_MS
            window_end = window_start + int(window["duration_minutes"]) * MINUTE_MS
            current_time = window_start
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
            while current_time + run_ms <= window_end:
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
                if energy < energy_cost:
                    break
                before_energy = energy
                energy -= energy_cost
                run_count += 1

                # Expected-value content sizing: every participating starter member
                # receives the same expected settlement XP.  No injury downtime is
                # injected; that is deliberately outside this competent-player model.
                char_exp += mean_xp
                while char_level < 10 and char_exp + 1e-9 >= level_curve[char_level]:
                    char_exp -= level_curve[char_level]
                    char_level += 1
                    key = f"level{char_level}"
                    if key in milestones and milestones[key] is None:
                        milestones[key] = {"run": run_count, "day": day + 1,
                                           "time_ms": current_time + run_ms}
                if char_level >= 10:
                    char_exp = 0.0

                before_account = account_level
                account_xp += account_xp_award
                while account_xp >= account_level * account_step:
                    account_xp -= account_level * account_step
                    account_level += 1
                level_gain = account_level - before_account
                granted = level_gain * 100
                if granted:
                    energy += granted
                    account_level_energy_total += granted
                    if energy >= energy_cap:
                        recharge_credit_ms = 0

                rows.append({
                    "profile_id": profile["id"], "run": run_count, "day": day + 1,
                    "time_ms": current_time + run_ms, "expected_character_xp": mean_xp,
                    "character_level": char_level, "character_exp": round(char_exp, 6),
                    "energy_before": before_energy, "energy_after": energy,
                    "expedition_level": account_level, "expedition_xp": account_xp,
                    "level_energy_granted": granted,
                })
                current_time += run_ms
                previous_time = current_time

    return {
        "profile_id": profile["id"], "reference_run_count": len(samples),
        "safe_escape_probability": safe_escape_probability,
        "mean_observed_failure_xp": mean_actual_xp, "mean_safe_exit_xp": mean_safe_xp,
        "mean_expected_xp_per_run": mean_xp, "mean_monster_battles": mean_battles,
        "mean_monster_kills": mean_kills, "projected_runs": run_count,
        "mean_ungraded_skill_stones": mean_ungraded_stones,
        "final_character_level": char_level, "final_character_exp": round(char_exp, 6),
        "first_level2": milestones["level2"], "first_level5": milestones["level5"],
        "first_level9": milestones["level9"], "first_level10": milestones["level10"],
        "final_expedition_level": account_level, "final_expedition_xp": account_xp,
        "final_energy": energy, "level_energy_granted_total": account_level_energy_total,
        "promotion_projection": "NOT_MODELLED_REQUIRES_MULTI_DUNGEON_MATERIAL_AND_JOB_SCHEDULE",
        "run_rows": rows,
    }


def run_good_player_model(snapshot: CatalogSnapshot, scenario_source: dict[str, Any], reference: Path,
                          output: Path, safe_escape_probability: float = 0.8) -> dict[str, Any]:
    if not math.isfinite(safe_escape_probability) or not 0 <= safe_escape_probability <= 1:
        raise InputError("safe_escape_probability must be within 0..1")
    scenario = validate_scenario(scenario_source, snapshot)
    snapshot.verify()
    reference_rows = build_reference_rows(snapshot, reference, safe_escape_probability)
    profiles = [project_profile(snapshot, scenario, profile, reference_rows, safe_escape_probability)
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
            "Skill stones whose carried item grade is empty use the product's lowest settlement-grade fallback (LOW, currently 60 XP).",
            "Promotion timing is not projected because PROMOTE_1 requires multi-theme materials and a facility job schedule.",
        ],
        "profiles": [{k: v for k, v in row.items() if k != "run_rows"} for row in profiles],
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "good_player_report.json", report)
    write_csv(output / "reference_runs.csv", reference_rows)
    write_csv(output / "profile_summary.csv", report["profiles"])
    write_csv(output / "progression_timeline.csv", [run for profile in profiles for run in profile["run_rows"]])
    return report
