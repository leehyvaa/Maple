"""Preserve historical credit fragments and a separate actual account lifecycle.

The probe executes authored mLua through existing host fixtures for login hooks,
automatic dispatch, automatic settlement receipts/ACK, and leave. Native
DataStorage, Maker and transport are explicit host ports. --actual-lifecycle
connects the current 13-domain bootstrap, authored play, settlement and full cold
reload without upgrading the legacy fragments. Uncovered shared-world calls and
native execution keep fullFlowComplete false in both reports.
"""
from __future__ import annotations

import importlib
import argparse
import csv
import hashlib
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
CATALOG = ROOT / "RootDesk/MyDesk/Data/Catalogs"
DEFAULT_REPLAY = ROOT / "tools/msw/fixtures/review_baselines/db_credit_last_replay_green.log"
for relative in ("tools/msw", "tools/msw/tests/storage", "tools/msw/tests/exploration",
                 "tools/msw/tests/lifecycle"):
    sys.path.insert(0, str(ROOT / relative))

from mlua_test_harness import create_harness
from checkpoint_decode_failure_regression import connect_actual_codec
import login_hook_failure_regression as login_fixture
import auto_meta_receipt_lifetime_regression as settlement_fixture
import credit_exploration_cycle_probe as cycle_probe
from credit_tagged_storage_ports import TaggedUserStoragePort


class _RemovedLegacyFixture:
    """Lazy handle for a regression module deleted with the legacy exploration writer (c29c9abe).

    Codec/cost helpers in this probe stay importable; only the legacy writer measurements that
    need the old harness fail, with an explicit reason instead of an import-time crash."""

    def __init__(self, module_name):
        self._module_name = module_name

    def __getattr__(self, name):
        try:
            module = importlib.import_module(self._module_name)
        except ModuleNotFoundError as exc:
            raise RuntimeError("LEGACY_EXPLORATION_WRITER_REMOVED: " + self._module_name
                               + " was deleted with the legacy writer; measure EPHEMERAL_RUN_V1 via"
                               + " tools/msw/probes/stage3_integration_completion_probe.py") from exc
        return getattr(module, name)

dispatch_fixture = _RemovedLegacyFixture("frozen_session_schema_regression")

GROUPS = ("Get", "Set", "Delete")


def sha_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha_json_value(value: Any) -> str:
    decoded = json.loads(value) if isinstance(value, str) else value
    return sha_text(json.dumps(decoded, sort_keys=True, separators=(",", ":"), ensure_ascii=False))


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def value_credits(raw: str) -> int:
    return max(1, math.ceil(len(raw.encode("utf-8")) / 4000))


def zero_cost() -> dict[str, int]:
    return {group: 0 for group in GROUPS}


def add_cost(*rows: dict[str, int]) -> dict[str, int]:
    return {group: sum(int(row.get(group, 0)) for row in rows) for group in GROUPS}


def subtract_cost(left: dict[str, int], right: dict[str, int]) -> dict[str, int]:
    return {group: int(left.get(group, 0)) - int(right.get(group, 0)) for group in GROUPS}


