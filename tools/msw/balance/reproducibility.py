"""Strict semantic replay checks; a matching seed is not replay evidence.

Only measured host wall-clock costs are excluded. Source clocks, action order,
RNG-produced identifiers, rewards, builds, failures and censored goals remain.
No source random function or game state is changed by these checks.
"""
from __future__ import annotations

import copy
from typing import Any

from .catalog_snapshot import InputError, canonical, digest

HOST_COST_KEYS = frozenset({"host_timing_ms", "hostTimingMs"})


def semantic_value(value: Any, *, ignore_snapshot_identity: bool = False) -> Any:
    if isinstance(value, dict):
        return {key: semantic_value(child, ignore_snapshot_identity=ignore_snapshot_identity)
                for key, child in value.items() if key not in HOST_COST_KEYS
                and not (ignore_snapshot_identity and key == "snapshotId")}
    if isinstance(value, list):
        return [semantic_value(child, ignore_snapshot_identity=ignore_snapshot_identity) for child in value]
    return value


def fingerprint(value: Any) -> str:
    return digest(canonical(value).encode("utf-8"))


def population(report: dict) -> dict[tuple[str, int], dict]:
    result = {}
    for account in report.get("accounts", []):
        identity = (account["profile_id"], account["seed"])
        if identity in result:
            raise InputError("Duplicate profile/seed in replay population")
        result[identity] = account
    if not result:
        raise InputError("Replay comparison requires a nonempty account population")
    return result


def initial_fingerprint(account: dict) -> str:
    initial = account.get("initial_state")
    if not isinstance(initial, dict) or not initial:
        raise InputError("Meaningful initial state was not recorded; regenerate the report")
    # The input snapshot identifier is intentionally different for an overlay;
    # every exported initial game value and native/source clock must still match.
    return fingerprint(semantic_value(initial, ignore_snapshot_identity=True))


def replay_manifest(accounts: list[dict]) -> dict:
    return {"schema_version": 1, "evidence": "RECORDED_OBSERVATIONS_NOT_YET_A_REPEAT_RUN",
            "excluded_fields": sorted(HOST_COST_KEYS),
            "source_clocks_and_action_order_preserved": True,
            "accounts": [{"profile_id": a["profile_id"], "seed": a["seed"],
                          "initial_state_sha256": initial_fingerprint(a) if a.get("initial_state") else None,
                          "semantic_result_sha256": fingerprint(semantic_value(a))} for a in accounts]}


def paired_input_contract(baseline: dict, candidate: dict) -> dict:
    if not baseline.get("scenario_hash") or baseline.get("scenario_hash") != candidate.get("scenario_hash"):
        raise InputError("Paired comparison requires identical recorded scenario hashes")
    tools = baseline.get("execution", {}).get("tool_source_hashes")
    if not tools or tools != candidate.get("execution", {}).get("tool_source_hashes"):
        raise InputError("Paired comparison requires nonempty identical tool hashes; regenerate both reports")
    before_fidelity, after_fidelity = baseline.get("fidelity_manifest"), candidate.get("fidelity_manifest")
    if (before_fidelity is None) != (after_fidelity is None):
        raise InputError("Paired comparison cannot mix missing and recorded fidelity manifests")
    if before_fidelity is not None:
        for field in ("execution_mode", "requested_quality", "execution_configuration"):
            if before_fidelity.get(field) != after_fidelity.get(field):
                raise InputError("Paired comparison fidelity contract differs: " + field)
        if baseline.get("snapshot_id") == candidate.get("snapshot_id") and (
                before_fidelity.get("kernel_bank_ids") != after_fidelity.get("kernel_bank_ids")):
            raise InputError("Same-source paired comparison must use the same frozen kernel bank revisions")
    return _paired_source_population_contract(baseline, candidate)


def _paired_source_population_contract(baseline: dict, candidate: dict) -> dict:
    source = baseline.get("snapshot_id")
    target = candidate.get("snapshot_id")
    parent = candidate.get("input_provenance", {}).get("parent_snapshot_id")
    if not source or not target or (target != source and parent != source):
        raise InputError("Candidate is not the same snapshot or a recorded direct overlay of this baseline")
    before, after = population(baseline), population(candidate)
    if set(before) != set(after):
        raise InputError("Paired comparison requires identical profile/seed populations")
    rows = []
    for identity, account in before.items():
        first, second = initial_fingerprint(account), initial_fingerprint(after[identity])
        if first != second:
            raise InputError(f"Meaningful initial state changed for profile {identity[0]}, seed {identity[1]}")
        rows.append({"profile_id": identity[0], "seed": identity[1], "initial_state_sha256": first})
    return {"status": "PASS_PAIRED_INPUT_CONTRACT", "same_initial_states": True,
            "snapshot_relationship": "SAME_SNAPSHOT" if source == target else "DIRECT_ANALYSIS_OVERLAY",
            "initial_states": rows,
            "repeatability": "NOT_ESTABLISHED_BY_MATCHING_INPUTS_ALONE"}


