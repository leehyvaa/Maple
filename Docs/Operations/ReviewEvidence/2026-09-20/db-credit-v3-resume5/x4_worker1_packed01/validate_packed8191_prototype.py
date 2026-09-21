"""SYNTHETIC_VALIDATION_INPUT_ONLY validation for the evidence-only pure-mLua pack draft."""

from __future__ import annotations

import base64
import hashlib
import json
import math
import random
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "tools/msw/mlua_test_harness.py").is_file())
sys.path[:0] = [str(ROOT / "tools/msw"), str(ROOT / "tools/msw/probes")]

from mlua_test_harness import create_harness, lower_continue  # noqa: E402
import credit_lossless_session_pack_probe as existing  # noqa: E402
import credit_live_payload_candidate_probe as live_candidate  # noqa: E402


CODEC = "ACTIVE_RUN_PACKED_8191_1"
MAX_DECODED = 280000
MAX_BASE64 = 280000
MAX_BODY = 280000
MAX_COMPARISONS = 1_000_000
BUCKETS = 4096
POSITIONS_PER_BUCKET = 4
DRAFT = HERE / "PersistenceTextKeyCodecLogic_ACTIVE_RUN_PACKED_8191_1_draft.mlua.txt"
AUTHORED_REPLAY = HERE.parent / "x4_worker1_schedule01" / "authored_supplied_replay.json"
ACTUAL_INITIAL_SESSION = (HERE.parent / "x4_prime_candidates_01" / "two_step_actual_01"
                          / "external_session_0.json")
ACTUAL_INITIAL_SHA256 = "d7f3b5a1c7497e2ef0622fc5b5f3be7c3fb73e091396d2cd39381536059dea41"
ACTUAL_STORED_MAIN = (HERE.parent / "x4_noncombat_current02" / "external_stored_main_1.json")
ACTUAL_STORED_MAIN_SHA256 = "d10f527a60142f67bb7a99809a4bae22629ffd706ff8e9b87a82001e34eef636"
ACTUAL_STORED_MAIN_48 = (HERE.parent / "x4_noncombat_current02" / "external_stored_main_48.json")
ACTUAL_STORED_MAIN_48_SHA256 = "f4ef0e90d186510b1dc0af27cd48b401195d8329f359b0d2d57a90d2abfb1035"
ACTUAL_STORED_MAIN_96 = (HERE.parent / "x4_noncombat_current02" / "external_stored_main_96.json")
ACTUAL_STORED_MAIN_96_SHA256 = "d0e1fbdf2672322565537ba2904f052afa22318740464d9c932a339c6097b4d0"


def configure_existing_decoder() -> None:
    existing.MAX_DECODED = MAX_DECODED
    existing.MAX_BASE64 = MAX_BASE64
    existing.MAX_PACKED_BODY = MAX_BODY
    existing.EXT_PACKED_CODEC = CODEC
    existing.PACKED_CODECS = set(existing.PACKED_CODECS) | {CODEC}


def load_draft():
    h = create_harness()
    lua = h.lua
    obj = lua.table_from({"_T": lua.table()})
    source = DRAFT.read_text(encoding="utf-8-sig")
    methods = re.findall(r"^\tmethod\s+\w+\s+(\w+)\((.*?)\)\s*\n(.*?)^\tend\s*$", source, re.M | re.S)
    if len(methods) < 7:
        raise AssertionError("draft method extraction unexpectedly incomplete")
    for name, params, body in methods:
        names = [part.strip().split()[-1] for part in params.split(",") if part.strip()]
        body = lower_continue(body)
        obj[name] = lua.eval("function(self" + ((", " + ", ".join(names)) if names else "") + ")\n" + body + "\nend")
    lua.globals().codec = obj
    lua.execute(r'''
        function encodeFromBase64(text)
            local decoded=codec:Packed8191Base64Decode(text)
            if not decoded.ok then return decoded end
            local result=codec:TryEncodeActiveRunPacked8191(decoded.value)
            if result.ok and result.selected==false then result.hostFallbackExact=result.value==decoded.value end
            return result
        end
        function decodeEnvelopeToBase64(envelope)
            local decoded=codec:DecodeActiveRunPacked8191(envelope)
            if not decoded.ok then return decoded end
            local encoded=codec:Packed8191Base64Encode(decoded.value)
            if not encoded.ok then return encoded end
            return {ok=true,value=encoded.value}
        end
        function decodeEnvelopeEquals(envelope,expected)
            local decoded=codec:DecodeActiveRunPacked8191(envelope)
            return decoded.ok==true and decoded.value==expected, decoded.ok and 'OK' or decoded.code
        end
        function encodeRepeatedBinary(segmentBase64,blocks)
            local decoded=codec:Packed8191Base64Decode(segmentBase64)
            if not decoded.ok then return decoded end
            local chunks={}
            for index=1,blocks do
                chunks[#chunks+1]=decoded.value
                chunks[#chunks+1]=string.char((index-1)%64)
            end
            local raw=table.concat(chunks)
            local result=codec:TryEncodeActiveRunPacked8191(raw)
            if result.ok and result.selected==false then result.hostFallbackExact=result.value==raw end
            return result
        end
        function probeOversizedStream()
            return codec:Packed8191Decompress(string.rep('a',210001),1,1)
        end
    ''')
    return h, obj