def descriptors() -> dict[str, dict[str, Any]]:
    with (CATALOG / "PersistenceDomainData.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    result = {}
    for row in rows:
        item = dict(row)
        for field in ("schemaVersion", "warnBytes", "maxBytes"):
            item[field] = int(item[field])
        result[row["domainKey"]] = item
    return result


class CodecMeter:
    def __init__(self, *, active_run_v5: bool = False, active_run_packed_8191: bool = False,
                 account_packed_8191: bool = True, record_shapes: bool = True) -> None:
        self.h = create_harness()
        self.h.load_class("ExplorationCheckpointStorageLogic")
        connect_actual_codec(self.h)
        self.lua = self.h.lua
        self.rows = descriptors()
        self.h.load_class("PersistenceAccountLayoutLogic")
        self.lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor = (
            lambda _, key: self.lua.table_from(self.rows[key]) if key in self.rows else None)
        self.active_run_v5 = bool(active_run_v5)
        self.active_run_packed_8191 = bool(active_run_packed_8191)
        self.account_packed_8191 = bool(account_packed_8191)
        self.record_shapes = bool(record_shapes)
        configure_storage_formats(self, self.account_packed_8191, self.record_shapes)
        self.lua.globals()._PersistencePayloadCodecLogic.EnableActiveRunV5Writes = self.active_run_v5
        self.lua.globals()._PersistencePayloadCodecLogic.EnableActiveRunPacked8191Writes = self.active_run_packed_8191

    def expand_physical(self, physical: dict[str, str]) -> dict[str, str]:
        layout = self.lua.globals()._PersistenceAccountLayoutLogic
        result = layout.Expand(layout, self.lua.table_from(physical), self.lua.table_from(list(self.rows)))
        if not result.ok:
            raise AssertionError('physical account layout refused: ' + str(result.code))
        return dict(result['values'].items())

    def encode(self, key: str, logical: str) -> str:
        descriptor = self.lua.table_from(self.rows[key], recursive=True)
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        result = codec.EncodePayload(codec, logical, descriptor)
        if not result.ok:
            raise AssertionError(f"codec refused {key}: {result.code}")
        return str(result.storedJson)

    def decode(self, key: str, stored: str) -> str:
        descriptor = self.lua.table_from(self.rows[key], recursive=True)
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        result = codec.DecodePayload(codec, stored, descriptor)
        if not result.ok:
            raise AssertionError(f"codec refused stored {key}: {result.code}")
        return str(result.logicalJson)

    def row(self, key: str, logical: str) -> dict:
        stored = self.encode(key, logical)
        return {
            "key": key,
            "logicalBytes": len(logical.encode("utf-8")),
            "storedBytes": len(stored.encode("utf-8")),
            "storedCredits": value_credits(stored),
            "logicalSha256": sha_text(logical),
            "storedSha256": sha_text(stored),
        }


def configure_storage_formats(case: Any, account: bool = True, records: bool = True) -> None:
    """Select release configuration only; all gameplay/storage orchestration stays authored."""
    codec = case.lua.globals()._PersistencePayloadCodecLogic
    codec.EnableAccountPacked8191Writes = bool(account)
    codec.EnableRecordShapeWrites = bool(records)


def configure_active_run_v5(case: Any, enabled: bool) -> None:
    """Select the host-only next ActiveRun writer after the actual codec has loaded."""
    codec = case.lua.globals()._PersistencePayloadCodecLogic
    if codec is None:
        raise AssertionError('active-run v5 selection requires the actual payload codec')
    codec.EnableActiveRunV5Writes = bool(enabled)


def configure_active_run_packed_8191(case: Any, enabled: bool) -> None:
    """Select the actual reader-first writer in this host runtime, never operating flags."""
    codec = case.lua.globals()._PersistencePayloadCodecLogic
    if codec is None:
        raise AssertionError('packed ActiveRun selection requires the actual payload codec')
    codec.EnableActiveRunPacked8191Writes = bool(enabled)


def transact_cost(rows: list[dict]) -> dict[str, int]:
    return {"Get": 0, "Set": 2 * sum(row["storedCredits"] for row in rows), "Delete": 0}


def batch_cost(rows: list[dict]) -> dict[str, int]:
    return {"Get": 0, "Set": sum(row["storedCredits"] for row in rows), "Delete": 0}


def summarize_storage_events(events: list[dict]) -> dict:
    totals = {"Get": 0, "Set": 0, "Delete": 0, "nativeCalls": len(events)}
    by_phase: dict[str, dict[str, int]] = {}
    for event in events:
        method = event["method"]
        group = "List" if method == "GetPagesAndWait" else "Delete" if "Delete" in method else "Get" if "Get" in method else "Set"
        if group == "List":
            value = 1
        elif group == "Delete":
            value = len(event.get("keys", []))
        else:
            value = sum(max(1, (int(size) + 3999) // 4000)
                        for size in event.get("values", {}).values())
        if method in ("TransactSetAndWait", "TransactSetByInfoAndWait"):
            value *= 2
        totals[group] = totals.get(group, 0) + value
        phase = by_phase.setdefault(
            event["phase"], {"Get": 0, "Set": 0, "Delete": 0, "calls": 0})
        phase[group] = phase.get(group, 0) + value
        phase["calls"] += 1
    return {"totals": totals, "byPhase": by_phase}


def load_replay(path: Path) -> dict:
    raw = path.read_bytes()
    text = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("utf-8-sig")
    marker = "REPLAY_CYCLE_COMPARISON "
    rows = [json.loads(line.split(marker, 1)[1]) for line in text.splitlines() if marker in line]
    if not rows:
        raise ValueError("latest replay evidence has no comparison")
    _, selected = max(enumerate(rows), key=lambda pair: (pair[1]["after"].get("battleCount", 0), pair[0]))
    return {
        "source": str(path.relative_to(ROOT)),
        "sourceSha256": sha_file(path),
        "input": selected["input"],
        "after": selected["after"],
    }


def checkpoint_row(codec: CodecMeter, logical: str) -> dict:
    stored = codec.encode("ActiveRun", logical)
    total = len(stored.encode("utf-8"))
    chunks, remaining = [], total
    while remaining:
        size = min(280000, remaining)
        chunks.append(size)
        remaining -= size
    if not chunks or len(chunks) > 8:
        raise AssertionError(f"checkpoint chunk bound violated: {len(chunks)}")
    return {
        "key": "ActiveRun",
        "logicalBytes": len(logical.encode("utf-8")),
        "storedBytes": total,
        "storedSha256": sha_text(stored),
        "chunkCount": len(chunks),
        "chunkBytes": chunks,
        "maxChunks": 8,
        "storedCredits": sum(max(1, math.ceil(size / 4000)) for size in chunks),
    }


def measure_login(codec: CodecMeter) -> dict:
    login_fixture.LoginHookFailureRegression.setUpClass()
    case = login_fixture.LoginHookFailureRegression()
    case.setUp()
    lua = case.lua
    lua.execute("""
        finish_login()
        assert(writes == 1)
        assert(table.concat(hook_order, ',') == 'LOGIN_FACT,MAILBOX_MAINTENANCE,GLOBAL_MAIL,PERSONAL_MAIL')
        probeLoginPayload = outbox.PayloadJson
        probeLoginReceipt = outbox:GetData().pending['login:login-test-user:day:1'] ~= nil
    """)
    logical = str(lua.globals().probeLoginPayload)
    row = codec.row("GameplayFactOutbox", logical)

    failed = login_fixture.LoginHookFailureRegression()
    failed.setUp()
    flua = failed.lua
    flua.execute("""
        storage_code = 1000001
        finish_login()
        probeFailurePayload = outbox.PayloadJson
        probeFailureDirty = coordinator:IsDirty()
        probeFailureReady = manager.RequestReady
    """)
    return {
        "scope": "post-load login hooks; bootstrap reads/default creation and real mail side effects remain outside",
        "success": {
            "storageMethod": "TransactSetAndWait",
            "payloads": [row],
            "cost": transact_cost([row]),
            "finalLogicalSha256": sha_text(logical),
            "attendanceReceiptPresent": bool(lua.globals().probeLoginReceipt),
            "hookOrder": ["LOGIN_FACT", "MAILBOX_MAINTENANCE", "GLOBAL_MAIL", "PERSONAL_MAIL"],
        },
        "originalFailure": {
            "injectedStorageCode": 1000001,
            "terminalReason": "ATOMIC_COMMIT_UNCERTAIN",
            "requestReady": bool(flua.globals().probeFailureReady),
            "dirtyForRetry": bool(flua.globals().probeFailureDirty),
            "receiptPayloadSha256": sha_text(str(flua.globals().probeFailurePayload)),
        },
        "_logicalPayload": logical,
    }


def measure_dispatch(codec: CodecMeter, carried_login_outbox: str) -> dict:
    dispatch_fixture.AutoStartSchemaRetryRegression.setUpClass()
    case = dispatch_fixture.AutoStartSchemaRetryRegression()
    case.setUp()
    lua, g = case.lua, case.lua.globals()
    g.probeCarriedLoginOutbox = carried_login_outbox
    lua.execute("""
        probeCarryOutbox = {PayloadJson=probeCarriedLoginOutbox}
        local priorGetComponent = owner.GetComponent
        owner.GetComponent = function(self, name)
            if name == 'script.PlayerGameplayFactOutboxComponent' then return probeCarryOutbox end
            return priorGetComponent(self, name)
        end
        probeCarryBefore = probeCarryOutbox.PayloadJson
    """)
    opening = {"PendingJobs": str(g.pending.PayloadJson), "Resources": str(g.resources.PayloadJson)}
    result = g.startRequest()
    if not result.ok:
        raise AssertionError(f"dispatch failed: {result.code}")
    active = g.assertCommittedStart()
    job_id = str(active.jobId)
    squad_id = str(active.snapshot.squadId)
    aggregate = [
        codec.row("PendingJobs", str(g.durable["PendingJobs"])),
        codec.row("Resources", str(g.durable["Resources"])),
    ]
    dispatch_records = {str(k): str(v) for k, v in g.dispatchRecords.items()}
    checkpoint_records = {str(k): str(v) for k, v in g.checkpointRecords.items()}
    if len(dispatch_records) != 1 or len(checkpoint_records) != 1:
        raise AssertionError("dispatch fixture did not create one dispatch archive and one checkpoint")
    dispatch_key, frozen_raw = next(iter(dispatch_records.items()))
    _, checkpoint_logical = next(iter(checkpoint_records.items()))
    frozen = {
        "key": dispatch_key,
        "storedBytes": len(frozen_raw.encode("utf-8")),
        "storedCredits": value_credits(frozen_raw),
        "storedSha256": sha_text(frozen_raw),
    }
    checkpoint = checkpoint_row(codec, checkpoint_logical)
    before_counts = {
        "aggregate": int(g.aggregateAttempts),
        "dispatch": len(g.dispatchWrites),
        "checkpoint": len(g.savedCheckpoints),
    }
    g.assertNoDuplicateStart()
    lua.execute("probeCarryAfter = probeCarryOutbox.PayloadJson")
    after_counts = {
        "aggregate": int(g.aggregateAttempts),
        "dispatch": len(g.dispatchWrites),
        "checkpoint": len(g.savedCheckpoints),
    }
    if before_counts != after_counts:
        raise AssertionError("duplicate dispatch produced storage work")
    if str(g.probeCarryBefore) != carried_login_outbox or str(g.probeCarryAfter) != carried_login_outbox:
        raise AssertionError("dispatch changed the carried login outbox")
    # The fixture class owns one shared Lua runtime. Snapshot the successful path
    # before constructing the injected-failure case below, whose setUp() resets globals.
    success_pending = str(g.durable["PendingJobs"])
    success_resources = str(g.durable["Resources"])
    success_carried_outbox = str(g.probeCarryAfter)
    cost = add_cost(
        {"Set": frozen["storedCredits"]},
        {"Set": checkpoint["storedCredits"]},
        transact_cost(aggregate),
    )

    failed = dispatch_fixture.AutoStartSchemaRetryRegression()
    failed.setUp()
    fg = failed.lua.globals()
    before_failed = {"PendingJobs": str(fg.pending.PayloadJson), "Resources": str(fg.resources.PayloadJson)}
    fg.startFailure = "AGGREGATE"
    rejected = fg.startRequest()
    failure = {
        "code": str(rejected.code),
        "aggregateAttempts": int(fg.aggregateAttempts),
        "savedCheckpointCandidates": len(fg.savedCheckpoints),
        "dispatchArchiveCandidates": len(fg.dispatchWrites),
        "rollbackPreservedPendingJobs": str(fg.pending.PayloadJson) == before_failed["PendingJobs"],
        "rollbackPreservedResources": str(fg.resources.PayloadJson) == before_failed["Resources"],
        "candidateCleanupCostUnpriced": True,
    }
    if failure["code"] != "SAVE_FAILED" or not all(
            failure[key] for key in ("rollbackPreservedPendingJobs", "rollbackPreservedResources")):
        raise AssertionError("dispatch failure rollback contract changed")
    return {
        "scope": "actual dispatch/UoW; rival-query/public-snapshot native costs are ported and excluded",
        "success": {
            "storage": {
                "dispatchArchive": {"method": "SetAndWait", **frozen},
                "initialCheckpoint": {"method": "BatchSetAndWait", **checkpoint},
                "aggregate": {"method": "TransactSetAndWait", "payloads": aggregate},
            },
            "cost": cost,
            "receipts": {
                "energyOperationId": "auto-energy:retry-same-action",
                "pendingOperationId": "retry-same-action",
            },
            "openingPayloadSha256": {key: sha_text(value) for key, value in opening.items()},
            "finalPayloadSha256": {
                "PendingJobs": sha_text(success_pending),
                "Resources": sha_text(success_resources),
                "carriedGameplayFactOutbox": sha_text(success_carried_outbox),
            },
            "carriedLoginOutboxExact": success_carried_outbox == carried_login_outbox,
            "jobId": job_id,
            "squadId": squad_id,
            "duplicateStorageCountsBefore": before_counts,
            "duplicateStorageCountsAfter": after_counts,
            "duplicatePrevented": before_counts == after_counts,
        },
        "originalFailure": failure,
        "_logicalPayloads": {
            "PendingJobs": success_pending,
            "Resources": success_resources,
            "GameplayFactOutbox": success_carried_outbox,
        },
        "_jobId": job_id,
        "_squadId": squad_id,
    }


def measure_connected_dispatch(codec: CodecMeter, carried_login_outbox: str) -> dict:
    """Run the authored dispatch with the current checkpoint codec/storage body.

    The existing dispatch regression normally replaces checkpoint storage with a
    schema-focused port.  This connected case keeps its authored dispatch/UoW
    fixture but restores the current ExplorationCheckpointStorageLogic so the
    published PendingJobs reference and the checkpoint bytes can be handed to
    the cycle fixture without inventing a replacement job/session identity.
    """
    dispatch_fixture.AutoStartSchemaRetryRegression.setUpClass()
    case = dispatch_fixture.AutoStartSchemaRetryRegression()
    case.setUp()
    h, lua, g = case.h, case.lua, case.lua.globals()
    h.classes.pop("ExplorationCheckpointStorageLogic", None)
    h.load_class("ExplorationCheckpointStorageLogic")
    connect_actual_codec(h)
    g.connectedActiveRunDescriptor = lua.table_from(codec.rows["ActiveRun"], recursive=True)
    g.connectedLoginOutbox = carried_login_outbox
    lua.execute("""
        _PersistenceDomainRegistryLogic.ActiveRunKey='ActiveRun'
        local previousDescriptor=_PersistenceDomainRegistryLogic.GetDescriptor
        _PersistenceDomainRegistryLogic.GetDescriptor=function(self,key)
            if key=='ActiveRun' then return connectedActiveRunDescriptor end
            return previousDescriptor(self,key)
        end
        connectedStorageRecords={}
        connectedStorageIo={}
        local function record(method,values,keys)
            local row={method=method,values={},keys=keys or {}}
            if values then for key,value in pairs(values) do row.values[key]=#value end end
            table.insert(connectedStorageIo,row)
        end
        local storage={}
        function storage:BatchSetAndWait(values)
            record('BatchSetAndWait',values)
            local keys={}
            for key,value in pairs(values) do connectedStorageRecords[key]=value;table.insert(keys,key) end
            return 0,keys
        end
        function storage:BatchGetAndWait(keys)
            local values,rows={},{}
            for _,key in ipairs(keys) do
                values[key]=connectedStorageRecords[key] or ''
                if connectedStorageRecords[key] ~= nil then
                    table.insert(rows,{KeyInfo={Key=key},Value=connectedStorageRecords[key]})
                end
            end
            record('BatchGetAndWait',values,keys)
            return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
        end
        function storage:BatchDeleteAndWait(keys)
            record('BatchDeleteAndWait',nil,keys)
            for _,key in ipairs(keys) do connectedStorageRecords[key]=nil end
            return 0,keys
        end
        _DataStorageService={GetUserDataStorage=function(_,profile)
            assert(profile==owner.PlayerComponent.ProfileCode);return storage end}
        connectedCarryOutbox={PayloadJson=connectedLoginOutbox}
        local priorGetComponent=owner.GetComponent
        owner.GetComponent=function(self,name)
            if name=='script.PlayerGameplayFactOutboxComponent' then return connectedCarryOutbox end
            return priorGetComponent(self,name)
        end
        -- Match the existing cycle/frozen probe's documented five-node
        -- presentation completion. The schema fixture intentionally omits edge
        -- identities that the real client projection requires.
        local priorLayout=_AutoExplorationLogic.BuildDungeonLayoutSnapshotForSession
        _AutoExplorationLogic.BuildDungeonLayoutSnapshotForSession=function(self,seed,definition,id)
            local layout=priorLayout(self,seed,definition,id)
            local graph=layout.graph
            graph.presentationEdges={}
            for index,edge in ipairs(graph.edgeOrder) do
                edge.edgeId=edge.edgeId or ('fixture-edge-'..index)
                table.insert(graph.presentationEdges,{edgeId=edge.edgeId,
                    fromNodeId=edge.fromNodeId,toNodeId=edge.toNodeId,
                    presentationOrder=index,presentationKey=edge.edgeId})
            end
            for index,node in ipairs(graph.presentationNodes or {}) do
                node.presentationOrder=index;node.presentationKey=node.nodeId
            end
            return layout
        end
    """)
    result = g.startRequest()
    if not result.ok:
        raise AssertionError(f"connected dispatch failed: {result.code}")
    active = g.pending.GetData(g.pending).jobs["AUTO:S1"]
    if active is None:
        raise AssertionError("connected dispatch did not publish AUTO:S1")
    job_id = str(active.jobId)
    squad_id = str(active.snapshot.squadId)
    pending_raw = str(g.durable["PendingJobs"])
    resources_raw = str(g.durable["Resources"])
    if str(g.connectedCarryOutbox.PayloadJson) != carried_login_outbox:
        raise AssertionError("connected dispatch changed carried login outbox")
    reference = json.loads(str(g._HttpService.JSONEncode(g._HttpService, active.liveCheckpoint)))
    records = {str(key): str(value) for key, value in g.connectedStorageRecords.items()}
    checkpoint_keys = [f"{reference['prefix']}:{index}"
                       for index in range(1, int(reference["count"]) + 1)]
    if any(key not in records for key in checkpoint_keys):
        raise AssertionError("connected dispatch checkpoint chunks are incomplete")
    stored_checkpoint = "".join(records[key] for key in checkpoint_keys)
    if len(stored_checkpoint.encode("utf-8")) != int(reference["bytes"]):
        raise AssertionError("connected dispatch checkpoint reference byte count changed")
    checkpoint_logical = codec.decode("ActiveRun", stored_checkpoint)
    checkpoint_session = json.loads(checkpoint_logical)
    if checkpoint_session.get("jobId") != job_id or checkpoint_session.get("run", {}).get("runId") != job_id:
        raise AssertionError("connected dispatch checkpoint identity does not match published job")
    dispatch_records = {str(key): str(value) for key, value in g.dispatchRecords.items()}
    if len(dispatch_records) != 1:
        raise AssertionError("connected dispatch did not produce exactly one dispatch archive")
    dispatch_key, frozen_raw = next(iter(dispatch_records.items()))
    aggregate = [codec.row("PendingJobs", pending_raw), codec.row("Resources", resources_raw)]
    checkpoint = {
        "storedBytes": len(stored_checkpoint.encode("utf-8")),
        "storedCredits": sum(value_credits(records[key]) for key in checkpoint_keys),
        "chunkCount": len(checkpoint_keys),
        "chunkBytes": [len(records[key].encode("utf-8")) for key in checkpoint_keys],
        "reference": reference,
        "logicalSha256": sha_text(checkpoint_logical),
    }
    archive = {
        "key": dispatch_key,
        "storedBytes": len(frozen_raw.encode("utf-8")),
        "storedCredits": value_credits(frozen_raw),
        "storedSha256": sha_text(frozen_raw),
    }
    return {
        "scope": "authored dispatch/UoW with current checkpoint codec/storage logic on host ports",
        "jobId": job_id,
        "squadId": squad_id,
        "handoff": {
            "PendingJobsSha256": sha_text(pending_raw),
            "ResourcesSha256": sha_text(resources_raw),
            "checkpointLogicalSha256": sha_text(checkpoint_logical),
            "checkpointReference": reference,
            "loginOutboxSha256": sha_text(carried_login_outbox),
        },
        "storage": {
            "dispatchArchive": archive,
            "initialCheckpoint": checkpoint,
            "aggregate": {"method": "TransactSetAndWait", "payloads": aggregate},
        },
        "cost": add_cost(
            {"Set": archive["storedCredits"]},
            {"Set": checkpoint["storedCredits"]},
            transact_cost(aggregate)),
        "_pending": pending_raw,
        "_resources": resources_raw,
        "_loginOutbox": carried_login_outbox,
        "_checkpointLogical": checkpoint_logical,
        "_checkpointRecords": records,
        "_dispatchArchive": frozen_raw,
    }


def measure_connected_cycle(codec: CodecMeter, dispatch: dict) -> dict:
    """Continue the exact dispatch job through one move/battle/ACK/reconnect."""
    replay = cycle_probe.produce_replays(1000, 1)[0]
    initial_session = json.loads(dispatch["_checkpointLogical"])
    case = cycle_probe.prepare_cycle([replay], initial_session=initial_session)
    lua, g = case.lua, case.lua.globals()
    g.connectedPendingInput = dispatch["_pending"]
    g.connectedResourcesInput = dispatch["_resources"]
    g.connectedOutboxInput = dispatch["_loginOutbox"]
    g.connectedJobId = dispatch["jobId"]
    g.connectedSquadId = dispatch["squadId"]
    g.connectedCheckpointRecords = lua.table_from(dispatch["_checkpointRecords"], recursive=True)
    lua.execute("""
        -- Drop only the synthetic preparation records. The connected job/session
        -- identity comes entirely from the dispatch stage above.
        cycleRecords={}
        for key,value in pairs(connectedCheckpointRecords) do cycleRecords[key]=value end
        cycleRecords.PendingJobs=connectedPendingInput
        cycleRecords.Resources=connectedResourcesInput
        cycleRecords.GameplayFactOutbox=connectedOutboxInput
        pending:RestorePayload(connectedPendingInput)
        pending._T={}
        cycleIo={}
        cycleArchiveValues={}

        function connectedJob()
            return pending:CreateWorkingCopy().jobs['AUTO:'..connectedSquadId]
        end
        function connectedCall(command,battleId,action)
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+2
            local current=connectedJob()
            assert(current~=nil and current.jobId==connectedJobId)
            local result=_LiveAutoExplorationApplicationLogic:Execute(owner,connectedJobId,command,
                _HttpService:JSONEncode({squadId=connectedSquadId,battleId=battleId or ''}),
                current.version,action)
            assert(result.ok,result.code)
            return result.payloadJson
        end
        function connectedBootstrapSubsetRead()
            cyclePhase='CONNECTED_BOOTSTRAP_SUBSET'
            local code,pages=cycleStorage:BatchGetAndWait(
                {'PendingJobs','Resources','GameplayFactOutbox'})
            assert(code==0)
            local found={}
            for _,row in ipairs(pages:GetCurrentPageDatas()) do found[row.KeyInfo.Key]=row.Value end
            assert(found.PendingJobs==connectedPendingInput)
            assert(found.Resources==connectedResourcesInput)
            assert(found.GameplayFactOutbox==connectedOutboxInput)
        end
        function connectedReconnect()
            cyclePhase='CONNECTED_RECONNECT'
            local code,pages=cycleStorage:BatchGetAndWait({'PendingJobs'})
            assert(code==0)
            local rows=pages:GetCurrentPageDatas()
            assert(#rows==1 and rows[1].Value==cycleRecords.PendingJobs)
            pending:RestorePayload(rows[1].Value)
            pending._T={}
            return connectedCall('AUTO_LOAD','','connected-reload')
        end
        function connectedSessionJson()
            local current=connectedJob()
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,current)
            assert(loaded.ok,loaded.code)
            return _HttpService:JSONEncode(loaded.value)
        end
    """)
    g.connectedBootstrapSubsetRead()
    lua.globals().cyclePhase = "MOVE"
    move = json.loads(str(g.connectedCall("AUTO_STEP", "", "connected-move")))
    lua.globals().cyclePhase = "BATTLE"
    battle = json.loads(str(g.connectedCall("AUTO_STEP", "", "connected-battle")))
    battle_id = battle["run"]["pendingBattleId"]
    if not battle_id:
        diagnostic = json.loads(str(g.connectedSessionJson()))
        raise AssertionError("connected battle did not publish a pending battle id: "
                             + json.dumps({"battle": battle, "steps": diagnostic.get("steps"),
                                           "replays": len(diagnostic.get("run", {}).get(
                                               "autoBattleReplays", [])),
                                           "job": json.loads(str(g.cycleRecords["PendingJobs"]))[
                                               "jobs"][f"AUTO:{dispatch['squadId']}"]},
                                          sort_keys=True))
    lua.globals().cyclePhase = "CONNECTED_ACK"
    ack = json.loads(str(g.connectedCall("AUTO_ACK_REPLAY", battle_id, "connected-ack")))
    reconnect = json.loads(str(g.connectedReconnect()))
    final_session_raw = str(g.connectedSessionJson())
    final_session = json.loads(final_session_raw)
    final_pending = str(g.cycleRecords["PendingJobs"])
    final_resources = str(g.cycleRecords["Resources"])
    final_job = json.loads(final_pending)["jobs"][f"AUTO:{dispatch['squadId']}"]
    if final_job["jobId"] != dispatch["jobId"] or final_session["jobId"] != dispatch["jobId"]:
        raise AssertionError("connected cycle regenerated the dispatch job identity")
    if final_resources != dispatch["_resources"]:
        raise AssertionError("connected cycle changed dispatch Resources")
    generated_replay = final_session["run"].get("autoBattleReplays", [{}])[0].get("replay")
    if json.dumps(generated_replay, sort_keys=True, separators=(",", ":")) != json.dumps(
            replay, sort_keys=True, separators=(",", ":")):
        raise AssertionError("connected cycle did not retain the actual generated battle")
    events = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.cycleIo)))
    costs = summarize_storage_events(events)
    return {
        "scope": "dispatch exact PendingJobs/Resources/current checkpoint chunks -> one MOVE -> actual-produced BATTLE -> ACK -> cold reconnect",
        "jobId": dispatch["jobId"],
        "squadId": dispatch["squadId"],
        "handoffInputs": {
            "PendingJobs": {"sha256": sha_text(dispatch["_pending"]), "exactFromDispatch": True},
            "Resources": {"sha256": sha_text(dispatch["_resources"]), "exactFromDispatch": True},
            "checkpointLogical": {
                "sha256": sha_text(dispatch["_checkpointLogical"]),
                "exactFromDispatch": True,
            },
        },
        "bootstrapSubsetRead": {
            "keys": ["PendingJobs", "Resources", "GameplayFactOutbox"],
            "sameSnapshotValuesVerified": True,
            "hostPortOnly": True,
            "cost": costs["byPhase"].get(
                "CONNECTED_BOOTSTRAP_SUBSET", {"Get": 0, "Set": 0, "Delete": 0, "calls": 0}),
        },
        "commands": {
            "moveVersion": move["run"]["version"],
            "battlePendingBattleId": battle_id,
            "ackPendingBattleId": ack["run"]["pendingBattleId"],
            "reconnectVersion": reconnect["run"]["version"],
            "actualGeneratedReplaySha256": sha_text(json.dumps(
                replay, sort_keys=True, separators=(",", ":"))),
        },
        "storage": costs,
        "final": {
            "PendingJobsSha256": sha_text(final_pending),
            "ResourcesSha256": sha_text(final_resources),
            "sessionSha256": sha_json_value(final_session_raw),
            "jobId": final_job["jobId"],
            "jobState": final_job["state"],
            "jobVersion": final_job["version"],
            "sessionSteps": final_session["steps"],
            "acknowledgedBattles": final_session.get("acknowledgedBattles", 0),
            "reconnectReloadedSameVersion": reconnect["run"]["version"] == final_job["version"],
        },
        "_pending": final_pending,
        "_resources": final_resources,
        "_session": final_session_raw,
    }


