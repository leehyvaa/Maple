"""Evidence contracts for analysis execution, never gameplay authority overrides.

An empirical battle can feed an original settlement.  The settlement's accounting
does not turn that battle into an observed source outcome.  These contracts keep
those two properties separate, including after subsequent growth actions.
"""
from __future__ import annotations

import copy
from typing import Any

try:
    from .catalog_snapshot import InputError, canonical, digest
except ImportError:  # Existing direct-file test imports.
    from catalog_snapshot import InputError, canonical, digest

MODES = frozenset({"EXACT", "HYBRID", "BULK_FAST"})
QUALITIES = frozenset({"PREVIEW", "VALIDATED"})
OUTCOME_METHODS = frozenset({"EXACT_SOURCE", "EXACT_CACHE", "EMPIRICAL_KERNEL"})
EVIDENCE_LEVELS = frozenset({"EXACT_HOST", "PREVIEW", "VALIDATED_APPROXIMATION", "OUT_OF_COVERAGE"})
MODEL_STOP_STATUSES = frozenset({"MODEL_COVERAGE_INCOMPLETE", "BUDGET_EXHAUSTED", "ERROR_MODEL_BOUNDARY"})


def execution_mode(scenario: dict[str, Any]) -> str:
    mode = (scenario.get("runtime") or {}).get("mode", "EXACT")
    if not isinstance(mode, str) or mode not in MODES:
        raise InputError("runtime.mode must be EXACT, HYBRID or BULK_FAST")
    return mode


def seal_manifest(value: dict[str, Any]) -> dict[str, Any]:
    """Bind the complete final manifest, excluding only its own digest field."""
    result = copy.deepcopy(value)
    result.pop("execution_manifest_hash", None)
    result["execution_manifest_hash"] = digest(canonical(result).encode("utf-8"))
    return result


def model_completed(result: Any) -> bool:
    """Accept only the explicit conditional-analysis completion contract.

    This deliberately does not change the existing authoritative completion
    predicate, and never accepts an unsupported/failed source action.
    """
    if not isinstance(result, dict) or not (
        result.get("ok") is True and result.get("supported") is True
        and result.get("completed") is True and result.get("authoritative") is False
        and result.get("status") == "MODELLED"
    ):
        return False
    transition = result.get("modelTransition")
    if not isinstance(transition, dict) or type(transition.get("schema_version")) is not int:
        return False
    if any(not isinstance(transition.get(key), str) for key in ("kind", "accounting_method", "outcome_method", "evidence_level")):
        return False
    if not (transition["schema_version"] == 1 and transition.get("kind") == "BATTLE_KERNEL"
            and transition.get("accounting_method") == "AUTHORED_DOMAIN"
            and transition.get("settlement_applied") is True
            and transition.get("outcome_method") in OUTCOME_METHODS
            and transition.get("evidence_level") in EVIDENCE_LEVELS - {"OUT_OF_COVERAGE"}):
        return False
    if any(not isinstance(transition.get(key), str) or not transition[key]
           for key in ("kernel_bank_id", "model_version")):
        return False
    if transition["outcome_method"] == "EMPIRICAL_KERNEL":
        if transition["evidence_level"] not in {"PREVIEW", "VALIDATED_APPROXIMATION"}:
            return False
        if transition["evidence_level"] == "VALIDATED_APPROXIMATION" and not transition.get("validation_id"):
            return False
    return result.get("hostStateUnknown") is not True


def transition_evidence(result: dict[str, Any]) -> dict[str, Any]:
    transition = result.get("modelTransition")
    if isinstance(transition, dict):
        return copy.deepcopy(transition)
    return {"outcome_method": "EXACT_SOURCE", "accounting_method": "AUTHORED_DOMAIN",
            "evidence_level": "EXACT_HOST", "conditional_on_model": False}


