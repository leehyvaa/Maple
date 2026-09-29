"""Host probe for session ownership + recovery snapshot storage-credit observation.

This executes the authored SessionOwnership, SharedStorage, Recovery, codec and
checkpoint-reference logic through mlua_test_harness. Native DataStorage, clock,
published-play state and the small combat/scheduler input are explicit host ports.
The reported credits are the authored 4,000-byte model, not measured MSW billing.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

from mlua_test_harness import create_harness
import credit_exploration_cycle_probe as live_cycle


SEPT20_PATH = "Sept20/credit-session-backup-cycle"
TOKEN_A = "session-token-secret-A"
TOKEN_B = "session-token-secret-B"
PROFILE_SECRET = "profile-secret-session-owner"

SOURCE_PATHS = (
    "RootDesk/MyDesk/Shared/Persistence/PersistenceSessionOwnershipLogic.mlua",
    "RootDesk/MyDesk/Shared/Persistence/PersistenceRecoveryLogic.mlua",
    "RootDesk/MyDesk/Shared/Storage/SharedStorageLogic.mlua",
    "RootDesk/MyDesk/Shared/Common/DiagnosticLogLogic.mlua",
    "tools/msw/probes/credit_exploration_cycle_probe.py",
    "tools/msw/probes/credit_session_backup_cycle_probe.py",
    "tools/msw/mlua_test_harness.py",
    "RootDesk/MyDesk/Shared/Storage/ExplorationCheckpointStorageLogic.mlua",
    "RootDesk/MyDesk/Shared/Storage/AsyncSnapshotLogic.mlua",
    "RootDesk/MyDesk/Shared/Common/MasterDataValueLogic.mlua",
    "RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua",
    "RootDesk/MyDesk/Shared/Persistence/PersistenceTextKeyCodecLogic.mlua",
    "RootDesk/MyDesk/Shared/Persistence/PersistenceCodecAliasCatalogLogic.mlua",
    "RootDesk/MyDesk/Shared/Persistence/PersistenceUnitOfWorkLogic.mlua",
    "RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua",
    "RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua",
    "RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua",
    "RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua",
    "RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua",
    "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv",
    "RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv",
    "tools/msw/tests/exploration/live_auto_checkpoint_regression.py",
    "tools/msw/tests/exploration/manual_command_response_regression.py",
    "tools/msw/tests/storage/checkpoint_decode_failure_regression.py",
)


def _sha(raw: str | bytes) -> str:
    if isinstance(raw, str):
        raw = raw.encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _source_hashes() -> dict[str, str]:
    return {path: _sha((ROOT / path).read_bytes()) for path in SOURCE_PATHS}


def _lua_json(lua, value: Any) -> Any:
    http = lua.globals()._HttpService
    return json.loads(http.JSONEncode(http, value))


def _snapshot(lua, diag) -> dict:
    return _lua_json(lua, diag.StorageMetricsSnapshot(diag))


def _compact_buckets(snapshot: dict) -> list[dict]:
    fields = (
        "site", "methodName", "group", "attempts", "failures", "requestedKeys",
        "writeBytes", "returnedBytes", "attemptedModelCredits", "unverifiedChargeAttempts",
        "exhausted", "notFound",
    )
    return [{key: row.get(key) for key in fields} for row in snapshot.get("buckets", [])]


def _ownership_cycle(*, telemetry_fault: bool = False) -> dict:
    """Report the retired session API; no synthetic lease or native guarantee test."""
    h = create_harness()
    lua = h.lua
    diag = h.load_class("DiagnosticLogLogic")
    retired = h.load_class("PersistenceSessionOwnershipLogic")
    diag.ConfigureStorageMetrics(diag, True)
    absent = all(retired[name] is None for name in ("Acquire", "Release", "OnEndPlay"))
    if not absent:
        raise AssertionError("Custom session admission was reintroduced")
    result = {
        "sessionApiRemoved": absent,
        "nativeCalls": {}, "nativeCallCount": 0,
        "implementationScope": "MSW-managed admission; retired compatibility type has no executable methods",
        "crossInstanceExclusivityProven": False,
        "nativeLateWriteOrderingProven": False,
    }
    if not telemetry_fault:
        snap = _snapshot(lua, diag)
        result["diagnostic"] = {
            "model": snap["model"],
            "actualPlatformBalanceKnown": snap["actualPlatformBalanceKnown"],
            "buckets": _compact_buckets(snap),
        }
    return result


def _prepare_recovery_cycle(*, telemetry_fault: bool = False,
                            forced_input: dict | None = None) -> tuple[dict, dict, dict]:
    # One authored combat result is enough to make a real physical replay body referenced
    # from a LIVE_INLINE_V1 PendingJobs owner.
    case = live_cycle.prepare_cycle(live_cycle.produce_replays(1, 1), inline=True)
    h, lua = case.h, case.lua
    lua.execute("cyclePhase='BATTLE';cycleCall('AUTO_STEP','','backup-probe-battle')")

    if forced_input is not None:
        # Reuse EXACT authored bytes from the baseline run so telemetry-fault invariance is
        # tested against the same input, while still executing the same authored cycle setup.
        lua.globals().forcedPendingRaw = forced_input["pendingRaw"]
        lua.globals().forcedReplay = lua.table_from(forced_input["replayRawByKey"], recursive=True)
        lua.execute('''
            for key in pairs(cycleRecords) do
                if string.find(key,'exploration-checkpoint:',1,true) then cycleRecords[key]=nil end
            end
            cycleRecords.PendingJobs=forcedPendingRaw
            for key,raw in pairs(forcedReplay) do cycleRecords[key]=raw end
        ''')

    pending_raw = lua.eval("cycleRecords.PendingJobs")
    decoded = _lua_json(lua, lua.eval("_LiveAutoExplorationApplicationLogic:DecodeInlineCheckpoint(" 
                                      "pending:CreateWorkingCopy().jobs['AUTO:S01'].liveCheckpoint,'auto-1').value"))
    replay_ref = decoded["battleReplayCheckpoint"]
    replay_keys = [f"{replay_ref['prefix']}:{index}" for index in range(1, replay_ref["count"] + 1)]
    replay_raws = [lua.eval(f"cycleRecords[{json.dumps(key)}]") for key in replay_keys]

    prior_get_descriptor = lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor
    registry = h.load_class("PersistenceDomainRegistryLogic")
    h.load_class("PersistenceAccountLayoutLogic")
    registry.PendingJobsKey = "PendingJobs"
    registry.ActiveRunKey = "ActiveRun"
    registry.CachedDescriptorsByKey = lua.table_from(
        {"PendingJobs": lua.globals().cycleDescriptors["PendingJobs"]}, recursive=True)
    registry.CachedStorageKeys = lua.table_from(["PendingJobs"])
    registry.EnsureLoaded = lambda *_: True
    registry.GetDescriptor = prior_get_descriptor
    recovery = h.load_class("PersistenceRecoveryLogic")
    diag = lua.globals()._DiagnosticLogLogic
    diag.ConfigureStorageMetrics(diag, True)
    lua.execute('''
        backupNative={};backupPhase='first-backup'
        function cycleStorage:GetAndWait(key)
            local value=cycleRecords[key]
            table.insert(backupNative,{phase=backupPhase,method='GetAndWait',
                returnedBytes=type(value)=='string' and #value or 0,code=value==nil and 1000002 or 0})
            if value==nil then return 1000002,nil end
            return 0,value
        end
        function cycleStorage:SetAndWait(key,value)
            table.insert(backupNative,{phase=backupPhase,method='SetAndWait',valueBytes=#value,code=0})
            cycleRecords[key]=value;return 0
        end
        DateTime.UtcNow.Elapsed=222222
        backupContext={storage=cycleStorage,sourceStorage=cycleStorage,
            originalPayloads={PendingJobs=cycleRecords.PendingJobs}}
        backupRoots={'PendingJobs'}
    ''')
    if telemetry_fault:
        lua.execute('''
            _DiagnosticLogLogic.BeginStorageObservation=function() error('diag-begin') end
            _DiagnosticLogLogic.FinishStorageObservation=function() error('diag-finish') end
        ''')

    first = recovery.Preserve(recovery, lua.globals().backupContext, lua.globals().backupRoots)
    manifest_key = f"recovery:{recovery.ReleaseId}"
    manifest_raw = lua.eval(f"cycleRecords[{json.dumps(manifest_key)}]")
    manifest = json.loads(manifest_raw)
    first_calls = _lua_json(lua, lua.globals().backupNative)
    first_snapshot = None if telemetry_fault else _snapshot(lua, diag)

    if not telemetry_fault:
        diag.ConfigureStorageMetrics(diag, True)
    lua.execute("backupNative={};backupPhase='reuse-verify'")
    retained = recovery.Preserve(recovery, lua.globals().backupContext, lua.globals().backupRoots)
    reuse_calls = _lua_json(lua, lua.globals().backupNative)
    reuse_snapshot = None if telemetry_fault else _snapshot(lua, diag)

    expected_sources = {"PendingJobs", *replay_keys}
    manifest_sources = {entry["sourceKey"] for entry in manifest["entries"]}
    backup_values = [lua.eval(f"cycleRecords[{json.dumps(entry['backupKey'])}]") for entry in manifest["entries"]]
    storage_digest_input = "\n".join(sorted(_sha(value) for value in backup_values)) + "\n" + _sha(manifest_raw)
    manifest_semantic = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    backup_content_hashes = sorted(_sha(value) for value in backup_values)
    result = {
        "firstBackup": _lua_json(lua, first),
        "reuseVerify": _lua_json(lua, retained),
        "firstNativeCalls": first_calls,
        "reuseNativeCalls": reuse_calls,
        "firstNativeCallCount": len(first_calls),
        "reuseNativeCallCount": len(reuse_calls),
        "manifestEntryCount": len(manifest["entries"]),
        "manifestBytes": len(manifest_raw.encode("utf-8")),
        "manifestSourcesComplete": manifest_sources == expected_sources,
        "inlineReplayChunkCount": len(replay_keys),
        "backupStorageSha256": _sha(storage_digest_input),
        "backupContentSha256": backup_content_hashes,
        "manifestSemanticSha256": _sha(manifest_semantic),
    }
    if not telemetry_fault:
        result["firstDiagnostic"] = {
            "model": first_snapshot["model"],
            "actualPlatformBalanceKnown": first_snapshot["actualPlatformBalanceKnown"],
            "buckets": _compact_buckets(first_snapshot),
        }
        result["reuseDiagnostic"] = {
            "model": reuse_snapshot["model"],
            "actualPlatformBalanceKnown": reuse_snapshot["actualPlatformBalanceKnown"],
            "buckets": _compact_buckets(reuse_snapshot),
        }
    inputs = {
        "pendingJobsSha256": _sha(pending_raw),
        "pendingJobsBytes": len(pending_raw.encode("utf-8")),
        "inlineBodySha256": _sha(json.loads(pending_raw)["jobs"]["AUTO:S01"]["liveCheckpoint"]["body"]),
        "replayChunkSha256": [_sha(raw) for raw in replay_raws],
        "replayChunkBytes": [len(raw.encode("utf-8")) for raw in replay_raws],
    }
    bundle = {"pendingRaw": pending_raw, "replayRawByKey": dict(zip(replay_keys, replay_raws))}
    return result, inputs, bundle


def _no_retry_1000005() -> dict:
    h = create_harness()
    lua = h.lua
    h.load_class("DiagnosticLogLogic")
    shared = h.load_class("SharedStorageLogic")
    recovery = h.load_class("PersistenceRecoveryLogic")
    shared.LastKnownGood = lua.table()
    shared.FailureInjection = lua.table()
    lua.execute('''
        Environment={IsPublishedPlay=function() return true end}
        failCalls={sharedGet=0,sharedSet=0,sessionGet=0,recoveryGet=0}
        sharedNative={}
        function sharedNative:GetAndWait() failCalls.sharedGet=failCalls.sharedGet+1;return 1000005,'' end
        function sharedNative:SetAndWait() failCalls.sharedSet=failCalls.sharedSet+1;return 1000005 end
        userNative={UserId='failure-profile'}
        function userNative:GetAndWait() failCalls.sessionGet=failCalls.sessionGet+1;return 1000005,'' end
        recoveryNative={}
        function recoveryNative:GetAndWait() failCalls.recoveryGet=failCalls.recoveryGet+1;return 1000005,'' end
        _DataStorageService={GetGlobalDataStorage=function()return sharedNative end,
            GetSortableDataStorage=function() error('initializer must not run') end}
        _SharedStoragePolicyCatalogLogic={EnsureLoaded=function()return true end,GetInteger=function()return 32768 end,
            GetString=function()return '' end,WaitBeforeCasRetry=function()end}
        failRecoveryContext={storage=recoveryNative,sourceStorage=recoveryNative,originalPayloads={PendingJobs='{}'}}
        failRoots={'PendingJobs'}
    ''')
    get_result = shared.Get(shared, "failure-store", "secret-key")
    set_result = shared.Set(shared, "failure-store", "secret-key", "secret-body")
    recovery_result = recovery.Preserve(recovery, lua.globals().failRecoveryContext, lua.globals().failRoots)
    return {
        "calls": _lua_json(lua, lua.globals().failCalls),
        "sharedGet": _lua_json(lua, get_result),
        "sharedSet": _lua_json(lua, set_result),
        "sessionApiRemoved": True,
        "sessionStorageErrorApplicable": False,
        "recoveryPreserve": _lua_json(lua, recovery_result),
    }


def build_report() -> dict:
    source_before = _source_hashes()
    ownership = _ownership_cycle()
    ownership_fault = _ownership_cycle(telemetry_fault=True)
    recovery, inputs, recovery_input = _prepare_recovery_cycle()
    recovery_fault, fault_inputs, _ = _prepare_recovery_cycle(
        telemetry_fault=True, forced_input=recovery_input)
    no_retry = _no_retry_1000005()
    source_after = _source_hashes()

    ownership_fault_same = (
        ownership_fault["nativeCalls"] == ownership["nativeCalls"]
        and ownership_fault["sessionApiRemoved"] == ownership["sessionApiRemoved"]
    )
    recovery_fault_same = (
        recovery_fault["firstNativeCalls"] == recovery["firstNativeCalls"]
        and recovery_fault["reuseNativeCalls"] == recovery["reuseNativeCalls"]
        and recovery_fault["backupContentSha256"] == recovery["backupContentSha256"]
        and recovery_fault["manifestSemanticSha256"] == recovery["manifestSemanticSha256"]
        and fault_inputs == inputs
    )
    report = {
        "schemaVersion": 3,
        "ownershipModel": "MSW_MANAGED",
        "recordedAtUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "sept20Path": SEPT20_PATH,
        "probeSha256": _sha(Path(__file__).read_bytes()),
        "sourceContracts": source_after,
        "sourceContractsChangedDuringRun": sorted(
            path for path in source_before if source_before[path] != source_after[path]),
        "inputHashes": inputs,
        "hostPortScope": {
            "nativeDataStorage": "instrumented host in-memory Get/Set/Update/Increase ports; custom session admission removed; no session I/O",
            "publishedPlay": "host true",
            "clock": "deterministic host scalar",
            "combatInput": "one authored combat replay; scheduler phase is the documented credit_exploration_cycle host port",
            "makerOrPublishedDb": False,
            "crossInstanceAndLateWriteGuarantees": "PLATFORM_RESPONSIBILITY; this probe does not test native session ordering",
        },
        "creditSemantics": {
            "model": "MSW_CREDIT_ESTIMATE_4000_V1",
            "actualNativeBillingMeasured": False,
            "nativePlatformBalanceKnown": False,
            "note": "Diagnostic attemptedModelCredits are model estimates from final observed bytes; native billing numbers are unmeasured.",
        },
        "ownership": ownership,
        "recovery": recovery,
        "telemetryFaultInvariant": {
            "ownershipSameIoAndState": ownership_fault_same,
            "recoverySameIoAndState": recovery_fault_same,
        },
        "resourceExhaustion1000005": no_retry,
        "sensitiveMaterialReported": False,
    }
    encoded = json.dumps(report, ensure_ascii=False, sort_keys=True)
    secrets = (TOKEN_A, TOKEN_B, PROFILE_SECRET, "secret-token", "secret-body")
    report["sensitiveMaterialReported"] = any(secret in encoded for secret in secrets)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    output = args.output.resolve() if args.output else None
    if output is not None and (not output.is_relative_to(ROOT / 'Docs/Operations/ReviewEvidence') or output.exists()):
        parser.error('--output must be a fresh file within project ReviewEvidence')
    report = build_report()
    text = json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2)
    if output is None:
        print(text)
    else:
        with output.open('x', encoding='utf-8') as stream:
            stream.write(text + '\n')
        print(json.dumps({'output': output.relative_to(ROOT).as_posix(),
                          'sourceContractsChangedDuringRun': report['sourceContractsChangedDuringRun'],
                          'telemetryFaultInvariant': report['telemetryFaultInvariant'],
                          'sensitiveMaterialReported': report['sensitiveMaterialReported']}, ensure_ascii=False))
    return 1 if report['sourceContractsChangedDuringRun'] or report['sensitiveMaterialReported'] or not all(report['telemetryFaultInvariant'].values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
