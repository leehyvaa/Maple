"""Exact battle observations and seed-excluded empirical kernel cells.

The kernel never edits battle payloads, averages HP, strips identifiers, clips
values or fills missing fields.  A model draw returns one whole observed joint
result.  Exact entries include the source seed; empirical cells deliberately do
not, so source-observation count and model extraction count remain separate.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from typing import Any

try:
    from .analysis_random import choice_index
except ImportError:  # standalone test import compatibility
    from analysis_random import choice_index


KERNEL_SCHEMA_VERSION = 1
MODEL_VERSION = "battle-kernel-v1"
_MAX_SAFE_INTEGER = 2**53 - 1


class KernelInputError(ValueError):
    pass


class KernelIntegrityError(RuntimeError):
    pass


def canonical(value: Any) -> str:
    try:
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        )
    except (TypeError, ValueError) as exc:
        raise KernelInputError(f"battle kernel value is not canonical JSON: {exc}") from exc


def clone_json(value: Any) -> Any:
    return json.loads(canonical(value))


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def _seed(value: Any) -> int:
    if type(value) is not int or not 0 <= value <= _MAX_SAFE_INTEGER:
        raise KernelInputError("battle seed must be a nonnegative JSON-safe integer")
    return value


def _source_fingerprint(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise KernelInputError("source_fingerprint must be a nonempty string")
    return value


def _required_int(result: dict[str, Any], field: str, *, minimum: int = 0,
                  maximum: int = _MAX_SAFE_INTEGER) -> int:
    value = result.get(field)
    if type(value) is not int or not minimum <= value <= maximum:
        raise KernelIntegrityError(
            f"authored battle result {field} must be an integer in {minimum}..{maximum}")
    return value


def validate_authored_battle_result(result: Any, *, expected_seed: int | None = None) -> dict[str, Any]:
    """Validate the public schema returned by HeadlessCombatLogic.AssembleBattleResult.

    This is intentionally a live-transition guard, not a schema-normalizer.  It
    never inserts omitted members or coerces numeric/boolean values.
    """
    if not isinstance(result, dict):
        raise KernelIntegrityError("authored battle result must be an object")
    required = {
        "schemaVersion", "simRuleVersion", "seed", "stepMs", "aiDecisionIntervalMs",
        "aiDecisionIntervalTicks", "aiDecisionCount", "stepSeconds", "cueLimit",
        "maxTicks", "winner", "endTick", "rngDrawIndex", "partyAlive",
        "monsterAlive", "monsterDefeated", "defeatedMonsterIds", "bossUnitCount",
        "bossDamageDealt", "bossHpRemaining", "bossMaxHpTotal", "partyStates",
        "partyDamageDealt", "partyDamageTaken", "partyPrevented", "partyHealing",
        "partyProtectionDone", "cues", "droppedCues", "degradedCues",
        "damageCueCount", "damageEventCount", "firstWindupTick", "budgetOk",
        "effectCoverage",
    }
    missing = sorted(required - set(result))
    if missing:
        raise KernelIntegrityError(
            "authored battle result is missing required fields: " + ",".join(missing))
    if type(result.get("schemaVersion")) is not int or result["schemaVersion"] != 2:
        raise KernelIntegrityError("authored battle result schemaVersion must be integer 2")
    seed = _required_int(result, "seed")
    if expected_seed is not None:
        expected = _seed(expected_seed)
        if seed != expected:
            raise KernelIntegrityError("authored battle result seed differs from source seed")
    sim_rule = result.get("simRuleVersion")
    if not isinstance(sim_rule, str) or not sim_rule:
        raise KernelIntegrityError("authored battle result simRuleVersion must be nonempty")
    winner = result.get("winner")
    if not isinstance(winner, str) or not winner:
        raise KernelIntegrityError("authored battle result winner must be nonempty")
    if type(result.get("budgetOk")) is not bool:
        raise KernelIntegrityError("authored battle result budgetOk must be boolean")

    nonnegative_ints = (
        "stepMs", "aiDecisionIntervalMs", "aiDecisionIntervalTicks", "aiDecisionCount",
        "cueLimit", "maxTicks", "endTick", "rngDrawIndex", "partyAlive",
        "monsterAlive", "monsterDefeated", "bossUnitCount", "bossDamageDealt",
        "bossHpRemaining", "bossMaxHpTotal", "partyDamageDealt", "partyDamageTaken",
        "partyPrevented", "partyHealing", "partyProtectionDone", "droppedCues",
        "degradedCues", "damageCueCount", "damageEventCount", "firstWindupTick",
        "effectCoverage",
    )
    values = {field: _required_int(result, field) for field in nonnegative_ints}
    if values["stepMs"] < 1 or values["aiDecisionIntervalMs"] < 1 \
            or values["aiDecisionIntervalTicks"] < 1 or values["cueLimit"] < 1 \
            or values["maxTicks"] < 1:
        raise KernelIntegrityError("authored battle timing/budget limits must be positive")
    if values["endTick"] > values["maxTicks"]:
        raise KernelIntegrityError("authored battle endTick exceeds maxTicks")
    step_seconds = result.get("stepSeconds")
    if isinstance(step_seconds, bool) or not isinstance(step_seconds, (int, float)) \
            or not math.isfinite(float(step_seconds)) or float(step_seconds) <= 0:
        raise KernelIntegrityError("authored battle stepSeconds must be finite and positive")

    party_states = result.get("partyStates")
    if not isinstance(party_states, list):
        raise KernelIntegrityError("authored battle partyStates must be an array")
    if values["partyAlive"] > len(party_states):
        raise KernelIntegrityError("authored battle partyAlive exceeds partyStates count")
    seen_ids: set[str] = set()
    party_damage_dealt = 0
    party_damage_taken = 0
    party_prevented = 0
    party_healing = 0
    party_protection = 0
    alive_from_hp = 0
    for state in party_states:
        if not isinstance(state, dict):
            raise KernelIntegrityError("authored battle party state must be an object")
        character_id = state.get("characterId")
        if not isinstance(character_id, str) or not character_id or character_id in seen_ids:
            raise KernelIntegrityError("authored battle party state characterId must be unique and nonempty")
        seen_ids.add(character_id)
        hp = state.get("hp")
        max_hp = state.get("maxHp")
        if type(hp) is not int or type(max_hp) is not int:
            raise KernelIntegrityError("authored battle party hp/maxHp must be integers")
        if max_hp < 1 or hp < 0 or hp > max_hp:
            raise KernelIntegrityError("authored battle party hp must satisfy 0 <= hp <= maxHp and maxHp >= 1")
        hp_bp = state.get("hpBp")
        if type(hp_bp) is not int or hp_bp < 0:
            raise KernelIntegrityError("authored battle party hpBp must be a nonnegative integer")
        if hp > 0:
            alive_from_hp += 1
        aggregates = {}
        for field in ("damageDealt", "damageTaken", "prevented", "healing", "protectionDone"):
            raw = state.get(field)
            if type(raw) is not int or raw < 0:
                raise KernelIntegrityError(
                    f"authored battle party state {field} must be a nonnegative integer")
            aggregates[field] = raw
        party_damage_dealt += aggregates["damageDealt"]
        party_damage_taken += aggregates["damageTaken"]
        party_prevented += aggregates["prevented"]
        party_healing += aggregates["healing"]
        party_protection += aggregates["protectionDone"]
    if alive_from_hp != values["partyAlive"]:
        raise KernelIntegrityError("authored battle partyAlive disagrees with partyStates hp")
    if party_damage_dealt != values["partyDamageDealt"] \
            or party_damage_taken != values["partyDamageTaken"] \
            or party_prevented != values["partyPrevented"] \
            or party_healing != values["partyHealing"] \
            or party_protection != values["partyProtectionDone"]:
        raise KernelIntegrityError("authored battle party aggregate metrics disagree with partyStates")

    defeated_raw = result.get("defeatedMonsterIds")
    if defeated_raw == {}:
        defeated: list[Any] = []
    elif isinstance(defeated_raw, list):
        defeated = defeated_raw
    else:
        raise KernelIntegrityError("authored battle defeatedMonsterIds must be an array of nonempty strings")
    if any(not isinstance(value, str) or not value for value in defeated):
        raise KernelIntegrityError("authored battle defeatedMonsterIds must be an array of nonempty strings")
    if len(defeated) != values["monsterDefeated"]:
        raise KernelIntegrityError("authored battle defeatedMonsterIds count disagrees with monsterDefeated")
    cues = result.get("cues")
    if not isinstance(cues, list) or any(not isinstance(cue, dict) for cue in cues):
        raise KernelIntegrityError("authored battle cues must be an array of objects")
    counted_damage_cues = sum(1 for cue in cues if cue.get("type") == "DAMAGE")
    if counted_damage_cues != values["damageCueCount"]:
        raise KernelIntegrityError("authored battle damageCueCount disagrees with cues")

    boss_count = values["bossUnitCount"]
    boss_damage = values["bossDamageDealt"]
    boss_remaining = values["bossHpRemaining"]
    boss_max = values["bossMaxHpTotal"]
    if boss_damage + boss_remaining != boss_max:
        raise KernelIntegrityError("authored battle boss HP accounting is inconsistent")
    if boss_count == 0:
        if boss_damage != 0 or boss_remaining != 0 or boss_max != 0:
            raise KernelIntegrityError("authored non-boss battle carries boss HP totals")
        if "bossContributionBp" in result:
            raise KernelIntegrityError("authored non-boss battle must omit nil bossContributionBp")
    else:
        if boss_max < boss_count:
            raise KernelIntegrityError("authored boss battle bossMaxHpTotal is invalid")
        contribution = result.get("bossContributionBp")
        if type(contribution) is not int or contribution < 0:
            raise KernelIntegrityError("authored boss battle bossContributionBp must be a nonnegative integer")

    return clone_json(result)


def normalize_request(request: Any, *, source_fingerprint: str | None = None) -> dict[str, Any]:
    if not isinstance(request, dict):
        raise KernelInputError("battle request must be an object")
    snapshots = request.get("snapshots")
    encounter = request.get("encounter")
    if not isinstance(snapshots, list):
        raise KernelInputError("battle request snapshots must be an array")
    if not isinstance(encounter, dict):
        raise KernelInputError("battle request encounter must be an object")
    context = request.get("context") or {}
    if not isinstance(context, dict):
        raise KernelInputError("battle request context must be an object")
    direct_fingerprint = request.get("source_fingerprint")
    context_fingerprint = context.get("source_fingerprint")
    observed = [value for value in (direct_fingerprint, context_fingerprint) if value is not None]
    for value in observed:
        _source_fingerprint(value)
    if len(set(observed)) > 1:
        raise KernelInputError("battle request carries conflicting source fingerprints")
    if source_fingerprint is not None:
        _source_fingerprint(source_fingerprint)
        if observed and observed[0] != source_fingerprint:
            raise KernelInputError("battle request source fingerprint differs from provider")
    fingerprint = source_fingerprint or (observed[0] if observed else None)
    normalized = {
        "snapshots": clone_json(snapshots),
        "encounter": clone_json(encounter),
        "seed": _seed(request.get("seed")),
        "source_fingerprint": _source_fingerprint(fingerprint),
        "context": clone_json(context),
    }
    supplied = request.get("exact_key")
    if supplied is not None:
        if not isinstance(supplied, str) or len(supplied) != 64:
            raise KernelInputError("request exact_key must be a 64-character SHA-256 hex string")
        try:
            int(supplied, 16)
        except ValueError as exc:
            raise KernelInputError("request exact_key must be hexadecimal") from exc
        normalized["caller_exact_key"] = supplied.lower()
    return normalized


def exact_key(request: Any, *, source_fingerprint: str | None = None) -> str:
    value = normalize_request(request, source_fingerprint=source_fingerprint)
    return sha256_json({
        "schema_version": KERNEL_SCHEMA_VERSION,
        "source_fingerprint": value["source_fingerprint"],
        "snapshots": value["snapshots"],
        "encounter": value["encounter"],
        "seed": value["seed"],
    })


def cell_key(request: Any, *, source_fingerprint: str | None = None) -> str:
    value = normalize_request(request, source_fingerprint=source_fingerprint)
    return sha256_json({
        "schema_version": KERNEL_SCHEMA_VERSION,
        "source_fingerprint": value["source_fingerprint"],
        "snapshots": value["snapshots"],
        "encounter": value["encounter"],
    })


def _reusable_side_effects(value: Any) -> bool:
    if not isinstance(value, dict) or type(value.get("schema_version")) is not int:
        return False
    if type(value.get("external_rng_draws")) is not int or value.get("external_rng_draws") != 0:
        return False
    if type(value.get("external_rng_reseeds")) is not int or value.get("external_rng_reseeds") != 0:
        return False
    if value["schema_version"] == 1:
        return isinstance(value.get("singleton_state"), dict) and bool(value["singleton_state"])
    if value["schema_version"] == 2:
        return (
            isinstance(value.get("mutable_state"), dict)
            and bool(value["mutable_state"])
            and isinstance(value.get("static_references"), dict)
            and bool(value["static_references"])
        )
    return False


class BattleKernelBank:
    """Mutable builder for an immutable/content-addressed battle bank."""

    def __init__(self, source_fingerprint: str) -> None:
        self.source_fingerprint = _source_fingerprint(source_fingerprint)
        self._exact: dict[str, dict[str, Any]] = {}
        self._cells: dict[str, dict[str, Any]] = {}
        self._draw_counts: dict[str, int] = {}

    def observe(self, request: Any, result: Any, *, side_effects: Any = None,
                provenance: Any = None) -> dict[str, Any]:
        normalized = normalize_request(request, source_fingerprint=self.source_fingerprint)
        observed_result = clone_json(result)
        if not isinstance(observed_result, dict):
            raise KernelInputError("battle result must be an object")
        if "seed" in observed_result and observed_result["seed"] != normalized["seed"]:
            raise KernelIntegrityError("source battle result seed differs from requested seed")
        ekey = exact_key(normalized, source_fingerprint=self.source_fingerprint)
        ckey = cell_key(normalized, source_fingerprint=self.source_fingerprint)
        result_hash = sha256_json(observed_result)
        effects = clone_json(side_effects) if side_effects is not None else None
        prov = clone_json(provenance) if provenance is not None else {}
        if not isinstance(prov, dict):
            raise KernelInputError("battle provenance must be an object")
        entry = {
            "request_hash": ekey,
            "cell_key": ckey,
            "source_fingerprint": self.source_fingerprint,
            "snapshots": normalized["snapshots"],
            "encounter": normalized["encounter"],
            "seed": normalized["seed"],
            "result": observed_result,
            "result_sha256": result_hash,
            "side_effects": effects,
            "side_effects_sha256": sha256_json(effects),
            "provenance": prov,
        }
        prior = self._exact.get(ekey)
        if prior is not None and sha256_json(prior["result"]) != result_hash:
            raise KernelIntegrityError("same exact battle input produced different source results")
        if prior is not None and prior.get("side_effects") != effects:
            raise KernelIntegrityError("same exact battle input produced different side-effect evidence")
        self._exact[ekey] = clone_json(entry)

        cell = self._cells.setdefault(ckey, {
            "cell_key": ckey,
            "source_fingerprint": self.source_fingerprint,
            "snapshots": normalized["snapshots"],
            "encounter": normalized["encounter"],
            "samples": {},
            "source_observation_count": 0,
            "validation": None,
        })
        if cell["snapshots"] != normalized["snapshots"] or cell["encounter"] != normalized["encounter"]:
            raise KernelIntegrityError("kernel cell hash collision or contaminated cell payload")
        seed_key = str(normalized["seed"])
        existing_ref = cell["samples"].get(seed_key)
        existing_sample = None
        if existing_ref is not None:
            existing_sample = self._exact.get(existing_ref)
            if existing_sample is None or existing_sample["result_sha256"] != result_hash:
                raise KernelIntegrityError("same source seed produced different empirical kernel result")
        if existing_sample is None:
            cell["samples"][seed_key] = ekey
        cell["source_observation_count"] += 1
        return {"exact_key": ekey, "cell_key": ckey, "result_sha256": result_hash}

    def mark_validation(self, cell_key_value: str, report: Any) -> None:
        cell = self._cells.get(cell_key_value)
        if cell is None:
            raise KernelInputError("cannot validate an unknown kernel cell")
        value = clone_json(report)
        if not isinstance(value, dict) or value.get("cell_key") != cell_key_value:
            raise KernelInputError("fidelity report cell_key mismatch")
        if type(value.get("schema_version")) is not int or value.get("schema_version") != 1:
            raise KernelInputError("unsupported fidelity report schema")
        validation_id = value.get("validation_id")
        if value.get("status") != "VALIDATED" or not isinstance(validation_id, str) or len(validation_id) != 64:
            raise KernelInputError("only a completed VALIDATED fidelity report may mark a cell")
        unsigned = dict(value)
        unsigned.pop("validation_id", None)
        if sha256_json(unsigned) != validation_id:
            raise KernelInputError("fidelity report validation hash mismatch")
        if value.get("reasons") != []:
            raise KernelInputError("VALIDATED fidelity report cannot contain failure reasons")
        training = {int(seed) for seed in cell["samples"]}
        training_report = value.get("training_seeds")
        validation = value.get("validation_seeds")
        if not isinstance(training_report, list) or any(type(seed) is not int for seed in training_report):
            raise KernelInputError("fidelity report training_seeds must be an integer array")
        if set(training_report) != training or len(training_report) != len(training):
            raise KernelInputError("fidelity report training seeds do not match kernel samples")
        if not isinstance(validation, list) or not validation or any(type(seed) is not int for seed in validation):
            raise KernelInputError("fidelity report validation_seeds must be an integer array")
        if len(validation) != len(set(validation)):
            raise KernelInputError("fidelity report validation seeds must be unique")
        if training.intersection(validation):
            raise KernelInputError("fidelity validation seeds must be independent of kernel training seeds")
        policy = value.get("policy")
        if not isinstance(policy, dict):
            raise KernelInputError("fidelity report policy is missing")
        min_training = policy.get("min_training_seeds")
        min_validation = policy.get("min_validation_seeds")
        winner_tolerance = policy.get("max_winner_tv_distance")
        numeric_tolerance = policy.get("max_numeric_ecdf_distance")
        if type(min_training) is not int or type(min_validation) is not int:
            raise KernelInputError("fidelity report sample-count policy is invalid")
        if min_training < 1 or min_validation < 1:
            raise KernelInputError("fidelity report sample-count policy is invalid")
        if len(training) < min_training or len(validation) < min_validation:
            raise KernelInputError("fidelity report does not satisfy its independent sample policy")
        for name, tolerance in (("winner", winner_tolerance), ("numeric", numeric_tolerance)):
            if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)):
                raise KernelInputError(f"fidelity report {name} tolerance is invalid")
            if not math.isfinite(float(tolerance)) or not 0 <= float(tolerance) <= 1:
                raise KernelInputError(f"fidelity report {name} tolerance is invalid")
        confidence_alpha = policy.get("confidence_alpha")
        if isinstance(confidence_alpha, bool) or not isinstance(confidence_alpha, (int, float)) \
                or not math.isfinite(float(confidence_alpha)) or not 0 < float(confidence_alpha) < 1:
            raise KernelInputError("fidelity report confidence policy is invalid")
        joint = value.get("joint_outcome")
        joint_upper = joint.get("confidence_upper_bound") if isinstance(joint, dict) else None
        if isinstance(joint_upper, bool) or not isinstance(joint_upper, (int, float)) \
                or not math.isfinite(float(joint_upper)):
            raise KernelInputError("fidelity report joint outcome confidence is invalid")
        if float(joint_upper) > float(winner_tolerance):
            raise KernelInputError("fidelity report joint outcome confidence exceeds policy")
        numeric = value.get("numeric")
        required_fields = value.get("required_numeric_fields")
        if not isinstance(numeric, dict) or not isinstance(required_fields, list) or not required_fields:
            raise KernelInputError("fidelity report required numeric coverage is missing")
        for field in required_fields:
            if not isinstance(field, str) or not field:
                raise KernelInputError("fidelity report required numeric field is invalid")
            row = numeric.get(field)
            upper = row.get("confidence_upper_bound") if isinstance(row, dict) else None
            if isinstance(upper, bool) or not isinstance(upper, (int, float)) \
                    or not math.isfinite(float(upper)):
                raise KernelInputError("fidelity report required numeric confidence is missing")
            if float(upper) > float(numeric_tolerance):
                raise KernelInputError("fidelity report numeric confidence exceeds policy")
        cell["validation"] = value

    def resolve_exact(self, request: Any) -> dict[str, Any] | None:
        normalized = normalize_request(request, source_fingerprint=self.source_fingerprint)
        key = exact_key(normalized, source_fingerprint=self.source_fingerprint)
        entry = self._exact.get(key)
        if entry is None or not _reusable_side_effects(entry.get("side_effects")):
            return None
        if sha256_json(entry["result"]) != entry.get("result_sha256"):
            raise KernelIntegrityError("exact cache result hash mismatch")
        if sha256_json(entry.get("side_effects")) != entry.get("side_effects_sha256"):
            raise KernelIntegrityError("exact cache poststate hash mismatch")
        return clone_json({
            "result": entry["result"],
            "poststate": entry["side_effects"],
            "outcome_method": "EXACT_CACHE",
            "evidence_level": "EXACT_HOST",
            "source": "EXACT_SOURCE_OBSERVATION_REPLAY",
            "model_version": MODEL_VERSION,
            "exact_key": key,
            "cell_key": entry["cell_key"],
            "source_seed": entry["seed"],
        })

    def resolve_empirical(self, request: Any) -> dict[str, Any] | None:
        normalized = normalize_request(request, source_fingerprint=self.source_fingerprint)
        context = normalized["context"]
        coordinates = ("root_seed", "replica", "domain", "logical_event", "draw_index")
        if any(name not in context for name in coordinates):
            return None
        key = cell_key(normalized, source_fingerprint=self.source_fingerprint)
        cell = self._cells.get(key)
        if cell is None or not cell["samples"]:
            return None
        sample_refs = [cell["samples"][seed] for seed in sorted(cell["samples"], key=lambda x: int(x))]
        samples = [self._exact[reference] for reference in sample_refs]
        reusable = [sample for sample in samples if _reusable_side_effects(sample.get("side_effects"))]
        if not reusable:
            return None
        index = choice_index(
            len(reusable),
            root_seed=context["root_seed"],
            replica=context["replica"],
            domain=context["domain"],
            logical_event=context["logical_event"],
            draw_index=context["draw_index"],
        )
        sample = reusable[index]
        if sha256_json(sample["result"]) != sample.get("result_sha256"):
            raise KernelIntegrityError("empirical kernel result hash mismatch")
        if sha256_json(sample.get("side_effects")) != sample.get("side_effects_sha256"):
            raise KernelIntegrityError("empirical kernel poststate hash mismatch")
        self._draw_counts[key] = self._draw_counts.get(key, 0) + 1
        validation = cell.get("validation")
        validated = isinstance(validation, dict) and validation.get("status") == "VALIDATED"
        return clone_json({
            "result": sample["result"],
            "poststate": sample["side_effects"],
            "outcome_method": "EMPIRICAL_KERNEL",
            "evidence_level": "VALIDATED_APPROXIMATION" if validated else "PREVIEW",
            "source": "EMPIRICAL_KERNEL_JOINT_OBSERVED_RESULT",
            "model_version": MODEL_VERSION,
            "cell_key": key,
            "requested_seed": normalized["seed"],
            "selected_source_seed": sample["seed"],
            "independent_source_seed_count": len(cell["samples"]),
            "source_observation_count": int(cell["source_observation_count"]),
            "extraction_draw_count": self._draw_counts[key],
            "validation_id": validation.get("validation_id") if validated else None,
        })

    def statistics(self) -> dict[str, Any]:
        validated = sum(
            1 for cell in self._cells.values()
            if isinstance(cell.get("validation"), dict) and cell["validation"].get("status") == "VALIDATED"
        )
        return {
            "schema_version": KERNEL_SCHEMA_VERSION,
            "source_fingerprint": self.source_fingerprint,
            "exact_entries": len(self._exact),
            "kernel_cells": len(self._cells),
            "independent_source_seeds": sum(len(cell["samples"]) for cell in self._cells.values()),
            "source_observations": sum(int(cell["source_observation_count"]) for cell in self._cells.values()),
            "extraction_draws": sum(self._draw_counts.values()),
            "validated_cells": validated,
        }

    def to_payload(self) -> dict[str, Any]:
        return clone_json({
            "schema_version": KERNEL_SCHEMA_VERSION,
            "model_version": MODEL_VERSION,
            "source_fingerprint": self.source_fingerprint,
            "exact_entries": self._exact,
            "cells": self._cells,
        })

    @classmethod
    def from_payload(cls, payload: Any) -> "BattleKernelBank":
        value = clone_json(payload)
        if not isinstance(value, dict) or value.get("schema_version") != KERNEL_SCHEMA_VERSION:
            raise KernelInputError("unsupported battle kernel payload schema")
        if value.get("model_version") != MODEL_VERSION:
            raise KernelInputError("unsupported battle kernel model version")
        bank = cls(value.get("source_fingerprint"))
        exact_entries = value.get("exact_entries")
        cells = value.get("cells")
        if not isinstance(exact_entries, dict) or not isinstance(cells, dict):
            raise KernelInputError("battle kernel exact_entries and cells must be objects")
        bank._exact = clone_json(exact_entries)
        bank._cells = clone_json(cells)
        bank._validate_integrity()
        return bank

    def _validate_integrity(self) -> None:
        for key, entry in self._exact.items():
            if not isinstance(key, str) or len(key) != 64 or not isinstance(entry, dict):
                raise KernelIntegrityError("invalid exact cache entry")
            if entry.get("source_fingerprint") != self.source_fingerprint:
                raise KernelIntegrityError("stored exact source fingerprint mismatch")
            request = {"snapshots": entry.get("snapshots"), "encounter": entry.get("encounter"),
                       "seed": entry.get("seed")}
            if exact_key(request, source_fingerprint=self.source_fingerprint) != key:
                raise KernelIntegrityError("stored exact input hash mismatch")
            if sha256_json(entry.get("result")) != entry.get("result_sha256"):
                raise KernelIntegrityError("stored exact result hash mismatch")
            if sha256_json(entry.get("side_effects")) != entry.get("side_effects_sha256"):
                raise KernelIntegrityError("stored exact poststate hash mismatch")
            if entry.get("request_hash") != key:
                raise KernelIntegrityError("stored exact request hash mismatch")
        for key, cell in self._cells.items():
            if not isinstance(key, str) or len(key) != 64 or not isinstance(cell, dict):
                raise KernelIntegrityError("invalid kernel cell")
            expected = sha256_json({
                "schema_version": KERNEL_SCHEMA_VERSION,
                "source_fingerprint": self.source_fingerprint,
                "snapshots": cell.get("snapshots"),
                "encounter": cell.get("encounter"),
            })
            if expected != key or cell.get("cell_key") != key:
                raise KernelIntegrityError("stored kernel cell hash mismatch")
            samples = cell.get("samples")
            if not isinstance(samples, dict):
                raise KernelIntegrityError("kernel samples must be an object")
            if cell.get("source_fingerprint") != self.source_fingerprint:
                raise KernelIntegrityError("kernel cell source fingerprint mismatch")
            observed_count = cell.get("source_observation_count")
            if type(observed_count) is not int or observed_count < len(samples):
                raise KernelIntegrityError("kernel source observation count is invalid")
            for seed_text, exact_ref in samples.items():
                if not isinstance(exact_ref, str) or len(exact_ref) != 64:
                    raise KernelIntegrityError("kernel sample exact reference is invalid")
                sample = self._exact.get(exact_ref)
                if not isinstance(sample, dict) or str(sample.get("seed")) != seed_text:
                    raise KernelIntegrityError("kernel sample seed index mismatch")
                if sha256_json(sample.get("result")) != sample.get("result_sha256"):
                    raise KernelIntegrityError("kernel sample result hash mismatch")
                if sha256_json(sample.get("side_effects")) != sample.get("side_effects_sha256"):
                    raise KernelIntegrityError("kernel sample poststate hash mismatch")
                if sample.get("request_hash") != exact_ref:
                    raise KernelIntegrityError("kernel sample is not identical to its exact entry")
                if sample.get("cell_key") != key:
                    raise KernelIntegrityError("kernel sample cell link mismatch")
