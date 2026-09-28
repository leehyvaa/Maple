"""Resumable host wrapper around the actual authored live auto-exploration loop.

This module does not simulate exploration.  It preserves one Lua host/case between
online windows and invokes the same ``LiveAutoExplorationApplicationLogic.Execute``
path used by ``credit_authored_exploration_flow_probe``.  The only extra policy is
host-side scheduling: an authored command that advances the probe clock by 2 seconds
is not started when that advance would cross the caller supplied online deadline.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any


SETTLEMENT_DOMAINS = (
    "PlayerCore", "Characters", "Resources", "Inventory", "PendingJobs",
    "RunHistory", "GameplayFactOutbox",
)


def seed_synthetic_validation_domains(adapter: Any, handle: object,
                                      domains: dict[str, dict[str, Any]], now_ms: int = 0) -> dict[str, Any]:
    """Install explicit synthetic *input* only for action-boundary regression tests.

    The resulting product actions still run the current authored mLua methods.  This
    helper is deliberately labelled and is never used by production simulation runs
    or aggregate balance statistics.
    """
    state = adapter._handle_state(handle)
    if state.active_expedition is not None:
        raise ValueError("cannot seed validation input while an expedition continuation is active")
    context = adapter.action_context(handle, now_ms)
    case, owner = context["case"], context["owner"]
    with adapter._modules.scope():
        g = case.lua.globals()
        codec = adapter._authored.full_flow.CodecMeter()
        user_store_name = "USER:" + state.profile_code
        boot_user_store = g.bootStores[user_store_name] if g.bootStores is not None else None
        cycle_records = g.cycleRecords
        descriptors = {descriptor["key"]: descriptor["componentType"] for descriptor in case.descriptors}
        for domain, payload in domains.items():
            if domain not in descriptors:
                raise ValueError("unknown validation domain: " + domain)
            raw = _canonical(payload)
            component = owner.GetComponent(owner, descriptors[domain])
            if component is None or component.RestorePayload is None:
                raise RuntimeError("validation component unavailable: " + domain)
            component.RestorePayload(component, raw)
            stored = codec.encode(domain, raw)
            if boot_user_store is not None:
                boot_user_store[domain] = stored
            elif cycle_records is not None:
                cycle_records[domain] = stored
            else:
                raise RuntimeError("validation durable store unavailable")
    adapter.sync_action_state(handle, case)
    return {
        "classification": "SYNTHETIC_VALIDATION_INPUT_ONLY",
        "authoritativeOutcome": False,
        "domains": sorted(domains),
    }


def _sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def start(adapter: Any, dispatch: dict[str, Any]) -> dict[str, Any]:
    """Create the exact authored live host at the connected dispatch boundary."""
    authored = adapter._authored
    initial_session = json.loads(dispatch["_checkpointLogical"])
    case = authored.cycle_probe.prepare_cycle([], initial_session=initial_session,
                                              baseline=False, inline=False)
    engine_context = dispatch.get("_engineContext")
    authored._install_connected_engine_context(case, engine_context)
    authored._restore_authored_scheduler(case)
    account_bridge = dispatch.get("_preDispatchAccount")
    live_account = None
    if account_bridge is not None:
        live_account = authored._prepare_account_components(case, account_bridge)
        if live_account["squadId"] != dispatch["squadId"]:
            raise AssertionError("continuation live account active squad changed after dispatch handoff")

    lua, g = case.lua, case.lua.globals()
    g.authoredPendingInput = dispatch["_pending"]
    g.authoredResourcesInput = dispatch["_resources"]
    g.authoredJobId = dispatch["jobId"]
    g.authoredSquadId = dispatch["squadId"]
    g.authoredCheckpointRecords = lua.table_from(dispatch["_checkpointRecords"], recursive=True)
    lua.execute(r'''
        cycleRecords={}
        for key,value in pairs(authoredCheckpointRecords) do cycleRecords[key]=value end
        cycleRecords.PendingJobs=authoredPendingInput
        -- Same load-time layout as credit_authored_exploration_flow_probe: when Resources is
        -- bundled in PlayerCore, keep it there and seed the coordinator's learned layout, so a
        -- host action committed while this expedition is paused writes the bundle the settlement
        -- reader expands (not a shadowed plain Resources key).
        if cycleRecords.PlayerCore==nil or _PersistenceAccountLayoutLogic==nil or coordinator==nil then
            cycleRecords.Resources=authoredResourcesInput
        else
            local accountLayout=_PersistenceAccountLayoutLogic:Expand(cycleRecords,_PersistenceDomainRegistryLogic:GetStorageKeys())
            assert(accountLayout.ok,accountLayout.code)
            coordinator._T.accountLayout=accountLayout.state
        end
        pending:RestorePayload(authoredPendingInput);pending._T={}
        if resources~=nil and resources.RestorePayload~=nil then resources:RestorePayload(authoredResourcesInput) end
        cycleIo={};cycleArchiveValues={};cyclePhase='AUTHORED_LOAD'

        function continuationJob()
            return pending:CreateWorkingCopy().jobs['AUTO:'..authoredSquadId]
        end
        function continuationSession()
            local current=continuationJob();assert(current~=nil and current.jobId==authoredJobId)
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,current)
            assert(loaded.ok,loaded.code);return loaded.value
        end
        function continuationCall(command,battleId,action)
            local current=continuationJob();assert(current~=nil and current.jobId==authoredJobId)
            local beforePending=pending.PayloadJson
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
            _UtilLogic.ElapsedSeconds=(_UtilLogic.ElapsedSeconds or 0)+2
            local result=_LiveAutoExplorationApplicationLogic:Execute(owner,authoredJobId,command,
                _HttpService:JSONEncode({squadId=authoredSquadId,battleId=battleId or ''}),
                current.version,action)
            return result,beforePending,pending.PayloadJson
        end
    ''')
    if str(g.pending.PayloadJson) != dispatch["_pending"]:
        raise AssertionError("continuation did not consume exact dispatch PendingJobs")
    loaded = _plain_session(case)
    if loaded.get("jobId") != dispatch["jobId"] or loaded.get("run", {}).get("runId") != dispatch["jobId"]:
        raise AssertionError("continuation regenerated dispatch identity")
    return {
        "case": case,
        "dispatch": dispatch,
        "accountBridge": account_bridge,
        "liveAccount": live_account,
        "engineContext": engine_context,
        "transitions": [],
        "publicReplies": [],
        "acknowledgements": 0,
        "commands": 0,
    }


def _plain_session(case: Any) -> dict[str, Any]:
    g = case.lua.globals()
    return json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.continuationSession())))


def _account_payloads(continuation: dict[str, Any]) -> dict[str, str]:
    case = continuation["case"]
    g = case.lua.globals()
    result: dict[str, str] = {}
    for descriptor in case.descriptors:
        component = g.owner.GetComponent(g.owner, descriptor["componentType"])
        if component is None or component.PayloadJson is None:
            raise AssertionError("continuation account component missing: " + descriptor["key"])
        result[descriptor["key"]] = str(component.PayloadJson)
    return result


def capture_account(adapter: Any, continuation: dict[str, Any]) -> dict[str, Any]:
    """Capture the exact current host payloads and storage records after a pause."""
    case = continuation["case"]
    g = case.lua.globals()
    adapter._authored._capture_connected_engine_context(case, continuation["engineContext"])
    return {
        "logical": _account_payloads(continuation),
        "records": {str(key): str(value) for key, value in g.cycleRecords.items()},
        "pending": str(g.pending.PayloadJson),
        "resources": str(g.resources.PayloadJson),
        "session": _plain_session(case),
        "job": json.loads(str(g.pending.PayloadJson))["jobs"]["AUTO:" + continuation["dispatch"]["squadId"]],
    }


def advance(adapter: Any, continuation: dict[str, Any], *, max_commands: int,
            online_until_utc_ms: int | None) -> dict[str, Any]:
    """Advance actual authored commands until CLAIMABLE or the next command crosses the deadline."""
    if max_commands < 1:
        raise ValueError("max_commands must be positive")
    case = continuation["case"]
    dispatch = continuation["dispatch"]
    authored = adapter._authored
    g = case.lua.globals()
    while continuation["commands"] < max_commands:
        job_before = json.loads(str(g.pending.PayloadJson))["jobs"]["AUTO:" + dispatch["squadId"]]
        if job_before["state"] == "CLAIMABLE":
            return {"completed": True, "live": _finalize(adapter, continuation)}
        if job_before["state"] != "RUNNING":
            raise AssertionError("unexpected continuation job state: " + str(job_before["state"]))
        if online_until_utc_ms is not None and int(g.DateTime.UtcNow.Elapsed) + 2000 > online_until_utc_ms:
            authored._capture_connected_engine_context(case, continuation["engineContext"])
            snapshot = capture_account(adapter, continuation)
            return {
                "completed": False,
                "pauseReason": "ONLINE_WINDOW_END",
                "commandCount": continuation["commands"],
                "ackCount": continuation["acknowledgements"],
                "currentUtcMs": int(g.DateTime.UtcNow.Elapsed),
                "nextCommandUtcMs": int(g.DateTime.UtcNow.Elapsed) + 2000,
                "snapshot": snapshot,
            }

        session_before = _plain_session(case)
        pending_index = int(session_before.get("acknowledgedBattles", 0))
        replay_rows = session_before.get("run", {}).get("autoBattleReplays", [])
        if pending_index < len(replay_rows):
            command = "AUTO_ACK_REPLAY"
            battle_id = f"{dispatch['jobId']}:{pending_index + 1}"
            continuation["acknowledgements"] += 1
            action = f"authored-ack-{continuation['acknowledgements']}"
            g.cyclePhase = "AUTHORED_ACK"
        else:
            command = "AUTO_STEP"
            battle_id = ""
            action = f"authored-step-{continuation['commands'] + 1}"
            g.cyclePhase = "AUTHORED_STEP"
        result, input_pending, output_pending = g.continuationCall(command, battle_id, action)
        if not result.ok:
            diagnostic = _plain_session(case)
            raise RuntimeError("AUTHORED_LIVE_" + str(result.code) + ":steps=" + str(diagnostic.get("steps", 0)))
        continuation["publicReplies"].append(json.loads(str(result.payloadJson)))
        after_job = json.loads(str(output_pending))["jobs"]["AUTO:" + dispatch["squadId"]]
        transitions = continuation["transitions"]
        input_matches = (str(input_pending) == dispatch["_pending"] if not transitions
                         else _sha(str(input_pending)) == transitions[-1]["outputPendingSha256"])
        transitions.append({
            "command": command,
            "inputPendingSha256": _sha(str(input_pending)),
            "outputPendingSha256": _sha(str(output_pending)),
            "inputWasPriorOutput": input_matches,
            "versionBefore": job_before["version"],
            "versionAfter": after_job["version"],
            "stateAfter": after_job["state"],
            "battleId": battle_id,
        })
        continuation["commands"] += 1
    session = _plain_session(case)
    raise AssertionError("authored live continuation exceeded bounded command cap: " + _canonical({
        "maxCommands": max_commands,
        "steps": session.get("steps"),
        "finished": session.get("finished", False),
        "acknowledgedBattles": session.get("acknowledgedBattles", 0),
        "runState": session.get("run", {}).get("state"),
    }))


def _finalize(adapter: Any, continuation: dict[str, Any]) -> dict[str, Any]:
    authored = adapter._authored
    case = continuation["case"]
    dispatch = continuation["dispatch"]
    account_bridge = continuation["accountBridge"]
    g = case.lua.globals()
    final_pending = str(g.pending.PayloadJson)
    final_job = json.loads(final_pending)["jobs"]["AUTO:" + dispatch["squadId"]]
    final_session_raw = str(g._HttpService.JSONEncode(g._HttpService, g.continuationSession()))
    final_session = json.loads(final_session_raw)
    if final_job.get("jobId") != dispatch["jobId"] or final_session.get("jobId") != dispatch["jobId"]:
        raise AssertionError("continuation completion changed job/session identity")
    if final_job.get("state") != "CLAIMABLE" or final_session.get("finished") is not True:
        raise AssertionError("continuation completion is not finished/CLAIMABLE")
    pending_index = int(final_session.get("acknowledgedBattles", 0))
    if pending_index != len(final_session.get("run", {}).get("autoBattleReplays", [])):
        raise AssertionError("continuation completion left an unacknowledged replay")

    response = g._LiveAutoExplorationApplicationLogic.Response(
        g._LiveAutoExplorationApplicationLogic, g.owner, g.continuationJob(), g.continuationSession())
    if not response.ok:
        raise RuntimeError("AUTHORED_LIVE_RESPONSE_" + str(response.code))
    reconnect_reply = json.loads(str(response.payloadJson))
    logical_session = authored._logical_session(final_session)
    determinism = authored._determinism_projection(logical_session)
    bundled = (g.cycleRecords["PlayerCore"] is not None and g._PersistenceAccountLayoutLogic is not None
               and g.coordinator is not None)
    resources_raw = (authored.full_flow.CodecMeter().expand_physical(dict(g.cycleRecords.items()))["Resources"]
                     if bundled else str(g.cycleRecords["Resources"]))
    settlement_boundary = authored._settlement_boundary(final_job, resources_raw, logical_session)
    actual_domain_payloads = _account_payloads(continuation)
    settlement_domains = {key: actual_domain_payloads[key] for key in SETTLEMENT_DOMAINS}
    if settlement_domains["PendingJobs"] != final_pending or settlement_domains["Resources"] != resources_raw:
        raise AssertionError("continuation completion domain handoff diverged")
    if account_bridge is not None:
        changed = sorted(key for key, value in actual_domain_payloads.items()
                         if value != account_bridge["logical"][key])
        if any(key not in {"PendingJobs", "Resources"} for key in changed):
            raise AssertionError("continuation mutated unrelated account domains: " + _canonical(changed))
    authored._capture_connected_engine_context(case, continuation["engineContext"])
    events = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.cycleIo)))
    transitions = continuation["transitions"]
    return {
        "scope": "resumable exact dispatch -> actual LiveAuto Execute -> finished/CLAIMABLE",
        "_engineContext": continuation["engineContext"],
        "writerMode": "current-external",
        "jobId": dispatch["jobId"],
        "squadId": dispatch["squadId"],
        "handoff": {
            "dispatchPendingSha256": _sha(dispatch["_pending"]),
            "initialSessionSha256": _sha(dispatch["_checkpointLogical"]),
            "firstCommandConsumedExactDispatchPending": bool(transitions and transitions[0]["inputWasPriorOutput"]),
            "allCommandInputsMatchPriorOutputs": all(row["inputWasPriorOutput"] for row in transitions),
        },
        "commands": {
            "count": len(transitions),
            "ackCount": continuation["acknowledgements"],
            "steps": final_session.get("steps", 0),
            "battleReplayCount": len(final_session.get("run", {}).get("autoBattleReplays", [])),
            "transitions": transitions,
            "publicRepliesSha256": _sha(_canonical(continuation["publicReplies"])),
        },
        "coldReconnect": {"executed": False},
        "final": {
            "state": final_job["state"],
            "version": final_job["version"],
            "finished": True,
            "runState": final_session.get("run", {}).get("state"),
            "PendingJobsSha256": _sha(final_pending),
            "sessionSha256": _sha(_canonical(final_session)),
            "logicalSessionSha256": _sha(_canonical(logical_session)),
            "determinismSha256": _sha(_canonical(determinism)),
            "determinismFieldCount": len(determinism),
            "resultSha256": settlement_boundary["resultSha256"],
        },
        "settlementBoundary": settlement_boundary,
        "storage": authored._storage_summary(events),
        "accountBridge": {
            "fullComponentsHydratedBeforeLive": account_bridge is not None,
            "completionDomainCount": len(actual_domain_payloads),
            "settlementDomainCount": len(settlement_domains),
        },
        "operationalPassClaimed": False,
        "nativeLoadExecuted": False,
        "_pending": final_pending,
        "_resources": resources_raw,
        "_session": final_session_raw,
        "_job": final_job,
        "_result": final_job.get("result"),
        "_characters": settlement_domains["Characters"],
        "_settlementDomains": settlement_domains,
        "_actualDomainPayloads": actual_domain_payloads,
        "_case": case,
        "_logicalSession": logical_session,
        "_determinism": determinism,
        "_publicReplies": continuation["publicReplies"],
        "_reconnectReply": reconnect_reply,
        "_checkpointRecords": {str(key): str(value) for key, value in g.cycleRecords.items()
                               if str(key).startswith("exploration-checkpoint:")},
    }
