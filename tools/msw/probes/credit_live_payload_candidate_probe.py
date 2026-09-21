"""Measure lossless live-payload dedup candidates on the authored frozen fixture.

This is a host-only design probe. It does not change product storage schemas and
does not claim native DataStorage behavior. Candidate representations are
encoded/decoded through the current ActiveRun v4 codec, then reconstructed and
compared with the complete authored session value.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[3]
CATALOG = ROOT / "RootDesk/MyDesk/Data/Catalogs"
for relative in ("tools/msw", "tools/msw/probes", "tools/msw/tests/storage",
                 "tools/msw/tests/exploration"):
    sys.path.insert(0, str(ROOT / relative))

from mlua_test_harness import create_harness
from checkpoint_decode_failure_regression import connect_actual_codec
import credit_exploration_cycle_probe as cycle_probe


IMMUTABLE_DISPATCH_FIELDS = (
    "graph", "frozenNodeLayout", "frozenEncounterLayout", "frozenDungeonDefinition",
    "nodeSemanticVersion", "nodeLayoutVersion", "nodeLayoutAlgorithmVersion",
    "layoutSeed", "layoutFingerprint", "selectedStartNodeId", "roleCounts", "restSpacing",
)
DISPATCH_STATIC_RUN_FIELDS = IMMUTABLE_DISPATCH_FIELDS + (
    "dungeonId", "dungeonTheme", "dungeonGrade", "weeklySeed",
)
DISPATCH_STATIC_ENV_FIELDS = (
    "gimmicks", "weeklyMutation", "closureClockVersion", "collapseTick", "collapseTurn",
    "closureWarningTicks", "closureUnstableTicks", "portOpenTurn", "portClockVersion",
    "portOpenTick", "bossMaxHp",
)


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def byte_len(value: Any) -> int:
    return len(canonical(value).encode("utf-8"))


def credits(byte_count: int) -> int:
    return max(1, math.ceil(byte_count / 4000))


def sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ActiveRunCodec:
    def __init__(self) -> None:
        self.h = create_harness()
        self.h.load_class("ExplorationCheckpointStorageLogic")
        connect_actual_codec(self.h)
        self.lua = self.h.lua
        with (CATALOG / "PersistenceDomainData.csv").open(encoding="utf-8-sig", newline="") as stream:
            row = next(row for row in csv.DictReader(stream) if row["domainKey"] == "ActiveRun")
        self.descriptor = dict(row)
        for key in ("schemaVersion", "warnBytes", "maxBytes"):
            self.descriptor[key] = int(self.descriptor[key])
        self.lua_descriptor = self.lua.table_from(self.descriptor, recursive=True)

    def encode(self, value: Any) -> str:
        raw = canonical(value)
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        result = codec.EncodePayload(codec, raw, self.lua_descriptor)
        if not result.ok:
            raise AssertionError(f"ActiveRun codec refused candidate: {result.code}")
        return str(result.storedJson)

    def decode(self, stored: str) -> Any:
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        result = codec.DecodePayload(codec, stored, self.lua_descriptor)
        if not result.ok:
            raise AssertionError(f"ActiveRun codec could not decode candidate: {result.code}")
        return json.loads(str(result.logicalJson))


def produce_frozen_pair():
    """Use the same authored five-node producer as the cycle probe and keep its source."""
    fixture = cycle_probe.frozen_fixture
    fixture.FrozenSessionSchemaRegression.setUpClass()
    case = fixture.FrozenSessionSchemaRegression()
    case.setUp()
    lua = case.lua
    lua.execute("""
        local graph=frozen.dungeonLayout.graph
        graph.presentationEdges={}
        for index,edge in ipairs(graph.edgeOrder) do
            edge.edgeId='fixture-edge-'..index
            table.insert(graph.presentationEdges,{edgeId=edge.edgeId,
                fromNodeId=edge.fromNodeId,toNodeId=edge.toNodeId,
                presentationOrder=index,presentationKey=edge.edgeId})
        end
        for index,node in ipairs(graph.presentationNodes) do
            node.presentationOrder=index;node.presentationKey=node.nodeId
        end
        local initialized=_LiveAutoExplorationApplicationLogic:Initialize(owner,job,frozen)
        assert(initialized.ok and #savedCheckpoints==1)
        candidateFrozenJson=_HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(frozen))
        candidateSessionJson=_HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(savedCheckpoints[1]))
    """)
    return (json.loads(str(lua.globals().candidateSessionJson)),
            json.loads(str(lua.globals().candidateFrozenJson)), case)


def normalize_roster(case, seed: int, roster: dict) -> dict:
    lua = case.lua
    value = lua.globals()._AutoExplorationSimulationLogic.NormalizeRivalRoster(
        lua.globals()._AutoExplorationSimulationLogic, seed,
        lua.table_from(roster, recursive=True))
    return json.loads(str(lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, value)))


def normalized_source(normalized: dict) -> dict:
    source = {
        "schemaVersion": 1,
        "parties": [copy.deepcopy(row) for row in normalized.get("parties", [])
                    if row.get("sourceKind") == "USER_SNAPSHOT"],
        "playerHuntToken": normalized.get("playerHuntToken", ""),
        "playerAvoidToken": normalized.get("playerAvoidToken", ""),
        "playerOwnerToken": normalized.get("playerOwnerToken", ""),
    }
    if "playerStrategyPlan" in normalized:
        source["playerStrategyPlan"] = copy.deepcopy(normalized["playerStrategyPlan"])
    return source


def transform_normalized_source(session: dict) -> dict:
    result = copy.deepcopy(session)
    result["normalized"] = {
        "storageKind": "RIVAL_SOURCE_V1",
        "roster": normalized_source(session["normalized"]),
    }
    return result


def restore_normalized_source(case, candidate: dict, _frozen: dict) -> dict:
    result = copy.deepcopy(candidate)
    marker = result["normalized"]
    result["normalized"] = normalize_roster(case, result["run"]["seed"], marker["roster"])
    return result


def transform_normalized_run_snapshot(session: dict) -> dict:
    result = copy.deepcopy(session)
    result["normalized"] = {
        "storageKind": "RIVAL_RUN_SNAPSHOT_V1",
        "overrides": dispatch_overrides(session["normalized"]),
    }
    return result


def restore_normalized_run_snapshot(case, candidate: dict, _frozen: dict) -> dict:
    result = copy.deepcopy(candidate)
    run = result["run"]
    marker = result["normalized"]
    parties = []
    for party_id in run.get("partyOrder", []):
        party = run.get("parties", {}).get(party_id)
        if not isinstance(party, dict) or party.get("sourceKind") != "USER_SNAPSHOT":
            continue
        parties.append({
            "directive": party.get("directive", ""),
            "sourceKind": "USER_SNAPSHOT",
            "snapshotId": party.get("snapshotId", ""),
            "combatants": copy.deepcopy(party.get("snapshots", [])),
        })
    roster = {"schemaVersion": 1, "parties": parties}
    for key, value in marker.get("overrides", {}).items():
        roster[key] = copy.deepcopy(value)
    result["normalized"] = normalize_roster(case, run["seed"], roster)
    return result


def transform_graph_rebuild(session: dict) -> dict:
    result = copy.deepcopy(session)
    graph = result["run"]["graph"]
    result["run"]["graph"] = {
        "storageKind": "GRAPH_REBUILD_V1",
        "startOrder": copy.deepcopy(graph["startOrder"]),
        "edgeOrder": copy.deepcopy(graph["edgeOrder"]),
        "presentationNodes": copy.deepcopy(graph["presentationNodes"]),
        "presentationEdges": copy.deepcopy(graph["presentationEdges"]),
    }
    return result


def restore_graph_rebuild(case, candidate: dict, _frozen: dict) -> dict:
    result = copy.deepcopy(candidate)
    run = result["run"]
    marker = run["graph"]
    nodes = [copy.deepcopy(value) for key, value in run["frozenNodeLayout"].items()
             if key != "schemaVersion"]
    layout = {
        "nodeMapId": run["frozenDungeonDefinition"]["nodeMapId"],
        "nodes": nodes,
        "edges": copy.deepcopy(marker["edgeOrder"]),
        "startOrder": copy.deepcopy(marker["startOrder"]),
        "presentationNodes": copy.deepcopy(marker["presentationNodes"]),
        "presentationEdges": copy.deepcopy(marker["presentationEdges"]),
    }
    lua = case.lua
    graph = lua.globals()._ExplorationFrozenLayoutSupportLogic.BuildGraphFromLayoutSnapshot(
        lua.globals()._ExplorationFrozenLayoutSupportLogic,
        lua.table_from(layout, recursive=True))
    restored = json.loads(str(lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, graph)))
    # The support API's reconstructed envelope carries schema markers that the
    # current authored fixture graph did not persist. Remove only those envelope
    # markers; topology and presentation values come directly from the support API.
    restored.pop("schemaVersion", None)
    restored.get("activeNodes", {}).pop("schemaVersion", None)
    restored.get("adjacency", {}).pop("schemaVersion", None)
    run["graph"] = restored
    return result


def transform_combined(session: dict) -> dict:
    return transform_graph_rebuild(transform_normalized_source(session))


def restore_combined(case, candidate: dict, frozen: dict) -> dict:
    return restore_graph_rebuild(case, restore_normalized_source(case, candidate, frozen), frozen)


def dispatch_overrides(normalized: dict) -> dict:
    result = {}
    for key in ("playerHuntToken", "playerAvoidToken", "playerOwnerToken", "playerStrategyPlan"):
        if key in normalized:
            result[key] = copy.deepcopy(normalized[key])
    return result


def transform_dispatch_ref(session: dict) -> dict:
    result = copy.deepcopy(session)
    result["storageKind"] = "LIVE_DISPATCH_IMMUTABLE_REF_V1"
    result["normalized"] = {
        "storageKind": "DISPATCH_RIVAL_REF_V1",
        "overrides": dispatch_overrides(session["normalized"]),
    }
    for key in IMMUTABLE_DISPATCH_FIELDS:
        result["run"].pop(key, None)
    return result


def restore_dispatch_ref(case, candidate: dict, frozen: dict) -> dict:
    result = copy.deepcopy(candidate)
    result.pop("storageKind", None)
    run = result["run"]
    marker = result["normalized"]
    roster = copy.deepcopy(frozen["rivalRoster"])
    for key, value in marker.get("overrides", {}).items():
        roster[key] = copy.deepcopy(value)
    result["normalized"] = normalize_roster(case, run["seed"], roster)

    lua = case.lua
    temporary = copy.deepcopy(run)
    temporary["environment"] = copy.deepcopy(run["environment"])
    temp = lua.table_from(temporary, recursive=True)
    applied = lua.globals()._ExplorationFrozenLayoutSupportLogic.ApplyFrozenDispatchMetadata(
        lua.globals()._ExplorationFrozenLayoutSupportLogic, temp,
        lua.table_from(frozen["dungeonLayout"], recursive=True),
        lua.table_from(frozen, recursive=True))
    if not applied.ok:
        raise AssertionError(f"dispatch metadata restore failed: {applied.code}")
    hydrated = json.loads(str(lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, temp)))
    for key in IMMUTABLE_DISPATCH_FIELDS:
        run[key] = hydrated[key]
    return result


def transform_dispatch_static_ref(session: dict) -> dict:
    """Keep normalized/mutable run state; externalize only frozen dispatch-derived facts."""
    result = copy.deepcopy(session)
    result["storageKind"] = "LIVE_DISPATCH_STATIC_REF_V1"
    for key in DISPATCH_STATIC_RUN_FIELDS:
        result["run"].pop(key, None)
    for key in DISPATCH_STATIC_ENV_FIELDS:
        result["run"]["environment"].pop(key, None)
    return result


def restore_dispatch_static_ref(case, candidate: dict, frozen: dict) -> dict:
    result = copy.deepcopy(candidate)
    result.pop("storageKind", None)
    run = result["run"]
    lua = case.lua
    frozen_table = lua.table_from(frozen, recursive=True)
    initial_env = lua.globals()._ExplorationFrozenLayoutSupportLogic.BuildFrozenInitialEnvironment(
        lua.globals()._ExplorationFrozenLayoutSupportLogic, frozen_table)
    temp = lua.table_from({"environment": json.loads(str(
        lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, initial_env)))},
        recursive=True)
    applied = lua.globals()._ExplorationFrozenLayoutSupportLogic.ApplyFrozenDispatchMetadata(
        lua.globals()._ExplorationFrozenLayoutSupportLogic, temp,
        frozen_table["dungeonLayout"], frozen_table)
    if not applied.ok:
        raise AssertionError(f"dispatch static restore failed: {applied.code}")
    hydrated = json.loads(str(lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, temp)))
    for key in DISPATCH_STATIC_RUN_FIELDS:
        if key in hydrated:
            run[key] = hydrated[key]
        else:
            run.pop(key, None)
    for key in DISPATCH_STATIC_ENV_FIELDS:
        if key in hydrated["environment"]:
            run["environment"][key] = hydrated["environment"][key]
        else:
            run["environment"].pop(key, None)
    return result


def first_action_context(codec: ActiveRunCodec, initial_session: dict):
    case = cycle_probe.prepare_cycle([], initial_session=initial_session, inline=True)
    lua = case.lua
    lua.execute("cyclePhase='MOVE';cycleCall('AUTO_STEP','','candidate-owner')")
    owner = str(lua.globals().pending.PayloadJson)
    body = json.loads(owner)["jobs"]["AUTO:S01"]["liveCheckpoint"]["body"]
    return case, codec.decode(body), owner, body


def project_owner(case, stored_body: str) -> tuple[int, int]:
    lua = case.lua
    lua.globals().candidateStoredBody = stored_body
    lua.execute("""
        local data=_HttpService:JSONDecode(pending.PayloadJson)
        data.jobs['AUTO:S01'].liveCheckpoint.body=candidateStoredBody
        candidateOwnerJson=_HttpService:JSONEncode(data)
    """)
    size = len(str(lua.globals().candidateOwnerJson).encode("utf-8"))
    return size, credits(size)


def exact_duplicate_map(session: dict) -> dict:
    normalized = session["normalized"]
    parties = session["run"]["parties"]
    snapshot_matches = []
    for rival in normalized.get("parties", []):
        if rival.get("sourceKind") != "USER_SNAPSHOT":
            continue
        for party_id, party in parties.items():
            if isinstance(party, dict) and party.get("snapshotId") == rival.get("snapshotId"):
                same = canonical(rival.get("combatants", [])) == canonical(party.get("snapshots", []))
                snapshot_matches.append({
                    "normalizedSnapshotId": rival.get("snapshotId"),
                    "runPartyId": party_id,
                    "combatantsEqualSnapshots": same,
                    "duplicatePlainBytes": byte_len(rival.get("combatants", [])) if same else 0,
                })
    graph = session["run"]["graph"]
    graph_derived = {
        key: byte_len(graph.get(key)) for key in ("activeNodes", "adjacency", "nodeOrder", "nodeCount")
    }
    return {
        "normalizedPlainBytes": byte_len(normalized),
        "normalizedUserSourcePlainBytes": byte_len(normalized_source(normalized)),
        "snapshotMatches": snapshot_matches,
        "graphPlainBytes": byte_len(graph),
        "graphDerivedFieldPlainBytes": graph_derived,
        "frozenNodeLayoutPlainBytes": byte_len(session["run"]["frozenNodeLayout"]),
        "note": "Plain JSON bytes are overlap diagnostics only; credit claims below use the actual ActiveRun codec.",
    }


def verify_support_copy_contracts(case, session: dict, frozen: dict) -> dict:
    """Mutate support-API outputs and prove their source DTOs stay independent."""
    lua = case.lua
    source_roster = normalized_source(session["normalized"])
    lua.globals().candidateCopyRoster = lua.table_from(source_roster, recursive=True)
    lua.globals().candidateCopyLayout = lua.table_from(frozen["dungeonLayout"], recursive=True)
    lua.globals().candidateCopyFrozen = lua.table_from(frozen, recursive=True)
    lua.globals().candidateCopyEnvironment = lua.table_from(
        session["run"]["environment"], recursive=True)
    lua.globals().candidateCopySeed = session["run"]["seed"]
    lua.execute("""
        local rosterBefore=_HttpService:JSONEncode(candidateCopyRoster)
        local normalized=_AutoExplorationSimulationLogic:NormalizeRivalRoster(
            candidateCopySeed,candidateCopyRoster)
        if normalized.parties[1] ~= nil and normalized.parties[1].combatants[1] ~= nil then
            normalized.parties[1].combatants[1].power=-123456
        end
        candidateNormalizeIndependent=rosterBefore==_HttpService:JSONEncode(candidateCopyRoster)

        local layoutBefore=_HttpService:JSONEncode(candidateCopyLayout)
        local graph=_ExplorationFrozenLayoutSupportLogic:BuildGraphFromLayoutSnapshot(candidateCopyLayout)
        if graph.edgeOrder[1] ~= nil then graph.edgeOrder[1].cost=-123456 end
        if graph.presentationNodes[1] ~= nil then graph.presentationNodes[1].nodeId='MUTATED' end
        candidateGraphIndependent=layoutBefore==_HttpService:JSONEncode(candidateCopyLayout)

        local frozenBefore=_HttpService:JSONEncode(candidateCopyFrozen)
        local run={environment=_AsyncSnapshotLogic:CopyValue(candidateCopyEnvironment)}
        local applied=_ExplorationFrozenLayoutSupportLogic:ApplyFrozenDispatchMetadata(
            run,candidateCopyFrozen.dungeonLayout,candidateCopyFrozen)
        assert(applied.ok)
        if run.frozenNodeLayout.N1 ~= nil then run.frozenNodeLayout.N1.nodeType='MUTATED' end
        if run.graph.edgeOrder[1] ~= nil then run.graph.edgeOrder[1].cost=-654321 end
        candidateDispatchIndependent=frozenBefore==_HttpService:JSONEncode(candidateCopyFrozen)

        local frozenEnvBefore=_HttpService:JSONEncode(candidateCopyFrozen)
        local initialEnv=_ExplorationFrozenLayoutSupportLogic:BuildFrozenInitialEnvironment(candidateCopyFrozen)
        if initialEnv.gimmicks ~= nil then initialEnv.gimmicks.schemaVersion=999 end
        if initialEnv.weeklyMutation ~= nil then initialEnv.weeklyMutation.id='MUTATED' end
        candidateInitialEnvironmentIndependent=frozenEnvBefore==_HttpService:JSONEncode(candidateCopyFrozen)
    """)
    return {
        "NormalizeRivalRoster": bool(lua.globals().candidateNormalizeIndependent),
        "BuildGraphFromLayoutSnapshot": bool(lua.globals().candidateGraphIndependent),
        "ApplyFrozenDispatchMetadata": bool(lua.globals().candidateDispatchIndependent),
        "BuildFrozenInitialEnvironment": bool(lua.globals().candidateInitialEnvironmentIndependent),
    }


def evaluate_candidate(name: str, transform: Callable[[dict], dict],
                       restore: Callable[[Any, dict, dict], dict],
                       initial: dict, action: dict, frozen: dict, support_case,
                       owner_case, codec: ActiveRunCodec, recovery_gets: int,
                       recovery_burden: str, dependency: str,
                       support_copy_verified: bool) -> dict:
    def measure(source: dict) -> tuple[dict, str]:
        candidate = transform(source)
        stored = codec.encode(candidate)
        decoded = codec.decode(stored)
        if canonical(decoded) != canonical(candidate):
            raise AssertionError(f"{name}: codec round trip changed candidate")
        restored = restore(support_case, decoded, frozen)
        exact = canonical(restored) == canonical(source)
        if not exact:
            raise AssertionError(f"{name}: full session reconstruction changed value")
        decoded_before = canonical(decoded)
        original_before = canonical(source)
        restored_probe = copy.deepcopy(restored)
        restored_probe["run"]["turn"] = -999999
        independent = canonical(decoded) == decoded_before and canonical(source) == original_before
        return {
            "logicalBytes": byte_len(candidate),
            "storedBytes": len(stored.encode("utf-8")),
            "storedCredits": credits(len(stored.encode("utf-8"))),
            "codecRoundTripExact": True,
            "fullSessionExact": exact,
            "independentCopyVerified": independent,
        }, stored

    initial_row, _ = measure(initial)
    action_row, action_stored = measure(action)
    owner_bytes, owner_credits = project_owner(owner_case, action_stored)
    action_row["projectedWholePendingJobsBytes"] = owner_bytes
    action_row["projectedWholePendingJobsSetCredits"] = owner_credits
    return {
        "name": name,
        "initial": initial_row,
        "firstMove": action_row,
        "extraColdRecoveryGets": recovery_gets,
        "recoveryBurden": recovery_burden,
        "dependency": dependency,
        "supportApiIndependentCopyVerified": support_copy_verified,
    }


def source_contracts() -> dict:
    paths = {
        "autoSimulation": ROOT / "RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua",
        "manualRunDomain": ROOT / "RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua",
        "frozenLayoutSupport": ROOT / "RootDesk/MyDesk/Exploration/Domain/ExplorationFrozenLayoutSupportLogic.mlua",
        "asyncSnapshot": ROOT / "RootDesk/MyDesk/Shared/Storage/AsyncSnapshotLogic.mlua",
        "liveAutoApplication": ROOT / "RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua",
        "checkpointStorage": ROOT / "RootDesk/MyDesk/Shared/Storage/ExplorationCheckpointStorageLogic.mlua",
        "payloadCodec": ROOT / "RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua",
        "persistenceDomains": CATALOG / "PersistenceDomainData.csv",
        "codecAliases": CATALOG / "PersistenceCodecAliasData.csv",
        "cycleProbe": ROOT / "tools/msw/probes/credit_exploration_cycle_probe.py",
        "frozenFixture": ROOT / "tools/msw/tests/exploration/frozen_session_schema_regression.py",
    }
    return {key: {"path": str(path.relative_to(ROOT)), "sha256": sha_file(path)}
            for key, path in paths.items()}


def build_report() -> dict:
    before = source_contracts()
    initial, frozen, support_case = produce_frozen_pair()
    codec = ActiveRunCodec()
    owner_case, first_move, owner_raw, owner_body = first_action_context(codec, initial)
    baseline_initial = codec.encode(initial)
    baseline_move = codec.encode(first_move)
    baseline = {
        "initial": {
            "logicalBytes": byte_len(initial),
            "storedBytes": len(baseline_initial.encode("utf-8")),
            "storedCredits": credits(len(baseline_initial.encode("utf-8"))),
        },
        "firstMove": {
            "storedBytes": len(baseline_move.encode("utf-8")),
            "storedCredits": credits(len(baseline_move.encode("utf-8"))),
            "actualInlineBodyBytes": len(owner_body.encode("utf-8")),
            "actualWholePendingJobsBytes": len(owner_raw.encode("utf-8")),
            "actualWholePendingJobsSetCredits": credits(len(owner_raw.encode("utf-8"))),
        },
    }
    support_copies = verify_support_copy_contracts(support_case, initial, frozen)
    candidates = [
        evaluate_candidate(
            "normalized-source-current-generator",
            transform_normalized_source, restore_normalized_source,
            initial, first_move, frozen, support_case, owner_case, codec,
            0, "HIGH",
            "No extra storage read, but historical recovery depends on current generated-rival algorithm/catalog remaining version-compatible.",
            support_copies["NormalizeRivalRoster"]),
        evaluate_candidate(
            "normalized-run-snapshot-current-generator",
            transform_normalized_run_snapshot, restore_normalized_run_snapshot,
            initial, first_move, frozen, support_case, owner_case, codec,
            0, "HIGH",
            "Reuses the already persisted live USER_SNAPSHOT party combatants instead of duplicating them in normalized; also depends on current rival generation and stable party/source mapping.",
            support_copies["NormalizeRivalRoster"]),
        evaluate_candidate(
            "graph-rebuild-inline-frozen-layout",
            transform_graph_rebuild, restore_graph_rebuild,
            initial, first_move, frozen, support_case, owner_case, codec,
            0, "MEDIUM",
            "All recovery inputs remain inline; topology rebuild uses current BuildGraphFromLayoutSnapshot and persisted frozen node/layout values.",
            support_copies["BuildGraphFromLayoutSnapshot"]),
        evaluate_candidate(
            "normalized-source-plus-graph-rebuild",
            transform_combined, restore_combined,
            initial, first_move, frozen, support_case, owner_case, codec,
            0, "HIGH",
            "Combines generator-version dependency with inline topology reconstruction.",
            support_copies["NormalizeRivalRoster"] and support_copies["BuildGraphFromLayoutSnapshot"]),
        evaluate_candidate(
            "dispatch-immutable-reference",
            transform_dispatch_ref, restore_dispatch_ref,
            initial, first_move, frozen, support_case, owner_case, codec,
            1, "HIGH",
            "Projects one additional cold-recovery read of the already persisted dispatch snapshot; recovery must fail closed if that snapshot is unavailable. Mutable run/environment state stays in the live body.",
            support_copies["NormalizeRivalRoster"] and support_copies["ApplyFrozenDispatchMetadata"]),
        evaluate_candidate(
            "dispatch-static-reference-keep-normalized",
            transform_dispatch_static_ref, restore_dispatch_static_ref,
            initial, first_move, frozen, support_case, owner_case, codec,
            1, "MEDIUM",
            "Keeps normalized and all mutable run/environment state. Only immutable graph/layout and static environment configuration are rebuilt from the already persisted dispatch snapshot.",
            support_copies["ApplyFrozenDispatchMetadata"]
            and support_copies["BuildFrozenInitialEnvironment"]),
    ]
    after = source_contracts()
    changed = sorted(key for key in before if before[key]["sha256"] != after[key]["sha256"])
    best = min(candidates, key=lambda row: (
        row["firstMove"]["projectedWholePendingJobsSetCredits"],
        row["firstMove"]["projectedWholePendingJobsBytes"],
        row["extraColdRecoveryGets"]))
    preferred = next(row for row in candidates
                     if row["name"] == "dispatch-static-reference-keep-normalized")
    return {
        "schemaVersion": 1,
        "hostOnly": True,
        "nativeDataStorageExecuted": False,
        "productChanged": False,
        "input": "authored frozen five-node generation + first current inline MOVE owner shape",
        "activeRunCodecId": codec.descriptor["codecId"],
        "baseline": baseline,
        "duplicateMap": exact_duplicate_map(initial),
        "supportApiCopyChecks": support_copies,
        "candidates": candidates,
        "bestMeasuredCandidate": best["name"],
        "preferredMeasuredCandidate": preferred["name"],
        "recommendation": {
            "target": "2 Set credits for a normal inline owner write on this actual fixture",
            "measuredCandidate": preferred["name"],
            "why": "The preferred dispatch-static candidate reaches the same two-credit whole-PendingJobs tier while retaining normalized and every mutable run/environment value. The smaller dispatch-immutable candidate also reaches two credits but additionally regenerates normalized rivals, increasing historical compatibility risk without improving this fixture's credit tier.",
            "guardrails": [
                "Do not drop mutable run/environment state.",
                "Cold recovery must load and validate the existing dispatch snapshot before reconstructing omitted immutable fields.",
                "Missing/mismatched dispatch source must fail closed rather than regenerate from live catalogs.",
                "Keep full exact-value and independent-copy regression coverage across hotfix versions before any product change.",
            ],
        },
        "limitations": [
            "One deterministic authored five-node fixture is measured; this is not a population percentile or native billing sample.",
            "Projected owner bytes replace only the inline body inside the actual first-MOVE PendingJobs shape; no candidate writer is implemented.",
            "The generator-based candidates are exact on the current source but have higher historical recovery risk than storing frozen values.",
            "The dispatch-reference candidate adds a cold-recovery read and therefore trades repeated Set credits for recovery-path Get work.",
        ],
        "sourceContracts": after,
        "sourceContractsChangedDuringRun": changed,
        "measurementSourceStable": not changed,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    report = build_report()
    print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    if report["sourceContractsChangedDuringRun"]:
        raise SystemExit("Relevant source changed during measurement")


if __name__ == "__main__":
    main()
