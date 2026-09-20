"""Bounded host diagnostic: ready13 bootstrap -> current-catalog auto dispatch once.

This evidence helper deliberately does not use frozen_session_schema_regression,
makeStartInput, the five-node fixture, or the authored presentation-edge wrapper.
It executes one real FacilityJobApplicationLogic.StartAutoExploration call after the
current 13-domain bootstrap succeeds. Only engine/native services are host ports.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[5]
for relative in ("tools/msw", "tools/msw/probes"):
    sys.path.insert(0, str(ROOT / relative))

import credit_authored_exploration_flow_probe as authored
import credit_connected_bootstrap_probe as bootstrap
import credit_connected_dispatch_ports as dispatch_ports


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha_value(value) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def encoded_value_bytes(value) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def csv_snapshot() -> dict:
    files = sorted((ROOT / "RootDesk/MyDesk/Data/Catalogs").glob("*.csv"))
    digest = hashlib.sha256()
    for path in files:
        relative = path.relative_to(ROOT).as_posix().encode("utf-8")
        raw = path.read_bytes()
        digest.update(len(relative).to_bytes(4, "big"))
        digest.update(relative)
        digest.update(len(raw).to_bytes(8, "big"))
        digest.update(raw)
    return {"csvFileCount": len(files), "csvSnapshotSha256": digest.hexdigest()}


def storage_delta(case, start: int) -> dict:
    return bootstrap.summarize(bootstrap.plain(case, case.lua.globals().bootIo)[start:])


def install_current_dispatch(case) -> None:
    # Current authored product methods only. This loader path uses current checked-in
    # CSV data and exact source; it does not install a gameplay success/result stub.
    authored._restore_authored_scheduler(case)
    for name in (
        "ExplorationCheckpointStorageLogic",
        "AutoSnapshotRetentionLogic",
        "LiveAutoExplorationApplicationLogic",
        "FacilityJobApplicationLogic",
    ):
        authored._reload(case, name)
    # Engine Logic:IsServer base member for classes loaded after bootstrap_case.
    for target in case.h.classes.values():
        if target.IsServer is None:
            target.IsServer = lambda *_: True
    # _restore_authored_scheduler reloads these current product catalog objects into
    # fresh Lua tables. Re-run their real initialization methods exactly as the
    # existing connected full-account bridge does; otherwise GetDungeon observes an
    # uninitialized current catalog and correctly returns nil before any storage IO.
    g = case.lua.globals()
    dungeon_load = g._DungeonCatalogLogic.ReloadAndValidate(g._DungeonCatalogLogic)
    if not dungeon_load.ok:
        raise AssertionError("current DungeonCatalog reload failed: " + str(dungeon_load.code))
    for name in ("_ExplorationRuleCatalogLogic", "_SquadRuleCatalogLogic", "_ResourceEconomyCatalogLogic"):
        target = g[name]
        if not target.EnsureLoaded(target):
            raise AssertionError("current catalog initialization failed: " + name)


def run() -> dict:
    case = bootstrap.bootstrap_case(profile="host-actual-catalog-dispatch")
    login = bootstrap.load_once(case)
    if not login["requestReady"] or login["hydratedDomainCount"] != 13 or login["dirtyAfterLogin"]:
        raise AssertionError("ready13 bootstrap precondition failed")
    g = case.lua.globals()
    install_current_dispatch(case)

    # Current account state remains the bootstrap-created/hydrated account. Resolve
    # the actual active squad; do not regenerate roster, IDs, seed or rewards.
    squads = g.owner.GetComponent(g.owner, "script.SquadDataComponent")
    pending = g.owner.GetComponent(g.owner, "script.PendingJobComponent")
    resources = g.owner.GetComponent(g.owner, "script.PlayerResourceComponent")
    squad_data = squads.GetData(squads)
    active_squad_id = str(squad_data.activeSquadId)
    if not active_squad_id:
        raise AssertionError("actual bootstrapped account has no active squad")
    active = squads.ResolveDispatchSquad(squads, active_squad_id)
    if active is None:
        raise AssertionError("actual active squad did not resolve")

    # Reuse the same bootstrap user bucket as the actual owner/checkpoint storage.
    # dispatch_ports adds only Global/Sortable engine shapes and observes shared IO.
    profile = str(g.owner.PlayerComponent.ProfileCode)
    user_namespace = "USER:" + profile
    g.connectedStorageRecords = g.bootStores[user_namespace]
    g.dispatchRecords = case.lua.table()
    g.bootPhase = "ACTUAL_CATALOG_DISPATCH"
    port_context = dispatch_ports.install_dispatch_ports(case, login["_stores"])
    io_start = len(bootstrap.plain(case, g.bootIo))

    result = g._FacilityJobApplicationLogic.StartAutoExploration(
        g._FacilityJobApplicationLogic,
        g.owner,
        active_squad_id,
        "DUN_LOW_FOREST",
        "BOSS",
        "actual-catalog-dispatch-01",
        "",
    )
    if not result.ok:
        return {
            "schemaVersion": 1,
            "status": "START_REJECTED",
            "startCode": str(result.code),
            "bootstrapReady13": True,
            "currentCsv": csv_snapshot(),
            "ownerStorage": storage_delta(case, io_start),
            "sharedStorage": dispatch_ports.summarize_dispatch_ports(port_context),
            "fiveNodeFixtureUsed": False,
            "presentationMetadataWrapperUsed": False,
            "nativeDataStorageExecuted": False,
            "operationalPassClaimed": False,
        }

    pending_data = json.loads(str(pending.PayloadJson))
    job = pending_data["jobs"]["AUTO:" + active_squad_id]
    if job.get("jobId", "") == "" or job.get("dispatchStorageKey", "") == "":
        raise AssertionError("actual product start did not publish job/archive identity")

    connected = dispatch_ports.export_dispatch_stores(port_context)
    user_store = connected[user_namespace]
    dispatch_raw = user_store[job["dispatchStorageKey"]]
    frozen = json.loads(dispatch_raw)
    graph = frozen.get("dungeonLayout", {}).get("graph")
    if not isinstance(graph, dict):
        raise AssertionError("actual dispatch archive has no frozen graph")
    node_order = graph.get("nodeOrder", [])
    if not isinstance(node_order, list) or not node_order:
        raise AssertionError("actual frozen graph has no node order")

    checkpoint = job.get("liveCheckpoint") or {}
    checkpoint_bytes = int(checkpoint.get("bytes", 0))
    checkpoint_count = int(checkpoint.get("count", 0))
    if checkpoint_bytes <= 0 or checkpoint_count <= 0:
        raise AssertionError("actual start did not write a physical initial checkpoint")
    checkpoint_parts = []
    for index in range(1, checkpoint_count + 1):
        raw = user_store.get(f"{checkpoint['prefix']}:{index}")
        if raw is None:
            raise AssertionError("actual initial checkpoint chunk missing from completed store")
        checkpoint_parts.append(raw)
    checkpoint_stored = "".join(checkpoint_parts)
    if len(checkpoint_stored.encode("utf-8")) != checkpoint_bytes:
        raise AssertionError("actual checkpoint reference byte count diverged")
    active_descriptor = g._PersistenceDomainRegistryLogic.GetDescriptor(
        g._PersistenceDomainRegistryLogic, g._PersistenceDomainRegistryLogic.ActiveRunKey)
    decoded_checkpoint = g._PersistencePayloadCodecLogic.DecodePayload(
        g._PersistencePayloadCodecLogic, checkpoint_stored, active_descriptor)
    if not decoded_checkpoint.ok:
        raise AssertionError("actual initial checkpoint failed current codec decode")
    checkpoint_logical_raw = str(decoded_checkpoint.logicalJson)
    checkpoint_session = json.loads(checkpoint_logical_raw)
    if checkpoint_session.get("jobId", "") != job.get("jobId", ""):
        raise AssertionError("actual checkpoint/session identity diverged")
    top_field_bytes = {name: encoded_value_bytes(value)
                       for name, value in sorted(checkpoint_session.items())}
    run_value = checkpoint_session.get("run")
    run_field_bytes = ({name: encoded_value_bytes(value) for name, value in sorted(run_value.items())}
                       if isinstance(run_value, dict) else {})
    checkpoint_credits = sum(max(1, (len(raw.encode("utf-8")) + 3999) // 4000)
                             for raw in checkpoint_parts)

    public_namespaces = [records for name, records in connected.items()
                         if name.startswith("GLOBAL:DungeonExplorersPublicSnapshots")]
    sortable_namespaces = [records for name, records in connected.items()
                           if name.startswith("SORTABLE:DungeonExplorersPublicSnapshots:PowerIndex")]
    public_body_bytes = sum(len(raw.encode("utf-8")) for records in public_namespaces for raw in records.values())
    sortable_row_count = sum(len(records) for records in sortable_namespaces)

    resources_data = resources.GetData(resources)
    match = frozen.get("rivalMatchSummary") or {}
    report = {
        "schemaVersion": 1,
        "status": "OK",
        "bootstrapReady13": True,
        "fiveNodeFixtureUsed": False,
        "presentationMetadataWrapperUsed": False,
        "actualProductStartExecuted": True,
        "currentCsv": csv_snapshot(),
        "currentFrozenGraph": {
            "nodeCount": len(node_order),
            "graphSha256": sha_value(graph),
            "partyCount": int(frozen.get("partyCount", 0)),
        },
        "rivalSummary": {
            "userCount": int(match.get("userCount", 0)),
            "generatedCount": int(match.get("generatedCount", 0)),
        },
        "finalBytes": {
            "pendingJobsLogical": len(str(pending.PayloadJson).encode("utf-8")),
            "pendingJobsStored": len(user_store["PendingJobs"].encode("utf-8")),
            "resourcesLogical": len(str(resources.PayloadJson).encode("utf-8")),
            "resourcesStored": len(user_store["Resources"].encode("utf-8")),
            "initialCheckpointStored": checkpoint_bytes,
            "initialCheckpointLogical": len(checkpoint_logical_raw.encode("utf-8")),
            "initialCheckpointCredits": checkpoint_credits,
            "initialCheckpointChunks": checkpoint_count,
            "dispatchArchive": len(dispatch_raw.encode("utf-8")),
            "publicSnapshotBodies": public_body_bytes,
        },
        "initialCheckpointFieldBytes": top_field_bytes,
        "initialCheckpointRunFieldBytes": run_field_bytes,
        "diagnosticReadStorage": {
            "Get": 0,
            "Set": 0,
            "Delete": 0,
            "ListSorted": 0,
            "note": "metadata decoded from the already-completed host store; no extra DataStorage read",
        },
        "energyState": {
            "currentPresent": resources_data["energy"] is not None,
        },
        "publicSnapshotBodyCount": sum(len(records) for records in public_namespaces),
        "publicSnapshotIndexCount": sortable_row_count,
        "ownerStorage": storage_delta(case, io_start),
        "sharedStorage": dispatch_ports.summarize_dispatch_ports(port_context),
        "nativeDataStorageExecuted": False,
        "operationalPassClaimed": False,
        "limitations": [
            "host SDK-shaped DataStorage/JSON/entity/clock/GUID ports; no native billing",
            "one actual StartAutoExploration only; scheduler/settlement not executed",
            "no account/job/seed/reward regeneration or success override",
        ],
    }
    # Import-only handoff for a later bounded live/payload diagnostic. Never printed.
    report["_same_session"] = checkpoint_session
    report["_stored"] = checkpoint_stored
    report["_records"] = connected
    report["_case"] = case
    return report


def main() -> None:
    report = run()
    # stdout stays bounded and excludes job/archive/public raw values and identifiers.
    print(json.dumps({
        "status": report["status"],
        "startCode": report.get("startCode"),
        "bootstrapReady13": report["bootstrapReady13"],
        "fiveNodeFixtureUsed": report["fiveNodeFixtureUsed"],
        "presentationMetadataWrapperUsed": report["presentationMetadataWrapperUsed"],
        "currentCsv": report["currentCsv"],
        "currentFrozenGraph": report.get("currentFrozenGraph"),
        "finalBytes": report.get("finalBytes"),
        "ownerStorageTotals": report["ownerStorage"]["totals"],
        "sharedStorageGroups": report["sharedStorage"]["groups"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
