"""Offline candidate diagnostics on exact, private, source-generated sessions.

No source simulation, current CSV reconstruction, job mutation or DataStorage.
All storage byte comparisons use the existing authored ActiveRun codec.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import sys
import time
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from credit_live_payload_candidate_probe import ActiveRunCodec
import credit_lossless_session_pack_probe as lzss


def raw(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def shape(value, values):
    if isinstance(value, dict):
        return ["O", *[[key, shape(child, values)] for key, child in sorted(value.items())]]
    if isinstance(value, list):
        return ["A", *[shape(child, values) for child in value]]
    if value is None or not isinstance(value, (str, bool, int, float)):
        raise ValueError("unsupported scalar: retain ordinary codec")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("nonfinite scalar")
    values.append(value)
    return 0


def restore(schema, values, at):
    if schema == 0:
        value = values[at[0]]
        at[0] += 1
        return value
    if schema[0] == "O":
        return {key: restore(child, values, at) for key, child in schema[1:]}
    if schema[0] == "A":
        return [restore(child, values, at) for child in schema[1:]]
    raise ValueError("invalid schema")


def pack_trace(session):
    result = copy.deepcopy(session)
    trace = result.get("run", {}).get("decisionTrace")
    if not isinstance(trace, list) or not trace:
        return result, False
    schemas, identities, rows = [], {}, []
    for row in trace:
        values = []
        schema = shape(row, values)
        identity = raw(schema)
        if identity not in identities:
            identities[identity] = len(schemas) + 1
            schemas.append(schema)
        rows.append([identities[identity], *values])
    result["run"]["decisionTrace"] = {"schemas": schemas, "rows": rows}
    return result, True


def unpack_trace(session):
    result = copy.deepcopy(session)
    package = result["run"]["decisionTrace"]
    rows = []
    for row in package["rows"]:
        at = [1]
        rows.append(restore(package["schemas"][row[0] - 1], row, at))
        assert at[0] == len(row)
    result["run"]["decisionTrace"] = rows
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    codec = ActiveRunCodec()
    # Private experiment only: keep the existing checkpoint per-chunk boundary;
    # the historical inline-only prototype capped decoded input at 32 KiB.
    # This does not change any product/read/owner limit or historical result.
    lzss.MAX_DECODED = 280000
    lzss.MAX_BASE64 = 280000
    lzss.MAX_PACKED_BODY = 280000
    reports = []
    for path in args.inputs:
        content = path.read_bytes()
        session = json.loads(content)
        # Actual SaveSession omits separately owned battle array. Never treat
        # this diagnostic as a new replay ownership implementation.
        assert not session.get("run", {}).get("autoBattleReplays"), "use noncombat witness first"
        baseline = copy.deepcopy(session)
        baseline["run"].pop("autoBattleReplays", None)
        baseline_wire = codec.encode(baseline)
        candidate, selected = pack_trace(baseline)
        inner = codec.encode(candidate)
        # A distinguishable reader-first wire wrapper is charged, including the
        # inner actual codec metadata. No escaped JSON string wrapper is used.
        candidate_wire = raw({"storageCodec": "ACTIVE_RUN_TRACE_ROWS_1", "schemaVersion": baseline["schemaVersion"],
                              "logicalBytes": len(raw(baseline).encode("utf-8")),
                              "inner": json.loads(inner)})
        expanded = unpack_trace(codec.decode(inner)) if selected else codec.decode(inner)
        assert raw(expanded) == raw(baseline)
        run_fields = {key: len(raw(value).encode("utf-8")) for key, value in baseline["run"].items()}
        normalized = baseline.get("normalized", {})
        duplicates = 0
        parties = baseline["run"].get("parties", {})
        for i, rival in enumerate(normalized.get("parties", [])):
            order = baseline["run"].get("partyOrder", [])
            party = parties.get(order[i + 1], {}) if i + 1 < len(order) else {}
            if raw(rival.get("combatants")) == raw(party.get("snapshots")):
                duplicates += len(raw(rival.get("combatants")).encode("utf-8"))
        before = len(baseline_wire.encode("utf-8"))
        after = len(candidate_wire.encode("utf-8"))
        packed_trial = {"status": "INPUT_EXCEEDS_PRIVATE_TRIAL_BOUND"}
        if before <= lzss.MAX_DECODED:
            started = time.perf_counter()
            packed, comparisons = lzss.encode_extended_candidate(baseline_wire.encode("utf-8"))
            elapsed = time.perf_counter() - started
            assert lzss.decode_extended_candidate(packed) == baseline_wire.encode("utf-8")
            packed_trial = {"storedBytes": len(packed.encode("utf-8")),
                            "setCredits": max(1, math.ceil(len(packed.encode("utf-8")) / 4000)),
                            "pythonEncodeSeconds": elapsed, "comparisons": comparisons,
                            "decodedBoundBytes": lzss.MAX_DECODED,
                            "hostLuaDecoder": lzss.lua_decoder_probe(packed, baseline_wire.encode("utf-8"),
                                                                       repetitions=3, extended=True),
                            "exactCurrentStoredBytesRestored": True,
                            "status": "UNADOPTED_PURE_LUA_ENCODER_NOT_YET_MEASURED"}
        reports.append({"inputFile": path.name, "inputSha256": hashlib.sha256(content).hexdigest(),
                        "logicalBytes": len(raw(baseline).encode("utf-8")),
                        "fieldBytes": dict(sorted(run_fields.items(), key=lambda row: row[1], reverse=True)[:8]),
                        "normalizedBytes": len(raw(normalized).encode("utf-8")),
                        "exactRivalSnapshotDuplicateLogicalBytes": duplicates,
                        "beforeFinalUtf8Bytes": before, "candidateFinalUtf8Bytes": after,
                        "beforeMainSetCredits": max(1, math.ceil(before / 4000)),
                        "candidateMainSetCredits": max(1, math.ceil(after / 4000)),
                        "candidateSchemaCount": len(candidate["run"]["decisionTrace"]["schemas"]) if selected else 0,
                        "boundedPackedAlternative": packed_trial,
                        "allValueTypesFieldsArrayOrderEqual": True,
                        "status": "OFFLINE_CANDIDATE_ONLY_NOT_PRODUCT_OR_RATE_PASS"})
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(reports, handle, ensure_ascii=True, indent=2)
    print(json.dumps(reports, ensure_ascii=True, sort_keys=True))


if __name__ == "__main__":
    main()
