"""Held-out validation for empirical battle-kernel cells.

Validation evidence must use source seeds disjoint from the bank's training seeds.
No number of model extractions can substitute for independent source executions.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Iterable

try:
    from .battle_kernel import canonical, clone_json, sha256_json
except ImportError:  # standalone test import compatibility
    from battle_kernel import canonical, clone_json, sha256_json


DEFAULT_NUMERIC_FIELDS = (
    "endTick",
    "rngDrawIndex",
    "partyAlive",
    "monsterAlive",
    "partyDamageDealt",
    "partyDamageTaken",
    "partyPrevented",
    "partyHealing",
    "partyProtectionDone",
    "monsterDefeated",
    "bossDamageDealt",
    "bossHpRemaining",
    "bossMaxHpTotal",
    "bossContributionBp",
)


@dataclass(frozen=True)
class FidelityPolicy:
    min_training_seeds: int = 4
    min_validation_seeds: int = 4
    max_winner_tv_distance: float | None = None
    max_numeric_ecdf_distance: float | None = None
    confidence_alpha: float = 0.01

    def __post_init__(self) -> None:
        if type(self.min_training_seeds) is not int or self.min_training_seeds < 1:
            raise ValueError("min_training_seeds must be a positive integer")
        if type(self.min_validation_seeds) is not int or self.min_validation_seeds < 1:
            raise ValueError("min_validation_seeds must be a positive integer")
        for name in ("max_winner_tv_distance", "max_numeric_ecdf_distance"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, (int, float)) or isinstance(value, bool)
                                      or not math.isfinite(value) or not 0 <= float(value) <= 1):
                raise ValueError(f"{name} must be None or a finite value in 0..1")
        if isinstance(self.confidence_alpha, bool) or not isinstance(self.confidence_alpha, (int, float)) \
                or not math.isfinite(float(self.confidence_alpha)) \
                or not 0 < float(self.confidence_alpha) < 1:
            raise ValueError("confidence_alpha must be a finite value in (0,1)")


def _sample(value: Any) -> tuple[int, dict[str, Any]]:
    if not isinstance(value, dict) or type(value.get("seed")) is not int \
            or not isinstance(value.get("result"), dict):
        raise ValueError("fidelity samples require integer seed and result object")
    return int(value["seed"]), clone_json(value["result"])


def _winner_distribution(rows: list[dict[str, Any]]) -> dict[str, float]:
    counts: dict[str, int] = {}
    for result in rows:
        winner = result.get("winner")
        if not isinstance(winner, str) or not winner:
            continue
        counts[winner] = counts.get(winner, 0) + 1
    total = sum(counts.values())
    if total == 0:
        return {}
    return {key: counts[key] / total for key in sorted(counts)}


def _tv_distance(left: dict[str, float], right: dict[str, float]) -> float | None:
    if not left or not right:
        return None
    keys = set(left) | set(right)
    return 0.5 * sum(abs(left.get(key, 0.0) - right.get(key, 0.0)) for key in keys)


def _numeric_values(rows: list[dict[str, Any]], field: str) -> list[float]:
    result: list[float] = []
    for row in rows:
        value = row.get(field)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
            result.append(float(value))
    return sorted(result)


def _ecdf_distance(left: list[float], right: list[float]) -> float | None:
    if not left or not right:
        return None
    values = sorted(set(left + right))
    li = ri = 0
    distance = 0.0
    for value in values:
        while li < len(left) and left[li] <= value:
            li += 1
        while ri < len(right) and right[ri] <= value:
            ri += 1
        distance = max(distance, abs(li / len(left) - ri / len(right)))
    return distance


def _ks_confidence_upper(observed: float, left_count: int, right_count: int, alpha: float) -> float:
    if left_count < 1 or right_count < 1:
        return 1.0
    # Apply one-sample DKW to each empirical CDF and union-bound the two
    # deviations.  This avoids relying on a small-sample two-sample constant.
    left_radius = math.sqrt(math.log(4.0 / alpha) / (2.0 * left_count))
    right_radius = math.sqrt(math.log(4.0 / alpha) / (2.0 * right_count))
    return min(1.0, float(observed) + left_radius + right_radius)


def _joint_signature(result: dict[str, Any]) -> str | None:
    winner = result.get("winner")
    defeated_raw = result.get("defeatedMonsterIds")
    party_states = result.get("partyStates")
    if not isinstance(winner, str) or not winner:
        return None
    if defeated_raw == {}:
        defeated: list[Any] = []
    elif isinstance(defeated_raw, list):
        defeated = defeated_raw
    else:
        return None
    if any(not isinstance(value, str) for value in defeated):
        return None
    if not isinstance(party_states, list):
        return None
    party_ids: list[str] = []
    for row in party_states:
        if not isinstance(row, dict) or not isinstance(row.get("characterId"), str) or not row["characterId"]:
            return None
        party_ids.append(row["characterId"])
    if len(party_ids) != len(set(party_ids)):
        return None
    values: dict[str, Any] = {
        "winner": winner,
        "defeatedMonsterIds": sorted(defeated),
        "partyCharacterIds": sorted(party_ids),
    }
    for field in ("partyAlive", "monsterAlive", "monsterDefeated"):
        raw = result.get(field)
        if type(raw) is not int:
            return None
        values[field] = raw
    if len(defeated) != values["monsterDefeated"]:
        return None
    boss_count = result.get("bossUnitCount", 0)
    if type(boss_count) is not int:
        return None
    values["bossUnitCount"] = boss_count
    return canonical(values)


def _joint_distribution(rows: list[dict[str, Any]]) -> dict[str, float]:
    counts: dict[str, int] = {}
    for result in rows:
        signature = _joint_signature(result)
        if signature is None:
            return {}
        counts[signature] = counts.get(signature, 0) + 1
    total = len(rows)
    if total == 0:
        return {}
    return {key: counts[key] / total for key in sorted(counts)}


def _party_state_numeric(rows: list[dict[str, Any]]) -> tuple[dict[str, list[float]], bool]:
    expected_ids: set[str] | None = None
    values: dict[str, list[float]] = {}
    for result in rows:
        party_states = result.get("partyStates")
        if not isinstance(party_states, list):
            return {}, False
        current: dict[str, dict[str, Any]] = {}
        for row in party_states:
            if not isinstance(row, dict):
                return {}, False
            character_id = row.get("characterId")
            if not isinstance(character_id, str) or not character_id or character_id in current:
                return {}, False
            current[character_id] = row
        current_ids = set(current)
        if expected_ids is None:
            expected_ids = current_ids
        elif current_ids != expected_ids:
            return {}, False
        for character_id, row in current.items():
            for field in ("hp", "maxHp"):
                raw = row.get(field)
                if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
                    return {}, False
                values.setdefault(f"partyStates.{character_id}.{field}", []).append(float(raw))
    return {key: sorted(items) for key, items in values.items()}, expected_ids is not None


def validate_cell(cell_key: str, training_samples: Iterable[dict[str, Any]],
                  validation_samples: Iterable[dict[str, Any]], *, policy: FidelityPolicy,
                  numeric_fields: tuple[str, ...] = DEFAULT_NUMERIC_FIELDS) -> dict[str, Any]:
    training_pairs = [_sample(row) for row in training_samples]
    validation_pairs = [_sample(row) for row in validation_samples]
    training_seeds = [seed for seed, _ in training_pairs]
    validation_seeds = [seed for seed, _ in validation_pairs]
    if len(training_seeds) != len(set(training_seeds)):
        raise ValueError("training fidelity evidence contains duplicate source seeds")
    if len(validation_seeds) != len(set(validation_seeds)):
        raise ValueError("validation fidelity evidence contains duplicate source seeds")
    if set(training_seeds).intersection(validation_seeds):
        raise ValueError("training and validation source seeds must be disjoint")
    training = [result for _, result in training_pairs]
    validation = [result for _, result in validation_pairs]

    winner_left = _winner_distribution(training)
    winner_right = _winner_distribution(validation)
    winner_tv = _tv_distance(winner_left, winner_right)
    joint_left = _joint_distribution(training)
    joint_right = _joint_distribution(validation)
    joint_tv = _tv_distance(joint_left, joint_right)
    party_training, party_training_ok = _party_state_numeric(training)
    party_validation, party_validation_ok = _party_state_numeric(validation)

    core_required = {
        "endTick", "rngDrawIndex", "partyAlive", "monsterAlive", "monsterDefeated",
        "partyDamageDealt", "partyDamageTaken",
    }
    boss_present = any(
        type(row.get("bossUnitCount")) is int and row.get("bossUnitCount", 0) > 0
        for row in training + validation
    )
    if boss_present:
        core_required.update({
            "bossUnitCount", "bossDamageDealt", "bossHpRemaining",
            "bossMaxHpTotal", "bossContributionBp",
        })
    considered = set(core_required)
    for field in numeric_fields:
        if any(row.get(field) is not None for row in training + validation):
            considered.add(field)

    numeric_values: dict[str, tuple[list[float], list[float]]] = {}
    for field in sorted(considered):
        numeric_values[field] = (
            _numeric_values(training, field),
            _numeric_values(validation, field),
        )
    if party_training_ok and party_validation_ok and set(party_training) == set(party_validation):
        for field in sorted(party_training):
            numeric_values[field] = (party_training[field], party_validation[field])

    complete_numeric = {
        field: values for field, values in numeric_values.items()
        if len(values[0]) == len(training) and len(values[1]) == len(validation)
    }
    simultaneous_tests = max(1, 1 + len(complete_numeric))
    per_test_alpha = float(policy.confidence_alpha) / simultaneous_tests
    # The current contract does not supply a fixed, exhaustive joint outcome
    # support.  Observed categories cannot bound unseen outcome mass, so joint
    # validation remains diagnostic and cannot certify the empirical kernel.
    joint_upper = 1.0 if joint_tv is not None else None

    numeric: dict[str, Any] = {}
    for field, (left, right) in numeric_values.items():
        distance = _ecdf_distance(left, right)
        upper = None
        if distance is not None and len(left) == len(training) and len(right) == len(validation):
            upper = _ks_confidence_upper(distance, len(left), len(right), per_test_alpha)
        numeric[field] = {
            "training_count": len(left),
            "validation_count": len(right),
            "ecdf_distance": distance,
            "confidence_upper_bound": upper,
        }

    reasons: list[str] = []
    if len(training_seeds) < policy.min_training_seeds:
        reasons.append("INSUFFICIENT_TRAINING_SEEDS")
    if len(validation_seeds) < policy.min_validation_seeds:
        reasons.append("INSUFFICIENT_VALIDATION_SEEDS")
    if policy.max_winner_tv_distance is None or policy.max_numeric_ecdf_distance is None:
        reasons.append("VALIDATION_TOLERANCE_NOT_CONFIGURED")
    if not joint_left or not joint_right:
        reasons.append("JOINT_OUTCOME_EVIDENCE_MISSING")
    else:
        reasons.append("UNSEEN_JOINT_SUPPORT_NOT_BOUNDED")
    if not party_training_ok or not party_validation_ok or set(party_training) != set(party_validation):
        reasons.append("PARTY_HP_IDENTITY_EVIDENCE_MISSING")
    missing_required = [
        field for field in sorted(core_required)
        if field not in complete_numeric
    ]
    if missing_required:
        reasons.append("REQUIRED_NUMERIC_EVIDENCE_MISSING")
    if policy.max_winner_tv_distance is not None and joint_upper is not None:
        if joint_upper > policy.max_winner_tv_distance:
            reasons.append("JOINT_OUTCOME_CONFIDENCE_EXCEEDS_TOLERANCE")
    if policy.max_numeric_ecdf_distance is not None:
        required_outputs = set(core_required) | set(party_training) | set(party_validation)
        required_rows = [numeric.get(field, {}) for field in required_outputs]
        if any(row.get("confidence_upper_bound") is None for row in required_rows):
            reasons.append("REQUIRED_NUMERIC_CONFIDENCE_MISSING")
        elif any(row["confidence_upper_bound"] > policy.max_numeric_ecdf_distance for row in required_rows):
            reasons.append("NUMERIC_CONFIDENCE_EXCEEDS_TOLERANCE")

    status = "VALIDATED" if not reasons else "INSUFFICIENT_OR_FAILED"
    report: dict[str, Any] = {
        "schema_version": 1,
        "cell_key": str(cell_key),
        "status": status,
        "reasons": sorted(set(reasons)),
        "training_seeds": sorted(training_seeds),
        "validation_seeds": sorted(validation_seeds),
        "independent_training_seed_count": len(training_seeds),
        "independent_validation_seed_count": len(validation_seeds),
        "winner": {
            "training_distribution": winner_left,
            "validation_distribution": winner_right,
            "tv_distance": winner_tv,
        },
        "joint_outcome": {
            "training_distribution": joint_left,
            "validation_distribution": joint_right,
            "tv_distance": joint_tv,
            "confidence_upper_bound": joint_upper,
            "confidence_status": "UNSEEN_SUPPORT_NOT_BOUNDED",
        },
        "numeric": numeric,
        "required_numeric_fields": sorted(core_required),
        "policy": {
            "min_training_seeds": policy.min_training_seeds,
            "min_validation_seeds": policy.min_validation_seeds,
            "max_winner_tv_distance": policy.max_winner_tv_distance,
            "max_numeric_ecdf_distance": policy.max_numeric_ecdf_distance,
            "confidence_alpha": policy.confidence_alpha,
            "simultaneous_test_count": simultaneous_tests,
            "per_test_alpha": per_test_alpha,
        },
        "note": "MODEL_EXTRACTION_COUNT_IS_NOT_INDEPENDENT_SOURCE_EVIDENCE",
    }
    report["validation_id"] = sha256_json(report)
    return report
