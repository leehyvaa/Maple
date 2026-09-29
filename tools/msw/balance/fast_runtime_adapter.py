"""Long-horizon runtime that keeps authored domains and accelerates RunBattle only."""
from __future__ import annotations

import contextlib
import copy
import importlib
import time
from pathlib import Path
from typing import Any, Iterator

try:
    from .battle_oracle import BattleInstallation, BattleProvider
    from .fast_expedition import FastProviderProxy, advance_lightweight, run_lightweight_live
    from .runtime_adapter import RuntimeAdapter, _json_clone, _safe_int
    from .source_recipe_cache import SourceRecipeCache, SnapshotHarnessRegexPatch
except ImportError:
    from battle_oracle import BattleInstallation, BattleProvider
    from fast_expedition import FastProviderProxy, advance_lightweight, run_lightweight_live
    from runtime_adapter import RuntimeAdapter, _json_clone, _safe_int
    from source_recipe_cache import SourceRecipeCache, SnapshotHarnessRegexPatch


class FastRuntimeAdapter(RuntimeAdapter):
    """RuntimeAdapter with source-owned accounting and an analysis-only battle provider."""

    def __init__(self, snapshot_root: Path, scenario: dict, *, battle_provider: Any | None = None) -> None:
        if not isinstance(scenario, dict):
            raise TypeError("scenario must be a dict")
        fast_scenario = _json_clone(scenario)
        runtime_input = fast_scenario.setdefault("runtime", {})
        if runtime_input is None:
            runtime_input = {}
            fast_scenario["runtime"] = runtime_input
        if not isinstance(runtime_input, dict):
            raise ValueError("scenario.runtime must be an object")
        # The native JSON port has complete-expedition parity coverage and cuts the
        # host serialization hot path.  This default is scoped to FastRuntimeAdapter.
        runtime_input.setdefault("fast_json", True)
        runtime_input.setdefault("source_recipe_cache", True)
        super().__init__(snapshot_root, fast_scenario)

        runtime = self.scenario.get("runtime", {}) or {}
        self.source_recipe_cache_enabled = runtime.get("source_recipe_cache", True)
        if type(self.source_recipe_cache_enabled) is not bool:
            raise ValueError("runtime.source_recipe_cache must be boolean")
        self._source_recipe_cache = SourceRecipeCache(
            self.snapshot.snapshot_id, enabled=self.source_recipe_cache_enabled)
        self._source_recipe_patch: SnapshotHarnessRegexPatch | None = None
        self._source_recipe_install_reason = "HARNESS_MODULE_UNAVAILABLE"
        harness = self._modules._snapshot_modules.get("mlua_test_harness")
        harness_info = self.snapshot.manifest.get("files", {}).get("tools/msw/mlua_test_harness.py")
        expected_harness_sha = harness_info.get("sha256") if isinstance(harness_info, dict) else None
        if harness is not None and isinstance(expected_harness_sha, str):
            try:
                patch = SnapshotHarnessRegexPatch(
                    harness, self._source_recipe_cache,
                    expected_harness_source_sha256=expected_harness_sha)
                patch.install()
                self._source_recipe_patch = patch
                self._source_recipe_install_reason = patch.reason
            except Exception as exc:
                # Optimization installation must never make the authored host unavailable.
                self._source_recipe_install_reason = "INSTALL_EXCEPTION:" + type(exc).__name__
        elif harness is not None:
            self._source_recipe_install_reason = "HARNESS_MANIFEST_HASH_UNAVAILABLE"
        self.mode = str(runtime.get("mode", "HYBRID"))
        if self.mode not in {"HYBRID", "BULK_FAST"}:
            raise ValueError("FastRuntimeAdapter runtime.mode must be HYBRID or BULK_FAST")
        self.quality = str(runtime.get("quality", "PREVIEW"))
        if self.quality not in {"PREVIEW", "VALIDATED"}:
            raise ValueError("runtime.quality must be PREVIEW or VALIDATED")
        self.max_reference_battles = _safe_int(
            runtime.get("max_reference_battles", 16), "max_reference_battles", minimum=0)
        if self.max_reference_battles > 100000:
            raise ValueError("max_reference_battles exceeds bounded offline runtime limit")

        kernel_bank = runtime.get("kernel_bank")
        if kernel_bank is not None and (not isinstance(kernel_bank, str) or not kernel_bank.strip()):
            raise ValueError("runtime.kernel_bank must be a nonempty path string")
        injected = battle_provider is not None
        if battle_provider is None and kernel_bank:
            bank_path = Path(kernel_bank)
            if not bank_path.is_absolute():
                bank_path = Path.cwd() / bank_path
            if not bank_path.is_file():
                raise ValueError(f"runtime.kernel_bank does not exist: {bank_path}")
            battle_provider = BattleProvider.from_frozen_bank(
                bank_path, source_fingerprint=self.snapshot.snapshot_id,
                allow_empirical_kernel=True)
        elif battle_provider is None:
            battle_provider = BattleProvider(
                source_fingerprint=self.snapshot.snapshot_id,
                allow_empirical_kernel=True)
        if getattr(battle_provider, "source_fingerprint", None) != self.snapshot.snapshot_id:
            raise ValueError("battle provider source_fingerprint does not match runtime snapshot")
        self.battle_provider = battle_provider
        # A newly-created mutable bank is a reference collector only.  Reusing it
        # across accounts would make model coverage depend on account execution order.
        self._collect_only = not injected and not kernel_bank
        self._battle_stats: dict[str, Any] = {
            "installations": 0,
            "requests": 0,
            "reference_battles": 0,
            "model_battles": 0,
            "provider_misses": 0,
            "restore_fallbacks": 0,
            "reference_ms": 0.0,
            "model_ms": 0.0,
        }
        self._fast_handles: dict[int, dict[str, Any]] = {}
        self._active_fast_bucket: dict[str, Any] | None = None
        # League uses a temporary authored squad.  Keep the lightweight scheduler
        # batching there, but do not cross the Lua/Python battle-provider boundary:
        # league battles stay source-exact while ordinary expeditions remain eligible
        # for source/cache/model battle acceleration.
        self._force_source_battle_depth = 0

    def create_account(self, seed: int, profile: dict) -> object:
        recipe_before = self.source_recipe_cache_statistics()
        handle = super().create_account(seed, profile)
        self._fast_handles[id(handle)] = {
            "root_seed": int(seed),
            "replica": 0,
            "reference_battles": 0,
            "requests": 0,
            "model_battles": 0,
            "provider_misses": 0,
            "restore_fallbacks": 0,
            "reference_ms": 0.0,
            "model_ms": 0.0,
            "battle_index": 0,
            "active_expedition_index": None,
            "active_model_rows": [],
            "active_light_evidence": None,
            "pending_model_error": None,
            "source_recipe_before": recipe_before,
        }
        return handle

    def source_recipe_cache_statistics(self) -> dict[str, Any]:
        stats = self._source_recipe_cache.statistics()
        stats["installed"] = bool(self._source_recipe_patch is not None and self._source_recipe_patch.installed)
        stats["install_reason"] = self._source_recipe_install_reason
        return _json_clone(stats)

    @staticmethod
    def _source_recipe_delta(after: dict[str, Any], before: dict[str, Any]) -> dict[str, int]:
        keys = (
            "method_findall_calls", "method_findall_hits", "method_findall_misses",
            "compound_sub_calls", "compound_sub_hits", "compound_sub_misses",
            "bypass_disabled", "bypass_unrecognized", "bypass_unregistered_callback",
            "bypass_unsafe_callback", "capacity_skips", "evictions",
            "exact_input_guard_failures", "code_fingerprint_hits",
            "code_fingerprint_misses", "code_fingerprint_evictions",
            "delegate_findall_calls", "delegate_sub_calls",
        )
        return {key: int(after.get(key, 0)) - int(before.get(key, 0)) for key in keys}

    def finish_analysis_context(self, handle: object) -> dict[str, Any]:
        """Release account-local fast-host bookkeeping after report finalization."""
        self._handle_state(handle)
        bucket = self._fast_handles.get(id(handle))
        if bucket is None:
            raise ValueError("fast runtime account context is unavailable")
        if self._active_fast_bucket is bucket:
            raise RuntimeError("cannot finish an analysis context while it is executing")
        self._fast_handles.pop(id(handle), None)
        recipe_after = self.source_recipe_cache_statistics()
        recipe_before = bucket.get("source_recipe_before") or {}
        return {
            "requests": int(bucket["requests"]),
            "reference_battles": int(bucket["reference_battles"]),
            "model_battles": int(bucket["model_battles"]),
            "provider_misses": int(bucket["provider_misses"]),
            "restore_fallbacks": int(bucket["restore_fallbacks"]),
            "reference_ms": round(float(bucket["reference_ms"]), 3),
            "model_ms": round(float(bucket["model_ms"]), 3),
            "battle_events": int(bucket["battle_index"]),
            "reference_budget": self.max_reference_battles,
            "light_host": copy.deepcopy(bucket.get("active_light_evidence")),
            "source_recipe_cache": {
                "enabled": recipe_after["enabled"],
                "installed": recipe_after["installed"],
                "install_reason": recipe_after["install_reason"],
                "entries": recipe_after["entries"],
                "bytes_estimate": recipe_after["bytes_estimate"],
                "max_entries": recipe_after["max_entries"],
                "max_bytes": recipe_after["max_bytes"],
                "code_fingerprint_entries": recipe_after["code_fingerprint_entries"],
                "max_code_fingerprints": recipe_after["max_code_fingerprints"],
                "delta": self._source_recipe_delta(recipe_after, recipe_before),
            },
        }

    def set_analysis_context(self, handle: object, *, root_seed: int, replica: int) -> None:
        """Bind the account runner's stable analysis coordinates to this handle."""
        self._handle_state(handle)
        bucket = self._fast_handles.get(id(handle))
        if bucket is None:
            raise ValueError("fast runtime account context is unavailable")
        bucket["root_seed"] = _safe_int(root_seed, "root_seed")
        bucket["replica"] = _safe_int(replica, "replica")

    def capabilities(self) -> dict[str, Any]:
        base = super().capabilities()
        base["acceleration"] = {
            "mode": self.mode,
            "quality": self.quality,
            "maxReferenceBattlesPerAccount": self.max_reference_battles,
            "battleProvider": type(self.battle_provider).__name__,
            "collectOnly": self._collect_only,
            "nativeJson": bool(self.fast_json),
            "sourceRecipeCache": {
                "enabled": self.source_recipe_cache_enabled,
                "installed": bool(self._source_recipe_patch is not None and self._source_recipe_patch.installed),
                "reason": self._source_recipe_install_reason,
            },
            "combatCallsites": {
                "autoMonster": "SUPPORTED_HEADLESS_RUNBATTLE",
                "autoRival": "SUPPORTED_HEADLESS_RUNBATTLE",
                "leagueAuto": "SUPPORTED_VIA_EXECUTE_EXPEDITION",
                "manualPlayerRun": "UNSUPPORTED_BY_FAST_RUNTIME_ENTRYPOINT",
                "fixtureBattles": "OUTSIDE_BALANCE_RUNTIME",
            },
        }
        return base

    def battle_statistics(self) -> dict[str, Any]:
        result = _json_clone(self._battle_stats)
        stats = getattr(self.battle_provider, "statistics", None)
        if callable(stats):
            result["provider"] = _json_clone(stats())
        return result

    @staticmethod
    def _stats_delta(after: dict[str, Any], before: dict[str, Any]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key in ("installations", "requests", "reference_battles", "model_battles",
                    "provider_misses", "restore_fallbacks"):
            result[key] = int(after.get(key, 0)) - int(before.get(key, 0))
        for key in ("reference_ms", "model_ms"):
            result[key] = round(float(after.get(key, 0.0)) - float(before.get(key, 0.0)), 3)
        return result

    def _event_context(self, _snapshots: Any, _encounter: Any, _seed: int) -> dict[str, Any]:
        bucket = self._active_fast_bucket
        if bucket is None:
            raise RuntimeError("battle event context requested outside an account execution")
        index = int(bucket["battle_index"])
        bucket["battle_index"] = index + 1
        return {
            "source_fingerprint": self.snapshot.snapshot_id,
            "root_seed": int(bucket["root_seed"]),
            "replica": int(bucket["replica"]),
            "domain": "battle_kernel",
            "logical_event": f"expedition:{bucket['active_expedition_index']}:battle",
            "draw_index": index,
        }

    def _install_battle_provider(self, case: Any) -> None:
        bucket = self._active_fast_bucket
        if bucket is None:
            raise RuntimeError("fast battle provider installed without an active account")
        proxy = FastProviderProxy(
            self.battle_provider,
            quality=self.quality,
            collect_only=self._collect_only,
            active_bucket=lambda: self._active_fast_bucket,
            global_stats=self._battle_stats,
        )
        self._battle_stats["installations"] += 1
        g = case.lua.globals()
        logic = g._HeadlessCombatLogic
        if logic is None or logic.RunBattle is None:
            raise RuntimeError("HeadlessCombatLogic.RunBattle is unavailable at fast host boundary")
        source_run_battle = logic.RunBattle

        def guarded_source(self_obj: Any, snapshots: Any, encounter: Any, seed: Any) -> Any:
            active = self._active_fast_bucket
            if active is None:
                raise RuntimeError("source battle called outside an account execution")
            if int(active["reference_battles"]) >= self.max_reference_battles:
                active["pending_model_error"] = (
                    "MODEL_COVERAGE_INCOMPLETE"
                    if proxy.quality_rejected or proxy.model_candidate_present else "BUDGET_EXHAUSTED")
                raise RuntimeError("REFERENCE_BATTLE_BUDGET_EXHAUSTED")
            active["reference_battles"] = int(active["reference_battles"]) + 1
            self._battle_stats["reference_battles"] += 1
            started = time.perf_counter()
            try:
                return source_run_battle(self_obj, snapshots, encounter, seed)
            finally:
                elapsed = (time.perf_counter() - started) * 1000.0
                self._battle_stats["reference_ms"] += elapsed
                active["reference_ms"] = float(active["reference_ms"]) + elapsed

        installation = BattleInstallation(proxy, case, guarded_source, self._event_context)

        def tracked_run_battle(self_obj: Any, snapshots: Any, encounter: Any, seed: Any) -> Any:
            started = time.perf_counter()
            result = installation.wrapper(self_obj, snapshots, encounter, seed)
            candidate = proxy.take_model_candidate()
            if candidate is not None:
                self._battle_stats["model_battles"] += 1
                elapsed = (time.perf_counter() - started) * 1000.0
                self._battle_stats["model_ms"] += elapsed
                active = self._active_fast_bucket
                if active is None:
                    raise RuntimeError("model battle completed outside an account execution")
                active["model_battles"] = int(active["model_battles"]) + 1
                active["model_ms"] = float(active["model_ms"]) + elapsed
                active["active_model_rows"].append(candidate)
            elif proxy.take_restore_fallback():
                self._battle_stats["restore_fallbacks"] += 1
                active = self._active_fast_bucket
                if active is not None:
                    active["restore_fallbacks"] = int(active["restore_fallbacks"]) + 1
            return result

        logic.RunBattle = tracked_run_battle

    @contextlib.contextmanager
    def _live_dependency_patch(self, squad_id: str | None = None) -> Iterator[None]:
        with super()._live_dependency_patch(squad_id):
            if self._force_source_battle_depth > 0:
                yield
                return
            base_prepare = self._authored._prepare_account_components

            def prepare(case: Any, staged_account: dict[str, Any]) -> dict[str, Any]:
                bridged = base_prepare(case, staged_account)
                # The authored account bridge reloads several runtime classes after
                # _restore_authored_scheduler. Install only after that final reload so
                # HeadlessCombatLogic.RunBattle cannot be replaced underneath us.
                self._install_battle_provider(case)
                return bridged

            self._authored._prepare_account_components = prepare
            try:
                yield
            finally:
                self._authored._prepare_account_components = base_prepare

    @contextlib.contextmanager
    def _lightweight_live_patch(self) -> Iterator[None]:
        if self.mode != "BULK_FAST":
            yield
            return
        continuation_module = importlib.import_module(
            f"{__package__}.runtime_continuation_probe" if __package__ else "runtime_continuation_probe")
        original_run = self._authored.run_authored_live
        original_advance = continuation_module.advance

        def run(dispatch: dict[str, Any], *, max_commands: int = 192,
                legacy_writer: bool = False, inline_writer: bool = False,
                include_cold_reconnect: bool = False) -> dict[str, Any]:
            return run_lightweight_live(
                self, dispatch, max_commands=max_commands, legacy_writer=legacy_writer,
                inline_writer=inline_writer, include_cold_reconnect=include_cold_reconnect)

        def advance(adapter: Any, continuation: dict[str, Any], *, max_commands: int,
                    online_until_utc_ms: int | None) -> dict[str, Any]:
            if adapter is not self:
                return original_advance(
                    adapter, continuation, max_commands=max_commands,
                    online_until_utc_ms=online_until_utc_ms)
            return advance_lightweight(
                self, continuation, max_commands=max_commands,
                online_until_utc_ms=online_until_utc_ms)

        self._authored.run_authored_live = run
        continuation_module.advance = advance
        try:
            yield
        finally:
            self._authored.run_authored_live = original_run
            continuation_module.advance = original_advance

    @staticmethod
    def _model_transition(metadata: list[dict[str, Any]], *, settlement_applied: bool) -> dict[str, Any]:
        methods = {str(row["outcome_method"]) for row in metadata}
        levels = {str(row["evidence_level"]) for row in metadata}
        banks = {str(row["kernel_bank_id"]) for row in metadata}
        versions = {str(row["model_version"]) for row in metadata}
        requested = {int(row["requested_seed"]) for row in metadata}
        selected = {int(row["selected_source_seed"]) for row in metadata}
        validation_ids = {str(row["validation_id"]) for row in metadata if row.get("validation_id")}
        if "EMPIRICAL_KERNEL" in methods:
            outcome_method = "EMPIRICAL_KERNEL"
        elif "EXACT_CACHE" in methods:
            outcome_method = "EXACT_CACHE"
        else:
            outcome_method = "EXACT_SOURCE"
        if "PREVIEW" in levels:
            evidence_level = "PREVIEW"
        elif "VALIDATED_APPROXIMATION" in levels:
            evidence_level = "VALIDATED_APPROXIMATION"
        else:
            evidence_level = "EXACT_HOST"
        transition = {
            "schema_version": 1,
            "kind": "BATTLE_KERNEL",
            "accounting_method": "AUTHORED_DOMAIN",
            "settlement_applied": bool(settlement_applied),
            "outcome_method": outcome_method,
            "evidence_level": evidence_level,
            "kernel_bank_id": next(iter(banks)) if len(banks) == 1 else "mixed:" + "+".join(sorted(banks)),
            "model_version": next(iter(versions)) if len(versions) == 1 else "mixed:" + "+".join(sorted(versions)),
            "requested_seed": next(iter(requested)) if len(requested) == 1 else sorted(requested),
            "selected_source_seed": next(iter(selected)) if len(selected) == 1 else sorted(selected),
        }
        if outcome_method == "EMPIRICAL_KERNEL" and evidence_level == "VALIDATED_APPROXIMATION":
            if not validation_ids:
                raise RuntimeError("validated model transition is missing validation_id")
            transition["validation_id"] = (next(iter(validation_ids)) if len(validation_ids) == 1
                                               else "mixed:" + "+".join(sorted(validation_ids)))
        return transition

    def _decorate_result(self, result: dict[str, Any], before_stats: dict[str, Any],
                         bucket: dict[str, Any]) -> dict[str, Any]:
        after = self.battle_statistics()
        decorated = dict(result)
        decorated["battleAcceleration"] = self._stats_delta(after, before_stats)
        if bucket.get("active_light_evidence") is not None:
            decorated["lightHostEvidence"] = copy.deepcopy(bucket["active_light_evidence"])
            storage = dict(decorated.get("storageCostEvidence") or {})
            storage["scope"] = "ANALYSIS_BATCHED_HOST_NOT_PRODUCT_DB_BENCHMARK"
            decorated["storageCostEvidence"] = storage
            assertions = dict(decorated.get("sourceAssertions") or {})
            assertions["perStepLiveRequestWrapperExecuted"] = False
            assertions["originalAdvanceRulesExecuted"] = True
            decorated["sourceAssertions"] = assertions
        if result.get("statePreserved") is False and result.get("status") == "ERROR_HOST_BOUNDARY":
            decorated["hostStateUnknown"] = True
        model_rows = list(bucket["active_model_rows"])
        pending_error = bucket.get("pending_model_error")
        if pending_error is not None:
            decorated["status"] = pending_error
            decorated["authoritative"] = False
            if result.get("statePreserved") is False:
                decorated["hostStateUnknown"] = True
            decorated["modelBoundaryCode"] = str(result.get("code", ""))
            if model_rows:
                decorated["modelTransition"] = self._model_transition(model_rows, settlement_applied=False)
            bucket["pending_model_error"] = None
            return decorated
        if not model_rows:
            return decorated
        completed = decorated.get("completed") is True and decorated.get("ok") is True
        decorated["authoritative"] = False
        if completed:
            decorated["status"] = "MODELLED"
        decorated["modelTransition"] = self._model_transition(model_rows, settlement_applied=completed)
        assertions = dict(decorated.get("sourceAssertions") or {})
        assertions["battleModelApplied"] = True
        assertions["battleResultsSubstituted"] = True
        assertions["productDomainsAppliedModelResult"] = True
        decorated["sourceAssertions"] = assertions
        return decorated

    def execute_expedition(self, handle: object, dungeon_id: str, policy: str, now_ms: int,
                           *, squad_id: str | None = None, before_auto_ack: Any | None = None,
                           online_until_ms: int | None = None) -> dict:
        state = self._handle_state(handle)
        bucket = self._fast_handles[id(handle)]
        if bucket["active_expedition_index"] != state.expedition_index:
            bucket["active_expedition_index"] = state.expedition_index
            bucket["active_model_rows"] = []
            bucket["active_light_evidence"] = None
            bucket["pending_model_error"] = None
        before = self.battle_statistics()
        previous = self._active_fast_bucket
        self._active_fast_bucket = bucket
        try:
            with self._lightweight_live_patch():
                result = super().execute_expedition(
                    handle, dungeon_id, policy, now_ms, squad_id=squad_id,
                    before_auto_ack=before_auto_ack, online_until_ms=online_until_ms)
        finally:
            self._active_fast_bucket = previous
        return self._decorate_result(result, before, bucket)

    def execute_league_match(self, handle: object, policy: str, now_ms: int,
                             *, online_until_ms: int | None = None) -> dict[str, Any]:
        bucket = self._fast_handles[id(handle)]
        before = self.battle_statistics()
        self._force_source_battle_depth += 1
        try:
            result = super().execute_league_match(handle, policy, now_ms, online_until_ms=online_until_ms)
        finally:
            self._force_source_battle_depth -= 1
        return self._decorate_result(result, before, bucket)
