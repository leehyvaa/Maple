"""Natural RunBattle oracle capture and fail-closed battle-provider implementation."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Callable

try:
    from .battle_kernel import (
        BattleKernelBank, KernelInputError, canonical, clone_json, exact_key, sha256_json,
        validate_authored_battle_result,
    )
    from .kernel_store import KernelStore, bank_id_for_payload
except ImportError:  # standalone test import compatibility
    from battle_kernel import (
        BattleKernelBank, KernelInputError, canonical, clone_json, exact_key, sha256_json,
        validate_authored_battle_result,
    )
    from kernel_store import KernelStore, bank_id_for_payload


PROVIDER_MODEL_VERSION = "battle-oracle-provider-v1"

# Current source properties mutated directly or initialized on the RunBattle call graph.
# A cached/modelled result is reusable only when this whole schema was captured after
# an oracle call and can be replayed before returning to authored downstream logic.
SINGLETON_STATE_SCHEMA_V1: dict[str, tuple[str, ...]] = {
    "_HeadlessCombatLogic": (
        "StepMs", "NormalMaxTicks", "BossMaxTicks", "MaxCues", "MaxUnits",
        "MaxProjectiles", "MaxEffectDepth", "SimRuleVersion", "IsReady",
    ),
    "_HeadlessCombatActionLogic": ("CombatConstsScratch",),
    "_HeadlessCombatResultLogic": (
        "DroppedCueCount", "DamageEventCount", "DegradedCueCount",
        "CueBudgetErrorLogged", "CueDegradeLogged",
    ),
    "_HeadlessCombatDamageResolutionLogic": ("DamageEffectScratch", "DamageDefenderScratch"),
    "_PlacementCombatGridLogic": ("Distances", "Neighbors", "CellCount", "Columns", "TeamColumns"),
    "_CombatRuntimeCatalogLogic": ("Integers", "Strings", "RoleAliases", "RangedWeaponAliases", "IsReady"),
    "_CombatSpatialCatalogLogic": ("Rules", "WeaponRules", "IsReady"),
    "_CombatDefinitionRepositoryLogic": (
        "CombatSkills", "CombatEncounters", "CombatRules", "CombatEffectNodes",
        "CombatEffectChildren", "IsReady",
    ),
}

# These objects are immutable after their authored lazy loader succeeds.  The
# poststate stores only their content hash and restore invokes the authored loader
# before verifying it.  This avoids embedding the same large catalog/hex-grid
# tables in every observed battle.
STATIC_SINGLETON_RECONSTRUCTORS: dict[str, str] = {
    "_PlacementCombatGridLogic": "EnsureGeometry",
    "_CombatRuntimeCatalogLogic": "EnsureLoaded",
    "_CombatSpatialCatalogLogic": "EnsureLoaded",
    "_CombatDefinitionRepositoryLogic": "EnsureLoaded",
}


def _capture_object_fields(case: Any, object_name: str, fields: tuple[str, ...]) -> dict[str, Any]:
    g = case.lua.globals()
    obj = g[object_name]
    if obj is None:
        raise RuntimeError(f"battle singleton unavailable: {object_name}")
    values: dict[str, Any] = {}
    for field in fields:
        try:
            values[field] = _http_plain(case, obj[field])
        except Exception as exc:
            raise RuntimeError(f"battle singleton state is not JSON-safe: {object_name}.{field}") from exc
    return values


def _http_plain(case: Any, value: Any) -> Any:
    g = case.lua.globals()
    raw = str(g._HttpService.JSONEncode(g._HttpService, value))
    return json.loads(raw)


def _http_lua(case: Any, value: Any) -> Any:
    g = case.lua.globals()
    raw = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return g._HttpService.JSONDecode(g._HttpService, raw)


def capture_singleton_state(case: Any) -> dict[str, Any]:
    g = case.lua.globals()
    objects: dict[str, Any] = {}
    for object_name, fields in SINGLETON_STATE_SCHEMA_V1.items():
        objects[object_name] = _capture_object_fields(case, object_name, fields)
    return {"schema_version": 1, "objects": objects}


def apply_singleton_state(case: Any, state: Any) -> None:
    value = clone_json(state)
    if not isinstance(value, dict) or type(value.get("schema_version")) is not int \
            or value.get("schema_version") != 1 or not isinstance(value.get("objects"), dict):
        raise RuntimeError("unsupported battle singleton state schema")
    expected_objects = set(SINGLETON_STATE_SCHEMA_V1)
    if set(value["objects"]) != expected_objects:
        raise RuntimeError("battle singleton state object set mismatch")
    g = case.lua.globals()
    staged: list[tuple[Any, str, Any]] = []
    for object_name, fields in SINGLETON_STATE_SCHEMA_V1.items():
        obj = g[object_name]
        if obj is None:
            raise RuntimeError(f"battle singleton unavailable during replay: {object_name}")
        values = value["objects"].get(object_name)
        if not isinstance(values, dict) or set(values) != set(fields):
            raise RuntimeError(f"battle singleton field set mismatch: {object_name}")
        for field in fields:
            raw = values[field]
            staged.append((obj, field, _http_lua(case, raw) if isinstance(raw, (dict, list)) else raw))
    for obj, field, raw in staged:
        obj[field] = raw


def capture_poststate(case: Any, *, external_rng_draws: int = 0,
                      external_rng_reseeds: int = 0) -> dict[str, Any]:
    """Capture the complete reusable RunBattle host post-state.

    The external RNG counters describe calls observed while the original RunBattle
    executed.  A nonzero value is retained as evidence but makes the observation
    ineligible for cache/model substitution.
    """
    for name, value in (("external_rng_draws", external_rng_draws),
                        ("external_rng_reseeds", external_rng_reseeds)):
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer")
    mutable: dict[str, Any] = {}
    static_references: dict[str, Any] = {}
    for object_name, fields in SINGLETON_STATE_SCHEMA_V1.items():
        values = _capture_object_fields(case, object_name, fields)
        if object_name in STATIC_SINGLETON_RECONSTRUCTORS:
            static_references[object_name] = {
                "reconstructor": STATIC_SINGLETON_RECONSTRUCTORS[object_name],
                "sha256": sha256_json(values),
            }
        else:
            mutable[object_name] = values
    return {
        "schema_version": 2,
        "mutable_state": mutable,
        "static_references": static_references,
        "external_rng_draws": external_rng_draws,
        "external_rng_reseeds": external_rng_reseeds,
    }


def restore_poststate(case: Any, poststate: Any) -> None:
    """Restore a reusable post-state or fail before mutating battle singletons."""
    value = clone_json(poststate)
    if not isinstance(value, dict) or type(value.get("schema_version")) is not int:
        raise RuntimeError("unsupported battle poststate schema")
    if type(value.get("external_rng_draws")) is not int or type(value.get("external_rng_reseeds")) is not int:
        raise RuntimeError("battle poststate external RNG evidence is missing")
    if value["external_rng_draws"] != 0 or value["external_rng_reseeds"] != 0:
        raise RuntimeError("battle poststate cannot replay external RNG side effects")
    if value["schema_version"] == 1:
        apply_singleton_state(case, value.get("singleton_state"))
        return
    if value["schema_version"] != 2:
        raise RuntimeError("unsupported battle poststate schema")
    mutable = value.get("mutable_state")
    static_references = value.get("static_references")
    expected_mutable = set(SINGLETON_STATE_SCHEMA_V1) - set(STATIC_SINGLETON_RECONSTRUCTORS)
    if not isinstance(mutable, dict) or set(mutable) != expected_mutable:
        raise RuntimeError("battle mutable poststate object set mismatch")
    if not isinstance(static_references, dict) or set(static_references) != set(STATIC_SINGLETON_RECONSTRUCTORS):
        raise RuntimeError("battle static poststate object set mismatch")
    g = case.lua.globals()
    for object_name, reconstructor in STATIC_SINGLETON_RECONSTRUCTORS.items():
        reference = static_references[object_name]
        if not isinstance(reference, dict) or reference.get("reconstructor") != reconstructor:
            raise RuntimeError(f"battle static poststate reconstructor mismatch: {object_name}")
        expected_hash = reference.get("sha256")
        if not isinstance(expected_hash, str) or len(expected_hash) != 64:
            raise RuntimeError(f"battle static poststate hash invalid: {object_name}")
        obj = g[object_name]
        if obj is None:
            raise RuntimeError(f"battle singleton unavailable during replay: {object_name}")
        method = obj[reconstructor]
        if method is None:
            raise RuntimeError(f"battle singleton reconstructor missing: {object_name}.{reconstructor}")
        rebuilt = method(obj)
        if reconstructor == "EnsureLoaded" and rebuilt is not True:
            raise RuntimeError(f"battle singleton reconstructor failed: {object_name}.{reconstructor}")
        actual = _capture_object_fields(case, object_name, SINGLETON_STATE_SCHEMA_V1[object_name])
        if sha256_json(actual) != expected_hash:
            raise RuntimeError(f"battle static poststate hash mismatch: {object_name}")
    staged: list[tuple[Any, str, Any]] = []
    for object_name, fields in SINGLETON_STATE_SCHEMA_V1.items():
        if object_name in STATIC_SINGLETON_RECONSTRUCTORS:
            continue
        obj = g[object_name]
        values = mutable.get(object_name)
        if obj is None or not isinstance(values, dict) or set(values) != set(fields):
            raise RuntimeError(f"battle mutable poststate field mismatch: {object_name}")
        for field in fields:
            raw = values[field]
            staged.append((obj, field, _http_lua(case, raw) if isinstance(raw, (dict, list)) else raw))
    for obj, field, raw in staged:
        obj[field] = raw


class ExternalRngMonitor:
    def __init__(self, case: Any) -> None:
        self.case = case
        self.draws = 0
        self.reseeds = 0
        self._random = None
        self._randomseed = None

    def __enter__(self) -> "ExternalRngMonitor":
        g = self.case.lua.globals()
        self._random = g.math.random
        self._randomseed = g.math.randomseed

        def random_proxy(*args: Any) -> Any:
            self.draws += 1
            return self._random(*args)

        def randomseed_proxy(*args: Any) -> Any:
            self.reseeds += 1
            return self._randomseed(*args)

        g.math.random = random_proxy
        g.math.randomseed = randomseed_proxy
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        g = self.case.lua.globals()
        g.math.random = self._random
        g.math.randomseed = self._randomseed


def monitor_external_rng(case: Any) -> ExternalRngMonitor:
    """Public helper for a host that owns the original RunBattle invocation."""
    return ExternalRngMonitor(case)


class BattleInstallation:
    def __init__(self, provider: "BattleProvider", case: Any, original: Any,
                 event_context: Any) -> None:
        self.provider = provider
        self.case = case
        self.original = original
        self.event_context = event_context
        self.records: list[dict[str, Any]] = []
        self._restored = False

    def _context_for(self, snapshots: Any, encounter: Any, seed: int) -> dict[str, Any]:
        raw = self.event_context
        if callable(raw):
            raw = raw(clone_json(snapshots), clone_json(encounter), seed)
        if raw is None:
            raw = {}
        if not isinstance(raw, dict):
            raise TypeError("battle event_context must be an object or callable returning an object")
        context = clone_json(raw)
        context.setdefault("source_fingerprint", self.provider.source_fingerprint)
        return context

    def _run_source(self, self_obj: Any, snapshots_lua: Any, encounter_lua: Any, seed: int,
                    request: dict[str, Any], *, fallback_reason: str | None = None) -> Any:
        with monitor_external_rng(self.case) as monitor:
            result_lua = self.original(self_obj, snapshots_lua, encounter_lua, seed)
        try:
            result = _http_plain(self.case, result_lua)
            validate_authored_battle_result(result, expected_seed=seed)
            poststate = capture_poststate(
                self.case, external_rng_draws=monitor.draws,
                external_rng_reseeds=monitor.reseeds)
        except Exception as exc:
            self.records.append({
                "outcome_method": "EXACT_SOURCE",
                "capture_status": "NON_REUSABLE_SOURCE_CAPTURE",
                "capture_error_type": type(exc).__name__,
                "capture_error_message": str(exc)[:180],
                "external_rng_draws": monitor.draws,
                "external_rng_reseeds": monitor.reseeds,
            })
            return result_lua
        try:
            self.provider.observe(
                request,
                result,
                poststate=poststate,
                provenance={"collector": "BattleInstallation"},
            )
        except Exception as exc:
            self.records.append({
                "outcome_method": "EXACT_SOURCE",
                "capture_status": "NON_REUSABLE_SOURCE_CAPTURE",
                "capture_error_type": type(exc).__name__,
                "external_rng_draws": monitor.draws,
                "external_rng_reseeds": monitor.reseeds,
            })
            return result_lua
        self.records.append({
            "outcome_method": "EXACT_SOURCE",
            "capture_status": (
                "REUSABLE_SOURCE_CAPTURE"
                if monitor.draws == 0 and monitor.reseeds == 0
                else "NON_REUSABLE_EXTERNAL_RNG"
            ),
            "exact_key": exact_key(request, source_fingerprint=self.provider.source_fingerprint),
            "external_rng_draws": monitor.draws,
            "external_rng_reseeds": monitor.reseeds,
            **({"fallback_reason": fallback_reason} if fallback_reason else {}),
        })
        return result_lua

    def wrapper(self, self_obj: Any, snapshots_lua: Any, encounter_lua: Any, seed_raw: Any) -> Any:
        if type(seed_raw) not in {int, float} or int(seed_raw) != seed_raw:
            return self.original(self_obj, snapshots_lua, encounter_lua, seed_raw)
        seed = int(seed_raw)
        snapshots = _http_plain(self.case, snapshots_lua)
        encounter = _http_plain(self.case, encounter_lua)
        request = {
            "snapshots": snapshots,
            "encounter": encounter,
            "seed": seed,
            "context": self._context_for(snapshots, encounter, seed),
        }
        resolution = self.provider.resolve(request)
        if resolution is None:
            return self._run_source(self_obj, snapshots_lua, encounter_lua, seed, request)
        try:
            selected_source_seed = resolution.get(
                "selected_source_seed", resolution.get("source_seed", seed))
            validate_authored_battle_result(
                resolution.get("result"), expected_seed=selected_source_seed)
            restore_poststate(self.case, resolution.get("poststate"))
        except Exception as exc:
            # A cache/model hit is optional.  If the frozen post-state cannot be
            # restored exactly, execute the authored source instead of returning a
            # partially reconstructed battle environment.
            return self._run_source(
                self_obj, snapshots_lua, encounter_lua, seed, request,
                fallback_reason=f"{type(exc).__name__}:{str(exc)[:180]}")
        self.records.append({
            "outcome_method": resolution["outcome_method"],
            "evidence_level": resolution["evidence_level"],
            "exact_key": resolution.get("exact_key"),
            "cell_key": resolution.get("cell_key"),
            "requested_seed": seed,
            "selected_source_seed": resolution.get("selected_source_seed", resolution.get("source_seed")),
            "independent_source_seed_count": resolution.get("independent_source_seed_count"),
            "extraction_draw_count": resolution.get("extraction_draw_count"),
        })
        return _http_lua(self.case, resolution["result"])

    def restore(self) -> None:
        if self._restored:
            return
        g = self.case.lua.globals()
        g._HeadlessCombatLogic.RunBattle = self.original
        self._restored = True

    def __enter__(self) -> "BattleInstallation":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.restore()


class BattleProvider:
    """Reference collector plus exact/empirical resolver for the fast host boundary."""

    CAPTURE_PURPOSES = frozenset({
        "RUNTIME_NATURAL",
        "PRECOMPUTE_NATURAL",
        "PRECOMPUTE_SENSITIVITY",
    })

    def __init__(self, *, source_fingerprint: str, bank: BattleKernelBank | None = None,
                 bank_id: str | None = None, allow_empirical_kernel: bool = True,
                 capture_purpose: str = "RUNTIME_NATURAL",
                 collection_only: bool = False,
                 max_observed_entries: int = 128,
                 max_observed_bytes: int = 64 * 1024 * 1024) -> None:
        if not isinstance(source_fingerprint, str) or not source_fingerprint:
            raise ValueError("source_fingerprint must be nonempty")
        if capture_purpose not in self.CAPTURE_PURPOSES:
            raise ValueError("capture_purpose is unsupported")
        self.source_fingerprint = source_fingerprint
        source_bank = bank or BattleKernelBank(source_fingerprint)
        if source_bank.source_fingerprint != source_fingerprint:
            raise ValueError("battle bank source fingerprint differs from provider")
        # Runtime resolution sees a private snapshot of the supplied revision.
        # Source observations go to a separate builder and can never warm this bank.
        self._frozen_bank = BattleKernelBank.from_payload(source_bank.to_payload())
        self.observed_builder = BattleKernelBank(source_fingerprint)
        self.bank_id = bank_id or ("kernel-" + bank_id_for_payload(self._frozen_bank.to_payload()))
        self.allow_empirical_kernel = bool(allow_empirical_kernel)
        self.capture_purpose = capture_purpose
        if type(collection_only) is not bool:
            raise TypeError("collection_only must be boolean")
        if type(max_observed_entries) is not int or not 1 <= max_observed_entries <= 100000:
            raise ValueError("max_observed_entries must be an integer in 1..100000")
        if type(max_observed_bytes) is not int or not 1024 <= max_observed_bytes <= 128 * 1024 * 1024:
            raise ValueError("max_observed_bytes must be an integer in 1024..134217728")
        self.collection_only = collection_only
        self.max_observed_entries = max_observed_entries
        self.max_observed_bytes = max_observed_bytes
        self._observed_bytes = 0
        self._capture_dropped_count = 0
        self._capture_error_count = 0
        self.model_version = PROVIDER_MODEL_VERSION

    @classmethod
    def from_frozen_bank(cls, path: str | Path, *, source_fingerprint: str,
                         allow_empirical_kernel: bool = True) -> "BattleProvider":
        bank, bank_id = KernelStore.load(
            path, expected_source_fingerprint=source_fingerprint
        )
        return cls(
            source_fingerprint=source_fingerprint,
            bank=bank,
            bank_id=bank_id,
            allow_empirical_kernel=allow_empirical_kernel,
            capture_purpose="RUNTIME_NATURAL",
            collection_only=False,
        )

    def resolve(self, request: dict[str, Any]) -> dict[str, Any] | None:
        if self.collection_only:
            return None
        exact = self._frozen_bank.resolve_exact(request)
        if exact is not None:
            exact["kernel_bank_id"] = self.bank_id
            exact["model_version"] = self.model_version
            exact["requested_seed"] = int(request["seed"])
            exact["selected_source_seed"] = int(exact["source_seed"])
            return exact
        if not self.allow_empirical_kernel:
            return None
        empirical = self._frozen_bank.resolve_empirical(request)
        if empirical is None:
            return None
        empirical["kernel_bank_id"] = self.bank_id
        empirical["model_version"] = self.model_version
        return empirical

    def observe(self, request: dict[str, Any], result: dict[str, Any], *, poststate: Any = None,
                side_effects: Any = None, provenance: Any = None) -> None:
        if poststate is not None and side_effects is not None:
            raise TypeError("pass poststate, not both poststate and side_effects")
        effective_poststate = poststate if poststate is not None else side_effects
        source_provenance = clone_json(provenance) if provenance is not None else {}
        if not isinstance(source_provenance, dict):
            raise TypeError("battle provenance must be an object")
        source_provenance["capture_purpose"] = self.capture_purpose
        source_provenance["kind"] = (
            "SENSITIVITY_RUNBATTLE_ORACLE"
            if self.capture_purpose == "PRECOMPUTE_SENSITIVITY"
            else "NATURAL_RUNBATTLE_ORACLE"
        )
        encounter = request.get("encounter") if isinstance(request, dict) else None
        monsters = encounter.get("monsters") if isinstance(encounter, dict) else None
        has_boss = isinstance(monsters, list) and any(
            isinstance(monster, dict) and monster.get("boss") is True for monster in monsters
        )
        source_provenance["encounter_kind"] = (
            str(encounter.get("kind", "")) if isinstance(encounter, dict) else "")
        source_provenance["input_scope"] = (
            "BOSS_PERSISTENT_HP_EXACT_INPUT_BOUND"
            if has_boss
            else "FULL_SNAPSHOT_ENCOUNTER_EXACT_INPUT_BOUND"
        )
        try:
            estimated = len(canonical({
                "request": request,
                "result": result,
                "poststate": effective_poststate,
                "provenance": source_provenance,
            }).encode("utf-8"))
            observed = self.observed_builder.statistics()
            if observed["exact_entries"] >= self.max_observed_entries \
                    or self._observed_bytes + estimated > self.max_observed_bytes:
                self._capture_dropped_count += 1
                return
            self.observed_builder.observe(
                request,
                result,
                side_effects=effective_poststate,
                provenance=source_provenance,
            )
            self._observed_bytes += estimated
        except Exception:
            self._capture_error_count += 1
            raise

    def freeze_observations(self, directory: str | Path,
                            *, prefix: str = "acceleration_kernel") -> tuple[Path, str]:
        if not self.capture_purpose.startswith("PRECOMPUTE_"):
            raise RuntimeError("only an explicit PRECOMPUTE provider may publish observed battles")
        path = KernelStore.freeze(self.observed_builder, directory, prefix=prefix)
        _, bank_id = KernelStore.load(path, expected_source_fingerprint=self.source_fingerprint)
        return path, bank_id

    def freeze_collected(self, directory: str | Path,
                         *, prefix: str = "acceleration_kernel") -> tuple[Path, str]:
        return self.freeze_observations(directory, prefix=prefix)

    def collected_bank(self) -> BattleKernelBank:
        return BattleKernelBank.from_payload(self.observed_builder.to_payload())

    def install(self, case: Any, event_context: Any = None) -> BattleInstallation:
        g = case.lua.globals()
        logic = g._HeadlessCombatLogic
        if logic is None or logic.RunBattle is None:
            raise RuntimeError("HeadlessCombatLogic.RunBattle is unavailable")
        original = logic.RunBattle
        installation = BattleInstallation(self, case, original, event_context)
        logic.RunBattle = installation.wrapper
        return installation

    def statistics(self) -> dict[str, Any]:
        result = self._frozen_bank.statistics()
        observed = self.observed_builder.statistics()
        result.update({
            "kernel_bank_id": self.bank_id,
            "model_version": self.model_version,
            "allow_empirical_kernel": self.allow_empirical_kernel,
            "capture_purpose": self.capture_purpose,
            "collection_only": self.collection_only,
            "observed_bytes_estimate": self._observed_bytes,
            "max_observed_entries": self.max_observed_entries,
            "max_observed_bytes": self.max_observed_bytes,
            "capture_dropped_count": self._capture_dropped_count,
            "capture_error_count": self._capture_error_count,
            "observed_builder": observed,
        })
        return result