def account_evidence(events: Any, scenario: dict[str, Any]) -> dict[str, Any]:
    """Summarize lineage without counting reuses as independent observations."""
    methods: dict[str, int] = {}
    banks: set[str] = set()
    levels: set[str] = set()
    first_model_time: int | None = None
    for event in events:
        if event.get("kind") not in {"EXPEDITION", "LEAGUE_MATCH"}:
            continue
        result = (event.get("details") or {}).get("result") or {}
        transition = result.get("modelTransition")
        if not isinstance(transition, dict):
            continue
        method = transition.get("outcome_method", "UNKNOWN")
        methods[method] = methods.get(method, 0) + 1
        if transition.get("kernel_bank_id"):
            banks.add(transition["kernel_bank_id"])
        levels.add(transition.get("evidence_level", "OUT_OF_COVERAGE"))
        if method == "EMPIRICAL_KERNEL" and first_model_time is None:
            first_model_time = int(event["time_ms"])
    level = ("OUT_OF_COVERAGE" if "OUT_OF_COVERAGE" in levels else
             "PREVIEW" if "PREVIEW" in levels else
             "VALIDATED_APPROXIMATION" if "VALIDATED_APPROXIMATION" in levels else "EXACT_HOST")
    return {"schema_version": 1, "execution_mode": execution_mode(scenario),
            "evidence_level": level, "outcome_methods": methods,
            "kernel_bank_ids": sorted(banks), "conditional_on_model": first_model_time is not None,
            "first_modelled_at_ms": first_model_time,
            "subsequent_accounting": "AUTHORED_RULES_CONDITIONAL_ON_RECORDED_OUTCOMES",
            "model_uncertainty": "NOT_ESTIMATED" if first_model_time is not None else "NOT_APPLICABLE",
            "independent_sample_count": "SEE_KERNEL_MANIFEST_NOT_ACCOUNT_OR_REUSE_COUNT"}


def manifest(scenario: dict[str, Any], snapshot_id: str, tools: dict[str, str],
             accounts: list[dict[str, Any]]) -> dict[str, Any]:
    behavior = copy.deepcopy(scenario)
    behavior.pop("runtime", None)
    behavior.pop("max_events_per_account", None)
    behavior_hash = digest(canonical(behavior).encode("utf-8"))
    mode = execution_mode(scenario)
    lineages = [account.get("fidelity", {}) for account in accounts]
    banks = sorted({bank for lineage in lineages for bank in lineage.get("kernel_bank_ids", [])}
                   | {lineage["configured_kernel_bank_id"] for lineage in lineages
                      if lineage.get("configured_kernel_bank_id")})
    levels = sorted({lineage.get("evidence_level", "EXACT_HOST") for lineage in lineages})
    result = {"schema_version": 1, "execution_mode": mode,
              "expedition_macro_model": "NOT_IMPLEMENTED",
              "effective_fast_path": "LIGHTWEIGHT_SOURCE_ADVANCE_WITH_BATTLE_PROVIDER_NO_EXPEDITION_MACRO" if mode == "BULK_FAST" else mode,
              "requested_quality": (scenario.get("runtime") or {}).get("quality", "VALIDATED" if mode == "EXACT" else "PREVIEW"),
              "snapshot_id": snapshot_id, "behavior_scenario_hash": behavior_hash,
              "execution_configuration": copy.deepcopy(scenario.get("runtime") or {}),
              "tool_source_hashes": tools, "kernel_bank_ids": banks,
              "model_versions": sorted({lineage["model_version"] for lineage in lineages if lineage.get("model_version")}),
              "evidence_levels": levels, "native_msw_execution": False,
              "accuracy_status": "NOT_APPLICABLE_EXACT_HOST" if mode == "EXACT" else "INSUFFICIENT_VALIDATION",
              "original_replay_available": mode == "EXACT",
              "approximate_frames_are_original_replay": False,
              "accounting_accuracy_is_not_outcome_accuracy": True}
    return seal_manifest(result)
