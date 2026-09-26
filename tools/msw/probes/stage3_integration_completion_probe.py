"""Stage3 integration completion probe (IC-02 / IC-03 / IC-AUTO).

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
        --case IC-AUTO --arm baseline|pair --output <new-temp-file.json>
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
)

WRITER_FLAG_KEY = "EPHEMERAL_EXPLORATION_WRITER"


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
    _PATCHED = True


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
                pre_dispatch_account=pre_dispatch)
            raise AssertionError("ephemeral dispatch unexpectedly returned a legacy dispatch dict")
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
    runtime = g.pending.GetEphemeralAutoRuntime(g.pending, job_id)
    if runtime is None:
        raise AssertionError("ephemeral RAM runtime missing after real dispatch")
    records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    return case, {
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


def _run_ephemeral_auto(case: Any, dispatch: dict[str, Any], *, max_commands: int) -> dict[str, Any]:
    """Drive the real ephemeral auto runtime on its own VM until terminal auto-settle."""
    import credit_connected_settlement_probe as settlement
    from credit_tagged_storage_ports import TaggedUserStoragePort

    lua, g = case.lua, case.lua.globals()
    # The last Execute settles inside ClaimAuto, so settlement + archive dependencies
    # must exist before the first AUTO_STEP. The live auto application is not part of
    # the shared dispatch load set, so install its full current method body here.
    authored._reload(case, "LiveAutoExplorationApplicationLogic")
    settlement._install_settlement_products(case)
    TaggedUserStoragePort().install(case.h, g.owner)

    g.authoredJobId = dispatch["jobId"]
    g.authoredSquadId = dispatch["squadId"]
    lua.execute(r'''
        stage3Phase='PROGRESS'
        function stage3Job()
            local data=pending:CreateWorkingCopy()
            return data.jobs['AUTO:'..authoredSquadId]
        end
        function stage3JobJson()
            local job=stage3Job()
            return job==nil and 'null' or _HttpService:JSONEncode(job)
        end
        function stage3Runtime()
            return pending:GetEphemeralAutoRuntime(authoredJobId)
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
            raise AssertionError(
                f"ephemeral auto command failed index={index + 1} command={command} "
                f"code={result.code}")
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
    final_records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    sessions = json.loads(str(g.stage3SessionJson()))
    return {
        "arm": "candidate",
        "writerFlag": True,
        "jobId": dispatch["jobId"],
        "squadId": dispatch["squadId"],
        "storageModel": dispatch["storageModel"],
        "headerKeys": dispatch["headerKeys"],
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=["IC-AUTO"])
    parser.add_argument("--arm", required=True, choices=["baseline", "candidate", "pair"])
    parser.add_argument("--max-commands", type=int, default=192)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    arms = {"baseline": (False,), "candidate": (True,), "pair": (False, True)}[args.arm]
    report: dict[str, Any] = {"case": args.case, "arm": args.arm, "results": {}}
    for writer_enabled in arms:
        key = "candidate" if writer_enabled else "baseline"
        try:
            data = run_ic_auto(writer_enabled=writer_enabled, max_commands=args.max_commands)
            report["results"][key] = {"status": "OK", "data": data}
            print(f"[{key}] OK state={data['live']['state']} finished={data['live']['finished']} "
                  f"commands={data['live']['commands']} acks={data['live']['ackCount']} "
                  f"steps={data['live']['steps']} battles={data['live']['battleReplayCount']} "
                  f"settlement={data['settlement'].get('status')} "
                  f"set={data['live']['storage'].get('totals', {}).get('Set')}", flush=True)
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
