"""Compare frozen v3 and implemented v4 bytes on authored LiveAuto sessions.

This probe reuses live_auto_checkpoint_regression's actual LiveAuto application,
UoW, session shape and one-battle simulation port. It replaces only checkpoint
transport with a measuring port using the frozen v3 encoder, then compares the
current v4 public codec. It does not run existing test bodies, Maker, or live DataStorage.
"""
import importlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/msw/tests/exploration"))
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))

from checkpoint_decode_failure_regression import connect_actual_codec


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

live_fixture = _RemovedLegacyFixture("live_auto_checkpoint_regression")
frozen_fixture = _RemovedLegacyFixture("frozen_session_schema_regression")


CODEC_ID = "ACTIVE_RUN_TEXT_KEYS_3"
CURRENT_CODEC_ID = "ACTIVE_RUN_TEXT_KEYS_4"
CHUNK_BYTES = 280000
MAX_CHUNKS = 8


def utf8_len(value):
    return len(value.encode("utf-8"))


def json_bytes(value):
    return utf8_len(json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True))


def walk_properties(value, counts, static_sizes):
    if isinstance(value, dict):
        for key, child in value.items():
            counts[key] += 1
            if key in {
                "snapshots", "combatants", "rivalRoster", "nodes", "edges", "encounters",
                "layout", "dungeonId", "dungeonName", "runRulesVersion",
                "graphSchemaVersion", "nodeLayoutVersion", "frozen",
            }:
                static_sizes[key].append(json_bytes(child))
            walk_properties(child, counts, static_sizes)
    elif isinstance(value, list):
        for child in value:
            walk_properties(child, counts, static_sizes)