def current_payloads(g: Any) -> dict[str, str]:
    return {str(key): str(value) for key, value in g.payloads().items()}


def changed_rows(codec: CodecMeter, before: dict[str, str], after: dict[str, str]) -> list[dict]:
    return [codec.row(key, after[key]) for key in sorted(after) if before.get(key) != after[key]]


def measure_settlement(codec: CodecMeter, *, login_outbox: str, dispatch_pending: str,
                       dispatch_resources: str, dispatch_job_id: str, dispatch_squad_id: str) -> dict:
    g, lua = settlement_fixture.g, settlement_fixture.lua
    g.receiptFixture()
    g.probeLoginOutboxInput = login_outbox
    g.probeDispatchPendingInput = dispatch_pending
    g.probeDispatchResourcesInput = dispatch_resources
    lua.execute("""
        pending:RestorePayload(probeDispatchPendingInput)
        resources:RestorePayload(probeDispatchResourcesInput)
        outbox:RestorePayload(probeLoginOutboxInput)
        saved = payloads()
        attempts, saveFails, stageFails, drainCalls = 0, false, false, 0
        probeSettlementInputPending = pending.PayloadJson
        probeSettlementInputResources = resources.PayloadJson
        probeSettlementInputOutbox = outbox.PayloadJson
    """)
    before = current_payloads(g)
    completed = g.completeAuto(dispatch_job_id, dispatch_squad_id)
    if not completed.ok:
        raise AssertionError(f"settlement fragment failed: {completed.code}")
    after_settlement = current_payloads(g)
    settlement_rows = changed_rows(codec, before, after_settlement)
    settlement_attempts = int(g.attempts)
    ack_action = "ack:" + dispatch_job_id
    acked = g.ackAuto(dispatch_job_id, dispatch_squad_id, ack_action)
    if not acked.ok:
        raise AssertionError(f"settlement ACK failed: {acked.code}")
    after_ack = current_payloads(g)
    ack_rows = changed_rows(codec, after_settlement, after_ack)
    ack_attempts = int(g.attempts)
    duplicate = g.ackAuto(dispatch_job_id, dispatch_squad_id, ack_action)
    if not duplicate.ok or int(g.attempts) != ack_attempts:
        raise AssertionError("duplicate settlement ACK produced storage work")
    g.probeDispatchJobId = dispatch_job_id
    g.probeDispatchSquadId = dispatch_squad_id
    lua.execute("""
        probeReceiptCount = receiptCount()
        probeCareerCount = careerCount()
        local finalPending = pending:CreateWorkingCopy()
        probeJobMissing = finalPending.jobs['AUTO:' .. probeDispatchSquadId] == nil
        probeDispatchPendingReceipt = type(finalPending.appliedOps) == 'table'
            and type(finalPending.appliedOps.entries) == 'table'
            and finalPending.appliedOps.entries['retry-same-action'] == true
        local finalResources = resources:GetData()
        probeDispatchEnergyReceipt = type(finalResources.appliedOps) == 'table'
            and finalResources.appliedOps['auto-energy:retry-same-action'] == true
        probeDispatchEnergyAmount = type(finalResources.energySpendAmounts) == 'table'
            and finalResources.energySpendAmounts['auto-energy:retry-same-action'] or nil
        local finalOutbox = _HttpService:JSONDecode(outbox.PayloadJson)
        probeAttendanceReceipt = type(finalOutbox.pending) == 'table'
            and finalOutbox.pending['login:login-test-user:day:1'] ~= nil
        probeSettlementReceipt = receipts()[probeDispatchJobId] == probeDispatchJobId
        probeOutbox = outbox.PayloadJson
        probeFinalPending = pending.PayloadJson
        probeFinalResources = resources.PayloadJson
        probeFinalCharacters = characters.PayloadJson
    """)
    input_hashes = {
        "PendingJobs": sha_text(str(g.probeSettlementInputPending)),
        "Resources": sha_text(str(g.probeSettlementInputResources)),
        "GameplayFactOutbox": sha_text(str(g.probeSettlementInputOutbox)),
    }
    if str(g.probeSettlementInputPending) != dispatch_pending:
        raise AssertionError("dispatch PendingJobs was not the exact settlement input")
    if str(g.probeSettlementInputResources) != dispatch_resources:
        raise AssertionError("dispatch Resources was not the exact settlement input")
    if str(g.probeSettlementInputOutbox) != login_outbox:
        raise AssertionError("login outbox was not the exact settlement input")
    if str(g.probeFinalResources) != dispatch_resources:
        raise AssertionError("settlement unexpectedly changed dispatch Resources")
    return {
        "scope": "actual auto finalizer/meta/outbox/ACK over dispatch PendingJobs/Resources and login outbox exact inputs; reward generation, RunHistory and native cleanup are unpriced",
        "handoffInputs": {
            "PendingJobs": {"sha256": input_hashes["PendingJobs"], "exactFromDispatch": True},
            "Resources": {"sha256": input_hashes["Resources"], "exactFromDispatch": True},
            "GameplayFactOutbox": {"sha256": input_hashes["GameplayFactOutbox"], "exactFromLogin": True},
        },
        "settlement": {
            "storageMethod": "TransactSetAndWait",
            "payloads": settlement_rows,
            "cost": transact_cost(settlement_rows),
            "attemptsAfter": settlement_attempts,
        },
        "ack": {
            "storageMethod": "TransactSetAndWait",
            "payloads": ack_rows,
            "cost": transact_cost(ack_rows),
            "attemptsAfter": ack_attempts,
        },
        "receipts": {
            "lastSettledAutoRunIdsCount": int(lua.globals().probeReceiptCount),
            "careerExpeditionCount": int(lua.globals().probeCareerCount),
            "loginAttendanceReceiptSurvived": bool(lua.globals().probeAttendanceReceipt),
            "dispatchPendingOperationReceiptSurvived": bool(lua.globals().probeDispatchPendingReceipt),
            "dispatchEnergyReceiptSurvived": bool(lua.globals().probeDispatchEnergyReceipt),
            "dispatchEnergySpendAmount": lua.globals().probeDispatchEnergyAmount,
            "settlementRunReceiptPresent": bool(lua.globals().probeSettlementReceipt),
            "factOutboxPayloadSha256": sha_text(str(lua.globals().probeOutbox)),
        },
        "finalState": {
            "PendingJobsSha256": sha_text(str(lua.globals().probeFinalPending)),
            "ResourcesSha256": sha_text(str(lua.globals().probeFinalResources)),
            "CharactersSha256": sha_text(str(lua.globals().probeFinalCharacters)),
            "GameplayFactOutboxSha256": sha_text(str(lua.globals().probeOutbox)),
            "resourcesUnchangedFromDispatch": str(lua.globals().probeFinalResources) == dispatch_resources,
        },
        "terminalJobRemoved": bool(lua.globals().probeJobMissing),
        "duplicateAckPrevented": True,
        "duplicateAckStorageAttempts": {"before": ack_attempts, "after": int(g.attempts)},
        "_finalPayloads": {
            "PendingJobs": str(lua.globals().probeFinalPending),
            "Resources": str(lua.globals().probeFinalResources),
            "Characters": str(lua.globals().probeFinalCharacters),
            "GameplayFactOutbox": str(lua.globals().probeOutbox),
        },
    }


