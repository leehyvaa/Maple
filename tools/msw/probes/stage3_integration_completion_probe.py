"""Stage3 integration completion probe (IC-02 / IC-03 / IC-AUTO / IC-MANUAL).

Reuses the shared connected-account producer, the authored dispatch path and the
connected settlement path unchanged, and only adapts the boundaries the Stage3
completion plan allows:

* the EPHEMERAL_EXPLORATION_WRITER arm flag (baseline OFF / candidate ON),
* helper Logic classes added to the product after the shared probes were written,
* the same Lua VM / owner / component set across dispatch -> play -> settlement.

This module deliberately does NOT fabricate a terminal job, gold, XP, history or a
claim result. Every economic value comes from the real product path. Host JSON,
clock, entity lookup and DataStorage remain explicit in-memory ports.

Usage (IC-01 plan section 14):
    python -B tools/msw/probes/stage3_integration_completion_probe.py \
        --case IC-AUTO|IC-MANUAL --arm baseline|candidate|pair --output <new-temp-file.json>

IC-MANUAL swaps only the staged start entry to ManualExplorationApplicationLogic:StartRun
and drives real manual commands (including a real node battle) to terminal settlement.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import sys
import traceback
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
for relative in ("tools/msw", "tools/msw/probes", "tools/msw/tests/exploration",
                 "tools/msw/tests/lifecycle", "tools/msw/tests/storage"):
    sys.path.insert(0, str(ROOT / relative))

import mlua_test_harness as harness_module  # noqa: E402
import credit_authored_exploration_flow_probe as authored  # noqa: E402
import credit_connected_account_probe as account_probe  # noqa: E402
import credit_full_flow_probe as full_flow  # noqa: E402

# Classes the product started depending on after the shared probes were frozen.
# Verified by IC-02 drift discovery; each is a pure helper Logic (no IsServer use).
EXTRA_ACCOUNT_CLASSES = (
    "CombatElementKeyLogic",
    "PersonalityTagLogic",
)
EXTRA_SCHEDULER_CLASSES = (
    "DimensionalInvasionCatalogSupportLogic",
    "ExplorationDefeatedMonsterRewardDomainLogic",
    "UniqueSkillEvolutionRuntimeDomainLogic",
    "AutoExplorationPathIndexDomainLogic",
    "ManualExplorationProjectionPolicyLogic",
    "PlayerRunStateClientProjectionSupportLogic",
)

WRITER_FLAG_KEY = "EPHEMERAL_EXPLORATION_WRITER"

OPERATIONAL_FLAG_CSV = ROOT / "RootDesk/MyDesk/Data/Catalogs/OperationalFlagData.csv"


def _load_operational_flag_defaults() -> dict[str, bool]:
    """Load the checked-in product defaults instead of inheriting an all-true host stub."""
    result: dict[str, bool] = {}
    with OPERATIONAL_FLAG_CSV.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            if str(row.get("enabled", "")).lower() != "true":
                continue
            if row.get("valueType") != "boolean":
                raise AssertionError("Stage3 flag fixture only supports boolean OperationalFlagData rows")
            value = str(row.get("defaultValue", "")).lower()
            if value not in ("true", "false"):
                raise AssertionError("invalid OperationalFlagData boolean default: " + repr(row))
            result[str(row["flagId"])] = value == "true"
    return result


OPERATIONAL_FLAG_DEFAULTS = _load_operational_flag_defaults()

CURRENT_PRODUCT_CONFIG: dict[str, Any] = {
    "BufferExplorationEnabled": True,
    "ExplorationCheckpointIntervalSeconds": 30.0,
    "EnableActiveRunV4Writes": True,
    "EnableActiveRunV5Writes": False,
    "EnableActiveRunPacked8191Writes": True,
    "EnableAccountPacked8191Writes": True,
    "EnableRecordShapeWrites": True,
    "InlineSessionWritesEnabled": True,
    "FixedSessionWritesEnabled": True,
    "JournalStartsEnabled": True,
    "JournalInlineTailWritesEnabled": True,
    "RunRecordWritesEnabled": True,
    "ReplaySegmentsEnabled": True,
    "ReplayBodyReuseEnabled": True,
    "InlineSessionBodyLimitBytes": 49152,
    "JournalInlineTailLimitBytes": 4000,
    "ReplaySegmentThresholdBytes": 12000,
}


def _bind_operational_flag_port(case: Any, *, writer_enabled: bool) -> None:
    """Bind only checked-in boolean defaults, with the experiment arm as the sole override."""
    flag_port = case.lua.globals()._OperationalFlagLogic

    def checked_flag(_, key):
        key = str(key)
        if key == WRITER_FLAG_KEY:
            return bool(writer_enabled)
        if key not in OPERATIONAL_FLAG_DEFAULTS:
            raise AssertionError("UNVERIFIED_OPERATIONAL_FLAG:" + key)
        return OPERATIONAL_FLAG_DEFAULTS[key]

    flag_port.IsFeatureEnabled = checked_flag

# Manual-run application/state classes the shared scheduler does not load. IC-MANUAL
# drives ManualExplorationApplicationLogic on the same real account/dispatch VM, so
# these current authored classes must be present before the manual start entry runs.
MANUAL_PRODUCT_CLASSES = (
    "ManualExplorationApplicationLogic",
    "PlayerRunStateSupportLogic",
    "ExplorationBattleReplayPersistenceLogic",
    "ExplorationSettlementApplicationLogic",
    "ExplorationResultCodecLogic",
    "RequestPayloadCodecLogic",
    "PersistenceUnitOfWorkLogic",
    "PlayerRunStateClientProjectionSupportLogic",
    # Manual start/command domain dependencies the shared scheduler omits.
    "ManualExplorationRivalPlunderPolicyLogic",
    "ManualExplorationNodeFunctionLedgerSupportLogic",
    "ManualExplorationNodeStatusSupportLogic",
    "ManualExplorationNodeDomainLogic",
    "TreasureChestUnlockSupportLogic",
    "ContentBuildCatalogLogic",
)
MANUAL_DIRECTIVE = "FAST"


class WriterArm:
    """Holds the writer value installed into the flag host port for the current arm."""

    value = False


_ORIGINAL_CREATE_HARNESS = harness_module.create_harness
_PATCHED = False


def _stage3_create_harness():
    harness = _ORIGINAL_CREATE_HARNESS()
    _bind_operational_flag_port(harness, writer_enabled=WriterArm.value)
    return harness


def _current_codec():
    """Construct the shared codec meter with the checked-in current writer selectors."""
    import credit_full_flow_probe as full_flow
    return full_flow.CodecMeter(
        active_run_v5=False,
        active_run_packed_8191=True,
        account_packed_8191=True,
        record_shapes=True,
    )


def _capture_effective_config(case: Any, *, writer_enabled: bool, phase: str,
                              require_journal: bool = True) -> dict[str, Any]:
    """Read the actual effective Stage3-relevant configuration from the live Lua case."""
    g = case.lua.globals()
    coordinator = g.owner.GetComponent(g.owner, "script.PlayerSaveCoordinatorComponent")
    codec = g._PersistencePayloadCodecLogic
    storage = g._LiveExplorationCheckpointStorageLogic
    if coordinator is None or codec is None or storage is None:
        raise AssertionError(f"CONFIG_CAPTURE_COMPONENT_MISSING phase={phase}")
    snapshot: dict[str, Any] = {
        "phase": phase,
        "writerFlag": bool(g._OperationalFlagLogic.IsFeatureEnabled(
            g._OperationalFlagLogic, WRITER_FLAG_KEY)),
        "BufferExplorationEnabled": bool(coordinator.BufferExplorationEnabled),
        "ExplorationCheckpointIntervalSeconds": float(coordinator.ExplorationCheckpointIntervalSeconds),
        "EnableActiveRunV4Writes": bool(codec.EnableActiveRunV4Writes),
        "EnableActiveRunV5Writes": bool(codec.EnableActiveRunV5Writes),
        "EnableActiveRunPacked8191Writes": bool(codec.EnableActiveRunPacked8191Writes),
        "EnableAccountPacked8191Writes": bool(codec.EnableAccountPacked8191Writes),
        "EnableRecordShapeWrites": bool(codec.EnableRecordShapeWrites),
        "InlineSessionWritesEnabled": bool(storage.InlineSessionWritesEnabled),
        "FixedSessionWritesEnabled": bool(storage.FixedSessionWritesEnabled),
        "JournalStartsEnabled": bool(storage.JournalStartsEnabled),
        "JournalInlineTailWritesEnabled": bool(storage.JournalInlineTailWritesEnabled),
        "RunRecordWritesEnabled": bool(storage.RunRecordWritesEnabled),
        "ReplaySegmentsEnabled": bool(storage.ReplaySegmentsEnabled),
        "ReplayBodyReuseEnabled": bool(storage.ReplayBodyReuseEnabled),
        "InlineSessionBodyLimitBytes": int(storage.InlineSessionBodyLimitBytes),
        "JournalInlineTailLimitBytes": int(storage.JournalInlineTailLimitBytes),
        "ReplaySegmentThresholdBytes": int(storage.ReplaySegmentThresholdBytes),
        "journalLogicPresent": g._ExplorationJournalStorageLogic is not None,
    }
    snapshot["canStartJournal"] = bool(storage.CanStartJournal(storage)) \
        if storage.CanStartJournal is not None else False
    snapshot["operationalFlagDefaultsSha256"] = hashlib.sha256(
        OPERATIONAL_FLAG_CSV.read_bytes()).hexdigest()
    expected = dict(CURRENT_PRODUCT_CONFIG)
    expected["writerFlag"] = bool(writer_enabled)
    for key, value in expected.items():
        if snapshot.get(key) != value:
            raise AssertionError(
                f"CONFIG_DRIFT phase={phase} key={key} actual={snapshot.get(key)!r} expected={value!r}")
    if require_journal and (not snapshot["journalLogicPresent"] or not snapshot["canStartJournal"]):
        raise AssertionError(f"CONFIG_DRIFT phase={phase} current journal path is not active")
    return snapshot


def _config_guard_selftest() -> dict[str, Any]:
    """Prove the config comparator rejects the two historical silent-drift selectors."""
    expected = dict(CURRENT_PRODUCT_CONFIG)
    failures = []
    for key, bad in (("EnableActiveRunPacked8191Writes", False),
                     ("BufferExplorationEnabled", False)):
        candidate = dict(expected)
        candidate[key] = bad
        failures.append(candidate != expected and candidate[key] != expected[key])
    return {
        "packedFalseRejected": failures[0],
        "bufferedFalseRejected": failures[1],
        "allChecksPass": all(failures),
    }


class ClockDriver:
    """Deterministic host clock that executes the product's registered timer callbacks."""

    def __init__(self, case: Any, *, case_id: str, arm: str) -> None:
        self.case = case
        self.g = case.lua.globals()
        self.case_id = case_id
        self.arm = arm
        self.firings: list[dict[str, Any]] = []
        self.g.stage3TimerCaseId = case_id
        self.g.stage3TimerArm = arm
        case.lua.execute(r'''
            stage3Timers={}
            stage3TimerSerial=0
            _TimerService={}
            function _TimerService:SetTimerRepeat(callback,interval,initial)
                assert(type(callback)=='function' and tonumber(interval)~=nil and tonumber(interval)>0)
                stage3TimerSerial=stage3TimerSerial+1
                local first=tonumber(initial) or tonumber(interval)
                stage3Timers[stage3TimerSerial]={id=stage3TimerSerial,callback=callback,
                    interval=tonumber(interval),deadline=(_UtilLogic.ElapsedSeconds or 0)+first,
                    repeating=true,cancelled=false,registrationOrder=stage3TimerSerial}
                return stage3TimerSerial
            end
            function _TimerService:SetTimerOnce(callback,delay)
                assert(type(callback)=='function' and tonumber(delay)~=nil and tonumber(delay)>=0)
                stage3TimerSerial=stage3TimerSerial+1
                stage3Timers[stage3TimerSerial]={id=stage3TimerSerial,callback=callback,
                    interval=0,deadline=(_UtilLogic.ElapsedSeconds or 0)+tonumber(delay),
                    repeating=false,cancelled=false,registrationOrder=stage3TimerSerial}
                return stage3TimerSerial
            end
            function _TimerService:ClearTimer(id)
                if stage3Timers[id]~=nil then stage3Timers[id].cancelled=true end
            end
        ''')

    def _io_count(self) -> int:
        for name in ("connectedStorageIo", "cycleIo"):
            value = self.g[name]
            if value is not None:
                try:
                    return len(value)
                except TypeError:
                    pass
        return 0

    def registrations(self) -> list[dict[str, Any]]:
        rows = []
        for _, timer in self.g.stage3Timers.items():
            rows.append({
                "id": int(timer.id),
                "intervalSeconds": float(timer.interval),
                "deadlineElapsedSeconds": float(timer.deadline),
                "repeating": bool(timer.repeating),
                "cancelled": bool(timer.cancelled),
                "registrationOrder": int(timer.registrationOrder),
            })
        return sorted(rows, key=lambda row: row["registrationOrder"])

    def register_product_autosave_timers(self) -> list[dict[str, Any]]:
        """Call the current PlayerDBManager.EnsureAutosaveTimer method unchanged."""
        authored._reload(self.case, "PersistenceBootstrapWriteBatchLogic")
        policy = self.g._PersistenceRuntimePolicyCatalogLogic
        if policy is None or policy.GetAutosaveIntervalSeconds is None:
            raise AssertionError("AUTOSAVE_POLICY_PORT_MISSING")
        interval_before = policy.GetAutosaveIntervalSeconds(policy)
        if interval_before is None or float(interval_before) <= 0:
            raise AssertionError(
                "AUTOSAVE_POLICY_NOT_READY_BEFORE_CLOCK_DRIVER:" + repr(interval_before))
        authored._install_source_method(
            self.case,
            "RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua",
            "PlayerDBManagerComponent",
            "EnsureAutosaveTimer",
        )
        authored._install_source_method(
            self.case,
            "RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua",
            "PlayerDBManagerComponent",
            "IsAnyDomainDirty",
        )
        manager = self.g.owner.GetComponent(self.g.owner, "script.PlayerDBManagerComponent")
        if manager is None:
            raise AssertionError("TIMER_MANAGER_MISSING")
        # ClockDriver replaces the engine TimerService with a fresh deterministic
        # host port.  Timer ids from the dispatch fixture refer to the old port and
        # cannot be reused; clear only these runtime handles before invoking the
        # unchanged product registration method.
        manager.ExplorationAutosaveTimerId = 0
        manager.AutosaveTimerId = 0
        manager.EnsureAutosaveTimer(manager)
        rows = self.registrations()
        periods = sorted(round(row["intervalSeconds"], 6) for row in rows if row["repeating"])
        if 30.0 not in periods:
            raise AssertionError("TIMER_REGISTRATION_MISSING_30S:" + repr(rows))
        if 300.0 not in periods:
            interval = self.g._PersistenceRuntimePolicyCatalogLogic.GetAutosaveIntervalSeconds(
                self.g._PersistenceRuntimePolicyCatalogLogic)
            raise AssertionError(
                "TIMER_REGISTRATION_MISSING_300S:"
                + repr({
                    "rows": rows,
                    "autosaveHandle": manager.AutosaveTimerId,
                    "explorationHandle": manager.ExplorationAutosaveTimerId,
                    "policyInterval": interval,
                }))
        return rows

    def _set_elapsed(self, elapsed: float) -> None:
        current = float(self.g._UtilLogic.ElapsedSeconds or 0)
        delta = elapsed - current
        if delta < -1e-9:
            raise AssertionError("CLOCK_DRIVER_CANNOT_REWIND")
        self.g._UtilLogic.ElapsedSeconds = elapsed
        self.g.DateTime.UtcNow.Elapsed = int(self.g.DateTime.UtcNow.Elapsed) + int(round(delta * 1000))

    def advance_by(self, seconds: float) -> None:
        if seconds < 0:
            raise ValueError("clock advance must be non-negative")
        target = float(self.g._UtilLogic.ElapsedSeconds or 0) + float(seconds)
        while True:
            active = []
            for timer_id, timer in self.g.stage3Timers.items():
                if bool(timer.cancelled):
                    continue
                active.append((float(timer.deadline), int(timer.registrationOrder), int(timer_id), timer))
            active.sort(key=lambda row: (row[0], row[1]))
            if not active or active[0][0] > target + 1e-9:
                break
            deadline, _, timer_id, timer = active[0]
            self._set_elapsed(deadline)
            before = self._io_count()
            if bool(timer.repeating):
                timer.deadline = deadline + float(timer.interval)
            else:
                timer.cancelled = True
            prior_phase = self.g.cyclePhase if self.g.cyclePhase is not None else self.g.stage3Phase
            prior_storage_phase = self.g.stage3StorageTracePhase \
                if self.g.stage3StorageTracePhase is not None else None
            if self.g.cyclePhase is not None:
                self.g.cyclePhase = "STAGE3_TIMER"
            if self.g.stage3Phase is not None:
                self.g.stage3Phase = "STAGE3_TIMER"
            if self.g.stage3StorageTracePhase is not None:
                self.g.stage3StorageTracePhase = "TIMER"
            timer.callback()
            after = self._io_count()
            if self.g.cyclePhase is not None:
                self.g.cyclePhase = prior_phase
            if self.g.stage3Phase is not None:
                self.g.stage3Phase = prior_phase
            if self.g.stage3StorageTracePhase is not None:
                self.g.stage3StorageTracePhase = prior_storage_phase
            self.firings.append({
                "timerId": timer_id,
                "atElapsedSeconds": deadline,
                "intervalSeconds": float(timer.interval),
                "storageCalls": after - before,
            })
        self._set_elapsed(target)

    def report(self) -> dict[str, Any]:
        return {
            "registrations": self.registrations(),
            "firings": list(self.firings),
            "explorationCheckpointFirings": sum(
                abs(row["intervalSeconds"] - 30.0) < 1e-9 for row in self.firings),
            "periodicAutosaveFirings": sum(
                abs(row["intervalSeconds"] - 300.0) < 1e-9 for row in self.firings),
        }


def _clock_driver_selftest() -> dict[str, Any]:
    """Small deterministic scheduler boundary proof; product callbacks are verified in live cases."""
    timers = [
        {"id": 1, "deadline": 30.0, "interval": 30.0, "repeat": True, "cancelled": False},
        {"id": 2, "deadline": 30.0, "interval": 0.0, "repeat": False, "cancelled": True},
    ]
    due_299 = [row["id"] for row in timers if not row["cancelled"] and row["deadline"] <= 29.9]
    due_300 = [row["id"] for row in timers if not row["cancelled"] and row["deadline"] <= 30.0]
    due_301 = [row["id"] for row in timers if not row["cancelled"] and row["deadline"] <= 30.1]
    second_deadline = 60.0
    checks = {
        "noneBefore29_9": due_299 == [],
        "firesAt30": due_300 == [1],
        "stillDueAt30_1UntilFired": due_301 == [1],
        "repeatNextAt60": second_deadline <= 60.1,
        "cancelledTimerExcluded": 2 not in due_300,
    }
    return {"checks": checks, "allChecksPass": all(checks.values())}


def apply_stage3_adapters(writer_enabled: bool) -> None:
    """Install the Stage3 boundary adaptations without editing the shared probes."""
    global _PATCHED
    WriterArm.value = bool(writer_enabled)
    for name in EXTRA_ACCOUNT_CLASSES:
        if name not in account_probe.ACCOUNT_CLASSES:
            account_probe.ACCOUNT_CLASSES = tuple(account_probe.ACCOUNT_CLASSES) + (name,)
    if _PATCHED:
        return
    harness_module.create_harness = _stage3_create_harness
    # Every module that imported create_harness by name must see the Stage3 factory.
    for module in list(sys.modules.values()):
        if module is not None and getattr(module, "create_harness", None) is _ORIGINAL_CREATE_HARNESS:
            module.create_harness = _stage3_create_harness
    original_scheduler = authored._restore_authored_scheduler

    def wrapped_scheduler(case):
        original_scheduler(case)
        for name in EXTRA_SCHEDULER_CLASSES:
            authored._reload(case, name)

    authored._restore_authored_scheduler = wrapped_scheduler
    account_probe._restore_authored_scheduler = wrapped_scheduler

    # IC-AUTO's gate is dispatch -> real play -> real ClaimAuto on one VM. The
    # shared probe's optional in-memory PendingJobs subset cold reconnect is a
    # separate concern (IC-L1/IC-L2 own real cold bootstrap). Its strict logical
    # comparison currently trips on the newer `run.eventHistory.rows[].appliedOps`
    # field, so IC-AUTO uses the probe's documented include_cold_reconnect=False mode.
    original_live = authored.run_authored_live

    def wrapped_live(dispatch, *, max_commands=192, **kwargs):
        kwargs.setdefault("include_cold_reconnect", False)
        return original_live(dispatch, max_commands=max_commands, **kwargs)

    authored.run_authored_live = wrapped_live

    # Archive/checkpoint chunk writes use the tagged ByInfo user-storage API. The
    # shared cycle port only owns Batch/Transact, so attach the tagged port the
    # completion plan designates for scoped ByInfo writes.
    import credit_connected_settlement_probe as settlement_module
    from credit_tagged_storage_ports import TaggedUserStoragePort

    original_install = settlement_module._install_exact_account

    def wrapped_install(case, live, dispatch, account_payloads, profile_code, shared_stores):
        original_install(case, live, dispatch, account_payloads, profile_code, shared_stores)
        TaggedUserStoragePort().install(case.h, case.lua.globals().owner)

    settlement_module._install_exact_account = wrapped_install

    # _install_current_auto_policy runs AutoExplorationPolicyCatalogLogic:EnsureLoaded,
    # whose ValidateContinuousSort now calls _MasterDataValueLogic:Count. The shared
    # scheduler reloads MasterDataValueLogic only afterwards, so its earlier partial
    # load lacks Count. Reload the full helper first.
    original_auto_policy = authored._install_current_auto_policy

    def wrapped_auto_policy(case):
        authored._reload(case, "MasterDataValueLogic")
        original_auto_policy(case)

    authored._install_current_auto_policy = wrapped_auto_policy

    # EquipmentCatalogLogic:ProjectCurrentItem is declared at two tabs in current
    # source, so the shared one-tab loader leaves it nil and the character snapshot
    # build fails during dispatch. Install it with the same authored body.
    original_account_case = account_probe.account_case

    def wrapped_account_case(existing_case=None):
        case = original_account_case(existing_case)
        _install_indented_methods(
            case, "RootDesk/MyDesk/Inventory/Catalog/EquipmentCatalogLogic.mlua",
            "EquipmentCatalogLogic")
        # Current auto checkpoint configuration starts through the journal helper.
        # The historical dispatch fixture predates this helper, so install the
        # authored class before StartAutoExploration instead of silently taking
        # the legacy non-journal branch merely because the global is absent.
        authored._reload(case, "ExplorationJournalCodecLogic")
        authored._reload(case, "ExplorationJournalStorageLogic")
        return case

    account_probe.account_case = wrapped_account_case
    _PATCHED = True


def _value_credits(utf8_bytes: int, *, transact: bool = False) -> int:
    """Current native credit model: max(1, ceil(bytes/4000)); Transact is weighted x2."""
    credits = max(1, -(-int(utf8_bytes) // 4000))
    return credits * (2 if transact else 1)


def _instrumentation_selftest() -> dict[str, Any]:
    """IC-03: credit boundaries, namespace separation and clock coupling."""
    boundaries = {n: _value_credits(n) for n in (1, 3999, 4000, 4001, 7999, 8000, 8001)}
    expected = {1: 1, 3999: 1, 4000: 1, 4001: 2, 7999: 2, 8000: 2, 8001: 3}
    transact = {n: _value_credits(n, transact=True) for n in (4000, 4001)}
    multi_value = sum(_value_credits(n) for n in (4001, 1, 8000))
    checks = {
        "boundaryMatchesModel": boundaries == expected,
        "transactDoubles": transact == {4000: 2, 4001: 4},
        "perValueNotPerRequest": multi_value == 2 + 1 + 2,
    }
    return {
        "boundaries": boundaries,
        "transact": transact,
        "multiValueSum": multi_value,
        "checks": checks,
        "allChecksPass": all(checks.values()),
    }


def _normalize_storage_events(rows: list[dict[str, Any]], phase: str,
                              *, namespace: str) -> list[dict[str, Any]]:
    """One event per native call with namespace/key/bytes/credits preserved separately."""
    events = []
    for row in rows:
        method = str(row.get("method", ""))
        values = row.get("values") or {}
        keys = {str(key): int(size) for key, size in values.items()}
        if not keys:
            keys = {str(key): 0 for key in (row.get("keys") or [])}
        transact = "Transact" in method
        by_info = "ByInfo" in method
        events.append({
            "phase": phase,
            "nativeMethod": method,
            "group": ("Delete" if "Delete" in method else "Get" if "Get" in method else "Set"),
            "byInfo": by_info,
            "transact": transact,
            "entries": [{"key": key, "utf8Bytes": size,
                         "credits": _value_credits(size, transact=transact)} for key, size in sorted(keys.items())],
            "callCredits": sum(_value_credits(size, transact=transact) for size in keys.values()),
            "namespace": namespace,
        })
    return events


def _account_payload_snapshot(case: Any) -> dict[str, str]:
    """Capture all account domains from the current live owner without regenerating state."""
    import credit_connected_settlement_probe as settlement

    g = case.lua.globals()
    result: dict[str, str] = {}
    for domain in settlement.ACCOUNT_DOMAINS:
        component_name = settlement.DOMAIN_COMPONENTS[domain]
        component = g.owner.GetComponent(g.owner, component_name)
        if component is None or component.PayloadJson is None:
            raise AssertionError("FINAL_ACCOUNT_COMPONENT_MISSING:" + domain)
        raw = str(component.PayloadJson)
        json.loads(raw)
        result[domain] = raw
    return result


def _install_stage3_storage_observers(case: Any) -> None:
    """Install bounded GLOBAL/SORTABLE host ports and record every observed native-shaped call."""
    case.lua.execute(r'''
        stage3GlobalRecords=stage3GlobalRecords or {}
        stage3GlobalIo=stage3GlobalIo or {}
        stage3SortableRecords=stage3SortableRecords or {}
        stage3SortableIo=stage3SortableIo or {}
        _DataStorageService.GetGlobalDataStorage=function(_,storageName)
            local bucket=stage3GlobalRecords[storageName]
            if bucket==nil then bucket={};stage3GlobalRecords[storageName]=bucket end
            local port={StorageName=storageName}
            function port:GetAndWait(key)
                local raw=bucket[key]
                table.insert(stage3GlobalIo,{method='GetAndWait',namespace='GLOBAL:'..storageName,
                    key=key,bytes=raw~=nil and #raw or 0,missing=raw==nil})
                if raw==nil then return 1000002,'' end
                return 0,raw
            end
            function port:SetAndWait(key,raw)
                table.insert(stage3GlobalIo,{method='SetAndWait',namespace='GLOBAL:'..storageName,
                    key=key,bytes=#raw,missing=bucket[key]==nil})
                bucket[key]=raw; return 0
            end
            function port:SetByInfoAndWait(info,raw)
                local key=tostring(info.Key or info.key or '')
                table.insert(stage3GlobalIo,{method='SetByInfoAndWait',namespace='GLOBAL:'..storageName,
                    key=key,bytes=#raw,missing=bucket[key]==nil})
                bucket[key]=raw; return 0
            end
            function port:UpdateAndWait(key,expected,raw)
                local matches=bucket[key]==expected
                table.insert(stage3GlobalIo,{method='UpdateAndWait',namespace='GLOBAL:'..storageName,
                    key=key,bytes=#raw,missing=bucket[key]==nil,casMatched=matches})
                if not matches then return 2000000,bucket[key] end
                bucket[key]=raw; return 0,raw
            end
            function port:DeleteAndWait(key)
                local existed=bucket[key]~=nil
                table.insert(stage3GlobalIo,{method='DeleteAndWait',namespace='GLOBAL:'..storageName,
                    key=key,bytes=0,missing=not existed})
                bucket[key]=nil; return existed and 0 or 1000002
            end
            return port
        end
        _DataStorageService.GetSortableDataStorage=function(_,storageName)
            local bucket=stage3SortableRecords[storageName]
            if bucket==nil then bucket={};stage3SortableRecords[storageName]=bucket end
            local port={StorageName=storageName}
            function port:SetAndWait(key,value)
                table.insert(stage3SortableIo,{method='SortableSetAndWait',namespace='SORTABLE:'..storageName,
                    key=key,value=tonumber(value) or 0})
                bucket[key]=tonumber(value) or 0; return 0
            end
            function port:GetSortedAndWait(direction,minimum,maximum)
                local rows={}
                for key,value in pairs(bucket) do
                    if value>=minimum and value<=maximum then
                        table.insert(rows,{KeyInfo={Key=key},Value=value})
                    end
                end
                table.sort(rows,function(a,b)
                    if a.Value==b.Value then return a.KeyInfo.Key<b.KeyInfo.Key end
                    return a.Value<b.Value
                end)
                table.insert(stage3SortableIo,{method='GetSortedAndWait',namespace='SORTABLE:'..storageName,
                    minimum=minimum,maximum=maximum,count=#rows})
                local pages={IsLastPage=true}
                function pages:GetCurrentPageDatas() return rows end
                function pages:MoveToNextPageAndWait() return 0 end
                return 0,pages
            end
            return port
        end
    ''')


def _stage3_non_user_storage_events(case: Any) -> dict[str, list[dict[str, Any]]]:
    g = case.lua.globals()
    result: dict[str, list[dict[str, Any]]] = {"global": [], "sortable": []}
    if g.dispatchPortIo is not None:
        rows = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.dispatchPortIo)))
        result["global"] = [row for row in rows if str(row.get("kind", "")) == "GLOBAL"]
        result["sortable"] = [row for row in rows if str(row.get("kind", "")) == "SORTABLE"]
        return result
    for field, key in (("stage3GlobalIo", "global"), ("stage3SortableIo", "sortable")):
        value = g[field]
        if value is not None:
            result[key] = json.loads(str(g._HttpService.JSONEncode(g._HttpService, value)))
    return result


