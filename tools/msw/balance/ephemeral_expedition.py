"""Drive one current-product EPHEMERAL_RUN_V1 auto expedition on its dispatch VM.

Since commit c29c9abe live auto keeps its session only in Player-Entity RAM
(``PendingJobSupportLogic:SupportGetEphemeralAutoRuntime``). The terminal
``LiveAutoExplorationApplicationLogic:Execute`` settles in-line through the real
``ClaimAuto``; a non-terminal run is abandoned when the player disconnects.

This host therefore keeps the dispatch case and sends the same client commands
the UI sends (AUTO_STEP / AUTO_ACK_REPLAY, 2 s apart, as the previous light host
did), then performs the real result ACK. No gameplay method is replaced; the
only wrapper observes the runtime session right before ClaimAuto consumes it.
"""
from __future__ import annotations

import importlib
import json
from typing import Any

COMMAND_INTERVAL_MS = 2000

_LUA_DRIVER = r'''
balanceEphTerminalSession=nil
balanceEphAfterClaimPending=nil
if balanceEphClaimObserved~=true then
    local claimOwner=_ExplorationSettlementServiceLogic
    if claimOwner==nil or claimOwner.ClaimAuto==nil then claimOwner=_ExplorationSettlementApplicationLogic end
    local priorClaimAuto=claimOwner.ClaimAuto
    claimOwner.ClaimAuto=function(self,ownerArg,squadIdArg,jobIdArg,actionArg)
        local runtime=_PendingJobSupportLogic:SupportGetEphemeralAutoRuntime(pending,jobIdArg)
        if runtime~=nil then balanceEphTerminalSession=_HttpService:JSONEncode(runtime.session) end
        local result=priorClaimAuto(self,ownerArg,squadIdArg,jobIdArg,actionArg)
        balanceEphAfterClaimPending=pending.PayloadJson
        return result
    end
    balanceEphClaimObserved=true
end

function balanceEphSessionJson(jobId)
    local runtime=_PendingJobSupportLogic:SupportGetEphemeralAutoRuntime(pending,jobId)
    return runtime~=nil and _HttpService:JSONEncode(runtime.session) or ''
end

function balanceEphRun(maxCommands,deadlineUtcMs,hasDeadline,squadId,jobId,actionPrefix,commandBase,ackBase)
    local commands,acks=0,0
    while commands<maxCommands do
        local runtime=_PendingJobSupportLogic:SupportGetEphemeralAutoRuntime(pending,jobId)
        if runtime==nil then return {ok=false,code='EPHEMERAL_RUNTIME_MISSING',commands=commands,acks=acks} end
        if hasDeadline and DateTime.UtcNow.Elapsed+2000>deadlineUtcMs then
            return {ok=true,completed=false,commands=commands,acks=acks}
        end
        DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
        _UtilLogic.ElapsedSeconds=(_UtilLogic.ElapsedSeconds or 0)+2
        local battle=_LiveAutoExplorationApplicationLogic:PendingBattle(runtime.session)
        local command,battleId,action
        if battle~=nil then
            acks=acks+1
            command,battleId,action='AUTO_ACK_REPLAY',battle.battleId,actionPrefix..'-ack-'..tostring(ackBase+acks)
        else
            command,battleId,action='AUTO_STEP','',actionPrefix..'-step-'..tostring(commandBase+commands+1)
        end
        local result=_LiveAutoExplorationApplicationLogic:Execute(owner,jobId,command,
            _HttpService:JSONEncode({squadId=squadId,battleId=battleId}),runtime.job.version,action)
        commands=commands+1
        if result==nil or not result.ok then
            return {ok=false,code=result~=nil and tostring(result.code) or 'NIL_RESULT',command=command,
                commands=commands,acks=acks}
        end
        local reply=_HttpService:JSONDecode(result.payloadJson)
        if reply.autoSettled==true then
            return {ok=true,completed=true,commands=commands,acks=acks,
                settlementPayloadJson=reply.settlementPayloadJson or ''}
        end
    end
    return {ok=false,code='EPHEMERAL_COMMAND_CAP',commands=commands,acks=acks}
end

function balanceEphLogicalJson()
    local rows={}
    for _,descriptor in ipairs(_PersistenceDomainRegistryLogic:GetDescriptors()) do
        local component=owner:GetComponent(descriptor.componentType)
        rows[descriptor.key]=component~=nil and component.PayloadJson or nil
    end
    return _HttpService:JSONEncode(rows)
end
'''


# Current live-auto Response/terminal call graph reaches these outside the scheduler set.
EXTRA_CLASSES: list[str] = [
    "ManualExplorationProjectionPolicyLogic",
    "PlayerRunStateClientProjectionSupportLogic",
    "BossSkillLoadoutPolicyLogic",
    "LeagueApplicationLogic",
    # Terminal Execute scores an auto league entry in-line (LeagueApplicationLogic:SettleAutoMatch).
    "LeagueApplicationSupportLogic", "LeagueCatalogLogic", "LeagueDungeonSelectionPolicyLogic",
    "LeagueEmblemCatalogLogic", "LeagueMatchDomainLogic", "LeagueProjectionSupportLogic",
    "LeaguePromotionDomainLogic", "LeagueScheduleDomainLogic", "LeagueSeasonDomainLogic",
    "LeagueSettlementProjectionSupportLogic", "LeagueTeamDomainLogic", "LeagueTicketPolicyLogic",
]