def measure_connected_settlement(codec: CodecMeter, *, login_outbox: str,
                                 cycle: dict, dispatch_job_id: str,
                                 dispatch_squad_id: str) -> dict:
    """Feed the cycle's exact job/session boundary into the actual finalizer/ACK.

    Reward generation and the RUNNING->SETTLEMENT completion decision are still
    outside this fixture.  The wrapper changes only those missing completion
    fields; it keeps the exact cycle PendingJobs job, id, live checkpoint,
    Resources and session-derived replay state.
    """
    g, lua = settlement_fixture.g, settlement_fixture.lua
    g.receiptFixture()
    g.connectedPendingInput = cycle["_pending"]
    g.connectedResourcesInput = cycle["_resources"]
    g.connectedOutboxInput = login_outbox
    g.connectedSessionInput = lua.table_from(json.loads(cycle["_session"]), recursive=True)
    g.connectedJobId = dispatch_job_id
    g.connectedSquadId = dispatch_squad_id
    lua.execute("""
        pending:RestorePayload(connectedPendingInput)
        resources:RestorePayload(connectedResourcesInput)
        outbox:RestorePayload(connectedOutboxInput)
        saved=payloads()
        attempts,saveFails,stageFails,drainCalls=0,false,false,0
        connectedCleanupRequested=''
        -- Native cleanup remains explicitly unpriced by this legacy finalizer
        -- fixture; observe the current storage boundary, not its retired owner.
        _LiveExplorationCheckpointStorageLogic=_LiveExplorationCheckpointStorageLogic or {}
        _LiveExplorationCheckpointStorageLogic.DeleteSession=function(_,entity,job,readContext)
            assert(entity==owner);connectedCleanupRequested=job.jobId
        end
        connectedInputPending=pending.PayloadJson
        connectedInputResources=resources.PayloadJson
        connectedInputOutbox=outbox.PayloadJson
        connectedInputSession=_HttpService:JSONEncode(connectedSessionInput)

        function completeConnectedAuto(id,squad,session)
            local unit=_PersistenceUnitOfWorkLogic:Begin(owner,{
                {target=characters,domainKey='Characters'},
                {target=pending,domainKey='PendingJobs'},
                {target=outbox,domainKey='GameplayFactOutbox'}})
            assert(unit.ok)
            local data=pending:CreateWorkingCopy()
            local job=data.jobs[pending:AutoJobKey(squad)]
            assert(job~=nil and job.jobId==id)
            local player=session.run.parties[session.run.playerPartyId]
            local memberIds={}
            for _,snapshot in ipairs(player.snapshots or {}) do
                table.insert(memberIds,snapshot.characterId)
            end
            -- Missing from this fixture: the real finished-run/reward producer.
            -- Preserve the connected job and derive replay facts from its exact session.
            job.state='SETTLEMENT'
            job.completeAtUtcMs=1234
            job.result={status='COMPLETE',
                replay={memberIds=memberIds,playerPartyId=session.run.playerPartyId,
                    parties=_HttpService:JSONDecode(_HttpService:JSONEncode(session.run.parties))},
                settlement={cargo={retainedBp=9000}}}
            pending:ReplaceData(data)
            local app=_ExplorationSettlementServiceLogic
            app:ApplyAutoCharacterMeta(owner,characters,pending,data,job)
            return app:ClaimAutoFinalizeResponse(owner,unit,{pending=pending},data,
                {ok=true,code='OK',mutated=true,job=job},{mutated=false},id)
        end
    """)
    before = current_payloads(g)
    completed = g.completeConnectedAuto(dispatch_job_id, dispatch_squad_id, g.connectedSessionInput)
    if not completed.ok:
        raise AssertionError(f"connected settlement finalizer failed: {completed.code}")
    after_settlement = current_payloads(g)
    settlement_rows = changed_rows(codec, before, after_settlement)
    settlement_attempts = int(g.attempts)
    ack_action = "ack:" + dispatch_job_id
    acked = g.ackAuto(dispatch_job_id, dispatch_squad_id, ack_action)
    if not acked.ok:
        raise AssertionError(f"connected settlement ACK failed: {acked.code}")
    after_ack = current_payloads(g)
    ack_rows = changed_rows(codec, after_settlement, after_ack)
    ack_attempts = int(g.attempts)
    duplicate = g.ackAuto(dispatch_job_id, dispatch_squad_id, ack_action)
    if not duplicate.ok or int(g.attempts) != ack_attempts:
        raise AssertionError("connected duplicate settlement ACK produced storage work")
    lua.execute("""
        connectedFinalPending=pending.PayloadJson
        connectedFinalResources=resources.PayloadJson
        connectedFinalOutbox=outbox.PayloadJson
        connectedJobMissing=pending:CreateWorkingCopy().jobs['AUTO:'..connectedSquadId]==nil
        connectedReceipt=receipts()[connectedJobId]==connectedJobId
        connectedReceiptCount=receiptCount()
        connectedCareerCount=careerCount()
        local fact=_HttpService:JSONDecode(outbox.PayloadJson)
        connectedLoginReceipt=type(fact.pending)=='table'
            and fact.pending['login:login-test-user:day:1']~=nil
        local r=resources:GetData()
        connectedEnergyReceipt=type(r.appliedOps)=='table'
            and r.appliedOps['auto-energy:retry-same-action']==true
    """)
    if str(g.connectedInputPending) != cycle["_pending"]:
        raise AssertionError("connected cycle PendingJobs was not settlement input")
    if str(g.connectedInputResources) != cycle["_resources"]:
        raise AssertionError("connected cycle Resources was not settlement input")
    if json.loads(str(g.connectedInputSession)) != json.loads(cycle["_session"]):
        raise AssertionError("connected cycle session was not settlement input")
    if str(g.connectedFinalResources) != cycle["_resources"]:
        raise AssertionError("connected settlement unexpectedly changed Resources")
    return {
        "scope": "exact cycle job/session boundary -> session-derived completed envelope -> actual auto finalizer/ACK",
        "handoffInputs": {
            "PendingJobs": {"sha256": sha_text(cycle["_pending"]), "exactFromCycle": True},
            "Resources": {"sha256": sha_text(cycle["_resources"]), "exactFromCycle": True},
            "session": {"sha256": sha_json_value(cycle["_session"]), "exactFromCycle": True},
            "jobId": dispatch_job_id,
            "squadId": dispatch_squad_id,
        },
        "portedCompletionBoundary": {
            "state": "SETTLEMENT",
            "resultStatus": "COMPLETE",
            "cargoRetainedBp": 9000,
            "rewardGenerationExecuted": False,
            "runHistoryExecuted": False,
            "note": "Replay member/party facts come from the exact cycle session; completion/cargo values remain the existing fixture port.",
        },
        "settlement": {
            "storageMethod": "TransactSetAndWait",
            "payloads": settlement_rows,
            "cost": transact_cost(settlement_rows),
            "attemptsAfter": settlement_attempts,
        },
        "ack": {
            "storageMethod": "TransactSetAndWait",
            "payloads": ack_rows,
            "cost": transact_cost(ack_rows),
            "attemptsAfter": ack_attempts,
        },
        "receipts": {
            "settlementRunReceiptPresent": bool(g.connectedReceipt),
            "receiptCount": int(g.connectedReceiptCount),
            "loginAttendanceReceiptSurvived": bool(g.connectedLoginReceipt),
            "dispatchEnergyReceiptSurvived": bool(g.connectedEnergyReceipt),
        },
        "terminalJobRemoved": bool(g.connectedJobMissing),
        "duplicateAckPrevented": True,
        "checkpointCleanupRequestedForSameJob": str(g.connectedCleanupRequested) == dispatch_job_id,
        "checkpointCleanupNativeIoExecuted": False,
        "characterMeta": {
            "fixtureCareerCount": int(g.connectedCareerCount),
            "connectedRosterMatchedFixtureCharacters": False,
            "note": "The lifecycle settlement fixture owns a different character roster, so connected member career effects are not claimed.",
        },
        "final": {
            "PendingJobsSha256": sha_text(str(g.connectedFinalPending)),
            "ResourcesSha256": sha_text(str(g.connectedFinalResources)),
            "GameplayFactOutboxSha256": sha_text(str(g.connectedFinalOutbox)),
        },
        "_finalOutbox": str(g.connectedFinalOutbox),
    }


def measure_leave(codec: CodecMeter, final_outbox: str) -> dict:
    h = create_harness()
    lua = h.lua
    h.load_class("MasterDataValueLogic", {"ContainsEveryKey"})
    h.load_class("PlayerSaveCoordinatorComponent")
    logical = final_outbox
    stored = codec.encode("GameplayFactOutbox", logical)
    lua.globals().probe_leave_payload = stored
    lua.execute("""
        _PersistenceDomainRegistryLogic.GetStorageKeys=function() return {'GameplayFactOutbox'} end
        _PersistenceDomainRegistryLogic.GetDescriptor=function() return {maxBytes=280000,warnBytes=240000} end
        _PersistenceDomainRegistryLogic.ResourcesKey='Resources'
        _PersistenceDomainRegistryLogic.PendingJobsKey='PendingJobs'
        _PersistenceDomainRegistryLogic.CollectPayloadsResult=function()
            return {ok=true,values={GameplayFactOutbox=probe_leave_payload}}
        end
        _PersistenceBootstrapWriteBatchLogic={ReportAutosaveWriteBudget=function() return {ok=true} end}

        local function runLeave(profileCode, dirty)
            local state={calls=0,payload=nil}
            local manager={RequestReady=true,LoadComplete=true,LoadSucceeded=true,IsLoading=false,
                UnsafeSession=false,BlockUnsafeSaves=function(self,reason) self.blockReason=reason end}
            local coordinator=nil
            local owner={PlayerComponent={ProfileCode=profileCode},GetComponent=function(self,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
            end}
            local storage={BatchSetAndWait=function(_,values)
                state.calls=state.calls+1
                state.payload=values.GameplayFactOutbox
                return 0,{'GameplayFactOutbox'}
            end}
            _DataStorageService={GetUserDataStorage=function() return storage end}
            coordinator=setmetatable({Entity=owner,WriteInProgress=false,OperationInProgress=false,Closing=false},
                {__index=_PlayerSaveCoordinatorComponent})
            coordinator:Initialize()
            if dirty then coordinator:MarkDomainDirty('GameplayFactOutbox') end
            local ok=coordinator:FlushOnLeave()
            return {
                ok=ok,calls=state.calls,payload=state.payload,
                dirtyAfter=coordinator:IsDirty(),closing=coordinator.Closing,
                requestReady=manager.RequestReady,loadComplete=manager.LoadComplete,
                loadSucceeded=manager.LoadSucceeded
            }
        end

        cleanLeave=runLeave('leave-clean',false)
        dirtyLeave=runLeave('leave-dirty',true)
    """)
    clean = lua.globals().cleanLeave
    dirty = lua.globals().dirtyLeave
    if not clean.ok or int(clean.calls) != 0:
        raise AssertionError("clean leave unexpectedly wrote")
    if not dirty.ok or int(dirty.calls) != 1:
        raise AssertionError("dirty leave did not make one batch write")
    if str(dirty.payload) != stored:
        raise AssertionError("dirty leave payload differed from settlement final outbox")
    if bool(dirty.dirtyAfter):
        raise AssertionError("dirty leave remained dirty after successful batch write")
    for name, fixture in (("clean", clean), ("dirty", dirty)):
        if not bool(fixture.closing):
            raise AssertionError(f"{name} leave did not close coordinator")
        if bool(fixture.requestReady) or bool(fixture.loadComplete) or bool(fixture.loadSucceeded):
            raise AssertionError(f"{name} leave did not close manager load flags")
    row = {
        "key": "GameplayFactOutbox",
        "storedBytes": len(stored.encode("utf-8")),
        "storedCredits": value_credits(stored),
        "storedSha256": sha_text(stored),
    }
    return {
        "actualMethod": "PlayerSaveCoordinatorComponent.FlushOnLeave",
        "input": {
            "logicalSha256": sha_text(logical),
            "exactFromSettlementFinalOutbox": True,
        },
        "cleanCommittedPath": {
            "storageCalls": 0,
            "cost": zero_cost(),
            "closing": bool(clean.closing),
            "requestReadyAfterLeave": bool(clean.requestReady),
            "loadCompleteAfterLeave": bool(clean.loadComplete),
            "loadSucceededAfterLeave": bool(clean.loadSucceeded),
        },
        "dirtyFallbackPath": {
            "storageCalls": 1,
            "storageMethod": "BatchSetAndWait",
            "payloads": [row],
            "cost": batch_cost([row]),
            "payloadExact": str(dirty.payload) == stored,
            "dirtyAfterLeave": bool(dirty.dirtyAfter),
            "closing": bool(dirty.closing),
            "requestReadyAfterLeave": bool(dirty.requestReady),
            "loadCompleteAfterLeave": bool(dirty.loadComplete),
            "loadSucceededAfterLeave": bool(dirty.loadSucceeded),
        },
        "note": "composite uses the clean zero-write leave; dirty fallback is evidence only",
    }


def source_contracts() -> dict:
    paths = {
        "accountLoginHooks": ROOT / "RootDesk/MyDesk/Player/AccountLoginHookRegistryLogic.mlua",
        "gameplayFactOutbox": ROOT / "RootDesk/MyDesk/Objectives/Application/GameplayFactOutboxLogic.mlua",
        "liveAutoApplication": ROOT / "RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua",
        "autoSimulation": ROOT / "RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua",
        "headlessCombat": ROOT / "RootDesk/MyDesk/Combat/HeadlessCombatLogic.mlua",
        "pendingJobComponent": ROOT / "RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua",
        "saveCoordinator": ROOT / "RootDesk/MyDesk/Shared/Persistence/PlayerSaveCoordinatorComponent.mlua",
        "dbManager": ROOT / "RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua",
        "unitOfWork": ROOT / "RootDesk/MyDesk/Shared/Persistence/PersistenceUnitOfWorkLogic.mlua",
        "domainRegistry": ROOT / "RootDesk/MyDesk/Shared/Persistence/PersistenceDomainRegistryLogic.mlua",
        "payloadCodec": ROOT / "RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua",
        "sessionOwnership": ROOT / "RootDesk/MyDesk/Shared/Persistence/PersistenceSessionOwnershipLogic.mlua",
        "persistenceRecovery": ROOT / "RootDesk/MyDesk/Shared/Persistence/PersistenceRecoveryLogic.mlua",
        "facilityJobApplication": ROOT / "RootDesk/MyDesk/Facility/Application/FacilityJobApplicationLogic.mlua",
        "pendingJobSupport": ROOT / "RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua",
        "settlementApplication": ROOT / "RootDesk/MyDesk/Exploration/Application/ExplorationSettlementServiceLogic.mlua",
        "characterMeta": ROOT / "RootDesk/MyDesk/Character/Domain/CharacterMetaDomainLogic.mlua",
        "checkpointStorage": ROOT / "RootDesk/MyDesk/Shared/Storage/ExplorationCheckpointStorageLogic.mlua",
        "sharedStorage": ROOT / "RootDesk/MyDesk/Shared/Storage/SharedEndgameStorageLogic.mlua",
        "persistenceDomains": CATALOG / "PersistenceDomainData.csv",
        "codecAliases": CATALOG / "PersistenceCodecAliasData.csv",
        "cycleProbe": ROOT / "tools/msw/probes/credit_exploration_cycle_probe.py",
        "frozenSessionFixture": ROOT / "tools/msw/tests/exploration/frozen_session_schema_regression.py",
    }
    return {name: {"path": str(path.relative_to(ROOT)), "sha256": sha_file(path)}
            for name, path in paths.items()}


def composite(replay: dict, login: dict, dispatch: dict, settlement: dict, leave: dict) -> dict:
    cycle = replay["after"]
    cycle_totals = {group: int(cycle["totals"][group]) for group in GROUPS}
    dispatch_overlap = add_cost(cycle["byPhase"].get("INITIAL_SESSION", {}),
                                cycle["byPhase"].get("INITIAL_PENDING_COMMIT", {}))
    ack_overlap = cycle["byPhase"].get("TERMINAL_OWNER_REMOVAL_PORT", zero_cost())
    base = subtract_cost(subtract_cost(cycle_totals, dispatch_overlap), ack_overlap)
    additions = add_cost(login["success"]["cost"], dispatch["success"]["cost"],
                         settlement["settlement"]["cost"], settlement["ack"]["cost"],
                         leave["cleanCommittedPath"]["cost"])
    return {
        "method": "hash-linked partial trace with overlap replacement",
        "accountContinuityProven": False,
        "fullFlowComplete": False,
        "replayCycleTotals": cycle_totals,
        "overlapRemoved": {
            "dispatchSyntheticPhases": dispatch_overlap,
            "terminalOwnerRemovalPort": ack_overlap,
        },
        "measuredAdditions": additions,
        "compositeMeasuredTotals": add_cost(base, additions),
        "unknownOrExcludedCosts": [
            "initial account/default creation and bootstrap domain reads",
            "real welcome/global/personal mail hook side effects",
            "published session ownership acquire/release storage: acquire Get plus first-owner sortable/index Set-or-Increase or existing-owner CAS, and leave CAS release",
            "persistence migration backup graph read/set/verify/manifest storage; this is migration/repair work rather than a per-expedition steady-state charge",
            "dispatch rival snapshot query and public snapshot publication/index writes",
            "auto reward-generation domains not exercised here, including RunHistory",
            "fact-outbox Drain follow-on QuestProgress/AchievementProgress writes for this exact run",
            "failed candidate/orphan discovery and deferred cleanup",
            "native retry/page/billing semantics, network/render latency, external market/mail/LiveOps/other users",
        ],
        "claim": "measured partial cost only; no launch-capacity PASS is claimed",
    }


