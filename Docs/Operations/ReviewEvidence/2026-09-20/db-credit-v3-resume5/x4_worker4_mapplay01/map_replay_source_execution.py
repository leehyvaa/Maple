"""Evidence-only completed-map replay execution from the exact current02 durable witnesses.

The script regenerates only the deterministic dispatch archive needed by ClaimAuto,
then restores the exact source-produced PendingJobs96 owner record and external Main96
checkpoint. Product ClaimAuto creates the completed replay/public payload. The same
payload is then driven through the authored client replay methods at 1x/2x/4x and a
1->4->2 source-cycle scenario. Native Maker rendering/network/DataStorage are explicit
host ports and are never claimed by this evidence.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "tools/msw/mlua_test_harness.py").is_file())
sys.path[:0] = [str(ROOT / "tools/msw"), str(ROOT / "tools/msw/probes")]

from mlua_test_harness import create_harness  # noqa: E402
import credit_authored_exploration_flow_probe as authored  # noqa: E402
import credit_connected_bootstrap_probe as bootstrap  # noqa: E402
import credit_connected_settlement_probe as settlement_probe  # noqa: E402
import credit_exploration_cycle_probe as cycle_probe  # noqa: E402
import credit_full_flow_probe as full_flow  # noqa: E402


INPUT_DIR = HERE.parent / "x4_noncombat_current02"
MAIN96 = INPUT_DIR / "external_stored_main_96.json"
PENDING96 = INPUT_DIR / "external_stored_pendingjobs_96.json"
OUT = HERE / "map_replay_source_execution_result.json"

EXPECTED = {
    "RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua":
        "f55ae8e5bfd51bdef186334a8261af2074ac65c577b7b497c84ed1ed85fa4185",
    "RootDesk/MyDesk/Exploration/UI/ManualExplorationRequestPollSupportLogic.mlua":
        "fb26468d4d91648ca4504c40283c204455a8dcd9f6de8c0cd4b8718775907357",
    "RootDesk/MyDesk/Exploration/UI/ManualExplorationEventPresentationSupportLogic.mlua":
        "bb43a39dfef15b206dde07c37316050f0517634e1ce32f5f8a730d20af210ef7",
    "RootDesk/MyDesk/Exploration/Application/ExplorationSettlementApplicationLogic.mlua":
        "0f77ef72840c36b7496e16ea955f49eae6abcfa486f84fa67034007d548357c0",
    "RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua":
        "cc31e4a01674092bc196c9509a34d184ef20bbb3fce12b1adc2f10ad5e7fc52a",
    "RootDesk/MyDesk/Shared/Storage/AutoSnapshotRetentionLogic.mlua":
        "efa5415727c9e31c0a49125e2c68daaa65e7d671649107e586637d4edc939036",
    str(MAIN96.relative_to(ROOT)).replace("\\", "/"):
        "d0e1fbdf2672322565537ba2904f052afa22318740464d9c932a339c6097b4d0",
    str(PENDING96.relative_to(ROOT)).replace("\\", "/"):
        "3e38fd71ed8eb6206b89d8c426b775657098468c5671f047915d20c7c92a4c80",
}


def sha_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def sha_text(raw: str) -> str:
    return sha_bytes(raw.encode("utf-8"))


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def guard_inputs() -> dict[str, str]:
    observed: dict[str, str] = {}
    for relative, expected in EXPECTED.items():
        path = ROOT / relative
        digest = sha_bytes(path.read_bytes())
        if digest != expected:
            raise AssertionError(f"guard drift: {relative} {digest} != {expected}")
        observed[relative] = digest
    return observed


def replay_catalog_walk_seconds() -> float:
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv"
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = {row["ruleId"]: row for row in csv.DictReader(handle) if row["enabled"] == "true"}
    value = float(rows["WALK_RETURN_SECONDS"]["value"])
    if value <= 0:
        raise AssertionError("WALK_RETURN_SECONDS is not positive")
    return value


def exact_finished_inputs(codec: full_flow.CodecMeter) -> tuple[str, str, dict[str, Any], dict[str, Any]]:
    main_stored = MAIN96.read_text(encoding="utf-8")
    pending_stored = PENDING96.read_text(encoding="utf-8")
    main_logical = codec.decode("ActiveRun", main_stored)
    pending_logical = codec.decode("PendingJobs", pending_stored)
    session = json.loads(main_logical)
    pending = json.loads(pending_logical)
    jobs = [value for key, value in pending.get("jobs", {}).items()
            if key != "schemaVersion" and isinstance(value, dict)]
    if len(jobs) != 1:
        raise AssertionError("exact PendingJobs96 must contain exactly one product job")
    job = jobs[0]
    reference = job.get("liveCheckpoint") or {}
    if job.get("state") != "CLAIMABLE" or job.get("liveAuto") is not True:
        raise AssertionError("exact PendingJobs96 is not the source-produced live CLAIMABLE boundary")
    if session.get("finished") is not True or session.get("jobId") != job.get("jobId"):
        raise AssertionError("exact Main96 does not match the CLAIMABLE job")
    if int(reference.get("count", 0)) != 1 or int(reference.get("bytes", 0)) != len(main_stored.encode("utf-8")):
        raise AssertionError("exact Main96/reference shape changed")
    if len((session.get("run") or {}).get("autoBattleReplays") or []) != 0:
        raise AssertionError("noncombat current02 witness unexpectedly contains a battle replay")
    return main_stored, pending_stored, session, pending


def deterministic_dispatch() -> tuple[dict[str, Any], dict[str, Any]]:
    profile = "host-connected-lifecycle"
    initial_case = bootstrap.bootstrap_case(profile=profile)
    g = initial_case.lua.globals()
    context = {
        "utcMs": int(g.DateTime.UtcNow.Elapsed),
        "elapsedSeconds": float(g._UtilLogic.ElapsedSeconds),
        "guidNamespace": "b4235f15-735a-5c99-9c5c-f04ecea08418",
        "guidCounter": 0,
    }
    authored._install_connected_engine_context(initial_case, context)
    initial = bootstrap.load_once(initial_case)
    if not initial["requestReady"] or initial["hydratedDomainCount"] != 13 or initial["dirtyAfterLogin"]:
        raise AssertionError("deterministic current account bootstrap changed")
    authored._capture_connected_engine_context(initial_case, context)
    corpus = {
        "logical": dict(initial["_logical"]),
        "stored": {row["key"]: initial["_stored"][row["key"]] for row in initial_case.descriptors},
    }
    codec = full_flow.CodecMeter()
    dispatch = authored._measure_connected_dispatch(
        codec, corpus["logical"]["GameplayFactOutbox"], "BOSS",
        pre_dispatch_account=corpus, engine_context=context,
        request_action_id="actual-lifecycle-dispatch",
        pre_dispatch_records=initial["_stored"], initial_stores=initial["_stores"])
    if dispatch.get("preDispatchAccountApplied") is not True:
        raise AssertionError("deterministic dispatch did not apply the actual 13-domain account")
    return dispatch, context


def build_exact_finished_case(dispatch: dict[str, Any], context: dict[str, Any],
                              codec: full_flow.CodecMeter, main_stored: str,
                              pending_stored: str, session: dict[str, Any],
                              pending: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    jobs = [value for key, value in pending["jobs"].items()
            if key != "schemaVersion" and isinstance(value, dict)]
    job = jobs[0]
    fresh_pending = json.loads(dispatch["_pending"])
    fresh_job = fresh_pending["jobs"]["AUTO:" + dispatch["squadId"]]
    if dispatch["squadId"] != job["squadId"]:
        raise AssertionError("current dispatch squad differs from exact current02 squad")
    # The host producer changed after current02 and now consumes a different GUID count before
    # dispatch. Its current job id/storage key therefore differ. Only use its actual frozen
    # archive when all gameplay-defining dispatch inputs remain identical; settlement metadata
    # below is rebound to the exact source-produced job solely so the current product ClaimAuto
    # can read the exact Main96/PendingJobs96 boundary.
    gameplay_fields = ("directive", "dungeonId", "dungeonGrade", "dungeonTheme", "nodeMapId",
                       "rewardMode", "squadId", "seed")
    mismatched = [field for field in gameplay_fields if fresh_job.get(field) != job.get(field)]
    if mismatched:
        raise AssertionError("current regenerated dispatch gameplay input differs: " + repr(mismatched))
    if list((fresh_job.get("snapshot") or {}).get("memberIds") or []) != list((job.get("snapshot") or {}).get("memberIds") or []):
        raise AssertionError("current regenerated dispatch member snapshot differs")
    try:
        frozen = json.loads(dispatch["_dispatchArchive"])
    except json.JSONDecodeError as exc:
        raise AssertionError("current regenerated dispatch archive is not JSON") from exc
    if frozen.get("seed") not in (None, job.get("seed")):
        raise AssertionError("current regenerated dispatch archive seed differs")

    case = cycle_probe.prepare_cycle([], initial_session=session, baseline=False, inline=False)
    full_flow.configure_active_run_v5(case, False)
    full_flow.configure_active_run_packed_8191(case, False)

    # Advance only the deterministic host clock to the actual persisted final AUTO_STEP boundary.
    final_utc = int(job.get("nextStepUtcMs", 0)) - 1000
    if final_utc <= int(context["utcMs"]):
        raise AssertionError("exact final source clock did not advance past dispatch")
    delta_seconds = (final_utc - int(context["utcMs"])) / 1000.0
    context["utcMs"] = final_utc
    context["elapsedSeconds"] = float(context["elapsedSeconds"]) + delta_seconds
    authored._install_connected_engine_context(case, context)
    authored._restore_authored_scheduler(case)
    account_bridge = authored._prepare_account_components(case, dispatch["_preDispatchAccount"])
    if account_bridge["squadId"] != dispatch["squadId"]:
        raise AssertionError("finished account bridge changed squad identity")

    lua, g = case.lua, case.lua.globals()
    pending_logical = codec.decode("PendingJobs", pending_stored)
    reference = job["liveCheckpoint"]
    checkpoint_key = reference["prefix"] + ":1"
    g.exactPendingLogical = pending_logical
    g.exactPendingStored = pending_stored
    g.exactMainStored = main_stored
    g.exactCheckpointKey = checkpoint_key
    g.dispatchResourcesLogical = dispatch["_resources"]
    g.dispatchRecords = lua.table_from(dispatch["_checkpointRecords"], recursive=True)
    lua.execute(r'''
        cycleRecords={}
        for key,value in pairs(dispatchRecords) do cycleRecords[key]=value end
        cycleRecords.PendingJobs=exactPendingStored
        cycleRecords[exactCheckpointKey]=exactMainStored
        pending:RestorePayload(exactPendingLogical);pending._T={}
        resources:RestorePayload(dispatchResourcesLogical)
        cycleIo={};cycleArchiveValues={};cyclePhase='EXACT_CURRENT02_FINISHED_INPUT'
    ''')
    if str(g.pending.PayloadJson) != pending_logical:
        raise AssertionError("PendingJobs96 logical body changed during exact restore")

    domain_payloads: dict[str, str] = {}
    for descriptor in case.descriptors:
        domain = descriptor["key"]
        component = g.owner.GetComponent(g.owner, descriptor["componentType"])
        if component is None or component.PayloadJson is None:
            raise AssertionError("finished account component missing: " + domain)
        domain_payloads[domain] = str(component.PayloadJson)
    settlement_names = {
        "PlayerCore", "Characters", "Resources", "Inventory", "PendingJobs",
        "RunHistory", "GameplayFactOutbox",
    }
    live = {
        "final": {"state": job["state"], "finished": bool(session.get("finished"))},
        "jobId": job["jobId"], "squadId": job["squadId"], "_job": job,
        "_pending": pending_logical, "_resources": dispatch["_resources"],
        "_session": canonical(session),
        "_checkpointRecords": {checkpoint_key: main_stored},
        "_settlementDomains": {key: domain_payloads[key] for key in settlement_names},
        "_actualDomainPayloads": domain_payloads, "_case": case,
    }
    dispatch["jobId"] = job["jobId"]
    dispatch["squadId"] = job["squadId"]
    dispatch["_currentProducerIdentityReboundToExactWitness"] = True
    return case, live


def source_projected_payload() -> tuple[str, dict[str, Any]]:
    codec = full_flow.CodecMeter()
    main_stored, pending_stored, session, pending = exact_finished_inputs(codec)
    dispatch, context = deterministic_dispatch()
    case, live = build_exact_finished_case(
        dispatch, context, codec, main_stored, pending_stored, session, pending)
    report = settlement_probe.measure_connected_settlement(
        supplied_front=(dispatch, live, case), include_diagnostics=False)
    if report.get("status") != "OK":
        raise AssertionError("actual source ClaimAuto failed: " + canonical({
            "status": report.get("status"), "code": report.get("code")}))
    response = report["_successResponse"]
    payload_json = str(response.get("payloadJson", ""))
    payload = json.loads(payload_json)
    job = payload.get("job") or {}
    replay = (job.get("result") or {}).get("replay")
    if not isinstance(replay, dict) or not isinstance(replay.get("graph"), dict):
        raise AssertionError("actual ClaimAuto public projection omitted the completed replay")
    if len(replay.get("battleReplays") or []) != 0:
        raise AssertionError("noncombat source projection unexpectedly gained battle replay data")
    archive = report["_retainedArchive"]
    if archive.get("replay") != replay:
        raise AssertionError("public projected replay differs from source-retained archive replay")
    claim_events = report["storage"]["events"]
    ack_events = report["ack"]["events"]
    meta = {
        "payloadSha256": sha_text(payload_json),
        "payloadBytes": len(payload_json.encode("utf-8")),
        "archiveSha256": sha_text(canonical(archive)),
        "archiveReplaySha256": sha_text(canonical(replay)),
        "rawDecisionTraceCount": len(replay.get("decisionTrace") or []),
        "battleReplayCount": len(replay.get("battleReplays") or []),
        "sourceSessionDecisionTraceCount": len(session.get("run", {}).get("decisionTrace") or []),
        "settlementStorageAttemptedCalls": len(claim_events),
        "ackStorageAttemptedCalls": len(ack_events),
        "nativeDataStorageExecuted": False,
        "publicProjectionMethod": "ExplorationSettlementApplicationLogic.ClaimAutoFinalizeResponse -> PendingJobComponent.ProjectAutoJobForClient(includeReplay=true)",
    }
    return payload_json, meta


def map_scenario(payload_json: str, name: str, target_speed: int,
                 switch: bool = False) -> dict[str, Any]:
    h = create_harness()
    manual = h.load_class("ManualExplorationUILogic", {
        "OpenAutoReplay", "BeginAutoReplayViewing", "SetAutoReplayControlsEnabled",
        "StartAutoReplayTimer", "StopAutoReplayTimer", "AdvanceAutoReplay",
        "CycleAutoReplaySpeed", "ContextAction2", "FinishAutoReplay",
    })
    request = h.load_class("ManualExplorationRequestPollSupportLogic", {
        "RegisterView", "GetRegisteredView", "ParseReplayPartyNumber", "IsPlayerAutoReplayRow",
        "BuildAutoReplayTrace", "BuildAutoReplayRivalParties", "BuildAutoReplayMemberHud",
        "BuildAutoReplayObserverResources", "ApplyAutoReplayMemberHp", "SupportOpenAutoReplay",
        "SupportAdvanceAutoReplay", "SupportAutoReplayLabel",
    })
    events = h.load_class("ManualExplorationEventPresentationSupportLogic", {
        "RegisterView", "GetRegisteredView", "SupportSetAutoReplayControlsEnabled",
        "SupportStopAutoReplayTimer", "SupportStartAutoReplayTimer",
    })
    catalog = h.load_class("ManualExplorationPresentationCatalogLogic", {"GetSharedWalkReturnSeconds"})
    lua, g = h.lua, h.lua.globals()
    walk_seconds = replay_catalog_walk_seconds()
    g.hostPayloadJson = payload_json
    g.hostWalkSeconds = walk_seconds

    # Explicit engine/UI/network/storage ports. Product replay source owns all state changes.
    lua.execute(r'''
        hostNow=0;hostTimerSerial=0;hostTimers={};hostTrace={};hostNavigations={}
        hostRpcAttempts={};hostDataStorageAttempts={};hostRenderCalls=0;hostHudCalls=0
        function record(kind,detail)
            table.insert(hostTrace,{ordinal=#hostTrace+1,at=hostNow,kind=kind,detail=detail or ''})
        end
        _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
        _FixedPointMathLogic={BasisPointsFull=function()return 10000 end,
            BasisPointsPerPercent=function()return 100 end}
        _AvatarEquipmentAppearanceLogic={ResolveAppearance=function(_,snapshot)
            return {schemaVersion=1,hostVisualPort=true}
        end}
        _PartyStatusHudUILogic={PresentManual=function()hostHudCalls=hostHudCalls+1 end}
        _ExpeditionPresentationRuleCatalogLogic={GetNumber=function(_,key)
            assert(key=='WALK_RETURN_SECONDS');return hostWalkSeconds
        end}
        function _ManualExplorationPresentationCatalogLogic:EnsureLoaded() return true end
        _UIScreenStateLogic={Navigate=function(_,screen,payload)
            table.insert(hostNavigations,{screen=screen,payloadSha=payload and tostring(#payload) or '0'})
            record('NAVIGATE',screen)
        end}
        _TimerService={}
        function _TimerService:SetTimerRepeat(callback,interval,initial)
            hostTimerSerial=hostTimerSerial+1
            hostTimers[hostTimerSerial]={id=hostTimerSerial,callback=callback,interval=interval,
                due=hostNow+initial,active=true}
            record('TIMER_SET',string.format('%.9f',interval))
            return hostTimerSerial
        end
        function _TimerService:ClearTimer(id)
            if hostTimers[id]~=nil then hostTimers[id].active=false end
            record('TIMER_CLEAR',tostring(id))
        end
        _DataStorageService=setmetatable({}, {__index=function(_,key)
            return function(...)
                table.insert(hostDataStorageAttempts,{method=key});error('map replay attempted DataStorage '..key)
            end
        end})
        _GameRequestBridgeExplorationLogic=setmetatable({}, {__index=function(_,key)
            return function(...)
                table.insert(hostRpcAttempts,{method=key});error('map replay attempted RPC '..key)
            end
        end})
        function fireNextTimer()
            local selected=nil
            for _,timer in pairs(hostTimers) do
                if timer.active and (selected==nil or timer.due<selected.due or
                    (timer.due==selected.due and timer.id<selected.id)) then selected=timer end
            end
            if selected==nil then return false end
            hostNow=selected.due
            record('TIMER_FIRE',tostring(selected.id))
            -- Engine host binding supplies the registered view as self for the mLua method callback.
            selected.callback(_ManualExplorationUILogic)
            if selected.active then selected.due=hostNow+selected.interval end
            return true
        end
    ''')

    # UI/entity methods intentionally terminate at render ports; timer/speed/advance/finish stay authored.
    lua.execute(r'''
        local view=_ManualExplorationUILogic
        view.ScreenRoot={Enable=false};view.CloseButton={Entity={Enable=true}}
        view.ActivityRoot={Enable=false};view.EventRoot={Enable=false};view.EncounterRoot={Enable=false}
        local function button() return {Enable=false,Entity={TextGUIRendererComponent={Text=''}}} end
        view.Action1Button=button();view.Action2Button=button();view.EscapeButton=button();view.InventoryButton=button()
        view.StatusText={Text=''};view.AutoReplayTimerId=0;view.AutoReplaySpeed=1
        view.SelectedDungeonId='';view.SelectedDungeonName='';view.SelectedSquadId=''
        function view:SetRunInteractionEnabled(value) record('INTERACTION',tostring(value)) end
        function view:ClearPresentationTimers() record('CLEAR_PRESENTATION','') end
        function view:ClearPollTimer() record('CLEAR_POLL','') end
        function view:EnsureAutoReplayNodeLayout(graph) record('ENSURE_LAYOUT',tostring(#(graph.presentationNodes or {}))) end
        function view:Render() hostRenderCalls=hostRenderCalls+1 end
        function view:GetPlayerParty() return self.Manual~=nil and self.Manual.parties[self.Manual.playerPartyId] or nil end
        function view:GetCanonicalNodeType(nodeId) return tostring(nodeId or '') end
        function view:AnimatePartyMarker(fromNodeId,toNodeId) record('PLAYER_MOVE',tostring(self.AutoReplayIndex)) end
        function view:AnimateRivalMarkers(origins) record('RIVAL_MOVE',tostring(self.AutoReplayIndex)) end
        function view:FindAutoBattle(row)
            for _,entry in ipairs(self.AutoReplayBattles or {}) do
                if entry.turn==row.turn and entry.partyId==row.partyId then return entry end
            end
            return nil
        end
        function view:AutoReplayLabel(row)
            return _ManualExplorationRequestPollSupportLogic:SupportAutoReplayLabel('default',row)
        end
        _ManualExplorationRequestPollSupportLogic:RegisterView('default',view)
        _ManualExplorationEventPresentationSupportLogic:RegisterView('default',view)
    ''')

    manual.OpenAutoReplay(manual, payload_json)
    if not bool(manual.AutoReplayActive):
        raise AssertionError(name + ": authored OpenAutoReplay did not activate")
    row_count = int(len(list(manual.AutoReplayTrace.values())))
    source_rows = h.to_python(manual.AutoReplayTrace)

    # Reach requested constant speed only through the authored ContextAction2 binding.
    if not switch:
        guard = 0
        while int(manual.AutoReplaySpeed) != target_speed:
            manual.ContextAction2(manual)
            guard += 1
            if guard > 3:
                raise AssertionError(name + ": source speed cycle could not reach target")
    else:
        # Requested logical transitions 1->4 and 4->2 each use the only authored control: two cycles.
        manual.ContextAction2(manual); manual.ContextAction2(manual)
        if int(manual.AutoReplaySpeed) != 4:
            raise AssertionError("switch scenario failed source 1->4 cycle")

    fired = 0
    switch_done = not switch
    max_callbacks = row_count + 16
    while bool(manual.AutoReplayActive):
        if not bool(g.fireNextTimer()):
            raise AssertionError(name + ": replay active without an authored timer")
        fired += 1
        if switch and not switch_done and int(manual.AutoReplayIndex) >= max(1, row_count // 2):
            manual.ContextAction2(manual); manual.ContextAction2(manual)
            if int(manual.AutoReplaySpeed) != 2:
                raise AssertionError("switch scenario failed source 4->2 cycle")
            switch_done = True
        if fired > max_callbacks:
            raise AssertionError(name + ": authored timer callback bound exceeded")

    trace = h.to_python(g.hostTrace)
    navigations = h.to_python(g.hostNavigations)
    rpc_attempts = h.to_python(g.hostRpcAttempts)
    storage_attempts = h.to_python(g.hostDataStorageAttempts)
    timer_sets = [row for row in trace if row["kind"] == "TIMER_SET"]
    timer_fires = [row for row in trace if row["kind"] == "TIMER_FIRE"]
    timer_clears = [row for row in trace if row["kind"] == "TIMER_CLEAR"]
    if rpc_attempts or storage_attempts:
        raise AssertionError(name + ": completed map replay crossed RPC/DataStorage boundary")
    if int(manual.AutoReplayIndex) != row_count + 1:
        raise AssertionError(name + ": source completion callback/row count changed")
    if not navigations or navigations[-1]["screen"] != "SHOW_AUTO_SETTLEMENT":
        raise AssertionError(name + ": authored FinishAutoReplay did not hand off to settlement")
    if bool(manual.AutoReplayWaitingForBattle):
        raise AssertionError(name + ": noncombat replay ended in battle wait")
    if any(row["screen"] == "START_AUTO_BATTLE_REPLAY" for row in navigations):
        raise AssertionError(name + ": noncombat replay attempted battle navigation")

    final_party = h.to_python(manual.Manual.parties[manual.Manual.playerPartyId])
    final_projection = {
        "turn": int(manual.Manual.turn or 0),
        "playerNode": str(final_party.get("nodeId", "")),
        "supply": final_party.get("supply"), "mobility": final_party.get("mobility"),
        "exhaustionCount": final_party.get("exhaustionCount"),
        "visitedSha256": sha_text(canonical(final_party.get("visited", {}))),
        "traceRowsSha256": sha_text(canonical(source_rows)),
    }
    return {
        "name": name, "requestedConstantSpeed": None if switch else target_speed,
        "switchScenario": switch, "rowCount": row_count, "callbackCount": len(timer_fires),
        "finalAutoReplayIndex": int(manual.AutoReplayIndex),
        "timerSetIntervals": [float(row["detail"]) for row in timer_sets],
        "timerSetCount": len(timer_sets), "timerClearCount": len(timer_clears),
        "logicalWallSeconds": float(g.hostNow), "renderCalls": int(g.hostRenderCalls),
        "hudCalls": int(g.hostHudCalls), "battleWaitCount": 0,
        "battleNavigationCount": sum(row["screen"] == "START_AUTO_BATTLE_REPLAY" for row in navigations),
        "completionNavigationCount": sum(row["screen"] == "SHOW_AUTO_SETTLEMENT" for row in navigations),
        "rpcAttemptedCalls": len(rpc_attempts), "dataStorageAttemptedCalls": len(storage_attempts),
        "finalProjection": final_projection,
        "timerTraceSha256": sha_text(canonical(trace)),
    }


def main() -> None:
    if OUT.exists():
        raise FileExistsError(OUT)
    guards = guard_inputs()
    payload_json, projection = source_projected_payload()
    scenarios = [
        map_scenario(payload_json, "constant_1x", 1),
        map_scenario(payload_json, "constant_2x", 2),
        map_scenario(payload_json, "constant_4x", 4),
        map_scenario(payload_json, "switch_1_to_4_to_2", 2, switch=True),
    ]
    row_counts = {row["rowCount"] for row in scenarios}
    final_states = {canonical(row["finalProjection"]) for row in scenarios}
    if len(row_counts) != 1 or len(final_states) != 1:
        raise AssertionError("speed/switch changed replay trace rows or final map state")
    expected_base = replay_catalog_walk_seconds()
    expected_intervals = {1: expected_base, 2: expected_base / 2, 4: expected_base / 4}
    constants = {int(row["requestedConstantSpeed"]): row for row in scenarios if not row["switchScenario"]}
    for speed, expected in expected_intervals.items():
        observed = constants[speed]["timerSetIntervals"][-1]
        if not math.isclose(observed, expected, rel_tol=0, abs_tol=1e-9):
            raise AssertionError(f"{speed}x source timer interval {observed} != {expected}")
    if any(row["rpcAttemptedCalls"] or row["dataStorageAttemptedCalls"] for row in scenarios):
        raise AssertionError("local map playback attempted server/storage work")
    report = {
        "schemaVersion": 1,
        "scope": "SOURCE_PROJECTED_CURRENT02_COMPLETED_MAP_REPLAY_HOST_EXECUTION_V1",
        "status": "PASS",
        "hostOnly": True, "nativeMakerExecuted": False, "nativeDataStorageExecuted": False,
        "claimNativeBillingMeasured": False,
        "sourceGuards": guards,
        "inputs": {
            "main96Bytes": len(MAIN96.read_bytes()), "main96Sha256": sha_bytes(MAIN96.read_bytes()),
            "pending96Bytes": len(PENDING96.read_bytes()), "pending96Sha256": sha_bytes(PENDING96.read_bytes()),
            "privacy": "IDs and payload bodies omitted; only hashes/counts are reported",
        },
        "serverProjection": projection,
        "mapReplay": {
            "csvWalkReturnSeconds": expected_base,
            "expectedIntervalsSeconds": {str(k): v for k, v in expected_intervals.items()},
            "sameWholeTraceAndFinalStateAcrossSpeedAndSwitch": True,
            "noncombatBattleReplayCount": projection["battleReplayCount"],
            "localPlaybackRpcAttemptedCalls": sum(row["rpcAttemptedCalls"] for row in scenarios),
            "localPlaybackDataStorageAttemptedCalls": sum(row["dataStorageAttemptedCalls"] for row in scenarios),
            "scenarios": scenarios,
        },
        "claims": {
            "x4CompletedMapSpeedIsClientLocalForThisActualNoncombatReplay": True,
            "productReplayOrJobFabricatedByProbe": False,
            "productClaimAutoAndPublicProjectionExecuted": True,
            "timerSchedulingSpeedTraceAdvanceCompletionMethodsExecutedFromCurrentSource": True,
            "battleWaitObserved": False,
            "battleWaitReason": "actual current02 replay contains zero battle replays; battle path requires separate combat evidence",
            "nativeCadenceClaimed": False,
        },
    }
    OUT.write_text(json.dumps(report, ensure_ascii=True, sort_keys=True, indent=2), encoding="utf-8")
    print(json.dumps({
        "ok": True, "output": OUT.name, "payloadSha256": projection["payloadSha256"],
        "archiveSha256": projection["archiveSha256"], "rows": next(iter(row_counts)),
        "wallSeconds": {row["name"]: row["logicalWallSeconds"] for row in scenarios},
        "mapRpc": report["mapReplay"]["localPlaybackRpcAttemptedCalls"],
        "mapStorage": report["mapReplay"]["localPlaybackDataStorageAttemptedCalls"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