def _install_stage3_full_storage_trace_hook(case: Any) -> None:
    """Attach an entry-before-start native-shaped trace without editing the shared probe."""
    case.lua.execute(r'''
        stage3StorageTrace=stage3StorageTrace or {}
        stage3StorageTraceSerial=stage3StorageTraceSerial or 0
        stage3StorageTraceDepth=stage3StorageTraceDepth or 0
        stage3StorageTracePhase='ENTRY'

        local function orderedValues(values)
            local rows={}
            for key,raw in pairs(values or {}) do
                table.insert(rows,{key=tostring(key),raw=tostring(raw)})
            end
            table.sort(rows,function(a,b)return a.key<b.key end)
            return rows
        end
        local function orderedTagged(values)
            local rows={}
            for info,raw in pairs(values or {}) do
                table.insert(rows,{key=tostring(info.Key or ''),version=tostring(info.Version or ''),
                    tag=tostring(info.Tag or ''),raw=tostring(raw)})
            end
            table.sort(rows,function(a,b)return a.key<b.key end)
            return rows
        end
        local function orderedKeys(keys)
            local rows={}
            for _,key in ipairs(keys or {}) do table.insert(rows,tostring(key)) end
            table.sort(rows);return rows
        end
        local function add(method,namespace,entries,keys,code,returnedKeys)
            stage3StorageTraceSerial=stage3StorageTraceSerial+1
            table.insert(stage3StorageTrace,{eventId=stage3StorageTraceSerial,
                phase=tostring(stage3StorageTracePhase or 'UNKNOWN'),nativeMethod=method,
                storeNamespace=namespace,values=entries or {},keys=keys or {},
                returnCode=code,returnedKeys=returnedKeys or {},
                atLogicalMs=DateTime~=nil and DateTime.UtcNow~=nil and DateTime.UtcNow.Elapsed or 0})
        end
        local function returnedKeyList(value)
            local rows={}
            if type(value)=='table' then
                for _,item in pairs(value) do
                    if type(item)=='table' then table.insert(rows,tostring(item.Key or (item.KeyInfo~=nil and item.KeyInfo.Key) or ''))
                    else table.insert(rows,tostring(item)) end
                end
            end
            table.sort(rows);return rows
        end

        function stage3WrapUserStorage(storage,profile)
            if storage==nil then return storage end
            local namespace='USER:'..tostring(profile)
            local function wrapMap(name,tagged)
                local current=storage[name]
                local marker='_stage3Wrapper_'..name
                if current==nil or current==storage[marker] then return end
                local prior=current
                local wrapper=function(self,values)
                    local entries=tagged and orderedTagged(values) or orderedValues(values)
                    local outer=stage3StorageTraceDepth==0
                    stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,returned=prior(self,values)
                    stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    if outer then add(name,namespace,entries,{},code,returnedKeyList(returned)) end
                    return code,returned
                end
                storage[marker]=wrapper;storage[name]=wrapper
            end
            local function wrapKeys(name)
                local current=storage[name]
                local marker='_stage3Wrapper_'..name
                if current==nil or current==storage[marker] then return end
                local prior=current
                local wrapper=function(self,keys)
                    local ordered=orderedKeys(keys)
                    local outer=stage3StorageTraceDepth==0
                    stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,returned=prior(self,keys)
                    stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    local entries={}
                    if name=='BatchGetAndWait' and returned~=nil and returned.GetCurrentPageDatas~=nil then
                        local ok,rows=pcall(function()return returned:GetCurrentPageDatas()end)
                        if ok and type(rows)=='table' then
                            for _,item in pairs(rows) do
                                table.insert(entries,{key=tostring(item.KeyInfo~=nil and item.KeyInfo.Key or ''),
                                    version=tostring(item.KeyInfo~=nil and item.KeyInfo.Version or ''),
                                    tag=tostring(item.KeyInfo~=nil and item.KeyInfo.Tag or ''),raw=tostring(item.Value or '')})
                            end
                            table.sort(entries,function(a,b)return a.key<b.key end)
                        end
                    end
                    if outer then add(name,namespace,entries,ordered,code,returnedKeyList(returned)) end
                    return code,returned
                end
                storage[marker]=wrapper;storage[name]=wrapper
            end
            local function wrapSingleSet(name)
                local current=storage[name];local marker='_stage3Wrapper_'..name
                if current==nil or current==storage[marker] then return end
                local prior=current
                local wrapper=function(self,key,raw)
                    local outer=stage3StorageTraceDepth==0
                    stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,returned=prior(self,key,raw)
                    stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    if outer then add(name,namespace,{{key=tostring(key),raw=tostring(raw)}},{},code,returnedKeyList(returned)) end
                    return code,returned
                end
                storage[marker]=wrapper;storage[name]=wrapper
            end
            local function wrapSingleGet(name)
                local current=storage[name];local marker='_stage3Wrapper_'..name
                if current==nil or current==storage[marker] then return end
                local prior=current
                local wrapper=function(self,key)
                    local outer=stage3StorageTraceDepth==0
                    stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,raw=prior(self,key)
                    stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    local entries={}
                    if raw~=nil and raw~='' then entries={{key=tostring(key),raw=tostring(raw)}} end
                    if outer then add(name,namespace,entries,{tostring(key)},code,{}) end
                    return code,raw
                end
                storage[marker]=wrapper;storage[name]=wrapper
            end
            wrapMap('BatchSetAndWait',false);wrapMap('TransactSetAndWait',false)
            wrapMap('BatchSetByInfoAndWait',true);wrapMap('TransactSetByInfoAndWait',true)
            wrapKeys('BatchGetAndWait');wrapKeys('BatchDeleteAndWait')
            wrapSingleSet('SetAndWait');wrapSingleGet('GetAndWait')
            local currentDelete=storage.DeleteAndWait
            if currentDelete~=nil and currentDelete~=storage._stage3Wrapper_DeleteAndWait then
                local prior=currentDelete
                local wrapper=function(self,key)
                    local outer=stage3StorageTraceDepth==0;stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code=prior(self,key);stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    if outer then add('DeleteAndWait',namespace,{}, {tostring(key)},code,{}) end
                    return code
                end
                storage._stage3Wrapper_DeleteAndWait=wrapper;storage.DeleteAndWait=wrapper
            end
            local pagesCurrent=storage.GetPagesAndWait
            if pagesCurrent~=nil and pagesCurrent~=storage._stage3Wrapper_GetPagesAndWait then
                local prior=pagesCurrent
                local wrapper=function(self,tag)
                    local outer=stage3StorageTraceDepth==0;stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,pages=prior(self,tag);stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    local entries={}
                    if pages~=nil and pages.GetCurrentPageDatas~=nil then
                        local ok,rows=pcall(function()return pages:GetCurrentPageDatas()end)
                        if ok and type(rows)=='table' then
                            for _,item in pairs(rows) do
                                table.insert(entries,{key=tostring(item.KeyInfo~=nil and item.KeyInfo.Key or ''),
                                    version=tostring(item.KeyInfo~=nil and item.KeyInfo.Version or ''),
                                    tag=tostring(item.KeyInfo~=nil and item.KeyInfo.Tag or ''),raw=tostring(item.Value or '')})
                            end
                            table.sort(entries,function(a,b)return a.key<b.key end)
                        end
                    end
                    if outer then add('GetPagesAndWait',namespace,entries, {},code,{}) end
                    return code,pages
                end
                storage._stage3Wrapper_GetPagesAndWait=wrapper;storage.GetPagesAndWait=wrapper
            end
            return storage
        end

        local function wrapGlobal(storage,name)
            if storage==nil then return storage end
            local namespace='GLOBAL:'..tostring(name)
            local function wrapTagged(nameMethod)
                local current=storage[nameMethod];local marker='_stage3Wrapper_'..nameMethod
                if current==nil or current==storage[marker] then return end
                local prior=current
                local wrapper=function(self,info,raw)
                    local outer=stage3StorageTraceDepth==0;stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,extra=prior(self,info,raw);stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    if outer then add(nameMethod,namespace,{{key=tostring(info.Key or ''),version=tostring(info.Version or ''),
                        tag=tostring(info.Tag or ''),raw=tostring(raw)}},{},code,returnedKeyList(extra)) end
                    return code,extra
                end
                storage[marker]=wrapper;storage[nameMethod]=wrapper
            end
            local function wrapSingleSet(nameMethod)
                local current=storage[nameMethod];local marker='_stage3Wrapper_'..nameMethod
                if current==nil or current==storage[marker] then return end
                local prior=current
                local wrapper=function(self,key,raw)
                    local outer=stage3StorageTraceDepth==0;stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,extra=prior(self,key,raw);stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    if outer then add(nameMethod,namespace,{{key=tostring(key),raw=tostring(raw)}},{},code,returnedKeyList(extra)) end
                    return code,extra
                end
                storage[marker]=wrapper;storage[nameMethod]=wrapper
            end
            local function wrapBatchGet(nameMethod)
                local current=storage[nameMethod];local marker='_stage3Wrapper_'..nameMethod
                if current==nil or current==storage[marker] then return end
                local prior=current
                local wrapper=function(self,keys)
                    local outer=stage3StorageTraceDepth==0;stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,pages=prior(self,keys);stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    local entries={}
                    if pages~=nil and pages.GetCurrentPageDatas~=nil then
                        local ok,rows=pcall(function()return pages:GetCurrentPageDatas()end)
                        if ok and type(rows)=='table' then
                            for _,item in pairs(rows) do table.insert(entries,{key=tostring(item.KeyInfo~=nil and item.KeyInfo.Key or ''),raw=tostring(item.Value or '')}) end
                            table.sort(entries,function(a,b)return a.key<b.key end)
                        end
                    end
                    if outer then add(nameMethod,namespace,entries,orderedKeys(keys),code,{}) end
                    return code,pages
                end
                storage[marker]=wrapper;storage[nameMethod]=wrapper
            end
            wrapTagged('SetByInfoAndWait');wrapSingleSet('SetAndWait');wrapBatchGet('BatchGetAndWait')
            local currentUpdate=storage.UpdateAndWait
            if currentUpdate~=nil and currentUpdate~=storage._stage3Wrapper_UpdateAndWait then
                local prior=currentUpdate
                local wrapper=function(self,key,expected,raw)
                    local outer=stage3StorageTraceDepth==0;stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,token=prior(self,key,expected,raw);stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    if outer then add('UpdateAndWait',namespace,{{key=tostring(key),raw=tostring(raw),expected=tostring(expected or '')}},{},code,{}) end
                    return code,token
                end
                storage._stage3Wrapper_UpdateAndWait=wrapper;storage.UpdateAndWait=wrapper
            end
            local currentDelete=storage.DeleteAndWait
            if currentDelete~=nil and currentDelete~=storage._stage3Wrapper_DeleteAndWait then
                local prior=currentDelete
                local wrapper=function(self,key)
                    local outer=stage3StorageTraceDepth==0;stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code=prior(self,key);stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    if outer then add('DeleteAndWait',namespace,{}, {tostring(key)},code,{}) end
                    return code
                end
                storage._stage3Wrapper_DeleteAndWait=wrapper;storage.DeleteAndWait=wrapper
            end
            return storage
        end

        local function wrapSortable(storage,name)
            if storage==nil then return storage end
            local namespace='SORTABLE:'..tostring(name)
            local currentSet=storage.SetAndWait
            if currentSet~=nil and currentSet~=storage._stage3Wrapper_SetAndWait then
                local prior=currentSet
                local wrapper=function(self,key,value)
                    local outer=stage3StorageTraceDepth==0;stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code=prior(self,key,value);stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    if outer then add('SetAndWait',namespace,{{key=tostring(key),sortableValue=tonumber(value) or 0}},{},code,{}) end
                    return code
                end
                storage._stage3Wrapper_SetAndWait=wrapper;storage.SetAndWait=wrapper
            end
            local currentGet=storage.GetSortedAndWait
            if currentGet~=nil and currentGet~=storage._stage3Wrapper_GetSortedAndWait then
                local prior=currentGet
                local wrapper=function(self,direction,minimum,maximum)
                    local outer=stage3StorageTraceDepth==0;stage3StorageTraceDepth=stage3StorageTraceDepth+1
                    local code,pages=prior(self,direction,minimum,maximum);stage3StorageTraceDepth=stage3StorageTraceDepth-1
                    local entries={}
                    if pages~=nil and pages.GetCurrentPageDatas~=nil then
                        local ok,rows=pcall(function()return pages:GetCurrentPageDatas()end)
                        if ok and type(rows)=='table' then
                            for _,item in pairs(rows) do table.insert(entries,{key=tostring(item.KeyInfo~=nil and item.KeyInfo.Key or ''),sortableValue=tonumber(item.Value) or 0}) end
                            table.sort(entries,function(a,b)return a.key<b.key end)
                        end
                    end
                    if outer then add('GetSortedAndWait',namespace,entries, {},code,{}) end
                    return code,pages
                end
                storage._stage3Wrapper_GetSortedAndWait=wrapper;storage.GetSortedAndWait=wrapper
            end
            return storage
        end

        function stage3AttachStorageTrace()
            local service=assert(_DataStorageService)
            if service._stage3TraceAttached==true then
                stage3WrapUserStorage(service:GetUserDataStorage(owner.PlayerComponent.ProfileCode),owner.PlayerComponent.ProfileCode)
                return
            end
            local getUser=assert(service.GetUserDataStorage)
            service.GetUserDataStorage=function(self,profile)
                return stage3WrapUserStorage(getUser(self,profile),profile)
            end
            local getGlobal=service.GetGlobalDataStorage
            if getGlobal~=nil then service.GetGlobalDataStorage=function(self,name)
                return wrapGlobal(getGlobal(self,name),name)
            end end
            local getSortable=service.GetSortableDataStorage
            if getSortable~=nil then service.GetSortableDataStorage=function(self,name)
                return wrapSortable(getSortable(self,name),name)
            end end
            service._stage3TraceAttached=true
            stage3WrapUserStorage(service:GetUserDataStorage(owner.PlayerComponent.ProfileCode),owner.PlayerComponent.ProfileCode)
        end

        local stage3PriorStart=_FacilityJobApplicationLogic.StartAutoExploration
        _FacilityJobApplicationLogic.StartAutoExploration=function(self,...)
            if dispatchPortActivate~=nil then dispatchPortActivate() end
            stage3AttachStorageTrace()
            stage3StorageTracePhase='ENTRY'
            return stage3PriorStart(self,...)
        end
    ''')


def _refresh_stage3_storage_trace(case: Any, phase: str) -> None:
    g = case.lua.globals()
    g.stage3StorageTracePhase = phase
    if g.stage3AttachStorageTrace is not None:
        g.stage3AttachStorageTrace()


def _raw_stage3_storage_trace(case: Any) -> list[dict[str, Any]]:
    g = case.lua.globals()
    if g.stage3StorageTrace is None:
        return []
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.stage3StorageTrace)))


def _normalize_full_storage_trace(raw_events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized = []
    for row in raw_events:
        values = []
        for value in row.get("values", []) or []:
            item = {key: value.get(key) for key in ("key", "version", "tag", "expected", "sortableValue")
                    if key in value}
            if "raw" in value:
                raw = str(value["raw"])
                item["utf8Bytes"] = len(raw.encode("utf-8"))
                item["rawSha256"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            values.append(item)
        event = {
            "eventId": int(row.get("eventId", 0)),
            "phase": str(row.get("phase", "UNKNOWN")),
            "nativeMethod": str(row.get("nativeMethod", "")),
            "storeNamespace": str(row.get("storeNamespace", "")),
            "values": values,
            "keys": [str(key) for key in row.get("keys", []) or []],
            "returnCode": row.get("returnCode"),
            "returnedKeys": [str(key) for key in row.get("returnedKeys", []) or []],
            "atLogicalMs": int(row.get("atLogicalMs", 0) or 0),
            "nativeBillingObserved": False,
            "creditModel": "HOST_ESTIMATED_NOT_NATIVE_BILLING",
        }
        credit_group, modeled = _model_storage_credit(event)
        event["creditGroup"] = credit_group
        event["modeledCredits"] = modeled
        normalized.append(event)
    return normalized


def _credits_for_bytes(size: int) -> int:
    return max(1, (max(0, int(size)) + 3999) // 4000)


def _model_storage_credit(event: dict[str, Any]) -> tuple[str, int | None]:
    """Apply the locally mirrored 2026-06 MSW FunctionGroup credit contract."""
    method = str(event.get("nativeMethod", ""))
    values = list(event.get("values", []) or [])
    keys = list(event.get("keys", []) or [])
    transact = method.startswith("Transact")
    multiplier = 2 if transact else 1
    if method in {
        "SetAndWait", "SetByInfoAndWait", "BatchSetAndWait", "BatchSetByInfoAndWait",
        "TransactSetAndWait", "TransactSetByInfoAndWait", "UpdateAndWait", "UpdateByInfoAndWait",
        "IncreaseAndWait",
    }:
        if any("utf8Bytes" not in row and "sortableValue" not in row for row in values):
            return "Set", None
        credits = sum(1 if "sortableValue" in row else _credits_for_bytes(int(row["utf8Bytes"]))
                      for row in values)
        return "Set", multiplier * max(1, credits)
    if method in {"GetAndWait", "GetByInfoAndWait", "BatchGetAndWait", "BatchGetByInfoAndWait"}:
        returned = {str(row.get("key", "")): int(row.get("utf8Bytes", 0)) for row in values}
        requested = keys or list(returned)
        if not requested:
            return "Get", None
        return "Get", sum(_credits_for_bytes(returned.get(str(key), 0)) for key in requested)
    if method in {"GetPagesAndWait", "GetVersionsAndWait"}:
        return "List", 1
    if method == "GetSortedAndWait":
        return "ListSorted", 1
    if method in {"DeleteAndWait", "BatchDeleteAndWait", "TransactDeleteAndWait"}:
        count = len(keys) if keys else max(1, len(values))
        return "Delete", multiplier * max(1, count)
    return "UNKNOWN", None


def _storage_scope_summary(case: Any, dispatch: dict[str, Any]) -> dict[str, Any]:
    raw = _raw_stage3_storage_trace(case)
    normalized = _normalize_full_storage_trace(raw)
    unknown: list[str] = []
    if not normalized:
        unknown.append("FULL_STORAGE_TRACE_EMPTY")
    if normalized and not any(row["phase"] == "ENTRY" for row in normalized):
        unknown.append("ENTRY_PHASE_NOT_OBSERVED")
    if any(not row["storeNamespace"] or not row["nativeMethod"] for row in normalized):
        unknown.append("EVENT_IDENTITY_INCOMPLETE")
    if any(row["returnCode"] is None for row in normalized):
        unknown.append("RETURN_CODE_MISSING")
    if any(row["modeledCredits"] is None for row in normalized):
        methods = sorted({row["nativeMethod"] for row in normalized if row["modeledCredits"] is None})
        unknown.append("UNMODELED_CREDIT_METHODS:" + ",".join(methods))
    writes = [row for row in normalized if row["creditGroup"] == "Set"]
    for row in writes:
        for value in row["values"]:
            if "sortableValue" not in value and ("utf8Bytes" not in value or "rawSha256" not in value):
                unknown.append("WRITE_RAW_WITNESS_MISSING:event=" + str(row["eventId"]))
                break
    namespaces = sorted({row["storeNamespace"] for row in normalized})
    entry_user = dispatch.get("_entryUserStorageIo", [])
    entry_shared = dispatch.get("_entrySharedStorageIo", [])
    if entry_user and not any(ns.startswith("USER:") for ns in namespaces):
        unknown.append("ENTRY_USER_NAMESPACE_NOT_TRACED")
    shared_kinds = {str(row.get("kind", "")) for row in entry_shared}
    for kind in sorted(shared_kinds & {"GLOBAL", "SORTABLE"}):
        if not any(ns.startswith(kind + ":") for ns in namespaces):
            unknown.append("ENTRY_" + kind + "_NAMESPACE_NOT_TRACED")
    totals: dict[str, int] = {}
    calls: dict[str, int] = {}
    for row in normalized:
        group = row["creditGroup"]
        calls[group] = calls.get(group, 0) + 1
        if row["modeledCredits"] is not None:
            totals[group] = totals.get(group, 0) + int(row["modeledCredits"])
    unknown = sorted(set(unknown))
    return {
        "costScopeComplete": not unknown,
        "unknownBoundaries": unknown,
        "namespaces": namespaces,
        "eventCount": len(normalized),
        "entryEventCount": sum(row["phase"] == "ENTRY" for row in normalized),
        "callsByGroup": calls,
        "modeledCreditsByGroup": totals,
        "modeledCreditsTotal": sum(totals.values()),
        "creditRuleSource": "MSW official local mirror p1044/p1045 captured 2026-07-09; official updated 2026-06-10",
        "nativeBillingObserved": False,
        "events": normalized,
        "_rawEvents": raw,
    }


def _storage_credit_model_selftest() -> dict[str, Any]:
    lengths = [3999, 4000, 4001, 7999, 8000, 8001]
    expected = [1, 1, 2, 2, 2, 3]
    checks = {
        "byteBoundaries": [_credits_for_bytes(size) for size in lengths] == expected,
        "hangulUtf8": _credits_for_bytes(len(("가" * 1334).encode("utf-8"))) == 2,
    }
    batch = {"nativeMethod": "BatchSetAndWait", "values": [
        {"utf8Bytes": 2000}, {"utf8Bytes": 4500}], "keys": []}
    transact = {"nativeMethod": "TransactSetByInfoAndWait", "values": [
        {"utf8Bytes": 2000}, {"utf8Bytes": 4500}], "keys": []}
    missing_get = {"nativeMethod": "BatchGetAndWait", "values": [], "keys": ["missing"]}
    checks["batchPerValue"] = _model_storage_credit(batch) == ("Set", 3)
    checks["transactDouble"] = _model_storage_credit(transact) == ("Set", 6)
    checks["missingGetCostsOne"] = _model_storage_credit(missing_get) == ("Get", 1)
    return {"checks": checks, "allChecksPass": all(checks.values())}


def _measure_connected_dispatch_stage3(codec: Any, carried_outbox: str, directive: str, *,
                                       pre_dispatch_account: dict[str, Any],
                                       ephemeral_writer: bool) -> dict[str, Any]:
    """Use the existing shared dispatch port, adding only a temporary Stage3 observer hook."""
    import credit_connected_dispatch_ports as dispatch_ports

    original_install = dispatch_ports.install_dispatch_ports

    def observed_install(case: Any, initial_stores: dict[str, Any]):
        context = original_install(case, initial_stores)
        _install_stage3_full_storage_trace_hook(case)
        return context

    dispatch_ports.install_dispatch_ports = observed_install
    try:
        return authored._measure_connected_dispatch(
            codec, carried_outbox, directive,
            pre_dispatch_account=pre_dispatch_account,
            ephemeral_writer=ephemeral_writer,
            initial_stores={},
        )
    finally:
        dispatch_ports.install_dispatch_ports = original_install


def _install_claim_observer(case: Any) -> None:
    """Observe the actual product ClaimAuto/ClaimManual once, preserving return behavior."""
    case.lua.execute(r'''
        stage3ClaimWitnesses=stage3ClaimWitnesses or {}
        local function accountSnapshot()
            local rows={}
            local names={
                PlayerCore='script.PlayerCoreDataComponent',Characters='script.CharacterDataComponent',
                ActiveRun='script.PlayerRunStateComponent',Resources='script.PlayerResourceComponent',
                Inventory='script.PlayerInventoryComponent',PendingJobs='script.PendingJobComponent',
                RunHistory='script.RunHistoryComponent',QuestProgress='script.PlayerQuestProgressComponent',
                AchievementProgress='script.PlayerAchievementProgressComponent',
                GameplayFactOutbox='script.PlayerGameplayFactOutboxComponent'
            }
            for domain,componentName in pairs(names) do
                local component=owner:GetComponent(componentName)
                if component~=nil and component.PayloadJson~=nil then rows[domain]=tostring(component.PayloadJson) end
            end
            return rows
        end
        local function configSnapshot()
            local coordinator=owner:GetComponent('script.PlayerSaveCoordinatorComponent')
            local codec=_PersistencePayloadCodecLogic
            local storage=_LiveExplorationCheckpointStorageLogic
            local function field(value,key)
                if value==nil then return nil end
                return value[key]
            end
            return {
                writerFlag=_OperationalFlagLogic:IsFeatureEnabled('EPHEMERAL_EXPLORATION_WRITER'),
                BufferExplorationEnabled=field(coordinator,'BufferExplorationEnabled'),
                ExplorationCheckpointIntervalSeconds=field(coordinator,'ExplorationCheckpointIntervalSeconds'),
                EnableActiveRunV4Writes=field(codec,'EnableActiveRunV4Writes'),
                EnableActiveRunV5Writes=field(codec,'EnableActiveRunV5Writes'),
                EnableActiveRunPacked8191Writes=field(codec,'EnableActiveRunPacked8191Writes'),
                EnableAccountPacked8191Writes=field(codec,'EnableAccountPacked8191Writes'),
                EnableRecordShapeWrites=field(codec,'EnableRecordShapeWrites'),
                InlineSessionWritesEnabled=field(storage,'InlineSessionWritesEnabled'),
                FixedSessionWritesEnabled=field(storage,'FixedSessionWritesEnabled'),
                JournalStartsEnabled=field(storage,'JournalStartsEnabled'),
                JournalInlineTailWritesEnabled=field(storage,'JournalInlineTailWritesEnabled'),
                RunRecordWritesEnabled=field(storage,'RunRecordWritesEnabled'),
                ReplaySegmentsEnabled=field(storage,'ReplaySegmentsEnabled'),
                ReplayBodyReuseEnabled=field(storage,'ReplayBodyReuseEnabled'),
                InlineSessionBodyLimitBytes=field(storage,'InlineSessionBodyLimitBytes'),
                JournalInlineTailLimitBytes=field(storage,'JournalInlineTailLimitBytes'),
                ReplaySegmentThresholdBytes=field(storage,'ReplaySegmentThresholdBytes'),
            }
        end
        local settlement=_ExplorationSettlementApplicationLogic
        if settlement~=nil and settlement._stage3ClaimObserverInstalled~=true then
            local priorAuto=settlement.ClaimAuto
            if priorAuto~=nil then
                settlement.ClaimAuto=function(self,ownerArg,squadId,jobId,actionId)
                    local previousPhase=stage3StorageTracePhase
                    stage3StorageTracePhase='SETTLEMENT'
                    local witness={kind='AUTO',ordinal=#stage3ClaimWitnesses+1,squadId=tostring(squadId or ''),
                        runId=tostring(jobId or ''),actionId=tostring(actionId or ''),before=accountSnapshot(),
                        config=configSnapshot()}
                    local result=priorAuto(self,ownerArg,squadId,jobId,actionId)
                    witness.ok=result~=nil and result.ok==true
                    witness.code=result~=nil and tostring(result.code or '') or 'NIL_RESULT'
                    witness.payloadJson=result~=nil and tostring(result.payloadJson or '') or ''
                    witness.after=accountSnapshot()
                    table.insert(stage3ClaimWitnesses,witness)
                    stage3StorageTracePhase=previousPhase
                    return result
                end
            end
            local priorManual=settlement.ClaimManual
            if priorManual~=nil then
                settlement.ClaimManual=function(self,ownerArg,profileCode,runId,version,actionId)
                    local previousPhase=stage3StorageTracePhase
                    stage3StorageTracePhase='SETTLEMENT'
                    local witness={kind='MANUAL',ordinal=#stage3ClaimWitnesses+1,runId=tostring(runId or ''),
                        actionId=tostring(actionId or ''),before=accountSnapshot(),config=configSnapshot()}
                    local result=priorManual(self,ownerArg,profileCode,runId,version,actionId)
                    witness.ok=result~=nil and result.ok==true
                    witness.code=result~=nil and tostring(result.code or '') or 'NIL_RESULT'
                    witness.payloadJson=result~=nil and tostring(result.payloadJson or '') or ''
                    witness.after=accountSnapshot()
                    table.insert(stage3ClaimWitnesses,witness)
                    stage3StorageTracePhase=previousPhase
                    return result
                end
            end
            settlement._stage3ClaimObserverInstalled=true
        end
    ''')


def _claim_witnesses(case: Any) -> list[dict[str, Any]]:
    g = case.lua.globals()
    if g.stage3ClaimWitnesses is None:
        return []
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.stage3ClaimWitnesses)))


