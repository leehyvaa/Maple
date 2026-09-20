"""Execute authored DungeonExplorers account/exploration/settlement logic offline.

The adapter consumes a CatalogSnapshot-shaped project tree.  Native engine services
remain the existing in-memory ports from the credit probes, while account bootstrap,
auto exploration, combat/scheduler, settlement, reward mutation and persistence
code run from the frozen snapshot itself.

No expedition outcome is synthesized.  Unsupported product inputs are reported as
UNSUPPORTED and the previously committed adapter state is retained.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import importlib
import json
import math
import re
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Iterator

try:  # package import
    from .catalog_snapshot import CatalogSnapshot
    from .outcome_cache import OutcomeCache
except ImportError:  # direct tools/msw/balance path import used by standalone tests
    from catalog_snapshot import CatalogSnapshot
    from outcome_cache import OutcomeCache


ACCOUNT_DOMAINS = (
    "PlayerCore", "Characters", "Squads", "ActiveRun", "Resources", "Inventory",
    "PendingJobs", "RunHistory", "QuestProgress", "AchievementProgress", "GeneralMail",
    "GameplayFactOutbox", "League",
)

_NAMESPACE_ROOT = uuid.UUID("9b8e988d-fc1c-5cf8-bfe2-f55866b77da0")


def _json_clone(value: Any) -> Any:
    """Validate JSON safety and detach the value from its caller."""
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return json.loads(encoded)


def _safe_int(value: Any, name: str, *, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum or value >= 2**53:
        raise ValueError(f"{name} must be a safe integer >= {minimum}")
    return value


def _module_file(module: ModuleType | None) -> Path | None:
    raw = getattr(module, "__file__", None) if module is not None else None
    if not raw:
        return None
    try:
        return Path(raw).resolve()
    except OSError:
        return None


class _SnapshotModuleRuntime:
    """Temporarily bind flat probe imports to one immutable snapshot tree."""

    _global_lock = threading.RLock()

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.paths = [
            self.root / "tools/msw/probes",
            self.root / "tools/msw",
            self.root / "tools/msw/tests/exploration",
            self.root / "tools/msw/tests/lifecycle",
            self.root / "tools/msw/tests/storage",
            self.root / "tools/msw/tests/tooling",
        ]
        required = (
            "tools/msw/mlua_test_harness.py",
            "tools/msw/probes/credit_connected_bootstrap_probe.py",
            "tools/msw/probes/credit_authored_exploration_flow_probe.py",
            "tools/msw/probes/credit_connected_settlement_probe.py",
        )
        missing = [name for name in required if not (self.root / name).is_file()]
        if missing:
            raise ValueError("snapshot is missing runtime sources: " + ", ".join(missing))
        self._candidate_names: set[str] = set()
        for base in self.paths:
            if not base.is_dir():
                continue
            for path in base.rglob("*.py"):
                if "__pycache__" not in path.parts:
                    self._candidate_names.add(path.stem)
        self._snapshot_modules: dict[str, ModuleType] = {}

    def _is_snapshot_module(self, module: ModuleType | None) -> bool:
        path = _module_file(module)
        return path is not None and path.is_relative_to(self.root)

    @contextlib.contextmanager
    def scope(self) -> Iterator[None]:
        # Probe files intentionally use flat imports and temporarily mutate sys.path.
        # Serialize that process and restore the host interpreter afterwards.
        with self._global_lock:
            original_path = list(sys.path)
            displaced: dict[str, ModuleType] = {}
            absent: set[str] = set()
            names = self._candidate_names | set(self._snapshot_modules)
            for name in names:
                previous = sys.modules.get(name)
                if previous is None:
                    absent.add(name)
                elif not self._is_snapshot_module(previous):
                    displaced[name] = previous
                sys.modules.pop(name, None)
            sys.modules.update(self._snapshot_modules)
            sys.path[:0] = [str(path) for path in self.paths if path.is_dir()]
            try:
                yield
            finally:
                # Capture modules imported lazily during the operation before restoring
                # the caller's module table.  Module globals keep exact snapshot peers.
                for name, module in list(sys.modules.items()):
                    if isinstance(module, ModuleType) and self._is_snapshot_module(module):
                        self._snapshot_modules[name] = module
                for name in names | set(self._snapshot_modules):
                    current = sys.modules.get(name)
                    if self._is_snapshot_module(current):
                        sys.modules.pop(name, None)
                for name, module in displaced.items():
                    sys.modules[name] = module
                for name in absent:
                    if name not in displaced:
                        current = sys.modules.get(name)
                        if self._is_snapshot_module(current):
                            sys.modules.pop(name, None)
                sys.path[:] = original_path

    def import_module(self, name: str) -> ModuleType:
        with self.scope():
            module = importlib.import_module(name)
            if not self._is_snapshot_module(module):
                raise RuntimeError(f"runtime import escaped snapshot: {name}")
            self._snapshot_modules[name] = module
            return module


@dataclass
class _AccountState:
    seed: int
    profile: dict[str, Any]
    profile_code: str
    engine_context: dict[str, Any]
    epoch_offset_ms: int
    origin_utc_ms: int
    logical: dict[str, str]
    stored: dict[str, str]
    records: dict[str, str]
    stores: dict[str, Any]
    expedition_index: int = 0
    action_index: int = 0
    last_case: Any = None
    last_result: dict[str, Any] | None = None
    profile_application: str = "METADATA_ONLY"


class _RuntimeHandle:
    __slots__ = ("_owner", "_state")

    def __init__(self, owner: "RuntimeAdapter", state: _AccountState) -> None:
        self._owner = owner
        self._state = state

    def __repr__(self) -> str:
        return "<RuntimeHandle>"


class RuntimeAdapter:
    """Stateful authored runtime host for balance simulations."""

    def __init__(self, snapshot_root: Path, scenario: dict) -> None:
        if not isinstance(scenario, dict):
            raise TypeError("scenario must be a dict")
        self.snapshot = CatalogSnapshot(Path(snapshot_root), verify=True)
        self.snapshot_root = self.snapshot.root
        self.scenario = _json_clone(scenario)
        runtime_cfg = self.scenario.get("runtime", {})
        if runtime_cfg is None:
            runtime_cfg = {}
        if not isinstance(runtime_cfg, dict):
            raise ValueError("scenario.runtime must be an object")
        max_commands = runtime_cfg.get("max_commands", 192)
        self.max_commands = _safe_int(max_commands, "max_commands", minimum=1)
        if self.max_commands > 4096:
            raise ValueError("max_commands exceeds bounded offline runtime limit")
        cache_entries = runtime_cfg.get("cache_entries", 256)
        self.cache = OutcomeCache(_safe_int(cache_entries, "cache_entries", minimum=1))
        self._modules = _SnapshotModuleRuntime(self.snapshot_root)
        self._bootstrap = self._modules.import_module("credit_connected_bootstrap_probe")
        self._authored = self._modules.import_module("credit_authored_exploration_flow_probe")
        self._settlement = self._modules.import_module("credit_connected_settlement_probe")
        self._enabled_dungeons = self._read_enabled_dungeons()
        self._verified_dungeons: set[str] = set()

    def _read_enabled_dungeons(self) -> set[str]:
        rows = self.snapshot.rows("DungeonCatalogData")
        result = set()
        for row in rows:
            dungeon_id = row.get("dungeonId", "")
            enabled = row.get("enabled", "true").strip().lower()
            if dungeon_id and enabled == "true":
                result.add(dungeon_id)
        return result

    def capabilities(self) -> dict[str, Any]:
        return {
            "snapshotId": self.snapshot.snapshot_id,
            "authoritativeHostPath": ["bootstrap", "auto_dispatch", "authored_live", "auto_settlement", "ack"],
            "expeditions": {
                "catalogDungeonIds": sorted(self._enabled_dungeons),
                "verifiedDungeonIds": sorted(self._verified_dungeons),
                "allCatalogDungeonsVerified": self._enabled_dungeons == self._verified_dungeons,
                "policyValidation": "PRODUCT_RUNTIME",
                "sequentialAccountState": True,
            },
            "actions": {
                "supported": ["RESOLVE_LEVEL_UP", "RESOLVE_SKILL_CHOICE", "REJECT_SKILL_CHOICE"],
                "unsupported": [
                    "EQUIP_ITEM", "START_PROMOTION", "CLAIM_LIFECYCLE_JOB", "ENGRAVE", "INHERIT", "LEAGUE",
                ],
            },
            "nativeExecution": False,
            "profileApplication": "METADATA_ONLY",
        }

    def _handle_state(self, handle: Any) -> _AccountState:
        if not isinstance(handle, _RuntimeHandle) or handle._owner is not self:
            raise ValueError("handle does not belong to this RuntimeAdapter")
        return handle._state

    @staticmethod
    def _profile_code(seed: int) -> str:
        # Paired profile simulations must begin from identical authored account RNG/state.
        # Monetization/profile intents are applied separately through actual product actions.
        material = str(seed)
        return "balance-" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:20]

    @staticmethod
    def _guid_namespace(seed: int, profile_code: str) -> str:
        return str(uuid.uuid5(_NAMESPACE_ROOT, f"{seed}:{profile_code}"))

    def create_account(self, seed: int, profile: dict) -> object:
        seed = _safe_int(seed, "seed")
        if not isinstance(profile, dict):
            raise TypeError("profile must be a dict")
        profile_copy = _json_clone(profile)
        profile_code = self._profile_code(seed)

        with self._modules.scope():
            case = self._bootstrap.bootstrap_case(profile=profile_code)
            g = case.lua.globals()
            context = {
                "utcMs": int(g.DateTime.UtcNow.Elapsed),
                "elapsedSeconds": float(g._UtilLogic.ElapsedSeconds),
                "guidNamespace": self._guid_namespace(seed, profile_code),
                "guidCounter": 0,
            }
            epoch_offset = int(g._UtcSchedulePolicyLogic.UnixEpochOffsetMs)
            source_utc_ms = int(context["utcMs"]) - epoch_offset
            origin_utc_ms = self.scenario.get("start_utc_ms", source_utc_ms)
            origin_utc_ms = _safe_int(origin_utc_ms, "scenario.start_utc_ms")
            if origin_utc_ms != source_utc_ms:
                target_elapsed = epoch_offset + origin_utc_ms
                delta = target_elapsed - context["utcMs"]
                if delta < 0:
                    # Offline scenarios may begin before the probe fixture clock.  Reset
                    # both native clocks together before any account product method runs.
                    context["elapsedSeconds"] = max(0.0, context["elapsedSeconds"] + delta / 1000.0)
                else:
                    context["elapsedSeconds"] += delta / 1000.0
                context["utcMs"] = target_elapsed
            self._authored._install_connected_engine_context(case, context)
            login = self._bootstrap.load_once(case)
            if not login.get("requestReady") or login.get("hydratedDomainCount") != len(ACCOUNT_DOMAINS):
                raise RuntimeError("authored bootstrap did not produce a ready 13-domain account")
            if login.get("dirtyAfterLogin"):
                raise RuntimeError("authored bootstrap left unsaved account domains")
            self._authored._capture_connected_engine_context(case, context)
            logical = {key: str(login["_logical"][key]) for key in ACCOUNT_DOMAINS}
            stored = {key: str(login["_stored"][key]) for key in ACCOUNT_DOMAINS}
            stores = copy.deepcopy(login["_stores"])

        state = _AccountState(
            seed=seed,
            profile=profile_copy,
            profile_code=profile_code,
            engine_context=context,
            epoch_offset_ms=epoch_offset,
            origin_utc_ms=origin_utc_ms,
            logical=logical,
            stored=stored,
            records=dict(stored),
            stores=stores,
            last_case=case,
        )
        handle = _RuntimeHandle(self, state)
        if "initial_crystals" in profile_copy or profile_copy.get("monthly_pass") is True:
            applied = self.call_action(handle, "INITIAL_PROFILE", {}, 0)
            if applied.get("ok") is True and applied.get("supported") is not False:
                state.profile_application = "SCENARIO_INITIAL_PROFILE_APPLIED"
            else:
                state.profile_application = "SCENARIO_INITIAL_PROFILE_NOT_APPLIED"
        return handle

    def _set_now(self, state: _AccountState, now_ms: int) -> None:
        now_ms = _safe_int(now_ms, "now_ms")
        target = state.epoch_offset_ms + state.origin_utc_ms + now_ms
        current = int(state.engine_context["utcMs"])
        if target < current:
            raise ValueError("now_ms cannot move the authoritative runtime clock backwards")
        state.engine_context["elapsedSeconds"] = float(state.engine_context["elapsedSeconds"]) + (target - current) / 1000.0
        state.engine_context["utcMs"] = target

    @contextlib.contextmanager
    def _dispatch_dungeon_override(self, dungeon_id: str) -> Iterator[None]:
        authored = self._authored
        original = authored._prepare_account_components

        def install(case: Any, staged_account: dict[str, Any]) -> Any:
            result = original(case, staged_account)
            g = case.lua.globals()
            g.runtimeAdapterDungeonId = dungeon_id
            case.lua.execute(r'''
                local runtimeAdapterActualStartAuto=_FacilityJobApplicationLogic.StartAutoExploration
                _FacilityJobApplicationLogic.StartAutoExploration=function(self,owner,squadId,dungeonId,directive,clientActionId,strategyPlanJson)
                    return runtimeAdapterActualStartAuto(self,owner,squadId,runtimeAdapterDungeonId,
                        directive,clientActionId,strategyPlanJson)
                end
            ''')
            return result

        authored._prepare_account_components = install
        try:
            yield
        finally:
            authored._prepare_account_components = original

    def _unsupported(self, code: str, *, dungeon_id: str | None = None,
                     policy: str | None = None, state_preserved: bool = True) -> dict[str, Any]:
        result: dict[str, Any] = {
            "ok": False,
            "supported": False,
            "status": "UNSUPPORTED",
            "code": code,
            "authoritative": False,
            "statePreserved": state_preserved,
            "snapshotId": self.snapshot.snapshot_id,
        }
        if dungeon_id is not None:
            result["dungeonId"] = dungeon_id
        if policy is not None:
            result["policy"] = policy
        return result

    @staticmethod
    def _safe_failure_reason(exc: Exception) -> str:
        # Probe assertion strings may contain generated storage/job identifiers.  Surface
        # only stable product-style enum codes and never echo the raw assertion text.
        tokens = re.findall(r"\b[A-Z][A-Z0-9_]{2,63}\b", str(exc))
        ignored = {"TRUE", "FALSE", "NONE", "JSON", "UTF", "UUID", "MSW", "ACK", "AUTO", "CLAIM"}
        for token in [value for value in tokens if "_" in value] + tokens:
            if token not in ignored:
                return token
        return exc.__class__.__name__.upper()

    @contextlib.contextmanager
    def _settlement_action_ids(self, expedition_number: int) -> Iterator[None]:
        """Give repeated offline settlements distinct real-client operation receipts."""
        original_claim = self._settlement._claim
        original_ack = self._settlement._ack
        suffix = f"run-{expedition_number}"

        def claim(case: Any, job_id: str, squad_id: str, action: str) -> Any:
            return original_claim(case, job_id, squad_id, f"{action}-{suffix}")

        def ack(case: Any, job_id: str, squad_id: str, action: str) -> Any:
            return original_ack(case, job_id, squad_id, f"{action}-{suffix}")

        self._settlement._claim = claim
        self._settlement._ack = ack
        try:
            yield
        finally:
            self._settlement._claim = original_claim
            self._settlement._ack = original_ack

    def _runtime_failure(self, state: _AccountState, committed_context: dict[str, Any],
                         exc: Exception, boundary: str, source: str,
                         dungeon_id: str, policy: str) -> dict[str, Any]:
        state.engine_context = committed_context
        result = self._unsupported(self._safe_failure_reason(exc), dungeon_id=dungeon_id, policy=policy)
        result["failureBoundary"] = boundary
        result["failureSource"] = source
        message = str(exc)
        method = re.search(r"in method '([A-Za-z0-9_]{1,96})'", message)
        line = re.search(r"\[string \"<python>\"\]:(\d+)", message)
        missing_global = re.search(r"global '(_[A-Za-z0-9_]{2,128})'", message)
        if method is not None:
            result["failureMethod"] = method.group(1)
        if line is not None:
            result["failureLine"] = int(line.group(1))
        if missing_global is not None:
            result["failureDependency"] = missing_global.group(1).removeprefix("_")
        return result

    @contextlib.contextmanager
    def _live_dependency_patch(self) -> Iterator[None]:
        """Load current source dependencies omitted by the frozen connected probe.

        The wrapper runs *after* the probe installs its normal scheduler classes, so
        it adds only source classes reached by the current authored call graph.  It
        does not replace a gameplay method or fabricate an outcome.
        """
        original = self._authored._restore_authored_scheduler

        def install(case: Any) -> None:
            original(case)
            g = case.lua.globals()
            for name in (
                "ManualExplorationRivalPlunderPolicyLogic",
                "ManualExplorationActivitySupportLogic",
            ):
                if g["_" + name] is None:
                    case.h.load_class(name)

        self._authored._restore_authored_scheduler = install
        try:
            yield
        finally:
            self._authored._restore_authored_scheduler = original

    def execute_expedition(self, handle: object, dungeon_id: str, policy: str, now_ms: int) -> dict:
        state = self._handle_state(handle)
        if not isinstance(dungeon_id, str) or not dungeon_id:
            raise ValueError("dungeon_id must be nonempty")
        if not isinstance(policy, str) or not policy:
            raise ValueError("policy must be nonempty")
        if dungeon_id not in self._enabled_dungeons:
            return self._unsupported("DUNGEON_NOT_ENABLED_IN_SNAPSHOT", dungeon_id=dungeon_id, policy=policy)
        committed_context = copy.deepcopy(state.engine_context)
        self._set_now(state, now_ms)
        account_corpus = {
            "scope": "runtime-adapter committed account",
            "profileCode": state.profile_code,
            "_logical": dict(state.logical),
            "_stored": dict(state.stored),
        }
        action_id = f"balance-expedition-{state.expedition_index + 1}"
        total_started = time.perf_counter()
        dispatch_ms = live_ms = settlement_ms = 0.0

        with self._modules.scope():
            try:
                phase_started = time.perf_counter()
                codec = self._authored.full_flow.CodecMeter()
                with self._dispatch_dungeon_override(dungeon_id):
                    dispatch = self._authored._measure_connected_dispatch(
                        codec,
                        state.logical["GameplayFactOutbox"],
                        policy,
                        pre_dispatch_account={"logical": dict(state.logical), "stored": dict(state.stored)},
                        engine_context=state.engine_context,
                        request_action_id=action_id,
                        pre_dispatch_records=dict(state.records),
                        initial_stores=copy.deepcopy(state.stores),
                    )
                dispatch_ms = (time.perf_counter() - phase_started) * 1000.0
            except (AssertionError, RuntimeError, ValueError) as exc:
                return self._runtime_failure(
                    state, committed_context, exc, "DISPATCH",
                    "credit_authored_exploration_flow_probe.py:_measure_connected_dispatch",
                    dungeon_id, policy)
            try:
                phase_started = time.perf_counter()
                with self._live_dependency_patch():
                    live = self._authored.run_authored_live(
                        dispatch, max_commands=self.max_commands, include_cold_reconnect=False)
                case = live.get("_case")
                if case is None:
                    raise RuntimeError("authored live result omitted execution case")
                live_ms = (time.perf_counter() - phase_started) * 1000.0
            except Exception as exc:
                return self._runtime_failure(
                    state, committed_context, exc, "AUTHORED_LIVE",
                    "credit_authored_exploration_flow_probe.py:run_authored_live",
                    dungeon_id, policy)
            try:
                phase_started = time.perf_counter()
                with self._settlement_action_ids(state.expedition_index + 1):
                    settlement = self._settlement.measure_connected_settlement(
                        account_corpus,
                        max_commands=self.max_commands,
                        supplied_front=(dispatch, live, case),
                        include_diagnostics=False,
                    )
                settlement_ms = (time.perf_counter() - phase_started) * 1000.0
            except Exception as exc:
                return self._runtime_failure(
                    state, committed_context, exc, "SETTLEMENT_ACK",
                    "credit_connected_settlement_probe.py:measure_connected_settlement",
                    dungeon_id, policy)

        if settlement.get("status") != "OK":
            state.engine_context = committed_context
            return self._unsupported(str(settlement.get("code", "SETTLEMENT_UNSUPPORTED")),
                                     dungeon_id=dungeon_id, policy=policy)

        logical = dict(settlement["_actualDomainPayloads"]["afterAck"])
        records = {str(key): str(value) for key, value in settlement["_afterAckRecords"].items()}
        if set(logical) != set(ACCOUNT_DOMAINS) or any(domain not in records for domain in ACCOUNT_DOMAINS):
            raise RuntimeError("settlement did not preserve the complete committed account corpus")
        stored = {domain: records[domain] for domain in ACCOUNT_DOMAINS}

        stores = copy.deepcopy(dispatch.get("_connectedStores", state.stores))
        for namespace, bucket in settlement.get("_sharedStores", {}).items():
            stores[namespace] = copy.deepcopy(bucket)
        stores["USER:" + state.profile_code] = dict(records)

        state.logical = logical
        state.stored = stored
        state.records = records
        state.stores = stores
        state.expedition_index += 1
        self._verified_dungeons.add(dungeon_id)
        state.last_case = settlement.get("_case")
        state.last_result = {
            "dungeonId": dungeon_id,
            "policy": policy,
            "liveResult": copy.deepcopy(live.get("_result")),
            "settlementResponse": copy.deepcopy(settlement.get("_successResponse")),
        }
        current = self.export_state(handle)
        return {
            "ok": True,
            "supported": True,
            "code": "OK",
            "status": "OK",
            "authoritative": True,
            "snapshotId": self.snapshot.snapshot_id,
            "seed": state.seed,
            "expeditionIndex": state.expedition_index,
            "dungeonId": dungeon_id,
            "policy": policy,
            "timing": {
                "nowMs": now_ms,
                "completedAtMs": int(state.engine_context["utcMs"]) - state.epoch_offset_ms - state.origin_utc_ms,
                "commandCount": int(live.get("commands", {}).get("count", 0)),
                "ackCount": int(live.get("commands", {}).get("ackCount", 0)),
                "steps": int(live.get("commands", {}).get("steps", 0)),
                "battleReplayCount": int(live.get("commands", {}).get("battleReplayCount", 0)),
            },
            "outcome": copy.deepcopy(live.get("_result")),
            "state": current,
            "elapsed_ms": max(0, int(state.engine_context["utcMs"])
                              - state.epoch_offset_ms - state.origin_utc_ms - now_ms),
            "hostTimingMs": {
                "dispatch": round(dispatch_ms, 3),
                "authoredLive": round(live_ms, 3),
                "settlementAck": round(settlement_ms, 3),
                "total": round((time.perf_counter() - total_started) * 1000.0, 3),
            },
            "storageCostEvidence": {
                "dispatch": copy.deepcopy(dispatch.get("cost", {})),
                "dispatchIndependent": copy.deepcopy(dispatch.get("independentAdditionalCosts", {})),
                "settlementNormal": copy.deepcopy(settlement.get("normalStorage")),
            },
        }

    def _decode_domain(self, state: _AccountState, domain: str) -> Any:
        return self.cache.decode_json(state.logical[domain])

    def export_state(self, handle: object) -> dict:
        state = self._handle_state(handle)
        resources = self._decode_domain(state, "Resources")
        characters = self._decode_domain(state, "Characters")
        inventory = self._decode_domain(state, "Inventory")
        core = self._decode_domain(state, "PlayerCore")
        league = self._decode_domain(state, "League")
        pending = self._decode_domain(state, "PendingJobs")
        squads = self._decode_domain(state, "Squads")
        return {
            "snapshotId": self.snapshot.snapshot_id,
            "seed": state.seed,
            "expeditionIndex": state.expedition_index,
            "profile": copy.deepcopy(state.profile),
            "profileApplication": state.profile_application,
            "resources": resources,
            "wallet": copy.deepcopy(resources.get("wallet", {})) if isinstance(resources, dict) else {},
            "energy": copy.deepcopy(resources.get("energy")) if isinstance(resources, dict) else None,
            "characters": characters,
            "inventory": inventory,
            "core": core,
            "league": league,
            "pending": pending,
            "roster": {"characters": copy.deepcopy(characters), "squads": squads},
            "progression": {
                "resourceProgression": copy.deepcopy(resources.get("progression", resources.get("progressionPity", {})))
                    if isinstance(resources, dict) else {},
                "accountProgression": copy.deepcopy(core.get("progression", {})) if isinstance(core, dict) else {},
                "characters": copy.deepcopy(characters),
            },
        }

    def action_context(self, handle: object, now_ms: int) -> dict[str, Any]:
        """Return the settled authored host for a product action integration.

        This is intentionally an offline integration boundary, not JSON output.  The
        caller must invoke current product methods on ``owner`` and then call
        :meth:`sync_action_state` so the same 13-domain corpus is carried forward.
        """
        state = self._handle_state(handle)
        if state.last_case is None:
            raise RuntimeError("ACTION_CONTEXT_UNAVAILABLE_BEFORE_EXPEDITION")
        self._set_now(state, now_ms)
        case = state.last_case
        with self._modules.scope():
            self._authored._install_connected_engine_context(case, state.engine_context)
            owner = case.lua.globals().owner
            if owner is None:
                raise RuntimeError("ACTION_CONTEXT_OWNER_MISSING")
        return {"case": case, "owner": owner, "engine_context": state.engine_context}

    def sync_action_state(self, handle: object, case: Any) -> dict:
        """Commit an already-executed authored host mutation back to the runtime handle."""
        state = self._handle_state(handle)
        if case is not state.last_case:
            raise ValueError("action case does not belong to the current committed handle state")
        with self._modules.scope():
            g = case.lua.globals()
            if g.cycleRecords is not None:
                logical = self._settlement._current_payloads(g)
                records = {str(key): str(value) for key, value in g.cycleRecords.items()}
            elif g.bootStores is not None:
                logical = self._bootstrap._collect_current_logical(case)
                stores = self._bootstrap.plain(case, g.bootStores)
                records = {str(key): str(value) for key, value in
                           stores.get("USER:" + state.profile_code, {}).items()}
                state.stores = copy.deepcopy(stores)
            else:
                raise RuntimeError("ACTION_DURABLE_RECORDS_UNAVAILABLE")
            if set(logical) != set(ACCOUNT_DOMAINS) or any(domain not in records for domain in ACCOUNT_DOMAINS):
                raise RuntimeError("action host did not preserve the complete committed account corpus")
            self._authored._capture_connected_engine_context(case, state.engine_context)
            state.logical = dict(logical)
            state.records = records
            state.stored = {domain: records[domain] for domain in ACCOUNT_DOMAINS}
            state.stores["USER:" + state.profile_code] = dict(records)
            if g.settlementGlobalRecords is not None:
                for storage_name, bucket in g.settlementGlobalRecords.items():
                    state.stores["GLOBAL:" + str(storage_name)] = {
                        str(key): str(value) for key, value in bucket.items()
                    }
        return self.export_state(handle)

    def _install_growth_actions(self, case: Any) -> None:
        # Account/dispatch setup already loaded the current Character/Persistence,
        # skill catalog, economy and UoW classes.  Add only the current growth-side
        # application/domain classes required by the supported action methods.
        selections: dict[str, set[str] | None] = {
            "FacilityTrainingDomainLogic": {"NormalizeCharacter"},
            "FacilityRandomPolicyLogic": {"LegacySequenceSeedV1"},
            "SkillSelectionPolicyLogic": None,
            "SkillMasteryProgressPolicyLogic": None,
            "GrowthChoiceLogic": None,
            "GrowthLogic": None,
            "GrowthApplicationLogic": {
                "Result", "FindCharacterInData", "AttachEquipmentContext",
                "ResolveLevelUp", "ResolveLevelUpMode_ApplyGrowth", "ResolveLevelUpMode",
                "ResolveSkillChoice", "RejectSkillChoice",
            },
            "PlayerClientSnapshotProjectorLogic": None,
        }
        for name, methods in selections.items():
            case.h.load_class(name, methods)
        # Dispatch intentionally loaded a narrow PlayerDBManager surface.  Add its
        # current projection method without replacing the live manager prototype.
        self._authored._install_source_method(
            case,
            "RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua",
            "PlayerDBManagerComponent",
            "BuildClientSnapshotJson",
        )

    def call_action(self, handle: object, kind: str, params: dict, now_ms: int) -> dict:
        state = self._handle_state(handle)
        if not isinstance(kind, str) or not kind:
            raise ValueError("kind must be nonempty")
        if not isinstance(params, dict):
            raise TypeError("params must be a dict")
        params = _json_clone(params)
        kind = kind.upper()
        if kind not in {"RESOLVE_LEVEL_UP", "RESOLVE_SKILL_CHOICE", "REJECT_SKILL_CHOICE"}:
            try:
                if __package__:
                    module = importlib.import_module(f"{__package__}.domain_actions")
                else:
                    module = importlib.import_module("domain_actions")
                return module.apply_action(self, handle, kind, params, now_ms)
            except (AssertionError, RuntimeError, ValueError, KeyError) as exc:
                result = self._unsupported(self._safe_failure_reason(exc))
                result.update({"kind": kind, "failureBoundary": "DOMAIN_ACTION_HOST"})
                return result
        if state.last_case is None:
            result = self._unsupported("ACTION_CONTEXT_UNAVAILABLE_BEFORE_EXPEDITION")
            result["kind"] = kind
            return result

        committed_context = copy.deepcopy(state.engine_context)
        try:
            host = self.action_context(handle, now_ms)
            case, owner = host["case"], host["owner"]
            with self._modules.scope():
                self._install_growth_actions(case)
                g = case.lua.globals()
                app = g._GrowthApplicationLogic
                state.action_index += 1
                action_id = f"balance-action-{state.expedition_index}-{state.action_index}"
                if kind == "RESOLVE_LEVEL_UP":
                    result = app.ResolveLevelUp(
                        app, owner,
                        str(params.get("character_id", "")),
                        str(params.get("offer_id", "")),
                        str(params.get("policy", "BALANCED")),
                    )
                elif kind == "RESOLVE_SKILL_CHOICE":
                    result = app.ResolveSkillChoice(
                        app, owner,
                        str(params.get("character_id", "")),
                        str(params.get("offer_id", "")),
                        str(params.get("skill_id", "")),
                        str(params.get("replace_slot", "slot1")),
                        bool(params.get("fragment_other", False)),
                        action_id,
                    )
                else:
                    result = app.RejectSkillChoice(
                        app, owner,
                        str(params.get("character_id", "")),
                        str(params.get("offer_id", "")),
                        str(params.get("skill_id", params.get("rejected_skill_id", ""))),
                        action_id,
                    )
                ok = result is not None and bool(result.ok)
                code = str(result.code or ("OK" if ok else "ACTION_FAILED")) if result is not None else "ACTION_FAILED"
            if not ok:
                # Current application methods guarantee rollback/no durable mutation on
                # failure.  Restore only the simulation clock branch as well.
                state.engine_context = committed_context
                return {"ok": False, "supported": True, "status": "FAILED", "code": code,
                        "kind": kind, "authoritative": True, "statePreserved": True,
                        "snapshotId": self.snapshot.snapshot_id}
            self.sync_action_state(handle, case)
            return {"ok": True, "supported": True, "status": "OK", "code": code,
                    "kind": kind, "authoritative": True, "statePreserved": False,
                    "snapshotId": self.snapshot.snapshot_id}
        except (AssertionError, RuntimeError, ValueError) as exc:
            state.engine_context = committed_context
            result = self._unsupported(self._safe_failure_reason(exc))
            result.update({"kind": kind, "failureBoundary": "ACTION_PRODUCT_RUNTIME"})
            return result
