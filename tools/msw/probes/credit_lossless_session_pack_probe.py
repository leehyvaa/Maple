"""Measure an unadopted pure-Lua-portable LZSS candidate on actual live-session bytes.

The candidate wraps the exact current ActiveRun v4 stored bytes; it does not omit,
regenerate, reorder, or reinterpret game state.  This is a host-only prototype: no
product writer/reader, native DataStorage call, schema change, or launch claim is made.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import statistics
import sys
import time
import tracemalloc
from collections import defaultdict, deque
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
for relative in ("tools/msw", "tools/msw/probes", "tools/msw/tests/storage",
                 "tools/msw/tests/exploration"):
    sys.path.insert(0, str(ROOT / relative))

import credit_exploration_cycle_probe as cycle_probe
import credit_live_payload_candidate_probe as live_candidate
from mlua_test_harness import create_harness


WINDOW = 4095
MIN_MATCH = 3
MAX_MATCH = 18
MAX_CANDIDATES = 4
EXT_WINDOW = 8191
EXT_MAX_MATCH = 265
MAX_COMPARISONS = 1_000_000
MAX_DECODED = 32768
MAX_BASE64 = 32768
MAX_PACKED_BODY = 32768
MAX_PAYLOAD_LOGICAL = 196608
PACKED_CODEC = "ACTIVE_RUN_PACKED_1"
EXT_PACKED_CODEC = "ACTIVE_RUN_PACKED_8191_CANDIDATE"
ADLER_MOD = 65521
PACKED_FIELDS = {"storageCodec", "schemaVersion", "rawBytes", "checksum", "data"}
PACKED_CODECS = {PACKED_CODEC, EXT_PACKED_CODEC}


def credits(byte_count: int) -> int:
    return max(1, math.ceil(byte_count / 4000))


def adler32(raw: bytes) -> int:
    a, b = 1, 0
    for value in raw:
        a = (a + value) % ADLER_MOD
        b = (b + a) % ADLER_MOD
    return (b << 16) | a


def lzss_pack(raw: bytes) -> bytes:
    """4095-byte window, 3..18 match, eight-token flag groups.

    Match words use 12 distance bits and four (length-3) bits.  The prefix index
    keeps the search bounded to matching three-byte starts and is straightforward
    to port to a Lua table of position queues; it is not a zlib-backed shortcut.
    """
    if len(raw) > MAX_DECODED:
        raise ValueError("input exceeds bounded decoded size")
    stream = bytearray()
    positions: dict[bytes, deque[int]] = defaultdict(deque)

    def register(index: int) -> None:
        if index + MIN_MATCH > len(raw):
            return
        key = raw[index:index + MIN_MATCH]
        queue = positions[key]
        minimum = index - WINDOW
        while queue and queue[0] < minimum:
            queue.popleft()
        queue.append(index)

    index = 0
    while index < len(raw):
        flag_index = len(stream)
        stream.append(0)
        flags = 0
        for bit in range(8):
            if index >= len(raw):
                break
            best_pos, best_len = -1, 0
            if index + MIN_MATCH <= len(raw):
                key = raw[index:index + MIN_MATCH]
                queue = positions.get(key)
                if queue:
                    minimum = index - WINDOW
                    while queue and queue[0] < minimum:
                        queue.popleft()
                    examined = 0
                    for candidate in reversed(queue):
                        examined += 1
                        length = MIN_MATCH
                        limit = min(MAX_MATCH, len(raw) - index)
                        while length < limit and raw[candidate + length] == raw[index + length]:
                            length += 1
                        if length > best_len:
                            best_pos, best_len = candidate, length
                            if length == MAX_MATCH:
                                break
                        if examined >= MAX_CANDIDATES:
                            break
            consumed = 1
            if best_len >= MIN_MATCH:
                distance = index - best_pos
                if not 1 <= distance <= WINDOW:
                    raise AssertionError("encoder produced an out-of-window match")
                word = (distance << 4) | (best_len - MIN_MATCH)
                stream.extend(((word >> 8) & 0xFF, word & 0xFF))
                flags += 1 << bit
                consumed = best_len
            else:
                stream.append(raw[index])
            for consumed_index in range(index, index + consumed):
                register(consumed_index)
            index += consumed
        stream[flag_index] = flags

    return bytes(stream)


def lzss_unpack(stream: bytes, expected: int, checksum: int) -> bytes:
    if expected > MAX_DECODED:
        raise ValueError("declared decoded size exceeds bound")
    output = bytearray()
    cursor = 0
    while len(output) < expected:
        if cursor >= len(stream):
            raise ValueError("truncated flag group")
        flags = stream[cursor]
        cursor += 1
        for bit in range(8):
            if len(output) >= expected:
                break
            is_match = (flags // (1 << bit)) % 2 == 1
            if is_match:
                if cursor + 2 > len(stream):
                    raise ValueError("truncated match")
                word = stream[cursor] * 256 + stream[cursor + 1]
                cursor += 2
                distance, length = word >> 4, (word & 0x0F) + MIN_MATCH
                if distance < 1 or distance > WINDOW or distance > len(output):
                    raise ValueError("invalid match distance")
                if len(output) + length > expected or len(output) + length > MAX_DECODED:
                    raise ValueError("match exceeds decoded bound")
                for _ in range(length):
                    output.append(output[-distance])
            else:
                if cursor >= len(stream):
                    raise ValueError("truncated literal")
                output.append(stream[cursor])
                cursor += 1
            if len(output) >= expected and bit < 7 and flags >> (bit + 1):
                raise ValueError("unused flag bits must be zero")
    if cursor != len(stream):
        raise ValueError("trailing compressed bytes")
    if adler32(output) != checksum:
        raise ValueError("checksum mismatch")
    return bytes(output)


def lzss_pack_extended(raw: bytes) -> tuple[bytes, int]:
    """8191-byte window with 3..9 short matches and 10..265 extended matches."""
    if len(raw) > MAX_DECODED:
        raise ValueError("input exceeds bounded decoded size")
    stream = bytearray()
    positions: dict[bytes, deque[int]] = defaultdict(deque)
    comparisons = 0

    def register(index: int) -> None:
        if index + MIN_MATCH > len(raw):
            return
        key = raw[index:index + MIN_MATCH]
        queue = positions[key]
        minimum = index - EXT_WINDOW
        while queue and queue[0] < minimum:
            queue.popleft()
        queue.append(index)

    index = 0
    while index < len(raw):
        flag_index = len(stream)
        stream.append(0)
        flags = 0
        for bit in range(8):
            if index >= len(raw):
                break
            best_pos, best_len = -1, 0
            if index + MIN_MATCH <= len(raw):
                queue = positions.get(raw[index:index + MIN_MATCH])
                if queue:
                    minimum = index - EXT_WINDOW
                    while queue and queue[0] < minimum:
                        queue.popleft()
                    examined = 0
                    for candidate in reversed(queue):
                        examined += 1
                        length = MIN_MATCH
                        limit = min(EXT_MAX_MATCH, len(raw) - index)
                        while length < limit and comparisons < MAX_COMPARISONS:
                            comparisons += 1
                            if raw[candidate + length] != raw[index + length]:
                                break
                            length += 1
                        if length > best_len:
                            best_pos, best_len = candidate, length
                            if length == EXT_MAX_MATCH:
                                break
                        if examined >= MAX_CANDIDATES or comparisons >= MAX_COMPARISONS:
                            break
            consumed = 1
            if best_len >= MIN_MATCH:
                distance = index - best_pos
                if not 1 <= distance <= EXT_WINDOW:
                    raise AssertionError("extended encoder produced an out-of-window match")
                marker = min(best_len - MIN_MATCH, 7)
                word = distance * 8 + marker
                stream.extend(((word >> 8) & 0xFF, word & 0xFF))
                if best_len >= 10:
                    stream.append(best_len - 10)
                flags += 1 << bit
                consumed = best_len
            else:
                stream.append(raw[index])
            for consumed_index in range(index, index + consumed):
                register(consumed_index)
            index += consumed
        stream[flag_index] = flags
    if comparisons > MAX_COMPARISONS:
        raise AssertionError("extended encoder exceeded comparison budget")
    return bytes(stream), comparisons


def lzss_unpack_extended(stream: bytes, expected: int, checksum: int) -> bytes:
    if expected > MAX_DECODED:
        raise ValueError("declared decoded size exceeds bound")
    output = bytearray()
    cursor = 0
    while len(output) < expected:
        if cursor >= len(stream):
            raise ValueError("truncated flag group")
        flags = stream[cursor]
        cursor += 1
        for bit in range(8):
            if len(output) >= expected:
                break
            is_match = (flags // (1 << bit)) % 2 == 1
            if is_match:
                if cursor + 2 > len(stream):
                    raise ValueError("truncated match")
                word = stream[cursor] * 256 + stream[cursor + 1]
                cursor += 2
                distance, marker = word // 8, word % 8
                if marker == 7:
                    if cursor >= len(stream):
                        raise ValueError("truncated extended length")
                    length = 10 + stream[cursor]
                    cursor += 1
                else:
                    length = marker + MIN_MATCH
                if distance < 1 or distance > EXT_WINDOW or distance > len(output):
                    raise ValueError("invalid match distance")
                if len(output) + length > expected or len(output) + length > MAX_DECODED:
                    raise ValueError("match exceeds decoded bound")
                for _ in range(length):
                    output.append(output[-distance])
            else:
                if cursor >= len(stream):
                    raise ValueError("truncated literal")
                output.append(stream[cursor])
                cursor += 1
            if len(output) >= expected and bit < 7 and flags >> (bit + 1):
                raise ValueError("unused flag bits must be zero")
    if cursor != len(stream):
        raise ValueError("trailing compressed bytes")
    if adler32(output) != checksum:
        raise ValueError("checksum mismatch")
    return bytes(output)


def encode_packed_candidate(raw: bytes) -> str:
    stream = lzss_pack(raw)
    data = base64.b64encode(stream).decode("ascii")
    if len(data) > MAX_BASE64:
        raise ValueError("base64 payload exceeds bound")
    value = json.dumps({"storageCodec": PACKED_CODEC, "schemaVersion": 1,
                        "rawBytes": len(raw), "checksum": adler32(raw), "data": data},
                       ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    if len(value.encode("utf-8")) > MAX_PACKED_BODY:
        raise ValueError("packed body exceeds inline bound")
    return value


def encode_extended_candidate(raw: bytes) -> tuple[str, int]:
    stream, comparisons = lzss_pack_extended(raw)
    data = base64.b64encode(stream).decode("ascii")
    if len(data) > MAX_BASE64:
        raise ValueError("base64 payload exceeds bound")
    value = json.dumps({"storageCodec": EXT_PACKED_CODEC, "schemaVersion": 1,
                        "rawBytes": len(raw), "checksum": adler32(raw), "data": data},
                       ensure_ascii=True, separators=(",", ":"), sort_keys=True)
    if len(value.encode("utf-8")) > MAX_PACKED_BODY:
        raise ValueError("packed body exceeds inline bound")
    return value, comparisons


def parse_packed_envelope(value: str, expected_codec: str) -> dict[str, Any]:
    if not isinstance(value, str):
        raise ValueError("packed envelope must be a string")
    try:
        raw_envelope = value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("packed envelope is not valid UTF-8") from exc
    if len(raw_envelope) > MAX_PACKED_BODY:
        raise ValueError("packed envelope exceeds pre-parse bound")
    try:
        envelope = json.loads(value)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid packed envelope") from exc
    if not isinstance(envelope, dict) or set(envelope) != PACKED_FIELDS:
        raise ValueError("packed envelope fields mismatch")
    if envelope.get("storageCodec") != expected_codec:
        raise ValueError("packed envelope identity mismatch")
    schema_version = envelope.get("schemaVersion")
    if isinstance(schema_version, bool) or not isinstance(schema_version, int) or schema_version != 1:
        raise ValueError("packed envelope schema mismatch")
    expected, checksum, data = envelope.get("rawBytes"), envelope.get("checksum"), envelope.get("data")
    if isinstance(expected, bool) or not isinstance(expected, int) or expected < 1 or expected > MAX_DECODED:
        raise ValueError("raw byte count outside bound")
    if isinstance(checksum, bool) or not isinstance(checksum, int) or checksum < 0 or checksum > 0xFFFFFFFF:
        raise ValueError("checksum outside bound")
    if not isinstance(data, str) or len(data) == 0 or len(data) > MAX_BASE64:
        raise ValueError("base64 payload outside bound")
    return envelope


def decode_packed_candidate(value: str) -> bytes:
    envelope = parse_packed_envelope(value, PACKED_CODEC)
    expected, checksum, data = envelope["rawBytes"], envelope["checksum"], envelope["data"]
    try:
        stream = base64.b64decode(data, validate=True)
    except Exception as exc:
        raise ValueError("invalid base64") from exc
    if base64.b64encode(stream).decode("ascii") != data:
        raise ValueError("non-canonical base64 padding")
    raw = lzss_unpack(stream, expected, checksum)
    try:
        inner = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("restored current codec value is not JSON") from exc
    if isinstance(inner, dict) and inner.get("storageCodec") in PACKED_CODECS:
        raise ValueError("nested packed payload rejected")
    return raw


def decode_extended_candidate(value: str) -> bytes:
    envelope = parse_packed_envelope(value, EXT_PACKED_CODEC)
    expected, checksum, data = envelope["rawBytes"], envelope["checksum"], envelope["data"]
    try:
        stream = base64.b64decode(data, validate=True)
    except Exception as exc:
        raise ValueError("invalid base64") from exc
    if base64.b64encode(stream).decode("ascii") != data:
        raise ValueError("non-canonical base64 padding")
    raw = lzss_unpack_extended(stream, expected, checksum)
    try:
        inner = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("restored current codec value is not JSON") from exc
    if isinstance(inner, dict) and inner.get("storageCodec") in PACKED_CODECS:
        raise ValueError("nested packed payload rejected")
    return raw


def select_representation(raw: bytes) -> dict[str, Any]:
    original = raw.decode("utf-8")
    if len(raw) < 4000:
        return {"body": original, "packed": False, "reason": "RAW_BELOW_4000_CPU_FLOOR"}
    packed = encode_packed_candidate(raw)
    if len(packed.encode("utf-8")) >= len(raw):
        return {"body": original, "packed": False, "reason": "PACKED_NOT_SMALLER"}
    return {"body": packed, "packed": True, "reason": "PACKED_SMALLER"}


def select_extended_representation(raw: bytes) -> dict[str, Any]:
    original = raw.decode("utf-8")
    if len(raw) < 4000:
        return {"body": original, "packed": False, "reason": "RAW_BELOW_4000_CPU_FLOOR",
                "comparisons": 0}
    packed, comparisons = encode_extended_candidate(raw)
    if len(packed.encode("utf-8")) >= len(raw):
        return {"body": original, "packed": False, "reason": "PACKED_NOT_SMALLER",
                "comparisons": comparisons}
    return {"body": packed, "packed": True, "reason": "PACKED_SMALLER",
            "comparisons": comparisons}


def decode_representation(value: str) -> bytes:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return value.encode("utf-8")
    if isinstance(parsed, dict) and parsed.get("storageCodec") == PACKED_CODEC:
        return decode_packed_candidate(value)
    return value.encode("utf-8")


def owner_projection(case, body: str) -> str:
    lua = case.lua
    lua.globals().losslessPackedBody = body
    lua.execute("""
        local data=_HttpService:JSONDecode(pending.PayloadJson)
        data.jobs['AUTO:S01'].liveCheckpoint.body=losslessPackedBody
        losslessPackedOwner=_HttpService:JSONEncode(data)
    """)
    return str(lua.globals().losslessPackedOwner)


def current_inline_sample(case, action: str, phase: str, argument: str = "") -> tuple[str, str]:
    lua = case.lua
    lua.globals().cyclePhase = phase
    lua.globals().cycleCall("AUTO_STEP", argument, action)
    owner = str(lua.globals().pending.PayloadJson)
    parsed = json.loads(owner)
    reference = parsed["jobs"]["AUTO:S01"]["liveCheckpoint"]
    if reference.get("kind") != "LIVE_INLINE_V1" or not isinstance(reference.get("body"), str):
        raise AssertionError("actual command did not produce the current inline main")
    return reference["body"], owner


def sample_inputs() -> list[dict[str, Any]]:
    initial, _frozen, _support_case = live_candidate.produce_frozen_pair()
    codec = live_candidate.ActiveRunCodec()

    frozen_case, _frozen_move, frozen_owner, frozen_body = live_candidate.first_action_context(codec, initial)

    small_case = cycle_probe.prepare_cycle([], inline=True)
    small_body, small_owner = current_inline_sample(small_case, "lossless-small", "MOVE")

    large_replays = cycle_probe.produce_replays(20000, 1)
    large_case = cycle_probe.prepare_cycle(large_replays, initial_session=initial, inline=True)
    large_body, large_owner = current_inline_sample(large_case, "lossless-large-battle", "BATTLE")

    return [
        {"name": "small-live-response-first-move", "case": small_case,
         "body": small_body, "owner": small_owner,
         "inputPort": "credit_exploration_cycle_probe.prepare_cycle([], inline=True) -> actual AUTO_STEP MOVE"},
        {"name": "frozen-five-node-first-move", "case": frozen_case,
         "body": frozen_body, "owner": frozen_owner,
         "inputPort": "credit_live_payload_candidate_probe.produce_frozen_pair/first_action_context -> actual CreateFrozenSession + inline AUTO_STEP MOVE"},
        {"name": "frozen-five-node-large-battle-prepared-main", "case": large_case,
         "body": large_body, "owner": large_owner,
         "inputPort": "credit_exploration_cycle_probe.produce_replays(20000,1) + authored frozen initial_session -> actual AUTO_STEP BATTLE/PrepareSession"},
    ]


def timed_codec(raw: bytes, repetitions: int = 25) -> dict[str, Any]:
    encode_ms, decode_ms = [], []
    candidate = None
    for _ in range(repetitions):
        started = time.perf_counter()
        candidate = encode_packed_candidate(raw)
        encode_ms.append((time.perf_counter() - started) * 1000)
        started = time.perf_counter()
        decoded = decode_packed_candidate(candidate)
        decode_ms.append((time.perf_counter() - started) * 1000)
        if decoded != raw:
            raise AssertionError("lossless candidate changed exact current stored bytes")
    tracemalloc.start()
    measured = encode_packed_candidate(raw)
    encoded_current, encoded_peak = tracemalloc.get_traced_memory()
    tracemalloc.reset_peak()
    measured_raw = decode_packed_candidate(measured)
    decoded_current, decoded_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    if measured_raw != raw:
        raise AssertionError("memory measurement round trip changed bytes")
    return {
        "repetitions": repetitions,
        "encodeMedianMs": statistics.median(encode_ms),
        "encodeMaxMs": max(encode_ms),
        "decodeMedianMs": statistics.median(decode_ms),
        "decodeMaxMs": max(decode_ms),
        "pythonEncodePeakTrackedBytes": encoded_peak,
        "pythonDecodePeakTrackedBytes": decoded_peak,
        "pythonTrackedBytesAfterEncode": encoded_current,
        "pythonTrackedBytesAfterDecode": decoded_current,
        "timingScope": "Python prototype CPU on host; algorithm/format is pure-Lua-portable but these timings are not mLua/native production timings.",
        "memoryScope": "Python tracemalloc peak is implementation evidence only; mLua allocation/GC must be measured independently before adoption.",
    }


def timed_extended_codec(raw: bytes, repetitions: int = 25) -> dict[str, Any]:
    encode_ms, decode_ms = [], []
    comparisons = []
    candidate = None
    for _ in range(repetitions):
        started = time.perf_counter()
        candidate, compared = encode_extended_candidate(raw)
        encode_ms.append((time.perf_counter() - started) * 1000)
        comparisons.append(compared)
        started = time.perf_counter()
        decoded = decode_extended_candidate(candidate)
        decode_ms.append((time.perf_counter() - started) * 1000)
        if decoded != raw:
            raise AssertionError("extended lossless candidate changed exact current stored bytes")
    tracemalloc.start()
    measured, measured_comparisons = encode_extended_candidate(raw)
    encoded_current, encoded_peak = tracemalloc.get_traced_memory()
    tracemalloc.reset_peak()
    measured_raw = decode_extended_candidate(measured)
    decoded_current, decoded_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    if measured_raw != raw:
        raise AssertionError("extended memory measurement round trip changed bytes")
    if measured_comparisons > MAX_COMPARISONS or max(comparisons) > MAX_COMPARISONS:
        raise AssertionError("extended comparison cap exceeded")
    return {
        "repetitions": repetitions,
        "encodeMedianMs": statistics.median(encode_ms),
        "encodeMaxMs": max(encode_ms),
        "decodeMedianMs": statistics.median(decode_ms),
        "decodeMaxMs": max(decode_ms),
        "comparisonCountPerEncode": measured_comparisons,
        "comparisonCapPerEncode": MAX_COMPARISONS,
        "pythonEncodePeakTrackedBytes": encoded_peak,
        "pythonDecodePeakTrackedBytes": decoded_peak,
        "pythonTrackedBytesAfterEncode": encoded_current,
        "pythonTrackedBytesAfterDecode": decoded_current,
        "timingScope": "Python prototype CPU on host; algorithm/format is pure-Lua-portable but these timings are not mLua/native production timings.",
        "memoryScope": "Python tracemalloc peak is implementation evidence only; mLua allocation/GC must be measured independently before adoption.",
    }


def envelope_with_stream(codec_tag: str, raw: bytes, stream: bytes) -> str:
    return json.dumps({"storageCodec": codec_tag, "schemaVersion": 1,
                       "rawBytes": len(raw), "checksum": adler32(raw),
                       "data": base64.b64encode(stream).decode("ascii")},
                      ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def corruption_checks(candidate: str, raw: bytes, *, decoder=decode_packed_candidate,
                      codec_tag: str = PACKED_CODEC, nested_encoder=None) -> dict[str, bool]:
    checks = {}

    def rejected(name: str, value: str) -> None:
        try:
            decoder(value)
        except ValueError:
            checks[name] = True
        else:
            checks[name] = False

    envelope = json.loads(candidate)
    rejected("truncatedEnvelopeRejected", candidate[:-4])
    invalid = dict(envelope); invalid["data"] = invalid["data"][:-1] + "!"
    rejected("invalidBase64Rejected", json.dumps(invalid, separators=(",", ":"), sort_keys=True))
    oversized_data = dict(envelope); oversized_data["data"] = "A" * (MAX_BASE64 + 4)
    rejected("oversizedBase64Rejected", json.dumps(oversized_data, separators=(",", ":"), sort_keys=True))
    oversized_raw = dict(envelope); oversized_raw["rawBytes"] = MAX_DECODED + 1
    rejected("oversizedDeclarationRejected", json.dumps(oversized_raw, separators=(",", ":"), sort_keys=True))
    rejected("oversizedEnvelopeRejectedBeforeJsonParse", " " * (MAX_PACKED_BODY + 1))
    extra = dict(envelope); extra["extra"] = True
    rejected("extraEnvelopeFieldRejected", json.dumps(extra, separators=(",", ":"), sort_keys=True))
    schema_bool = dict(envelope); schema_bool["schemaVersion"] = True
    rejected("schemaVersionBooleanRejected", json.dumps(schema_bool, separators=(",", ":"), sort_keys=True))
    noncanonical = dict(envelope); noncanonical["data"] = "AB=="; noncanonical["rawBytes"] = 1
    noncanonical["checksum"] = adler32(b"\0")
    rejected("nonCanonicalBase64PadBitsRejected", json.dumps(noncanonical, separators=(",", ":"), sort_keys=True))
    payload = bytearray(base64.b64decode(envelope["data"], validate=True))
    if payload:
        payload[-1] ^= 1
        mutated = dict(envelope); mutated["data"] = base64.b64encode(payload).decode("ascii")
        rejected("mutatedPayloadRejected", json.dumps(mutated, separators=(",", ":"), sort_keys=True))
    else:
        checks["mutatedPayloadRejected"] = False
    unused = envelope_with_stream(codec_tag, b"abc", bytes((0x80, 97, 98, 99)))
    rejected("unusedLastFlagBitsRejected", unused)
    if nested_encoder is None:
        nested = encode_packed_candidate(candidate.encode("utf-8"))
    else:
        nested = nested_encoder(candidate.encode("utf-8"))
        if isinstance(nested, tuple):
            nested = nested[0]
    rejected("nestedPackedRejected", nested)
    return checks


def lua_decoder_probe(candidate: str, expected: bytes, repetitions: int = 50,
                      *, extended: bool = False) -> dict[str, Any]:
    """Decode the candidate with arithmetic/string-only Lua, without product helpers."""
    envelope = json.loads(candidate)
    data = envelope["data"]
    expected_size = envelope["rawBytes"]
    checksum = envelope["checksum"]
    harness = create_harness()
    lua = harness.lua
    lua.execute(f"""
        local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
        local b64={{}}
        for index=1,#alphabet do b64[string.byte(alphabet,index)]=index-1 end
        local function fail(code) return {{ok=false,code=code}} end
        local function decode64(text)
            if #text==0 or #text%4~=0 then return nil,'BASE64_LENGTH' end
            local out={{}}
            for index=1,#text,4 do
                local c1,c2,c3,c4=string.byte(text,index,index+3)
                if c1==61 or c2==61 then return nil,'BASE64_PADDING' end
                local v1,v2=b64[c1],b64[c2]
                local v3=c3==61 and 0 or b64[c3]
                local v4=c4==61 and 0 or b64[c4]
                if v1==nil or v2==nil or v3==nil or v4==nil then return nil,'BASE64_CHAR' end
                local last=index+3==#text
                if (c3==61 or c4==61) and not last then return nil,'BASE64_PADDING' end
                if c3==61 and (c4~=61 or v2%16~=0) then return nil,'BASE64_PADDING' end
                if c4==61 and c3~=61 and v3%4~=0 then return nil,'BASE64_PADDING' end
                out[#out+1]=string.char(v1*4+math.floor(v2/16))
                if c3~=61 then
                    out[#out+1]=string.char((v2%16)*16+math.floor(v3/4))
                    if c4~=61 then out[#out+1]=string.char((v3%4)*64+v4) end
                end
            end
            return table.concat(out),nil
        end
        function probePureLuaDecode(data,expectedSize,checksum,sampleHeap,extended)
            local base,peak=0,0
            if sampleHeap then
                collectgarbage('collect')
                base=collectgarbage('count');peak=base
            end
            if type(data)~='string' or #data==0 or #data>{MAX_BASE64} then return fail('BASE64_LIMIT') end
            if type(expectedSize)~='number' or expectedSize%1~=0 or expectedSize<1 or expectedSize>{MAX_DECODED} then return fail('DECODE_LIMIT') end
            if type(checksum)~='number' or checksum%1~=0 or checksum<0 or checksum>4294967295 then return fail('CHECKSUM_RANGE') end
            local stream,code=decode64(data)
            if stream==nil then return fail(code) end
            if sampleHeap then peak=math.max(peak,collectgarbage('count')) end
            local output={{}}
            local cursor=1
            while #output<expectedSize do
                if cursor>#stream then return fail('TRUNCATED_FLAGS') end
                local flags=string.byte(stream,cursor);cursor=cursor+1
                for bit=0,7 do
                    if #output>=expectedSize then break end
                    local matched=math.floor(flags/(2^bit))%2==1
                    if matched then
                        if cursor+1>#stream then return fail('TRUNCATED_MATCH') end
                        local hi,lo=string.byte(stream,cursor,cursor+1);cursor=cursor+2
                        local word=hi*256+lo
                        local distance,length=0,0
                        if extended then
                            distance=math.floor(word/8)
                            local marker=word%8
                            if marker==7 then
                                if cursor>#stream then return fail('TRUNCATED_EXTENDED_LENGTH') end
                                length=10+string.byte(stream,cursor);cursor=cursor+1
                            else
                                length=marker+{MIN_MATCH}
                            end
                        else
                            distance=math.floor(word/16)
                            length=(word%16)+{MIN_MATCH}
                        end
                        local maxWindow=extended and {EXT_WINDOW} or {WINDOW}
                        if distance<1 or distance>maxWindow or distance>#output then return fail('DISTANCE') end
                        if #output+length>expectedSize or #output+length>{MAX_DECODED} then return fail('OUTPUT_LIMIT') end
                        for count=1,length do output[#output+1]=output[#output-distance+1] end
                    else
                        if cursor>#stream then return fail('TRUNCATED_LITERAL') end
                        output[#output+1]=string.byte(stream,cursor);cursor=cursor+1
                    end
                    if #output>=expectedSize and bit<7 and math.floor(flags/(2^(bit+1)))~=0 then
                        return fail('UNUSED_FLAG_BITS')
                    end
                end
                if sampleHeap then peak=math.max(peak,collectgarbage('count')) end
            end
            if cursor~=#stream+1 then return fail('TRAILING') end
            local a,b=1,0
            for index=1,#output do
                a=(a+output[index])%{ADLER_MOD};b=(b+a)%{ADLER_MOD}
            end
            if b*65536+a~=checksum then return fail('CHECKSUM') end
            local chunks={{}}
            for first=1,#output,512 do
                local bytes={{}}
                local last=math.min(first+511,#output)
                for index=first,last do bytes[#bytes+1]=string.char(output[index]) end
                chunks[#chunks+1]=table.concat(bytes)
            end
            if sampleHeap then peak=math.max(peak,collectgarbage('count')) end
            return {{ok=true,value=table.concat(chunks),peakDeltaKiB=sampleHeap and (peak-base) or 0}}
        end
        function probeLuaSchemaStrict()
            local decoded=_HttpService:JSONDecode('{{"schemaVersion":true}}')
            return type(decoded.schemaVersion)~='number' and decoded.schemaVersion~=1
        end
    """)
    observed = lua.globals().probePureLuaDecode(data, expected_size, checksum, True, extended)
    if not observed["ok"] or str(observed["value"]).encode("utf-8") != expected:
        raise AssertionError("pure Lua decoder did not restore exact stored bytes")
    timings = []
    for _ in range(repetitions):
        started = time.perf_counter()
        result = lua.globals().probePureLuaDecode(data, expected_size, checksum, False, extended)
        timings.append((time.perf_counter() - started) * 1000)
        if not result["ok"] or str(result["value"]).encode("utf-8") != expected:
            raise AssertionError("pure Lua decoder timing run changed bytes")
    oversized = lua.globals().probePureLuaDecode("A" * (MAX_BASE64 + 4), expected_size, checksum, False, extended)
    unused_data = base64.b64encode(bytes((0x80, 97, 98, 99))).decode("ascii")
    unused = lua.globals().probePureLuaDecode(unused_data, 3, adler32(b"abc"), False, extended)
    return {
        "hostLua54ExactByteRoundTrip": True,
        "hostLua54DecodeMedianMs": statistics.median(timings),
        "hostLua54DecodeMaxMs": max(timings),
        "hostLua54SampledHeapDeltaKiB": float(observed["peakDeltaKiB"]),
        "hostLua54OversizedBase64RejectedBeforeDecode": not bool(oversized["ok"]),
        "hostLua54UnusedLastFlagBitsRejected": not bool(unused["ok"]),
        "hostLua54SchemaVersionBooleanRejected": bool(lua.globals().probeLuaSchemaStrict()),
        "formatDecoder": "window8191-shortlong265" if extended else "window4095-len18",
        "repetitions": repetitions,
        "scope": "Arithmetic/string-only host Lua 5.4 prototype. MSW mLua runtime CPU/GC still requires independent product-side measurement before adoption.",
    }


def source_contracts() -> dict[str, dict[str, Any]]:
    names = [
        "tools/msw/probes/credit_exploration_cycle_probe.py",
        "tools/msw/probes/credit_live_payload_candidate_probe.py",
        "RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua",
        "RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCodecLogic.mlua",
        "RootDesk/MyDesk/Shared/Persistence/PersistenceTextKeyCodecLogic.mlua",
        "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv",
        "RootDesk/MyDesk/Data/Catalogs/PersistenceCodecAliasData.csv",
        "tools/msw/tests/exploration/frozen_session_schema_regression.py",
    ]
    return {name: {"sha256": hashlib.sha256((ROOT / name).read_bytes()).hexdigest()}
            for name in names}


def build_report() -> dict[str, Any]:
    before = source_contracts()
    codec = live_candidate.ActiveRunCodec()
    rows = []
    extended_rows = []
    for sample in sample_inputs():
        body_raw = sample["body"].encode("utf-8")
        if len(body_raw) > MAX_DECODED:
            raise AssertionError("actual sample exceeds candidate decode bound")
        selected = select_representation(body_raw)
        candidate = selected["body"]
        restored = decode_representation(candidate)
        if restored != body_raw:
            raise AssertionError("candidate is not exact-byte lossless")
        projected_owner = (owner_projection(sample["case"], candidate)
                           if selected["packed"] else sample["owner"])
        empty_body_owner = owner_projection(sample["case"], "")
        current_owner_bytes = len(sample["owner"].encode("utf-8"))
        empty_body_owner_bytes = len(empty_body_owner.encode("utf-8"))
        representation_body_bytes = len(candidate.encode("utf-8"))
        packed_owner_bytes = len(projected_owner.encode("utf-8"))
        logical_value = codec.decode(sample["body"])
        logical_bytes = live_candidate.byte_len(logical_value)
        if logical_bytes > MAX_PAYLOAD_LOGICAL:
            raise AssertionError("actual sample exceeds current inline logical bound")
        stream = lzss_pack(body_raw) if selected["packed"] else b""
        envelope = json.loads(candidate) if selected["packed"] else None
        checks = corruption_checks(candidate, body_raw) if selected["packed"] else {}
        if checks and not all(checks.values()):
            raise AssertionError("candidate corruption guard did not fail closed")
        lua_decoder = (lua_decoder_probe(candidate, body_raw) if selected["packed"]
                       else {"skipped": True, "reason": selected["reason"]})
        cpu = (timed_codec(body_raw) if selected["packed"]
               else {"skipped": True, "reason": selected["reason"]})
        rows.append({
            "name": sample["name"],
            "inputPort": sample["inputPort"],
            "selectedRepresentation": PACKED_CODEC if selected["packed"] else "CURRENT_RAW_V4",
            "selectionReason": selected["reason"],
            "currentBodyBytes": len(body_raw),
            "currentLogicalBytes": logical_bytes,
            "currentBody4kCredits": credits(len(body_raw)),
            "currentWholePendingJobsBytes": current_owner_bytes,
            "currentWholePendingJobs4kCredits": credits(current_owner_bytes),
            "lzssBinaryBytes": len(stream) if selected["packed"] else None,
            "base64DataBytes": len(envelope["data"]) if envelope is not None else None,
            "representationBodyBytes": representation_body_bytes,
            "projectedWholePendingJobsBytes": packed_owner_bytes,
            "projectedWholePendingJobs4kCredits": credits(packed_owner_bytes),
            "savedWholePendingJobsBytes": current_owner_bytes - packed_owner_bytes,
            "savedWholePendingJobs4kCredits": credits(current_owner_bytes) - credits(packed_owner_bytes),
            "compressionRatioAfterEnvelopeAndBase64": representation_body_bytes / len(body_raw),
            "exactStoredBytesSha256": hashlib.sha256(body_raw).hexdigest(),
            "decodedStoredBytesSha256": hashlib.sha256(restored).hexdigest(),
            "exactByteRoundTrip": restored == body_raw,
            "currentBodyJsonEscapeOverheadBytes": current_owner_bytes - empty_body_owner_bytes - len(body_raw),
            "selectedBodyJsonEscapeOverheadBytes": packed_owner_bytes - empty_body_owner_bytes - representation_body_bytes,
            "decodeBoundBytes": MAX_DECODED,
            "base64BoundBytes": MAX_BASE64,
            "packedBodyBoundBytes": MAX_PACKED_BODY,
            "payloadLogicalBoundBytes": MAX_PAYLOAD_LOGICAL,
            "corruptionChecks": checks,
            "cpuPrototype": cpu,
            "pureLuaDecoderPrototype": lua_decoder,
        })

        extended_selected = select_extended_representation(body_raw)
        extended_candidate = extended_selected["body"]
        extended_restored = (decode_extended_candidate(extended_candidate)
                             if extended_selected["packed"] else body_raw)
        if extended_restored != body_raw:
            raise AssertionError("extended candidate is not exact-byte lossless")
        extended_owner = (owner_projection(sample["case"], extended_candidate)
                          if extended_selected["packed"] else sample["owner"])
        extended_body_bytes = len(extended_candidate.encode("utf-8"))
        extended_owner_bytes = len(extended_owner.encode("utf-8"))
        extended_envelope = json.loads(extended_candidate) if extended_selected["packed"] else None
        extended_checks = (corruption_checks(
            extended_candidate, body_raw, decoder=decode_extended_candidate,
            codec_tag=EXT_PACKED_CODEC, nested_encoder=encode_extended_candidate)
            if extended_selected["packed"] else {})
        if extended_checks and not all(extended_checks.values()):
            raise AssertionError("extended corruption guard did not fail closed")
        extended_lua = (lua_decoder_probe(extended_candidate, body_raw, extended=True)
                        if extended_selected["packed"]
                        else {"skipped": True, "reason": extended_selected["reason"]})
        extended_cpu = (timed_extended_codec(body_raw) if extended_selected["packed"]
                        else {"skipped": True, "reason": extended_selected["reason"],
                              "comparisonCountPerEncode": 0,
                              "comparisonCapPerEncode": MAX_COMPARISONS})
        extended_rows.append({
            "name": sample["name"],
            "inputPort": sample["inputPort"],
            "selectedRepresentation": EXT_PACKED_CODEC if extended_selected["packed"] else "CURRENT_RAW_V4",
            "selectionReason": extended_selected["reason"],
            "currentBodyBytes": len(body_raw),
            "currentLogicalBytes": logical_bytes,
            "currentWholePendingJobsBytes": current_owner_bytes,
            "currentWholePendingJobs4kCredits": credits(current_owner_bytes),
            "lzssBinaryBytes": (len(base64.b64decode(extended_envelope["data"], validate=True))
                                if extended_envelope is not None else None),
            "base64DataBytes": len(extended_envelope["data"]) if extended_envelope is not None else None,
            "representationBodyBytes": extended_body_bytes,
            "projectedWholePendingJobsBytes": extended_owner_bytes,
            "projectedWholePendingJobs4kCredits": credits(extended_owner_bytes),
            "savedWholePendingJobsBytes": current_owner_bytes - extended_owner_bytes,
            "savedWholePendingJobs4kCredits": credits(current_owner_bytes) - credits(extended_owner_bytes),
            "compressionRatioAfterEnvelopeAndBase64": extended_body_bytes / len(body_raw),
            "exactStoredBytesSha256": hashlib.sha256(body_raw).hexdigest(),
            "decodedStoredBytesSha256": hashlib.sha256(extended_restored).hexdigest(),
            "exactByteRoundTrip": extended_restored == body_raw,
            "currentBodyJsonEscapeOverheadBytes": current_owner_bytes - empty_body_owner_bytes - len(body_raw),
            "selectedBodyJsonEscapeOverheadBytes": extended_owner_bytes - empty_body_owner_bytes - extended_body_bytes,
            "comparisonCountPerEncode": extended_selected["comparisons"],
            "comparisonCapPerEncode": MAX_COMPARISONS,
            "decodeBoundBytes": MAX_DECODED,
            "base64BoundBytes": MAX_BASE64,
            "packedBodyBoundBytes": MAX_PACKED_BODY,
            "payloadLogicalBoundBytes": MAX_PAYLOAD_LOGICAL,
            "corruptionChecks": extended_checks,
            "cpuPrototype": extended_cpu,
            "pureLuaDecoderPrototype": extended_lua,
        })
    after = source_contracts()
    changed = sorted(name for name in before if before[name] != after[name])
    comparisons = []
    extended_by_name = {row["name"]: row for row in extended_rows}
    for row in rows:
        other = extended_by_name[row["name"]]
        comparisons.append({
            "name": row["name"],
            "currentWholePendingJobsBytes": row["currentWholePendingJobsBytes"],
            "currentWholePendingJobs4kCredits": row["currentWholePendingJobs4kCredits"],
            "window4095Len18WholeBytes": row["projectedWholePendingJobsBytes"],
            "window4095Len18Credits": row["projectedWholePendingJobs4kCredits"],
            "window8191ShortLong265WholeBytes": other["projectedWholePendingJobsBytes"],
            "window8191ShortLong265Credits": other["projectedWholePendingJobs4kCredits"],
            "extendedBytesDeltaVs4095": other["projectedWholePendingJobsBytes"] - row["projectedWholePendingJobsBytes"],
            "extendedCreditsDeltaVs4095": other["projectedWholePendingJobs4kCredits"] - row["projectedWholePendingJobs4kCredits"],
        })
    multi_credit_comparisons = [row for row in comparisons if row["currentWholePendingJobs4kCredits"] > 1]
    extended_preferred = (multi_credit_comparisons
                          and all(row["extendedBytesDeltaVs4095"] <= 0 for row in multi_credit_comparisons)
                          and any(row["extendedBytesDeltaVs4095"] < 0 for row in multi_credit_comparisons))
    measured_savings = {row["name"]: -row["extendedBytesDeltaVs4095"] for row in multi_credit_comparisons}
    return {
        "schemaVersion": 1,
        "probe": "credit_lossless_session_pack_probe",
        "candidateOnly": True,
        "candidateStatus": "UNADOPTED_MEASUREMENT_ONLY",
        "productChanged": False,
        "nativeDataStorageExecuted": False,
        "normalGameDataOmitted": False,
        "additionalPayloadKeys": 0,
        "format": {
            "candidateId": "window4095-len18",
            "prototypeStorageCodecTag": PACKED_CODEC,
            "storageCodecSelectionFinal": False,
            "storageCodec": PACKED_CODEC,
            "outerFields": sorted(PACKED_FIELDS),
            "windowBytes": WINDOW,
            "matchBytes": [MIN_MATCH, MAX_MATCH],
            "maxEncoderCandidatesPerPosition": MAX_CANDIDATES,
            "tokensPerFlagByte": 8,
            "matchTokenBytes": 2,
            "matchWord": "big-endian distance*16+(length-3)",
            "rawBytesField": "exact decompressed current-codec byte count",
            "checksum": "Adler-32 integer over exact current-codec bytes; corruption detection only, not authentication",
            "maxBase64Bytes": MAX_BASE64,
            "maxPackedBodyBytes": MAX_PACKED_BODY,
            "maxDecodedStoredBytes": MAX_DECODED,
            "maxPayloadLogicalBytes": MAX_PAYLOAD_LOGICAL,
            "transport": "RFC4648 Base64 with standard padding and canonical zero pad bits",
            "fallbackPolicy": "Keep current raw v4 bytes when raw<4000 or packed envelope is not smaller than the current raw body.",
            "pureLuaPort": "Requires bounded byte-string Base64 encode/decode plus arithmetic flag/match packing; no zlib/native compression dependency measured or assumed.",
        },
        "samples": rows,
        "alternateFormat": {
            "candidateId": "window8191-short3to9-extended10to265",
            "prototypeStorageCodecTag": EXT_PACKED_CODEC,
            "storageCodecSelectionFinal": False,
            "outerFields": sorted(PACKED_FIELDS),
            "windowBytes": EXT_WINDOW,
            "shortMatchBytes": [3, 9],
            "extendedMatchBytes": [10, EXT_MAX_MATCH],
            "maxEncoderCandidatesPerPosition": MAX_CANDIDATES,
            "comparisonCapPerEncode": MAX_COMPARISONS,
            "tokensPerFlagByte": 8,
            "matchTokenBytes": "2 for length 3..9, 3 for length 10..265",
            "matchWord": "big-endian distance*8+min(length-3,7); marker7 consumes third byte length-10",
            "rawBytesField": "exact decompressed current-codec byte count",
            "checksum": "Adler-32 integer over exact current-codec bytes; corruption detection only, not authentication",
            "maxBase64Bytes": MAX_BASE64,
            "maxPackedBodyBytes": MAX_PACKED_BODY,
            "maxDecodedStoredBytes": MAX_DECODED,
            "maxPayloadLogicalBytes": MAX_PAYLOAD_LOGICAL,
            "transport": "RFC4648 Base64 with standard padding and canonical zero pad bits",
            "fallbackPolicy": "Keep current raw v4 bytes when raw<4000 or packed envelope is not smaller than the current raw body.",
        },
        "alternateSamples": extended_rows,
        "formatComparison": comparisons,
        "formatSelection": {
            "status": "PROTOTYPE_COMPARISON_ONLY_NO_FINAL_STORAGE_CODEC",
            "preferredMeasuredFormat": ("window8191-short3to9-extended10to265"
                                        if extended_preferred else "window4095-len18"),
            "measuredWholeOwnerByteSavingsVs4095": measured_savings,
            "reason": ("The extended format is smaller on every measured multi-credit whole-owner projection while both formats remain in the same 2-credit tier. This is a byte-headroom preference, not a 1-credit result or product adoption."
                       if extended_preferred else
                       "The extended format did not reduce every measured multi-credit whole-owner projection; no byte-headroom preference is claimed."),
            "oneCreditReachedOnMeasuredFrozenInputs": False,
            "huffmanOrNewFrameworkConsidered": False,
        },
        "allExactByteRoundTrips": all(row["exactByteRoundTrip"] for row in rows),
        "allCorruptionChecksReject": all(all(row["corruptionChecks"].values())
                                         for row in rows if row["selectedRepresentation"] == PACKED_CODEC),
        "allSamplesWithinDecodeBound": all(row["currentBodyBytes"] <= MAX_DECODED for row in rows),
        "allPackedOutputsWithinBound": all(row["representationBodyBytes"] <= MAX_PACKED_BODY
                                            for row in rows if row["selectedRepresentation"] == PACKED_CODEC),
        "allPayloadLogicalValuesWithinBound": all(row["currentLogicalBytes"] <= MAX_PAYLOAD_LOGICAL for row in rows),
        "allPureLuaDecoderRoundTrips": all(row["pureLuaDecoderPrototype"]["hostLua54ExactByteRoundTrip"]
                                           for row in rows if row["selectedRepresentation"] == PACKED_CODEC),
        "allPureLuaOversizedInputsRejected": all(row["pureLuaDecoderPrototype"]["hostLua54OversizedBase64RejectedBeforeDecode"]
                                                 for row in rows if row["selectedRepresentation"] == PACKED_CODEC),
        "allPureLuaUnusedFlagBitsRejected": all(row["pureLuaDecoderPrototype"]["hostLua54UnusedLastFlagBitsRejected"]
                                                 for row in rows if row["selectedRepresentation"] == PACKED_CODEC),
        "allPureLuaSchemaBooleanRejected": all(row["pureLuaDecoderPrototype"]["hostLua54SchemaVersionBooleanRejected"]
                                               for row in rows if row["selectedRepresentation"] == PACKED_CODEC),
        "alternateAllExactByteRoundTrips": all(row["exactByteRoundTrip"] for row in extended_rows),
        "alternateAllCorruptionChecksReject": all(all(row["corruptionChecks"].values())
                                                  for row in extended_rows if row["selectedRepresentation"] == EXT_PACKED_CODEC),
        "alternateAllPureLuaDecoderRoundTrips": all(row["pureLuaDecoderPrototype"]["hostLua54ExactByteRoundTrip"]
                                                     for row in extended_rows if row["selectedRepresentation"] == EXT_PACKED_CODEC),
        "alternateAllPureLuaOversizedInputsRejected": all(
            row["pureLuaDecoderPrototype"]["hostLua54OversizedBase64RejectedBeforeDecode"]
            for row in extended_rows if row["selectedRepresentation"] == EXT_PACKED_CODEC),
        "alternateAllPureLuaUnusedFlagBitsRejected": all(
            row["pureLuaDecoderPrototype"]["hostLua54UnusedLastFlagBitsRejected"]
            for row in extended_rows if row["selectedRepresentation"] == EXT_PACKED_CODEC),
        "alternateAllPureLuaSchemaBooleanRejected": all(
            row["pureLuaDecoderPrototype"]["hostLua54SchemaVersionBooleanRejected"]
            for row in extended_rows if row["selectedRepresentation"] == EXT_PACKED_CODEC),
        "alternateMaxComparisonCountPerEncode": max(row["comparisonCountPerEncode"] for row in extended_rows),
        "alternateComparisonCapPerEncode": MAX_COMPARISONS,
        "alternateComparisonCapRespected": all(row["comparisonCountPerEncode"] <= MAX_COMPARISONS
                                                for row in extended_rows),
        "anySetCreditReductionObserved": any(row["savedWholePendingJobs4kCredits"] > 0 for row in rows),
        "allMultiCreditSamplesReduce": all(row["savedWholePendingJobs4kCredits"] > 0
                                           for row in rows if row["currentWholePendingJobs4kCredits"] > 1),
        "oneCreditFloorSamplesStayOneCredit": all(row["projectedWholePendingJobs4kCredits"] == 1
                                                    for row in rows if row["currentWholePendingJobs4kCredits"] == 1),
        "frozenFirstMoveCreditReduction": next(row["savedWholePendingJobs4kCredits"] for row in rows
                                                   if row["name"] == "frozen-five-node-first-move"),
        "representation": "Both prototype formats use the same five-field envelope shape and replace only liveCheckpoint.body when beneficial; their prototype storageCodec tags stay distinct until prime selects a final product identifier. Decompression restores exact current v4 stored bytes before the existing decoder. No gameplay fields or payload keys are omitted.",
        "adoptionGate": "MEASURED_3_TO_2_SET_CREDIT_REDUCTION; PURE_MLUA_CPU_MEMORY_AND_RECOVERY_INTEGRATION_UNVERIFIED",
        "sourceContracts": after,
        "sourceContractsChangedDuringRun": changed,
        "measurementSourceStable": not changed,
        "limitations": [
            "Python host timings do not establish mLua CPU/heap cost; a bounded pure-mLua implementation must be measured before adoption.",
            "One small fixture and one authored five-node frozen fixture/battle are measured, not population percentiles.",
            "The probe compresses exact current v4 stored bytes and projects them into the existing inline body; no product decoder, migration, rollback or cold-recovery integration is implemented.",
            "Adler-32 detects accidental corruption but is not a security/MAC primitive; storage authenticity remains the surrounding persistence contract's responsibility.",
            "Native DataStorage billing and latency are not executed; 4k values are the existing credit model boundary only.",
        ],
    }


def main() -> None:
    report = build_report()
    print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    if report["sourceContractsChangedDuringRun"]:
        raise SystemExit("Relevant source changed during measurement")
    if (not report["allExactByteRoundTrips"] or not report["allCorruptionChecksReject"]
            or not report["allPureLuaDecoderRoundTrips"]
            or not report["allPureLuaOversizedInputsRejected"]
            or not report["allPureLuaUnusedFlagBitsRejected"]
            or not report["allPureLuaSchemaBooleanRejected"]
            or not report["alternateAllExactByteRoundTrips"]
            or not report["alternateAllCorruptionChecksReject"]
            or not report["alternateAllPureLuaDecoderRoundTrips"]
            or not report["alternateAllPureLuaOversizedInputsRejected"]
            or not report["alternateAllPureLuaUnusedFlagBitsRejected"]
            or not report["alternateAllPureLuaSchemaBooleanRejected"]
            or not report["alternateComparisonCapRespected"]):
        raise SystemExit("Lossless/corruption candidate validation failed")


if __name__ == "__main__":
    main()