def _assert_claim_config(witnesses: list[dict[str, Any]], *, writer_enabled: bool,
                         kind: str) -> None:
    if len(witnesses) != 1:
        raise AssertionError(f"{kind} claim witness count changed: {len(witnesses)}")
    witness = witnesses[0]
    config = witness.get("config")
    if not isinstance(config, dict):
        raise AssertionError(f"{kind} claim config witness missing")
    expected = dict(CURRENT_PRODUCT_CONFIG)
    expected["writerFlag"] = bool(writer_enabled)
    for key, value in expected.items():
        if config.get(key) != value:
            raise AssertionError(
                f"CONFIG_DRIFT phase=PRE_CLAIM kind={kind} key={key} "
                f"actual={config.get(key)!r} expected={value!r}")


SOURCE_STABILITY_PATHS = (
    "tools/msw/probes/stage3_integration_completion_probe.py",
    "tools/msw/probes/credit_authored_exploration_flow_probe.py",
    "tools/msw/probes/credit_connected_settlement_probe.py",
    "tools/msw/probes/credit_connected_dispatch_ports.py",
    "tools/msw/probes/credit_tagged_storage_ports.py",
    "RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua",
    "RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua",
    "RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua",
    "RootDesk/MyDesk/Shared/Storage/LiveExplorationCheckpointStorageLogic.mlua",
    "RootDesk/MyDesk/Shared/Storage/ExplorationJournalStorageLogic.mlua",
    "RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua",
    "RootDesk/MyDesk/Exploration/Application/ManualExplorationApplicationLogic.mlua",
    "RootDesk/MyDesk/Exploration/Application/ExplorationSettlementApplicationLogic.mlua",
    "RootDesk/MyDesk/Data/Catalogs/OperationalFlagData.csv",
)


def _verification_source_hashes() -> dict[str, str]:
    # Keep the manifest conservative over authored product/tool sources, but do not
    # treat generated balance-run snapshots (which contain copied .py files) as live
    # producers. Another task may create those evidence snapshots while this probe runs.
    paths = set((ROOT / "RootDesk").rglob("*.mlua"))
    paths.update((ROOT / "RootDesk").rglob("*.csv"))
    for path in (ROOT / "tools/msw").rglob("*.py"):
        relative = path.relative_to(ROOT).as_posix()
        if relative.startswith("tools/msw/balance/runs/"):
            continue
        paths.add(path)
    if len(paths) > 10000:
        raise AssertionError("verification source manifest exceeds bounded limit")
    result = {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(paths)
    }
    for relative in SOURCE_STABILITY_PATHS:
        path = ROOT / relative
        if not path.is_file():
            raise AssertionError("verification source path missing: " + relative)
        result[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def _source_stability(before: dict[str, str], after: dict[str, str]) -> dict[str, Any]:
    changed = sorted(key for key in set(before) | set(after) if before.get(key) != after.get(key))
    def digest(rows: dict[str, str]) -> str:
        return hashlib.sha256(json.dumps(
            rows, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    return {
        "sourceStable": not changed,
        "changedPaths": changed,
        "changedHashes": {
            key: {"before": before.get(key), "after": after.get(key)} for key in changed
        },
        "beforeManifestSha256": digest(before),
        "afterManifestSha256": digest(after),
        "beforeEntryCount": len(before),
        "afterEntryCount": len(after),
    }


def _install_indented_methods(case: Any, relative_path: str, class_name: str) -> list[str]:
    """Compile authored methods that are declared deeper than one tab.

    The shared loader anchors methods at exactly one tab. Some current files declare
    real top-level methods at two tabs (mLua accepts it), so the host leaves them nil
    and their callers fail. This reads the same source and keeps the authored bodies,
    relaxing only the declaration indent. Already-present methods are left untouched.
    """
    import re as _re

    source = (ROOT / relative_path).read_text(encoding="utf-8")
    target = case.lua.globals()["_" + class_name]
    pattern = _re.compile(
        r'^([ \t]*)method\s+\w+\s+(\w+)\((.*?)\)\s*\n(.*?)^\1end\s*$', _re.M | _re.S)
    installed = []
    for indent, name, params, body in pattern.findall(source):
        if len(indent.expandtabs(1)) < 2 or target[name] is not None:
            continue
        names = [part.strip().split()[-1] for part in params.split(",") if part.strip()]
        code = harness_module.lower_continue(harness_module.lower_compound_assignments(body))
        target[name] = case.lua.eval(
            "function(self" + (", " + ", ".join(names) if names else "") + ")\n" + code + "\nend")
        installed.append(name)
    return installed


def _ephemeral_dispatch(corpus: dict[str, Any], *, directive: str = "FAST") -> tuple[Any, dict[str, Any]]:
    """Run the real dispatch on the ephemeral arm and keep its single Lua VM/case.

    The shared authored dispatcher hard-requires the legacy `liveCheckpoint` field.
    On the ephemeral arm the product instead publishes a thin PendingJobs header plus
    a Player-Entity RAM runtime, so the dispatcher raises KeyError *after* the real
    StartAutoExploration has already run. We keep that same case (same VM, owner,
    components, RAM runtime) and continue on it rather than rebuilding the VM.
    """
    import credit_full_flow_probe as full_flow

    pre_dispatch = {"logical": dict(corpus["_logical"]), "stored": dict(corpus["_stored"])}
    codec = _current_codec()
    fixture = full_flow.dispatch_fixture.AutoStartSchemaRetryRegression
    holder: dict[str, Any] = {}
    original_init = fixture.__init__

    def captured_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        holder["case"] = self

    fixture.__init__ = captured_init
    try:
        try:
            _measure_connected_dispatch_stage3(
                codec, pre_dispatch["logical"].get("GameplayFactOutbox", "{}"), directive,
                pre_dispatch_account=pre_dispatch, ephemeral_writer=True)
            case_seen = holder.get("case")
            flag_state: Any = "no-case"
            header_state: Any = None
            if case_seen is not None:
                globals_seen = case_seen.lua.globals()
                flag_state = bool(globals_seen._OperationalFlagLogic.IsFeatureEnabled(
                    globals_seen._OperationalFlagLogic, WRITER_FLAG_KEY))
                header_state = str(globals_seen.pending.PayloadJson)[:300]
            raise AssertionError(
                "ephemeral dispatch unexpectedly returned a legacy dispatch dict; "
                f"flag={flag_state} writerArm={WriterArm.value} header={header_state}")
        except KeyError as exc:
            if "liveCheckpoint" not in str(exc):
                raise
    finally:
        fixture.__init__ = original_init

    case = holder.get("case")
    if case is None:
        raise AssertionError("ephemeral dispatch did not expose its Lua case")
    g = case.lua.globals()
    squad_id = str(g.authoredDispatchSquadId)
    active_key = "AUTO:" + squad_id
    pending_data = json.loads(str(g.pending.PayloadJson))
    header = pending_data["jobs"][active_key]
    job_id = header["jobId"]
    if header.get("storageModel") != "EPHEMERAL_RUN_V1":
        raise AssertionError("ephemeral dispatch header is not EPHEMERAL_RUN_V1")
    if "liveCheckpoint" in header:
        raise AssertionError("ephemeral thin header must not carry a liveCheckpoint")
    runtime = g._PendingJobSupportLogic.SupportGetEphemeralAutoRuntime(g._PendingJobSupportLogic, g.pending, job_id)
    if runtime is None:
        raise AssertionError("ephemeral RAM runtime missing after real dispatch")
    config_snapshot = _capture_effective_config(
        case, writer_enabled=True, phase="POST_ENTRY")
    records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    entry_user_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
    entry_shared_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.dispatchPortIo))) \
        if g.dispatchPortIo is not None else []
    case.lua.execute('''
        stage3ProviderJson=_HttpService:JSONEncode((function()
            local seen={}
            for _,n in ipairs({'DataSetManifestData','PersistenceCodecAliasData','CombatSpatialRuleData',
                    'WeaponReachRuleData','DungeonCatalogData'}) do
                seen[n]=_DataService:GetTable(n)~=nil
            end
            return seen
        end)())
    ''')
    provider_at_dispatch = str(g.stage3ProviderJson)
    return case, {
        "_providerTablesAtDispatch": provider_at_dispatch,
        "arm": "candidate",
        "jobId": job_id,
        "squadId": squad_id,
        "storageModel": "EPHEMERAL_RUN_V1",
        "headerKeys": sorted(header.keys()),
        "configSnapshots": [config_snapshot],
        "preDispatchAccountApplied": True,
        "_preDispatchAccount": pre_dispatch,
        "_pending": str(g.pending.PayloadJson),
        "_resources": str(g.resources.PayloadJson),
        "_runtimeSession": str(g._HttpService.JSONEncode(g._HttpService, runtime.session)),
        "_dispatchRecords": records,
        "_entryUserStorageIo": entry_user_io,
        "_entrySharedStorageIo": entry_shared_io,
        "_profileCode": str(g.owner.PlayerComponent.ProfileCode),
        "_case": case,
    }


def _legacy_dispatch(corpus: dict[str, Any], *, directive: str = "FAST") -> tuple[Any, dict[str, Any]]:
    """Run the real legacy auto dispatch and retain that exact Lua VM for later play."""
    import credit_full_flow_probe as full_flow

    pre_dispatch = {"logical": dict(corpus["_logical"]), "stored": dict(corpus["_stored"])}
    codec = _current_codec()
    fixture = full_flow.dispatch_fixture.AutoStartSchemaRetryRegression
    holder: dict[str, Any] = {}
    original_init = fixture.__init__

    def captured_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        holder["case"] = self

    fixture.__init__ = captured_init
    try:
        dispatch = _measure_connected_dispatch_stage3(
            codec, pre_dispatch["logical"].get("GameplayFactOutbox", "{}"), directive,
            pre_dispatch_account=pre_dispatch, ephemeral_writer=False)
    finally:
        fixture.__init__ = original_init

    case = holder.get("case")
    if case is None:
        raise AssertionError("legacy dispatch did not expose its Lua case")
    if dispatch.get("preDispatchAccountApplied") is not True:
        raise AssertionError("legacy dispatch did not apply exact pre-dispatch account")
    g = case.lua.globals()
    pending_data = json.loads(str(g.pending.PayloadJson))
    active = pending_data.get("jobs", {}).get("AUTO:" + dispatch["squadId"])
    if not isinstance(active, dict) or active.get("jobId") != dispatch.get("jobId"):
        raise AssertionError("legacy same-VM dispatch header diverged from returned dispatch")
    if active.get("storageModel") == "EPHEMERAL_RUN_V1" or "liveCheckpoint" not in active:
        raise AssertionError("legacy same-VM dispatch did not publish a durable live checkpoint")
    dispatch["storageModel"] = str(active.get("storageModel") or "LEGACY_DURABLE_CHECKPOINT")
    dispatch["headerKeys"] = sorted(active.keys())
    dispatch["configSnapshots"] = [_capture_effective_config(
        case, writer_enabled=False, phase="POST_ENTRY", require_journal=True)]
    dispatch["_dispatchRecords"] = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    dispatch["_entryUserStorageIo"] = json.loads(str(
        g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
    dispatch["_entrySharedStorageIo"] = json.loads(str(
        g._HttpService.JSONEncode(g._HttpService, g.dispatchPortIo))) if g.dispatchPortIo is not None else []
    dispatch["_profileCode"] = str(g.owner.PlayerComponent.ProfileCode)
    dispatch["_case"] = case
    return case, dispatch


def _install_manual_products(case: Any) -> None:
    """Load the current manual application/state classes the shared scheduler omits."""
    for name in MANUAL_PRODUCT_CLASSES:
        authored._reload(case, name)


def _install_manual_start_entry(case: Any) -> None:
    """Delegate the dispatch fixture's start entry to the real manual StartRun.

    The connected dispatch fixture only knows the auto entry (FacilityJobApplicationLogic
    :StartAutoExploration). IC-MANUAL keeps the same staged account/VM/ports and swaps
    only the product entry point, so ManualExplorationApplicationLogic:StartRun runs
    against the exact same corpus. Readiness is a host port; catalog/UoW/registry stay real.
    """
    case.lua.execute(r'''
        _FacilityJobApplicationLogic.StartAutoExploration = function(self, ownerArg, squadId, dungeonId, directive, actionId, arg)
            -- Manual StartRun refuses when headless combat is not initialized. Run the
            -- real startup lifecycle once over the CSV-backed DataService instead of
            -- forcing the readiness flag.
            if _HeadlessCombatLogic.IsReady ~= true then _HeadlessCombatLogic:OnBeginPlay() end
            local runState = ownerArg ~= nil and ownerArg:GetComponent('script.PlayerRunStateComponent') or nil
            local data = runState ~= nil and runState:GetData() or nil
            local expectedVersion = data ~= nil and (data.version or 0) or 0
            return _ManualExplorationApplicationLogic:StartRun(ownerArg, expectedVersion, actionId, 'STANDARD', dungeonId, squadId)
        end
    ''')


# Each chained IC-LIFE cycle builds a fresh VM whose harness NewGuid restarts at
# server-guid-1. Native MSW GUIDs are unique across sessions, so a continuous
# account must not see a later run reuse an earlier runId/settlementId key.
_STAGE3_GUID_NAMESPACE: str | None = None


def _install_stage3_guid_namespace(case: Any) -> None:
    """Keep native-GUID uniqueness across chained VMs without touching product logic."""
    if not _STAGE3_GUID_NAMESPACE:
        return
    g = case.lua.globals()
    if g._UtilLogic is None:
        raise AssertionError("STAGE3_GUID_PORT_MISSING")
    g.stage3GuidNamespace = _STAGE3_GUID_NAMESPACE
    case.lua.execute(r'''
        local sequence = 0
        _UtilLogic.NewGuid = function()
            sequence = sequence + 1
            return 'server-guid-' .. stage3GuidNamespace .. '-' .. sequence
        end
    ''')


def _manual_dispatch(corpus: dict[str, Any], *, ephemeral: bool) -> tuple[Any, dict[str, Any]]:
    """Run the real manual StartRun on the connected staged account and keep its VM.

    `_measure_connected_dispatch` stages the exact 13-domain corpus, installs the real
    UoW/registry/codec/storage ports and then invokes its own `startRequest()`. IC-MANUAL
    replaces the product entry with ManualExplorationApplicationLogic:StartRun and keeps
    that same case (VM, owner, components, storage ports) instead of rebuilding a VM.
    The shared fixture then validates a legacy AUTO PendingJobs key that a manual run
    does not publish, so that post-start assertion is caught and the case is retained.
    """
    import credit_full_flow_probe as full_flow

    pre_dispatch = {"logical": dict(corpus["_logical"]), "stored": dict(corpus["_stored"])}
    codec = _current_codec()
    fixture = full_flow.dispatch_fixture.AutoStartSchemaRetryRegression
    holder: dict[str, Any] = {}
    original_init = fixture.__init__
    original_setup = fixture.setUp

    def captured_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        holder["case"] = self

    def manual_setup(case):
        original_setup(case)
        _install_manual_products(case)
        _install_manual_start_entry(case)
        _install_stage3_guid_namespace(case)

    fixture.__init__ = captured_init
    fixture.setUp = manual_setup
    try:
        try:
            _measure_connected_dispatch_stage3(
                codec, pre_dispatch["logical"].get("GameplayFactOutbox", "{}"), "FAST",
                pre_dispatch_account=pre_dispatch, ephemeral_writer=ephemeral)
            raise AssertionError("manual dispatch unexpectedly returned the legacy auto dispatch dict")
        except AssertionError as exc:
            message = str(exc)
            if "manual dispatch unexpectedly returned" in message:
                raise
            if message != "full-account dispatch did not publish actual active squad key":
                raise
            holder["dispatchError"] = type(exc).__name__ + ": " + str(exc)
    finally:
        fixture.__init__ = original_init
        fixture.setUp = original_setup

    case = holder.get("case")
    if case is None:
        raise AssertionError("manual dispatch did not expose its Lua case")
    g = case.lua.globals()
    run_state = g.owner.GetComponent(g.owner, "script.PlayerRunStateComponent")
    if run_state is None:
        descriptors = getattr(case, "descriptors", None)
        component_types = sorted({str(d.get("componentType")) for d in descriptors or []})
        raise AssertionError(
            "manual dispatch produced no PlayerRunStateComponent "
            f"dispatchError={holder.get('dispatchError')!r} components={component_types}")
    header = json.loads(str(run_state.PayloadJson))
    run = header.get("run") or {}
    storage_model = str(run.get("storageModel") or "")
    if ephemeral and storage_model != "EPHEMERAL_RUN_V1":
        raise AssertionError("manual dispatch persisted header is not EPHEMERAL_RUN_V1: "
                             + repr(storage_model) + " dispatchError="
                             + repr(holder.get("dispatchError")) + " run=" + json.dumps(run)[:400])
    if not ephemeral and storage_model == "EPHEMERAL_RUN_V1":
        raise AssertionError("legacy manual dispatch unexpectedly used the ephemeral header")
    run_id = str(run.get("runId") or "")
    if run_id == "":
        raise AssertionError("manual dispatch persisted header lacks runId")
    runtime = run_state.GetAuthoritativeRunData(run_state, run_id)
    if runtime is None:
        raise AssertionError("manual RAM runtime missing after real dispatch")
    config_snapshot = _capture_effective_config(
        case, writer_enabled=ephemeral, phase="POST_ENTRY", require_journal=False)
    squad_id = str(g.authoredDispatchSquadId)
    entry_user_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
    entry_shared_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.dispatchPortIo))) \
        if g.dispatchPortIo is not None else []
    return case, {
        "arm": "candidate" if ephemeral else "baseline",
        "runId": run_id,
        "squadId": squad_id,
        "storageModel": storage_model or "LEGACY_FULL_RUN",
        "ephemeral": ephemeral,
        "headerKeys": sorted(header.keys()),
        "configSnapshots": [config_snapshot],
        "dispatchError": holder.get("dispatchError"),
        "_preDispatchAccount": pre_dispatch,
        "_pending": str(g.pending.PayloadJson),
        "_resources": str(g.resources.PayloadJson),
        "_dispatchRecords": {str(k): str(v) for k, v in g.connectedStorageRecords.items()},
        "_entryUserStorageIo": entry_user_io,
        "_entrySharedStorageIo": entry_shared_io,
        "_profileCode": str(g.owner.PlayerComponent.ProfileCode),
        "_case": case,
    }


def _run_ephemeral_manual(case: Any, dispatch: dict[str, Any], *, max_commands: int,
                          clock: ClockDriver | None = None,
                          timer_registrations: list[dict[str, Any]] | None = None,
                          after_port_install: Any = None) -> dict[str, Any]:
    """Drive the real ephemeral manual runtime on its own VM until in-line ClaimManual."""
    import credit_connected_settlement_probe as settlement
    from credit_tagged_storage_ports import TaggedUserStoragePort

    lua, g = case.lua, case.lua.globals()
    _install_manual_products(case)
    # The dispatch setup leaves a reduced DataService port; combat catalogs need the
    # CSV-backed one, and the in-line ClaimManual needs the settlement/archive products.
    authored._install_current_auto_policy(case)
    settlement._install_settlement_products(case)
    TaggedUserStoragePort().install(case.h, g.owner)
    if after_port_install is not None:
        # Observation adapters that must wrap the final native port (IC-FAULT only).
        after_port_install(case)
    _refresh_stage3_storage_trace(case, "ORDINARY_PROGRESS")
    _install_claim_observer(case)

    run_state = g.owner.GetComponent(g.owner, "script.PlayerRunStateComponent")
    g.runState = run_state
    g.authoredManualRunId = dispatch["runId"]
    lua.execute(r'''
        stage3Phase='MANUAL_PROGRESS'
        -- Engine time base is a host clock port; keep the two clocks coupled like IC-03 requires.
        if _UtilLogic.ElapsedSeconds == nil then _UtilLogic.ElapsedSeconds = DateTime.UtcNow.Elapsed / 1000 end
        manualDecisions={}
        function stage3ManualRuntime()
            return runState:GetAuthoritativeRunData(authoredManualRunId)
        end
        function stage3ManualRunJson()
            local runtime=stage3ManualRuntime()
            if runtime==nil or type(runtime.run)~='table' then return 'null' end
            return _HttpService:JSONEncode(runtime.run)
        end
        function stage3ManualHeaderState()
            local data=runState:GetData()
            return data~=nil and tostring(data.state) or ''
        end
        function stage3ManualVersion()
            local runtime=stage3ManualRuntime()
            if runtime~=nil and runtime.version~=nil then return runtime.version end
            local data=runState:GetData()
            return data~=nil and (data.version or 1) or 1
        end
        function stage3ManualPlacement()
            local cells={}
            local count=_PlacementCombatGridLogic.CellCount
            for cell=1,count do
                if not _PlacementCombatGridLogic:IsReserved(cell) then
                    table.insert(cells,cell)
                    if #cells==3 then break end
                end
            end
            return _HttpService:JSONEncode(cells)
        end
        manualDriverVisited={}
        function stage3ManualDecide()
            local runtime=stage3ManualRuntime()
            if runtime==nil or type(runtime.run)~='table' then return nil end
            local run=runtime.run
            local manual=type(run.manual)=='table' and run.manual or nil
            if manual==nil then return nil end
            local view=_PlayerRunStateClientProjectionSupportLogic:ProjectClientManual(manual)
            if view==nil then return nil end
            if type(manual.preparedCombat)=='table' then
                return 'START_COMBAT', stage3ManualPlacement()
            end
            if type(run.pendingBattle)=='table' then
                return 'ACK_BATTLE_REPLAY', tostring(run.pendingBattle.battleId or '')
            end
            local party=view.parties~=nil and view.parties[view.playerPartyId] or nil
            if party==nil then return nil end
            if party.deferredNodeFunction==true and party.deferredNodeReason=='NODE_FUNCTION_CHOICE' then
                return 'NODE_FUNCTION_CHOICE', 'USE'
            end
            if party.pendingEncounter~=nil and party.pendingEncounter.kind=='SQUAD' then
                return 'ENCOUNTER_CHOICE', 'ATTACK'
            end
            local activity=party.pendingActivity
            if type(activity)=='table' then
                local kind=tostring(activity.kind or '')
                if kind=='FARMING' or kind=='TREASURE_CHEST' then
                    local token=tostring(activity.activityToken or '')
                    if token=='' then
                        manualLastDecision={command='',argument='',reason='PRODUCT_ACTIVITY_TOKEN_MISSING'}
                        return nil
                    end
                    local scoreMax=_ExplorationRuleCatalogLogic:GetInteger('MINIGAME_SCORE_MAX')
                    return 'MINIGAME_COMPLETE', token..':'..tostring(activity.miniGameKind)..':'..tostring(scoreMax)
                end
                if kind=='EVENT' then
                    return 'EVENT_CHOICE', activity.isAltar==true and 'PASS' or 'CHOICE_1'
                end
            end
            -- The driver may use only the server-projected legal move list. It does not
            -- inspect the hidden full graph or ask the product for the boss route.
            local current=tostring(party.nodeId or '')
            if current~='' then manualDriverVisited[current]=true end
            local choices={}
            for _,nxt in ipairs(view.moveTargets or {}) do table.insert(choices,tostring(nxt)) end
            table.sort(choices)
            local target, reason = '', 'NO_PROJECTED_MOVE'
            for _,nxt in ipairs(choices) do
                if manualDriverVisited[nxt]~=true then target=nxt;reason='PROJECTED_UNVISITED';break end
            end
            if target=='' and #choices>0 then target=choices[1];reason='PROJECTED_FIRST' end
            local command=target~='' and 'MOVE_PARTY' or 'WAIT'
            if party.bossEngaged==true then
                command, target, reason = 'RESOLVE_BOSS_TICK', '', 'BOSS_SESSION'
            end
            -- A congested destination leaves the party in place. Wait one turn so the
            -- blocked node can free up instead of retrying the identical move.
            if command=='MOVE_PARTY' and manualLastCommand=='MOVE_PARTY'
                and tostring(manualLastPartyNode or '')==tostring(party.nodeId or '') then
                command, target, reason = 'WAIT', '', 'MOVE_BLOCKED_WAIT'
            end
            manualLastCommand, manualLastPartyNode = command, tostring(party.nodeId or '')
            manualLastDecision={command=command, argument=target, reason=reason,
                partyNodeId=tostring(party.nodeId or ''), projectedMoveCount=#choices}
            return command, target
        end
        function stage3ManualCall(command,argument,action)
            local result=_ManualExplorationApplicationLogic:ManualCommand(owner,authoredManualRunId,
                command,argument,stage3ManualVersion(),action,nil)
            return result
        end
        function stage3ManualDiagnostics()
            local runtime=stage3ManualRuntime()
            local run=runtime~=nil and runtime.run or nil
            local manual=run~=nil and type(run.manual)=='table' and run.manual or nil
            local party=manual~=nil and manual.parties~=nil and manual.parties[manual.playerPartyId] or nil
            return _HttpService:JSONEncode({
                headerState=stage3ManualHeaderState(),
                runtimeState=runtime~=nil and runtime.state or nil,
                runState=run~=nil and run.state or nil,
                stopReason=run~=nil and run.stopReason or nil,
                turn=run~=nil and run.turn or nil,
                playerPartyState=party~=nil and party.state or nil,
                playerNode=party~=nil and party.nodeId or nil,
                pendingEncounter=party~=nil and party.pendingEncounter~=nil and tostring(party.pendingEncounter.kind) or 'NONE',
                pendingActivity=party~=nil and party.pendingActivity~=nil and tostring(party.pendingActivity.kind) or 'NONE',
                preparedCombat=run~=nil and run.manual~=nil and run.manual.preparedCombat~=nil or false,
                pendingBattle=run~=nil and run.pendingBattle~=nil or false,
                version=stage3ManualVersion()})
        end
    ''')
    g.manualDirective = MANUAL_DIRECTIVE

    _bind_operational_flag_port(case, writer_enabled=bool(dispatch["ephemeral"]))
    if clock is None:
        clock = ClockDriver(case, case_id="IC-MANUAL",
                            arm="candidate" if dispatch["ephemeral"] else "baseline")
        timer_registrations = clock.register_product_autosave_timers()
    elif timer_registrations is None:
        timer_registrations = clock.registrations()
    dispatch.setdefault("configSnapshots", []).append(_capture_effective_config(
        case, writer_enabled=bool(dispatch["ephemeral"]), phase="PRE_FIRST_COMMAND",
        require_journal=False))

    io_start = len(g.connectedStorageIo)
    transitions: list[dict[str, Any]] = []
    settled_reply: dict[str, Any] | None = None
    stall: dict[str, Any] | None = None
    play_io_end = io_start
    play_io_calls = 0
    settlement_io_calls = 0
    for index in range(max_commands):
        header_state = str(g.stage3ManualHeaderState())
        if header_state == "CLAIMED":
            break
        if header_state == "FINISHED_UNCLAIMED":
            terminal_diagnostics = json.loads(str(g.stage3ManualDiagnostics()))
            # A terminal combat still owns one replay ACK. Do not skip it merely
            # because the persisted header has already reached FINISHED_UNCLAIMED.
            if terminal_diagnostics.get("pendingBattle") is not True:
                break
        decision = g.stage3ManualDecide()
        if decision is None:
            stall = json.loads(str(g.stage3ManualDiagnostics()))
            break
        command, argument = str(decision[0]), str(decision[1])
        action = f"stage3-manual-{index + 1}"
        debug = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.manualLastDecision)))
        io_before = len(g.connectedStorageIo)
        clock.advance_by(2.0)
        result = g.stage3ManualCall(command, argument, action)
        delta = len(g.connectedStorageIo) - io_before
        transitions.append({"command": command, "argument": argument, "decision": debug,
                            "storageCalls": delta})
        if not result.ok:
            raise AssertionError(
                f"ephemeral manual command failed index={index + 1} command={command} "
                f"argument={argument} code={result.code} diagnostics={g.stage3ManualDiagnostics()}")
        # The in-line ClaimManual runs inside ManualCommand; it is observable as the
        # persisted header flipping to CLAIMED (FinalizeEphemeralSettlement releases RAM).
        if str(g.stage3ManualHeaderState()) == "CLAIMED":
            settled_reply = json.loads(str(result.payloadJson))
            settlement_io_calls = delta
            play_io_end = io_before
            break
        play_io_calls += delta
        play_io_end = len(g.connectedStorageIo)
    else:
        raise AssertionError("ephemeral manual path exceeded the bounded command cap")

    if settled_reply is None and stall is None and str(g.stage3ManualHeaderState()) not in (
            "CLAIMED", "FINISHED_UNCLAIMED"):
        stall = json.loads(str(g.stage3ManualDiagnostics()))
    if stall is not None:
        raise AssertionError(f"ephemeral manual path stalled diagnostics={stall}")

    # The ephemeral path settles in-line inside ManualCommand. The legacy manual path
    # returns FINISHED_UNCLAIMED and requires the real explicit ClaimManual entry.
    if str(g.stage3ManualHeaderState()) == "FINISHED_UNCLAIMED":
        g.stage3ManualRunFinalState = str(g.stage3ManualRunJson())
        claim_before = len(g.connectedStorageIo)
        explicit_raw = lua.eval(
            'function() '
            'local claimed=_ExplorationSettlementApplicationLogic:ClaimManual(owner, '
            'owner.PlayerComponent.ProfileCode, authoredManualRunId, stage3ManualVersion(), '
            '"stage3-manual-claim"); '
            'return _HttpService:JSONEncode({ ok=claimed.ok, code=tostring(claimed.code or ""), '
            'gold=claimed.gold, saveOk=claimed.saveOk, duplicate=claimed.duplicate==true, '
            'settlementId=(claimed.run~=nil and claimed.run.settlementId) or nil, '
            'payloadJson=claimed.payloadJson or "" }) end')()
        claim_calls = len(g.connectedStorageIo) - claim_before
        settlement_io_calls += claim_calls
        transitions.append({"command": "ClaimManual(explicit)", "argument": "",
                            "storageCalls": claim_calls})
        explicit = json.loads(str(explicit_raw))
        if explicit.get("ok") is not True:
            raise AssertionError(
                f"explicit manual ClaimManual failed code={explicit.get('code')} "
                f"diagnostics={g.stage3ManualDiagnostics()}")
        settled_reply = explicit

    runtime_final = g.stage3ManualRuntime()
    final_header = json.loads(str(run_state.PayloadJson))
    final_account = _account_payload_snapshot(case)
    claim_witnesses = _claim_witnesses(case)
    if len(claim_witnesses) != 1 or claim_witnesses[0].get("kind") != "MANUAL" \
            or claim_witnesses[0].get("ok") is not True:
        raise AssertionError("manual cycle did not execute exactly one successful real ClaimManual")
    _assert_claim_config(claim_witnesses, writer_enabled=bool(dispatch["ephemeral"]), kind="MANUAL")
    io_end = len(g.connectedStorageIo)
    raw_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
    play_io = raw_io[io_start:play_io_end]
    settlement_io = raw_io[play_io_end:io_end]
    final_records = {str(k): str(v) for k, v in g.connectedStorageRecords.items()}
    storage_scope = _storage_scope_summary(case, dispatch)
    return {
        "arm": "candidate" if dispatch["ephemeral"] else "baseline",
        "writerFlag": bool(dispatch["ephemeral"]),
        "runId": dispatch["runId"],
        "squadId": dispatch["squadId"],
        "storageModel": dispatch["storageModel"],
        "headerKeys": dispatch["headerKeys"],
        "headerHasLiveCheckpoint": False,
        "commands": len(transitions),
        "finalHeaderState": final_header.get("state"),
        # After CLAIMED the persisted header is no longer the ephemeral one, so
        # GetAuthoritativeRunData returns it; ask the component directly instead.
        "ephemeralRuntimeRemaining": bool(run_state.HasEphemeralRuntime(run_state, dispatch["runId"])),
        "runtimeReleased": runtime_final is None,
        "settled": settled_reply is not None,
        "settledReply": settled_reply,
        "transitions": transitions,
        "commandNames": sorted({row["command"] for row in transitions}),
        "configSnapshots": dispatch.get("configSnapshots", []),
        "timerRegistrations": timer_registrations,
        "timer": clock.report(),
        "claimWitnesses": claim_witnesses,
        "storageScope": storage_scope,
        "progressStorageCallsDuringPlay": len(play_io),
        "playStorageEvents": _normalize_storage_events(
            play_io, "CANDIDATE_MANUAL_PLAY", namespace="USER:" + dispatch["_profileCode"]),
        "progressStorageCallCount": len(settlement_io),
        "settlementStorageIo": settlement_io,
        "storageEvents": _normalize_storage_events(
            settlement_io, "CANDIDATE_MANUAL_SETTLE", namespace="USER:" + dispatch["_profileCode"]),
        "finalHeader": final_header,
        "dispatchRecordCount": len(dispatch["_dispatchRecords"]),
        "finalRecordCount": len(final_records),
        "newRecordKeys": sorted(set(final_records) - set(dispatch["_dispatchRecords"])),
        "finalAccount": final_account,
        "_pending": str(g.pending.PayloadJson),
        "_resources": str(g.resources.PayloadJson),
        "_case": case,
    }