_CLOSURE_CACHE: dict[str, list[str]] = {}


def _dependency_closure(root: Any, start: str) -> list[str]:
    """Authored `_XxxLogic` globals reachable from ``start`` (static scan of the snapshot)."""
    import re
    from pathlib import Path

    key = f"{root}:{start}"
    if key not in _CLOSURE_CACHE:
        index = {path.stem: path for path in Path(root, "RootDesk").rglob("*.mlua")}
        seen: list[str] = []
        todo = [start]
        while todo:
            name = todo.pop()
            if name in seen or name not in index:
                continue
            seen.append(name)
            text = index[name].read_text(encoding="utf-8-sig")
            todo.extend(sorted(set(re.findall(r"\b_([A-Z]\w*Logic)\b", text)) & set(index)))
        _CLOSURE_CACHE[key] = seen
    return _CLOSURE_CACHE[key]


def install_products(adapter: Any, case: Any, *, league: bool = False) -> None:
    """Load the live-auto + settlement call graph onto the retained dispatch VM."""
    from credit_tagged_storage_ports import TaggedUserStoragePort  # snapshot-local probe module

    g = case.lua.globals()
    # _restore_authored_scheduler is wrapped by RuntimeAdapter._live_dependency_patch,
    # which adds the current extra classes and the native JSON codec.
    adapter._authored._restore_authored_scheduler(case)
    adapter._authored._reload(case, "LiveAutoExplorationApplicationLogic")
    adapter._settlement._install_settlement_products(case)
    for name in EXTRA_CLASSES:
        if g["_" + name] is None:
            case.h.load_class(name)
    # Boss nodes with bossCombatMode=SHARED_INCREMENTAL_V1 need the shared boss runtime.
    for start in ("SharedBossEncounterDomainLogic", "SharedBossClockSupportLogic"):
        for name in _dependency_closure(adapter.snapshot.root, start):
            if g["_" + name] is None:
                case.h.load_class(name)
    if league:
        # A league entry is scored inside the terminal Execute; install the league graph
        # exactly like the account actions do, then any remaining authored dependency.
        actions = importlib.import_module(adapter.__class__.__module__.rsplit(".", 1)[0] + ".domain_actions") \
            if "." in adapter.__class__.__module__ else importlib.import_module("domain_actions")
        actions._install_league(adapter, case)
        for name in _dependency_closure(adapter.snapshot.root, "LeagueApplicationLogic"):
            if g["_" + name] is None:
                case.h.load_class(name)
    TaggedUserStoragePort().install(case.h, g.owner)
    # League reward chests roll with _UtilLogic:RandomDouble (native); the headless stub lacks it.
    # A fixed-seed LCG keeps cohort runs reproducible.
    case.lua.execute("""
        if _UtilLogic ~= nil and _UtilLogic.RandomDouble == nil then
            local state = 2463534242
            _UtilLogic.RandomDouble = function()
                state = (state * 1103515245 + 12345) % 2147483648
                return state / 2147483648
            end
        end
    """)
    case.lua.execute(_LUA_DRIVER)


def run(case: Any, dispatch: dict[str, Any], *, max_commands: int, deadline_utc_ms: int | None,
        action_prefix: str, command_base: int = 0, ack_base: int = 0) -> dict[str, Any]:
    g = case.lua.globals()
    batch = g.balanceEphRun(
        max_commands, 0 if deadline_utc_ms is None else int(deadline_utc_ms), deadline_utc_ms is not None,
        str(dispatch["squadId"]), str(dispatch["jobId"]), action_prefix, command_base, ack_base)
    if batch is None or batch.ok is not True:
        code = "NIL_BATCH" if batch is None else str(batch.code)
        raise RuntimeError("EPHEMERAL_HOST_" + code + (
            "" if batch is None or batch.command is None else f" command={batch.command}"))
    out = {
        "completed": batch.completed is True,
        "commands": int(batch.commands),
        "acks": int(batch.acks),
    }
    if out["completed"]:
        session_raw = g.balanceEphTerminalSession
        pending_raw = g.balanceEphAfterClaimPending
        if session_raw is None or pending_raw is None:
            raise RuntimeError("EPHEMERAL_HOST_CLAIM_NOT_OBSERVED")
        out["terminalSession"] = json.loads(str(session_raw))
        out["afterClaimPending"] = str(pending_raw)
        out["settlementPayload"] = (json.loads(str(batch.settlementPayloadJson))
                                    if batch.settlementPayloadJson else {})
    return out


def logical(case: Any) -> dict[str, str]:
    raw = json.loads(str(case.lua.globals().balanceEphLogicalJson()))
    return {str(key): str(value) for key, value in raw.items()}


def records(case: Any) -> dict[str, str]:
    g = case.lua.globals()
    return {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