def connected_pipeline_summary(login: dict, dispatch: dict, cycle: dict,
                               settlement: dict, leave: dict) -> dict:
    login_cost = login["success"]["cost"]
    cycle_cost = {group: int(cycle["storage"]["totals"][group]) for group in GROUPS}
    measured = add_cost(
        login_cost, dispatch["cost"], cycle_cost,
        settlement["settlement"]["cost"], settlement["ack"]["cost"],
        leave["cleanCommittedPath"]["cost"])
    return {
        "method": "connected host trace using exact stored-value handoffs where supported",
        "accountContinuityProven": False,
        "fullFlowComplete": False,
        "sameJobIdProven": (
            dispatch["jobId"] == cycle["jobId"]
            == settlement["handoffInputs"]["jobId"]),
        "sameStoredValueHandoffsProven": all((
            cycle["handoffInputs"]["PendingJobs"]["exactFromDispatch"],
            cycle["handoffInputs"]["Resources"]["exactFromDispatch"],
            cycle["handoffInputs"]["checkpointLogical"]["exactFromDispatch"],
            settlement["handoffInputs"]["PendingJobs"]["exactFromCycle"],
            settlement["handoffInputs"]["Resources"]["exactFromCycle"],
            settlement["handoffInputs"]["session"]["exactFromCycle"],
            leave["input"]["exactFromSettlementFinalOutbox"],
        )),
        "stageCosts": {
            "loginHookWrite": login_cost,
            "dispatch": dispatch["cost"],
            "cycleIncludingBootstrapSubsetAndColdReconnect": cycle_cost,
            "settlement": settlement["settlement"]["cost"],
            "settlementAck": settlement["ack"]["cost"],
            "cleanLeave": leave["cleanCommittedPath"]["cost"],
        },
        "measuredTotals": measured,
        "unknownOrExcludedCosts": [
            "full account bootstrap reads/default creation; only the exact connected PendingJobs/Resources/GameplayFactOutbox subset read is metered",
            "published session ownership acquire/release and persistence migration/recovery native storage",
            "real welcome/global/personal mail hook side effects",
            "dispatch rival shared-storage query and public snapshot publication/index writes",
            "real RUNNING/CLAIMABLE to finished settlement producer, reward generation and RunHistory",
            "connected roster character-career effects because the settlement fixture owns a different character roster",
            "terminal live-checkpoint cleanup native I/O; only the cleanup request for the same job is observed",
            "failed candidate/orphan discovery, native retry/page/billing semantics, network/render and external systems",
        ],
        "claim": "connected partial trace only; no native/full-flow/launch-capacity PASS is claimed",
    }


def build_report(replay_path: Path) -> dict:
    path = replay_path.resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError("replay evidence must stay inside the project")
    contracts_before = source_contracts()
    codec = CodecMeter()
    replay = load_replay(path)
    login = measure_login(codec)
    dispatch = measure_dispatch(codec, login["_logicalPayload"])
    settlement = measure_settlement(
        codec,
        login_outbox=dispatch["_logicalPayloads"]["GameplayFactOutbox"],
        dispatch_pending=dispatch["_logicalPayloads"]["PendingJobs"],
        dispatch_resources=dispatch["_logicalPayloads"]["Resources"],
        dispatch_job_id=dispatch["_jobId"],
        dispatch_squad_id=dispatch["_squadId"],
    )
    leave = measure_leave(codec, settlement["_finalPayloads"]["GameplayFactOutbox"])
    connected_dispatch = measure_connected_dispatch(codec, login["_logicalPayload"])
    connected_cycle = measure_connected_cycle(codec, connected_dispatch)
    connected_settlement = measure_connected_settlement(
        codec,
        login_outbox=login["_logicalPayload"],
        cycle=connected_cycle,
        dispatch_job_id=connected_dispatch["jobId"],
        dispatch_squad_id=connected_dispatch["squadId"],
    )
    connected_leave = measure_leave(codec, connected_settlement["_finalOutbox"])
    public_login = {key: value for key, value in login.items() if not key.startswith("_")}
    public_dispatch = {key: value for key, value in dispatch.items() if not key.startswith("_")}
    public_settlement = {key: value for key, value in settlement.items() if not key.startswith("_")}
    public_connected_dispatch = {
        key: value for key, value in connected_dispatch.items() if not key.startswith("_")}
    public_connected_cycle = {
        key: value for key, value in connected_cycle.items() if not key.startswith("_")}
    public_connected_settlement = {
        key: value for key, value in connected_settlement.items() if not key.startswith("_")}
    connected_handoffs = {
        "loginOutboxToDispatchCarry": {
            "sha256": sha_text(login["_logicalPayload"]),
            "exact": dispatch["success"]["carriedLoginOutboxExact"],
            "note": "Dispatch does not own this domain; the probe carries the exact login value through the dispatch owner fixture and verifies it is untouched.",
        },
        "dispatchPendingJobsToSettlement": {
            "sha256": sha_text(dispatch["_logicalPayloads"]["PendingJobs"]),
            "exact": settlement["handoffInputs"]["PendingJobs"]["exactFromDispatch"],
        },
        "dispatchResourcesToSettlement": {
            "sha256": sha_text(dispatch["_logicalPayloads"]["Resources"]),
            "exact": settlement["handoffInputs"]["Resources"]["exactFromDispatch"],
        },
        "loginOutboxToSettlement": {
            "sha256": sha_text(dispatch["_logicalPayloads"]["GameplayFactOutbox"]),
            "exact": settlement["handoffInputs"]["GameplayFactOutbox"]["exactFromLogin"],
        },
        "settlementOutboxToLeave": {
            "sha256": sha_text(settlement["_finalPayloads"]["GameplayFactOutbox"]),
            "exact": leave["input"]["exactFromSettlementFinalOutbox"],
        },
    }
    contracts_after = source_contracts()
    changed_contracts = sorted(
        key for key in contracts_before
        if contracts_before[key]["sha256"] != contracts_after[key]["sha256"])
    report = {
        "schemaVersion": 1,
        "generatedAt": datetime.now().astimezone().isoformat(),
        "hostOnly": True,
        "makerExecuted": False,
        "nativeDataStorageExecuted": False,
        "skillsAvailable": False,
        "makerToolAvailable": False,
        "creditModel": {
            "perKey": "max(1, ceil(utf8Bytes / 4000))",
            "TransactSetAndWaitSetMultiplier": 2,
            "groupsIndependent": True,
        },
        "replay": replay,
        "login": public_login,
        "dispatch": public_dispatch,
        "settlement": public_settlement,
        "leave": leave,
        "connectedHandoffs": connected_handoffs,
        "connectedPipeline": {
            "dispatch": public_connected_dispatch,
            "cycle": public_connected_cycle,
            "settlement": public_connected_settlement,
            "leave": connected_leave,
        },
        "sourceContracts": contracts_after,
        "sourceContractsChangedDuringRun": changed_contracts,
        "measurementSourceStable": not changed_contracts,
        "persistenceOwnershipCoverage": {
            "publishedAcquireReleasePriced": False,
            "publishedAcquireReleaseClass": "per-login/per-leave",
            "migrationBackupGraphPriced": False,
            "migrationBackupGraphClass": "one-time migration/recovery",
            "note": "Current ownership/recovery source is hash-pinned, but its native Get/Increase/Set/Update and migration backup graph I/O are not executed by this host trace.",
        },
    }
    report["composite"] = composite(replay, public_login, public_dispatch, public_settlement, leave)
    report["composite"]["connectedDomainHandoffsProven"] = all(
        row["exact"] for row in connected_handoffs.values())
    report["connectedPipeline"]["summary"] = connected_pipeline_summary(
        public_login, public_connected_dispatch, public_connected_cycle,
        public_connected_settlement, connected_leave)
    link = {
        "replaySourceSha256": replay["sourceSha256"],
        "sourceContracts": {key: value["sha256"] for key, value in report["sourceContracts"].items()},
        "fragmentFinalPayloads": {
            "login": public_login["success"]["payloads"][0]["storedSha256"],
            "dispatchPending": public_dispatch["success"]["storage"]["aggregate"]["payloads"][0]["storedSha256"],
            "dispatchResources": public_dispatch["success"]["storage"]["aggregate"]["payloads"][1]["storedSha256"],
            "settlementPendingFinal": public_settlement["finalState"]["PendingJobsSha256"],
            "settlementResourcesFinal": public_settlement["finalState"]["ResourcesSha256"],
            "settlementCharactersFinal": public_settlement["finalState"]["CharactersSha256"],
            "settlementFactOutbox": public_settlement["receipts"]["factOutboxPayloadSha256"],
        },
        "connectedHandoffs": {key: value["sha256"] for key, value in connected_handoffs.items()},
        "connectedPipeline": {
            "dispatchPending": public_connected_dispatch["handoff"]["PendingJobsSha256"],
            "dispatchResources": public_connected_dispatch["handoff"]["ResourcesSha256"],
            "dispatchCheckpoint": public_connected_dispatch["handoff"]["checkpointLogicalSha256"],
            "cyclePendingFinal": public_connected_cycle["final"]["PendingJobsSha256"],
            "cycleResourcesFinal": public_connected_cycle["final"]["ResourcesSha256"],
            "cycleSessionFinal": public_connected_cycle["final"]["sessionSha256"],
            "settlementPendingFinal": public_connected_settlement["final"]["PendingJobsSha256"],
            "settlementOutboxFinal": public_connected_settlement["final"]["GameplayFactOutboxSha256"],
        },
    }
    report["traceLink"] = {
        "kind": "source-contract-and-final-payload-hash",
        "continuousAccount": False,
        "sha256": sha_text(json.dumps(link, sort_keys=True, separators=(",", ":"))),
        "parts": link,
    }
    return report


def _actual_leave(case: Any) -> dict:
    """Invoke the current UserLeaveEvent handler, observing its real synchronous save.

    Entity lookup is an engine port. Neither the handler nor FlushOnLeave is
    replaced by a success stub. The wrapper observes the otherwise-void event's
    result and preserves the original method even when the event raises.
    """
    import credit_authored_exploration_flow_probe as authored
    authored._reload(case, 'PlayerBootstrapLogic', {'OnUserLeave'})
    lua, g = case.lua, case.lua.globals()
    cleanup_methods = (
        ('DialogFlowLogic', 'Dialog/Application', 'Cancel'),
        ('OperatorPlayerDetailLogic', 'Operator/Application', 'ReleaseUser'),
        ('OperatorPlayerDirectoryLogic', 'Operator/Application', 'ReleaseUser'),
        ('OperatorAccountAuditStorageLogic', 'Operator/Storage', 'ReleaseProfile'),
        ('PlayerRequestBridgeBootstrapSupportLogic', 'Shared/Networking', 'Release'),
    )
    for name, folder, method in cleanup_methods:
        if name not in case.h.classes:
            case.h.load_class(name, {method})
        elif g['_' + name][method] is None:
            authored._install_source_method(case,
                'RootDesk/MyDesk/' + folder + '/' + name + '.mlua', name, method)
    lua.execute(r'''
        lifecycleLeaveCalled=false;lifecycleLeaveSaved=false
        local userId=owner.PlayerComponent.UserId or 'host-connected-user'
        local profileCode=owner.PlayerComponent.ProfileCode
        _DialogFlowLogic.SessionsByUserId[userId]={fixture=true}
        _OperatorPlayerDetailLogic.Snapshots[userId]={fixture=true}
        _OperatorPlayerDirectoryLogic.Queries[userId]={fixture=true}
        _OperatorPlayerDirectoryLogic.NextScanAt[userId]=1
        _OperatorAccountAuditStorageLogic.Queries[profileCode]={fixture=true}
        _UserService={GetUserEntityByUserId=function(_,id)
            if id==userId then return owner end
        end}
        local current=assert(owner:GetComponent('script.PlayerSaveCoordinatorComponent'))
        local original=current.FlushOnLeave
        current.FlushOnLeave=function(self)
            lifecycleLeaveCalled=true
            local result=original(self)
            lifecycleLeaveSaved=result==true
            return result
        end
        local ok,err=pcall(function()
            _PlayerBootstrapLogic:OnUserLeave({UserId=userId})
        end)
        current.FlushOnLeave=original
        if not ok then error(err) end
        assert(lifecycleLeaveCalled and lifecycleLeaveSaved,'actual UserLeave save failed')
        assert(_DialogFlowLogic.SessionsByUserId[userId]==nil)
        assert(_OperatorPlayerDetailLogic.Snapshots[userId]==nil)
        assert(_OperatorPlayerDirectoryLogic.Queries[userId]==nil
            and _OperatorPlayerDirectoryLogic.NextScanAt[userId]==nil)
        assert(_OperatorAccountAuditStorageLogic.Queries[profileCode]==nil)
    ''')
    coordinator = g.owner.GetComponent(g.owner, 'script.PlayerSaveCoordinatorComponent')
    manager = g.owner.GetComponent(g.owner, 'script.PlayerDBManagerComponent')
    return {'actualUserLeaveHandlerExecuted': bool(g.lifecycleLeaveCalled),
            'synchronousFlushSucceeded': bool(g.lifecycleLeaveSaved),
            'dirtyAfterLeave': bool(coordinator.IsDirty(coordinator)),
            'requestReadyAfterLeave': bool(manager.RequestReady)}


def _all_actual_domains(case: Any) -> dict[str, str]:
    g = case.lua.globals()
    return {row['key']: str(g.owner.GetComponent(g.owner, row['componentType']).PayloadJson)
            for row in case.descriptors}


def _json_diff_paths(left: Any, right: Any, path: str = '$', limit: int = 24) -> list[str]:
    """Return bounded exact paths for host evidence when authoritative JSON differs."""
    if len(path) > 512 or limit <= 0:
        return [path]
    if type(left) is not type(right):
        return [path]
    if isinstance(left, dict):
        result = []
        for key in sorted(set(left) | set(right), key=str):
            child = path + '.' + str(key)
            if key not in left or key not in right:
                result.append(child)
            else:
                result.extend(_json_diff_paths(left[key], right[key], child, limit - len(result)))
            if len(result) >= limit:
                break
        return result
    if isinstance(left, list):
        result = []
        if len(left) != len(right):
            result.append(path + '.length')
        for index, (a, b) in enumerate(zip(left, right)):
            result.extend(_json_diff_paths(a, b, path + f'[{index}]', limit - len(result)))
            if len(result) >= limit:
                break
        return result
    return [] if left == right else [path]


def _assert_all_domain_values(expected: dict[str, str], actual: dict[str, str], stage: str) -> None:
    if set(expected) != set(actual) or len(expected) != 13:
        raise AssertionError(stage + ': current 13-domain set diverged')
    different = [key for key in expected if sha_json_value(expected[key]) != sha_json_value(actual[key])]
    if different:
        paths = {key: _json_diff_paths(json.loads(expected[key]), json.loads(actual[key]))
                 for key in different}
        raise AssertionError(stage + ': authoritative values changed: '
                             + json.dumps(paths, sort_keys=True, separators=(',', ':')))