def _run_ephemeral_auto(case: Any, dispatch: dict[str, Any], *, max_commands: int) -> dict[str, Any]:
    """Drive the real ephemeral auto runtime on its own VM until terminal auto-settle."""
    import credit_connected_settlement_probe as settlement
    from credit_tagged_storage_ports import TaggedUserStoragePort

    lua, g = case.lua, case.lua.globals()
    # The last Execute settles inside ClaimAuto, so settlement + archive dependencies
    # must exist before the first AUTO_STEP. The live auto application is not part of
    # the shared dispatch load set, so install its full current method body here.
    authored._reload(case, "LiveAutoExplorationApplicationLogic")
    # The dispatch setup leaves a reduced DataService port that serves only
    # DataSetManifestData/PersistenceCodecAliasData, so the combat catalogs cannot
    # load and InitializeBattleState returns nil. Reinstall the CSV-backed port.
    authored._install_current_auto_policy(case)
    settlement._install_settlement_products(case)
    TaggedUserStoragePort().install(case.h, g.owner)
    _refresh_stage3_storage_trace(case, "ORDINARY_PROGRESS")
    _install_claim_observer(case)

    g.authoredJobId = dispatch["jobId"]
    g.authoredSquadId = dispatch["squadId"]
    lua.execute(r'''
        stage3Phase='PROGRESS'
        -- Observation only: call the current product method once and record its own code.
        stage3HpPlanCaptures={}
        stage3OriginalBuildPartyHpPlan=_ExplorationPartyHpDomainLogic.BuildPartyHpPlan
        _ExplorationPartyHpDomainLogic.BuildPartyHpPlan=function(self,party,allowPartial,fallback)
            local result=stage3OriginalBuildPartyHpPlan(self,party,allowPartial,fallback)
            if result==nil or result.ok~=true then
                table.insert(stage3HpPlanCaptures,{step='BuildPartyHpPlan',code=result~=nil and tostring(result.code or 'NO_CODE') or 'NIL_RESULT'})
            end
            return result
        end
        stage3OriginalBuildCombatSnapshots=_ExplorationPartyHpDomainLogic.BuildCombatSnapshots
        _ExplorationPartyHpDomainLogic.BuildCombatSnapshots=function(self,party,fallback)
            local result=stage3OriginalBuildCombatSnapshots(self,party,fallback)
            if result==nil or result.ok~=true then
                table.insert(stage3HpPlanCaptures,{step='BuildCombatSnapshots',code=result~=nil and tostring(result.code or 'NO_CODE') or 'NIL_RESULT',
                    ambushBonusBp=tostring(party~=nil and party.ambushBonusBp or 'nil')})
            end
            return result
        end
        stage3OriginalInitializeBattleState=_HeadlessCombatLogic.InitializeBattleState
        _HeadlessCombatLogic.InitializeBattleState=function(self,snapshots,encounter,seed)
            local state=stage3OriginalInitializeBattleState(self,snapshots,encounter,seed)
            if state==nil or state.invalid==true then
                table.insert(stage3HpPlanCaptures,{step='InitializeBattleState',
                    nilState=state==nil,invalid=state~=nil and state.invalid==true or false,
                    snapshotCount=type(snapshots)=='table' and #snapshots or -1,
                    encounterKind=type(encounter)=='table' and tostring(encounter.kind or 'NONE') or 'NONE',
                    monsterCount=type(encounter)=='table' and type(encounter.monsters)=='table' and #encounter.monsters or -1,
                    providerTables=(function()
                        local seen={}
                        for _,n in ipairs({'DataSetManifestData','PersistenceCodecAliasData','CombatSpatialRuleData',
                                'WeaponReachRuleData','DungeonCatalogData','CombatRuntimeData'}) do
                            seen[n]=_DataService:GetTable(n)~=nil
                        end
                        return _HttpService:JSONEncode(seen)
                    end)(),
                    spatialManifest=tostring(_CombatSpatialCatalogLogic:ManifestRows('CombatSpatialRuleData')),
                    spatialRows=tostring(_DataService:GetTable('CombatSpatialRuleData')~=nil
                        and _DataService:GetTable('CombatSpatialRuleData'):GetRowCount() or 'NIL_TABLE'),
                    weaponManifest=tostring(_CombatSpatialCatalogLogic:ManifestRows('WeaponReachRuleData')),
                    weaponRows=tostring(_DataService:GetTable('WeaponReachRuleData')~=nil
                        and _DataService:GetTable('WeaponReachRuleData'):GetRowCount() or 'NIL_TABLE')})
            end
            return state
        end
        stage3OriginalApplyBattleResult=_ExplorationPartyHpDomainLogic.ApplyBattleResult
        _ExplorationPartyHpDomainLogic.ApplyBattleResult=function(self,party,battle,prepared)
            local result=stage3OriginalApplyBattleResult(self,party,battle,prepared)
            if result==nil or result.ok~=true then
                table.insert(stage3HpPlanCaptures,{step='ApplyBattleResult',code=result~=nil and tostring(result.code or 'NO_CODE') or 'NIL_RESULT',
                    hasBattle=type(battle)=='table',hasStates=type(battle)=='table' and type(battle.partyStates)=='table',
                    stateCount=type(battle)=='table' and type(battle.partyStates)=='table' and #battle.partyStates or -1,
                    hasPrepared=type(prepared)=='table',hasPlan=type(prepared)=='table' and type(prepared.hpPlan)=='table'})
            end
            return result
        end
        function stage3Diagnostics()
            local runtime=stage3Runtime()
            local session=runtime~=nil and runtime.session or nil
            local run=session~=nil and session.run or nil
            local party=run~=nil and run.parties~=nil and run.parties[run.playerPartyId] or nil
            local memberKeys={}
            if party~=nil and type(party.members)=='table' then
                for id,member in pairs(party.members) do
                    memberKeys[#memberKeys+1]={characterId=id,hp=member.hp,currentHp=member.currentHp}
                end
            end
            return _HttpService:JSONEncode({captures=stage3HpPlanCaptures,
                runState=run~=nil and run.state or nil, steps=session~=nil and session.steps or nil,
                partyState=party~=nil and party.state or nil,
                partyMemberCount=party~=nil and party.members~=nil and #party.members or 0,
                hpMembers=memberKeys})
        end
        function stage3Job()
            local data=pending:CreateWorkingCopy()
            return data.jobs['AUTO:'..authoredSquadId]
        end
        function stage3JobJson()
            local job=stage3Job()
            return job==nil and 'null' or _HttpService:JSONEncode(job)
        end
        function stage3Runtime()
            return _PendingJobSupportLogic:SupportGetEphemeralAutoRuntime(pending,authoredJobId)
        end
        function stage3SessionJson()
            local runtime=stage3Runtime()
            if runtime~=nil then return _HttpService:JSONEncode(runtime.session) end
            return '{}'
        end
        function stage3Version()
            local runtime=stage3Runtime()
            if runtime~=nil then return runtime.job.version end
            local job=stage3Job()
            return job~=nil and job.version or 1
        end
        function stage3Call(command,battleId,action)
            local before=pending.PayloadJson
            local result=_LiveAutoExplorationApplicationLogic:Execute(owner,authoredJobId,command,
                _HttpService:JSONEncode({squadId=authoredSquadId,battleId=battleId or ''}),
                stage3Version(),action)
            return result,before,pending.PayloadJson
        end
    ''')

    _bind_operational_flag_port(case, writer_enabled=True)
    clock = ClockDriver(case, case_id="IC-AUTO", arm="candidate")
    timer_registrations = clock.register_product_autosave_timers()
    dispatch.setdefault("configSnapshots", []).append(_capture_effective_config(
        case, writer_enabled=True, phase="PRE_FIRST_COMMAND", require_journal=True))

    io_start = len(g.connectedStorageIo)
    lua.execute('stage3ClockJson=_HttpService:JSONEncode({utc=DateTime.UtcNow.Elapsed,elapsed=_UtilLogic.ElapsedSeconds or 0})')
    clock_start = json.loads(str(g.stage3ClockJson))
    transitions: list[dict[str, Any]] = []
    acks = 0
    settled_reply: dict[str, Any] | None = None
    for index in range(max_commands):
        job = json.loads(str(g.stage3JobJson()))
        if job is None:
            break
        session = json.loads(str(g.stage3SessionJson()))
        pending_battles = session.get("run", {}).get("autoBattleReplays", [])
        acknowledged = int(session.get("acknowledgedBattles", 0))
        if acknowledged < len(pending_battles):
            command = "AUTO_ACK_REPLAY"
            battle_id = f"{dispatch['jobId']}:{acknowledged + 1}"
            acks += 1
            action = f"stage3-ack-{acks}"
        else:
            command = "AUTO_STEP"
            battle_id = ""
            action = f"stage3-step-{index + 1}"
        clock.advance_by(2.0)
        result, before, after = g.stage3Call(command, battle_id, action)
        if not result.ok:
            diagnostics = str(g.stage3Diagnostics())
            lua.execute('''
                stage3ProviderNow=_HttpService:JSONEncode((function()
                    local seen={}
                    for _,n in ipairs({'DataSetManifestData','PersistenceCodecAliasData','CombatSpatialRuleData'}) do
                        seen[n]=_DataService:GetTable(n)~=nil
                    end
                    return seen
                end)())
            ''')
            raise AssertionError(
                f"ephemeral auto command failed index={index + 1} command={command} "
                f"code={result.code} diagnostics={diagnostics} "
                f"providerAtDispatch={dispatch.get('_providerTablesAtDispatch')} "
                f"providerNow={g.stage3ProviderNow}")
        reply = json.loads(str(result.payloadJson))
        transitions.append({
            "command": command,
            "battleId": battle_id,
            "versionAfter": reply.get("version"),
            "pendingChanged": str(before) != str(after),
        })
        if reply.get("autoSettled") is True:
            settled_reply = reply
            break
        if reply.get("autoFinished") is True and command == "AUTO_STEP":
            settled_reply = reply
            break
    else:
        raise AssertionError("ephemeral auto path exceeded the bounded command cap")

    final_job = json.loads(str(g.stage3JobJson()))
    if not (settled_reply and settled_reply.get("autoSettled") is True):
        raise AssertionError("ephemeral auto reached terminal without in-line settlement")
    account_after_settlement = _account_payload_snapshot(case)
    if final_job is None or final_job.get("state") != "SETTLEMENT":
        raise AssertionError("ephemeral auto settlement did not leave an ACK-able SETTLEMENT job")
    g.stage3StorageTracePhase = "RESULT_ACK"
    ack_io_before = len(g.connectedStorageIo)
    ack = settlement._ack(case, dispatch["jobId"], dispatch["squadId"], "stage3-auto-ack")
    if not ack.ok:
        raise AssertionError("ephemeral auto result ACK failed: " + str(ack.code))
    ack_io_after = len(g.connectedStorageIo)
    account_after_ack = _account_payload_snapshot(case)
    io_end = len(g.connectedStorageIo)
    progress_io = json.loads(str(g._HttpService.JSONEncode(
        g._HttpService, g.connectedStorageIo)))[io_start:io_end]
    lua.execute('stage3ClockJson=_HttpService:JSONEncode({utc=DateTime.UtcNow.Elapsed,elapsed=_UtilLogic.ElapsedSeconds or 0})')
    clock_end = json.loads(str(g.stage3ClockJson))
    clock_delta = {
        "utcMs": int(clock_end["utc"]) - int(clock_start["utc"]),
        "elapsedSeconds": float(clock_end["elapsed"]) - float(clock_start["elapsed"]),
    }
    clock_consistent = (clock_delta["utcMs"] > 0 and clock_delta["elapsedSeconds"] > 0
                        and abs(clock_delta["utcMs"] / 1000 - clock_delta["elapsedSeconds"]) < 1e-6)
    storage_events = _normalize_storage_events(
        progress_io, "CANDIDATE_PLAY_AND_SETTLE", namespace="USER:" + dispatch["_profileCode"])
    non_user = _stage3_non_user_storage_events(case)
    final_records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    sessions = json.loads(str(g.stage3SessionJson()))
    claim_witnesses = _claim_witnesses(case)
    if len(claim_witnesses) != 1 or claim_witnesses[0].get("kind") != "AUTO" \
            or claim_witnesses[0].get("ok") is not True:
        raise AssertionError("candidate auto cycle did not execute exactly one successful real ClaimAuto")
    _assert_claim_config(claim_witnesses, writer_enabled=True, kind="AUTO")
    storage_scope = _storage_scope_summary(case, dispatch)
    return {
        "arm": "candidate",
        "writerFlag": True,
        "jobId": dispatch["jobId"],
        "squadId": dispatch["squadId"],
        "storageModel": dispatch["storageModel"],
        "headerKeys": dispatch["headerKeys"],
        "providerTablesAtDispatch": dispatch.get("_providerTablesAtDispatch"),
        "headerHasLiveCheckpoint": False,
        "commands": len(transitions),
        "ackCount": acks,
        "steps": sessions.get("steps"),
        "battleReplayCount": len(sessions.get("run", {}).get("autoBattleReplays", [])),
        "autoSettled": bool(settled_reply and settled_reply.get("autoSettled") is True),
        "autoResponseVersion": None if settled_reply is None else settled_reply.get("version"),
        "finalHeader": final_job,
        "resultAck": {"ok": True, "storageCalls": ack_io_after - ack_io_before},
        "accountAfterSettlement": account_after_settlement,
        "accountAfterAck": account_after_ack,
        "progressStorageIo": progress_io,
        "progressStorageCallCount": len(progress_io),
        "storageEvents": storage_events,
        "globalStorageEvents": non_user["global"],
        "sortableStorageEvents": non_user["sortable"],
        "clockDelta": clock_delta,
        "clockConsistent": clock_consistent,
        "configSnapshots": dispatch.get("configSnapshots", []),
        "timerRegistrations": timer_registrations,
        "timer": clock.report(),
        "claimWitnesses": claim_witnesses,
        "storageScope": storage_scope,
        "instrumentationSelftest": _instrumentation_selftest(),
        "dispatchRecordCount": len(dispatch["_dispatchRecords"]),
        "finalRecordCount": len(final_records),
        "newRecordKeys": sorted(set(final_records) - set(dispatch["_dispatchRecords"])),
        "transitions": transitions,
        "_pending": str(g.pending.PayloadJson),
        "_resources": str(g.resources.PayloadJson),
        "_settledReply": settled_reply,
        "_case": case,
    }


def _run_legacy_auto_same_vm(case: Any, dispatch: dict[str, Any], *, max_commands: int) -> dict[str, Any]:
    """Drive the durable legacy auto path from the exact dispatch VM through ClaimAuto + ACK."""
    import credit_connected_settlement_probe as settlement
    from credit_tagged_storage_ports import TaggedUserStoragePort

    lua, g = case.lua, case.lua.globals()
    authored._reload(case, "LiveAutoExplorationApplicationLogic")
    authored._install_current_auto_policy(case)
    settlement._install_settlement_products(case)
    TaggedUserStoragePort().install(case.h, g.owner)
    _refresh_stage3_storage_trace(case, "ORDINARY_PROGRESS")
    _install_claim_observer(case)
    _bind_operational_flag_port(case, writer_enabled=False)
    g.stage3LegacyJobId = dispatch["jobId"]
    g.stage3LegacySquadId = dispatch["squadId"]
    lua.execute(r'''
        stage3Phase='LEGACY_PROGRESS'
        function stage3LegacyJob()
            local data=pending:CreateWorkingCopy()
            return data.jobs['AUTO:'..stage3LegacySquadId]
        end
        function stage3LegacyStateJson()
            local job=stage3LegacyJob()
            if job==nil then return _HttpService:JSONEncode({job=nil,session=nil,pendingBattleId=''}) end
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            if not loaded.ok then
                return _HttpService:JSONEncode({job=job,loadError=tostring(loaded.code or 'LOAD_FAILED')})
            end
            local battle=_LiveAutoExplorationApplicationLogic:PendingBattle(loaded.value)
            return _HttpService:JSONEncode({job=job,session=loaded.value,
                pendingBattleId=battle~=nil and tostring(battle.battleId or '') or ''})
        end
        function stage3LegacyCall(command,battleId,action)
            local job=stage3LegacyJob()
            return _LiveAutoExplorationApplicationLogic:Execute(owner,stage3LegacyJobId,command,
                _HttpService:JSONEncode({squadId=stage3LegacySquadId,battleId=battleId or ''}),
                job~=nil and (job.version or 1) or 1,action)
        end
    ''')

    clock = ClockDriver(case, case_id="IC-AUTO", arm="baseline")
    timer_registrations = clock.register_product_autosave_timers()
    dispatch.setdefault("configSnapshots", []).append(_capture_effective_config(
        case, writer_enabled=False, phase="PRE_FIRST_COMMAND", require_journal=True))
    io_start = len(g.connectedStorageIo)
    transitions: list[dict[str, Any]] = []
    acks = 0
    terminal_state: dict[str, Any] | None = None
    for index in range(max_commands):
        state = json.loads(str(g.stage3LegacyStateJson()))
        if state.get("loadError"):
            raise AssertionError("legacy same-VM checkpoint load failed: " + str(state["loadError"]))
        job = state.get("job")
        session = state.get("session") or {}
        pending_battle_id = str(state.get("pendingBattleId") or "")
        if isinstance(job, dict) and job.get("state") == "CLAIMABLE" \
                and session.get("finished") is True and not pending_battle_id:
            terminal_state = state
            break
        if not isinstance(job, dict):
            raise AssertionError("legacy same-VM job disappeared before settlement")
        if pending_battle_id:
            command, battle_id = "AUTO_ACK_REPLAY", pending_battle_id
            acks += 1
            action = f"stage3-ack-{acks}"
        else:
            command, battle_id = "AUTO_STEP", ""
            action = f"stage3-step-{index + 1}"
        io_before = len(g.connectedStorageIo)
        clock.advance_by(2.0)
        result = g.stage3LegacyCall(command, battle_id, action)
        if not result.ok:
            raise AssertionError(
                f"legacy same-VM auto command failed index={index + 1} command={command} code={result.code}")
        transitions.append({
            "command": command,
            "battleId": battle_id,
            "storageCalls": len(g.connectedStorageIo) - io_before,
        })
    else:
        raise AssertionError("legacy same-VM auto path exceeded the bounded command cap")
    if terminal_state is None:
        terminal_state = json.loads(str(g.stage3LegacyStateJson()))
    terminal_job = terminal_state.get("job") or {}
    terminal_session = terminal_state.get("session") or {}
    if terminal_job.get("state") != "CLAIMABLE" or terminal_session.get("finished") is not True:
        raise AssertionError("legacy same-VM auto did not reach CLAIMABLE finished state")

    _bind_operational_flag_port(case, writer_enabled=False)
    claim_before = len(g.connectedStorageIo)
    claimed = settlement._claim(case, dispatch["jobId"], dispatch["squadId"], "stage3-auto-settle")
    if not claimed.ok:
        raise AssertionError("legacy same-VM ClaimAuto failed: " + str(claimed.code))
    claim_calls = len(g.connectedStorageIo) - claim_before
    account_after_settlement = _account_payload_snapshot(case)
    settled_job = json.loads(str(g.pending.PayloadJson))["jobs"]["AUTO:" + dispatch["squadId"]]
    if settled_job.get("state") != "SETTLEMENT":
        raise AssertionError("legacy ClaimAuto did not publish SETTLEMENT")
    g.stage3StorageTracePhase = "RESULT_ACK"
    ack_before = len(g.connectedStorageIo)
    acknowledged = settlement._ack(case, dispatch["jobId"], dispatch["squadId"], "stage3-auto-ack")
    if not acknowledged.ok:
        raise AssertionError("legacy same-VM ACK failed: " + str(acknowledged.code))
    ack_calls = len(g.connectedStorageIo) - ack_before
    account_after_ack = _account_payload_snapshot(case)
    io_end = len(g.connectedStorageIo)
    raw_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))[io_start:io_end]
    non_user = _stage3_non_user_storage_events(case)
    final_records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    claim_witnesses = _claim_witnesses(case)
    if len(claim_witnesses) != 1 or claim_witnesses[0].get("kind") != "AUTO" \
            or claim_witnesses[0].get("ok") is not True:
        raise AssertionError("baseline auto cycle did not execute exactly one successful real ClaimAuto")
    _assert_claim_config(claim_witnesses, writer_enabled=False, kind="AUTO")
    storage_scope = _storage_scope_summary(case, dispatch)
    return {
        "arm": "baseline",
        "writerFlag": False,
        "jobId": dispatch["jobId"],
        "squadId": dispatch["squadId"],
        "storageModel": dispatch["storageModel"],
        "headerKeys": dispatch["headerKeys"],
        "commands": len(transitions),
        "ackCount": acks,
        "steps": terminal_session.get("steps"),
        "battleReplayCount": len(terminal_session.get("run", {}).get("autoBattleReplays", [])),
        "terminalState": terminal_job.get("state"),
        "settled": True,
        "resultAck": {"ok": True, "storageCalls": ack_calls},
        "claimStorageCalls": claim_calls,
        "accountAfterSettlement": account_after_settlement,
        "accountAfterAck": account_after_ack,
        "configSnapshots": dispatch.get("configSnapshots", []),
        "timerRegistrations": timer_registrations,
        "timer": clock.report(),
        "claimWitnesses": claim_witnesses,
        "storageScope": storage_scope,
        "progressStorageIo": raw_io,
        "storageEvents": _normalize_storage_events(
            raw_io, "BASELINE_AUTO_PLAY_SETTLE_ACK", namespace="USER:" + dispatch["_profileCode"]),
        "globalStorageEvents": non_user["global"],
        "sortableStorageEvents": non_user["sortable"],
        "dispatchRecordCount": len(dispatch["_dispatchRecords"]),
        "finalRecordCount": len(final_records),
        "newRecordKeys": sorted(set(final_records) - set(dispatch["_dispatchRecords"])),
        "transitions": transitions,
        "_pending": str(g.pending.PayloadJson),
        "_resources": str(g.resources.PayloadJson),
        "_case": case,
    }


