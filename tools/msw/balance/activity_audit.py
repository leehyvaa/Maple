"""Bounded-memory audit of committed cohort activity and progression evidence.

The audit consumes only committed cohort shards.  It reuses the cohort commit
hash/sequence validators, streams event and resource-flow files, and never turns
an incomplete/error account's last observation into a normal final outcome.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
from typing import Any

from .account_simulator import _all_characters
from .catalog_snapshot import InputError, read_json, write_json
from .cohort_runner import file_hash, iter_account_events, verify_commit


DAY_MS = 86_400_000
COUNTER_LIMIT = 256
SAMPLE_LIMIT = 8
SCENARIO_ONLY_ACTIONS = frozenset({"INITIAL_PROFILE", "ENERGY_EXCHANGE"})
SUCCESS_STATUSES = frozenset({"OK", "COMPLETE", "SUCCESS"})
HOST_ERROR_STATUSES = frozenset({"ERROR_HOST_BOUNDARY", "ERROR", "UNSUPPORTED"})
NONTERMINAL_STATUSES = frozenset({"PAUSED_ONLINE_WINDOW", "RUNNING", "PENDING"})
MODEL_LEVEL_ORDER = {
    "EXACT_HOST": 0,
    "VALIDATED_APPROXIMATION": 1,
    "PREVIEW": 2,
    "OUT_OF_COVERAGE": 3,
}


class _BoundedCounter:
    def __init__(self, limit: int = COUNTER_LIMIT) -> None:
        self.limit = limit
        self.values: dict[str, int] = {}
        self.overflow_events = 0

    def add(self, key: Any, amount: int = 1) -> None:
        name = str(key if key not in (None, "") else "UNKNOWN")
        if name in self.values:
            self.values[name] += int(amount)
        elif len(self.values) < self.limit:
            self.values[name] = int(amount)
        else:
            self.overflow_events += int(amount)

    def export(self) -> dict[str, Any]:
        result: dict[str, Any] = dict(sorted(self.values.items()))
        if self.overflow_events:
            result["__overflow_events__"] = self.overflow_events
        return result


class _BoundedTotals:
    def __init__(self, limit: int = COUNTER_LIMIT) -> None:
        self.limit = limit
        self.values: dict[str, float] = {}
        self.overflow_rows = 0

    def add(self, key: Any, amount: Any) -> None:
        if not isinstance(amount, (int, float)) or isinstance(amount, bool):
            return
        name = str(key if key not in (None, "") else "UNKNOWN")
        if name in self.values:
            self.values[name] += amount
        elif len(self.values) < self.limit:
            self.values[name] = amount
        else:
            self.overflow_rows += 1

    def export(self) -> dict[str, Any]:
        result: dict[str, Any] = dict(sorted(self.values.items()))
        if self.overflow_rows:
            result["__overflow_rows__"] = self.overflow_rows
        return result


def _integer(value: Any) -> int | None:
    return value if type(value) is int and value >= 0 else None


def _result_contradicts_completion(result: dict[str, Any]) -> bool:
    status = str(result.get("status", "")).upper()
    return (result.get("ok") is False or result.get("supported") is False
            or result.get("completed") is False
            or status in HOST_ERROR_STATUSES | NONTERMINAL_STATUSES | {"REJECTED"})


def _event_completed(event: dict[str, Any]) -> bool:
    if event.get("delta") != 1:
        return False
    result = (event.get("details") or {}).get("result") or {}
    if not isinstance(result, dict):
        return True
    if _result_contradicts_completion(result):
        return False
    status = str(result.get("status", "")).upper()
    if status == "MODELLED":
        return (result.get("ok") is True and result.get("supported") is True
                and result.get("completed") is True and isinstance(result.get("modelTransition"), dict))
    if result.get("authoritative") is False:
        return False
    return result.get("ok") is True or status in SUCCESS_STATUSES or not result


def _action_completed(event: dict[str, Any]) -> bool:
    if event.get("delta") != 1:
        return False
    result = (event.get("details") or {}).get("result") or {}
    return not isinstance(result, dict) or not _result_contradicts_completion(result)


def _action_is_noop(event: dict[str, Any]) -> bool:
    result = (event.get("details") or {}).get("result") or {}
    if not isinstance(result, dict):
        return False
    if result.get("duplicate") is True:
        return True
    if result.get("statePreserved") is True and result.get("mutated") is not True and result.get("changed") is not True:
        return True
    if "mutated" in result and result.get("mutated") is False:
        return True
    if "changed" in result and result.get("changed") is False:
        return True
    return False


def _meaningful_product_action(action: str, event: dict[str, Any]) -> bool:
    if action in SCENARIO_ONLY_ACTIONS or action.startswith("GET_") or action.startswith("REFRESH_"):
        return False
    return not _action_is_noop(event)


def _day_of(event: dict[str, Any], horizon_days: int | None) -> int | None:
    value = event.get("time_ms")
    if type(value) is not int or value < 0:
        return None
    day = value // DAY_MS
    if horizon_days is not None and day >= horizon_days:
        return None
    return day


def _inventory_item_count(state: dict[str, Any]) -> int | None:
    items = (state.get("inventory") or {}).get("items")
    if isinstance(items, list):
        return len(items)
    if isinstance(items, dict):
        return sum(key != "schemaVersion" and isinstance(value, dict) for key, value in items.items())
    return None


def _character_summary(state: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for character in sorted(_all_characters(state), key=lambda row: str(row.get("characterId", "")))[:SAMPLE_LIMIT]:
        injury = character.get("injury") if isinstance(character.get("injury"), dict) else {}
        equipped = character.get("equipped_item_ids", character.get("equippedItemIds"))
        result.append({
            "character_id": character.get("characterId"),
            "level": character.get("level"),
            "exp": character.get("exp"),
            "promotion": character.get("promotion", character.get("rank")),
            "injury": injury.get("severity"),
            "equipped_count": len(equipped) if isinstance(equipped, dict) else None,
        })
    return result


def _league_summary(state: dict[str, Any]) -> dict[str, Any]:
    league = state.get("league") if isinstance(state.get("league"), dict) else {}
    season = league.get("season") if isinstance(league.get("season"), dict) else {}
    history = season.get("history")
    return {
        "tier_id": season.get("tierId", season.get("tier_id")),
        "current_round": season.get("currentRound", season.get("current_round")),
        "phase": season.get("phase"),
        "history_entries": len(history) if isinstance(history, list) else None,
    }


def _account_is_final(account: dict[str, Any]) -> bool:
    if account.get("status") != "COMPLETE":
        return False
    control = account.get("execution_control") if isinstance(account.get("execution_control"), dict) else {}
    if control.get("host_state_unknown") is True:
        return False
    control_status = str(control.get("status", "RUNNING")).upper()
    if control.get("stopped_at_ms") is not None and control_status not in {"", "RUNNING"}:
        return False
    final_state_status = account.get("final_state_status")
    if final_state_status is not None and final_state_status != "OBSERVED_AT_HORIZON":
        return False
    return True


def _effective_milestones(account: dict[str, Any], target_ids: list[str], *, final: bool) -> dict[str, str]:
    raw = account.get("milestone_status") if isinstance(account.get("milestone_status"), dict) else {}
    result: dict[str, str] = {}
    for target_id in target_ids:
        status = str(raw.get(target_id, "UNKNOWN")).upper()
        if status == "REACHED":
            result[target_id] = "REACHED"
        elif final and status == "CENSORED":
            result[target_id] = "CENSORED"
        else:
            result[target_id] = "UNKNOWN"
    return result


def _final_evidence_level(levels: set[str]) -> str:
    if not levels:
        return "EXACT_HOST"
    return max(levels, key=lambda value: MODEL_LEVEL_ORDER.get(value, MODEL_LEVEL_ORDER["OUT_OF_COVERAGE"]))


def _model_integrity(account: dict[str, Any], methods: _BoundedCounter,
                     levels: set[str]) -> list[str]:
    errors: list[str] = []
    fidelity = account.get("fidelity") if isinstance(account.get("fidelity"), dict) else {}
    event_methods = methods.values
    if event_methods.get("EMPIRICAL_KERNEL", 0) > 0:
        if fidelity.get("conditional_on_model") is not True:
            errors.append("EMPIRICAL_KERNEL_EVENT_WITHOUT_CONDITIONAL_MODEL_FIDELITY")
        if fidelity.get("evidence_level") not in {"PREVIEW", "VALIDATED_APPROXIMATION", "OUT_OF_COVERAGE"}:
            errors.append("EMPIRICAL_KERNEL_EVENT_WITH_EXACT_HOST_ACCOUNT_GRADE")
    observed_level = _final_evidence_level(levels)
    recorded_level = fidelity.get("evidence_level")
    if observed_level in {"PREVIEW", "OUT_OF_COVERAGE"} and recorded_level != observed_level:
        errors.append(f"EVENT_GRADE_{observed_level}_DIFFERS_FROM_ACCOUNT_{recorded_level or 'MISSING'}")
    return errors


def _stream_flows(root: Path, descriptor: dict[str, Any]) -> dict[str, Any]:
    verify_commit(root, descriptor)
    directory = root / descriptor["directory"]
    ledger = descriptor.get("files") or {}
    path = directory / "resource_flows.jsonl.gz"
    if "resource_flows.jsonl.gz" not in ledger:
        raise InputError("Committed cohort resource-flow artifact is missing from descriptor")
    resources = _BoundedTotals()
    reason_rows = _BoundedCounter()
    reason_resources = _BoundedTotals()
    rows = 0
    bases = _BoundedCounter(16)
    try:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise InputError("Committed cohort resource-flow row is not an object")
                rows += 1
                amount = row.get("delta")
                resource = row.get("resource_id")
                reason = row.get("reason")
                resources.add(resource, amount)
                reason_rows.add(reason)
                reason_resources.add(f"{reason if reason not in (None, '') else 'UNKNOWN'}|{resource if resource not in (None, '') else 'UNKNOWN'}", amount)
                bases.add(row.get("basis"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InputError(f"Cannot read committed resource-flow stream: {exc}") from exc
    return {
        "rows": rows,
        "net_by_resource": resources.export(),
        "flow_row_counts_by_reason": reason_rows.export(),
        "net_by_reason_and_resource": reason_resources.export(),
        "basis_counts": bases.export(),
    }


def _audit_account(root: Path, descriptor: dict[str, Any], target_ids: list[str],
                   horizon_days: int | None) -> dict[str, Any]:
    verify_commit(root, descriptor)
    account = read_json(root / descriptor["directory"] / "account.json")
    actions = _BoundedCounter()
    completed_actions = _BoundedCounter()
    policy_blocked = _BoundedCounter()
    host_unsupported = _BoundedCounter()
    supported_rejections = _BoundedCounter()
    gameplay_failures = _BoundedCounter()
    execution_stops = _BoundedCounter()
    injury_transitions = _BoundedCounter()
    growth_changes = _BoundedCounter()
    model_methods = _BoundedCounter(32)
    model_levels: set[str] = set()
    action_active_days: set[int] = set()
    meaningful_action_days: set[int] = set()
    gameplay_days: set[int] = set()
    event_count = 0
    expedition_completed = 0
    league_completed = 0
    expedition_attempts = 0
    league_attempts = 0
    heal_start = {"requested": 0, "completed": 0}
    lifecycle_refresh = {"requested": 0, "completed": 0}
    heal_claim = {"requested": 0, "completed": 0}
    promotion_claim_completed = 0
    heal_ready = 0
    lifecycle_ready_unclassified = 0
    lifecycle_kind_by_root: dict[str, str] = {}
    action_noop_or_duplicate = _BoundedCounter()
    completion_anomalies = _BoundedCounter()

    for event in iter_account_events(root, descriptor):
        event_count += 1
        kind = str(event.get("kind", ""))
        details = event.get("details") if isinstance(event.get("details"), dict) else {}
        result = details.get("result") if isinstance(details.get("result"), dict) else {}
        day = _day_of(event, horizon_days)
        if kind == "ACTION":
            action = str(details.get("action", "UNKNOWN_ACTION"))
            actions.add(action)
            completed = _action_completed(event)
            if event.get("delta") == 1 and not completed:
                completion_anomalies.add(f"ACTION:{action}:DELTA1_CONTRADICTS_RESULT")
            if completed:
                completed_actions.add(action)
                if day is not None:
                    action_active_days.add(day)
                    if _meaningful_product_action(action, event):
                        meaningful_action_days.add(day)
                if _action_is_noop(event):
                    action_noop_or_duplicate.add(action)
            if action == "START_HEAL":
                heal_start["requested"] += 1
                heal_start["completed"] += int(completed)
            elif action == "GET_LIFECYCLE":
                lifecycle_refresh["requested"] += 1
                lifecycle_refresh["completed"] += int(completed)
            elif action == "CLAIM_LIFECYCLE_JOB" and str(event.get("domain", "")) == "heal":
                heal_claim["requested"] += 1
                heal_claim["completed"] += int(completed)
            if action == "CLAIM_LIFECYCLE_JOB" and str(event.get("domain", "")) == "promotion" and completed:
                promotion_claim_completed += 1
            status = str(result.get("status", "")).upper()
            unsupported = (event.get("source") == "runtime_adapter:unsupported"
                           or result.get("supported") is False or status in HOST_ERROR_STATUSES)
            if unsupported:
                host_unsupported.add(f"{action}:{result.get('code', status or event.get('reason', 'UNKNOWN'))}")
            elif not completed and (result.get("ok") is False or status == "REJECTED"):
                supported_rejections.add(f"{action}:{result.get('code', status or event.get('reason', 'UNKNOWN'))}")
        if kind in {"DELAY", "BLOCKED"}:
            policy_blocked.add(event.get("reason"))
        elif kind == "UNSUPPORTED":
            host_unsupported.add(event.get("reason"))
        elif kind == "EXECUTION_STOP":
            execution_stops.add(event.get("reason"))
        if kind in {"EXPEDITION", "LEAGUE_MATCH"}:
            if kind == "EXPEDITION":
                expedition_attempts += 1
            else:
                league_attempts += 1
            completed = event.get("delta") == 1 and _event_completed(event)
            if event.get("delta") == 1 and not completed:
                completion_anomalies.add(f"{kind}:DELTA1_CONTRADICTS_RESULT")
            if not completed:
                failure_reason = result.get("code", result.get("status", event.get("reason", "UNKNOWN")))
                gameplay_failures.add(f"{kind}:{failure_reason}")
            if completed and day is not None:
                gameplay_days.add(day)
            if kind == "EXPEDITION":
                expedition_completed += int(completed)
            else:
                league_completed += int(completed)
            transition = result.get("modelTransition") if isinstance(result.get("modelTransition"), dict) else None
            if transition is not None:
                model_methods.add(transition.get("outcome_method", "UNKNOWN"))
                level = str(transition.get("evidence_level", "OUT_OF_COVERAGE"))
                model_levels.add(level if level in MODEL_LEVEL_ORDER else "OUT_OF_COVERAGE")
        if kind == "STATE_DELTA":
            path = str(event.get("resource_id", ""))
            reason = str(event.get("reason", ""))
            before, after = details.get("before"), details.get("after")
            if path.endswith(".injury.severity") and before != after:
                injury_transitions.add(f"{before}->{after}")
            if path.endswith(".level") and before != after and "characters.characters." in path:
                growth_changes.add("CHARACTER_LEVEL")
            if path.endswith(".promotion") and before != after and "characters.characters." in path:
                growth_changes.add("CHARACTER_PROMOTION")
            if ".skillSlots." in path and before != after:
                growth_changes.add("SKILL_SLOT")
            if reason == "GET_LIFECYCLE":
                tokens = path.split(".")
                root_key = ".".join(tokens[:-1]) if tokens else path
                leaf = tokens[-1] if tokens else ""
                if leaf in {"kind", "jobKind", "job_kind"} and isinstance(after, str):
                    if root_key in lifecycle_kind_by_root or len(lifecycle_kind_by_root) < COUNTER_LIMIT:
                        lifecycle_kind_by_root[root_key] = after.upper()
                if leaf == "state" and str(after).upper() == "READY":
                    job_kind = lifecycle_kind_by_root.get(root_key, "")
                    if job_kind in {"HEAL_LIGHT", "HEAL_HEAVY"}:
                        heal_ready += 1
                    else:
                        lifecycle_ready_unclassified += 1

    metrics = account.get("metrics") if isinstance(account.get("metrics"), dict) else {}
    descriptor_run = _integer(descriptor.get("completed_runs"))
    descriptor_league = _integer(descriptor.get("league_matches_completed"))
    integrity_errors = _model_integrity(account, model_methods, model_levels)
    integrity_errors.extend(completion_anomalies.values)
    if event_count != descriptor.get("event_count"):
        integrity_errors.append("EVENT_COUNT_MISMATCH")
    if descriptor_run is not None and descriptor_run != expedition_completed:
        integrity_errors.append("EXPEDITION_COMPLETION_COUNT_MISMATCH")
    if descriptor_league is not None and descriptor_league != league_completed:
        integrity_errors.append("LEAGUE_COMPLETION_COUNT_MISMATCH")

    battle = ((descriptor.get("performance") or {}).get("battle_statistics") or {})
    battle_counts = {key: _integer(battle.get(key)) for key in ("requests", "reference_battles", "model_battles")}
    if all(value is not None for value in battle_counts.values()):
        if battle_counts["reference_battles"] + battle_counts["model_battles"] > battle_counts["requests"]:
            integrity_errors.append("BATTLE_COMPONENT_COUNTS_EXCEED_REQUESTS")
        if model_methods.values.get("EMPIRICAL_KERNEL", 0) > 0 and battle_counts["model_battles"] == 0:
            integrity_errors.append("MODEL_TRANSITION_WITH_ZERO_MODEL_BATTLE_COUNT")

    ledger = account.get("resource_ledger") if isinstance(account.get("resource_ledger"), dict) else {}
    account_status = str(account.get("status", descriptor.get("status", "UNKNOWN")))
    final = _account_is_final(account) and descriptor.get("status") == "COMPLETE"
    initial_state = account.get("initial_state") if isinstance(account.get("initial_state"), dict) else {}
    final_state = account.get("final_state") if isinstance(account.get("final_state"), dict) else {}
    observed_days = len(account.get("daily") or []) if isinstance(account.get("daily"), list) else 0
    return {
        "status": account_status,
        "resource_ledger": {
            "observed_status": ledger.get("status", "MISSING"),
            "finality": "FINAL_COMPLETE_ACCOUNT" if final else "NON_FINAL_ACCOUNT_DO_NOT_INTERPRET_AS_PASS",
        },
        "event_count": event_count,
        "observation_days": observed_days,
        "days_with_completed_action": len(action_active_days),
        "days_with_meaningful_activity": len(meaningful_action_days | gameplay_days),
        "days_with_meaningful_product_action": len(meaningful_action_days),
        "days_with_gameplay_completion": len(gameplay_days),
        "inactive_observation_days": max(0, observed_days - len(meaningful_action_days | gameplay_days)),
        "action_requests": actions.export(),
        "action_completions": completed_actions.export(),
        "action_completed_but_noop_or_duplicate": action_noop_or_duplicate.export(),
        "completed_expeditions": expedition_completed,
        "completed_league_matches": league_completed,
        "expedition_attempts": expedition_attempts,
        "league_match_attempts": league_attempts,
        "growth": {
            "state_change_counts": growth_changes.export(),
            "level_up_action_completions": completed_actions.values.get("RESOLVE_LEVEL_UP", 0),
            "skill_choice_action_completions": completed_actions.values.get("RESOLVE_SKILL_CHOICE", 0),
            "promotion_start_completions": completed_actions.values.get("START_PROMOTION", 0),
            "promotion_claim_completions": promotion_claim_completed,
        },
        "healing": {
            "start": heal_start,
            "lifecycle_refresh": lifecycle_refresh,
            "ready": {
                "observation_status": (
                    "OBSERVED_STATE_TRANSITION" if heal_ready or lifecycle_ready_unclassified
                    else "NOT_OBSERVED_AFTER_HEAL_START" if heal_start["requested"]
                    else "REFRESH_OBSERVED_WITHOUT_READY_STATE_DELTA" if lifecycle_refresh["requested"]
                    else "NOT_REQUESTED"
                ),
                "confirmed_heal_transitions": (
                    heal_ready if heal_ready or lifecycle_ready_unclassified or not heal_start["requested"] else None
                ),
                "unclassified_ready_transitions": lifecycle_ready_unclassified,
                "basis": "STATE_DELTA_GET_LIFECYCLE_ONLY_NO_READY_INFERENCE_FROM_REFRESH_SUCCESS",
            },
            "claim": heal_claim,
        },
        "injury_transitions": injury_transitions.export(),
        "policy_blocked": policy_blocked.export(),
        "host_unsupported_or_boundary_error": host_unsupported.export(),
        "supported_action_rejections": supported_rejections.export(),
        "gameplay_failures": gameplay_failures.export(),
        "execution_stops": execution_stops.export(),
        "equipment": {
            "initial_inventory_items": _inventory_item_count(initial_state),
            "final_inventory_items_observed": _inventory_item_count(final_state),
            "finality": "FINAL" if final else "LAST_OBSERVED_NON_FINAL",
        },
        "characters": {
            "initial": _character_summary(initial_state),
            "final_observed": _character_summary(final_state),
            "finality": "FINAL" if final else "LAST_OBSERVED_NON_FINAL",
        },
        "league": {
            "final_observed": _league_summary(final_state),
            "finality": "FINAL" if final else "LAST_OBSERVED_NON_FINAL",
        },
        "resources": _stream_flows(root, descriptor),
        "milestone_status_recorded": dict(account.get("milestone_status") or {}),
        "milestone_status_effective": _effective_milestones(account, target_ids, final=final),
        "battle_counts": {
            "requests": battle_counts["requests"],
            "source_reference_battles": battle_counts["reference_battles"],
            "model_battles": battle_counts["model_battles"],
            "note": "model_battles is the recorded FastRuntimeAdapter execution counter and can include exact-cache reuse; it is not an independent model sample count.",
        },
        "model_transition_evidence": {
            "outcome_methods": model_methods.export(),
            "evidence_levels": sorted(model_levels),
            "account_fidelity": account.get("fidelity"),
        },
        "metric_crosscheck": {
            "account_completed_runs": metrics.get("completed_runs"),
            "descriptor_completed_runs": descriptor_run,
            "account_league_matches_completed": metrics.get("league_matches_completed"),
            "descriptor_league_matches_completed": descriptor_league,
        },
        "integrity_errors": integrity_errors,
        "final_state_status": account.get("final_state_status"),
        "execution_control": account.get("execution_control"),
        "semantic_sha256": descriptor.get("semantic_sha256"),
    }


def _merge_counter(destination: _BoundedCounter, values: dict[str, Any]) -> None:
    for key, value in values.items():
        if key != "__overflow_events__" and type(value) is int:
            destination.add(key, value)
    overflow = values.get("__overflow_events__")
    if type(overflow) is int:
        destination.overflow_events += overflow


def audit_cohort(root: Path) -> dict[str, Any]:
    root = Path(root).resolve()
    manifest_path = root / "cohort_manifest.json"
    manifest = read_json(manifest_path)
    scenario = manifest.get("scenario") if isinstance(manifest.get("scenario"), dict) else read_json(root / "scenario.json")
    targets = scenario.get("targets") if isinstance(scenario.get("targets"), list) else []
    target_ids = [str(row.get("id")) for row in targets if isinstance(row, dict) and row.get("id")]
    horizon_days = scenario.get("horizon_days") if type(scenario.get("horizon_days")) is int else None
    jobs = manifest.get("jobs") if isinstance(manifest.get("jobs"), list) else []
    committed = manifest.get("committed") if isinstance(manifest.get("committed"), dict) else {}

    profile_accumulators: dict[str, dict[str, Any]] = {}
    integrity_errors: list[str] = []
    # Intact account shards cannot restore a cohort whose frozen tool/bank
    # inputs changed while it ran. Keep its observations for diagnosis only.
    if manifest.get("status") == "INVALIDATED_INPUT_CHANGED_DURING_EXECUTION":
        integrity_errors.append("INVALIDATED_INPUT_CHANGED_DURING_EXECUTION")
    integrity_error_overflow = 0
    planned = 0
    complete = 0
    incomplete_or_error = 0
    total_battles = {"requests": 0, "source_reference_battles": 0, "model_battles": 0}
    battle_counts_known = True

    def profile_for(profile_id: str) -> dict[str, Any]:
        if profile_id not in profile_accumulators:
            profile_accumulators[profile_id] = {
                "profile_id": profile_id,
                "planned_accounts": 0,
                "complete_accounts": 0,
                "incomplete_or_error_accounts": 0,
                "observation_account_days": 0,
                "active_account_days": 0,
                "completed_action_account_days": 0,
                "product_action_account_days": 0,
                "gameplay_completion_account_days": 0,
                "inactive_observation_account_days": 0,
                "completed_expeditions": 0,
                "completed_league_matches": 0,
                "expedition_attempts": 0,
                "league_match_attempts": 0,
                "action_requests_counter": _BoundedCounter(),
                "action_completions_counter": _BoundedCounter(),
                "policy_blocked_counter": _BoundedCounter(),
                "host_unsupported_counter": _BoundedCounter(),
                "supported_rejections_counter": _BoundedCounter(),
                "gameplay_failures_counter": _BoundedCounter(),
                "milestone_status_counter": defaultdict(_BoundedCounter),
                "battle_counts": {"requests": 0, "source_reference_battles": 0, "model_battles": 0},
                "battle_counts_known": True,
                "account_samples": [],
            }
        return profile_accumulators[profile_id]

    for job in jobs:
        if not isinstance(job, dict):
            continue
        planned += 1
        profile_id = str(job.get("profile_id", "UNKNOWN_PROFILE"))
        profile = profile_for(profile_id)
        profile["planned_accounts"] += 1
        descriptor = committed.get(job.get("job_id"))
        if not isinstance(descriptor, dict) or not descriptor.get("directory"):
            incomplete_or_error += 1
            profile["incomplete_or_error_accounts"] += 1
            error_status = str((descriptor or {}).get("status", "NOT_RUN"))
            sample = {
                "job_id": job.get("job_id"),
                "profile_id": profile_id,
                "status": error_status,
                "population_outcome": (descriptor or {}).get("population_outcome", "UNKNOWN_NOT_CENSORED"),
                "resource_ledger": {"observed_status": "UNAVAILABLE", "finality": "NO_COMMITTED_ACCOUNT_ARTIFACT"},
                "milestone_status_effective": {target_id: "UNKNOWN" for target_id in target_ids},
                "integrity_errors": [],
            }
            if len(profile["account_samples"]) < SAMPLE_LIMIT:
                profile["account_samples"].append(sample)
            for target_id in target_ids:
                profile["milestone_status_counter"][target_id].add("UNKNOWN")
            continue

        account = _audit_account(root, descriptor, target_ids, horizon_days)
        account["job_id"] = job.get("job_id")
        account["profile_id"] = profile_id
        is_complete = (account["resource_ledger"]["finality"] == "FINAL_COMPLETE_ACCOUNT"
                       and account["resource_ledger"]["observed_status"] in {"PASS", "NO_FINANCIAL_OBSERVATIONS"})
        if is_complete:
            complete += 1
            profile["complete_accounts"] += 1
        else:
            incomplete_or_error += 1
            profile["incomplete_or_error_accounts"] += 1
        profile["observation_account_days"] += account["observation_days"]
        profile["active_account_days"] += account["days_with_meaningful_activity"]
        profile["completed_action_account_days"] += account["days_with_completed_action"]
        profile["product_action_account_days"] += account["days_with_meaningful_product_action"]
        profile["gameplay_completion_account_days"] += account["days_with_gameplay_completion"]
        profile["inactive_observation_account_days"] += account["inactive_observation_days"]
        profile["completed_expeditions"] += account["completed_expeditions"]
        profile["completed_league_matches"] += account["completed_league_matches"]
        profile["expedition_attempts"] += account["expedition_attempts"]
        profile["league_match_attempts"] += account["league_match_attempts"]
        _merge_counter(profile["action_requests_counter"], account["action_requests"])
        _merge_counter(profile["action_completions_counter"], account["action_completions"])
        _merge_counter(profile["policy_blocked_counter"], account["policy_blocked"])
        _merge_counter(profile["host_unsupported_counter"], account["host_unsupported_or_boundary_error"])
        _merge_counter(profile["supported_rejections_counter"], account["supported_action_rejections"])
        _merge_counter(profile["gameplay_failures_counter"], account["gameplay_failures"])
        for target_id, status in account["milestone_status_effective"].items():
            profile["milestone_status_counter"][target_id].add(status)
        if account["integrity_errors"]:
            for error in account["integrity_errors"]:
                qualified = f"{job.get('job_id')}:{error}"
                if len(integrity_errors) < COUNTER_LIMIT:
                    integrity_errors.append(qualified)
                else:
                    integrity_error_overflow += 1
        for key in total_battles:
            value = account["battle_counts"].get(key)
            if value is None:
                battle_counts_known = False
                profile["battle_counts_known"] = False
            else:
                total_battles[key] += value
                profile["battle_counts"][key] += value
        if len(profile["account_samples"]) < SAMPLE_LIMIT:
            profile["account_samples"].append(account)

    profiles = []
    for profile_id in sorted(profile_accumulators):
        row = profile_accumulators[profile_id]
        row["action_requests"] = row.pop("action_requests_counter").export()
        row["action_completions"] = row.pop("action_completions_counter").export()
        row["policy_blocked"] = row.pop("policy_blocked_counter").export()
        row["host_unsupported_or_boundary_error"] = row.pop("host_unsupported_counter").export()
        row["supported_action_rejections"] = row.pop("supported_rejections_counter").export()
        row["gameplay_failures"] = row.pop("gameplay_failures_counter").export()
        row["milestone_status"] = {
            target_id: counter.export() for target_id, counter in sorted(row.pop("milestone_status_counter").items())
        }
        if not row.pop("battle_counts_known"):
            row["battle_counts"]["status"] = "PARTIALLY_UNKNOWN_NOT_ZERO"
        else:
            row["battle_counts"]["status"] = "OBSERVED"
        profiles.append(row)

    if integrity_errors:
        status = "INVALID_EVIDENCE_INTEGRITY"
    elif planned == 0 or incomplete_or_error or complete != planned:
        status = "INCOMPLETE_OR_ERROR_EVIDENCE_AUDIT"
    else:
        status = "COMPLETE_EVIDENCE_AUDIT"
    if not battle_counts_known:
        total_battles["status"] = "PARTIALLY_UNKNOWN_NOT_ZERO"
    else:
        total_battles["status"] = "OBSERVED"
    return {
        "schema_version": 1,
        "status": status,
        "scope": "READ_ONLY_COMMITTED_COHORT_ACTIVITY_AUDIT",
        "source": {
            "cohort": root.name,
            "cohort_manifest_sha256": file_hash(manifest_path),
            "activity_audit_source_sha256": file_hash(Path(__file__)),
            "cohort_status": manifest.get("status"),
            "horizon_days": horizon_days,
        },
        "population": {
            "planned_accounts": planned,
            "complete_accounts": complete,
            "incomplete_or_error_accounts": incomplete_or_error,
        },
        "throughput_semantics": {
            "observation_days_are_not_activity": True,
            "completed_action_days_definition": "day containing a normalized successful ACTION event including declared scenario actions",
            "active_account_days_definition": "day containing completed gameplay or a state-changing product action; reads, refreshes, setup, declared energy exchange, duplicates, and preserved-state no-ops do not qualify",
            "gameplay_completion_days_definition": "day containing completed EXPEDITION or LEAGUE_MATCH",
            "product_action_days_exclude": sorted(SCENARIO_ONLY_ACTIONS),
            "battle_counts_are_execution_work_not_gameplay_throughput": True,
        },
        "battle_counts": total_battles,
        "integrity_errors": integrity_errors,
        "integrity_error_overflow": integrity_error_overflow,
        "profiles": profiles,
    }


def _validated_output_path(cohort: Path, output: Path) -> Path:
    cohort = cohort.resolve()
    destination = output.resolve()
    if destination == cohort or cohort in destination.parents:
        raise InputError("Audit output must be outside the source cohort directory")
    if destination.exists():
        raise InputError("Audit output already exists; refusing to overwrite evidence")
    return destination


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", type=Path, help="Existing cohort output directory (read only).")
    parser.add_argument("--output", type=Path, required=True, help="JSON audit destination outside the source cohort.")
    args = parser.parse_args(argv)
    try:
        destination = _validated_output_path(args.cohort, args.output)
        result = audit_cohort(args.cohort)
        write_json(destination, result)
    except InputError as exc:
        print(json.dumps({"status": "INPUT_ERROR", "detail": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({
        "status": result["status"],
        "planned_accounts": result["population"]["planned_accounts"],
        "complete_accounts": result["population"]["complete_accounts"],
        "battle_counts": result["battle_counts"],
    }, ensure_ascii=False))
    return 0 if result["status"] == "COMPLETE_EVIDENCE_AUDIT" else 4


if __name__ == "__main__":
    raise SystemExit(main())