def _connected_cost(*rows: dict[str, int]) -> dict[str, int]:
    """Add only explicitly measured groups, leaving unobserved groups unknown."""
    result = add_cost(*rows)
    for group in ('ListSorted', 'List', 'ListDataStorage', 'DeleteDataStorage'):
        if any(group in row for row in rows):
            result[group] = sum(int(row.get(group, 0)) for row in rows)
    return result


def _storage_cost(totals: dict[str, int]) -> dict[str, int]:
    """Keep measured credit groups when projecting native totals into a phase.

    Native call counts and returned bytes are observations, not credit groups.
    In particular, tag queries must retain List independently of Get.
    """
    return {group: int(totals.get(group, 0))
            for group in (*GROUPS, 'ListSorted', 'List', 'ListDataStorage', 'DeleteDataStorage')
            if group in GROUPS or group in totals}


def _response_value(dto: dict[str, Any]) -> dict[str, Any]:
    """Compare the full response value, separately from native JSON member order.

    All envelope fields and every payload value remain present. Only the payload's
    JSON transport encoding is decoded; nested strings are not reinterpreted.
    """
    if not isinstance(dto, dict) or not isinstance(dto.get('payloadJson'), str):
        raise AssertionError('actual response lacks its JSON transport payload')
    return {**dto, 'payloadJson': json.loads(dto['payloadJson'])}


def _difference_meta(left: Any, right: Any, path: str = '$', depth: int = 0) -> dict:
    """A bounded first-difference witness without raw values, IDs or dynamic keys."""
    if type(left) is not type(right):
        return {'path': path, 'leftType': type(left).__name__, 'rightType': type(right).__name__}
    if depth > 64:
        return {'path': path, 'boundedDepthReached': True}
    if isinstance(left, dict):
        if set(left) != set(right):
            return {'path': path, 'leftKeyCount': len(left), 'rightKeyCount': len(right),
                    'differentKeysSha256': sha_json_value(sorted(set(left) ^ set(right)))}
        for key in sorted(left):
            label = key if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,63}', key) else '<key:' + sha_text(key)[:12] + '>'
            difference = _difference_meta(left[key], right[key], path + '.' + label, depth + 1)
            if difference:
                return difference
        return {}
    if isinstance(left, list):
        if len(left) != len(right):
            return {'path': path, 'leftLength': len(left), 'rightLength': len(right)}
        for index, (a, b) in enumerate(zip(left, right)):
            difference = _difference_meta(a, b, path + '[' + str(index) + ']', depth + 1)
            if difference:
                return difference
        return {}
    # Wrapping avoids treating a plain string as a JSON document in sha_json_value.
    return ({} if sha_json_value([left]) == sha_json_value([right]) else
            {'path': path, 'leftSha256': sha_json_value([left]), 'rightSha256': sha_json_value([right])})


def _assert_shared_read_only(before: dict, after: dict, stage: str) -> None:
    """This empty-campaign lifecycle reads shared state after dispatch, never rewrites it.

    Creating an empty native handle is not a record mutation. Nonempty namespace
    removal or any key/value change is always rejected, including unused records.
    """
    def records(stores):
        return {namespace: values for namespace, values in stores.items()
                if not namespace.startswith('USER:') and values}
    if sha_json_value(records(before)) != sha_json_value(records(after)):
        raise AssertionError(stage + ': connected shared record was lost or changed')


def _actual_cold_archive(case: Any, expected: dict[str, Any], storage_key: str) -> dict:
    """Read the actual retained archive through current methods after full bootstrap."""
    import credit_authored_exploration_flow_probe as authored
    import credit_connected_bootstrap_probe as bootstrap
    if not isinstance(expected, dict) or expected.get('storageKey') != storage_key:
        raise AssertionError('retained archive witness does not match the actual saved key')
    authored._reload(case, 'SharedEndgameStorageLogic', {'LoadUserJson'})
    authored._reload(case, 'AutoSnapshotRetentionLogic', {'LoadArchive', 'ValidateReplayManifest'})
    authored._reload(case, 'ExplorationCheckpointStorageLogic')
    authored._reload(case, 'ExplorationResultCodecLogic')
    authored._reload(case, 'DungeonResultReportLogic', {'PruneRetiredFields'})
    g = case.lua.globals()
    before = _all_actual_domains(case)
    start = len(bootstrap.plain(case, g.bootIo))
    g.bootPhase = 'ACTUAL_COLD_RETAINED_ARCHIVE_READ'
    archive = g._AutoSnapshotRetentionLogic.LoadArchive(g._AutoSnapshotRetentionLogic, g.owner, storage_key)
    if archive is None:
        recent = bootstrap.plain(case, g.bootLogs)[-8:]
        raise AssertionError('actual cold retained archive load failed: ' + json.dumps(recent))
    decoded = bootstrap.plain(case, archive)
    if sha_json_value(decoded) != sha_json_value(expected):
        raise AssertionError('actual cold archive changed complete report/replay/input data')
    _assert_all_domain_values(before, _all_actual_domains(case), 'archive read did not mutate account')
    events = bootstrap.plain(case, g.bootIo)[start:]
    storage = bootstrap.summarize(events)
    if storage['totals']['Get'] <= 0 or storage['totals']['Set'] or storage['totals']['Delete']:
        raise AssertionError('cold archive was not a read-only actual storage boundary')
    return {'completeSavedArchiveEqual': True, 'accountUnchanged': True,
            'archiveSha256': sha_json_value(decoded),
            'battleReplayCount': len(decoded.get('replay', {}).get('battleReplays', [])), 'storage': storage}


def build_actual_takeover_report(*, strategy: str = 'BOSS', max_commands: int = 192,
                                 active_run_v5: bool = False) -> dict:
    """Connect initial bootstrap to a generated battle and actual auto-to-manual handoff."""
    import copy
    import credit_authored_exploration_flow_probe as authored
    import credit_connected_bootstrap_probe as bootstrap
    from credit_capacity_scenario import producer_hashes, PRODUCER_MANIFEST_KIND

    before_hashes = producer_hashes()
    profile = 'host-connected-takeover'
    initial_case = bootstrap.bootstrap_case(profile=profile)
    configure_active_run_v5(initial_case, active_run_v5)
    ig = initial_case.lua.globals()
    context = {'utcMs': int(ig.DateTime.UtcNow.Elapsed),
               'elapsedSeconds': float(ig._UtilLogic.ElapsedSeconds),
               'guidNamespace': 'd738413b-2a90-5a0d-a8e2-cd700f420f56', 'guidCounter': 0}
    authored._install_connected_engine_context(initial_case, context)
    initial = bootstrap.load_once(initial_case)
    if not initial['requestReady'] or initial['hydratedDomainCount'] != 13 or initial['dirtyAfterLogin']:
        raise AssertionError('takeover initial bootstrap did not produce a clean current account')
    authored._capture_connected_engine_context(initial_case, context)
    corpus = {'logical': dict(initial['_logical']),
              'stored': {row['key']: initial['_domains'][row['key']] for row in initial_case.descriptors}}
    codec = CodecMeter(active_run_v5=active_run_v5)
    _assert_all_domain_values(corpus['logical'],
        {key: codec.decode(key, raw) for key, raw in corpus['stored'].items()}, 'takeover pre-dispatch durable')
    dispatch = authored._measure_connected_dispatch(
        codec, corpus['logical']['GameplayFactOutbox'], strategy,
        pre_dispatch_account=corpus, engine_context=context,
        request_action_id='actual-takeover-dispatch',
        pre_dispatch_records=initial['_stored'], initial_stores=initial['_stores'],
        ephemeral_writer=authored._default_ephemeral_writer_input())
    takeover = authored.run_authored_takeover(dispatch, max_commands=max_commands)
    case = takeover['_case']
    g = case.lua.globals()
    before_leave_events = len(json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.cycleIo))))
    g.cyclePhase = 'ACTUAL_TAKEOVER_USER_LEAVE'
    leave = _actual_leave(case)
    all_events = json.loads(str(g._HttpService.JSONEncode(g._HttpService, g.cycleIo)))
    leave_events = all_events[before_leave_events:]
    final_logical = _all_actual_domains(case)

    # Preserve the physical store after the actual leave, including bundle roots
    # and checkpoint keys. A pre-leave logical-key overlay loses bundled domains.
    final_records = {str(key): str(raw) for key, raw in g.cycleRecords.items()}
    expanded_records = codec.expand_physical(final_records)
    if any(key not in expanded_records for key in final_logical):
        raise AssertionError('takeover leave durable record set lost a registered domain')
    _assert_all_domain_values(final_logical,
        {key: codec.decode(key, expanded_records[key]) for key in final_logical}, 'takeover leave durable')
    authored._capture_connected_engine_context(case, context)

    stores = copy.deepcopy(dispatch['_connectedStores'])
    stores['USER:' + profile] = final_records
    cold_case = bootstrap.bootstrap_case(stores, profile=profile, engine_context=context)
    configure_active_run_v5(cold_case, active_run_v5)
    cold = bootstrap.load_once(cold_case)
    if not cold['requestReady'] or cold['hydratedDomainCount'] != 13:
        cold_errors = [row.get('message', '') for row in cold.get('_logs', [])
                       if any(token in row.get('message', '') for token in ('ERROR', 'EXCEPTION', 'TERMINAL', 'FAILED'))]
        raise AssertionError('takeover full cold bootstrap rejected: ' + json.dumps({
            'requestReady': cold['requestReady'], 'loadSucceeded': cold['loadSucceeded'],
            'hydratedDomainCount': cold['hydratedDomainCount'],
            'preHookDomainCount': cold['preHookDomainCount'],
            'loginHookCount': cold['loginHookCount'], 'terminalReason': cold['terminalReason'],
            'errorLogs': cold_errors[-8:]},
            sort_keys=True, separators=(',', ':')))
    _assert_all_domain_values(final_logical, cold['_preHookLogical'], 'takeover cold pre-hook')
    _assert_all_domain_values(final_logical, cold['_logical'], 'takeover cold same-day post-hook')
    if any(cold['_stored'].get(key) != final_records[key] for key in final_records):
        raise AssertionError('takeover cold bootstrap rewrote committed account bytes')
    _assert_shared_read_only(stores, cold['_stores'], 'takeover cold shared handoff')
    authored._capture_connected_engine_context(cold_case, context)

    after_hashes = producer_hashes()
    changed = sorted(key for key in before_hashes.keys() | after_hashes.keys()
                     if before_hashes.get(key) != after_hashes.get(key))
    if changed:
        raise AssertionError('producer inputs changed during takeover trace: ' + json.dumps(changed))
    return {
        'schemaVersion': 1,
        'scope': 'ACTUAL_CONNECTED_AUTO_TO_MANUAL_TAKEOVER_V1',
        'hostOnly': True, 'nativeDataStorageExecuted': False, 'operationalPassClaimed': False,
        'fullFlowComplete': False,
        'activeRunV5Writes': active_run_v5,
        'firstLogin': bootstrap.public(initial),
        'dispatch': {
            'strategy': strategy,
            'cost': dispatch['cost'],
            'independentAdditionalCosts': dispatch['independentAdditionalCosts'],
        },
        'takeover': {key: value for key, value in takeover.items() if not key.startswith('_')
                     and key not in {'jobId', 'squadId'}},
        'leave': leave,
        'leaveStorage': summarize_storage_events(leave_events),
        'fullColdBootstrap': {
            'requestReady': cold['requestReady'], 'domainCount': cold['hydratedDomainCount'],
            'all13BeforeAndAfterHooksEqual': True, 'storedDomainBytesUnchanged': True,
            'storage': cold['storage'],
        },
        'sameActiveRunOnColdBootstrap': sha_json_value(final_logical['ActiveRun'])
            == sha_json_value(cold['_logical']['ActiveRun']),
        'sourceHashes': before_hashes, 'producerManifestKind': PRODUCER_MANIFEST_KIND,
        'changedInputsDuringRun': changed,
        '_dispatch': dispatch, '_takeover': takeover, '_cold': cold,
        '_finalLogical': final_logical, '_finalRecords': final_records,
    }