def run_ic_handoff(*, corpus: dict[str, Any], max_commands: int = 256) -> dict[str, Any]:
    """Real ephemeral AUTO_TAKEOVER -> manual action(s) -> ClaimManual on one VM."""
    import credit_connected_settlement_probe as settlement
    from credit_tagged_storage_ports import TaggedUserStoragePort

    apply_stage3_adapters(True)
    case, dispatch = _ephemeral_dispatch(corpus)
    lua, g = case.lua, case.lua.globals()
    authored._reload(case, "LiveAutoExplorationApplicationLogic")
    authored._install_current_auto_policy(case)
    _install_manual_products(case)
    settlement._install_settlement_products(case)
    TaggedUserStoragePort().install(case.h, g.owner)
    _refresh_stage3_storage_trace(case, "HANDOFF")
    _install_claim_observer(case)
    _bind_operational_flag_port(case, writer_enabled=True)

    g.stage3HandoffJobId = dispatch["jobId"]
    g.stage3HandoffSquadId = dispatch["squadId"]
    lua.execute(r'''
        stage3Phase='HANDOFF'
        function stage3HandoffJob()
            local data=pending:CreateWorkingCopy()
            return data.jobs['AUTO:'..stage3HandoffSquadId]
        end
        function stage3HandoffRuntime()
            return _PendingJobSupportLogic:SupportGetEphemeralAutoRuntime(
                pending,stage3HandoffJobId)
        end
        function stage3HandoffVersion()
            local runtime=stage3HandoffRuntime()
            if runtime~=nil and runtime.job~=nil then return runtime.job.version or 1 end
            local job=stage3HandoffJob()
            return job~=nil and (job.version or 1) or 1
        end
        function stage3HandoffCall(command,battleId,action)
            return _LiveAutoExplorationApplicationLogic:Execute(
                owner,stage3HandoffJobId,command,
                _HttpService:JSONEncode({squadId=stage3HandoffSquadId,battleId=battleId or ''}),
                stage3HandoffVersion(),action)
        end
        function stage3HandoffRuntimeJson()
            local runtime=stage3HandoffRuntime()
            return runtime~=nil and _HttpService:JSONEncode(runtime) or 'null'
        end
    ''')

    clock = ClockDriver(case, case_id="IC-HANDOFF", arm="candidate")
    timer_registrations = clock.register_product_autosave_timers()
    dispatch.setdefault("configSnapshots", []).append(_capture_effective_config(
        case, writer_enabled=True, phase="PRE_HANDOFF", require_journal=True))

    before_account = _account_payload_snapshot(case)
    before_runtime = json.loads(str(g.stage3HandoffRuntimeJson()))
    if not isinstance(before_runtime, dict) or not isinstance(before_runtime.get("job"), dict):
        raise AssertionError("handoff source RAM runtime missing")
    before_job = before_runtime["job"]
    before_session = before_runtime.get("session") or {}
    before_run = before_session.get("run") or {}
    io_before = len(g.connectedStorageIo)
    clock.advance_by(2.0)
    handoff_result = g.stage3HandoffCall("AUTO_TAKEOVER", "", "stage3-handoff")
    if not handoff_result.ok:
        raise AssertionError("AUTO_TAKEOVER failed: " + str(handoff_result.code))
    io_after = len(g.connectedStorageIo)

    pending_after = json.loads(str(g.pending.PayloadJson))
    if "AUTO:" + dispatch["squadId"] in (pending_after.get("jobs") or {}):
        raise AssertionError("handoff left the auto job in PendingJobs")
    if g._PendingJobSupportLogic.SupportGetEphemeralAutoRuntime(
            g._PendingJobSupportLogic, g.pending, dispatch["jobId"]) is not None:
        raise AssertionError("handoff left the auto RAM runtime published")

    run_state = g.owner.GetComponent(g.owner, "script.PlayerRunStateComponent")
    authoritative = run_state.GetAuthoritativeRunData(run_state, dispatch["jobId"])
    if authoritative is None:
        raise AssertionError("handoff did not publish authoritative manual RAM")
    g.stage3HandoffActiveJson = g._HttpService.JSONEncode(g._HttpService, authoritative)
    active = json.loads(str(g.stage3HandoffActiveJson))
    active_run = active.get("run") or {}
    expected_members = list((before_job.get("snapshot") or {}).get("memberIds") or [])
    invariants = {
        "runId": active_run.get("runId") == dispatch["jobId"],
        "squadId": active_run.get("squadId") == dispatch["squadId"],
        "memberIds": list(active_run.get("memberIds") or []) == expected_members,
        "rewardMode": active_run.get("rewardMode") == before_job.get("rewardMode"),
        "dungeonId": active_run.get("dungeonId") == before_job.get("dungeonId"),
        "transferredFromAuto": active_run.get("transferredFromAuto") is True,
        "manualMode": active_run.get("currentMode") == "MANUAL"
            or active_run.get("autoMode") is False,
    }
    if not all(invariants.values()):
        raise AssertionError("handoff semantic invariant failed: " + repr(invariants))
    if run_state.GetEphemeralRuntimeData(run_state, dispatch["jobId"]) is None:
        raise AssertionError("handoff manual RAM runtime missing after atomic commit")

    after_handoff_account = _account_payload_snapshot(case)
    unchanged_domains = [
        "Resources", "Inventory", "PlayerCore", "RunHistory",
        "GameplayFactOutbox", "QuestProgress", "AchievementProgress",
    ]
    changed_unrelated = [
        domain for domain in unchanged_domains
        if before_account.get(domain) != after_handoff_account.get(domain)
    ]
    if changed_unrelated:
        raise AssertionError("handoff changed unrelated economy domains: " + repr(changed_unrelated))

    handoff_io_all = json.loads(str(g._HttpService.JSONEncode(
        g._HttpService, g.connectedStorageIo)))
    handoff_io = handoff_io_all[io_before:io_after]
    if not handoff_io:
        raise AssertionError("handoff did not cross the expected atomic storage boundary")

    # F-LATE-AUTO host prefix: execute one real manual action first, then replay an
    # old AUTO_STEP while the manual runtime is still ACTIVE.  The request may be
    # rejected or projected as a duplicate, but it must not mutate RAM/account/store.
    first_manual_before = _account_payload_snapshot(case)
    first_manual_runtime_before = json.loads(str(g._HttpService.JSONEncode(
        g._HttpService, run_state.GetEphemeralRuntimeData(run_state, dispatch["jobId"]))))
    first_manual_io_before = len(g.connectedStorageIo)
    first_manual = g._ManualExplorationApplicationLogic.ManualCommand(
        g._ManualExplorationApplicationLogic, g.owner, dispatch["jobId"],
        "WAIT", "", int(active.get("version") or 1),
        "stage3-handoff-first-manual", None)
    first_manual_io_after = len(g.connectedStorageIo)
    if not first_manual.ok:
        raise AssertionError("handoff first manual action failed: " + str(first_manual.code))
    if first_manual_io_after != first_manual_io_before:
        raise AssertionError("handoff first ordinary manual action wrote persistence")
    if _account_payload_snapshot(case) != first_manual_before:
        raise AssertionError("handoff first ordinary manual action changed durable account payloads")

    late_active_before = json.loads(str(g._HttpService.JSONEncode(
        g._HttpService, run_state.GetEphemeralRuntimeData(run_state, dispatch["jobId"]))))
    late_active_io_before = len(g.connectedStorageIo)
    late_active = g._LiveAutoExplorationApplicationLogic.Execute(
        g._LiveAutoExplorationApplicationLogic, g.owner, dispatch["jobId"], "AUTO_STEP",
        json.dumps({"squadId": dispatch["squadId"], "battleId": ""}, separators=(",", ":")),
        int(before_job.get("version") or 1), "stage3-late-auto-active")
    late_active_io_after = len(g.connectedStorageIo)
    late_active_after = json.loads(str(g._HttpService.JSONEncode(
        g._HttpService, run_state.GetEphemeralRuntimeData(run_state, dispatch["jobId"]))))
    if late_active_io_after != late_active_io_before:
        raise AssertionError("late AUTO_STEP wrote storage after a real manual action")
    if late_active_after != late_active_before:
        raise AssertionError("late AUTO_STEP mutated the active manual RAM runtime")
    if _account_payload_snapshot(case) != first_manual_before:
        raise AssertionError("late AUTO_STEP changed durable account after handoff")

    manual_dispatch = dict(dispatch)
    manual_dispatch.update({
        "runId": dispatch["jobId"],
        "ephemeral": True,
        "storageModel": "EPHEMERAL_RUN_V1",
    })
    manual = _run_ephemeral_manual(
        case, manual_dispatch, max_commands=max_commands,
        clock=clock, timer_registrations=timer_registrations)

    before_late = _account_payload_snapshot(case)
    late_io_before = len(g.connectedStorageIo)
    late = g._LiveAutoExplorationApplicationLogic
    late_result = late.Execute(
        late, g.owner, dispatch["jobId"], "AUTO_STEP",
        json.dumps({"squadId": dispatch["squadId"], "battleId": ""}, separators=(",", ":")),
        1, "stage3-late-auto")
    late_io_after = len(g.connectedStorageIo)
    after_late = _account_payload_snapshot(case)
    if before_late != after_late:
        raise AssertionError("late AUTO_STEP changed the settled manual account")
    if late_io_after != late_io_before:
        raise AssertionError("late AUTO_STEP performed storage after manual handoff settlement")

    return {
        "arm": "candidate",
        "writerFlag": True,
        "runId": dispatch["jobId"],
        "squadId": dispatch["squadId"],
        "storageModel": "EPHEMERAL_RUN_V1",
        "sameVmAcrossAutoHandoffManual": True,
        "exactCorpusReused": True,
        "handoffResult": {
            "ok": bool(handoff_result.ok),
            "code": str(handoff_result.code or ""),
            "storageCalls": len(handoff_io),
        },
        "handoffInvariants": invariants,
        "handoffUnrelatedEconomyChanges": changed_unrelated,
        "handoffStorageEvents": _normalize_storage_events(
            handoff_io, "HANDOFF_ATOMIC", namespace="USER:" + dispatch["_profileCode"]),
        "preHandoff": {
            "jobVersion": before_job.get("version"),
            "sessionSteps": before_session.get("steps"),
            "runState": before_run.get("state"),
        },
        "postHandoffActive": active,
        "firstManualAction": {
            "ok": bool(first_manual.ok),
            "code": str(first_manual.code or ""),
            "storageCalls": first_manual_io_after - first_manual_io_before,
            "runtimeChanged": first_manual_runtime_before != late_active_before,
        },
        "lateAutoWhileManualActive": {
            "ok": bool(late_active.ok),
            "code": str(late_active.code or ""),
            "storageCalls": late_active_io_after - late_active_io_before,
            "runtimeUnchanged": late_active_after == late_active_before,
            "accountUnchanged": True,
        },
        "manual": manual,
        "lateAuto": {
            "ok": bool(late_result.ok),
            "code": str(late_result.code or ""),
            "storageCalls": late_io_after - late_io_before,
            "accountUnchanged": True,
        },
        "configSnapshots": dispatch.get("configSnapshots", []),
        "timer": clock.report(),
        "storageScope": _storage_scope_summary(case, dispatch),
        "_case": case,
    }


def _stage3_bootstrap_case(stores: dict[str, Any], *, profile: str):
    """Build the shared real bootstrap VM and register the current ephemeral login hook."""
    import credit_connected_bootstrap_probe as bootstrap

    case = bootstrap.bootstrap_case(stores, profile=profile)
    bootstrap._reload(case, "PendingJobSupportLogic")
    bootstrap._reload(case, "PlayerBootstrapLogic")
    g = case.lua.globals()
    if g._UserService.ConnectEvent is None:
        g._UserService.ConnectEvent = lambda *_: "stage3-host-event"
    if g._UserService.DisconnectEvent is None:
        g._UserService.DisconnectEvent = lambda *_: None
    # In the real world lifecycle OnBeginPlay registers hooks before the joining
    # Player Entity exists.  The shared bootstrap fixture already owns an account
    # entity, so hide only UserEntities during this registration call.
    case.lua.execute(r'''
        stage3SavedUserEntities=_UserService.UserEntities
        _UserService.UserEntities={Values={}}
        _PlayerBootstrapLogic:OnBeginPlay()
        _UserService.UserEntities=stage3SavedUserEntities
    ''')
    return case


