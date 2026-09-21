from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
RUNNER = HERE / "run_mapplay_validation.py"
spec = importlib.util.spec_from_file_location("mapplay_run", RUNNER)
if spec is None or spec.loader is None:
    raise ImportError("cannot load mapplay evidence runner")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def sha(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def main() -> None:
    target = HERE / "server_serialize_result.json"
    if target.exists():
        raise FileExistsError("server serialize result already exists")
    session, pending_raw = module.load_exact_inputs()
    harness, _ = module.build_harness(session, pending_raw)
    lua = harness.lua
    g = lua.globals()

    # Add only the aggregate serialization method that ClaimAutoFinalizeResponse uses after
    # publishing its detached response. Keep the exact PendingJobs instance from build_harness.
    previous = harness.classes.pop("PendingJobComponent", None)
    supplemental = harness.load_class("PendingJobComponent", {"ReplaceData"})
    if previous is not None:
        previous.ReplaceData = supplemental.ReplaceData
        harness.classes["PendingJobComponent"] = previous
        g._PendingJobComponent = previous
    g.pending.ReplaceData = supplemental.ReplaceData

    harness.load_class("ExplorationSettlementApplicationLogic", {"AutoEnvelope", "ClaimAutoFinalizeResponse"})
    lua.execute(r'''
        serverSerializeStorageCalls = 0
        _PersistenceUnitOfWorkLogic = {
            ChangedEntries = function() return {} end,
            Commit = function() serverSerializeStorageCalls = serverSerializeStorageCalls + 1; error('unexpected commit') end,
            Rollback = function() serverSerializeStorageCalls = serverSerializeStorageCalls + 1; error('unexpected rollback') end,
        }
        local serverJob = _MasterDataValueLogic:CopyValue(exactJob)
        serverJob.result = _MasterDataValueLogic:CopyValue(serverJob.result or {})
        -- This is the exact replay produced from the stored completed run by current BuildArchiveRecord.
        -- No trace row, identity, battle, or job field is synthesized.
        serverJob.result.replay = _MasterDataValueLogic:CopyValue(exactArchiveRecord.replay)
        local response = _ExplorationSettlementApplicationLogic:ClaimAutoFinalizeResponse(
            {}, {}, { pending = pending }, exactPendingData,
            { ok = true, code = 'OK', mutated = false, job = serverJob },
            { mutated = false }, exactJob.jobId)
        assert(response.ok and response.payloadJson ~= '')
        claimFinalizePayloadJson = response.payloadJson
    ''')
    actual = str(g.claimFinalizePayloadJson)
    expected = str(g.observerPayloadJson)
    result = {
        "schemaVersion": 1,
        "method": "ExplorationSettlementApplicationLogic.ClaimAutoFinalizeResponse",
        "inputJob": "exact PendingJobs96 GetAutoJobFromData result",
        "inputReplay": "exact current BuildArchiveRecord replay from decoded main96 completed run",
        "payloadBytes": len(actual.encode("utf-8")),
        "payloadSha256": sha(actual),
        "matchesMapplayObserverPayloadBytesExactly": actual == expected,
        "serverSerializeStorageCalls": int(g.serverSerializeStorageCalls),
        "rawPayloadDumped": False,
        "nativePassClaimed": False,
    }
    if not result["matchesMapplayObserverPayloadBytesExactly"]:
        raise AssertionError("current ClaimAutoFinalizeResponse changed observer payload bytes")
    if result["serverSerializeStorageCalls"] != 0:
        raise AssertionError("server serialize unexpectedly attempted persistence")
    with target.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))


if __name__ == "__main__":
    main()