def build_actual_retention_report(*, strategy: str = 'FAST', max_commands: int = 192,
                                  active_run_v5: bool = False) -> dict:
    """Drive an account from first login through ACK retention and normal expiry cleanup."""
    import copy
    import credit_authored_exploration_flow_probe as authored
    import credit_connected_bootstrap_probe as bootstrap
    import credit_connected_settlement_probe as settlement_probe
    from credit_capacity_scenario import producer_hashes, PRODUCER_MANIFEST_KIND

    before_hashes = producer_hashes()
    profile = 'host-connected-retention'
    initial_case = bootstrap.bootstrap_case(profile=profile)
    configure_active_run_v5(initial_case, active_run_v5)
    ig = initial_case.lua.globals()
    context = {'utcMs': int(ig.DateTime.UtcNow.Elapsed),
               'elapsedSeconds': float(ig._UtilLogic.ElapsedSeconds),
               'guidNamespace': '92078f41-0372-5db3-996b-d220ea9cdd12', 'guidCounter': 0}
    authored._install_connected_engine_context(initial_case, context)
    initial = bootstrap.load_once(initial_case)
    if not initial['requestReady'] or initial['hydratedDomainCount'] != 13 or initial['dirtyAfterLogin']:
        raise AssertionError('retention initial bootstrap did not produce a clean current account')
    authored._capture_connected_engine_context(initial_case, context)
    corpus = {'logical': dict(initial['_logical']),
              'stored': {row['key']: initial['_domains'][row['key']] for row in initial_case.descriptors}}
    codec = CodecMeter(active_run_v5=active_run_v5)
    _assert_all_domain_values(corpus['logical'],
        {key: codec.decode(key, raw) for key, raw in corpus['stored'].items()}, 'retention pre-dispatch durable')

    dispatch = authored._measure_connected_dispatch(
        codec, corpus['logical']['GameplayFactOutbox'], strategy,
        pre_dispatch_account=corpus, engine_context=context,
        request_action_id='actual-retention-dispatch',
        pre_dispatch_records=initial['_stored'], initial_stores=initial['_stores'],
        ephemeral_writer=authored._default_ephemeral_writer_input())
    live = authored.run_authored_live(dispatch, max_commands=max_commands,
                                      include_cold_reconnect=False)
    settled = settlement_probe.measure_connected_settlement(
        max_commands=max_commands, supplied_front=(dispatch, live, live['_case']),
        include_diagnostics=False)
    if settled['status'] != 'OK' or settled['ack']['jobRemoved'] is not True:
        raise AssertionError('retention ordinary lifecycle did not reach successful ClaimAuto + ACK')
    retention = settlement_probe.exercise_acknowledged_retention_cleanup(settled)
    case = settled['_case']
    g = case.lua.globals()
    authored._capture_connected_engine_context(case, context)

    before_leave_events = len(settlement_probe._storage_events(g))
    g.cyclePhase = 'ACTUAL_RETENTION_USER_LEAVE'
    leave = _actual_leave(case)
    leave_events = settlement_probe._storage_events(g)[before_leave_events:]
    final_logical = _all_actual_domains(case)
    final_records = {str(key): str(raw) for key, raw in g.cycleRecords.items()}
    final_domains = codec.expand_physical(final_records)
    if set(final_domains) != set(corpus['logical']) or any(raw in {'', 'None'} for raw in final_domains.values()):
        raise AssertionError('retention final durable account is missing a domain record')
    _assert_all_domain_values(final_logical,
        {key: codec.decode(key, raw) for key, raw in final_domains.items()}, 'retention leave durable')

    stores = copy.deepcopy(dispatch['_connectedStores'])
    stores.update(retention['_afterSharedStores'])
    stores['USER:' + profile] = final_records
    cold_case = bootstrap.bootstrap_case(stores, profile=profile, engine_context=context)
    cold_case.tagged_storage_port = TaggedUserStoragePort()
    cold_case.tagged_storage_port.restore(case.tagged_storage_port.export())
    cold_case.tagged_storage_port.install(cold_case.h, cold_case.lua.globals().owner)
    configure_active_run_v5(cold_case, active_run_v5)
    cold = bootstrap.load_once(cold_case)
    if not cold['requestReady'] or cold['hydratedDomainCount'] != 13:
        raise AssertionError('retention aged-archive cold bootstrap rejected')
    _assert_all_domain_values(final_logical, cold['_preHookLogical'], 'retention cold pre-hook')
    if cold['loginHookCount'] != 4:
        raise AssertionError('retention cold bootstrap did not execute the four normal login hooks')
    if set(cold['_logical']) != set(final_logical):
        raise AssertionError('retention cold post-hook domain set changed')
    post_hook_changed = sorted(key for key in final_logical
                               if json.loads(final_logical[key]) != json.loads(cold['_logical'][key]))
    cold_domains = codec.expand_physical(cold['_stored'])
    if set(cold_domains) != set(final_domains):
        raise AssertionError('retention cold persisted domain set changed')
    post_hook_stored_changed = sorted(key for key in final_domains
                                      if cold_domains[key] != final_domains[key])
    if not set(post_hook_changed).issubset(set(post_hook_stored_changed)):
        raise AssertionError('retention cold hook changed authoritative values without durable bytes')
    authored._capture_connected_engine_context(cold_case, context)

    after_hashes = producer_hashes()
    changed = sorted(key for key in before_hashes.keys() | after_hashes.keys()
                     if before_hashes.get(key) != after_hashes.get(key))
    if changed:
        raise AssertionError('producer inputs changed during retention trace: ' + json.dumps(changed))
    return {
        'schemaVersion': 1,
        'scope': 'ACTUAL_CONNECTED_ACK_RETENTION_CLEANUP_V1',
        'hostOnly': True, 'nativeDataStorageExecuted': False, 'operationalPassClaimed': False,
        'fullFlowComplete': False,
        'activeRunV5Writes': active_run_v5,
        'initialAccount': {
            'requestReady': initial['requestReady'], 'domainCount': initial['hydratedDomainCount'],
            'dirtyAfterLogin': initial['dirtyAfterLogin'],
        },
        'ordinaryAccount': {
            'authoredFinished': live['final']['finished'],
            'claimStatus': settled['status'], 'ackJobRemoved': settled['ack']['jobRemoved'],
            'historyEntryPresent': settled['receipts']['historyEntryPresent'],
            'retainedArchiveCaptured': bool(settled['_retainedArchiveKey']),
        },
        'agedAcknowledgedArchive': {key: value for key, value in retention.items() if not key.startswith('_')},
        'leave': leave, 'leaveStorage': summarize_storage_events(leave_events),
        'fullColdBootstrap': {
            'requestReady': cold['requestReady'], 'domainCount': cold['hydratedDomainCount'],
            'preHookAll13Exact': True,
            'loginHookCount': cold['loginHookCount'],
            'postHookComparedSeparately': True,
            'postHookChangedDomains': post_hook_changed,
            'postHookStoredChangedDomains': post_hook_stored_changed,
            'postHookUnchangedDomainCount': 13 - len(post_hook_changed),
            'storage': cold['storage'],
        },
        'sourceHashes': before_hashes, 'producerManifestKind': PRODUCER_MANIFEST_KIND,
        'changedInputsDuringRun': changed,
        '_settled': settled, '_retention': retention, '_cold': cold,
        '_finalLogical': final_logical, '_finalRecords': final_records,
    }