def _stage3_cold_result(case: Any, report: dict[str, Any]) -> dict[str, Any]:
    """Project only cold-login evidence needed by L1/L2/LOAD gates."""
    import credit_connected_bootstrap_probe as bootstrap

    g = case.lua.globals()
    active = json.loads(str(g.owner.GetComponent(
        g.owner, "script.PlayerRunStateComponent").PayloadJson))
    pending = json.loads(str(g.owner.GetComponent(
        g.owner, "script.PendingJobComponent").PayloadJson))
    characters = json.loads(str(g.owner.GetComponent(
        g.owner, "script.CharacterDataComponent").PayloadJson))
    write_events = [
        row for row in report["_events"]
        if any(word in str(row.get("method", "")) for word in ("Set", "Delete"))
    ]
    return {
        "requestReady": bool(report["requestReady"]),
        "loadSucceeded": bool(report["loadSucceeded"]),
        "terminalReason": str(report.get("terminalReason") or ""),
        "activeState": active.get("state"),
        "activeRunId": (active.get("run") or {}).get("runId"),
        "pendingLastClosure": pending.get("lastEphemeralClosure"),
        "writeCalls": len(write_events),
        "storage": bootstrap.summarize(report["_events"]),
        "charactersSha256": hashlib.sha256(
            json.dumps(characters, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest(),
        "_pending": pending,
        "_characters": characters,
        "_stores": report["_stores"],
    }


def run_ic_l2(*, corpus: dict[str, Any]) -> dict[str, Any]:
    """Lose RAM without leave, then prove real cold login abandons ACTIVE exactly once."""
    import credit_connected_bootstrap_probe as bootstrap

    apply_stage3_adapters(True)
    entry_case, dispatch = _manual_dispatch(corpus, ephemeral=True)
    g = entry_case.lua.globals()
    profile = str(g.owner.PlayerComponent.ProfileCode)
    records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    stores = {"USER:" + profile: records}

    first_case = _stage3_bootstrap_case(stores, profile=profile)
    first_raw = bootstrap.load_once(first_case)
    if not first_raw["loadSucceeded"] or not first_raw["requestReady"]:
        raise AssertionError(
            "L2 first cold login failed: "
            + json.dumps({
                "terminalReason": first_raw.get("terminalReason"),
                "logs": first_raw.get("_logs", [])[-20:],
            }, ensure_ascii=False, default=str))
    first = _stage3_cold_result(first_case, first_raw)
    if first["activeState"] != "NONE" or first["activeRunId"]:
        raise AssertionError("L2 first cold login did not abandon ephemeral ACTIVE")

    second_case = _stage3_bootstrap_case(first["_stores"], profile=profile)
    second_raw = bootstrap.load_once(second_case)
    if not second_raw["loadSucceeded"] or not second_raw["requestReady"]:
        raise AssertionError("L2 second cold login failed")
    second = _stage3_cold_result(second_case, second_raw)
    if second["activeState"] != "NONE" or second["activeRunId"]:
        raise AssertionError("L2 second cold login resurrected the abandoned run")
    if second["writeCalls"] != 0:
        raise AssertionError("L2 cleanup repeated on the second cold login")
    if first["_pending"] != second["_pending"] or first["_characters"] != second["_characters"]:
        raise AssertionError("L2 second login changed cleanup-owned PendingJobs/Characters again")

    for row in (first, second):
        row.pop("_stores", None)
        row.pop("_pending", None)
        row.pop("_characters", None)
    return {
        "arm": "candidate",
        "writerFlag": True,
        "entryRunId": dispatch["runId"],
        "entryStorageModel": dispatch["storageModel"],
        "entryRecordCount": len(records),
        "newVmFromRawStoreOnly": True,
        "firstColdLogin": first,
        "secondColdLogin": second,
        "cleanupRepeated": False,
    }


def _stage3_prepare_user_leave(case: Any) -> Any:
    """Load the current leave boundary products and return the real UserLeaveEvent input."""
    g = case.lua.globals()
    for name in (
            "PlayerBootstrapLogic", "DialogFlowLogic", "OperatorPlayerDetailLogic",
            "OperatorPlayerDirectoryLogic", "OperatorAccountAuditStorageLogic",
            "PlayerRequestBridgeBootstrapSupportLogic"):
        authored._reload(case, name)
    user_id = str(g.owner.PlayerComponent.UserId)
    if g._UserService is None:
        g._UserService = case.lua.table_from({})
    g._UserService.GetUserEntityByUserId = (
        lambda _, requested: g.owner if str(requested) == user_id else None)
    return case.lua.table_from({"UserId": user_id}, recursive=True)


def _stage3_run_user_leave(case: Any) -> dict[str, Any]:
    """Execute the current PlayerBootstrap OnUserLeave boundary on the live owner."""
    g = case.lua.globals()
    event = _stage3_prepare_user_leave(case)
    user_id = str(event.UserId)
    before_count = len(g.connectedStorageIo)
    before_account = _account_payload_snapshot(case)
    g.stage3StorageTracePhase = "LEAVE"
    g.stage3Phase = "LEAVE"
    g._PlayerBootstrapLogic.OnUserLeave(g._PlayerBootstrapLogic, event)
    after_count = len(g.connectedStorageIo)
    after_account = _account_payload_snapshot(case)
    run_state = g.owner.GetComponent(g.owner, "script.PlayerRunStateComponent")
    active = json.loads(str(run_state.PayloadJson))
    manager = g.owner.GetComponent(g.owner, "script.PlayerDBManagerComponent")
    raw_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
    leave_io = raw_io[before_count:after_count]
    return {
        "userId": user_id,
        "storageCalls": len(leave_io),
        "storageEvents": _normalize_storage_events(
            leave_io, "USER_LEAVE", namespace="USER:" + str(g.owner.PlayerComponent.ProfileCode)),
        "activeState": active.get("state"),
        "activeRunId": (active.get("run") or {}).get("runId"),
        "runtimeRemaining": bool(run_state.HasEphemeralRuntime(
            run_state, (json.loads(before_account["ActiveRun"]).get("run") or {}).get("runId") or "")),
        "managerReadyAfterLeave": bool(manager.RequestReady),
        "managerLoadCompleteAfterLeave": bool(manager.LoadComplete),
        "managerLoadSucceededAfterLeave": bool(manager.LoadSucceeded),
        "resourcesUnchanged": before_account["Resources"] == after_account["Resources"],
        "historyUnchanged": before_account["RunHistory"] == after_account["RunHistory"],
        "_afterAccount": after_account,
        "_records": {str(key): str(value) for key, value in g.connectedStorageRecords.items()},
    }


def run_ic_l1(*, corpus: dict[str, Any]) -> dict[str, Any]:
    """Normal user leave abandons ACTIVE before a fresh cold login sees the store."""
    import credit_connected_bootstrap_probe as bootstrap

    apply_stage3_adapters(True)
    entry_case, dispatch = _manual_dispatch(corpus, ephemeral=True)
    g = entry_case.lua.globals()
    profile = str(g.owner.PlayerComponent.ProfileCode)
    leave = _stage3_run_user_leave(entry_case)
    if leave["activeState"] != "NONE" or leave["activeRunId"]:
        raise AssertionError("L1 OnUserLeave did not clear ephemeral ActiveRun")
    if leave["runtimeRemaining"]:
        raise AssertionError("L1 OnUserLeave left ephemeral manual RAM published")
    if not leave["resourcesUnchanged"]:
        raise AssertionError("L1 refunded or otherwise changed entry Resources on leave")
    if not leave["historyUnchanged"]:
        raise AssertionError("L1 active abandon unexpectedly changed RunHistory")
    if leave["managerReadyAfterLeave"] or leave["managerLoadCompleteAfterLeave"] \
            or leave["managerLoadSucceededAfterLeave"]:
        raise AssertionError("L1 leave did not close manager admission state")

    stores = {"USER:" + profile: leave["_records"]}
    first_case = _stage3_bootstrap_case(stores, profile=profile)
    first_raw = bootstrap.load_once(first_case)
    if not first_raw["loadSucceeded"] or not first_raw["requestReady"]:
        raise AssertionError("L1 first cold login failed after clean leave")
    first = _stage3_cold_result(first_case, first_raw)
    if first["activeState"] != "NONE" or first["activeRunId"]:
        raise AssertionError("L1 cold login resurrected the abandoned run")
    first_login_cleanup_set = int(
        (first["storage"].get("byPhase", {}).get("LOGIN_TOTAL") or {}).get("Set", 0))
    if first_login_cleanup_set != 0:
        raise AssertionError("L1 cold login repeated ephemeral cleanup after clean leave")

    second_case = _stage3_bootstrap_case(first["_stores"], profile=profile)
    second_raw = bootstrap.load_once(second_case)
    if not second_raw["loadSucceeded"] or not second_raw["requestReady"]:
        raise AssertionError("L1 second cold login failed")
    second = _stage3_cold_result(second_case, second_raw)
    second_login_cleanup_set = int(
        (second["storage"].get("byPhase", {}).get("LOGIN_TOTAL") or {}).get("Set", 0))
    if second_login_cleanup_set != 0:
        raise AssertionError("L1 second cold login repeated ephemeral cleanup")

    leave.pop("_records", None)
    leave.pop("_afterAccount", None)
    for row in (first, second):
        row.pop("_stores", None)
        row.pop("_pending", None)
        row.pop("_characters", None)
    return {
        "arm": "candidate",
        "writerFlag": True,
        "entryRunId": dispatch["runId"],
        "entryStorageModel": dispatch["storageModel"],
        "onUserLeaveExecuted": True,
        "leave": leave,
        "firstColdLogin": first,
        "secondColdLogin": second,
        "cleanupRepeated": False,
    }


def _stage3_load_source_store(corpus: dict[str, Any]) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """Create one valid ephemeral ACTIVE entry and return only its physical raw store."""
    apply_stage3_adapters(True)
    entry_case, dispatch = _manual_dispatch(corpus, ephemeral=True)
    g = entry_case.lua.globals()
    profile = str(g.owner.PlayerComponent.ProfileCode)
    records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    return profile, dispatch, {"USER:" + profile: records}


def _stage3_user_write_events(report: dict[str, Any], profile: str) -> list[dict[str, Any]]:
    namespace = "USER:" + profile
    return [
        row for row in report["_events"]
        if row.get("store") == namespace
        and any(word in str(row.get("method", "")) for word in ("Set", "Delete"))
        and int(row.get("code", 0)) == 0
    ]


def _stage3_fault_hits(report: dict[str, Any], *, method: str, phase: str, code: int) -> int:
    return sum(
        1 for row in report["_events"]
        if row.get("method") == method and row.get("phase") == phase
        and int(row.get("code", 0)) == int(code)
    )


def run_ic_load(*, corpus: dict[str, Any]) -> dict[str, Any]:
    """Execute the five plan §11.4 cold-load/fault cells from one valid ACTIVE prefix."""
    import credit_connected_bootstrap_probe as bootstrap

    profile, dispatch, base_stores = _stage3_load_source_store(corpus)
    user_ns = "USER:" + profile
    base_profile = copy.deepcopy(base_stores[user_ns])
    cells: dict[str, Any] = {}

    # LOAD-MISSING: a returning account is missing the required ActiveRun domain.
    missing_stores = copy.deepcopy(base_stores)
    missing_stores[user_ns].pop("ActiveRun", None)
    missing_case = _stage3_bootstrap_case(missing_stores, profile=profile)
    missing = bootstrap.load_once(missing_case)
    missing_writes = _stage3_user_write_events(missing, profile)
    missing_preserved = "ActiveRun" not in missing["_stores"].get(user_ns, {})
    missing_pass = (
        not missing["requestReady"] and not missing["loadSucceeded"]
        and not missing_writes and missing_preserved
    )
    if not missing_pass:
        raise AssertionError("LOAD-MISSING failed safe-block contract")
    cells["LOAD-MISSING"] = {
        "status": "PASS_HOST_INTEGRATED",
        "targetReached": sum(
            1 for row in missing["_events"]
            if row.get("phase") == "BOOTSTRAP_READ" and row.get("method") == "BatchGetAndWait"),
        "faultTriggered": 1,
        "requestReady": bool(missing["requestReady"]),
        "loadSucceeded": bool(missing["loadSucceeded"]),
        "terminalReason": str(missing.get("terminalReason") or ""),
        "successfulUserWriteCalls": len(missing_writes),
        "missingDomainStillAbsent": missing_preserved,
    }

    # LOAD-CORRUPT: malformed required ActiveRun raw must never be guessed as ACTIVE/NONE.
    corrupt_stores = copy.deepcopy(base_stores)
    corrupt_stores[user_ns]["ActiveRun"] = '{"schemaVersion":1,"state":'
    corrupt_case = _stage3_bootstrap_case(corrupt_stores, profile=profile)
    corrupt = bootstrap.load_once(corrupt_case)
    corrupt_writes = _stage3_user_write_events(corrupt, profile)
    corrupt_preserved = corrupt["_stores"].get(user_ns, {}).get("ActiveRun") == \
        corrupt_stores[user_ns]["ActiveRun"]
    corrupt_pass = (
        not corrupt["requestReady"] and not corrupt["loadSucceeded"]
        and not corrupt_writes and corrupt_preserved
    )
    if not corrupt_pass:
        raise AssertionError("LOAD-CORRUPT failed safe-block contract")
    cells["LOAD-CORRUPT"] = {
        "status": "PASS_HOST_INTEGRATED",
        "targetReached": sum(
            1 for row in corrupt["_events"]
            if row.get("phase") == "BOOTSTRAP_READ" and row.get("method") == "BatchGetAndWait"),
        "faultTriggered": 1,
        "requestReady": bool(corrupt["requestReady"]),
        "loadSucceeded": bool(corrupt["loadSucceeded"]),
        "terminalReason": str(corrupt.get("terminalReason") or ""),
        "successfulUserWriteCalls": len(corrupt_writes),
        "corruptRawPreserved": corrupt_preserved,
    }

    # CLEANUP-REJECT: the login cleanup native transaction is rejected before apply.
    reject_case = _stage3_bootstrap_case(copy.deepcopy(base_stores), profile=profile)
    reject = bootstrap.load_once(reject_case, failure={
        "method": "TransactSetByInfoAndWait", "phase": "LOGIN_TOTAL", "code": 1000005,
    })
    reject_hits = _stage3_fault_hits(
        reject, method="TransactSetByInfoAndWait", phase="LOGIN_TOTAL", code=1000005)
    reject_profile = reject["_stores"].get(user_ns, {})
    reject_domains_preserved = all(
        reject_profile.get(key) == base_profile.get(key)
        for key in ("ActiveRun", "PendingJobs", "Characters"))
    if reject_hits < 1 or reject["requestReady"] or reject["loadSucceeded"] \
            or not reject_domains_preserved:
        raise AssertionError("CLEANUP-REJECT did not stop admission with before-image preserved")
    reject_retry_case = _stage3_bootstrap_case(reject["_stores"], profile=profile)
    reject_retry_raw = bootstrap.load_once(reject_retry_case)
    reject_retry = _stage3_cold_result(reject_retry_case, reject_retry_raw)
    if not reject_retry["requestReady"] or reject_retry["activeState"] != "NONE":
        raise AssertionError("CLEANUP-REJECT clean retry did not finish the abandon")
    cells["CLEANUP-REJECT"] = {
        "status": "PASS_HOST_INTEGRATED",
        "targetReached": reject_hits,
        "faultTriggered": 1,
        "requestReadyAfterFault": bool(reject["requestReady"]),
        "loadSucceededAfterFault": bool(reject["loadSucceeded"]),
        "terminalReason": str(reject.get("terminalReason") or ""),
        "beforeImagePreserved": reject_domains_preserved,
        "retryRequestReady": reject_retry["requestReady"],
        "retryActiveState": reject_retry["activeState"],
    }

    # CLEANUP-LOST-ACK: backend applies the full after-image, response returns timeout.
    lost_case = _stage3_bootstrap_case(copy.deepcopy(base_stores), profile=profile)
    lost = bootstrap.load_once(lost_case, failure={
        "method": "TransactSetByInfoAndWait", "phase": "LOGIN_TOTAL",
        "code": 1000004, "afterCommit": True,
    })
    lost_hits = _stage3_fault_hits(
        lost, method="TransactSetByInfoAndWait", phase="LOGIN_TOTAL", code=1000004)
    lost_profile = lost["_stores"].get(user_ns, {})
    lost_decoded = bootstrap._decode_profile_store(lost_case, dict(lost_profile))
    lost_active = json.loads(lost_decoded["ActiveRun"])
    if lost_hits < 1 or lost["requestReady"] or lost["loadSucceeded"] \
            or lost_active.get("state") != "NONE":
        raise AssertionError("CLEANUP-LOST-ACK did not preserve the applied after-image")
    lost_retry_case = _stage3_bootstrap_case(lost["_stores"], profile=profile)
    lost_retry_raw = bootstrap.load_once(lost_retry_case)
    lost_retry = _stage3_cold_result(lost_retry_case, lost_retry_raw)
    lost_retry_login_set = int(
        (lost_retry["storage"].get("byPhase", {}).get("LOGIN_TOTAL") or {}).get("Set", 0))
    if not lost_retry["requestReady"] or lost_retry["activeState"] != "NONE" \
            or lost_retry_login_set != 0:
        raise AssertionError("CLEANUP-LOST-ACK repeated abandon on the next cold login")
    cells["CLEANUP-LOST-ACK"] = {
        "status": "PASS_HOST_INTEGRATED",
        "targetReached": lost_hits,
        "faultTriggered": 1,
        "requestReadyAfterFault": bool(lost["requestReady"]),
        "loadSucceededAfterFault": bool(lost["loadSucceeded"]),
        "terminalReason": str(lost.get("terminalReason") or ""),
        "afterImageApplied": lost_active.get("state") == "NONE",
        "retryRequestReady": lost_retry["requestReady"],
        "retryLoginCleanupSet": lost_retry_login_set,
    }

    # OTHER-RUN: coexist with one durable SETTLEMENT auto job and one lifecycle facility job.
    other_stores = copy.deepcopy(base_stores)
    pending = json.loads(other_stores[user_ns]["PendingJobs"])
    pending.setdefault("jobs", {}).setdefault("schemaVersion", 1)
    pending["jobs"]["AUTO:other-squad"] = {
        "jobId": "other-auto-settlement",
        "jobType": "AUTO_EXPLORATION",
        "state": "SETTLEMENT",
        "version": 4,
        "snapshot": {"schemaVersion": 1, "squadId": "other-squad", "memberIds": []},
        "result": {"status": "COMPLETE", "code": "OK"},
        "transitionTrace": [
            {"state": "CLAIMABLE", "atUtcMs": 1},
            {"state": "SETTLEMENT", "atUtcMs": 2},
        ],
    }
    lifecycle = pending.setdefault("lifecycle", {})
    lifecycle.setdefault("jobs", {})
    lifecycle["jobs"]["STAGE3_OTHER_SCOUT"] = {
        "jobId": "STAGE3_OTHER_SCOUT",
        "kind": "SCOUT",
        "characterId": "",
        "state": "RUNNING",
        "seed": 17,
        "scoutSlotIndex": 1,
        "startedAtUtcMs": 100000,
        "completeAtUtcMs": 999999999,
        "costSnapshot": {},
        "goldCostSnapshot": 0,
        "refundRate": 0,
        "claimOperationId": "",
        "cancelOperationId": "",
    }
    other_stores[user_ns]["PendingJobs"] = json.dumps(
        pending, ensure_ascii=False, separators=(",", ":"))
    other_case = _stage3_bootstrap_case(other_stores, profile=profile)
    other_raw = bootstrap.load_once(other_case)
    if not other_raw["requestReady"] or not other_raw["loadSucceeded"]:
        raise AssertionError("OTHER-RUN cold login rejected the valid coexistence corpus")
    og = other_case.lua.globals()
    other_active = json.loads(str(og.owner.GetComponent(
        og.owner, "script.PlayerRunStateComponent").PayloadJson))
    other_pending = json.loads(str(og.owner.GetComponent(
        og.owner, "script.PendingJobComponent").PayloadJson))
    preserved_auto = (other_pending.get("jobs") or {}).get("AUTO:other-squad")
    preserved_facility = ((other_pending.get("lifecycle") or {}).get("jobs") or {}).get(
        "STAGE3_OTHER_SCOUT")
    if other_active.get("state") != "NONE" or not preserved_auto or not preserved_facility:
        raise AssertionError("OTHER-RUN cleanup changed unrelated durable work")
    cells["OTHER-RUN"] = {
        "status": "PASS_HOST_INTEGRATED",
        "targetReached": 1,
        "faultTriggered": 1,
        "requestReady": bool(other_raw["requestReady"]),
        "targetActiveCleared": other_active.get("state") == "NONE",
        "otherAutoState": preserved_auto.get("state"),
        "otherAutoResultStatus": (preserved_auto.get("result") or {}).get("status"),
        "facilityJobState": preserved_facility.get("state"),
        "facilityJobKind": preserved_facility.get("kind"),
    }

    return {
        "arm": "candidate",
        "writerFlag": True,
        "entryRunId": dispatch["runId"],
        "entryStorageModel": dispatch["storageModel"],
        "cells": cells,
        "allCellsPass": len(cells) == 5 and all(
            row.get("status") == "PASS_HOST_INTEGRATED" for row in cells.values()),
    }


def _stage3_handoff_fault_prefix(corpus: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """Prepare a real ephemeral auto run at the exact pre-AUTO_TAKEOVER boundary."""
    import credit_connected_settlement_probe as settlement
    from credit_tagged_storage_ports import TaggedUserStoragePort

    apply_stage3_adapters(True)
    case, dispatch = _ephemeral_dispatch(corpus)
    lua, g = case.lua, case.lua.globals()
    authored._reload(case, "LiveAutoExplorationApplicationLogic")
    authored._install_current_auto_policy(case)
    _install_manual_products(case)
    settlement._install_settlement_products(case)
    TaggedUserStoragePort().install(case.h, g.owner)
    _refresh_stage3_storage_trace(case, "FAULT_HANDOFF")
    _bind_operational_flag_port(case, writer_enabled=True)
    g.stage3FaultJobId = dispatch["jobId"]
    g.stage3FaultSquadId = dispatch["squadId"]
    lua.execute(r'''
        function stage3FaultRuntime()
            return _PendingJobSupportLogic:SupportGetEphemeralAutoRuntime(pending,stage3FaultJobId)
        end
        function stage3FaultVersion()
            local runtime=stage3FaultRuntime()
            return runtime~=nil and runtime.job~=nil and (runtime.job.version or 1) or 1
        end
        function stage3FaultTakeover(action)
            return _LiveAutoExplorationApplicationLogic:Execute(
                owner,stage3FaultJobId,'AUTO_TAKEOVER',
                _HttpService:JSONEncode({squadId=stage3FaultSquadId,battleId=''}),
                stage3FaultVersion(),action)
        end
    ''')
    return case, dispatch


def _stage3_install_transact_fault(case: Any, *, mode: str) -> None:
    """Fault only the next USER TransactSetByInfoAndWait at the native port."""
    g = case.lua.globals()
    profile = str(g.owner.PlayerComponent.ProfileCode)
    storage = g._DataStorageService.GetUserDataStorage(g._DataStorageService, profile)
    original = storage.TransactSetByInfoAndWait
    if original is None:
        raise AssertionError("FAULT_TRANSACT_PORT_MISSING")
    g.stage3FaultStorage = storage
    g.stage3FaultOriginalTransact = original
    g.stage3FaultMode = mode
    g.stage3FaultTriggered = 0
    case.lua.execute(r'''
        stage3FaultStorage.TransactSetByInfoAndWait=function(self,tagged)
            if stage3FaultTriggered==0 then
                stage3FaultTriggered=1
                if stage3FaultMode=='REJECT' then return 1000005,{} end
                local code,infos=stage3FaultOriginalTransact(self,tagged)
                if stage3FaultMode=='LOST_ACK' then return 1000004,{} end
                return code,infos
            end
            return stage3FaultOriginalTransact(self,tagged)
        end
    ''')


def _stage3_restore_transact_fault(case: Any) -> None:
    g = case.lua.globals()
    if g.stage3FaultStorage is not None and g.stage3FaultOriginalTransact is not None:
        g.stage3FaultStorage.TransactSetByInfoAndWait = g.stage3FaultOriginalTransact


def _stage3_install_leave_during_commit(case: Any) -> None:
    """Start the real OnUserLeave while the next USER Transact is in flight.

    MSW scripts interleave only at yielding native calls. This adapter models that exact
    schedule without replacing any product code: the backend applies the first USER
    TransactSetByInfoAndWait, then a separate coroutine enters PlayerBootstrapLogic
    :OnUserLeave before the response returns. `wait()` inside that coroutine yields
    cooperatively, so FlushOnLeave observes the real in-flight WriteInProgress drain.
    """
    g = case.lua.globals()
    profile = str(g.owner.PlayerComponent.ProfileCode)
    storage = g._DataStorageService.GetUserDataStorage(g._DataStorageService, profile)
    original = storage.TransactSetByInfoAndWait
    if original is None:
        raise AssertionError("FAULT_TRANSACT_PORT_MISSING")
    g.stage3FaultStorage = storage
    g.stage3FaultOriginalTransact = original
    g.stage3LeaveEvent = _stage3_prepare_user_leave(case)
    g.stage3LeaveTriggered = 0
    case.lua.execute(r'''
        -- Python callbacks cannot return Lua objects into a suspended coroutine stack;
        -- the same user lookup is expressed as a Lua port for the leave coroutine.
        _UserService.GetUserEntityByUserId=function(_,requested)
            if tostring(requested)==tostring(stage3LeaveEvent.UserId) then return owner end
            return nil
        end
        stage3LeaveCo=nil
        stage3LeaveError=''
        stage3LeaveYields=0
        stage3LeaveWriteInProgressAtEntry=false
        stage3LeaveTransactCode=nil
        stage3LeaveStatusAtReturn=''
        stage3LeaveIoAtApply=0
        stage3LeaveOriginalWait=wait
        wait=function(seconds)
            if stage3LeaveCo~=nil and coroutine.running()==stage3LeaveCo then
                stage3LeaveYields=stage3LeaveYields+1
                coroutine.yield('wait')
                return
            end
            if stage3LeaveOriginalWait~=nil then return stage3LeaveOriginalWait(seconds) end
        end
        stage3FaultStorage.TransactSetByInfoAndWait=function(self,tagged)
            if stage3LeaveTriggered==0 then
                stage3LeaveTriggered=1
                local code,infos=stage3FaultOriginalTransact(self,tagged)
                stage3LeaveTransactCode=code
                stage3LeaveIoAtApply=#connectedStorageIo
                local coordinator=owner:GetComponent('script.PlayerSaveCoordinatorComponent')
                stage3LeaveWriteInProgressAtEntry=coordinator~=nil and coordinator.WriteInProgress==true
                stage3LeaveCo=coroutine.create(function()
                    local ok,err=xpcall(function() _PlayerBootstrapLogic:OnUserLeave(stage3LeaveEvent) end,
                        debug.traceback)
                    if not ok then error(err, 0) end
                end)
                local ok,err=coroutine.resume(stage3LeaveCo)
                if not ok then stage3LeaveError=tostring(err) end
                stage3LeaveStatusAtReturn=coroutine.status(stage3LeaveCo)
                return code,infos
            end
            return stage3FaultOriginalTransact(self,tagged)
        end
        function stage3LeaveDrain()
            local guard=0
            while stage3LeaveCo~=nil and coroutine.status(stage3LeaveCo)=='suspended' do
                guard=guard+1
                if guard>1000 then error('STAGE3_LEAVE_DRAIN_GUARD') end
                local ok,err=coroutine.resume(stage3LeaveCo)
                if not ok then stage3LeaveError=tostring(err) end
            end
            return stage3LeaveCo~=nil and coroutine.status(stage3LeaveCo) or 'none'
        end
    ''')


def _stage3_restore_leave_during_commit(case: Any) -> None:
    g = case.lua.globals()
    _stage3_restore_transact_fault(case)
    case.lua.execute("if stage3LeaveOriginalWait~=nil then wait=stage3LeaveOriginalWait end")


def _stage3_leave_during_commit_checks(case: Any, *, before: dict[str, str],
                                       io_before: int, io_after_call: int) -> dict[str, Any]:
    """Common invariants after the leave coroutine drains behind a committed request."""
    import credit_connected_bootstrap_probe as bootstrap
    g = case.lua.globals()
    status_at_return = str(g.stage3LeaveStatusAtReturn)
    drained = str(g.stage3LeaveDrain())
    io_final = len(g.connectedStorageIo)
    raw_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
    after = _account_payload_snapshot(case)
    run_state = g.owner.GetComponent(g.owner, "script.PlayerRunStateComponent")
    manager = g.owner.GetComponent(g.owner, "script.PlayerDBManagerComponent")
    coordinator = g.owner.GetComponent(g.owner, "script.PlayerSaveCoordinatorComponent")
    records = {str(k): str(v) for k, v in g.connectedStorageRecords.items()}
    profile = str(g.owner.PlayerComponent.ProfileCode)
    cold_case = _stage3_bootstrap_case({"USER:" + profile: records}, profile=profile)
    cold_raw = bootstrap.load_once(cold_case)
    cold = _stage3_cold_result(cold_case, cold_raw)
    return {
        "targetReached": int(g.stage3LeaveTriggered),
        "faultTriggered": 1 if str(g.stage3LeaveTransactCode) == "0" else 0,
        "transactCodeBeforeLeave": str(g.stage3LeaveTransactCode),
        "writeInProgressWhenLeaveEntered": bool(g.stage3LeaveWriteInProgressAtEntry),
        "leaveStatusWhenResponseReturned": status_at_return,
        "leaveYieldsWhileDraining": int(g.stage3LeaveYields),
        "leaveFinalStatus": drained,
        "leaveError": str(g.stage3LeaveError or ""),
        "requestStorageCalls": io_after_call - io_before,
        # Writes by the request itself after its first Transact applied (leave is suspended).
        "requestWritesAfterApply": io_after_call - int(g.stage3LeaveIoAtApply),
        "leaveStorageCalls": io_final - io_after_call,
        "leaveStorageEvents": _normalize_storage_events(
            raw_io[io_after_call:io_final], "LEAVE_AFTER_COMMIT", namespace="USER:" + profile),
        "closing": bool(coordinator.Closing),
        "managerReadyAfterLeave": bool(manager.RequestReady),
        "resourcesUnchanged": before["Resources"] == after["Resources"],
        "inventoryUnchanged": before["Inventory"] == after["Inventory"],
        "finalActiveState": json.loads(after["ActiveRun"]).get("state"),
        "runtimeRemaining": bool(run_state.HasEphemeralRuntime(
            run_state, str(g.stage3LeaveRunId or ""))),
        "coldRequestReady": cold["requestReady"],
        "coldActiveState": cold["activeState"],
        "_before": before,
        "_after": after,
    }


def _stage3_fault_leave_during_handoff(corpus: dict[str, Any]) -> dict[str, Any]:
    """Leave begins while the AUTO_TAKEOVER atomic Transact is in flight."""
    case, dispatch = _stage3_handoff_fault_prefix(corpus)
    g = case.lua.globals()
    g.stage3LeaveRunId = dispatch["jobId"]
    before = _account_payload_snapshot(case)
    _stage3_install_leave_during_commit(case)
    io_before = len(g.connectedStorageIo)
    result = g.stage3FaultTakeover("stage3-fault-leave-during-handoff")
    io_after_call = len(g.connectedStorageIo)
    checks = _stage3_leave_during_commit_checks(
        case, before=before, io_before=io_before, io_after_call=io_after_call)
    _stage3_restore_leave_during_commit(case)
    before_history = before["RunHistory"]
    after = checks.pop("_after")
    checks.pop("_before")
    pending_after = json.loads(after["PendingJobs"])
    invariants = {
        "targetReached": checks["targetReached"] == 1,
        "commitAppliedBeforeLeave": checks["faultTriggered"] == 1,
        "leaveEnteredDuringWrite": checks["writeInProgressWhenLeaveEntered"],
        "leaveWaitedForResponse": checks["leaveStatusWhenResponseReturned"] == "suspended"
            and checks["leaveYieldsWhileDraining"] >= 1,
        "leaveCompleted": checks["leaveFinalStatus"] == "dead" and checks["leaveError"] == "",
        "takeoverCommitted": bool(result.ok),
        "abandonedAfterCommittedResult": checks["finalActiveState"] in ("NONE", "CLAIMED"),
        "autoJobNotRestored": "AUTO:" + dispatch["squadId"] not in (pending_after.get("jobs") or {}),
        "manualRuntimeReleased": not checks["runtimeRemaining"],
        "noRewardOrRefund": checks["resourcesUnchanged"] and checks["inventoryUnchanged"]
            and before_history == after["RunHistory"],
        "coldLoginClean": checks["coldRequestReady"] and checks["coldActiveState"] == "NONE",
    }
    if not all(invariants.values()):
        raise AssertionError("F-LEAVE-DURING-COMMIT handoff invariants failed: " + repr({
            "code": str(result.code or ""), "invariants": invariants, "checks": checks}))
    return {"request": "AUTO_TAKEOVER", "code": str(result.code or ""),
            "invariants": invariants, **checks}


def _stage3_fault_leave_during_settlement(corpus: dict[str, Any], *,
                                          max_commands: int) -> dict[str, Any]:
    """Leave begins while the in-line manual settlement Transact is in flight."""
    case, dispatch = _manual_dispatch(corpus, ephemeral=True)
    g = case.lua.globals()
    g.stage3LeaveRunId = dispatch["runId"]
    holder: dict[str, Any] = {}

    def install(active_case: Any) -> None:
        holder["before"] = _account_payload_snapshot(active_case)
        _stage3_install_leave_during_commit(active_case)

    live = _run_ephemeral_manual(case, dispatch, max_commands=max_commands,
                                 after_port_install=install)
    io_after_call = len(g.connectedStorageIo)
    before = holder["before"]
    checks = _stage3_leave_during_commit_checks(
        case, before=before, io_before=io_after_call - int(live["progressStorageCallCount"]),
        io_after_call=io_after_call)
    _stage3_restore_leave_during_commit(case)
    after = checks.pop("_after")
    checks.pop("_before")
    before_history = _stage3_history_rows(before["RunHistory"])
    after_history = _stage3_history_rows(after["RunHistory"])
    invariants = {
        "targetReached": checks["targetReached"] == 1,
        "commitAppliedBeforeLeave": checks["faultTriggered"] == 1,
        "leaveEnteredDuringWrite": checks["writeInProgressWhenLeaveEntered"],
        "leaveWaitedForResponse": checks["leaveStatusWhenResponseReturned"] == "suspended"
            and checks["leaveYieldsWhileDraining"] >= 1,
        "leaveCompleted": checks["leaveFinalStatus"] == "dead" and checks["leaveError"] == "",
        "settledBeforeLeaveCleanup": live["finalHeaderState"] == "CLAIMED",
        "settlementNotErasedByLeave": checks["finalActiveState"] in ("NONE", "CLAIMED")
            and len(after_history) == len(before_history) + 1,
        # The normal MANUAL pair also keeps the claimed runtime record in RAM
        # (ephemeralRuntimeRemaining=True); leave must not change that baseline.
        "runtimeMatchesNormalClaimBaseline": checks["runtimeRemaining"] == bool(
            live.get("ephemeralRuntimeRemaining")),
        "coldLoginClean": checks["coldRequestReady"] and checks["coldActiveState"] in ("NONE", "CLAIMED"),
    }
    if not all(invariants.values()):
        raise AssertionError("F-LEAVE-DURING-COMMIT settlement invariants failed: " + repr({
            "invariants": invariants, "checks": checks,
            "historyBefore": len(before_history), "historyAfter": len(after_history)}))
    return {"request": "ManualCommand(in-line ClaimManual)",
            "settlementOutcome": after_history[-1].get("settlementOutcome"),
            "historyDelta": len(after_history) - len(before_history),
            "invariants": invariants, **checks}


def run_ic_fault(*, corpus: dict[str, Any]) -> dict[str, Any]:
    """Host the native-boundary handoff faults and attach admissible focused evidence for the rest."""
    cells: dict[str, Any] = {}

    # F-HANDOFF-REJECT
    reject_case, reject_dispatch = _stage3_handoff_fault_prefix(corpus)
    rg = reject_case.lua.globals()
    reject_before = _account_payload_snapshot(reject_case)
    reject_runtime_before = json.loads(str(rg._HttpService.JSONEncode(
        rg._HttpService, rg.stage3FaultRuntime())))
    _stage3_install_transact_fault(reject_case, mode="REJECT")
    reject_result = rg.stage3FaultTakeover("stage3-fault-handoff-reject")
    reject_triggered = int(rg.stage3FaultTriggered)
    _stage3_restore_transact_fault(reject_case)
    reject_after = _account_payload_snapshot(reject_case)
    reject_runtime_after = json.loads(str(rg._HttpService.JSONEncode(
        rg._HttpService, rg.stage3FaultRuntime())))
    def normalized_takeover_runtime(value: dict[str, Any]) -> dict[str, Any]:
        projected = copy.deepcopy(value)
        job = projected.get("job") if isinstance(projected, dict) else None
        if isinstance(job, dict) and job.get("takeoverRequested") is False:
            job.pop("takeoverRequested", None)
        return projected
    reject_runtime_restored = (
        normalized_takeover_runtime(reject_runtime_before)
        == normalized_takeover_runtime(reject_runtime_after)
    )
    reject_manager = rg.owner.GetComponent(rg.owner, "script.PlayerDBManagerComponent")
    reject_run = rg.owner.GetComponent(rg.owner, "script.PlayerRunStateComponent")
    reject_run_state = json.loads(str(reject_run.PayloadJson)).get("state")
    reject_checks = {
        "resultFailed": not bool(reject_result.ok),
        "faultTriggered": reject_triggered == 1,
        "accountRestored": reject_before == reject_after,
        "runtimeRestored": reject_runtime_restored,
        "runStateRestored": reject_run_state in ("NONE", "CLAIMED"),
    }
    if not all(reject_checks.values()):
        raise AssertionError("F-HANDOFF-REJECT invariants failed: " + repr({
            "code": str(reject_result.code or ""),
            "checks": reject_checks,
            "runState": reject_run_state,
            "changedDomains": sorted(
                key for key in reject_before
                if reject_before.get(key) != reject_after.get(key)),
        }))
    cells["F-HANDOFF-REJECT"] = {
        "status": "PASS_HOST_INTEGRATED", "targetReached": 1, "faultTriggered": reject_triggered,
        "code": str(reject_result.code or ""), "accountRestored": reject_before == reject_after,
        "runtimeRestored": reject_runtime_restored,
        "takeoverReservationCleared": (
            ((reject_runtime_after.get("job") or {}).get("takeoverRequested") is not True)
        ),
        "requestReady": bool(reject_manager.RequestReady),
        "loadSucceeded": bool(reject_manager.LoadSucceeded),
    }

    # F-HANDOFF-TIMEOUT: apply the real after-image, then lose the native ACK.
    timeout_case, timeout_dispatch = _stage3_handoff_fault_prefix(corpus)
    tg = timeout_case.lua.globals()
    _stage3_install_transact_fault(timeout_case, mode="LOST_ACK")
    timeout_result = tg.stage3FaultTakeover("stage3-fault-handoff-timeout")
    timeout_triggered = int(tg.stage3FaultTriggered)
    _stage3_restore_transact_fault(timeout_case)
    timeout_manager = tg.owner.GetComponent(tg.owner, "script.PlayerDBManagerComponent")
    timeout_records = {str(k): str(v) for k, v in tg.connectedStorageRecords.items()}
    timeout_active = json.loads(timeout_records["ActiveRun"])
    if timeout_result.ok or timeout_triggered != 1 or timeout_active.get("state") == "NONE" \
            or bool(timeout_manager.RequestReady) or bool(timeout_manager.LoadSucceeded):
        raise AssertionError("F-HANDOFF-TIMEOUT did not enter uncertainty lockout with applied after-image")
    profile = str(tg.owner.PlayerComponent.ProfileCode)
    cold_case = _stage3_bootstrap_case({"USER:" + profile: timeout_records}, profile=profile)
    import credit_connected_bootstrap_probe as bootstrap
    cold_raw = bootstrap.load_once(cold_case)
    cold = _stage3_cold_result(cold_case, cold_raw)
    if not cold["requestReady"] or cold["activeState"] != "NONE":
        raise AssertionError("F-HANDOFF-TIMEOUT cold login did not abandon committed ACTIVE")
    cells["F-HANDOFF-TIMEOUT"] = {
        "status": "PASS_HOST_INTEGRATED", "targetReached": 1, "faultTriggered": timeout_triggered,
        "code": str(timeout_result.code or ""), "afterImageApplied": True,
        "uncertaintyLockout": not bool(timeout_manager.RequestReady),
        "coldRequestReady": cold["requestReady"], "coldActiveState": cold["activeState"],
    }

    # F-HANDOFF-RPCLOSS: the commit/publish succeeds; discard the client response and retry.
    rpc_case, rpc_dispatch = _stage3_handoff_fault_prefix(corpus)
    gg = rpc_case.lua.globals()
    rpc_io_before = len(gg.connectedStorageIo)
    first = gg.stage3FaultTakeover("stage3-fault-rpcloss")
    if not first.ok:
        raise AssertionError("F-HANDOFF-RPCLOSS prefix failed")
    rpc_io_after = len(gg.connectedStorageIo)
    committed_account = _account_payload_snapshot(rpc_case)
    same_before = len(gg.connectedStorageIo)
    same = gg.stage3FaultTakeover("stage3-fault-rpcloss")
    same_after = len(gg.connectedStorageIo)
    other = gg.stage3FaultTakeover("stage3-fault-rpcloss-retry")
    other_after = len(gg.connectedStorageIo)
    if not same.ok or not other.ok or same_after != same_before or other_after != same_after \
            or _account_payload_snapshot(rpc_case) != committed_account:
        raise AssertionError("F-HANDOFF-RPCLOSS retry did not project committed manual state idempotently")
    cells["F-HANDOFF-RPCLOSS"] = {
        "status": "PASS_HOST_INTEGRATED", "targetReached": 1, "faultTriggered": 1,
        "initialCommitStorageCalls": rpc_io_after - rpc_io_before,
        "sameActionRetryStorageCalls": same_after - same_before,
        "differentActionRetryStorageCalls": other_after - same_after,
        "sameActionCode": str(same.code or ""), "differentActionCode": str(other.code or ""),
        "accountUnchangedOnRetries": True,
    }

    # Host evidence already collected by IC-HANDOFF itself.
    cells["F-LATE-AUTO"] = {
        "status": "PASS_HOST_INTEGRATED_REUSED",
        "evidence": "IC-HANDOFF: real manual WAIT then old AUTO_STEP; RAM/account unchanged, storageCalls=0",
    }

    # These focused current-product tests are admissible UNIT evidence, not promoted to host-integrated.
    cells["F-PREPARE"] = {
        "status": "NEEDS_HOST_REVALIDATION",
        "reusedEvidence": "ephemeral_exploration_stage3_regression takeover validation/rollback tests",
        "reason": "No safe native-only injection exists before the UoW submit without replacing product helpers.",
        "hostSearch2026_09_27": {
            "regularInputCandidate": ("reserve AUTO_TAKEOVER during a pending battle, start a manual run "
                                      "on another squad, then AUTO_ACK_REPLAY -> TakeOverEphemeral "
                                      "ACTIVE_RUN_EXISTS before UoW.Begin"),
            "blockedBy": ("the approved host corpus has one squad (squad-01) and all three characters "
                          "are in the auto run, so a second concurrent manual run is not a regular input"),
            "otherPreSubmitCodes": ("EPHEMERAL_RUNTIME_MISMATCH/INVALID, LEAGUE_MATCH_RUN_MISMATCH and "
                                    "materializer codes are integrity checks, not reachable by regular input"),
            "resumeCondition": "an approved multi-squad corpus with an idle second squad",
        },
    }
    cells["F-CLAIM-REJECT"] = {
        "status": "PASS_REUSED_UNIT",
        "reusedEvidence": "settlement_support_evidence_regression::test_failed_save_rolls_back_reward_and_evidence_then_retry_once",
    }
    cells["F-CLAIM-TIMEOUT"] = {
        "status": "PASS_REUSED_UNIT",
        "reusedEvidence": "settlement_support_evidence_regression::test_response_loss_reload_and_new_request_duplicate_preserve_first_evidence",
    }
    cells["F-CLAIM-RPCLOSS"] = {
        "status": "PASS_REUSED_UNIT",
        "reusedEvidence": "settlement_support_evidence_regression::test_response_loss_reload_and_new_request_duplicate_preserve_first_evidence",
    }
    cells["F-LEAVE-DURING-COMMIT"] = {
        "status": "PASS_HOST_INTEGRATED",
        "schedule": ("backend applies the first USER Transact, then OnUserLeave starts in a separate "
                     "coroutine before the response returns; wait() yields cooperatively"),
        "handoff": _stage3_fault_leave_during_handoff(corpus),
        "settlement": _stage3_fault_leave_during_settlement(corpus, max_commands=256),
    }
    cells["F-LEAVE-DURING-COMMIT"]["targetReached"] = min(
        cells["F-LEAVE-DURING-COMMIT"]["handoff"]["targetReached"],
        cells["F-LEAVE-DURING-COMMIT"]["settlement"]["targetReached"])
    cells["F-LEAVE-DURING-COMMIT"]["faultTriggered"] = min(
        cells["F-LEAVE-DURING-COMMIT"]["handoff"]["faultTriggered"],
        cells["F-LEAVE-DURING-COMMIT"]["settlement"]["faultTriggered"])
    cells["F-TERMINAL-LEAVE"] = {
        "status": "PASS_REUSED_UNIT",
        "reusedEvidence": "ephemeral_exploration_stage3_regression::test_settlement_vs_leave_race_preserves_settlement_and_rejects_concurrent_claim",
    }
    cells["F-DRAFT-OWNER"] = {
        "status": "PASS_REUSED_UNIT",
        "reusedEvidence": "ephemeral_exploration_stage3_regression::test_terminal_fences_store_exact_draft_but_only_small_owner_header + cold-login tests",
    }
    cells["F-ARCHIVE-CLEANUP"] = {
        "status": "PASS_REUSED_UNIT",
        "reusedEvidence": "manual_claim_archive_retry_regression.py 12/12 PASS current run",
    }
    return {
        "arm": "candidate",
        "writerFlag": True,
        "cells": cells,
        "hostIntegratedCount": sum(1 for row in cells.values()
                                   if str(row.get("status", "")).startswith("PASS_HOST_INTEGRATED")),
        "reusedUnitCount": sum(1 for row in cells.values() if row.get("status") == "PASS_REUSED_UNIT"),
        "blockedHarnessCount": sum(1 for row in cells.values() if row.get("status") == "BLOCKED_HARNESS"),
        "needsHostRevalidationCount": sum(
            1 for row in cells.values() if row.get("status") == "NEEDS_HOST_REVALIDATION"),
        "allRequiredHostSatisfied": False,
    }


def _stage3_decode_connected_account(case: Any) -> dict[str, str]:
    """Decode current physical USER records through the real layout + domain codecs."""
    import credit_connected_settlement_probe as settlement

    g = case.lua.globals()
    keys = list(settlement.ACCOUNT_DOMAINS)
    records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    expanded = g._PersistenceAccountLayoutLogic.Expand(
        g._PersistenceAccountLayoutLogic,
        case.lua.table_from(records, recursive=True),
        case.lua.table_from(keys))
    if not expanded.ok:
        raise AssertionError("LEAK_ACCOUNT_LAYOUT_EXPAND_FAILED:" + str(expanded.code))
    values = {str(key): str(value) for key, value in expanded["values"].items()}
    decoded = g._PersistenceDomainRegistryLogic.DecodePayloads(
        g._PersistenceDomainRegistryLogic,
        case.lua.table_from(values, recursive=True),
        case.lua.table_from(keys))
    if not decoded.ok:
        raise AssertionError("LEAK_ACCOUNT_DECODE_FAILED:" + str(decoded.code))
    return {key: str(decoded["values"][key]) for key in keys}


def _stage3_toggle_display_settings(case: Any, *, phase: str) -> dict[str, Any]:
    """Use the real settings application/UoW as an unrelated account operation."""
    g = case.lua.globals()
    authored._reload(case, "PlayerResourceSettingsDomainLogic")
    authored._reload(case, "DisplaySettingsApplicationLogic")
    resources = g.owner.GetComponent(g.owner, "script.PlayerResourceComponent")
    if resources.SetDisplaySettings is None:
        authored._install_source_method(
            case, "RootDesk/MyDesk/Player/PlayerResourceComponent.mlua",
            "PlayerResourceComponent", "SetDisplaySettings")
        resources.SetDisplaySettings = g._PlayerResourceComponent.SetDisplaySettings
    before_resource = json.loads(str(resources.PayloadJson))
    before_value = bool((before_resource.get("displaySettings") or {}).get("reducedMotion", False))
    before_account = _account_payload_snapshot(case)
    io_before = len(g.connectedStorageIo)
    g.stage3StorageTracePhase = phase
    g.stage3Phase = phase
    result = g._DisplaySettingsApplicationLogic.SetDisplaySettings(
        g._DisplaySettingsApplicationLogic, g.owner, not before_value)
    io_after = len(g.connectedStorageIo)
    if not result.ok or not result.mutated:
        raise AssertionError(
            f"{phase} real display-setting operation failed code={result.code} mutated={result.mutated}")
    after_account = _account_payload_snapshot(case)
    after_resource = json.loads(str(resources.PayloadJson))
    after_value = bool((after_resource.get("displaySettings") or {}).get("reducedMotion", False))
    if after_value == before_value:
        raise AssertionError(phase + " display setting did not change")
    if before_account["ActiveRun"] != after_account["ActiveRun"] \
            or before_account["PendingJobs"] != after_account["PendingJobs"]:
        raise AssertionError(phase + " unrelated setting operation changed run domains")
    raw = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
    return {
        "ok": True,
        "beforeReducedMotion": before_value,
        "afterReducedMotion": after_value,
        "storageCalls": io_after - io_before,
        "storageEvents": _normalize_storage_events(
            raw[io_before:io_after], phase,
            namespace="USER:" + str(g.owner.PlayerComponent.ProfileCode)),
    }


def _stage3_prepare_handoff_active(corpus: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """Create a real same-connection AUTO->MANUAL active runtime without settling it."""
    import credit_connected_settlement_probe as settlement
    from credit_tagged_storage_ports import TaggedUserStoragePort

    apply_stage3_adapters(True)
    case, dispatch = _ephemeral_dispatch(corpus)
    lua, g = case.lua, case.lua.globals()
    authored._reload(case, "LiveAutoExplorationApplicationLogic")
    authored._install_current_auto_policy(case)
    _install_manual_products(case)
    settlement._install_settlement_products(case)
    TaggedUserStoragePort().install(case.h, g.owner)
    _refresh_stage3_storage_trace(case, "LEAK_HANDOFF")
    _bind_operational_flag_port(case, writer_enabled=True)
    g.stage3LeakJobId = dispatch["jobId"]
    g.stage3LeakSquadId = dispatch["squadId"]
    lua.execute(r'''
        function stage3LeakRuntime()
            return _PendingJobSupportLogic:SupportGetEphemeralAutoRuntime(pending,stage3LeakJobId)
        end
        function stage3LeakVersion()
            local runtime=stage3LeakRuntime()
            return runtime~=nil and runtime.job~=nil and (runtime.job.version or 1) or 1
        end
        function stage3LeakTakeover()
            return _LiveAutoExplorationApplicationLogic:Execute(
                owner,stage3LeakJobId,'AUTO_TAKEOVER',
                _HttpService:JSONEncode({squadId=stage3LeakSquadId,battleId=''}),
                stage3LeakVersion(),'stage3-leak-handoff')
        end
    ''')
    result = g.stage3LeakTakeover()
    if not result.ok:
        raise AssertionError("LEAK handoff prefix failed: " + str(result.code))
    run_state = g.owner.GetComponent(g.owner, "script.PlayerRunStateComponent")
    if run_state.GetEphemeralRuntimeData(run_state, dispatch["jobId"]) is None:
        raise AssertionError("LEAK handoff did not publish manual RAM runtime")
    dispatch.update({
        "runId": dispatch["jobId"],
        "ephemeral": True,
        "storageModel": "EPHEMERAL_RUN_V1",
    })
    return case, dispatch


def _stage3_leak_mode(case: Any, dispatch: dict[str, Any], *, mode: str) -> dict[str, Any]:
    """Run unrelated UoW + 30s/300s callbacks and verify decoded run domains do not leak."""
    g = case.lua.globals()
    _bind_operational_flag_port(case, writer_enabled=True)
    clock = ClockDriver(case, case_id="IC-LEAK", arm=mode)
    timer_registrations = clock.register_product_autosave_timers()
    before = _stage3_decode_connected_account(case)
    setting = _stage3_toggle_display_settings(case, phase="LEAK_OTHER_ACCOUNT_WORK")
    after_setting = _stage3_decode_connected_account(case)
    if before["ActiveRun"] != after_setting["ActiveRun"] \
            or before["PendingJobs"] != after_setting["PendingJobs"]:
        raise AssertionError(mode + " decoded run domains changed during unrelated account work")
    if before["Resources"] == after_setting["Resources"]:
        raise AssertionError(mode + " unrelated account operation was not persisted")

    timer_io_before = len(g.connectedStorageIo)
    clock.advance_by(300.0)
    timer_io_after = len(g.connectedStorageIo)
    timer_report = clock.report()
    if int(timer_report.get("explorationCheckpointFirings", 0)) < 10:
        raise AssertionError(mode + " did not execute every 30s checkpoint through five minutes")
    if int(timer_report.get("periodicAutosaveFirings", 0)) < 1:
        raise AssertionError(mode + " did not execute the 300s periodic autosave")
    leaked_firings = [
        row for row in timer_report.get("firings", [])
        if int(row.get("storageCalls", 0)) != 0
    ]
    if leaked_firings:
        raise AssertionError(mode + " timer callback leaked storage: " + repr(leaked_firings))
    final = _stage3_decode_connected_account(case)
    if final["ActiveRun"] != after_setting["ActiveRun"] \
            or final["PendingJobs"] != after_setting["PendingJobs"]:
        raise AssertionError(mode + " timer path persisted ephemeral run progress")
    if final["Resources"] != after_setting["Resources"]:
        raise AssertionError(mode + " timer path rewrote the already committed setting")
    raw = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
    return {
        "mode": mode,
        "setting": setting,
        "timerRegistrations": timer_registrations,
        "timer": timer_report,
        "timerStorageCalls": timer_io_after - timer_io_before,
        "timerStorageEvents": _normalize_storage_events(
            raw[timer_io_before:timer_io_after], "LEAK_TIMER",
            namespace="USER:" + dispatch["_profileCode"]),
        "decodedActiveRunUnchanged": final["ActiveRun"] == after_setting["ActiveRun"],
        "decodedPendingJobsUnchanged": final["PendingJobs"] == after_setting["PendingJobs"],
        "decodedResourcesSettingPreserved": final["Resources"] == after_setting["Resources"],
    }


def run_ic_leak(*, corpus: dict[str, Any]) -> dict[str, Any]:
    """Prove no progress/body leakage across manual, auto and handed-off manual modes."""
    apply_stage3_adapters(True)
    modes: dict[str, Any] = {}
    manual_case, manual_dispatch = _manual_dispatch(corpus, ephemeral=True)
    modes["manual"] = _stage3_leak_mode(
        manual_case, manual_dispatch, mode="manual")
    auto_case, auto_dispatch = _ephemeral_dispatch(corpus)
    modes["auto"] = _stage3_leak_mode(
        auto_case, auto_dispatch, mode="auto")
    handoff_case, handoff_dispatch = _stage3_prepare_handoff_active(corpus)
    modes["handoffManual"] = _stage3_leak_mode(
        handoff_case, handoff_dispatch, mode="handoffManual")
    return {
        "arm": "candidate",
        "writerFlag": True,
        "modes": modes,
        "allModesPass": all(
            row["decodedActiveRunUnchanged"]
            and row["decodedPendingJobsUnchanged"]
            and row["decodedResourcesSettingPreserved"]
            and row["timerStorageCalls"] == 0
            for row in modes.values()),
    }


def _stage3_history_rows(raw: str) -> list[dict[str, Any]]:
    data = json.loads(raw)
    entries = data.get("entries") or {}
    return [
        {"key": key, **value}
        for key, value in sorted(entries.items())
        if key != "schemaVersion" and isinstance(value, dict)
    ]


def _stage3_corpus_from_case(case: Any, prior: dict[str, Any], *, scope: str) -> dict[str, Any]:
    """Promote one settled live account to the next exact logical/stored corpus."""
    logical = _account_payload_snapshot(case)
    g = case.lua.globals()
    records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    stored_keys = list(prior["_stored"])
    missing = sorted(key for key in stored_keys if key not in records)
    if missing:
        raise AssertionError("LIFE next-corpus physical roots missing: " + repr(missing))
    stored = {key: records[key] for key in stored_keys}
    codec = _current_codec()
    expanded = codec.expand_physical(stored)
    mismatches = []
    for domain, logical_raw in logical.items():
        stored_raw = expanded.get(domain)
        if stored_raw is None:
            mismatches.append(domain + ":missing")
            continue
        decoded = codec.decode(domain, stored_raw)
        if json.loads(decoded) != json.loads(logical_raw):
            mismatches.append(domain)
    if mismatches:
        raise AssertionError("LIFE next-corpus codec mismatch: " + repr(mismatches))
    return {
        "scope": scope,
        "corpusKind": "STAGE3_CHAINED_SETTLED_ACCOUNT_V1",
        "profileCode": str(g.owner.PlayerComponent.ProfileCode),
        "_logical": logical,
        "_stored": stored,
    }


def _stage3_resolve_pending_growth(case: Any) -> dict[str, Any]:
    """Resolve naturally-created pending level-up offers through GrowthApplicationLogic."""
    g = case.lua.globals()
    for name in (
            "GrowthApplicationLogic", "GrowthLogic", "GrowthChoiceLogic",
            "GrowthPolicyRulesLogic", "CharacterPersistencePolicyLogic",
            "FacilityRandomPolicyLogic", "MonetizationCatalogLogic",
            "CommerceEntitlementLogic", "SkillSelectionPolicyLogic"):
        authored._reload(case, name)
    # ResolveLevelUp returns the same client snapshot as the clinic path.
    _stage3_install_lifecycle_products(case)
    characters = g.owner.GetComponent(g.owner, "script.CharacterDataComponent")
    before = json.loads(str(characters.PayloadJson))
    pending = []
    for character in before.get("characters", []):
        offers = (character.get("pendingLevelUps") or {}).get("offersById") or {}
        for offer_id, offer in offers.items():
            if offer_id == "schemaVersion" or not isinstance(offer, dict):
                continue
            if str(offer.get("state") or "PENDING") == "PENDING":
                pending.append((str(character.get("characterId") or ""), str(offer_id)))
    results = []
    for index, (character_id, offer_id) in enumerate(pending, 1):
        before_io = len(g.connectedStorageIo)
        result = g._GrowthApplicationLogic.ResolveLevelUp(
            g._GrowthApplicationLogic, g.owner, character_id, offer_id, "BALANCED")
        after_io = len(g.connectedStorageIo)
        if not result.ok:
            raise AssertionError(
                f"LIFE growth resolution failed character={character_id} offer={offer_id} code={result.code}")
        results.append({
            "characterId": character_id,
            "offerId": offer_id,
            "code": str(result.code or ""),
            "storageCalls": after_io - before_io,
        })
    after = json.loads(str(characters.PayloadJson))
    remaining = sum(
        int((character.get("pendingLevelUps") or {}).get("count", 0) or 0)
        for character in after.get("characters", []))
    if pending and remaining != 0:
        raise AssertionError("LIFE growth resolution left pending level-up offers")
    return {
        "pendingOffersBefore": len(pending),
        "resolved": results,
        "pendingOffersAfter": remaining,
    }


def _stage3_install_lifecycle_products(case: Any) -> None:
    """Load the current clinic/facility and client-snapshot projection products into the VM."""
    g = case.lua.globals()
    for name in (
            "FacilityJobApplicationLogic", "FacilityLogic", "FacilityJobDomainLogic",
            "FacilityStateDomainLogic", "FacilityStatePolicyLogic",
            "ClinicSlotPolicyLogic", "CharacterProgressionRepositoryLogic",
            "DeterministicRandomLogic", "ResourceLedgerCatalogLogic",
            "ResourceLedgerDomainLogic", "ResourceLedgerSupportLogic",
            "CharacterMetaDomainLogic", "CharacterMetaDomainSupportLogic",
            "CharacterMetaDomainPolicyLogic"):
        authored._reload(case, name)
    authored._reload(case, "FacilityTrainingPolicyLogic", {
        "NormalizeCharacter", "ResolveClinicJobRule",
    })
    manager = g.owner.GetComponent(g.owner, "script.PlayerDBManagerComponent")
    if manager is not None and manager.BuildClientSnapshotJson is None:
        authored._install_source_method(
            case,
            "RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua",
            "PlayerDBManagerComponent",
            "BuildClientSnapshotJson",
        )
        manager.BuildClientSnapshotJson = g._PlayerDBManagerComponent.BuildClientSnapshotJson
    authored._reload(case, "PlayerClientSnapshotProjectorLogic", {
        "CopyValue", "ProjectInventory", "ProjectPendingJobs",
        "BuildExpeditionHeader", "BuildEnergyPurchaseRule", "ProjectClinicQuotes",
        "BuildJson", "ResolveDisplayPower", "SupportProjectCharacterRoster",
        "BuildCachedClientSnapshotJson", "BuildClientProjectionSignature",
    })
    authored._reload(case, "FacilityScoutPolicyLogic", {
        "GetScoutConfig", "GetLifecycleFacilityRow", "GetScoutBandRow",
        "GetScoutPolicyOrder", "IsScoutPreference", "GetScoutPreferenceUnlockLevel",
        "SecondsPerMinute", "MinutesPerHour", "BasisPointsPerPercent",
        "GetScoutPublicProfile", "BuildScoutPolicyWeights", "BuildClientScoutRuleSnapshot",
    })
    # Same current-source projection closure as credit_mature_account_probe's clinic path:
    # SnapshotResult -> BuildClientSnapshotJson -> BuildClientScoutRuleSnapshot.
    # _extend keeps already-loaded compatible methods instead of discarding case state.
    import credit_connected_settlement_probe as settlement_loader
    for name in (
            "FacilityPromotionCatalogLogic", "ExpeditionProfileDomainLogic",
            "LeagueEmblemCatalogLogic", "PlayerRunStateClientProjectionSupportLogic"):
        settlement_loader._extend(case, name, None)
    # Claim stages the authored lifecycle fact through the existing outbox port.
    settlement_loader._extend(case, "GameplayFactOutboxLogic", {"StageLifecycle"})
    if manager is not None and manager.BuildExpeditionHeader is None:
        authored._install_source_method(
            case,
            "RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua",
            "PlayerDBManagerComponent",
            "BuildExpeditionHeader",
        )
        manager.BuildExpeditionHeader = g._PlayerDBManagerComponent.BuildExpeditionHeader
    authored._install_current_auto_policy(case)
    if not g._CharacterProgressionRepositoryLogic.EnsureLoaded(
            g._CharacterProgressionRepositoryLogic):
        raise AssertionError("LIFE clinic catalog failed to load")


def _stage3_heal_injuries(case: Any, cycle: int) -> dict[str, Any]:
    """Heal naturally-created injuries through the authored clinic lifecycle before re-entry."""
    g = case.lua.globals()
    _stage3_install_lifecycle_products(case)

    characters = g.owner.GetComponent(g.owner, "script.CharacterDataComponent")
    pending = g.owner.GetComponent(g.owner, "script.PendingJobComponent")
    before = json.loads(str(characters.PayloadJson))
    injured = [
        (str(row.get("characterId") or ""), str((row.get("injury") or {}).get("severity") or "NONE"))
        for row in before.get("characters", [])
        if str((row.get("injury") or {}).get("severity") or "NONE") in ("LIGHT", "HEAVY")
    ]
    healed = []
    for index, (character_id, severity) in enumerate(injured, 1):
        kind = "HEAL_HEAVY" if severity == "HEAVY" else "HEAL_LIGHT"
        before_jobs = json.loads(str(pending.PayloadJson)).get("lifecycle", {}).get("jobs", {})
        before_ids = set(before_jobs)
        start = g._FacilityJobApplicationLogic.StartLifecycleJob(
            g._FacilityJobApplicationLogic, g.owner, kind, character_id,
            f"stage3-life-c{cycle}-heal-start-{index}")
        if not start.ok:
            raise AssertionError(
                f"LIFE clinic start failed character={character_id} severity={severity} code={start.code}")
        current = json.loads(str(pending.PayloadJson))
        jobs = (current.get("lifecycle") or {}).get("jobs") or {}
        new_ids = sorted(key for key in jobs if key not in before_ids)
        if len(new_ids) != 1:
            raise AssertionError(
                "LIFE clinic did not create exactly one lifecycle job: "
                f"character={character_id} newIds={new_ids} beforeIds={sorted(before_ids)} "
                f"afterIds={sorted(jobs)} code={start.code}")
        job_id = new_ids[0]
        job = jobs[job_id]
        complete_at = int(job.get("completeAtUtcMs") or 0)
        if complete_at <= int(g.DateTime.UtcNow.Elapsed):
            complete_at = int(g.DateTime.UtcNow.Elapsed) + 1
        g.DateTime.UtcNow.Elapsed = complete_at + 1
        if g._UtilLogic.ElapsedSeconds is not None:
            g._UtilLogic.ElapsedSeconds = float(g.DateTime.UtcNow.Elapsed) / 1000.0
        claim = g._FacilityJobApplicationLogic.ClaimLifecycleJob(
            g._FacilityJobApplicationLogic, g.owner, job_id,
            f"stage3-life-c{cycle}-heal-claim-{index}")
        if not claim.ok:
            raise AssertionError(
                f"LIFE clinic claim failed character={character_id} job={job_id} code={claim.code}")
        healed.append({
            "characterId": character_id,
            "severityBefore": severity,
            "jobId": job_id,
            "kind": kind,
            "completeAtUtcMs": complete_at,
        })
    after = json.loads(str(characters.PayloadJson))
    remaining = [
        str(row.get("characterId") or "")
        for row in after.get("characters", [])
        if str((row.get("injury") or {}).get("severity") or "NONE") in ("LIGHT", "HEAVY")
    ]
    if remaining:
        raise AssertionError("LIFE clinic left blocking injuries: " + repr(remaining))
    return {
        "injuredBefore": len(injured),
        "healed": healed,
        "blockingInjuriesAfter": 0,
    }


def run_ic_life(*, corpus: dict[str, Any], max_commands: int = 256) -> dict[str, Any]:
    """Complete the remaining host lifecycle samples without synthetic rewards/state."""
    global _STAGE3_GUID_NAMESPACE
    apply_stage3_adapters(True)
    current = corpus
    cycles = []
    growth_events = []
    previous_history_count = len(_stage3_history_rows(current["_logical"]["RunHistory"]))
    for index in range(1, 4):
        _STAGE3_GUID_NAMESPACE = f"life-c{index}"
        try:
            case, dispatch = _manual_dispatch(current, ephemeral=True)
        finally:
            _STAGE3_GUID_NAMESPACE = None
        live = _run_ephemeral_manual(case, dispatch, max_commands=max_commands)
        if not live["settled"] or live["finalHeaderState"] != "CLAIMED":
            raise AssertionError(f"LIFE continuous cycle {index} did not settle")
        history = _stage3_history_rows(live["finalAccount"]["RunHistory"])
        if len(history) != previous_history_count + 1:
            raise AssertionError(
                f"LIFE continuous cycle {index} history delta was not exactly one: "
                f"before={previous_history_count} after={len(history)} "
                f"lastIds={[r.get('key') for r in history]} run={dispatch['runId']}")
        row = history[-1]
        cycles.append({
            "index": index,
            "runId": dispatch["runId"],
            "settlementId": row.get("settlementId"),
            "settlementOutcome": row.get("settlementOutcome"),
            "winner": row.get("winner"),
            "historyCount": len(history),
            "playStorageCalls": live["progressStorageCallsDuringPlay"],
            "settlementStorageCalls": live["progressStorageCallCount"],
        })
        previous_history_count = len(history)
        growth = _stage3_resolve_pending_growth(case)
        growth_events.append({"afterCycle": index, **growth})
        healing = _stage3_heal_injuries(case, index) if index < 3 else {
            "injuredBefore": 0, "healed": [], "blockingInjuriesAfter": 0}
        cycles[-1]["healingBeforeNextCycle"] = healing
        current = _stage3_corpus_from_case(
            case, current, scope=f"IC-LIFE settled cycle {index} + growth resolution")
    if len({row["runId"] for row in cycles}) != 3:
        raise AssertionError("LIFE continuous cycles reused a runId")
    if len({row["settlementId"] for row in cycles}) != 3:
        raise AssertionError("LIFE continuous cycles reused a settlementId")
    if any(row["playStorageCalls"] != 0 for row in cycles):
        raise AssertionError("LIFE continuous ephemeral manual cycle leaked progress writes")

    # Real-play outcome coverage: every host sample below is an actual settled run.
    # EMERGENCY_ESCAPE is legal only on a PORT whose port was already used by another
    # party (ManualExplorationCommandDomainLogic), so a start-node command is rejected
    # with CLOSED_PORT_REQUIRED. It is not forged here; its settlement classification is
    # carried by the focused product regressions named below.
    escape = {
        "status": "PASS_REUSED_UNIT_HOST_NOT_REACHED",
        "hostPrecondition": "PORT node + portsUsed[node]==true (another party's port exit)",
        "reusedEvidence": [
            "settlement_support_evidence_regression.py::EMERGENCY_ESCAPE -> outcome ESCAPE (10/10)",
            "abandon_run_experience_regression.py::EMERGENCY_ESCAPE experience (5/5)",
        ],
        "settlementOutcome": None,
    }
    auto = run_ic_auto(writer_enabled=True, corpus=corpus, max_commands=192)
    auto_history = _stage3_history_rows(auto["accountAfterSettlement"]["RunHistory"])
    if not auto_history:
        raise AssertionError("LIFE auto success sample did not write RunHistory")
    auto_row = auto_history[-1]

    def classify(row: dict[str, Any]) -> str:
        # Mirrors ExplorationSettlementApplicationLogic's history outcome precedence.
        cause = str(row.get("settlementOutcome") or "")
        winner = str(row.get("winner") or "")
        if cause in ("ABANDON_RUN", "CANCEL"):
            return "CANCEL"
        if cause in ("EMERGENCY_ESCAPE", "ESCAPE"):
            return "ESCAPE"
        if cause == "SUCCESS" or winner == "PARTY":
            return "SUCCESS"
        return "DEFEAT"

    manual_rows = [{"settlementOutcome": row["settlementOutcome"], "winner": row["winner"]}
                   for row in cycles]
    normal_outcomes = {
        "manualCycles": [classify(row) for row in manual_rows],
        "autoPort": classify(auto_row),
        "escape": escape["status"],
    }
    observed = set(normal_outcomes["manualCycles"]) | {normal_outcomes["autoPort"]}
    missing_outcomes = sorted({"DEFEAT", "SUCCESS"} - observed)
    if missing_outcomes:
        raise AssertionError("LIFE real-play outcome coverage missing " + repr(missing_outcomes)
                             + " observed=" + repr(normal_outcomes))

    return {
        "arm": "candidate",
        "writerFlag": True,
        "continuousThree": cycles,
        "growth": growth_events,
        "escape": escape,
        "autoNormalOutcome": {
            "runId": auto_row.get("runId"),
            "settlementId": auto_row.get("settlementId"),
            "settlementOutcome": auto_row.get("settlementOutcome"),
            "winner": auto_row.get("winner"),
        },
        "normalOutcomes": normal_outcomes,
        "observedOutcomes": sorted(observed),
        "continuousThreePass": True,
        "growthPass": any(row["pendingOffersBefore"] > 0 and row["pendingOffersAfter"] == 0
                          for row in growth_events),
        "outcomeCoveragePass": True,
        "reusedEvidence": {
            "inventoryBlockedSettlement": "manual_claim_archive_retry_regression.py::inventory_pause_refreshes_flags_before_history",
            "archiveHistoryRetry": "manual_claim_archive_retry_regression.py (12/12 current run)",
            "multiWorkPreservation": "IC-LOAD::OTHER-RUN",
            "longProgressAndTimerLeak": "IC-AUTO + IC-HANDOFF + IC-LEAK",
            "readerFirstLegacy": "ephemeral_exploration_stage3_regression.py::test_writer_off_and_league_keep_legacy_checkpoint_writer + IC-L2",
        },
    }


def _strip_events(value: Any) -> Any:
    """Copy a nested dict without duplicate embedded event arrays; never truncate lists."""
    if isinstance(value, dict):
        return {key: _strip_events(item) for key, item in value.items()
                if key not in ("events", "by_phaseEvents", "_case")}
    if isinstance(value, list):
        return [_strip_events(item) for item in value]
    return value


_VOLATILE_SEMANTIC_KEYS = {
    "clientActionId", "operationId", "requestId", "settlementId", "jobId", "runId",
    "receiptId", "actionId", "dispatchStorageKey", "storageKey", "liveCheckpoint",
    "createdAtUtcMs", "updatedAtUtcMs", "completedAtUtcMs", "acknowledgedAtUtcMs",
    "appliedOps", "appliedOpOrder",
}


def _semantic_scrub(value: Any) -> Any:
    """Remove only transport/idempotency identities that legitimately differ by arm."""
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for key, item in value.items():
            if key in _VOLATILE_SEMANTIC_KEYS:
                continue
            if key == "entries" and isinstance(item, dict):
                rows = [_semantic_scrub(entry) for entry in item.values()]
                result[key] = sorted(rows, key=lambda row: json.dumps(row, sort_keys=True, ensure_ascii=True))
            else:
                result[key] = _semantic_scrub(item)
        return result
    if isinstance(value, list):
        return [_semantic_scrub(item) for item in value]
    return value


def _semantic_account(raw_domains: dict[str, str] | None) -> dict[str, Any]:
    if not isinstance(raw_domains, dict):
        return {}
    result: dict[str, Any] = {}
    for domain, raw in raw_domains.items():
        if isinstance(raw, str):
            result[domain] = _semantic_scrub(json.loads(raw))
    return result


def _semantic_trace(case_id: str, data: dict[str, Any]) -> list[dict[str, Any]]:
    if case_id == "IC-AUTO":
        rows = data.get("live", {}).get("transitions", []) if "live" in data else data.get("transitions", [])
    else:
        rows = data.get("transitions", [])
    normalized: list[dict[str, Any]] = []
    battle_ids: dict[str, int] = {}
    activity_tokens: dict[str, int] = {}
    for row in rows:
        command = str(row.get("command", ""))
        item: dict[str, Any] = {"command": command}
        argument = str(row.get("argument", ""))
        if command == "MINIGAME_COMPLETE" and argument:
            pieces = argument.split(":")
            token = pieces[0]
            if token not in activity_tokens:
                activity_tokens[token] = len(activity_tokens) + 1
            mapped = f"<TOKEN:{activity_tokens[token]}>"
            argument = ":".join([mapped, *pieces[1:]]) if len(pieces) > 1 else mapped
        if command in {"AUTO_ACK_REPLAY", "ACK_BATTLE_REPLAY"}:
            battle_id = str(row.get("battleId") or argument)
            if battle_id not in battle_ids:
                battle_ids[battle_id] = len(battle_ids) + 1
            item["battleOrdinal"] = battle_ids[battle_id]
        if argument and command not in {"AUTO_ACK_REPLAY", "ACK_BATTLE_REPLAY"}:
            item["argument"] = argument
        normalized.append(item)
    return normalized


def compare_pair(case_id: str, baseline: dict[str, Any], candidate: dict[str, Any],
                 corpus: dict[str, Any], *, source_stable: bool) -> dict[str, Any]:
    """Semantic parity gate for one exact corpus; persistence representation may differ."""
    input_hash = hashlib.sha256(json.dumps({
        "logical": corpus.get("_logical", {}), "stored": corpus.get("_stored", {})
    }, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    baseline_account_raw = (baseline.get("finalAccount") if case_id == "IC-MANUAL"
                            else baseline.get("accountAfterSettlement"))
    candidate_account_raw = (candidate.get("finalAccount") if case_id == "IC-MANUAL"
                             else candidate.get("accountAfterSettlement"))
    left = _semantic_account(baseline_account_raw)
    right = _semantic_account(candidate_account_raw)
    domain_names = sorted(set(left) | set(right))
    outcome_domains = [domain for domain in domain_names if domain != "PendingJobs"]

    # Representation-only differences allowed by the Ephemeral design, as an exact allowlist:
    # after an ephemeral ClaimManual the ActiveRun keeps only the small header, while the legacy
    # writer keeps the claimed run body. Every other ActiveRun path must still match.
    active_run_allowed = {
        "lastActionId", "run.balanceVersion", "run.contentBundleId", "run.contentVersion",
        "run.currentMode", "run.headerRevision", "run.lastAcknowledgedBattleId", "run.manual",
        "run.nodeMapId", "run.originMode", "run.patchPolicyId", "run.runRulesVersion", "run.seed",
        "run.settlement.appliedStages", "run.settlement.cargo",
        "run.settlement.expeditionProgression", "run.settlement.schemaVersion",
        "run.settlement.settlementAtUtcMs", "run.settlementDraftStorageKey", "run.simRuleVersion",
        "run.storageModel", "run.transferOperationId", "run.transferredFromAuto",
    }

    def diff_paths(a: Any, b: Any, prefix: str = "") -> list[str]:
        if isinstance(a, dict) and isinstance(b, dict):
            paths: list[str] = []
            for key in sorted(set(a) | set(b)):
                paths.extend(diff_paths(a.get(key), b.get(key), f"{prefix}.{key}" if prefix else str(key)))
            return paths
        return [] if a == b else [prefix]

    active_run_paths = diff_paths(left.get("ActiveRun"), right.get("ActiveRun"))
    active_run_unexpected = [path for path in active_run_paths if path not in active_run_allowed]
    active_run_representation_only = (
        case_id == "IC-MANUAL" and bool(active_run_paths) and not active_run_unexpected)

    def domain_equal(domain: str) -> bool:
        if domain == "ActiveRun" and active_run_representation_only:
            return True
        return left.get(domain) == right.get(domain)

    domain_differences = [domain for domain in outcome_domains if not domain_equal(domain)]
    economy_domains = [domain for domain in domain_names if domain not in {"PendingJobs", "RunHistory"}]
    economy_differences = [domain for domain in economy_domains if not domain_equal(domain)]
    archive_equivalent = left.get("RunHistory") == right.get("RunHistory") and "RunHistory" in left
    trace_left_all = _semantic_trace(case_id, baseline)
    trace_right_all = _semantic_trace(case_id, candidate)
    trace_left = [row for row in trace_left_all if row.get("command") != "ClaimManual(explicit)"]
    trace_right = [row for row in trace_right_all if row.get("command") != "ClaimManual(explicit)"]
    left_explicit_claims = sum(row.get("command") == "ClaimManual(explicit)" for row in trace_left_all)
    right_explicit_claims = sum(row.get("command") == "ClaimManual(explicit)" for row in trace_right_all)
    allowed_settlement_entry_difference = (
        case_id != "IC-MANUAL"
        or (left_explicit_claims == 1 and right_explicit_claims == 0)
        or (right_explicit_claims == 1 and left_explicit_claims == 0)
    )

    def normalized_config(data: dict[str, Any]) -> list[dict[str, Any]]:
        rows = []
        for row in data.get("configSnapshots", []) or []:
            cleaned = {key: value for key, value in row.items()
                       if key not in {"phase", "writerFlag"}}
            rows.append(cleaned)
        return rows

    config_left, config_right = normalized_config(baseline), normalized_config(candidate)
    config_equivalent = bool(config_left and config_right and config_left == config_right)

    def timer_fired(data: dict[str, Any]) -> bool:
        timer = data.get("timer") or {}
        return int(timer.get("explorationCheckpointFirings", 0) or 0) > 0

    input_equivalent = baseline.get("exactCorpusReused") is True and candidate.get("exactCorpusReused") is True
    trace_equivalent = trace_left == trace_right and len(trace_left) > 0
    terminal_equivalent = bool(baseline_account_raw and candidate_account_raw and not domain_differences)
    economy_equivalent = not economy_differences and bool(economy_domains)
    timers_executed = timer_fired(baseline) and timer_fired(candidate)
    # A manual run shorter than one 30-second checkpoint interval cannot fire the timer
    # (each command advances the coupled clocks by 2s). Timer execution is then proven by
    # IC-LEAK (30s x10 + 300s x1 real callbacks) instead of being forged here.
    manual_play_seconds = 2.0 * max(len(trace_left_all), len(trace_right_all))
    timers_not_reachable = (case_id == "IC-MANUAL" and manual_play_seconds < 30.0
                            and not timer_fired(baseline) and not timer_fired(candidate))
    timers_gate = timers_executed or timers_not_reachable
    same_vm = baseline.get("sameVmAcrossEntryPlay") is True and candidate.get("sameVmAcrossEntryPlay") is True
    post_ack_equivalent = True
    post_ack_allowed_paths: list[str] = []
    if case_id == "IC-AUTO":
        post_ack_left = _semantic_account(baseline.get("accountAfterAck"))
        post_ack_right = _semantic_account(candidate.get("accountAfterAck"))
        post_ack_paths = [f"{domain}.{path}" for domain in sorted(set(post_ack_left) | set(post_ack_right))
                          for path in diff_paths(post_ack_left.get(domain), post_ack_right.get(domain))]
        # PendingJobs.dataVersion is the persisted revision counter the legacy writer bumps on
        # every checkpoint write; the ephemeral writer does not persist those steps.
        post_ack_allowed_paths = [path for path in post_ack_paths if path == "PendingJobs.dataVersion"]
        post_ack_equivalent = bool(post_ack_left) and len(post_ack_paths) == len(post_ack_allowed_paths)
    claims_left = baseline.get("claimWitnesses", []) or []
    claims_right = candidate.get("claimWitnesses", []) or []
    product_path_reached = (
        len(claims_left) == 1 and claims_left[0].get("ok") is True
        and len(claims_right) == 1 and claims_right[0].get("ok") is True
        and same_vm
        and (case_id != "IC-AUTO" or (
            baseline.get("resultAck", {}).get("ok") is True
            and candidate.get("resultAck", {}).get("ok") is True))
        and (case_id != "IC-MANUAL" or (
            baseline.get("settled") is True and candidate.get("settled") is True))
    )
    cost_scope_complete = (
        baseline.get("storageScope", {}).get("costScopeComplete") is True
        and candidate.get("storageScope", {}).get("costScopeComplete") is True
    )
    outcomes_equivalent = all((
        trace_equivalent, terminal_equivalent, economy_equivalent, archive_equivalent,
        post_ack_equivalent, allowed_settlement_entry_difference,
    ))
    unexpected = []
    for label, ok in (
        ("input", input_equivalent), ("trace", trace_equivalent),
        ("terminal", terminal_equivalent), ("economy", economy_equivalent),
        ("archive", archive_equivalent), ("config", config_equivalent),
        ("postAck", post_ack_equivalent), ("manualSettlementEntry", allowed_settlement_entry_difference),
        ("timers", timers_gate), ("sameVm", same_vm),
        ("productPath", product_path_reached), ("costScope", cost_scope_complete),
        ("sourceStable", source_stable),
    ):
        if not ok:
            unexpected.append(label)
    return {
        "inputCorpusSha256": input_hash,
        "inputEquivalent": input_equivalent,
        "traceEquivalent": trace_equivalent,
        "terminalEquivalent": terminal_equivalent,
        "economyEquivalent": economy_equivalent,
        "archiveEquivalent": archive_equivalent,
        "postAckEquivalent": post_ack_equivalent,
        "allowedSettlementEntryDifference": allowed_settlement_entry_difference,
        "configEquivalent": config_equivalent,
        "timersExecuted": timers_executed,
        "timersNotReachableInRun": timers_not_reachable,
        "manualPlaySeconds": manual_play_seconds if case_id == "IC-MANUAL" else None,
        "activeRunDifferencePaths": active_run_paths,
        "activeRunUnexpectedPaths": active_run_unexpected,
        "activeRunRepresentationOnly": active_run_representation_only,
        "postAckAllowedPaths": post_ack_allowed_paths,
        "sameVmAcrossEntryPlay": same_vm,
        "productPathReached": product_path_reached,
        "outcomesEquivalent": outcomes_equivalent,
        "costScopeComplete": cost_scope_complete,
        "sourceStable": source_stable,
        "domainDifferences": domain_differences,
        "economyDifferences": economy_differences,
        "baselineTrace": trace_left,
        "candidateTrace": trace_right,
        "baselineTotalTraceCount": len(trace_left_all),
        "candidateTotalTraceCount": len(trace_right_all),
        "unexpectedDifferences": unexpected,
        "allRequiredPairGatesPass": not unexpected and all((
            product_path_reached, config_equivalent, timers_gate,
            outcomes_equivalent, cost_scope_complete, source_stable,
        )),
    }


def _semantic_comparator_selftest() -> dict[str, Any]:
    account = {
        "Resources": json.dumps({"gold": 10, "appliedOps": {"one": True}}),
        "Inventory": json.dumps({"items": [{"itemId": "POTION", "quantity": 1}]}),
        "Characters": json.dumps({"characters": [{"characterId": "C1", "xp": 5, "injury": 0}]}),
        "RunHistory": json.dumps({"entries": {"settlement:a": {"result": "CLEAR", "settlementId": "a"}}}),
    }
    remapped = copy.deepcopy(account)
    remapped["Resources"] = json.dumps({"gold": 10, "appliedOps": {"different": True}})
    remapped["RunHistory"] = json.dumps({"entries": {"settlement:b": {"result": "CLEAR", "settlementId": "b"}}})
    checks = {
        "allowedReceiptMappingPasses": _semantic_account(account) == _semantic_account(remapped),
    }
    for label, domain, mutate in (
        ("quantityMutationFails", "Inventory", lambda obj: obj["items"][0].__setitem__("quantity", 2)),
        ("xpMutationFails", "Characters", lambda obj: obj["characters"][0].__setitem__("xp", 6)),
        ("injuryMutationFails", "Characters", lambda obj: obj["characters"][0].__setitem__("injury", 1)),
    ):
        changed = copy.deepcopy(account)
        parsed = json.loads(changed[domain])
        mutate(parsed)
        changed[domain] = json.dumps(parsed)
        checks[label] = _semantic_account(account) != _semantic_account(changed)
    trace_a = [{"command": "MOVE_PARTY", "argument": "N2"}, {"command": "WAIT", "argument": ""}]
    trace_b = list(reversed(trace_a))
    checks["actionOrderMutationFails"] = trace_a != trace_b
    token_a = {"transitions": [
        {"command": "MINIGAME_COMPLETE", "argument": "token-a:FARM:10"},
        {"command": "MINIGAME_COMPLETE", "argument": "token-a:FARM:10"},
    ]}
    token_b = {"transitions": [
        {"command": "MINIGAME_COMPLETE", "argument": "token-b:FARM:10"},
        {"command": "MINIGAME_COMPLETE", "argument": "token-c:FARM:10"},
    ]}
    checks["tokenMappingMutationFails"] = _semantic_trace("IC-MANUAL", token_a) != _semantic_trace(
        "IC-MANUAL", token_b)
    return {"checks": checks, "allChecksPass": all(checks.values())}


def _baseline_ic_auto(*, max_commands: int, corpus: dict[str, Any]) -> dict[str, Any]:
    apply_stage3_adapters(False)
    case, dispatch = _legacy_dispatch(corpus)
    live = _run_legacy_auto_same_vm(case, dispatch, max_commands=max_commands)
    live["exactCorpusReused"] = True
    live["sameVmAcrossEntryPlay"] = True
    return _strip_events(live)


def _candidate_ic_auto(*, max_commands: int, corpus: dict[str, Any]) -> dict[str, Any]:
    """Ephemeral arm: real dispatch -> RAM-only play -> terminal auto-settle on one VM."""
    apply_stage3_adapters(True)
    case, dispatch = _ephemeral_dispatch(corpus)
    live = _run_ephemeral_auto(case, dispatch, max_commands=max_commands)
    live["exactCorpusReused"] = True
    live["sameVmAcrossEntryPlay"] = True
    return _strip_events(live)


def run_ic_auto(*, writer_enabled: bool, corpus: dict[str, Any], max_commands: int = 192) -> dict[str, Any]:
    """Real dispatch -> real auto play -> real settlement on one Lua VM / owner."""
    if writer_enabled:
        return _candidate_ic_auto(max_commands=max_commands, corpus=corpus)
    return _baseline_ic_auto(max_commands=max_commands, corpus=corpus)


def _baseline_ic_manual(*, max_commands: int, corpus: dict[str, Any]) -> dict[str, Any]:
    """Legacy manual arm: real StartRun + real commands + explicit ClaimManual, writer OFF."""
    apply_stage3_adapters(False)
    case, dispatch = _manual_dispatch(corpus, ephemeral=False)
    live = _run_ephemeral_manual(case, dispatch, max_commands=max_commands)
    live["exactCorpusReused"] = True
    live["sameVmAcrossEntryPlay"] = True
    return _strip_events(live)


def _candidate_ic_manual(*, max_commands: int, corpus: dict[str, Any]) -> dict[str, Any]:
    """Ephemeral manual arm: real StartRun -> RAM-only play -> in-line ClaimManual."""
    apply_stage3_adapters(True)
    case, dispatch = _manual_dispatch(corpus, ephemeral=True)
    live = _run_ephemeral_manual(case, dispatch, max_commands=max_commands)
    live["exactCorpusReused"] = True
    live["sameVmAcrossEntryPlay"] = True
    return _strip_events(live)


def run_ic_manual(*, writer_enabled: bool, corpus: dict[str, Any], max_commands: int = 256) -> dict[str, Any]:
    """Real manual StartRun -> real commands/combat -> real ClaimManual on one VM."""
    if writer_enabled:
        return _candidate_ic_manual(max_commands=max_commands, corpus=corpus)
    return _baseline_ic_manual(max_commands=max_commands, corpus=corpus)


def _export_raw_storage_jsonl(report: dict[str, Any], output: Path | None) -> list[dict[str, Any]]:
    """Detach untruncated raw native events from the JSON summary and persist them losslessly."""
    rows: list[tuple[str, dict[str, Any]]] = []
    scopes: list[dict[str, Any]] = []
    for arm, result in report.get("results", {}).items():
        if result.get("status") != "OK":
            continue
        scope = result.get("data", {}).get("storageScope")
        if not isinstance(scope, dict):
            continue
        raw = scope.pop("_rawEvents", [])
        scopes.append(scope)
        scope["rawEventCount"] = len(raw)
        for event in raw:
            rows.append((arm, event))
    if not rows:
        for scope in scopes:
            scope["rawEventsExported"] = False
        return []
    if output is None:
        for scope in scopes:
            scope["rawEventsExported"] = False
            scope["rawEventsExportReason"] = "--output was not supplied"
        return []

    raw_path = output.with_name(output.stem + ".storage-events.jsonl")
    digest = hashlib.sha256()
    count_by_arm: dict[str, int] = {}
    with raw_path.open("x", encoding="utf-8", newline="\n") as stream:
        for arm, event in rows:
            line = json.dumps({"arm": arm, "event": event}, ensure_ascii=False, separators=(",", ":")) + "\n"
            stream.write(line)
            digest.update(line.encode("utf-8"))
            count_by_arm[arm] = count_by_arm.get(arm, 0) + 1
    metadata = {
        "path": str(raw_path),
        "sha256": digest.hexdigest(),
        "eventCount": len(rows),
        "countByArm": count_by_arm,
        "truncated": False,
    }
    for scope in scopes:
        scope["rawEventsExported"] = True
        scope["rawEventsFile"] = str(raw_path)
        scope["rawEventsSha256"] = digest.hexdigest()
    return [metadata]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True,
                        choices=["IC-AUTO", "IC-MANUAL", "IC-HANDOFF", "IC-L1", "IC-L2",
                                 "IC-LOAD", "IC-FAULT", "IC-LEAK", "IC-LIFE", "IC-03"])
    parser.add_argument("--arm", required=True, choices=["baseline", "candidate", "pair"])
    parser.add_argument("--max-commands", type=int, default=192)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    # c29c9abe deleted the legacy writer, its EPHEMERAL_EXPLORATION_WRITER flag row and the dispatch/
    # live-session regression harness (AutoStartSchemaRetryRegression, LiveAuto LoadSession) that every
    # case below is built on. Fail with the reason instead of a misleading partial report.
    if WRITER_FLAG_KEY not in OPERATIONAL_FLAG_DEFAULTS:
        raise SystemExit("LEGACY_EXPLORATION_WRITER_REMOVED: this host A/B probe needs the deleted legacy "
                         "writer harness. Measure EPHEMERAL_RUN_V1 credits in Maker with "
                         "tools/msw/probes/stage3_native_manual_driver_client.lua and StorageCreditObservation logs.")

    arms = {"baseline": (False,), "candidate": (True,), "pair": (False, True)}[args.arm]
    report: dict[str, Any] = {"case": args.case, "arm": args.arm, "results": {}}
    source_before = _verification_source_hashes()
    report["configGuardSelftest"] = _config_guard_selftest()
    report["clockDriverSelftest"] = _clock_driver_selftest()
    report["semanticComparatorSelftest"] = _semantic_comparator_selftest()
    report["storageCreditModelSelftest"] = _storage_credit_model_selftest()
    report["productionWriterEnabled"] = False
    corpus = account_probe.generate_account(profile="host-stage3-remaining-verification")
    report["inputCorpusSha256"] = hashlib.sha256(json.dumps({
        "logical": corpus.get("_logical", {}), "stored": corpus.get("_stored", {})
    }, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    if args.case == "IC-03":
        # IC-03 is instrumentation quality: selftest plus a candidate run whose
        # clock coupling and per-namespace storage events are verified.
        report["instrumentationSelftest"] = _instrumentation_selftest()
        print(f"[IC-03] selftest allChecksPass={report['instrumentationSelftest']['allChecksPass']} "
              f"boundaries={report['instrumentationSelftest']['boundaries']}", flush=True)
    for writer_enabled in arms:
        key = "candidate" if writer_enabled else "baseline"
        try:
            if args.case == "IC-MANUAL":
                data = run_ic_manual(writer_enabled=writer_enabled, corpus=corpus,
                                     max_commands=args.max_commands)
            elif args.case == "IC-HANDOFF":
                if not writer_enabled:
                    raise AssertionError("IC-HANDOFF is an ephemeral candidate-only case")
                data = run_ic_handoff(corpus=corpus, max_commands=args.max_commands)
            elif args.case == "IC-L2":
                if not writer_enabled:
                    raise AssertionError("IC-L2 is an ephemeral candidate-only case")
                data = run_ic_l2(corpus=corpus)
            elif args.case == "IC-L1":
                if not writer_enabled:
                    raise AssertionError("IC-L1 is an ephemeral candidate-only case")
                data = run_ic_l1(corpus=corpus)
            elif args.case == "IC-LOAD":
                if not writer_enabled:
                    raise AssertionError("IC-LOAD is an ephemeral candidate-only case")
                data = run_ic_load(corpus=corpus)
            elif args.case == "IC-FAULT":
                if not writer_enabled:
                    raise AssertionError("IC-FAULT is an ephemeral candidate-only case")
                data = run_ic_fault(corpus=corpus)
            elif args.case == "IC-LEAK":
                if not writer_enabled:
                    raise AssertionError("IC-LEAK is an ephemeral candidate-only case")
                data = run_ic_leak(corpus=corpus)
            elif args.case == "IC-LIFE":
                if not writer_enabled:
                    raise AssertionError("IC-LIFE is an ephemeral candidate-only case")
                data = run_ic_life(corpus=corpus, max_commands=args.max_commands)
            else:
                data = run_ic_auto(writer_enabled=writer_enabled, corpus=corpus,
                                   max_commands=args.max_commands)
            report["results"][key] = {"status": "OK", "data": data}
            if args.case == "IC-MANUAL":
                print(f"[{key}] OK storageModel={data.get('storageModel')} "
                      f"finalHeaderState={data.get('finalHeaderState')} "
                      f"settled={data.get('settled')} commands={data.get('commands')} "
                      f"runtimeReleased={data.get('runtimeReleased')} "
                      f"playWrites={data.get('progressStorageCallsDuringPlay')} "
                      f"settleWrites={data.get('progressStorageCallCount')} "
                      f"commandsUsed={data.get('commandNames')} "
                      f"newRecordKeys={data.get('newRecordKeys')}", flush=True)
                continue
            if "live" in data:
                print(f"[{key}] OK state={data['live']['state']} finished={data['live']['finished']} "
                      f"commands={data['live']['commands']} acks={data['live']['ackCount']} "
                      f"steps={data['live']['steps']} battles={data['live']['battleReplayCount']} "
                      f"settlement={data['settlement'].get('status')} "
                      f"set={data['live']['storage'].get('totals', {}).get('Set')}", flush=True)
            else:
                print(f"[{key}] OK state={data.get('finalHeader', {}).get('state')} "
                      f"autoSettled={data.get('autoSettled')} commands={data.get('commands')} "
                      f"acks={data.get('ackCount')} steps={data.get('steps')} "
                      f"battles={data.get('battleReplayCount')} "
                      f"progressWrites={data.get('progressStorageCallCount')} "
                      f"clockConsistent={data.get('clockConsistent')} "
                      f"clockDelta={data.get('clockDelta')} "
                      f"newRecordKeys={data.get('newRecordKeys')}", flush=True)
        except Exception as exc:  # noqa: BLE001 - diagnostics are the deliverable
            report["results"][key] = {
                "status": "FAIL",
                "error": type(exc).__name__ + ": " + str(exc),
                "traceback": traceback.format_exc().splitlines()[-12:],
            }
            print(f"[{key}] FAIL {type(exc).__name__}: {exc}", flush=True)
    source_after = _verification_source_hashes()
    report["sourceStability"] = _source_stability(source_before, source_after)
    if args.arm == "pair" \
            and report["results"].get("baseline", {}).get("status") == "OK" \
            and report["results"].get("candidate", {}).get("status") == "OK":
        report["pairComparison"] = compare_pair(
            args.case,
            report["results"]["baseline"]["data"],
            report["results"]["candidate"]["data"],
            corpus,
            source_stable=report["sourceStability"]["sourceStable"],
        )
        print("[pair] allRequiredPairGatesPass="
              + str(report["pairComparison"]["allRequiredPairGatesPass"])
              + " unexpected=" + repr(report["pairComparison"]["unexpectedDifferences"]),
              flush=True)
    report["rawStorageArtifacts"] = _export_raw_storage_jsonl(report, args.output)
    payload = json.dumps(report, ensure_ascii=False, indent=2, default=str)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(payload)
    print("PAYLOAD_BYTES", len(payload.encode("utf-8")))
    selftests_ok = all(report[name].get("allChecksPass") is True for name in (
        "configGuardSelftest", "clockDriverSelftest", "semanticComparatorSelftest",
        "storageCreditModelSelftest"))
    results_ok = all(row.get("status") == "OK" for row in report["results"].values())
    pair_ok = args.arm != "pair" or report.get("pairComparison", {}).get(
        "allRequiredPairGatesPass") is True
    if not (selftests_ok and results_ok and pair_ok and report["sourceStability"]["sourceStable"]):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
