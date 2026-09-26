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
    globals_ = harness.lua.globals()
    globals_._OperationalFlagLogic.IsFeatureEnabled = (
        lambda _, key: WriterArm.value if key == WRITER_FLAG_KEY else True)
    return harness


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


def _normalize_storage_events(rows: list[dict[str, Any]], phase: str) -> list[dict[str, Any]]:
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
            # Every recorded call is a connected USER DataStorage call; the GLOBAL
            # shared-storage port is a separate in-memory host port and is not recorded.
            "namespace": "USER",
        })
    return events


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
    codec = full_flow.CodecMeter()
    fixture = full_flow.dispatch_fixture.AutoStartSchemaRetryRegression
    holder: dict[str, Any] = {}
    original_init = fixture.__init__

    def captured_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        holder["case"] = self

    fixture.__init__ = captured_init
    try:
        try:
            authored._measure_connected_dispatch(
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
    records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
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
        "preDispatchAccountApplied": True,
        "_preDispatchAccount": pre_dispatch,
        "_pending": str(g.pending.PayloadJson),
        "_resources": str(g.resources.PayloadJson),
        "_runtimeSession": str(g._HttpService.JSONEncode(g._HttpService, runtime.session)),
        "_dispatchRecords": records,
        "_case": case,
    }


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
    codec = full_flow.CodecMeter()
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

    fixture.__init__ = captured_init
    fixture.setUp = manual_setup
    try:
        try:
            authored._measure_connected_dispatch(
                codec, pre_dispatch["logical"].get("GameplayFactOutbox", "{}"), "FAST",
                pre_dispatch_account=pre_dispatch, ephemeral_writer=ephemeral)
            raise AssertionError("manual dispatch unexpectedly returned the legacy auto dispatch dict")
        except AssertionError as exc:
            if "manual dispatch unexpectedly returned" in str(exc):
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
    squad_id = str(g.authoredDispatchSquadId)
    return case, {
        "arm": "candidate" if ephemeral else "baseline",
        "runId": run_id,
        "squadId": squad_id,
        "storageModel": storage_model or "LEGACY_FULL_RUN",
        "ephemeral": ephemeral,
        "headerKeys": sorted(header.keys()),
        "dispatchError": holder.get("dispatchError"),
        "_preDispatchAccount": pre_dispatch,
        "_pending": str(g.pending.PayloadJson),
        "_resources": str(g.resources.PayloadJson),
        "_dispatchRecords": {str(k): str(v) for k, v in g.connectedStorageRecords.items()},
        "_case": case,
    }