def build_actual_lifecycle_report(*, strategy: str = 'BOSS', max_commands: int | None = 192,
                                  active_run_v5: bool = False, source_timing_factory=None,
                                  current_dispatch_writer: bool = False,
                                  account_packed_8191: bool = True, record_shapes: bool = True,
                                  replay_segment_threshold_bytes: int | None = None,
                                  compare_packed_8191: bool = False,
                                  compare_optimized: bool = False, compare_inline_capacity: bool = False,
                                  compare_buffered: bool = False, compare_records: bool = False,
                                  repeat_current: bool = False) -> dict:
    """Pair current writers through real bootstrap, authored play, settlement and cold load.

    This is a separate trace; it never upgrades the historic composite or its
    invented completion fixture. All 13 domains and detached keys are carried.
    The in-memory storage/clock/JSON/entity ports are not native MSW billing.
    """
    raise RuntimeError('LEGACY_EXPLORATION_WRITER_REMOVED: paired external/inline lifecycle measurements '
                       'are unsupported by current EPHEMERAL_RUN_V1; current dispatch/load diagnostic: '
                       'tools/msw/probes/credit_inline_selection_probe.py. '
                       'Settlement/reconnect/mature-run equivalence is not established by that diagnostic.')
    import copy
    import credit_authored_exploration_flow_probe as authored
    import credit_connected_bootstrap_probe as bootstrap
    import credit_connected_settlement_probe as settlement_probe
    from credit_capacity_scenario import producer_hashes, PRODUCER_MANIFEST_KIND

    before_hashes = producer_hashes()
    profile = 'host-connected-lifecycle'
    initial_case = bootstrap.bootstrap_case(profile=profile)
    configure_active_run_v5(initial_case, active_run_v5)
    configure_storage_formats(initial_case, account_packed_8191, record_shapes)
    ig = initial_case.lua.globals()
    context = {'utcMs': int(ig.DateTime.UtcNow.Elapsed),
               'elapsedSeconds': float(ig._UtilLogic.ElapsedSeconds),
               'guidNamespace': 'b4235f15-735a-5c99-9c5c-f04ecea08418', 'guidCounter': 0}
    authored._install_connected_engine_context(initial_case, context)
    initial = bootstrap.load_once(initial_case)
    if not initial['requestReady'] or initial['hydratedDomainCount'] != 13:
        raise AssertionError('actual initial bootstrap did not accept all current domains')
    # LOGIN_FACT already commits Outbox, then Quest/Achievement/Outbox through
    # the current UoW. No invented pre-dispatch leave/rejoin or extra write is
    # needed to make this first-login account durable.
    if initial['dirtyAfterLogin']:
        raise AssertionError('first login left unsaved domains before dispatch')
    authored._capture_connected_engine_context(initial_case, context)
    login = initial
    corpus = {'scope': 'actual initial 13-domain bootstrap and four login hooks',
              'profileCode': profile, '_logical': dict(login['_logical']),
              '_stores': login['_stores'],
              '_stored': {row['key']: login['_domains'][row['key']] for row in initial_case.descriptors}}
    # Historical paired experiments deliberately shared the unpacked dispatch.
    # A current-writer measurement must select the production packed flag here,
    # as well as in the live branches; otherwise dispatch is over-priced.
    codec = CodecMeter(active_run_v5=active_run_v5,
                       active_run_packed_8191=current_dispatch_writer,
                       account_packed_8191=account_packed_8191, record_shapes=record_shapes)
    _assert_all_domain_values(corpus['_logical'],
        {key: codec.decode(key, raw) for key, raw in corpus['_stored'].items()}, 'pre-dispatch durable')
    dispatch = authored._measure_connected_dispatch(
        codec, corpus['_logical']['GameplayFactOutbox'], strategy,
        pre_dispatch_account={'logical': corpus['_logical'], 'stored': corpus['_stored']},
        engine_context=context, request_action_id='actual-lifecycle-dispatch',
        pre_dispatch_records=login['_stored'], initial_stores=login['_stores'],
        ephemeral_writer=authored._default_ephemeral_writer_input())
    dispatch_context = copy.deepcopy(context)
    dispatch_cost = _connected_cost(dispatch['cost'], dispatch['independentAdditionalCosts'])
    common = _connected_cost(initial['storage']['totals'], dispatch_cost)
    branches = {}
    private_branches = {}
    # Keep the same exact initial dispatch bytes and GUID/RNG/clock for both.
    # The packed comparison isolates this codec: both branches remain external,
    # so an inline admission/changed number of storage GUIDs cannot hide a delta.
    branch_modes = [('external', False, False), ('packed', False, True)] if compare_packed_8191 \
        else [('external', False, False), ('inline', True, False)]
    if compare_optimized:
        branch_modes = [('external', False, False), ('optimized', True, True)]
    if compare_inline_capacity:
        branch_modes = [('previous_inline', True, True), ('expanded_inline', True, True)]
    if compare_buffered:
        branch_modes = [('per_action', True, True), ('buffered_fixed', True, True)]
    if compare_records:
        branch_modes = [('buffered_full_records', True, True), ('buffered_split_records', True, True)]
    if repeat_current:
        branch_modes = [('current', True, True), ('current_repeat', True, True)]
    baseline = branch_modes[0][0]
    alternative = branch_modes[1][0]
    for name, inline, packed in branch_modes:
        branch_dispatch = dict(dispatch)
        branch_context = copy.deepcopy(dispatch_context)
        branch_dispatch['_engineContext'] = branch_context
        branch_dispatch['_activeRunPacked8191Writes'] = packed
        if replay_segment_threshold_bytes is not None:
            if replay_segment_threshold_bytes < 1:
                raise ValueError('replay segment threshold must be positive')
            branch_dispatch['_replaySegmentThresholdBytes'] = replay_segment_threshold_bytes
        if compare_records or repeat_current:
            branch_dispatch['_runRecordWrites'] = repeat_current or name == alternative
            branch_dispatch['_combineAutoFacts'] = repeat_current or name == alternative
            branch_dispatch['_compactSettledCheckpoints'] = repeat_current or name == alternative
        if compare_inline_capacity:
            branch_dispatch['_inlineSessionBodyLimitBytes'] = 32768 if name == baseline else 49152
        timing = source_timing_factory(name) if source_timing_factory is not None else None
        live = authored.run_authored_live(branch_dispatch, max_commands=max_commands, inline_writer=inline,
                                         include_cold_reconnect=False, source_timing=timing,
                                         buffered=repeat_current or compare_records or (compare_buffered and name == alternative),
                                         fixed=repeat_current or compare_records or (compare_buffered and name == alternative))
        observed_globals = live['_case'].lua.globals()
        checkpoint_settings_owner = 'LiveExplorationCheckpointStorageLogic'
        checkpoint_storage = observed_globals._LiveExplorationCheckpointStorageLogic
        if checkpoint_storage is None:
            checkpoint_settings_owner = 'LiveAutoExplorationApplicationLogic'
            checkpoint_storage = observed_globals._LiveAutoExplorationApplicationLogic
        if replay_segment_threshold_bytes is not None and int(
                checkpoint_storage.ReplaySegmentThresholdBytes) != replay_segment_threshold_bytes:
            raise AssertionError('replay segment selector changed during account hydration')
        if bool(observed_globals._PersistencePayloadCodecLogic.EnableActiveRunPacked8191Writes) != packed \
                or bool(checkpoint_storage.InlineSessionWritesEnabled) != inline:
            raise AssertionError('lifecycle comparison writer selectors changed during account hydration')
        if bool(observed_globals._PersistencePayloadCodecLogic.EnableAccountPacked8191Writes) != account_packed_8191 \
                or bool(observed_globals._PersistencePayloadCodecLogic.EnableRecordShapeWrites) != record_shapes:
            raise AssertionError('account/record codec selectors changed during account hydration')
        settled = settlement_probe.measure_connected_settlement(corpus,
            max_commands=max_commands, supplied_front=(branch_dispatch, live, live['_case']),
            include_diagnostics=False)
        if settled['status'] != 'OK':
            raise AssertionError('actual lifecycle settlement failed: ' + str(settled.get('code')))
        if settled['duplicateClaim'] != {'executed': False} \
                or settled['ack']['duplicate'] != {'executed': False}:
            raise AssertionError('normal lifecycle executed diagnostic duplicate requests')
        if settled['normalStorage']['events'] != settled['storage']['events'] + settled['ack']['events']:
            raise AssertionError('normal settlement storage phases do not cover actual I/O')
        case = settled['_case']
        g = case.lua.globals()
        leave_start = len(settlement_probe._storage_events(g))
        g.cyclePhase = 'ACTUAL_SETTLED_USER_LEAVE'
        leave = _actual_leave(case)
        leave_events = settlement_probe._storage_events(g)[leave_start:]
        final_logical = _all_actual_domains(case)
        final_records = {str(key): str(raw) for key, raw in g.cycleRecords.items()}
        _assert_all_domain_values(final_logical,
            {key: codec.decode(key, codec.expand_physical(final_records)[key]) for key in corpus['_logical']},
            name + ' after real leave')
        authored._capture_connected_engine_context(case, branch_context)
        stores = copy.deepcopy(dispatch['_connectedStores'])
        if settled['operationalFlags']['writes']:
            raise AssertionError('this read-only shared scenario requires a separate shared-write workload')
        stores.update(settled['_sharedStores'])
        _assert_shared_read_only(dispatch['_connectedStores'], stores, name + ' settlement handoff')
        stores['USER:' + profile] = final_records
        cold_case = bootstrap.bootstrap_case(stores, profile=profile, engine_context=branch_context)
        # Native tag metadata belongs to the same stored records across reconnects.
        # Transfer only metadata witnessed by actual ByInfo writes, never infer it.
        cold_case.tagged_storage_port = TaggedUserStoragePort()
        cold_case.tagged_storage_port.restore(case.tagged_storage_port.export())
        cold_case.tagged_storage_port.install(cold_case.h, cold_case.lua.globals().owner)
        configure_active_run_v5(cold_case, active_run_v5)
        configure_storage_formats(cold_case, account_packed_8191, record_shapes)
        cold = bootstrap.load_once(cold_case)
        if not cold['requestReady']:
            raise AssertionError(name + ': full post-settlement cold bootstrap rejected')
        _assert_all_domain_values(final_logical, cold['_preHookLogical'], name + ' cold pre-hook')
        _assert_all_domain_values(final_logical, cold['_logical'], name + ' same-day cold post-hook')
        if any(cold['_stored'].get(key) != raw for key, raw in final_records.items()):
            raise AssertionError(name + ': cold bootstrap rewrote committed domain bytes')
        _assert_shared_read_only(stores, cold['_stores'], name + ' full cold handoff')
        cold_archive = _actual_cold_archive(cold_case, settled['_retainedArchive'],
                                           settled['_retainedArchiveKey'])
        authored._capture_connected_engine_context(cold_case, branch_context)
        operational = {'Get': sum(max(1, (int(row.get('bytes', 0)) + 3999) // 4000)
                                  for row in settled['operationalFlags']['reads']),
                       'Set': sum(max(1, (int(row.get('bytes', 0)) + 3999) // 4000)
                                  for row in settled['operationalFlags']['writes']), 'Delete': 0}
        phases = {
            'authoredLiveWithoutSubsetCold': _storage_cost(live['storage']['totals']),
            'settlementOperationalReads': operational,
            'actualClaimAndFactDrain': _storage_cost(summarize_storage_events(settled['storage']['events'])['totals']),
            'actualSettlementAckAndCleanup': _storage_cost(summarize_storage_events(settled['ack']['events'])['totals']),
            'actualUserLeave': _storage_cost(summarize_storage_events(leave_events)['totals']),
            'actualFullColdBootstrap': _storage_cost(cold['storage']['totals']),
            'actualColdRetainedArchiveRead': _storage_cost(cold_archive['storage']['totals']),
        }
        branch_cost = _connected_cost(*phases.values())
        logical_hash = sha_json_value({key: json.loads(raw) for key, raw in sorted(final_logical.items())})
        branches[name] = {
            'mode': 'actual-13-domain-' + name,
            'inlineWriterEnabled': inline, 'packed8191WriterEnabled': packed,
            'checkpointSettingsOwner': checkpoint_settings_owner,
            'inlineBodyLimitBytes': int(checkpoint_storage.InlineSessionBodyLimitBytes),
            'replaySegmentThresholdBytes': int(checkpoint_storage.ReplaySegmentThresholdBytes),
            'totals': _connected_cost(common, branch_cost),
            'cycleOnlyTotals': _connected_cost(dispatch_cost, branch_cost),
            'commonCosts': common, 'branchCosts': branch_cost, 'byPhase': phases,
            'logicalSha256': logical_hash,
            'publicRepliesSha256': sha_json_value({'live': live['commands']['publicRepliesSha256'],
                                                    'claim': _response_value(settled['_successResponse'])}),
            'claimPayloadRawSha256': settled['response']['payloadSha256'],
            'commandCount': live['commands']['count'], 'steps': live['commands']['steps'],
            'battleCount': live['commands']['battleReplayCount'], 'ackCount': live['commands']['ackCount'],
            'sourceTiming': live.get('sourceTiming'),
            'all13DurableDomainsPreservedBeforeClaim': settled['storage']['durableInput']['existingCount'] == 13,
            'missingDomainFillCount': settled['storage']['durableInput']['filledCount'],
            'historyEntryPresent': settled['receipts']['historyEntryPresent'],
            'factDrainExecuted': settled['factDrainExecuted'], 'terminalJobRemoved': settled['ack']['jobRemoved'],
            'leave': leave,
            'fullColdBootstrap': {'requestReady': cold['requestReady'], 'domainCount': cold['hydratedDomainCount'],
                                 'all13BeforeAndAfterHooksEqual': True, 'storedDomainBytesUnchanged': True,
                                 'storage': cold['storage']},
            'coldRetainedArchive': cold_archive,
            'sharedRecordsUnchangedAfterDispatch': True,
            'excludedPhases': ['native network, engine billing and rendering',
                'nonempty shared campaigns, market, league, LiveOps and other players',
                'failure/retry branches and long-term retained-history eviction are separate scenarios'],
        }
        private_branches[name] = {'dispatch': branch_dispatch, 'live': live, 'settlement': settled,
                                  'logical': final_logical, 'records': final_records, 'stores': cold['_stores'],
                                  'case': cold_case, 'engineContext': branch_context}
    equality = {
        'all13FinalLogicalDomains': branches[baseline]['logicalSha256'] == branches[alternative]['logicalSha256'],
        'allPublicResponses': branches[baseline]['publicRepliesSha256'] == branches[alternative]['publicRepliesSha256'],
        'sameCommands': branches[baseline]['commandCount'] == branches[alternative]['commandCount'],
        'sameActualJob': private_branches[baseline]['live']['jobId'] == private_branches[alternative]['live']['jobId'],
        'sameLiveRngAndSession': private_branches[baseline]['live']['_logicalSession']
            == private_branches[alternative]['live']['_logicalSession'],
        'allRetainedArchiveData': branches[baseline]['coldRetainedArchive']['archiveSha256']
            == branches[alternative]['coldRetainedArchive']['archiveSha256'],
    }
    if source_timing_factory is not None:
        left_timing = branches[baseline]['sourceTiming']
        right_timing = branches[alternative]['sourceTiming']
        equality['sameSourceLogicalWallTime'] = left_timing['sourceLogicalWallSeconds'] \
            == right_timing['sourceLogicalWallSeconds']
        equality['sameSourceCommandKindsAndTimes'] = (
            left_timing['commandKinds'] == right_timing['commandKinds']
            and left_timing['commandTimesSeconds'] == right_timing['commandTimesSeconds'])
        if compare_packed_8191 and branches[baseline]['battleCount'] == 0:
            # Without separate combat references, even the pre-compression main
            # wire must be byte-identical at every actual durable boundary.
            equality['everyNoncombatPrepackBodyByteIdentical'] = [
                (row['kind'], row['beforePackingWireSha256']) for row in left_timing['bodyRows']
            ] == [(row['kind'], row['beforePackingWireSha256']) for row in right_timing['bodyRows']]
    if not all(equality.values()):
        left, right = private_branches[baseline], private_branches[alternative]
        differences = {
            'live': _difference_meta(left['live']['_publicReplies'], right['live']['_publicReplies']),
            'claim': _difference_meta(_response_value(left['settlement']['_successResponse']),
                                      _response_value(right['settlement']['_successResponse'])),
            'archive': _difference_meta(left['settlement']['_retainedArchive'],
                                       right['settlement']['_retainedArchive']),
        }
        raise AssertionError('actual lifecycle alternatives changed authoritative work: '
                             + json.dumps({'equality': equality, 'differences': differences}, sort_keys=True))
    for group in ('Get', 'Set', 'Delete', 'ListSorted'):
        # Splitting immutable records intentionally trades a bounded number of
        # cleanup keys for fewer Set bytes. Delete has its own credit pool;
        # report the increase explicitly instead of hiding it in Set savings.
        if compare_records and group == 'Delete':
            continue
        if branches[alternative]['totals'][group] > branches[baseline]['totals'][group]:
            raise AssertionError(alternative + ' increased complete-path ' + group + ' cost: '
                                 + json.dumps({name: {'totals': row['totals'], 'byPhase': row['byPhase']}
                                               for name, row in branches.items()}, sort_keys=True))
    after_hashes = producer_hashes()
    changed = sorted(key for key in before_hashes.keys() | after_hashes.keys()
                     if before_hashes.get(key) != after_hashes.get(key))
    if changed:
        raise AssertionError('producer inputs changed during lifecycle; NOT accepted as a current-source result: '
                             + json.dumps({'changedInputs': changed, 'observedEquality': equality,
                                           'observedCosts': {name: {'totals': row['totals'],
                                                                    'byPhase': row['byPhase']}
                                                             for name, row in branches.items()}}, sort_keys=True))
    return {
        'schemaVersion': 1, 'scope': 'ACTUAL_CONNECTED_13_DOMAIN_LIFECYCLE_V1',
        'accountContinuityProven': True, 'automaticAccountBoundariesConnected': True,
        'fullFlowComplete': False, 'hostOnly': True, 'nativeDataStorageExecuted': False,
        'operationalPassClaimed': False, 'activeRunV5Writes': active_run_v5,
        'accountPacked8191Writes': account_packed_8191, 'recordShapeWrites': record_shapes,
        'comparisonKind': ('CURRENT_REPEAT_DETERMINISM' if repeat_current else
                           'FULL_VS_SPLIT_RECORDS_AND_COMBINED_FACTS_CURRENT_READERS' if compare_records else
                           'PER_ACTION_VS_BUFFERED_FIXED_CURRENT_READERS' if compare_buffered else
                           'INLINE_CAPACITY_32768_VS_49152' if compare_inline_capacity else
                           'EXTERNAL_VS_PACKED_INLINE' if compare_optimized else
                           'PACKED_8191_EXTERNAL_VS_EXTERNAL' if compare_packed_8191 else 'EXTERNAL_VS_INLINE'),
        'common': {'firstLogin': bootstrap.public(initial), 'preDispatchExtraReconnects': 0,
                   'dispatchCosts': dispatch_cost,
                   'dispatchSharedStorage': dispatch['storage']['connectedSharedStorage'],
                   'dispatchCostEvidence': dispatch['costEvidence'], 'totals': common},
        'comparisons': [{'input': 'actual-initial-account-' + strategy, 'before': branches[baseline],
                         'after': branches[alternative]}],
        'equality': equality,
        'creditDeltas': {group: branches[alternative]['totals'].get(group, 0) - branches[baseline]['totals'].get(group, 0)
                         for group in _connected_cost(branches[alternative]['totals'], branches[baseline]['totals'])},
        'transportByteEquality': {
            'claimPayload': branches[baseline]['claimPayloadRawSha256'] == branches[alternative]['claimPayloadRawSha256'],
            'comparisonContract': 'full parsed JSON and complete envelope equality; raw transport order recorded separately'},
        'normalAndFailureBranchesSeparated': True,
        'creditModel': {'perKey': 'max(1,ceil(UTF8Bytes/4000))', 'transactMultiplier': 2,
                        'independentGroups': True, 'deleteModel': 'conservative requested-key count'},
        'sourceHashes': before_hashes, 'producerManifestKind': PRODUCER_MANIFEST_KIND,
        'changedInputsDuringRun': changed,
        '_branches': private_branches, '_corpus': corpus, '_dispatch': dispatch,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-log", type=Path, default=DEFAULT_REPLAY)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--actual-lifecycle", action="store_true",
                        help="execute the separate actual 13-domain bootstrap/play/settlement/cold pair")
    parser.add_argument("--compare-optimized", action="store_true",
                        help="compare the same complete lifecycle with external writes vs packed/inline writes")
    parser.add_argument("--compare-inline-capacity", action="store_true",
                        help="compare packed inline body limits 32768 vs 49152 through the same lifecycle")
    parser.add_argument("--sorted-host-json", action="store_true",
                        help="use sorted object keys in the host JSON port for reproducible codec cost comparisons")
    parser.add_argument("--active-run-v5", action="store_true",
                        help="host-only reader-first validation: enable the next ActiveRun writer after codec load")
    parser.add_argument("--directive", choices=('SAFE', 'FAST', 'TREASURE', 'BOSS'), default='BOSS',
                        help="explicit authored directive for the actual lifecycle; no seed or reward selection")
    args = parser.parse_args()
    if args.compare_optimized and not args.actual_lifecycle:
        parser.error('--compare-optimized requires --actual-lifecycle')
    if args.compare_inline_capacity and (not args.actual_lifecycle or args.compare_optimized):
        parser.error('--compare-inline-capacity requires --actual-lifecycle without --compare-optimized')
    if args.sorted_host_json:
        # Object order is an explicit engine port, not authored gameplay. Each Lua VM
        # otherwise supplies a different hash iteration order, confounding small codec
        # deltas. Keep ordinary tests/defaults unchanged and disclose this model below.
        import mlua_test_harness as host_harness
        from types import SimpleNamespace
        host_harness.json = SimpleNamespace(
            loads=json.loads,
            dumps=lambda *values, **options: json.dumps(*values, **(options | {'sort_keys': True})))
    report = (build_actual_lifecycle_report(strategy=args.directive, active_run_v5=args.active_run_v5,
                                          compare_optimized=args.compare_optimized,
                                          compare_inline_capacity=args.compare_inline_capacity)
              if args.actual_lifecycle else build_report(args.replay_log))
    if args.actual_lifecycle:
        report = {key: value for key, value in report.items() if not key.startswith('_')}
        report['hostJsonObjectOrder'] = 'SORTED_KEYS' if args.sorted_host_json else 'LUA_TABLE_ITERATION'
    if args.output:
        output = args.output.resolve()
        evidence_root = (ROOT / "Docs/Operations/ReviewEvidence").resolve()
        if not output.is_relative_to(evidence_root):
            raise ValueError("output must be a new evidence file")
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=True, indent=2)
    if args.actual_lifecycle:
        pair = report['comparisons'][0]
        print(json.dumps({'scope': report['scope'], 'equality': report['equality'],
                          'before': pair['before']['totals'], 'after': pair['after']['totals'],
                          'operationalPassClaimed': False}, sort_keys=True))
        return
    print(json.dumps({
        "fullFlowComplete": report["composite"]["fullFlowComplete"],
        "compositeMeasuredTotals": report["composite"]["compositeMeasuredTotals"],
        "connectedMeasuredTotals": report["connectedPipeline"]["summary"]["measuredTotals"],
        "connectedSameJobIdProven": report["connectedPipeline"]["summary"]["sameJobIdProven"],
        "connectedStoredValueHandoffsProven":
            report["connectedPipeline"]["summary"]["sameStoredValueHandoffsProven"],
        "traceSha256": report["traceLink"]["sha256"],
        "dispatchCheckpointChunks": report["dispatch"]["success"]["storage"]["initialCheckpoint"]["chunkCount"],
        "duplicateDispatchPrevented": report["dispatch"]["success"]["duplicatePrevented"],
        "duplicateAckPrevented": report["settlement"]["duplicateAckPrevented"],
        "makerExecuted": report["makerExecuted"],
        "nativeDataStorageExecuted": report["nativeDataStorageExecuted"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