def adler(raw: bytes) -> int:
    return existing.adler32(raw)


def envelope_for_stream(raw: bytes, stream: bytes) -> str:
    return json.dumps({"storageCodec": CODEC, "schemaVersion": 1, "rawBytes": len(raw),
                       "checksum": adler(raw), "data": base64.b64encode(stream).decode("ascii")},
                      ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def lua_encode_utf8(obj: Any, raw: bytes):
    return obj.TryEncodeActiveRunPacked8191(obj, raw.decode("utf-8"))


def lua_encode_binary(lua: Any, raw: bytes):
    return lua.globals().encodeFromBase64(base64.b64encode(raw).decode("ascii"))


def lua_decode_to_bytes(lua: Any, envelope: str) -> tuple[bool, str, bytes | None]:
    table = lua.table_from(json.loads(envelope), recursive=True)
    result = lua.globals().decodeEnvelopeToBase64(table)
    if not bool(result["ok"]):
        return False, str(result["code"]), None
    return True, "OK", base64.b64decode(str(result["value"]), validate=True)


def result_metrics(result: Any) -> dict[str, Any]:
    keys = ["selected", "reason", "rawBytes", "comparisons", "bucketCount", "peakPositions",
            "peakBucketPositions", "streamBytes", "base64Bytes", "envelopeBytes"]
    row: dict[str, Any] = {}
    for key in keys:
        value = result[key]
        if value is not None:
            row[key] = value
    return row


def timed_encode(lua: Any, obj: Any, raw: bytes, repetitions: int = 3) -> tuple[Any, dict[str, Any]]:
    timings = []
    retained = []
    result = None
    text = raw.decode("utf-8")
    for _ in range(repetitions):
        lua.execute("collectgarbage('collect')")
        before = float(lua.eval("collectgarbage('count')"))
        started = time.perf_counter()
        result = obj.TryEncodeActiveRunPacked8191(obj, text)
        timings.append((time.perf_counter() - started) * 1000)
        retained.append(float(lua.eval("collectgarbage('count')")) - before)
    return result, {"encodeMedianMs": statistics.median(timings), "encodeMaxMs": max(timings),
                    "retainedLuaHeapDeltaKiBMedian": statistics.median(retained),
                    "heapMetric": "post-call retained delta after pre-call full GC; not peak heap"}


def timed_decode(lua: Any, obj: Any, candidate: str, expected: bytes,
                 repetitions: int = 3) -> dict[str, Any]:
    envelope = lua.table_from(json.loads(candidate), recursive=True)
    expected_text = expected.decode("utf-8")
    timings, retained = [], []
    for _ in range(repetitions):
        lua.execute("collectgarbage('collect')")
        before = float(lua.eval("collectgarbage('count')"))
        started = time.perf_counter()
        result = obj.DecodeActiveRunPacked8191(obj, envelope)
        timings.append((time.perf_counter() - started) * 1000)
        retained.append(float(lua.eval("collectgarbage('count')")) - before)
        if not bool(result["ok"]) or str(result["value"]).encode("utf-8") != expected:
            raise AssertionError("timed Lua decode changed exact bytes")
    return {"decodeMedianMs": statistics.median(timings), "decodeMaxMs": max(timings),
            "decodeRetainedLuaHeapDeltaKiBMedian": statistics.median(retained),
            "decodeHeapMetric": "post-call retained delta after pre-call full GC; not peak heap"}


def exact_json_bytes(size: int, byte: bytes = b"a") -> bytes:
    prefix, suffix = b'{"x":"', b'"}'
    if size < len(prefix) + len(suffix):
        raise ValueError(size)
    return prefix + byte * (size - len(prefix) - len(suffix)) + suffix


def find_comparison_limit_input() -> tuple[bytes, bytes, int]:
    rng = random.Random(8191)
    delimiter_values = list(range(64))

    def h3(a: int, b: int, c: int) -> int:
        return ((a * 257 + b) * 257 + c) % BUCKETS

    for _ in range(5000):
        segment = bytes([1, 2, 3]) + bytes(rng.randrange(0, 256) for _ in range(261))
        target = h3(segment[0], segment[1], segment[2])
        if any(h3(segment[i], segment[i + 1], segment[i + 2]) == target for i in range(1, len(segment) - 2)):
            continue
        collision = False
        for d in delimiter_values:
            checks = [
                (segment[-2], segment[-1], d),
                (segment[-1], d, segment[0]),
                (d, segment[0], segment[1]),
            ]
            if any(h3(*triple) == target for triple in checks):
                collision = True
                break
        if collision:
            continue
        blocks = 1050
        raw = b"".join(segment + bytes([delimiter_values[index % 64]]) for index in range(blocks))
        return raw, segment, blocks
    raise AssertionError("could not construct bounded comparison witness")


def require_rejected(obj: Any, lua: Any, envelope: dict[str, Any], expected: str | None = None) -> str:
    result = obj.DecodeActiveRunPacked8191(obj, lua.table_from(envelope, recursive=True))
    if bool(result["ok"]):
        raise AssertionError("corrupt envelope unexpectedly decoded")
    code = str(result["code"])
    if expected is not None and code != expected:
        raise AssertionError((expected, code))
    return code


def main() -> None:
    configure_existing_decoder()
    h, obj = load_draft()
    lua = h.lua
    report: dict[str, Any] = {
        "status": "EVIDENCE_ONLY_PROTOTYPE_NOT_ADOPTED",
        "codecCandidate": CODEC,
        "adopted": False,
        "limits": {"decodedBytes": MAX_DECODED, "base64Chars": MAX_BASE64,
                   "envelopeBytes": MAX_BODY, "window": 8191, "matchMin": 3, "matchMax": 265,
                   "candidatesPerBucket": 4, "comparisonBudget": MAX_COMPARISONS,
                   "prefixBuckets": BUCKETS, "positionsPerBucket": POSITIONS_PER_BUCKET,
                   "positionCapacity": BUCKETS * POSITIONS_PER_BUCKET},
        "sourceContracts": {
            "existingProbeSha256": hashlib.sha256((ROOT / "tools/msw/probes/credit_lossless_session_pack_probe.py").read_bytes()).hexdigest(),
            "draftSha256": hashlib.sha256(DRAFT.read_bytes()).hexdigest(),
        },
    }

    authored_raw = AUTHORED_REPLAY.read_bytes()
    synthetic = {
        "repetitive20k": exact_json_bytes(20000),
        "unicode": json.dumps({"한글":"가나다라마바사", "emoji":"🙂🚀", "rows":["반복"] * 250}, ensure_ascii=False,
                              separators=(",", ":")).encode("utf-8"),
        "max280000": exact_json_bytes(MAX_DECODED),
    }
    rows = []
    for name, raw in [("authored_supplied_replay_raw", authored_raw), *synthetic.items()]:
        result, perf = timed_encode(lua, obj, raw)
        metrics = result_metrics(result)
        selected = bool(result["selected"])
        if not selected:
            raise AssertionError(f"expected packed selection for {name}: {metrics}")
        candidate = str(result["value"])
        restored_python = existing.decode_extended_candidate(candidate)
        env_table = lua.table_from(json.loads(candidate), recursive=True)
        lua_equal, lua_code = lua.globals().decodeEnvelopeEquals(env_table, raw.decode("utf-8"))
        if restored_python != raw or not bool(lua_equal):
            raise AssertionError("cross-decoder round trip changed bytes: " + name)
        py_stream, py_comparisons = existing.lzss_pack_extended(raw)
        python_candidate = envelope_for_stream(raw, py_stream)
        py_env_table = lua.table_from(json.loads(python_candidate), recursive=True)
        py_lua_equal, code = lua.globals().decodeEnvelopeEquals(py_env_table, raw.decode("utf-8"))
        if not bool(py_lua_equal):
            raise AssertionError("Python extended8191 stream was not Lua-compatible: " + str(code))
        rows.append({"name": name, "rawBytes": len(raw), "rawSha256": hashlib.sha256(raw).hexdigest(),
                     "candidateBytes": len(candidate.encode("utf-8")),
                     "candidateSha256": hashlib.sha256(candidate.encode("utf-8")).hexdigest(),
                     "pythonStrictDecoderExact": True, "luaStrictDecoderExact": True,
                     "pythonEncoderToLuaDecoderExact": True, "pythonEncoderComparisons": py_comparisons,
                     **metrics, **perf})
    report["roundTrips"] = rows

    # Current source-generated initial session, encoded through the existing ActiveRun codec exactly once.
    # This is not the final physical PrepareSession persisted-body witness; prime owns that later boundary.
    actual_source = ACTUAL_INITIAL_SESSION.read_bytes()
    if hashlib.sha256(actual_source).hexdigest() != ACTUAL_INITIAL_SHA256 or len(actual_source) != 68255:
        raise AssertionError("actual initial session witness changed")
    actual_session = json.loads(actual_source)
    active_codec = live_candidate.ActiveRunCodec()
    actual_stored = active_codec.encode(actual_session).encode("utf-8")
    actual_result, actual_encode_perf = timed_encode(lua, obj, actual_stored, repetitions=3)
    actual_metrics = result_metrics(actual_result)
    if not bool(actual_result["selected"]):
        raise AssertionError("actual current ActiveRun stored witness did not select packed candidate: " + repr(actual_metrics))
    actual_candidate = str(actual_result["value"])
    actual_restored = existing.decode_extended_candidate(actual_candidate)
    if actual_restored != actual_stored:
        raise AssertionError("existing strict Python decoder changed actual stored bytes")
    actual_env = lua.table_from(json.loads(actual_candidate), recursive=True)
    actual_equal, actual_lua_code = lua.globals().decodeEnvelopeEquals(actual_env, actual_stored.decode("utf-8"))
    if not bool(actual_equal):
        raise AssertionError("Lua decoder changed actual stored bytes: " + str(actual_lua_code))
    actual_decode_perf = timed_decode(lua, obj, actual_candidate, actual_stored, repetitions=3)
    decoded_logical = active_codec.decode(actual_restored.decode("utf-8"))
    if live_candidate.canonical(decoded_logical) != live_candidate.canonical(actual_session):
        raise AssertionError("restored current stored bytes changed logical ActiveRun value")
    report["actualInitialSessionWitness"] = {
        "status": "ACTUAL_SOURCE_SESSION_ENCODED_THROUGH_CURRENT_ACTIVE_RUN_CODEC_OFFLINE",
        "sourceFile": str(ACTUAL_INITIAL_SESSION.relative_to(ROOT)).replace("\\", "/"),
        "sourceSessionBytes": len(actual_source), "sourceSessionSha256": ACTUAL_INITIAL_SHA256,
        "currentActiveRunStoredBytes": len(actual_stored),
        "currentActiveRunStoredSha256": hashlib.sha256(actual_stored).hexdigest(),
        "candidateBytes": len(actual_candidate.encode("utf-8")),
        "candidateSha256": hashlib.sha256(actual_candidate.encode("utf-8")).hexdigest(),
        "existingStrictPythonDecoderExactStoredBytes": True,
        "pureLuaDecoderExactStoredBytes": True,
        "currentActiveRunDecoderLogicalEqual": True,
        "copyJsonSafePhysicalPrepareApplied": False,
        "exactPhysicalPersistedMainWitness": False,
        "dbCreditOrPerMinuteSavingsClaimed": False,
        **actual_metrics, **actual_encode_perf, **actual_decode_perf,
    }

    # Exact transport Main body supplied by prime from current02. This is the authoritative
    # byte-string witness for this worker's compressor measurement; no re-encoding precedes it.
    transport_raw = ACTUAL_STORED_MAIN.read_bytes()
    if len(transport_raw) != 59008 or hashlib.sha256(transport_raw).hexdigest() != ACTUAL_STORED_MAIN_SHA256:
        raise AssertionError("actual stored Main transport witness changed")
    transport_result, transport_encode_perf = timed_encode(lua, obj, transport_raw, repetitions=3)
    transport_metrics = result_metrics(transport_result)
    if not bool(transport_result["selected"]):
        raise AssertionError("actual stored Main transport did not select packed candidate: " + repr(transport_metrics))
    transport_candidate = str(transport_result["value"])
    transport_restored_python = existing.decode_extended_candidate(transport_candidate)
    if transport_restored_python != transport_raw:
        raise AssertionError("Python strict decoder changed exact transport Main bytes")
    transport_env = lua.table_from(json.loads(transport_candidate), recursive=True)
    transport_equal, transport_lua_code = lua.globals().decodeEnvelopeEquals(
        transport_env, transport_raw.decode("utf-8"))
    if not bool(transport_equal):
        raise AssertionError("Lua strict decoder changed exact transport Main bytes: " + str(transport_lua_code))
    transport_decode_perf = timed_decode(lua, obj, transport_candidate, transport_raw, repetitions=3)
    candidate_bytes = len(transport_candidate.encode("utf-8"))
    report["actualStoredMainTransportWitness"] = {
        "status": "EXACT_CURRENT_TRANSPORT_MAIN_BYTE_STRING",
        "sourceFile": str(ACTUAL_STORED_MAIN.relative_to(ROOT)).replace("\\", "/"),
        "rawBytes": len(transport_raw), "rawSha256": ACTUAL_STORED_MAIN_SHA256,
        "candidateBytes": candidate_bytes,
        "candidateSha256": hashlib.sha256(transport_candidate.encode("utf-8")).hexdigest(),
        "existingStrictPythonDecoderExactStoredBytes": True,
        "pureLuaDecoderExactStoredBytes": True,
        "baselineMain4kUnits": math.ceil(len(transport_raw) / 4000),
        "candidateMain4kUnits": math.ceil(candidate_bytes / 4000),
        "separateOwner4kUnitsObservedByPrime": 1,
        "baselineMainPlusOwner4kUnits": math.ceil(len(transport_raw) / 4000) + 1,
        "candidateMainPlusOwner4kUnits": math.ceil(candidate_bytes / 4000) + 1,
        "perMinuteOrProductionSavingsClaimed": False,
        **transport_metrics, **transport_encode_perf, **transport_decode_perf,
    }

    mid_raw = ACTUAL_STORED_MAIN_48.read_bytes()
    if len(mid_raw) != 210783 or hashlib.sha256(mid_raw).hexdigest() != ACTUAL_STORED_MAIN_48_SHA256:
        raise AssertionError("actual stored Main #48 transport witness changed")
    mid_result, mid_encode_perf = timed_encode(lua, obj, mid_raw, repetitions=3)
    mid_metrics = result_metrics(mid_result)
    mid_selected = bool(mid_result["selected"])
    mid_candidate_bytes = len(mid_raw)
    mid_decode_perf: dict[str, Any] = {"decodeSkipped": True, "decodeSkipReason": str(mid_result["reason"])}
    mid_exact = False
    if mid_selected:
        mid_candidate = str(mid_result["value"])
        mid_candidate_bytes = len(mid_candidate.encode("utf-8"))
        if existing.decode_extended_candidate(mid_candidate) != mid_raw:
            raise AssertionError("Python strict decoder changed exact transport Main #48 bytes")
        mid_env = lua.table_from(json.loads(mid_candidate), recursive=True)
        mid_equal, mid_code = lua.globals().decodeEnvelopeEquals(mid_env, mid_raw.decode("utf-8"))
        if not bool(mid_equal):
            raise AssertionError("Lua strict decoder changed exact transport Main #48 bytes: " + str(mid_code))
        mid_decode_perf = timed_decode(lua, obj, mid_candidate, mid_raw, repetitions=3)
        mid_exact = True
    else:
        if str(mid_result["value"]).encode("utf-8") != mid_raw:
            raise AssertionError("actual Main #48 raw fallback changed bytes")
        mid_exact = True
    report["actualStoredMainTransportMidWitness"] = {
        "status": "EXACT_CURRENT_TRANSPORT_MAIN_BYTE_STRING",
        "sourceFile": str(ACTUAL_STORED_MAIN_48.relative_to(ROOT)).replace("\\", "/"),
        "rawBytes": len(mid_raw), "rawSha256": ACTUAL_STORED_MAIN_48_SHA256,
        "selectedPacked": mid_selected, "selectionReason": str(mid_result["reason"]),
        "selectedOrFallbackExactBytes": mid_exact,
        "representationBytes": mid_candidate_bytes,
        "baselineMain4kUnits": math.ceil(len(mid_raw) / 4000),
        "representationMain4kUnits": math.ceil(mid_candidate_bytes / 4000),
        "separateOwnerBytesObservedByPrime": 1939,
        "separateOwner4kUnitsObservedByPrime": 1,
        "baselineMainPlusOwner4kUnits": math.ceil(len(mid_raw) / 4000) + 1,
        "representationMainPlusOwner4kUnits": math.ceil(mid_candidate_bytes / 4000) + 1,
        "logicalSessionBeforeThisMainBytesObservedByPrime": 230826,
        "existingInlineLogicalGateBytes": 196608,
        "inlineGateAlreadyExceeded": True,
        "perMinuteOrProductionSavingsClaimed": False,
        **mid_metrics, **mid_encode_perf, **mid_decode_perf,
    }

    late_raw = ACTUAL_STORED_MAIN_96.read_bytes()
    if len(late_raw) != 232276 or hashlib.sha256(late_raw).hexdigest() != ACTUAL_STORED_MAIN_96_SHA256:
        raise AssertionError("actual stored Main #96 transport witness changed")
    late_result, late_encode_perf = timed_encode(lua, obj, late_raw, repetitions=3)
    late_metrics = result_metrics(late_result)
    late_selected = bool(late_result["selected"])
    late_representation_bytes = len(late_raw)
    late_decode_perf: dict[str, Any] = {"decodeSkipped": True, "decodeSkipReason": str(late_result["reason"])}
    late_exact = False
    if late_selected:
        late_candidate = str(late_result["value"])
        late_representation_bytes = len(late_candidate.encode("utf-8"))
        if existing.decode_extended_candidate(late_candidate) != late_raw:
            raise AssertionError("Python strict decoder changed exact transport Main #96 bytes")
        late_env = lua.table_from(json.loads(late_candidate), recursive=True)
        late_equal, late_code = lua.globals().decodeEnvelopeEquals(late_env, late_raw.decode("utf-8"))
        if not bool(late_equal):
            raise AssertionError("Lua strict decoder changed exact transport Main #96 bytes: " + str(late_code))
        late_decode_perf = timed_decode(lua, obj, late_candidate, late_raw, repetitions=3)
        late_exact = True
    else:
        if str(late_result["value"]).encode("utf-8") != late_raw:
            raise AssertionError("actual Main #96 raw fallback changed bytes")
        late_exact = True
    report["actualStoredMainTransportLateWitness"] = {
        "status": "EXACT_CURRENT_TRANSPORT_MAIN_BYTE_STRING",
        "sourceFile": str(ACTUAL_STORED_MAIN_96.relative_to(ROOT)).replace("\\", "/"),
        "rawBytes": len(late_raw), "rawSha256": ACTUAL_STORED_MAIN_96_SHA256,
        "selectedPacked": late_selected, "selectionReason": str(late_result["reason"]),
        "selectedOrFallbackExactBytes": late_exact,
        "representationBytes": late_representation_bytes,
        "baselineMain4kUnits": math.ceil(len(late_raw) / 4000),
        "representationMain4kUnits": math.ceil(late_representation_bytes / 4000),
        "separateOwnerBytesObservedByPrime": 1941,
        "separateOwner4kUnitsObservedByPrime": 1,
        "baselineMainPlusOwner4kUnits": math.ceil(len(late_raw) / 4000) + 1,
        "representationMainPlusOwner4kUnits": math.ceil(late_representation_bytes / 4000) + 1,
        "withinEvidenceDecodedCap280000": True,
        "perMinuteOrProductionSavingsClaimed": False,
        **late_metrics, **late_encode_perf, **late_decode_perf,
    }

    # No-savings and decoded-size bounds must return the original representation instead of failing/truncating.
    rng = random.Random(44)
    noisy = json.dumps({"data": base64.b64encode(rng.randbytes(45000)).decode("ascii")},
                       separators=(",", ":")).encode("utf-8")
    noisy_result = lua_encode_utf8(obj, noisy)
    if bool(noisy_result["selected"]) or str(noisy_result["reason"]) not in {"PACKED_NOT_SMALLER", "PACK_BOUND_BASE64_LIMIT"}:
        raise AssertionError("noisy input did not fall back raw")
    if str(noisy_result["value"]).encode("utf-8") != noisy:
        raise AssertionError("no-savings fallback changed raw bytes")
    over = exact_json_bytes(MAX_DECODED + 1)
    over_result = lua_encode_utf8(obj, over)
    if bool(over_result["selected"]) or str(over_result["reason"]) != "RAW_DECODE_LIMIT" or str(over_result["value"]).encode() != over:
        raise AssertionError("oversized raw did not fall back byte-exact")
    report["rawFallbacks"] = {"noSavings": result_metrics(noisy_result),
                              "noSavingsFallbackExact": True,
                              "decodedBoundExceeded": result_metrics(over_result),
                              "decodedBoundFallbackExact": True}

    # Structural fixed-memory witness with binary input. The returned raw fallback value is intentionally not pulled
    # through Lupa's UTF-8 bridge; only its bounded metrics/reason are observed.
    bucket_raw = random.Random(451).randbytes(100000)
    bucket_result = lua_encode_binary(lua, bucket_raw)
    bucket_metrics = result_metrics(bucket_result)
    if int(bucket_metrics.get("bucketCount", 0)) > BUCKETS or int(bucket_metrics.get("peakPositions", 0)) > BUCKETS * POSITIONS_PER_BUCKET:
        raise AssertionError("prefix index exceeded fixed structural bound")
    if int(bucket_metrics.get("peakBucketPositions", 0)) > POSITIONS_PER_BUCKET:
        raise AssertionError("bucket position queue exceeded cap")
    if not bool(bucket_result["hostFallbackExact"]):
        raise AssertionError("random binary no-savings fallback changed bytes")

    compare_raw, compare_segment, compare_blocks = find_comparison_limit_input()
    compare_result = lua.globals().encodeRepeatedBinary(base64.b64encode(compare_segment).decode("ascii"), compare_blocks)
    compare_metrics = result_metrics(compare_result)
    if bool(compare_result["selected"]) or str(compare_result["reason"]) != "PACK_BOUND_COMPARISON_LIMIT":
        raise AssertionError("comparison bound witness did not fail over to raw: " + repr(compare_metrics))
    if int(compare_result["comparisons"]) != MAX_COMPARISONS:
        raise AssertionError("comparison count did not stop exactly at budget")
    if not bool(compare_result["hostFallbackExact"]):
        raise AssertionError("comparison-bound fallback changed bytes")
    report["boundedIndex"] = {"randomBinaryBytes": len(bucket_raw), **bucket_metrics,
                              "comparisonWitnessBytes": len(compare_raw),
                              "comparisonWitness": compare_metrics,
                              "fixedBoundsHeld": True}

    # Low-level arbitrary-byte exactness: Lua encoder -> existing Python extended decoder and Lua decoder.
    binary_raw = bytes(range(256)) * 80
    binary_result = lua_encode_binary(lua, binary_raw)
    if not bool(binary_result["selected"]):
        raise AssertionError("binary exactness witness unexpectedly fell back")
    binary_candidate = str(binary_result["value"])
    binary_env = json.loads(binary_candidate)
    binary_stream = base64.b64decode(binary_env["data"], validate=True)
    restored_existing_low = existing.lzss_unpack_extended(binary_stream, binary_env["rawBytes"], binary_env["checksum"])
    ok_binary_lua, _, restored_binary_lua = lua_decode_to_bytes(lua, binary_candidate)
    if restored_existing_low != binary_raw or not ok_binary_lua or restored_binary_lua != binary_raw:
        raise AssertionError("arbitrary byte-string round trip changed bytes")
    report["arbitraryByteString"] = {"rawBytes": len(binary_raw), "rawSha256": hashlib.sha256(binary_raw).hexdigest(),
                                     "candidateBytes": len(binary_candidate.encode()), "exact": True}

    # Strict decoder negatives.
    good_raw = synthetic["repetitive20k"]
    good_result = lua_encode_utf8(obj, good_raw)
    good_candidate = str(good_result["value"])
    good_env = json.loads(good_candidate)
    strict: dict[str, Any] = {}
    def python_rejects(envelope: dict[str, Any]) -> bool:
        try:
            existing.decode_extended_candidate(json.dumps(envelope, ensure_ascii=True,
                                                          separators=(",", ":"), sort_keys=True))
        except ValueError:
            return True
        return False

    noncanonical = obj.Packed8191Base64Decode(obj, "Zh==")
    strict["nonCanonicalBase64Rejected"] = not bool(noncanonical["ok"]) and str(noncanonical["code"]) == "BASE64_NONCANONICAL"
    noncanonical_env = dict(good_env)
    noncanonical_env["data"] = "AB=="; noncanonical_env["rawBytes"] = 1; noncanonical_env["checksum"] = adler(b"\0")
    strict["nonCanonicalBase64RejectedPython"] = python_rejects(noncanonical_env)
    invalid_char = obj.Packed8191Base64Decode(obj, "!!!!")
    strict["invalidBase64CharRejected"] = not bool(invalid_char["ok"])
    invalid_char_env = dict(good_env); invalid_char_env["data"] = "!!!!"
    strict["invalidBase64CharRejectedPython"] = python_rejects(invalid_char_env)
    corrupted = dict(good_env)
    data = corrupted["data"]
    corrupted["data"] = ("A" if data[0] != "A" else "B") + data[1:]
    strict["corruptionRejectedLua"] = require_rejected(obj, lua, corrupted) in {
        "DISTANCE", "OUTPUT_LIMIT", "CHECKSUM", "TRUNCATED_FLAGS", "TRUNCATED_MATCH", "TRUNCATED_EXTENDED_LENGTH"
    }
    try:
        existing.decode_extended_candidate(json.dumps(corrupted, separators=(",", ":"), sort_keys=True))
        strict["corruptionRejectedPython"] = False
    except ValueError:
        strict["corruptionRejectedPython"] = True
    negative = dict(good_env); negative["rawBytes"] = -1
    strict["negativeLengthRejected"] = require_rejected(obj, lua, negative, "DECODE_LIMIT") == "DECODE_LIMIT"
    strict["negativeLengthRejectedPython"] = python_rejects(negative)
    too_large = dict(good_env); too_large["rawBytes"] = MAX_DECODED + 1
    strict["declaredUpperBoundRejected"] = require_rejected(obj, lua, too_large, "DECODE_LIMIT") == "DECODE_LIMIT"
    strict["declaredUpperBoundRejectedPython"] = python_rejects(too_large)
    oversized_stream = lua.globals().probeOversizedStream()
    strict["directCompressedStreamUpperBoundRejected"] = (
        not bool(oversized_stream["ok"]) and str(oversized_stream["code"]) == "STREAM_LIMIT")
    extra = dict(good_env); extra["extra"] = 1
    strict["extraFieldRejected"] = require_rejected(obj, lua, extra, "ENVELOPE_FIELDS") == "ENVELOPE_FIELDS"
    strict["extraFieldRejectedPython"] = python_rejects(extra)
    boolean_schema = dict(good_env); boolean_schema["schemaVersion"] = True
    strict["booleanSchemaRejected"] = require_rejected(obj, lua, boolean_schema, "SCHEMA") == "SCHEMA"
    strict["booleanSchemaRejectedPython"] = python_rejects(boolean_schema)

    abc = b"abc"
    unused_env = json.loads(envelope_for_stream(abc, bytes((0x80, 97, 98, 99))))
    strict["unusedFlagBitsRejected"] = require_rejected(obj, lua, unused_env, "UNUSED_FLAG_BITS") == "UNUSED_FLAG_BITS"
    strict["unusedFlagBitsRejectedPython"] = python_rejects(unused_env)
    trailing_env = json.loads(envelope_for_stream(abc, b"\x00abcX"))
    strict["trailingCompressedBytesRejected"] = require_rejected(obj, lua, trailing_env, "TRAILING") == "TRAILING"
    strict["trailingCompressedBytesRejectedPython"] = python_rejects(trailing_env)
    strict["canonicalBase64PositiveRoundTrips"] = True
    if not all(strict.values()):
        raise AssertionError("strict decoder negative failed: " + json.dumps(strict, sort_keys=True))
    report["strictDecoder"] = strict

    report["claims"] = {
        "actualSourceInitialSessionMeasured": True,
        "actualCurrentCodecStoredWitnessMeasured": True,
        "exactPhysicalPersistedMainMeasured": True,
        "dbCreditSavingsClaimed": False,
        "gameplayContentRegenerated": False,
        "rawBytesOmittedOrTruncated": False,
        "lateBodyOver280000Policy": "RAW_FALLBACK_UNCHANGED; candidate does not raise the 280000 evidence cap",
        "scope": "Synthetic boundary inputs + existing authored replay + current source-generated external_session_0 offline codec witness + exact current transport Main byte strings at step1/step48. Full lifecycle/per-minute DB cost remains outside this worker result.",
    }
    output = HERE / "packed8191_validation_result_complete.json"
    if output.exists():
        raise FileExistsError(output)
    output.write_text(json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps({"ok": True, "output": output.name, "roundTrips": len(rows),
                      "comparisonFallback": compare_metrics, "strict": strict}, sort_keys=True))


if __name__ == "__main__":
    main()
