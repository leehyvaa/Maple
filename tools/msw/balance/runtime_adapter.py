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
    from .native_random import NativeRandomStream
except ImportError:  # direct tools/msw/balance path import used by standalone tests
    from catalog_snapshot import CatalogSnapshot
    from outcome_cache import OutcomeCache
    from native_random import NativeRandomStream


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


def _host_credit_groups(events: list[dict[str, Any]]) -> dict[str, int]:
    """Apply the same host-port credit arithmetic used by the connected probes."""
    groups = {"Get": 0, "Set": 0, "Delete": 0}
    for event in events:
        method = str(event.get("method", ""))
        if "Delete" in method:
            groups["Delete"] += len(event.get("keys") or [])
            continue
        group = "Get" if "Get" in method else "Set"
        values = event.get("values") or {}
        credits = sum(max(1, math.ceil(int(size) / 4000)) for size in values.values())
        if method == "TransactSetAndWait":
            credits *= 2
        groups[group] += credits
    return groups


def _module_file(module: ModuleType | None) -> Path | None:
    raw = getattr(module, "__file__", None) if module is not None else None
    if not raw:
        return None
    try:
        return Path(raw).resolve()
    except OSError:
        return None


class _IndexedHarnessPath:
    """Path-compatible exact mLua lookup backed by the immutable snapshot manifest."""

    def __init__(self, path: Path, project_root: Path, by_name: dict[str, tuple[Path, ...]]) -> None:
        self._path = Path(path)
        self._project_root = project_root
        self._by_name = by_name

    def __truediv__(self, other: Any) -> "_IndexedHarnessPath":
        return _IndexedHarnessPath(self._path / other, self._project_root, self._by_name)

    def __fspath__(self) -> str:
        return str(self._path)

    def __str__(self) -> str:
        return str(self._path)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._path, name)

    def rglob(self, pattern: str):
        exact_root = self._project_root / "RootDesk/MyDesk"
        if (self._path == exact_root and isinstance(pattern, str) and pattern.endswith(".mlua")
                and not any(marker in pattern for marker in ("*", "?", "[", "]"))):
            return iter(self._by_name.get(pattern, ()))
        return self._path.rglob(pattern)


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
    native_random: Any = None
    expedition_index: int = 0
    action_index: int = 0
    last_case: Any = None
    last_result: dict[str, Any] | None = None
    profile_application: str = "METADATA_ONLY"
    host_state_unknown: bool = False
    active_expedition: dict[str, Any] | None = None
    active_league: dict[str, Any] | None = None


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
        self.profile_json_callers = runtime_cfg.get("profile_json_callers", False)
        if type(self.profile_json_callers) is not bool:
            raise ValueError("runtime.profile_json_callers must be boolean")
        self.fast_json = runtime_cfg.get("fast_json", False)
        self.verify_json = runtime_cfg.get("verify_json", False)
        if type(self.fast_json) is not bool or type(self.verify_json) is not bool:
            raise ValueError("runtime.fast_json and runtime.verify_json must be boolean")
        if self.verify_json and not self.fast_json:
            raise ValueError("runtime.verify_json requires runtime.fast_json")
        self._modules = _SnapshotModuleRuntime(self.snapshot_root)
        self._bootstrap = self._modules.import_module("credit_connected_bootstrap_probe")
        self._authored = self._modules.import_module("credit_authored_exploration_flow_probe")
        self._settlement = self._modules.import_module("credit_connected_settlement_probe")
        # Import the dispatch host port while no snapshot scope is active.  Importing
        # it lazily from inside execute_expedition's active _modules.scope() would
        # recursively enter _SnapshotModuleRuntime.scope and temporarily reshuffle
        # the same flat probe modules that own the in-flight Lua case.
        self._dispatch_ports = self._modules.import_module("credit_connected_dispatch_ports")
        self._layout_codec: Any = None
        self._install_harness_source_index()
        self._enabled_dungeons = self._read_enabled_dungeons()
        self._verified_dungeons: set[str] = set()

    def _durable_domains(self, records: dict[str, str]) -> dict[str, str]:
        """Return the durable account view the connected probes accept.

        Older snapshots store one DataStorage key per logical domain.  The current
        account layout packs the thirteen domains into fewer physical roots; the
        probes then take exactly those roots and expand them with the product's own
        PersistenceAccountLayoutLogic.  Both shapes are verified, never rewritten.
        """
        if all(domain in records for domain in ACCOUNT_DOMAINS):
            return {domain: records[domain] for domain in ACCOUNT_DOMAINS}
        if self._layout_codec is None:
            with self._modules.scope():
                self._layout_codec = self._authored.full_flow.CodecMeter()
        layout = self._layout_codec.lua.globals()._PersistenceAccountLayoutLogic
        physical = sorted({str(layout.Anchor(layout, domain)) for domain in ACCOUNT_DOMAINS})
        missing = [key for key in physical if key not in records]
        if missing:
            raise RuntimeError("account corpus is missing physical roots: " + ",".join(missing))
        stored = {key: records[key] for key in physical}
        expanded = self._layout_codec.expand_physical(stored)
        if set(ACCOUNT_DOMAINS) - set(expanded):
            raise RuntimeError("physical account layout did not expand to all thirteen domains")
        return stored

    def _expanded_domains(self, stored: dict[str, str]) -> dict[str, str]:
        """Per-domain stored payloads for probes that validate the 13 logical domains."""
        if all(domain in stored for domain in ACCOUNT_DOMAINS):
            return {domain: stored[domain] for domain in ACCOUNT_DOMAINS}
        self._durable_domains(stored)  # validates the roots and builds the codec
        expanded = self._layout_codec.expand_physical(stored)
        return {domain: str(expanded[domain]) for domain in ACCOUNT_DOMAINS}

    def _install_harness_source_index(self) -> None:
        by_name: dict[str, list[Path]] = {}
        prefix = "RootDesk/MyDesk/"
        for relative in self.snapshot.manifest.get("files", {}):
            if relative.startswith(prefix) and relative.endswith(".mlua"):
                by_name.setdefault(Path(relative).name, []).append(self.snapshot_root / relative)
        frozen = {name: tuple(paths) for name, paths in by_name.items()}
        harness = self._modules._snapshot_modules.get("mlua_test_harness")
        if harness is None:
            harness = self._modules.import_module("mlua_test_harness")
        harness.ROOT = _IndexedHarnessPath(self.snapshot_root, self.snapshot_root, frozen)

    def _read_enabled_dungeons(self) -> set[str]:
        rows = self.snapshot.rows("DungeonCatalogData")
        result = set()
        for row in rows:
            dungeon_id = row.get("dungeonId", "")
            enabled = row.get("enabled", "true").strip().lower()
            if dungeon_id and enabled == "true":
                result.add(dungeon_id)
        return result

    def _install_bootstrap_snapshot_compatibility(self, case: Any) -> None:
        """Install authored dependencies/native ports added after the shared bootstrap probe.

        The balance runtime may execute older frozen snapshots as well as the current
        project snapshot.  Only load classes that are actually present in that
        snapshot and keep engine-port shims local to this offline host.
        """
        snapshot_names = {Path(relative).name for relative in self.snapshot.manifest.get("files", {})}
        self._install_snapshot_dataset_fallback(case)
        # The V1 name belongs to immutable historical snapshots, never current battle dispatch.
        for compatibility_class in (
                "MonsterSkillCatalogLogic", "SkillSelectionPolicyLogic", "LiveOpsJournalStorageLogic",
                "OperatorOperationReceiptLogic", "MonsterSkillCombatLogic", "MonsterSkillV2CombatLogic",
                "MonsterSkillV2PassiveLogic", "LiveOpsAnalyticsLogic"):
            if compatibility_class + ".mlua" not in snapshot_names:
                continue
            compatibility = self._bootstrap._reload(case, compatibility_class)
            if compatibility.IsServer is None:
                compatibility.IsServer = lambda _: True
        if "LiveOpsJournalStorageLogic.mlua" not in snapshot_names:
            return
        self._install_tagged_storage_compatibility(case)

    def _install_snapshot_dataset_fallback(self, case: Any) -> None:
        """Supply missing native datasets from this immutable snapshot only."""
        data_service = case.lua.globals()._DataService
        if data_service is not None and data_service.GetTable is not None \
                and data_service['__balanceSnapshotDataFallback'] is None:
            previous_get_table = data_service.GetTable
            catalog_names = {Path(relative).stem for relative in self.snapshot.manifest.get('files', {})
                             if relative.startswith('RootDesk/MyDesk/Data/Catalogs/') and relative.endswith('.csv')}

            def get_table(_service: Any, name: str) -> Any:
                value = previous_get_table(data_service, name)
                if value is not None or str(name) not in catalog_names:
                    return value
                return self._authored._dataset(case.lua, str(name))

            data_service.GetTable = get_table
            data_service['__balanceSnapshotDataFallback'] = True

    @staticmethod
    def _install_tagged_storage_compatibility(case: Any) -> None:
        case.lua.execute(r'''
            if DataStorageKeyInfo == nil then
                function DataStorageKeyInfo(key, scope, tag)
                    return {Key=key, Scope=scope or '', Tag=tag or ''}
                end
            end
            if _DataStorageService ~= nil and _DataStorageService.GetUserDataStorage ~= nil
                    and _DataStorageService.__balanceOriginalGetUserDataStorage == nil then
                _DataStorageService.__balanceOriginalGetUserDataStorage = _DataStorageService.GetUserDataStorage
                _DataStorageService.GetUserDataStorage = function(self, id)
                    local storage = self:__balanceOriginalGetUserDataStorage(id)
                    if storage.TransactSetByInfoAndWait == nil then
                        function storage:TransactSetByInfoAndWait(tagged)
                            local values, byKey = {}, {}
                            for info, raw in pairs(tagged or {}) do
                                local key = info.Key or ''
                                values[key] = raw
                                byKey[key] = info
                            end
                            local code, keys = self:TransactSetAndWait(values)
                            if code ~= 0 then return code, {} end
                            local saved = {}
                            for _, key in ipairs(keys or {}) do
                                table.insert(saved, byKey[key] or DataStorageKeyInfo(key, '', ''))
                            end
                            return code, saved
                        end
                    end
                    return storage
                end
            end
        ''')

    @contextlib.contextmanager
    def _authored_case_compatibility_patch(self) -> Iterator[None]:
        """Install snapshot compatibility on every transient authored Lua case.

        The connected probes construct independent cases for dispatch and authored
        live execution instead of reusing the bootstrap case.  Keep those shared
        probes frozen and wrap only their case factories for the duration of one
        adapter expedition.  Current-only dependencies are still gated by the
        snapshot manifest inside ``_install_bootstrap_snapshot_compatibility``.

        Dispatch installs its connected storage ports *after* fixture ``setUp``;
        re-run the compatibility installer after that port activation so the
        current ``TransactSetByInfoAndWait`` API is layered over the final user
        storage handle rather than over the fixture handle it replaces.
        """
        dispatch_cls = self._authored.full_flow.dispatch_fixture.AutoStartSchemaRetryRegression
        original_dispatch_setup = dispatch_cls.setUp
        live_cls = self._authored.cycle_probe.live_fixture.LiveAutoCheckpointRegression
        original_live_setup = live_cls.setUp
        original_prepare_cycle = self._authored.cycle_probe.prepare_cycle
        dispatch_ports = self._dispatch_ports
        original_install_dispatch_ports = dispatch_ports.install_dispatch_ports

        def compatible_dispatch_setup(case: Any) -> None:
            original_dispatch_setup(case)
            self._install_bootstrap_snapshot_compatibility(case)

        def compatible_live_setup(case: Any) -> None:
            original_live_setup(case)
            # prepare_cycle performs an initial authored PendingJobs commit before
            # it returns the case to its caller.  Install current-only dependencies
            # immediately after fixture creation so that first save sees them.
            self._install_bootstrap_snapshot_compatibility(case)

        def compatible_prepare_cycle(*args: Any, **kwargs: Any) -> Any:
            case = original_prepare_cycle(*args, **kwargs)
            self._install_bootstrap_snapshot_compatibility(case)
            return case

        def compatible_install_dispatch_ports(case: Any, initial_stores: dict[str, Any]) -> dict[str, Any]:
            result = original_install_dispatch_ports(case, initial_stores)
            self._install_bootstrap_snapshot_compatibility(case)
            return result

        dispatch_cls.setUp = compatible_dispatch_setup
        live_cls.setUp = compatible_live_setup
        self._authored.cycle_probe.prepare_cycle = compatible_prepare_cycle
        dispatch_ports.install_dispatch_ports = compatible_install_dispatch_ports
        try:
            yield
        finally:
            dispatch_cls.setUp = original_dispatch_setup
            live_cls.setUp = original_live_setup
            self._authored.cycle_probe.prepare_cycle = original_prepare_cycle
            dispatch_ports.install_dispatch_ports = original_install_dispatch_ports

    def capabilities(self) -> dict[str, Any]:
        authored_actions = [
            "ACK_LEAGUE_SETTLEMENT", "BEGIN_LEAGUE_MATCH", "CANCEL_LIFECYCLE_JOB",
            "CLAIM_LIFECYCLE_JOB", "DISMANTLE_EQUIPMENT", "EQUIP_ITEM",
            "EXCHANGE_SKILL_FRAGMENTS", "GET_LEAGUE", "GET_LIFECYCLE", "INHERIT_ENGRAVING",
            "INSTANT_HEAL", "LOGIN", "PREPARE_CHAOS_ENGRAVING", "PURCHASE_SHOP",
            "RECHARGE_LEAGUE_TICKET", "REFINE_ENGRAVING", "REFRESH_ENERGY",
            "REJECT_SKILL_CHOICE", "RESOLVE_CHAOS_ENGRAVING", "RESOLVE_LEVEL_UP",
            "RESOLVE_SKILL_CHOICE", "START_HEAL", "START_PROMOTION", "START_SCOUT",
            "SWAP_EQUIPMENT", "TARGETED_ENGRAVING", "UNEQUIP_ITEM", "USE_MASTERY_STONES",
            "USE_SKILL_STONE", "CLAIM_ALL_OBJECTIVES", "CLAIM_OBJECTIVE_CHOICE",
        ]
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
                "supported": authored_actions,
                "scenarioConditional": ["ENERGY_EXCHANGE"],
                "scenarioInput": ["INITIAL_PROFILE"],
                "unsupported": [],
            },
            "nativeExecution": False,
            "profileApplication": "METADATA_ONLY",
        }

    def _handle_state(self, handle: Any) -> _AccountState:
        if not isinstance(handle, _RuntimeHandle) or handle._owner is not self:
            raise ValueError("handle does not belong to this RuntimeAdapter")
        return handle._state

    def _host_boundary_error(self, state: _AccountState, exc: Exception, kind: str) -> dict[str, Any]:
        state.host_state_unknown = True
        result: dict[str, Any] = {
            "ok": False,
            "supported": False,
            "status": "ERROR_HOST_BOUNDARY",
            "code": self._safe_failure_reason(exc),
            "kind": kind,
            "authoritative": False,
            "statePreserved": False,
            "snapshotId": self.snapshot.snapshot_id,
            "failureBoundary": "ACTION_PRODUCT_RUNTIME",
        }
        message = str(exc)
        method = re.search(r"in method '([A-Za-z0-9_]{1,96})'", message)
        line = re.search(r"\[string \"<python>\"\]:(\d+)", message)
        missing_global = re.search(r"global '(_[A-Za-z0-9_]{2,128})'", message)
        missing_method = re.search(r"nil value \(method '([A-Za-z0-9_]{1,96})'\)", message)
        if method is not None:
            result["failureMethod"] = method.group(1)
        if line is not None:
            result["failureLine"] = int(line.group(1))
        if missing_global is not None:
            result["failureDependency"] = missing_global.group(1).removeprefix("_")
        if missing_method is not None:
            result["failureMethod"] = missing_method.group(1)
        return result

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
            self._install_bootstrap_snapshot_compatibility(case)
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
            native_random = NativeRandomStream(case.lua, seed)
            native_random.bind(case.lua)
            login = self._bootstrap.load_once(case)
            if not login.get("requestReady") or login.get("hydratedDomainCount") != len(ACCOUNT_DOMAINS):
                raise RuntimeError("authored bootstrap did not produce a ready 13-domain account")
            if login.get("dirtyAfterLogin"):
                # Login fact hooks (quest/achievement/outbox) legitimately dirty
                # domains. Persist them through the product's normal dirty save,
                # exactly like the connected dispatch handoff does.
                g.bootPhase = "BALANCE_LOGIN_FLUSH"
                if not g.manager.SaveDirtyAndWait(g.manager, "CONNECTED_DISPATCH_HANDOFF"):
                    raise RuntimeError("authored bootstrap login dirty flush failed")
                if g.coordinator.IsDirty(g.coordinator):
                    raise RuntimeError("authored bootstrap left unsaved account domains")
                stores_after = self._bootstrap.plain(case, g.bootStores)
                login["_stores"] = stores_after
                login["_stored"] = stores_after.get("USER:" + str(g.owner.PlayerComponent.ProfileCode), {})
                login["_logical"] = {
                    row["key"]: str(g.owner.GetComponent(g.owner, row["componentType"]).PayloadJson)
                    for row in case.descriptors
                }
            self._authored._capture_connected_engine_context(case, context)
            logical = {key: str(login["_logical"][key]) for key in ACCOUNT_DOMAINS}
            raw_stored = {str(key): str(value) for key, value in login["_stored"].items()}
            stores = copy.deepcopy(login["_stores"])
        stored = self._durable_domains(raw_stored)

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
            native_random=native_random,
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

    @contextlib.contextmanager
    def _native_random_scope(self, state: _AccountState) -> Iterator[None]:
        """Reconnect native math RNG when existing probes create a new host.

        The shared snapshot/probe files and their strict clock/GUID context are
        unchanged. Preserve one native stream across dispatch/live/settlement,
        rather than reseeding or replacing any authored random algorithm.
        """
        original = self._authored._install_connected_engine_context

        def install(case: Any, context: dict[str, Any] | None) -> None:
            original(case, context)
            if context is not None:
                state.native_random.bind(case.lua)

        self._authored._install_connected_engine_context = install
        try:
            yield
        finally:
            self._authored._install_connected_engine_context = original

    def _set_now(self, state: _AccountState, now_ms: int) -> None:
        now_ms = _safe_int(now_ms, "now_ms")
        target = state.epoch_offset_ms + state.origin_utc_ms + now_ms
        current = int(state.engine_context["utcMs"])
        if target < current:
            raise ValueError("now_ms cannot move the authoritative runtime clock backwards")
        state.engine_context["elapsedSeconds"] = float(state.engine_context["elapsedSeconds"]) + (target - current) / 1000.0
        state.engine_context["utcMs"] = target

    @contextlib.contextmanager
    def _dispatch_dungeon_override(self, dungeon_id: str, squad_id: str | None = None) -> Iterator[None]:
        authored = self._authored
        original = authored._prepare_account_components

        def install(case: Any, staged_account: dict[str, Any]) -> Any:
            result = original(case, staged_account)
            g = case.lua.globals()
            g.runtimeAdapterDungeonId = dungeon_id
            g.runtimeAdapterInstallSnapshotCatalogs = lambda: self._install_snapshot_dataset_fallback(case)
            if squad_id is not None:
                g.authoredDispatchSquadId = squad_id
            case.lua.execute(r'''
                local runtimeAdapterActualStartAuto=_FacilityJobApplicationLogic.StartAutoExploration
                _FacilityJobApplicationLogic.StartAutoExploration=function(self,owner,squadId,dungeonId,directive,clientActionId,strategyPlanJson)
                    runtimeAdapterInstallSnapshotCatalogs()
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
        # Once dispatch/live/settlement has entered product runtime, host ports may
        # already have committed.  Do not restore an older clock/context and claim
        # the account was preserved; poison this handle until the caller rebuilds it.
        del committed_context
        result = self._host_boundary_error(state, exc, boundary)
        result["dungeonId"] = dungeon_id
        result["policy"] = policy
        result["failureBoundary"] = boundary
        result["failureSource"] = source
        return result

    @staticmethod
    def _terminal_outcome(live: dict[str, Any], settlement: dict[str, Any], squad_id: str) -> dict[str, Any]:
        result: dict[str, Any] = {}
        after_claim = settlement.get("_actualDomainPayloads", {}).get("afterClaim")
        if isinstance(after_claim, dict) and isinstance(after_claim.get("PendingJobs"), str):
            try:
                jobs = json.loads(after_claim["PendingJobs"]).get("jobs", {})
                job = jobs.get("AUTO:" + squad_id, {})
                if isinstance(job, dict) and isinstance(job.get("result"), dict):
                    result = job["result"]
            except (json.JSONDecodeError, TypeError):
                result = {}
        report = result.get("report") if isinstance(result.get("report"), dict) else {}
        summary = report.get("summary") if isinstance(report.get("summary"), dict) else {}
        settlement = result.get("settlement") if isinstance(result.get("settlement"), dict) else {}
        logical_session = live.get("_logicalSession") or {}
        actual_run = logical_session.get("run") or {}
        environment = actual_run.get("environment") or {}
        player_id = actual_run.get("playerPartyId")
        player = (actual_run.get("parties") or {}).get(player_id) or {}
        player_battle_rows = [
            row for row in actual_run.get("decisionTrace", [])
            if isinstance(row, dict) and row.get("partyId") == player_id
            and row.get("command") == "AUTO_MONSTER_BATTLE"
        ]
        player_replays = [
            row for row in actual_run.get("autoBattleReplays", [])
            if isinstance(row, dict) and row.get("partyId") == player_id
            and str(row.get("encounterKind", "")).upper() != "RIVAL"
            and isinstance(row.get("replay"), dict)
        ]
        player_replay_by_turn = {
            int(row.get("turn", -1)): row["replay"] for row in player_replays
            if isinstance(row.get("turn"), (int, float)) and not isinstance(row.get("turn"), bool)
        }
        battle_trace = []
        for battle_ordinal, row in enumerate(
                [item for item in actual_run.get("decisionTrace", [])
                 if isinstance(item, dict) and item.get("command") == "AUTO_MONSTER_BATTLE"], 1):
            turn = row.get("turn")
            is_player = row.get("partyId") == player_id
            replay = player_replay_by_turn.get(int(turn)) if is_player and isinstance(turn, (int, float)) else None
            end_tick = None
            reason = str(row.get("reason", ""))
            if reason.startswith("ticks="):
                try:
                    end_tick = int(reason.split("=", 1)[1])
                except ValueError:
                    end_tick = None
            battle_trace.append({
                "battleOrdinal": battle_ordinal,
                "turn": turn,
                "partyId": row.get("partyId"),
                "isPlayerParty": is_player,
                "encounterKind": row.get("argument"),
                "winner": row.get("stop"),
                "monsterDefeated": (int(replay.get("monsterDefeated", 0) or 0)
                                      if isinstance(replay, dict) else None),
                "defeatedMonsterIds": (copy.deepcopy(replay.get("defeatedMonsterIds", []))
                                       if isinstance(replay, dict) and isinstance(replay.get("defeatedMonsterIds"), list)
                                       else None),
                "endTick": end_tick if end_tick is not None else (replay.get("endTick") if isinstance(replay, dict) else None),
                "sourceCallsite": "AutoExplorationCombatLogic.ResolveAutoMonsterBattle->HeadlessCombatLogic.RunBattle",
                "evidence": "PLAYER_AUTO_BATTLE_REPLAY" if isinstance(replay, dict) else "AUTHORED_DECISION_TRACE_NO_KILL_COUNT",
            })
        traced_player_turns = {
            int(row.get("turn")) for row in battle_trace
            if row.get("isPlayerParty") is True
            and isinstance(row.get("turn"), (int, float)) and not isinstance(row.get("turn"), bool)
        }
        # decisionTrace is intentionally bounded by AUTO_MAX_TRACE.  The live-auto
        # replay archive is the stronger source for the player's completed battles,
        # so preserve any later player battle that fell beyond the trace cap.
        for row in player_replays:
            turn = row.get("turn")
            if not isinstance(turn, (int, float)) or isinstance(turn, bool) or int(turn) in traced_player_turns:
                continue
            replay = row["replay"]
            battle_trace.append({
                "battleOrdinal": 0,
                "turn": int(turn),
                "partyId": player_id,
                "isPlayerParty": True,
                "encounterKind": row.get("encounterKind"),
                "winner": replay.get("winner"),
                "monsterDefeated": int(replay.get("monsterDefeated", 0) or 0),
                "defeatedMonsterIds": copy.deepcopy(replay.get("defeatedMonsterIds", []))
                    if isinstance(replay.get("defeatedMonsterIds"), list) else None,
                "endTick": replay.get("endTick"),
                "sourceCallsite": "AutoExplorationCombatLogic.ResolveAutoMonsterBattle->HeadlessCombatLogic.RunBattle",
                "evidence": "PLAYER_AUTO_BATTLE_REPLAY_TRACE_CAP_FALLBACK",
            })
        battle_trace.sort(key=lambda row: (
            int(row.get("turn", 0) or 0),
            str(row.get("partyId", "")),
            0 if row.get("isPlayerParty") is True else 1,
        ))
        for ordinal, row in enumerate(battle_trace, 1):
            row["battleOrdinal"] = ordinal
        replay_kills = sum(
            int(row["replay"].get("monsterDefeated", 0) or 0)
            for row in player_replays
            if isinstance(row["replay"].get("monsterDefeated", 0), (int, float))
            and not isinstance(row["replay"].get("monsterDefeated", 0), bool)
        )
        cargo = settlement.get("cargo") if isinstance(settlement.get("cargo"), dict) else {}
        progression = (settlement.get("expeditionProgression")
                       if isinstance(settlement.get("expeditionProgression"), dict) else {})
        cargo_items = []
        for item in cargo.get("items", []) if isinstance(cargo.get("items"), list) else []:
            if not isinstance(item, dict):
                continue
            cargo_items.append({key: copy.deepcopy(item[key]) for key in (
                "templateId", "kind", "grade", "itemLevel", "minLevel", "quantity", "experienceValue",
                "monsterId", "dropContext", "dropKey", "skillId"
            ) if key in item})
        recovered_items = player.get("recoveredItems") if isinstance(player.get("recoveredItems"), dict) else {}
        recovered_item_rows = recovered_items.get("rows") if isinstance(recovered_items.get("rows"), list) else []
        main_boss_defeated = environment.get("bossDefeated")
        player_boss_clear = None
        if main_boss_defeated is False:
            player_boss_clear = False
        elif main_boss_defeated is True:
            session = environment.get("bossSession")
            if isinstance(session, dict) and isinstance(session.get("participants"), dict):
                entry = session["participants"].get(player_id)
                player_boss_clear = isinstance(entry, dict) and entry.get("state") == "COMPLETED"
            elif type(player.get("bossExitReady")) is bool:
                player_boss_clear = player["bossExitReady"] and player.get("lastBossTier") != "HIDDEN"
        outcome_code = str(summary.get("outcomeCode", ""))
        cleared: bool | None
        if outcome_code == "SUCCESS":
            cleared = True
        elif outcome_code == "FAILED":
            cleared = False
        else:
            cleared = None
        projected = {
            "jobState": str(live.get("final", {}).get("state", "")),
            "runState": str(live.get("final", {}).get("runState", "")),
            "outcomeCode": outcome_code,
            "exitCode": str(summary.get("exitCode", "")),
            "settlementStatus": str(settlement.get("status", result.get("status", ""))),
            "turns": int(summary.get("turns", 0) or 0),
            "combatCount": int(summary.get("combatCount", 0) or 0),
            "eventCount": int(summary.get("eventCount", 0) or 0),
            "rivalEncounterCount": int(summary.get("rivalEncounterCount", 0) or 0),
            "bossDefeated": main_boss_defeated if type(main_boss_defeated) is bool else None,
            "playerBossClear": player_boss_clear,
            "bossContributionBp": player.get("bossContributionBp"),
            "bossRewardEligible": player.get("bossRewardEligible"),
            "bossObservationSource": "ACTUAL_FINAL_LOGICAL_SESSION_ENVIRONMENT_AND_PLAYER_PARTICIPANT",
            "hiddenBossDefeated": summary.get("hiddenBossDefeated") if type(summary.get("hiddenBossDefeated")) is bool else None,
            "playerPartyId": player_id,
            "playerDecisionTraceMonsterBattleCount": len(player_battle_rows),
            "playerMonsterBattleCount": len(player_replays),
            "playerMonsterBattleWins": sum(row["replay"].get("winner") == "PARTY" for row in player_replays),
            "playerMonsterBattleLosses": sum(row["replay"].get("winner") != "PARTY" for row in player_replays),
            "playerMonsterKills": int(player.get("monsterKills", 0) or 0),
            "playerRewardEligibleMonsterKills": int(player.get("rewardEligibleMonsterKills", 0) or 0),
            "playerRepeatMonsterKills": int(player.get("repeatMonsterKills", 0) or 0),
            "playerReplayMonsterKills": replay_kills,
            "battleTrace": battle_trace,
            "expPerCharacter": int(cargo.get("expPerCharacter", 0) or 0),
            "xpCargoSources": {
                "experienceSettlement": copy.deepcopy(cargo.get("experienceSettlement", {})),
                "dungeonExperience": copy.deepcopy(player.get("dungeonExperience", {})),
                "retainedBp": cargo.get("retainedBp"),
                "walletRewards": copy.deepcopy(cargo.get("walletRewards", {}))
                    if isinstance(cargo.get("walletRewards"), dict) else {},
                "manaSettlement": copy.deepcopy(cargo.get("manaSettlement", {}))
                    if isinstance(cargo.get("manaSettlement"), dict) else {},
                "items": cargo_items,
                "preRetentionRecoveredResources": copy.deepcopy(player.get("recoveredResources", {}))
                    if isinstance(player.get("recoveredResources"), dict) else {},
                "preRetentionRecoveredItems": [copy.deepcopy(row) for row in recovered_item_rows if isinstance(row, dict)],
            },
            "expeditionProgression": copy.deepcopy(progression),
            "cleared": cleared,
        }
        return projected

    @contextlib.contextmanager
    def _live_dependency_patch(self, squad_id: str | None = None) -> Iterator[None]:
        """Load current source dependencies omitted by the frozen connected probe.

        The wrapper runs *after* the probe installs its normal scheduler classes, so
        it adds only source classes reached by the current authored call graph.  It
        does not replace a gameplay method or fabricate an outcome.
        """
        original = self._authored._restore_authored_scheduler
        original_prepare = self._authored._prepare_account_components

        def install(case: Any) -> None:
            original(case)
            g = case.lua.globals()
            for name in (
                "DungeonExperienceLogic",
                "ManualExplorationRivalPlunderPolicyLogic",
                "ManualExplorationActivitySupportLogic",
                "TreasureChestUnlockSupportLogic",
                "TreasureChestRewardCatalogLogic",
                "LeagueRivalRosterLogic",
                "CombatDropCueDomainLogic",
            ):
                if name == "DungeonExperienceLogic" and "miningExpMin" not in self.snapshot.rows("SettlementProgressionGradeData")[0]:
                    continue  # Frozen legacy snapshots keep their original loot-XP contract.
                if g["_" + name] is None:
                    case.h.load_class(name)
            if self.fast_json:
                if __package__:
                    native_json = importlib.import_module(f"{__package__}.native_json")
                else:
                    native_json = importlib.import_module("native_json")
                native_json.install(case, verify_every_encode=self.verify_json)
                case.balance_native_json_module = native_json
            if self.profile_json_callers:
                case.lua.execute(r'''
                    runtimeJsonEncodeCallerCounts={}
                    local runtimeOriginalJsonEncode=_HttpService.JSONEncode
                    _HttpService.JSONEncode=function(self,value)
                        local info=debug.getinfo(2,'nl') or {}
                        local key=tostring(info.name or '?')..':'..tostring(info.currentline or 0)
                        runtimeJsonEncodeCallerCounts[key]=(runtimeJsonEncodeCallerCounts[key] or 0)+1
                        return runtimeOriginalJsonEncode(self,value)
                    end
                ''')

        def prepare(case: Any, staged_account: dict[str, Any]) -> dict[str, Any]:
            bridged = original_prepare(case, staged_account)
            self._install_bootstrap_snapshot_compatibility(case)
            # The current dispatch resolves an optional league roster even for
            # regular squads; execute its authored early-return guard too.
            if case.lua.globals()._LeagueRivalRosterLogic is None:
                case.h.load_class('LeagueRivalRosterLogic', {'ResolveEntryRunMatch'})
            for name in ('DungeonRivalMatchingLogic', 'RivalSquadGenerationLogic',
                         'LeagueCatalogLogic', 'UniqueSkillEvolutionCatalogLogic',
                         'CharacterGenerationCatalogLogic', 'AppearanceCodeLogic'):
                if case.lua.globals()['_' + name] is None:
                    case.h.load_class(name)
            if squad_id is not None:
                case.lua.globals().authoredDispatchSquadId = squad_id
                bridged = dict(bridged)
                bridged["squadId"] = squad_id
            return bridged

        self._authored._restore_authored_scheduler = install
        self._authored._prepare_account_components = prepare
        try:
            yield
        finally:
            self._authored._restore_authored_scheduler = original
            self._authored._prepare_account_components = original_prepare

    def _ephemeral_live_model(self) -> bool:
        """Current product (c29c9abe+) keeps live auto only in RAM and has no LoadSession.

        Older snapshots (with or without the split checkpoint storage class) still expose
        ``LiveAutoExplorationApplicationLogic:LoadSession`` and use the legacy host path.
        """
        cached = getattr(self, "_ephemeral_live_cached", None)
        if cached is None:
            paths = list(Path(self.snapshot.root, "RootDesk").rglob("LiveAutoExplorationApplicationLogic.mlua"))
            text = paths[0].read_text(encoding="utf-8-sig") if len(paths) == 1 else ""
            cached = ("SupportGetEphemeralAutoRuntime" in text
                      and re.search(r"method\s+\w+\s+LoadSession\(", text) is None)
            self._ephemeral_live_cached = cached
        return cached

    def _execute_ephemeral_expedition(self, handle: object, state: _AccountState,
                                      committed_context: dict[str, Any], account_corpus: dict[str, Any],
                                      action_id: str, dungeon_id: str, policy: str, now_ms: int, *,
                                      squad_id: str | None, before_auto_ack: Any | None,
                                      online_until_ms: int | None) -> dict:
        if __package__:
            ephemeral = importlib.import_module(f"{__package__}.ephemeral_expedition")
        else:
            ephemeral = importlib.import_module("ephemeral_expedition")
        total_started = time.perf_counter()
        dispatch_ms = live_ms = settlement_ms = 0.0
        with self._modules.scope(), self._native_random_scope(state), self._dispatch_only_compatibility_patch():
            try:
                phase_started = time.perf_counter()
                codec = self._authored.full_flow.CodecMeter()
                with self._dispatch_dungeon_override(dungeon_id, squad_id), self._live_dependency_patch(squad_id):
                    dispatch = self._authored._measure_connected_dispatch(
                        codec,
                        state.logical["GameplayFactOutbox"],
                        policy,
                        pre_dispatch_account={"logical": dict(state.logical), "stored": dict(state.stored)},
                        engine_context=state.engine_context,
                        request_action_id=action_id,
                        pre_dispatch_records=dict(state.records),
                        initial_stores=copy.deepcopy(state.stores),
                        ephemeral_writer=True,
                        ephemeral_return=True,
                    )
                if dispatch.get("storageModel") != "EPHEMERAL_RUN_V1":
                    raise RuntimeError("current snapshot dispatch did not publish an EPHEMERAL_RUN_V1 header")
                case = dispatch["_case"]
                dispatch_ms = (time.perf_counter() - phase_started) * 1000.0
            except Exception as exc:
                return self._runtime_failure(
                    state, committed_context, exc, "DISPATCH",
                    "credit_authored_exploration_flow_probe.py:_measure_connected_dispatch(ephemeral)",
                    dungeon_id, policy)
            g = case.lua.globals()
            try:
                phase_started = time.perf_counter()
                with self._live_dependency_patch(squad_id):
                    ephemeral.install_products(self, case, league=before_auto_ack is not None)
                self._authored._install_connected_engine_context(case, state.engine_context)
                deadline_utc = (None if online_until_ms is None else
                                state.epoch_offset_ms + state.origin_utc_ms + online_until_ms)
                prefix = f"balance-e{state.expedition_index + 1}"
                ran = ephemeral.run(case, dispatch, max_commands=self.max_commands,
                                    deadline_utc_ms=deadline_utc, action_prefix=prefix)
                live_ms = (time.perf_counter() - phase_started) * 1000.0
            except Exception as exc:
                return self._runtime_failure(
                    state, committed_context, exc, "AUTHORED_LIVE",
                    "LiveAutoExplorationApplicationLogic.Execute(ephemeral)", dungeon_id, policy)
            if not ran["completed"]:
                # Product rule: a non-terminal RAM run does not survive disconnect.
                try:
                    coordinator = g.owner.GetComponent(g.owner, "script.PlayerSaveCoordinatorComponent")
                    abandoned = coordinator.AbandonEphemeralActiveOnLeave(coordinator, None)
                    if abandoned is None or abandoned.ok is not True:
                        raise RuntimeError("EPHEMERAL_LEAVE_ABANDON_FAILED "
                                           + ("nil" if abandoned is None else str(abandoned.code)))
                except Exception as exc:
                    return self._runtime_failure(
                        state, committed_context, exc, "EPHEMERAL_ABANDON",
                        "PlayerSaveCoordinatorComponent.AbandonEphemeralActiveOnLeave", dungeon_id, policy)
                settled = None
            else:
                try:
                    phase_started = time.perf_counter()
                    if before_auto_ack is not None:
                        before_auto_ack(case, str(dispatch["jobId"]), str(dispatch["squadId"]))
                    with self._settlement_action_ids(state.expedition_index + 1):
                        ack = self._settlement._ack(case, str(dispatch["jobId"]), str(dispatch["squadId"]),
                                                    "balance-auto-ack")
                    if ack is None or not ack.ok:
                        raise RuntimeError("EPHEMERAL_RESULT_ACK_FAILED "
                                           + ("nil" if ack is None else str(ack.code)))
                    settlement_ms = (time.perf_counter() - phase_started) * 1000.0
                    settled = ran
                except Exception as exc:
                    return self._runtime_failure(
                        state, committed_context, exc, "SETTLEMENT_ACK",
                        "FacilityJobApplicationLogic.AcknowledgeAutoExploration(ephemeral)", dungeon_id, policy)
            self._authored._capture_connected_engine_context(case, state.engine_context)
            logical = ephemeral.logical(case)
            if set(logical) != set(ACCOUNT_DOMAINS):
                raise RuntimeError("ephemeral expedition did not preserve the complete account corpus")
            records = ephemeral.records(case)
            ports = dispatch.get("_dispatchPortContext")
            stores = (self._dispatch_ports.export_dispatch_stores(ports) if ports is not None
                      else copy.deepcopy(state.stores))

        stores["USER:" + state.profile_code] = dict(records)
        state.logical = logical
        state.records = records
        state.stored = self._durable_domains(records)
        state.stores = stores
        state.active_expedition = None
        state.expedition_index += 1
        state.last_case = case
        current = self.export_state(handle)
        base = {
            "supported": True, "authoritative": True,
            "snapshotId": self.snapshot.snapshot_id, "seed": state.seed,
            "expeditionIndex": state.expedition_index, "dungeonId": dungeon_id, "policy": policy,
            "jobId": str(dispatch.get("jobId", "")), "state": current,
            "hostTimingMs": {"dispatch": round(dispatch_ms, 3), "authoredLive": round(live_ms, 3),
                             "settlementAck": round(settlement_ms, 3),
                             "total": round((time.perf_counter() - total_started) * 1000.0, 3)},
            "storageModel": "EPHEMERAL_RUN_V1",
        }
        elapsed_now = int(state.engine_context["utcMs"]) - state.epoch_offset_ms - state.origin_utc_ms
        if settled is None:
            return {**base, "ok": True, "code": "EPHEMERAL_ABANDONED_ON_DISCONNECT",
                    "status": "ABANDONED_ON_DISCONNECT", "completed": False, "resumable": False,
                    "timing": {"nowMs": now_ms, "onlineUntilMs": online_until_ms, "abandonedAtMs": elapsed_now,
                               "commandCount": ran["commands"], "ackCount": ran["acks"]},
                    "elapsed_ms": max(0, elapsed_now - now_ms)}
        self._verified_dungeons.add(dungeon_id)
        session = settled["terminalSession"]
        live = {"_logicalSession": session, "_result": settled.get("settlementPayload")}
        settlement = {"_actualDomainPayloads": {"afterClaim": {"PendingJobs": settled["afterClaimPending"]}}}
        resolved_squad = str(dispatch.get("squadId", squad_id or ""))
        terminal = self._terminal_outcome(live, settlement, resolved_squad)
        state.last_result = {"dungeonId": dungeon_id, "policy": policy,
                             "liveResult": copy.deepcopy(live["_result"])}
        run = session.get("run") or {}
        return {
            **base, "ok": True, "code": "OK", "status": "OK", "completed": True,
            **({"cleared": terminal["cleared"]} if "cleared" in terminal else {}),
            "timing": {
                "nowMs": now_ms, "completedAtMs": elapsed_now,
                "commandCount": ran["commands"], "ackCount": ran["acks"],
                "steps": int(session.get("steps", 0) or 0),
                "battleReplayCount": len(run.get("autoBattleReplays") or []),
                "decisionTraceCount": len(run.get("decisionTrace") or []),
            },
            "outcome": copy.deepcopy(live["_result"]),
            "terminal": terminal,
            "elapsed_ms": max(0, elapsed_now - now_ms),
            "storageCostEvidence": {"dispatch": copy.deepcopy(dispatch.get("cost", {})),
                                    "dispatchIndependent": copy.deepcopy(dispatch.get("independentAdditionalCosts", {}))},
            "sourceAssertions": {"actualAuthoredSchedulerExecuted": True, "actualSettlementExecuted": True,
                                 "syntheticOutcomeGenerated": False, "ephemeralInlineClaimAuto": True},
        }

    @contextlib.contextmanager
    def _dispatch_only_compatibility_patch(self) -> Iterator[None]:
        """Compatibility layering for the dispatch fixture only (no legacy live fixture exists)."""
        dispatch_fixture = self._authored.full_flow.dispatch_fixture
        try:
            dispatch_cls = dispatch_fixture.AutoStartSchemaRetryRegression
        except RuntimeError:
            # c29c9abe deleted the legacy fixture module; use the rebuilt current fixture.
            dispatch_fixture = self._modules.import_module("ephemeral_auto_dispatch_fixture")
            self._authored.full_flow.dispatch_fixture = dispatch_fixture
            dispatch_cls = dispatch_fixture.AutoStartSchemaRetryRegression
        original_dispatch_setup = dispatch_cls.setUp
        dispatch_ports = self._dispatch_ports
        original_install_dispatch_ports = dispatch_ports.install_dispatch_ports

        def compatible_dispatch_setup(case: Any) -> None:
            original_dispatch_setup(case)
            self._install_bootstrap_snapshot_compatibility(case)

        def compatible_install_dispatch_ports(case: Any, initial_stores: dict[str, Any]) -> dict[str, Any]:
            result = original_install_dispatch_ports(case, initial_stores)
            self._install_bootstrap_snapshot_compatibility(case)
            return result

        dispatch_cls.setUp = compatible_dispatch_setup
        dispatch_ports.install_dispatch_ports = compatible_install_dispatch_ports
        try:
            yield
        finally:
            dispatch_cls.setUp = original_dispatch_setup
            dispatch_ports.install_dispatch_ports = original_install_dispatch_ports

    def execute_expedition(self, handle: object, dungeon_id: str, policy: str, now_ms: int,
                           *, squad_id: str | None = None,
                           before_auto_ack: Any | None = None,
                           online_until_ms: int | None = None) -> dict:
        state = self._handle_state(handle)
        if state.host_state_unknown:
            return {"ok": False, "supported": False, "status": "ERROR_HOST_BOUNDARY",
                    "code": "ACCOUNT_HOST_STATE_UNKNOWN", "authoritative": False,
                    "statePreserved": False, "snapshotId": self.snapshot.snapshot_id}
        if not isinstance(dungeon_id, str) or not dungeon_id:
            raise ValueError("dungeon_id must be nonempty")
        if not isinstance(policy, str) or not policy:
            raise ValueError("policy must be nonempty")
        if online_until_ms is not None:
            online_until_ms = _safe_int(online_until_ms, "online_until_ms")
        if dungeon_id not in self._enabled_dungeons:
            return self._unsupported("DUNGEON_NOT_ENABLED_IN_SNAPSHOT", dungeon_id=dungeon_id, policy=policy)
        active = state.active_expedition
        if active is not None:
            if active.get("dungeonId") != dungeon_id or active.get("policy") != policy \
                    or active.get("requestedSquadId") != squad_id:
                return {
                    "ok": False, "supported": True, "status": "REJECTED",
                    "code": "EXPEDITION_CONTINUATION_MISMATCH", "authoritative": True,
                    "statePreserved": True, "snapshotId": self.snapshot.snapshot_id,
                    "dungeonId": dungeon_id, "policy": policy,
                }
        committed_context = copy.deepcopy(state.engine_context)
        self._set_now(state, now_ms)
        account_corpus = (active["accountCorpus"] if active is not None else {
            "scope": "runtime-adapter committed account",
            "profileCode": state.profile_code,
            "_logical": dict(state.logical),
            # The settlement probe compares against the dispatch's normalized
            # per-domain view, so pass the expanded domains even for packed roots.
            "_stored": self._expanded_domains(state.stored),
        })
        action_id = f"balance-expedition-{state.expedition_index + 1}"
        if self._ephemeral_live_model():
            return self._execute_ephemeral_expedition(
                handle, state, committed_context, account_corpus, action_id, dungeon_id, policy, now_ms,
                squad_id=squad_id, before_auto_ack=before_auto_ack, online_until_ms=online_until_ms)
        total_started = time.perf_counter()
        dispatch_ms = float(active.get("dispatchMs", 0.0)) if active is not None else 0.0
        live_ms = settlement_ms = 0.0

        with self._modules.scope(), self._native_random_scope(state), self._authored_case_compatibility_patch():
            if active is None:
                try:
                    phase_started = time.perf_counter()
                    codec = self._authored.full_flow.CodecMeter()
                    with self._dispatch_dungeon_override(dungeon_id, squad_id):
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
                except Exception as exc:
                    return self._runtime_failure(
                        state, committed_context, exc, "DISPATCH",
                        "credit_authored_exploration_flow_probe.py:_measure_connected_dispatch",
                        dungeon_id, policy)
            else:
                dispatch = active["dispatch"]
            try:
                phase_started = time.perf_counter()
                if online_until_ms is None and active is None:
                    with self._live_dependency_patch(squad_id):
                        live = self._authored.run_authored_live(
                            dispatch, max_commands=self.max_commands, include_cold_reconnect=False)
                    case = live.get("_case")
                    if case is None:
                        raise RuntimeError("authored live result omitted execution case")
                else:
                    if __package__:
                        continuation_module = importlib.import_module(f"{__package__}.runtime_continuation_probe")
                    else:
                        continuation_module = importlib.import_module("runtime_continuation_probe")
                    with self._live_dependency_patch(squad_id):
                        if active is None:
                            continuation = continuation_module.start(self, dispatch)
                        else:
                            continuation = active["continuation"]
                            self._authored._install_connected_engine_context(
                                continuation["case"], state.engine_context)
                        deadline_utc = (None if online_until_ms is None else
                                        state.epoch_offset_ms + state.origin_utc_ms + online_until_ms)
                        advanced = continuation_module.advance(
                            self, continuation, max_commands=self.max_commands,
                            online_until_utc_ms=deadline_utc)
                    if advanced["completed"] is not True:
                        partial = advanced["snapshot"]
                        records = dict(state.records)
                        records.update(partial["records"])
                        logical = dict(partial["logical"])
                        if set(logical) != set(ACCOUNT_DOMAINS):
                            raise RuntimeError("continuation pause did not preserve complete account corpus")
                        state.logical = logical
                        state.records = records
                        state.stored = self._durable_domains(records)
                        state.engine_context = continuation["engineContext"]
                        stores = copy.deepcopy(dispatch.get("_connectedStores", state.stores))
                        stores["USER:" + state.profile_code] = dict(records)
                        state.stores = stores
                        state.last_case = continuation["case"]
                        state.active_expedition = {
                            "dungeonId": dungeon_id, "policy": policy,
                            "requestedSquadId": squad_id,
                            "squadId": str(dispatch.get("squadId", squad_id or "")),
                            "dispatch": dispatch, "accountCorpus": account_corpus,
                            "continuation": continuation, "dispatchMs": dispatch_ms,
                        }
                        current = self.export_state(handle)
                        live_ms = (time.perf_counter() - phase_started) * 1000.0
                        return {
                            "ok": True, "supported": True, "status": "PAUSED_ONLINE_WINDOW",
                            "code": "ONLINE_WINDOW_END", "authoritative": True,
                            "statePreserved": False, "resumable": True, "completed": False,
                            "snapshotId": self.snapshot.snapshot_id,
                            "seed": state.seed, "expeditionIndex": state.expedition_index,
                            "dungeonId": dungeon_id, "policy": policy,
                            "jobId": str(dispatch.get("jobId", "")),
                            "timing": {
                                "nowMs": now_ms,
                                "onlineUntilMs": online_until_ms,
                                "pausedAtMs": int(state.engine_context["utcMs"])
                                    - state.epoch_offset_ms - state.origin_utc_ms,
                                "nextCommandAtMs": int(advanced["nextCommandUtcMs"])
                                    - state.epoch_offset_ms - state.origin_utc_ms,
                                "commandCount": int(advanced["commandCount"]),
                                "ackCount": int(advanced["ackCount"]),
                            },
                            "state": current,
                            "hostTimingMs": {
                                "dispatch": round(dispatch_ms, 3),
                                "authoredLive": round(live_ms, 3),
                                "total": round((time.perf_counter() - total_started) * 1000.0, 3),
                            },
                            "sourceAssertions": {
                                "actualAuthoredSchedulerExecuted": True,
                                "syntheticOutcomeGenerated": False,
                                "sameLiveCaseRetainedForResume": True,
                            },
                        }
                    live = advanced["live"]
                    case = live.get("_case")
                    if case is None:
                        raise RuntimeError("continuation live result omitted execution case")
                live_ms = (time.perf_counter() - phase_started) * 1000.0
            except Exception as exc:
                return self._runtime_failure(
                    state, committed_context, exc, "AUTHORED_LIVE",
                    "credit_authored_exploration_flow_probe.py:run_authored_live",
                    dungeon_id, policy)
            try:
                phase_started = time.perf_counter()
                with self._settlement_action_ids(state.expedition_index + 1):
                    original_ack = self._settlement._ack
                    if before_auto_ack is not None:
                        callback_called = False

                        def hooked_ack(ack_case: Any, job_id: str, ack_squad_id: str, action: str) -> Any:
                            nonlocal callback_called
                            if not callback_called:
                                before_auto_ack(ack_case, job_id, ack_squad_id)
                                callback_called = True
                            return original_ack(ack_case, job_id, ack_squad_id, action)

                        self._settlement._ack = hooked_ack
                    try:
                        settlement = self._settlement.measure_connected_settlement(
                            account_corpus,
                            max_commands=self.max_commands,
                            supplied_front=(dispatch, live, case),
                            include_diagnostics=False,
                        )
                    finally:
                        self._settlement._ack = original_ack
                settlement_ms = (time.perf_counter() - phase_started) * 1000.0
            except Exception as exc:
                return self._runtime_failure(
                    state, committed_context, exc, "SETTLEMENT_ACK",
                    "credit_connected_settlement_probe.py:measure_connected_settlement",
                    dungeon_id, policy)

        if settlement.get("status") != "OK":
            # `frontUntouched` is the probe's explicit proof that no settlement
            # product mutation ran.  Only that case can be returned as an ordinary
            # unsupported boundary.  A product ClaimAuto failure entered the host
            # and may have committed before returning its rejection.
            if settlement.get("frontUntouched") is True:
                return self._unsupported(str(settlement.get("code", "SETTLEMENT_UNSUPPORTED")),
                                         dungeon_id=dungeon_id, policy=policy)
            state.host_state_unknown = True
            return {
                "ok": False, "supported": True, "status": "REJECTED",
                "code": str(settlement.get("code", "SETTLEMENT_REJECTED")),
                "authoritative": True, "statePreserved": False,
                "hostStateUnknown": True, "failureBoundary": "SETTLEMENT_CLAIM",
                "dungeonId": dungeon_id, "policy": policy,
                "snapshotId": self.snapshot.snapshot_id,
            }

        logical = dict(settlement["_actualDomainPayloads"]["afterAck"])
        records = {str(key): str(value) for key, value in settlement["_afterAckRecords"].items()}
        if set(logical) != set(ACCOUNT_DOMAINS):
            raise RuntimeError("settlement did not preserve the complete committed account corpus")
        stored = self._durable_domains(records)

        stores = copy.deepcopy(dispatch.get("_connectedStores", state.stores))
        for namespace, bucket in settlement.get("_sharedStores", {}).items():
            stores[namespace] = copy.deepcopy(bucket)
        stores["USER:" + state.profile_code] = dict(records)

        state.logical = logical
        state.stored = stored
        state.records = records
        state.stores = stores
        state.active_expedition = None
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
        terminal = self._terminal_outcome(live, settlement, str(dispatch.get("squadId", squad_id or "")))
        normal_storage = settlement.get("normalStorage") if isinstance(settlement.get("normalStorage"), dict) else {}
        normal_events = normal_storage.get("events") if isinstance(normal_storage.get("events"), list) else []
        pre_dispatch = dispatch.get("_preDispatchAccount") if isinstance(dispatch.get("_preDispatchAccount"), dict) else {}
        pre_logical = pre_dispatch.get("logical") if isinstance(pre_dispatch.get("logical"), dict) else {}
        exact_source_domains = {
            domain: pre_logical.get(domain) == account_corpus["_logical"].get(domain)
            for domain in ("Characters", "Squads", "Inventory")
        }
        json_callers: list[dict[str, Any]] = []
        if self.profile_json_callers and state.last_case is not None:
            counts = state.last_case.lua.globals().runtimeJsonEncodeCallerCounts
            if counts is not None:
                json_callers = [
                    {"caller": str(key), "calls": int(value)} for key, value in counts.items()
                ]
                json_callers.sort(key=lambda row: (-row["calls"], row["caller"]))
                json_callers = json_callers[:20]
        native_json_stats: dict[str, Any] = {"installed": False}
        native_json_module = getattr(state.last_case, "balance_native_json_module", None) if state.last_case is not None else None
        if native_json_module is not None:
            native_json_stats = _json_clone(native_json_module.statistics(state.last_case))
        return {
            "ok": True,
            "supported": True,
            "code": "OK",
            "status": "OK",
            "completed": True,
            "authoritative": True,
            "snapshotId": self.snapshot.snapshot_id,
            "seed": state.seed,
            "expeditionIndex": state.expedition_index,
            "dungeonId": dungeon_id,
            "policy": policy,
            "jobId": str(dispatch.get("jobId", "")),
            **({"cleared": terminal["cleared"]} if "cleared" in terminal else {}),
            "timing": {
                "nowMs": now_ms,
                "completedAtMs": int(state.engine_context["utcMs"]) - state.epoch_offset_ms - state.origin_utc_ms,
                "commandCount": int(live.get("commands", {}).get("count", 0)),
                "ackCount": int(live.get("commands", {}).get("ackCount", 0)),
                "steps": int(live.get("commands", {}).get("steps", 0)),
                "battleReplayCount": int(live.get("commands", {}).get("battleReplayCount", 0)),
                "decisionTraceCount": len((live.get("_logicalSession") or {}).get("run", {}).get("decisionTrace", [])),
            },
            "outcome": copy.deepcopy(live.get("_result")),
            "terminal": terminal,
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
                "settlementCreditGroups": _host_credit_groups(normal_events),
                "settlementCallCount": len(normal_events),
            },
            "sourceAssertions": {
                "preDispatchAllDomainsExact": bool(
                    dispatch.get("preDispatchAccountBridge", {}).get("preDispatchAllDomainsExact")),
                "frozenInputDomainsExact": exact_source_domains,
                "actualAuthoredSchedulerExecuted": True,
                "actualSettlementExecuted": True,
                "syntheticOutcomeGenerated": False,
            },
            "sourcePlayerTime": {
                "status": "UNKNOWN",
                "engineElapsedMs": max(0, int(state.engine_context["utcMs"])
                                       - state.epoch_offset_ms - state.origin_utc_ms - now_ms),
                "kind": "ENGINE_SIMULATION_TIME_NOT_USER_DURATION",
            },
            "nativeJson": native_json_stats,
            **({"hostDiagnostics": {"jsonEncodeTopCallers": json_callers}}
               if self.profile_json_callers else {}),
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
            "initialProfileEvidence": copy.deepcopy(getattr(state, "initial_profile_details", {})),
            "nativeRandom": state.native_random.evidence(),
            "hostStateUnknown": bool(state.host_state_unknown),
            "runtimeClockElapsedMs": max(0, int(state.engine_context["utcMs"])
                                         - state.epoch_offset_ms - state.origin_utc_ms),
            "clock": {
                "origin_utc_ms": int(state.origin_utc_ms),
                "source_epoch_offset_ms": int(state.epoch_offset_ms),
                "elapsed_ms": max(0, int(state.engine_context["utcMs"])
                                  - state.epoch_offset_ms - state.origin_utc_ms),
                "source_utc_ms": int(state.engine_context["utcMs"]),
            },
            "expeditionContinuationActive": state.active_expedition is not None,
            "activeExpedition": (None if state.active_expedition is None else {
                "dungeonId": str(state.active_expedition.get("dungeonId", "")),
                "policy": str(state.active_expedition.get("policy", "")),
                "squadId": state.active_expedition.get("squadId"),
                "jobId": str(state.active_expedition.get("dispatch", {}).get("jobId", "")),
            }),
            "activeLeague": (None if state.active_league is None else {
                "dungeonId": str(state.active_league.get("dungeonId", "")),
                "squadId": str(state.active_league.get("squadId", "")),
                "phase": state.active_league.get("begin", {}).get("phase"),
                "roundIndex": state.active_league.get("begin", {}).get("roundIndex"),
            }),
            "resources": resources,
            "wallet": copy.deepcopy(resources.get("wallet", {})) if isinstance(resources, dict) else {},
            "energy": copy.deepcopy(resources.get("energy")) if isinstance(resources, dict) else None,
            "characters": characters,
            "inventory": inventory,
            "core": core,
            "league": league,
            "pending": pending,
            "quest_progress": self._decode_domain(state, "QuestProgress"),
            "achievement_progress": self._decode_domain(state, "AchievementProgress"),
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
        if state.host_state_unknown:
            raise RuntimeError("ACCOUNT_HOST_STATE_UNKNOWN")
        if state.last_case is None:
            raise RuntimeError("ACTION_CONTEXT_UNAVAILABLE_BEFORE_EXPEDITION")
        self._set_now(state, now_ms)
        case = state.last_case
        with self._modules.scope():
            self._authored._install_connected_engine_context(case, state.engine_context)
            state.native_random.bind(case.lua)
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
            elif g.connectedStorageRecords is not None and g.balanceEphLogicalJson is not None:
                # EPHEMERAL_RUN_V1 expeditions finish on their dispatch VM (no settlement case).
                logical = {str(key): str(value) for key, value in
                           json.loads(str(g.balanceEphLogicalJson())).items()}
                records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
            else:
                raise RuntimeError("ACTION_DURABLE_RECORDS_UNAVAILABLE")
            if set(logical) != set(ACCOUNT_DOMAINS):
                raise RuntimeError("action host did not preserve the complete committed account corpus")
            self._authored._capture_connected_engine_context(case, state.engine_context)
            state.logical = dict(logical)
            state.records = records
            # create_account already built the layout codec, so this never nests a module scope.
            state.stored = self._durable_domains(records)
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
            # NormalizeCharacter resolves the clinic job rule; loading it alone leaves a nil method call.
            "FacilityTrainingPolicyLogic": {"NormalizeCharacter", "ResolveClinicJobRule"},
            "FacilityRandomPolicyLogic": {"LegacySequenceSeedV1"},
            "SkillSelectionPolicyLogic": None,
            "SkillMasteryProgressPolicyLogic": None,
            "GrowthChoiceLogic": None,
            "GrowthLogic": None,
            "SkillEquipmentContextSupportLogic": None,
            "GrowthApplicationLogic": {
                "Result", "FindCharacterInData", "AttachEquipmentContext",
                "ResolveLevelUp", "ResolveLevelUpMode_ApplyGrowth", "ResolveLevelUpMode",
                "ResolveSkillChoice", "RejectSkillChoice",
            },
            "PlayerClientSnapshotProjectorLogic": None,
            # The projector's resource view now includes the paid/free crystal split.
            "DimensionCrystalSplitLogic": None,
            "GrowthPolicyRulesLogic": None,
            "SkillCatalogIntegrityPolicyLogic": None,
            "SkillGrowthRuleCatalogLogic": None,
            "SkillEconomyCatalogLogic": None,
            "SkillDefinitionCatalogLogic": None,
            "SkillLoadoutPolicyLogic": None,
            "SkillCatalogLogic": None,
        }
        actions = importlib.import_module(f"{__package__}.domain_actions" if __package__ else "domain_actions")
        # load_class returns cached partial prototypes unchanged. Fill missing
        # authored methods rather than assuming a second load completed them.
        actions._install_action_dependencies(self, case, "SkillEquipmentApplicationLogic")
        for name, methods in selections.items():
            if methods is None:
                actions._complete_class(self, case, name)
            elif name == "FacilityTrainingPolicyLogic":
                # Older snapshots have no ResolveClinicJobRule; load only what the source declares.
                actions._load_selected(self, case, name, actions._authored_methods(self, name, methods))
            else:
                actions._load_selected(self, case, name, methods)
        # Dispatch intentionally loaded a narrow PlayerDBManager surface.  Add its
        # current projection method without replacing the live manager prototype.
        self._authored._install_source_method(
            case,
            "RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua",
            "PlayerDBManagerComponent",
            "BuildClientSnapshotJson",
        )
        actions._load_selected(self, case, "PlayerDBManagerComponent", {"BuildExpeditionHeader"})
        actions._load_selected(self, case, "PlayerCoreDataComponent", {"GetExpeditionProfile", "GetExpeditionProgression"})
        actions._complete_class(self, case, "ExpeditionProfileDomainLogic")

    def call_action(self, handle: object, kind: str, params: dict, now_ms: int) -> dict:
        state = self._handle_state(handle)
        if state.host_state_unknown:
            return {"ok": False, "supported": False, "status": "ERROR_HOST_BOUNDARY",
                    "code": "ACCOUNT_HOST_STATE_UNKNOWN", "kind": str(kind).upper(),
                    "authoritative": False, "statePreserved": False,
                    "snapshotId": self.snapshot.snapshot_id}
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
                result = module.apply_action(self, handle, kind, params, now_ms)
                if isinstance(result, dict):
                    mutated = result.get("mutated", result.get("changed", False)) is True
                    result.setdefault("statePreserved", not mutated)
                    result.setdefault("authoritative", result.get("supported", True) is not False
                                      and str(result.get("source", "")).startswith("AUTHORED"))
                    result.setdefault("snapshotId", self.snapshot.snapshot_id)
                return result
            except Exception as exc:
                return self._host_boundary_error(state, exc, kind)
        if state.last_case is None:
            result = self._unsupported("ACTION_CONTEXT_UNAVAILABLE_BEFORE_EXPEDITION")
            result["kind"] = kind
            return result

        before_logical = dict(state.logical)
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
            self.sync_action_state(handle, case)
            mutated = any(state.logical.get(key) != value for key, value in before_logical.items())
            if not ok:
                return {"ok": False, "supported": True, "status": "REJECTED", "code": code,
                        "kind": kind, "authoritative": True, "statePreserved": not mutated,
                        "snapshotId": self.snapshot.snapshot_id}
            return {"ok": True, "supported": True, "status": "OK", "code": code,
                    "kind": kind, "authoritative": True, "statePreserved": False,
                    "snapshotId": self.snapshot.snapshot_id}
        except Exception as exc:
            return self._host_boundary_error(state, exc, kind)

    def _active_roster_ids(self, state: _AccountState) -> list[str]:
        squads = self.cache.decode_json(state.logical["Squads"])
        if not isinstance(squads, dict):
            raise RuntimeError("SQUAD_PAYLOAD_INVALID")
        active_id = str(squads.get("activeSquadId", ""))
        for squad in squads.get("squads", []):
            if isinstance(squad, dict) and str(squad.get("squadId", "")) == active_id:
                member_ids = squad.get("memberIds")
                if isinstance(member_ids, list) and member_ids:
                    return [str(value) for value in member_ids]
        raise RuntimeError("ACTIVE_SQUAD_ROSTER_MISSING")

    def execute_league_match(self, handle: object, policy: str, now_ms: int,
                             *, online_until_ms: int | None = None) -> dict[str, Any]:
        """Execute one authored AUTO league round through the normal exploration settlement."""
        state = self._handle_state(handle)
        if state.host_state_unknown:
            return {"ok": False, "supported": False, "status": "ERROR_HOST_BOUNDARY",
                    "code": "ACCOUNT_HOST_STATE_UNKNOWN", "authoritative": False,
                    "statePreserved": False, "snapshotId": self.snapshot.snapshot_id}
        if not isinstance(policy, str) or not policy:
            raise ValueError("policy must be nonempty")
        if online_until_ms is not None:
            online_until_ms = _safe_int(online_until_ms, "online_until_ms")
        started = time.perf_counter()
        active_league = state.active_league
        begin_ms = 0.0
        if active_league is None:
            try:
                roster_ids = self._active_roster_ids(state)
            except Exception as exc:
                return self._host_boundary_error(state, exc, "BEGIN_LEAGUE_MATCH")

            begin_started = time.perf_counter()
            begin = self.call_action(handle, "BEGIN_LEAGUE_MATCH", {"character_ids": roster_ids}, now_ms)
            begin_ms = (time.perf_counter() - begin_started) * 1000.0
            if begin.get("supported") is False or begin.get("ok") is not True:
                return {**begin, "source": "AUTHORED_LEAGUE_BEGIN",
                        "hostTimingMs": {"beginLeague": round(begin_ms, 3)}}
            dungeon_id = str(begin.get("dungeonId", ""))
            league_squad_id = str(begin.get("squadId", ""))
            if not dungeon_id or not league_squad_id:
                state.host_state_unknown = True
                return {"ok": False, "supported": False, "status": "ERROR_HOST_BOUNDARY",
                        "code": "LEAGUE_BEGIN_IDENTITY_MISSING", "authoritative": False,
                        "statePreserved": False, "source": "AUTHORED_LEAGUE_BEGIN",
                        "snapshotId": self.snapshot.snapshot_id}

            after_begin = self.export_state(handle)
            pending_match = after_begin.get("league", {}).get("pendingMatch", {})
            if not isinstance(pending_match, dict) or pending_match.get("active") is not True \
                    or str(pending_match.get("progressMode", "")) != "AUTO" \
                    or str(pending_match.get("dungeonId", "")) != dungeon_id \
                    or str(pending_match.get("squadId", "")) != league_squad_id:
                state.host_state_unknown = True
                return {"ok": False, "supported": False, "status": "ERROR_HOST_BOUNDARY",
                        "code": "LEAGUE_PENDING_MATCH_MISMATCH", "authoritative": False,
                        "statePreserved": False, "source": "AUTHORED_LEAGUE_BEGIN",
                        "snapshotId": self.snapshot.snapshot_id}
            state.active_league = {
                "dungeonId": dungeon_id,
                "squadId": league_squad_id,
                "policy": policy,
                "begin": {"phase": begin.get("phase"), "roundIndex": begin.get("roundIndex")},
                "beginMs": begin_ms,
            }
        else:
            if str(active_league.get("policy", "")) != policy:
                return {"ok": False, "supported": True, "status": "REJECTED",
                        "code": "LEAGUE_CONTINUATION_POLICY_MISMATCH", "authoritative": True,
                        "statePreserved": True, "completed": False,
                        "snapshotId": self.snapshot.snapshot_id}
            dungeon_id = str(active_league.get("dungeonId", ""))
            league_squad_id = str(active_league.get("squadId", ""))
            begin = dict(active_league.get("begin", {}))
            begin_ms = float(active_league.get("beginMs", 0.0) or 0.0)
            if not dungeon_id or not league_squad_id:
                return self._host_boundary_error(
                    state, RuntimeError("LEAGUE_CONTINUATION_IDENTITY_MISSING"), "BEGIN_LEAGUE_MATCH")

        league_capture: dict[str, Any] = {}

        def settle_before_auto_ack(case: Any, job_id: str, squad_id: str) -> None:
            try:
                if __package__:
                    actions = importlib.import_module(f"{__package__}.domain_actions")
                else:
                    actions = importlib.import_module("domain_actions")
                actions._install_league(self, case)
                g = case.lua.globals()
                owner = g.owner
                pending = owner.GetComponent(owner, "script.PendingJobComponent")
                data = pending.GetData(pending)
                job = data["jobs"]["AUTO:" + squad_id]
                app = g._LeagueApplicationLogic
                action_id = f"balance-league-settle-{state.expedition_index + 1}"
                response = actions._league_store_transaction(
                    case, owner,
                    lambda: app.SettleAutoMatch(app, owner, job_id, job, action_id))
                if response.get("ok") is not True:
                    raise RuntimeError("LEAGUE_SETTLE_" + str(response.get("code", "FAILED")))
                league_component = owner.GetComponent(owner, "script.PlayerLeagueComponent")
                league_data = actions._plain(case, league_component.GetData(league_component))
                settlement_row = league_data.get("pendingSettlement", {})
                if not isinstance(settlement_row, dict) or settlement_row.get("active") is not True:
                    raise RuntimeError("LEAGUE_SETTLEMENT_NOT_PERSISTED")
                league_capture.update({
                    "settlementId": str(settlement_row.get("settlementId", "")),
                    "settlementPhase": str(settlement_row.get("phase", "")),
                    "settlementRoundIndex": int(settlement_row.get("roundIndex", 0) or 0),
                    "seasonPhaseAfterSettle": str((league_data.get("season") or {}).get("phase", "")),
                    "seasonRoundAfterSettle": int((league_data.get("season") or {}).get("currentRound", 0) or 0),
                })
            except Exception:
                raise

        run = self.execute_expedition(
            handle, dungeon_id, policy, now_ms,
            squad_id=league_squad_id,
            before_auto_ack=settle_before_auto_ack,
            online_until_ms=online_until_ms)
        if run.get("status") == "PAUSED_ONLINE_WINDOW":
            return {**run, "source": "AUTHORED_LEAGUE_AUTO_EXPLORATION",
                    "completed": False, "leagueContinuationActive": True,
                    "leagueBegin": {"phase": begin.get("phase"), "roundIndex": begin.get("roundIndex")}}
        if run.get("ok") is not True:
            return {**run, "source": "AUTHORED_LEAGUE_AUTO_EXPLORATION",
                    "leagueBegin": {"phase": begin.get("phase"), "roundIndex": begin.get("roundIndex")}}
        settlement_id = str(league_capture.get("settlementId", ""))
        if not settlement_id:
            state.host_state_unknown = True
            return {"ok": False, "supported": False, "status": "ERROR_HOST_BOUNDARY",
                    "code": "LEAGUE_SETTLEMENT_ID_MISSING", "authoritative": False,
                    "statePreserved": False, "source": "AUTHORED_LEAGUE_SETTLEMENT",
                    "snapshotId": self.snapshot.snapshot_id}
        if state.active_league is not None:
            state.active_league["settlement"] = dict(league_capture)

        ack_now = int(run.get("timing", {}).get("completedAtMs", now_ms))
        ack = self.call_action(handle, "ACK_LEAGUE_SETTLEMENT", {"settlement_id": settlement_id}, ack_now)
        if ack.get("supported") is False or ack.get("ok") is not True:
            return {**ack, "source": "AUTHORED_LEAGUE_ACK", "leagueSettlement": league_capture}
        final_state = self.export_state(handle)
        final_league = final_state.get("league", {})
        final_pending = final_league.get("pendingSettlement", {}) if isinstance(final_league, dict) else {}
        if isinstance(final_pending, dict) and final_pending.get("active") is True:
            state.host_state_unknown = True
            return {"ok": False, "supported": False, "status": "ERROR_HOST_BOUNDARY",
                    "code": "LEAGUE_SETTLEMENT_ACK_NOT_DURABLE", "authoritative": False,
                    "statePreserved": False, "source": "AUTHORED_LEAGUE_ACK",
                    "snapshotId": self.snapshot.snapshot_id}

        state.active_league = None
        final_state = self.export_state(handle)
        host_timing = dict(run.get("hostTimingMs", {}))
        host_timing["beginLeague"] = round(begin_ms, 3)
        host_timing["totalLeagueRound"] = round((time.perf_counter() - started) * 1000.0, 3)
        return {
            "ok": True, "supported": True, "status": "OK", "code": "OK", "completed": True,
            "authoritative": True, "statePreserved": False,
            "source": "AUTHORED_LEAGUE_AUTO_ROUND",
            "snapshotId": self.snapshot.snapshot_id,
            "dungeonId": dungeon_id, "squadId": league_squad_id,
            "jobId": str(run.get("jobId", "")),
            "cleared": run.get("cleared") if "cleared" in run else None,
            "elapsed_ms": run.get("elapsed_ms"),
            "timing": copy.deepcopy(run.get("timing", {})),
            "hostTimingMs": host_timing,
            "terminal": copy.deepcopy(run.get("terminal", {})),
            "leagueBegin": {"phase": begin.get("phase"), "roundIndex": begin.get("roundIndex")},
            "leagueSettlement": league_capture,
            "leagueAck": {"code": ack.get("code"), "ok": ack.get("ok")},
            "state": final_state,
        }