def duplicate_subtree_stats(value):
    seen = Counter()

    def visit(child):
        if isinstance(child, (dict, list)):
            canonical = json.dumps(child, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
            size = utf8_len(canonical)
            if size >= 128:
                seen[(canonical, size)] += 1
            if isinstance(child, dict):
                for grandchild in child.values():
                    visit(grandchild)
            else:
                for grandchild in child:
                    visit(grandchild)

    visit(value)
    repeats = [
        {"bytes": size, "count": count, "duplicateBytes": size * (count - 1)}
        for (_, size), count in seen.items() if count > 1
    ]
    repeats.sort(key=lambda row: (row["duplicateBytes"], row["bytes"]), reverse=True)
    return {
        "groups": len(repeats),
        "duplicateBytes": sum(row["duplicateBytes"] for row in repeats),
        "top": repeats[:8],
    }


def main():
    live_fixture.LiveAutoCheckpointRegression.setUpClass()
    case = live_fixture.LiveAutoCheckpointRegression()
    case.setUp()
    harness, lua = case.h, case.lua

    # Load the real ActiveRun codec/catalog but retain the existing fixture's transport.
    measuring_transport = lua.globals()._ExplorationCheckpointStorageLogic
    connect_actual_codec(harness)
    lua.globals()._ExplorationCheckpointStorageLogic = measuring_transport

    # Every SaveSession write now gets exact current-codec bytes in its returned reference.
    lua.execute(f"""
        probeWrites={{}}
        local descriptor={{codecId='{CODEC_ID}',schemaVersion=1}}
        _ExplorationCheckpointStorageLogic.Save=function(_,owner,value)
            checkpointSerial=checkpointSerial+1
            local logical=_HttpService:JSONEncode(value)
            local encoded=_PersistenceTextKeyCodecLogic:EncodePayload(logical,descriptor)
            assert(encoded.ok, encoded.code)
            local bytes=#encoded.storedJson
            local chunks=math.max(1,math.ceil(bytes/{CHUNK_BYTES}))
            if chunks>{MAX_CHUNKS} then return {{ok=false,code='CHECKPOINT_TOO_LARGE'}} end
            local ref={{prefix='checkpoint-'..checkpointSerial,count=chunks,bytes=bytes}}
            checkpointRecords[ref.prefix]=copy(value)
            table.insert(probeWrites,{{kind=value.replays~=nil and 'REPLAY' or 'MAIN',
                logical=logical,stored=encoded.storedJson,logicalBytes=#logical,
                storedBytes=bytes,chunks=chunks}})
            return {{ok=true,reference=ref}}
        end
    """)

    samples = []

    def capture(label, battle_count):
        writes = lua.globals().probeWrites
        current = [writes[index] for index in range(1, len(writes) + 1)]
        main_rows = [row for row in current if row["kind"] == "MAIN"]
        replay_rows = [row for row in current if row["kind"] == "REPLAY"]
        samples.append({
            "label": label,
            "battles": battle_count,
            "writes": len(current),
            "mainStoredBytes": main_rows[-1]["storedBytes"] if main_rows else 0,
            "mainLogicalBytes": main_rows[-1]["logicalBytes"] if main_rows else 0,
            "mainChunks": main_rows[-1]["chunks"] if main_rows else 0,
            "replayStoredBytes": replay_rows[-1]["storedBytes"] if replay_rows else 0,
            "replayLogicalBytes": replay_rows[-1]["logicalBytes"] if replay_rows else 0,
            "replayChunks": replay_rows[-1]["chunks"] if replay_rows else 0,
        })

    first_result, first_payload = case.call("AUTO_STEP", 1, "probe-step-1")
    assert first_result.ok
    capture("battle-1", 1)
    first_battle = first_payload["run"]["pendingBattleId"]
    ack_result, _ = case.call("AUTO_ACK_REPLAY", 2, "probe-ack-1", first_battle)
    assert ack_result.ok
    lua.execute("DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000")

    second_result, second_payload = case.call("AUTO_STEP", 3, "probe-step-2")
    assert second_result.ok
    capture("battle-2", 2)
    second_battle = second_payload["run"]["pendingBattleId"]
    ack_result, _ = case.call("AUTO_ACK_REPLAY", 4, "probe-ack-2", second_battle)
    assert ack_result.ok
    lua.execute("DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000")

    third_result, third_payload = case.call("AUTO_STEP", 5, "probe-step-3")
    assert third_result.ok
    capture("battle-3", 3)

    writes_table = lua.globals().probeWrites
    writes = []
    for index in range(1, len(writes_table) + 1):
        row = writes_table[index]
        writes.append({
            "kind": row["kind"],
            "logical": row["logical"],
            "stored": row["stored"],
            "logicalBytes": row["logicalBytes"],
            "storedBytes": row["storedBytes"],
            "chunks": row["chunks"],
        })

    # Second band: a session actually built by CreateFrozenSession from the frozen-schema
    # regression's catalog-shaped dispatch/layout input. No existing test body is run.
    frozen_fixture.FrozenSessionSchemaRegression.setUpClass()
    frozen_case = frozen_fixture.FrozenSessionSchemaRegression()
    frozen_case.setUp()
    frozen_lua = frozen_case.lua
    frozen_lua.execute("""
        local result=_LiveAutoExplorationApplicationLogic:Initialize(owner,job,frozen)
        assert(result.ok and #savedCheckpoints==1)
        frozenProbeLogical=_HttpService:JSONEncode(savedCheckpoints[1])
    """)
    frozen_logical = frozen_lua.globals().frozenProbeLogical
    # The frozen v3 encoder is a comparison port, not the current public write API.
    descriptor = lua.table_from({"codecId": CODEC_ID, "schemaVersion": 1})
    frozen_encoded = lua.globals()._PersistenceTextKeyCodecLogic.EncodePayload(
        lua.globals()._PersistenceTextKeyCodecLogic, frozen_logical, descriptor
    )
    assert frozen_encoded.ok
    frozen_chunks = max(1, (frozen_encoded.storedBytes + CHUNK_BYTES - 1) // CHUNK_BYTES)
    assert frozen_chunks <= MAX_CHUNKS
    writes.append({
        "kind": "FROZEN_INIT_MAIN",
        "logical": frozen_logical,
        "stored": frozen_encoded.storedJson,
        "logicalBytes": utf8_len(frozen_logical),
        "storedBytes": frozen_encoded.storedBytes,
        "chunks": frozen_chunks,
    })

    replay_writes = [row for row in writes if row["kind"] == "REPLAY"]
    main_writes = [row for row in writes if row["kind"] == "MAIN"]
    high_main = json.loads(main_writes[-1]["logical"])
    high_replay = json.loads(replay_writes[-1]["logical"])
    frozen_main = json.loads(frozen_logical)

    # Inspect current alias coverage on the exact written payloads.
    catalog = lua.globals()._PersistenceCodecAliasCatalogLogic
    aliases = catalog.GetAliases(catalog, CODEC_ID)
    existing_properties = [aliases[index]["propertyName"] for index in range(1, len(aliases) + 1)]
    existing = set(existing_properties)
    counts = Counter()
    static_sizes = defaultdict(list)
    for row in writes:
        parsed = json.loads(row["logical"])
        walk_properties(parsed, counts, static_sizes)
    frozen_counts = Counter()
    frozen_static_sizes = defaultdict(list)
    walk_properties(frozen_main, frozen_counts, frozen_static_sizes)

    # Rank only properties absent from the current alias catalog. All current orders are
    # three digits, so next aliases 214+ have identical token width during this probe.
    next_order = len(existing_properties) + 1
    alias_token_bytes = len(str(next_order)) + 4  # "$214":
    # manual_command_response_regression injects privateBuild only to assert that private
    # snapshot data survives serialization. It is not a production field, so do not let
    # that fixture marker influence the codec candidate.
    fixture_only_properties = {"privateBuild"}
    ranked = []
    for name, count in counts.items():
        if name in existing or name in fixture_only_properties:
            continue
        original_token_bytes = utf8_len(name) + 3  # "name":
        per_occurrence = original_token_bytes - alias_token_bytes
        if per_occurrence > 0:
            ranked.append({
                "property": name,
                "occurrencesAcrossWrites": count,
                "estimatedGrossSavedBytes": count * per_occurrence,
            })
    ranked.sort(key=lambda row: (
        -row["estimatedGrossSavedBytes"], -row["occurrencesAcrossWrites"], row["property"]
    ))
    frozen_ranked = []
    for name, count in frozen_counts.items():
        if name in existing or name in fixture_only_properties:
            continue
        original_token_bytes = utf8_len(name) + 3
        per_occurrence = original_token_bytes - alias_token_bytes
        if per_occurrence > 0:
            frozen_ranked.append({
                "property": name,
                "occurrences": count,
                "estimatedGrossSavedBytes": count * per_occurrence,
            })
    frozen_ranked.sort(key=lambda row: (
        -row["estimatedGrossSavedBytes"], -row["occurrences"], row["property"]
    ))

    # Compare the implemented successor without mutating either frozen catalog map.
    current_aliases = catalog.GetAliases(catalog, CURRENT_CODEC_ID)
    current_properties = [current_aliases[index]["propertyName"]
                          for index in range(1, len(current_aliases) + 1)]
    assert current_properties[:len(existing_properties)] == existing_properties
    candidate_properties = current_properties[len(existing_properties):]
    current_descriptor = lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor(
        lua.globals()._PersistenceDomainRegistryLogic, "ActiveRun"
    )
    assert current_descriptor.codecId == CURRENT_CODEC_ID
    current_frozen_credits = max(1, (frozen_encoded.storedBytes + 3999) // 4000)
    target_frozen_bytes = max(4000, (current_frozen_credits - 1) * 4000)
    threshold_encoded = lua.globals()._PersistencePayloadCodecLogic.EncodePayload(
        lua.globals()._PersistencePayloadCodecLogic, frozen_logical, current_descriptor
    )
    assert threshold_encoded.ok

    candidate_total = 0
    current_total = sum(row["storedBytes"] for row in writes)
    candidate_credits = 0
    candidate_rows = []
    for row in writes:
        encoded = lua.globals()._PersistencePayloadCodecLogic.EncodePayload(
            lua.globals()._PersistencePayloadCodecLogic, row["logical"], current_descriptor
        )
        assert encoded.ok
        decoded = lua.globals()._PersistencePayloadCodecLogic.DecodePayload(
            lua.globals()._PersistencePayloadCodecLogic, encoded.storedJson, current_descriptor
        )
        assert decoded.ok
        assert json.loads(decoded.logicalJson) == json.loads(row["logical"])
        candidate_total += encoded.storedBytes
        candidate_credits += max(1, (encoded.storedBytes + 3999) // 4000)
        candidate_rows.append({
            "kind": row["kind"],
            "before": row["storedBytes"],
            "after": encoded.storedBytes,
            "saved": row["storedBytes"] - encoded.storedBytes,
        })

    replay_current_sum = sum(row["storedBytes"] for row in replay_writes)
    replay_last = replay_writes[-1]["storedBytes"]
    result = {
        "probe": "credit_checkpoint_payload_probe",
        "baselineCodecId": CODEC_ID,
        "currentCodecId": CURRENT_CODEC_ID,
        "inputPort": "tools/msw/tests/exploration/live_auto_checkpoint_regression.py::LiveAutoCheckpointRegression.setUp + actual LiveAuto Execute/SaveSession",
        "codecPort": "frozen v3 TextKey encoder baseline versus current v4 public PayloadCodec with actual CSV",
        "samples": samples,
        "frozenGeneratedSample": {
            "source": "frozen_session_schema_regression::makeFrozenInput -> actual CreateFrozenSession -> LiveAuto Initialize/SaveSession",
            "logicalBytes": utf8_len(frozen_logical),
            "storedBytes": frozen_encoded.storedBytes,
            "chunks": frozen_chunks,
            "valueCredits4k": max(1, (frozen_encoded.storedBytes + 3999) // 4000),
            "duplicateSubtrees": duplicate_subtree_stats(frozen_main),
        },
        "writeCount": len(writes),
        "writeKinds": dict(Counter(row["kind"] for row in writes)),
        "baselineWriteBytes": current_total,
        "baseline4kValueCredits": sum(max(1, (row["storedBytes"] + 3999) // 4000) for row in writes),
        "maxObservedChunks": max(row["chunks"] for row in writes),
        "replayCumulativeRewrite": {
            "archiveWrites": len(replay_writes),
            "storedBytesByBattle": [row["storedBytes"] for row in replay_writes],
            "sumStoredBytes": replay_current_sum,
            "lastArchiveBytes": replay_last,
            "rewriteAmplificationVsFinalArchive": round(replay_current_sum / replay_last, 4),
            "note": "measured cumulative archive rewrites; not claimed as removable bytes",
        },
        "mainHighWaterDuplicateSubtrees": duplicate_subtree_stats(high_main),
        "replayHighWaterDuplicateSubtrees": duplicate_subtree_stats(high_replay),
        "frozenGeneratedDuplicateSubtrees": duplicate_subtree_stats(frozen_main),
        "staticFieldBytes": {
            key: {"occurrences": len(values), "totalBytes": sum(values), "maxBytes": max(values)}
            for key, values in sorted(static_sizes.items()) if values
        },
        "baselineAliasCount": len(existing_properties),
        "excludedFixtureOnlyProperties": sorted(fixture_only_properties),
        "topMissingAliases": ranked[:12],
        "frozenMissingAliases": frozen_ranked[:20],
        "candidate": {
            "kind": "implemented_versioned_codec_successor",
            "baselineCodecId": CODEC_ID,
            "currentCodecId": CURRENT_CODEC_ID,
            "requiredSuccessorCodecId": "ACTIVE_RUN_TEXT_KEYS_4",
            "reasonForVersionBump": "changing ACTIVE_RUN_TEXT_KEYS_3 aliases changes its fingerprint and would reject existing v3 payloads",
            "requiresV3DecodeCompatibility": True,
            "properties": candidate_properties,
            "addedAliasCount": len(candidate_properties),
            "aliasOrders": list(range(len(existing_properties) + 1,
                                      len(existing_properties) + 1 + len(candidate_properties))),
            "beforeBytesAcrossMeasuredWrites": current_total,
            "afterBytesAcrossMeasuredWrites": candidate_total,
            "savedBytesAcrossMeasuredWrites": current_total - candidate_total,
            "savedPercentAcrossMeasuredWrites": round(
                (current_total - candidate_total) * 100.0 / current_total, 4
            ),
            "before4kValueCreditsAcrossMeasuredWrites": sum(
                max(1, (row["storedBytes"] + 3999) // 4000) for row in writes
            ),
            "after4kValueCreditsAcrossMeasuredWrites": candidate_credits,
            "saved4kValueCreditsAcrossMeasuredWrites": sum(
                max(1, (row["storedBytes"] + 3999) // 4000) for row in writes
            ) - candidate_credits,
            "frozenTargetBytes": target_frozen_bytes,
            "crossesFrozenCreditBoundary": threshold_encoded.storedBytes <= target_frozen_bytes,
            "frozenAfterBytes": next(
                row["after"] for row in candidate_rows if row["kind"] == "FROZEN_INIT_MAIN"
            ),
            "rows": candidate_rows,
            "roundTripExact": True,
            "structureChanged": False,
        },
        "contracts": {
            "chunkBytes": CHUNK_BYTES,
            "maxChunks": MAX_CHUNKS,
            "saveSessionReplayExternalized": True,
            "referencePublishCommitDeleteOrderingUnchangedByCandidate": True,
            "reconnectAndTakeoverShapeUnchangedByCandidate": True,
            "existingV3PayloadsMustRemainDecodable": True,
        },
        "creditBoundaryEvidence": {
            "frozenStoredBytes": frozen_encoded.storedBytes,
            "nextLower4kBoundaryBytes": target_frozen_bytes,
            "bytesAboveBoundary": frozen_encoded.storedBytes - target_frozen_bytes,
            "observedDuplicateLogicalBytes": duplicate_subtree_stats(frozen_main)["duplicateBytes"],
            "replayArchiveMaxStoredBytes": max(row["storedBytes"] for row in replay_writes),
            "replayArchiveAllBelow4k": all(row["storedBytes"] <= 4000 for row in replay_writes),
        },
        "limitations": [
            "Uses the existing live checkpoint regression's production-shaped session and authored SaveSession, not a full Maker/server run.",
            "The battle simulator is the fixture's explicit one-battle port; no reward/action/replay fields produced by that port are removed.",
            "Cumulative replay rewrite and duplicate-subtree figures are measurements only; this probe does not recommend a structural split.",
        ],
    }
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