def paired_model_input_contract(baseline: dict, candidate: dict) -> dict:
    """Explicit A/B contract allowing only source-bound bank path differences.

    The legacy strict comparison above remains strict. This is neither an A/A
    replay check nor an EXACT-versus-model distribution acceptance test.
    """
    from .scenario_schema import scenario_hash
    tools = baseline.get("execution", {}).get("tool_source_hashes")
    if not tools or tools != candidate.get("execution", {}).get("tool_source_hashes"):
        raise InputError("Model A/B comparison requires identical nonempty tool hashes")
    fidelities = [report.get("fidelity_manifest") for report in (baseline, candidate)]
    if not all(isinstance(value, dict) for value in fidelities):
        raise InputError("Model A/B comparison requires both fidelity manifests")
    first, second = fidelities
    if first.get("execution_mode") not in {"HYBRID", "BULK_FAST"} or (
            first.get("execution_mode") != second.get("execution_mode")):
        raise InputError("Model A/B comparison requires the same fast mode, not an EXACT/model mixture")
    if first.get("model_versions") != second.get("model_versions"):
        raise InputError("Model A/B comparison requires the same model implementation version")
    if not first.get("behavior_scenario_hash") or first.get("behavior_scenario_hash") != second.get("behavior_scenario_hash"):
        raise InputError("Model A/B comparison requires the same behavior scenario")
    effective = []
    for report, fidelity in zip((baseline, candidate), fidelities):
        scenario = report.get("scenario")
        if not isinstance(scenario, dict) or scenario_hash(scenario) != report.get("scenario_hash"):
            raise InputError("Recorded model scenario and scenario hash differ")
        if fidelity.get("snapshot_id") != report.get("snapshot_id") or fidelity.get("tool_source_hashes") != tools:
            raise InputError("Model fidelity source/tool identity differs from the report")
        if fidelity.get("execution_configuration") != scenario.get("runtime", {}):
            raise InputError("Recorded model execution configuration differs from its scenario")
        value = copy.deepcopy(scenario)
        value.setdefault("runtime", {}).pop("kernel_bank", None)
        effective.append(value)
    if effective[0] != effective[1] or first.get("requested_quality") != second.get("requested_quality"):
        raise InputError("Model A/B may change only source-bound bank paths, not behavior, quality or budgets")
    if baseline.get("snapshot_id") == candidate.get("snapshot_id") and first.get("kernel_bank_ids") != second.get("kernel_bank_ids"):
        raise InputError("Same-source model comparisons must retain the same frozen bank revision")
    result = _paired_source_population_contract(baseline, candidate)
    return {**result, "status": "PASS_MODEL_BALANCE_INPUT_CONTRACT", "comparison_kind": "MODEL_BALANCE",
            "baseline_scenario_hash": baseline["scenario_hash"], "candidate_scenario_hash": candidate["scenario_hash"],
            "behavior_scenario_hash": first["behavior_scenario_hash"],
            "allowed_scenario_differences": ["runtime.kernel_bank"],
            "model_accuracy": "SEPARATE_INDEPENDENT_VALIDATION_REQUIRED",
            "exact_repeatability_asserted": False}


def first_difference(before: Any, after: Any, path: str = "") -> str | None:
    if type(before) is not type(after):
        return path or "/"
    if isinstance(before, dict):
        for key in sorted(set(before) | set(after)):
            child_path = path + "/" + str(key).replace("~", "~0").replace("/", "~1")
            if key not in before or key not in after:
                return child_path
            changed = first_difference(before[key], after[key], child_path)
            if changed:
                return changed
        return None
    if isinstance(before, list):
        if len(before) != len(after):
            return path + "/length"
        for index, (old, new) in enumerate(zip(before, after)):
            changed = first_difference(old, new, path + "/" + str(index))
            if changed:
                return changed
        return None
    return None if before == after else path or "/"


def verify_repeated_baseline(baseline: dict, repeated: dict) -> dict:
    if baseline.get("snapshot_id") != repeated.get("snapshot_id"):
        raise InputError("Baseline repeat must use the same immutable snapshot, not an overlay")
    contract = paired_input_contract(baseline, repeated)
    before, after = population(baseline), population(repeated)
    rows = []
    for identity, account in before.items():
        old, new = semantic_value(account), semantic_value(after[identity])
        changed = first_difference(old, new)
        rows.append({"profile_id": identity[0], "seed": identity[1], "equal": changed is None,
                     "baseline_sha256": fingerprint(old), "repeat_sha256": fingerprint(new),
                     "first_difference": changed})
    return {"schema_version": 1,
            "status": "PASS_IDENTICAL_BASELINE_REPLAY" if all(row["equal"] for row in rows) else "FAIL_NONDETERMINISTIC_BASELINE",
            "snapshot_id": baseline["snapshot_id"], "scenario_hash": baseline["scenario_hash"],
            "input_contract": contract, "accounts": rows,
            "excluded_fields": sorted(HOST_COST_KEYS),
            "evidence": "SEPARATE_ACTUAL_EXECUTIONS_ALL_RECORDED_ACCOUNT_OBSERVATIONS_COMPARED"}