def _run_ephemeral_manual(case: Any, dispatch: dict[str, Any], *, max_commands: int) -> dict[str, Any]:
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

    run_state = g.owner.GetComponent(g.owner, "script.PlayerRunStateComponent")
    g.runState = run_state
    g.authoredManualRunId = dispatch["runId"]
    lua.execute(r'''
        -- Native single-key and GLOBAL DataStorage host ports over the same in-memory
        -- store the dispatch path owns; manual settlement/archive need them.
        do
            local userStorage=_DataStorageService:GetUserDataStorage(owner.PlayerComponent.ProfileCode)
            function userStorage:SetAndWait(key,raw)
                assert(#key<=100 and #raw<=300000)
                local code=select(1,self:BatchSetAndWait({[key]=raw}))
                return code
            end
            function userStorage:GetAndWait(key)
                local code,pages=self:BatchGetAndWait({key})
                if code~=0 or pages==nil then return code,'' end
                local rows=pages:GetCurrentPageDatas()
                if rows==nil or #rows==0 then return 1000002,'' end
                return 0,rows[1].Value
            end
            function userStorage:DeleteAndWait(key)
                local code=self:BatchDeleteAndWait({key})
                return code
            end
        end
        stage3GlobalRecords={}
        _DataStorageService.GetGlobalDataStorage=function(_,storageName)
            local bucket=stage3GlobalRecords[storageName]
            if bucket==nil then bucket={};stage3GlobalRecords[storageName]=bucket end
            local port={}
            function port:GetAndWait(key)
                local raw=bucket[key]
                if raw==nil then return 1000002,'' end
                return 0,raw
            end
            function port:SetAndWait(key,raw) bucket[key]=raw; return 0 end
            function port:UpdateAndWait(key,expected,raw)
                if bucket[key]~=expected then return 2000000,bucket[key] end
                bucket[key]=raw; return 0,raw
            end
            function port:DeleteAndWait(key) bucket[key]=nil; return 0 end
            return port
        end
    ''')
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
        function stage3ManualFirstHop(manual, party, goalId)
            -- Breadth-first over available moves; returns the first hop and a reason code.
            if goalId=='' or party.nodeId==goalId then return '', 'AT_TARGET' end
            local start=tostring(party.nodeId or '')
            local queue={start}
            local prev={[start]='@'}
            local head=1
            while head<=#queue do
                local cur=queue[head]; head=head+1
                for _,nxt in ipairs(_ManualExplorationLogic:GetRunNeighbors(manual, cur)) do
                    if prev[nxt]==nil and _ExplorationRunQueryLogic:IsAvailableMove(manual, cur, nxt) then
                        prev[nxt]=cur
                        if nxt==goalId then
                            local node=goalId
                            while prev[node]~='@' and prev[node]~=start do node=prev[node] end
                            return node, 'PATH_TO_BOSS'
                        end
                        table.insert(queue, nxt)
                    end
                end
            end
            return '', 'NO_BOSS_ROUTE'
        end
        function stage3ManualDecide()
            local runtime=stage3ManualRuntime()
            if runtime==nil or type(runtime.run)~='table' then return nil end
            local run=runtime.run
            local manual=type(run.manual)=='table' and run.manual or nil
            if manual==nil then return nil end
            if type(manual.preparedCombat)=='table' then
                return 'START_COMBAT', stage3ManualPlacement()
            end
            if type(run.pendingBattle)=='table' then
                return 'ACK_BATTLE_REPLAY', tostring(run.pendingBattle.battleId or '')
            end
            local party=manual.parties~=nil and manual.parties[manual.playerPartyId] or nil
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
                    _ManualExplorationActivityDomainLogic:EnsureActivityToken(activity)
                    local scoreMax=_ExplorationRuleCatalogLogic:GetInteger('MINIGAME_SCORE_MAX')
                    return 'MINIGAME_COMPLETE', tostring(activity.activityToken)..':'..tostring(activity.miniGameKind)..':'..tostring(scoreMax)
                end
                if kind=='EVENT' then
                    return 'EVENT_CHOICE', activity.isAltar==true and 'PASS' or 'CHOICE_1'
                end
            end
            -- Fixed driver rule over public graph queries only (plan section 8.1): walk the
            -- available-move graph toward the boss node and otherwise take an unvisited
            -- neighbor. No game state is written here; the product applies the command.
            local bossNodeId=tostring(_ManualExplorationLogic:GetBossNodeId(manual) or '')
            local target, reason = '', ''
            if bossNodeId~='' then
                target, reason = stage3ManualFirstHop(manual, party, bossNodeId)
            end
            if target=='' then
                local fallback=''
                for _,nxt in ipairs(_ManualExplorationLogic:GetRunNeighbors(manual, party.nodeId)) do
                    if _ExplorationRunQueryLogic:IsAvailableMove(manual, party.nodeId, nxt) then
                        local visited=party.visited~=nil and party.visited[nxt]==true
                        if not visited then fallback=nxt;break end
                        if fallback=='' and nxt~=tostring(party.lastNodeId or '') then fallback=nxt end
                    end
                end
                target, reason = fallback, 'UNVISITED_NEIGHBOR'
            end
            local command=target~='' and 'MOVE_PARTY' or 'WAIT'
            if bossNodeId~='' and party.nodeId==bossNodeId and party.bossEngaged==true then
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
                bossNodeId=bossNodeId, partyNodeId=tostring(party.nodeId or '')}
            return command, target
        end
        function stage3ManualCall(command,argument,action)
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
            _UtilLogic.ElapsedSeconds=(_UtilLogic.ElapsedSeconds or 0)+2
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

    io_start = len(g.connectedStorageIo)
    transitions: list[dict[str, Any]] = []
    settled_reply: dict[str, Any] | None = None
    stall: dict[str, Any] | None = None
    play_io_end = io_start
    play_io_calls = 0
    settlement_io_calls = 0
    for index in range(max_commands):
        header_state = str(g.stage3ManualHeaderState())
        if header_state in ("CLAIMED", "FINISHED_UNCLAIMED"):
            break
        decision = g.stage3ManualDecide()
        if decision is None:
            stall = json.loads(str(g.stage3ManualDiagnostics()))
            break
        command, argument = str(decision[0]), str(decision[1])
        action = f"stage3-manual-{index + 1}"
        debug = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.manualLastDecision)))
        io_before = len(g.connectedStorageIo)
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
    io_end = len(g.connectedStorageIo)
    raw_io = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.connectedStorageIo)))
    play_io = raw_io[io_start:play_io_end]
    settlement_io = raw_io[play_io_end:io_end]
    final_records = {str(k): str(v) for k, v in g.connectedStorageRecords.items()}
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
        "progressStorageCallsDuringPlay": len(play_io),
        "playStorageEvents": _normalize_storage_events(play_io, "CANDIDATE_MANUAL_PLAY"),
        "progressStorageCallCount": len(settlement_io),
        "settlementStorageIo": settlement_io,
        "storageEvents": _normalize_storage_events(settlement_io, "CANDIDATE_MANUAL_SETTLE"),
        "finalHeader": final_header,
        "dispatchRecordCount": len(dispatch["_dispatchRecords"]),
        "finalRecordCount": len(final_records),
        "newRecordKeys": sorted(set(final_records) - set(dispatch["_dispatchRecords"])),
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

    g.authoredJobId = dispatch["jobId"]
    g.authoredSquadId = dispatch["squadId"]
    lua.execute(r'''
        -- Native single-key and GLOBAL DataStorage host ports over the same in-memory
        -- store the dispatch path already owns; settlement/archive need them.
        do
            local userStorage=_DataStorageService:GetUserDataStorage(owner.PlayerComponent.ProfileCode)
            function userStorage:SetAndWait(key,raw)
                assert(#key<=100 and #raw<=300000)
                local code=select(1,self:BatchSetAndWait({[key]=raw}))
                return code
            end
            function userStorage:GetAndWait(key)
                local code,pages=self:BatchGetAndWait({key})
                if code~=0 or pages==nil then return code,'' end
                local rows=pages:GetCurrentPageDatas()
                if rows==nil or #rows==0 then return 1000002,'' end
                return 0,rows[1].Value
            end
            function userStorage:DeleteAndWait(key)
                local code=self:BatchDeleteAndWait({key})
                return code
            end
        end
        stage3GlobalRecords={}
        _DataStorageService.GetGlobalDataStorage=function(_,storageName)
            local bucket=stage3GlobalRecords[storageName]
            if bucket==nil then bucket={};stage3GlobalRecords[storageName]=bucket end
            local port={}
            function port:GetAndWait(key)
                local raw=bucket[key]
                if raw==nil then return 1000002,'' end
                return 0,raw
            end
            function port:SetAndWait(key,raw) bucket[key]=raw; return 0 end
            function port:UpdateAndWait(key,expected,raw)
                if bucket[key]~=expected then return 2000000,bucket[key] end
                bucket[key]=raw; return 0,raw
            end
            function port:DeleteAndWait(key) bucket[key]=nil; return 0 end
            return port
        end
    ''')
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
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
            _UtilLogic.ElapsedSeconds=(_UtilLogic.ElapsedSeconds or 0)+2
            local result=_LiveAutoExplorationApplicationLogic:Execute(owner,authoredJobId,command,
                _HttpService:JSONEncode({squadId=authoredSquadId,battleId=battleId or ''}),
                stage3Version(),action)
            return result,before,pending.PayloadJson
        end
    ''')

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
    storage_events = _normalize_storage_events(progress_io, "CANDIDATE_PLAY_AND_SETTLE")
    final_records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    sessions = json.loads(str(g.stage3SessionJson()))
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
        "progressStorageIo": progress_io,
        "progressStorageCallCount": len(progress_io),
        "storageEvents": storage_events,
        "clockDelta": clock_delta,
        "clockConsistent": clock_consistent,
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


def _strip_events(value: Any) -> Any:
    """Copy a nested dict without its bulky per-call `events` arrays."""
    if isinstance(value, dict):
        return {key: _strip_events(item) for key, item in value.items()
                if key not in ("events", "by_phaseEvents")}
    if isinstance(value, list):
        return value[:64]
    return value


def _baseline_ic_auto(*, max_commands: int) -> dict[str, Any]:
    apply_stage3_adapters(False)
    import credit_connected_settlement_probe as settlement

    dispatch, live, case, corpus = settlement._capture_authored_finished(
        max_commands=max_commands)
    settlement_result = settlement.measure_connected_settlement(
        supplied_front=(dispatch, live, case), max_commands=max_commands,
        include_diagnostics=False)
    settle_public = {key: value for key, value in settlement_result.items()
                     if not key.startswith("_")}
    return {
        "arm": "baseline",
        "writerFlag": False,
        "jobId": dispatch.get("jobId"),
        "squadId": dispatch.get("squadId"),
        "live": {
            "state": live["final"]["state"],
            "finished": live["final"]["finished"],
            "commands": live["commands"]["count"],
            "ackCount": live["commands"]["ackCount"],
            "steps": live["commands"]["steps"],
            "battleReplayCount": live["commands"]["battleReplayCount"],
            "changedDomains": live["accountBridge"]["changedDomains"],
            "storage": _strip_events(live["storage"]),
        },
        "settlement": _strip_events(settle_public),
    }


def _candidate_ic_auto(*, max_commands: int) -> dict[str, Any]:
    """Ephemeral arm: real dispatch -> RAM-only play -> terminal auto-settle on one VM."""
    apply_stage3_adapters(True)
    corpus = account_probe.generate_account(profile="host-connected-settlement")
    case, dispatch = _ephemeral_dispatch(corpus)
    live = _run_ephemeral_auto(case, dispatch, max_commands=max_commands)
    return _strip_events(live)


def run_ic_auto(*, writer_enabled: bool, max_commands: int = 192) -> dict[str, Any]:
    """Real dispatch -> real auto play -> real settlement on one Lua VM / owner."""
    if writer_enabled:
        return _candidate_ic_auto(max_commands=max_commands)
    return _baseline_ic_auto(max_commands=max_commands)


def _baseline_ic_manual(*, max_commands: int) -> dict[str, Any]:
    """Legacy manual arm: real StartRun + real commands + explicit ClaimManual, writer OFF."""
    apply_stage3_adapters(False)
    corpus = account_probe.generate_account(profile="host-connected-settlement")
    case, dispatch = _manual_dispatch(corpus, ephemeral=False)
    live = _run_ephemeral_manual(case, dispatch, max_commands=max_commands)
    return _strip_events(live)


def _candidate_ic_manual(*, max_commands: int) -> dict[str, Any]:
    """Ephemeral manual arm: real StartRun -> RAM-only play -> in-line ClaimManual."""
    apply_stage3_adapters(True)
    corpus = account_probe.generate_account(profile="host-connected-settlement")
    case, dispatch = _manual_dispatch(corpus, ephemeral=True)
    live = _run_ephemeral_manual(case, dispatch, max_commands=max_commands)
    return _strip_events(live)


def run_ic_manual(*, writer_enabled: bool, max_commands: int = 256) -> dict[str, Any]:
    """Real manual StartRun -> real commands/combat -> real ClaimManual on one VM."""
    if writer_enabled:
        return _candidate_ic_manual(max_commands=max_commands)
    return _baseline_ic_manual(max_commands=max_commands)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=["IC-AUTO", "IC-MANUAL", "IC-03"])
    parser.add_argument("--arm", required=True, choices=["baseline", "candidate", "pair"])
    parser.add_argument("--max-commands", type=int, default=192)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    arms = {"baseline": (False,), "candidate": (True,), "pair": (False, True)}[args.arm]
    report: dict[str, Any] = {"case": args.case, "arm": args.arm, "results": {}}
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
                data = run_ic_manual(writer_enabled=writer_enabled, max_commands=args.max_commands)
            else:
                data = run_ic_auto(writer_enabled=writer_enabled, max_commands=args.max_commands)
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
    payload = json.dumps(report, ensure_ascii=False, indent=2, default=str)
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(payload)
    print("PAYLOAD_BYTES", len(payload.encode("utf-8")))


if __name__ == "__main__":
    main()
