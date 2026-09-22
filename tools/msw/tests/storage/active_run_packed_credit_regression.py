"""Reader-first ActiveRun packed-wire regression against authored persistence mLua.

The product payload/text codec and checkpoint Save/Load bodies execute unchanged.
Native JSON/DataStorage are the existing checkpoint regression host ports. This
does not claim Maker/native performance or change the writer rollout flag.
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import sys
import unittest
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/exploration"))

import checkpoint_decode_failure_regression as checkpoint_fixture


PACKED = "ACTIVE_RUN_PACKED_8191_1"
V3 = "ACTIVE_RUN_TEXT_KEYS_3"
V4 = "ACTIVE_RUN_TEXT_KEYS_4"
V5 = "ACTIVE_RUN_TEXT_KEYS_5"


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class ActiveRunPackedCreditRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checkpoint_fixture.CheckpointDecodeFailureRegression.setUpClass()
        cls.h = checkpoint_fixture.CheckpointDecodeFailureRegression.h
        cls.lua = checkpoint_fixture.CheckpointDecodeFailureRegression.lua

    def setUp(self):
        checkpoint_fixture.CheckpointDecodeFailureRegression.setUp(self)
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        codec.EnableActiveRunV4Writes = True
        codec.EnableActiveRunV5Writes = False
        codec.EnableActiveRunPacked8191Writes = False
        self.raw = compact({
            "schemaVersion": 1,
            "run": {"runId": "packed-regression", "futureRepeatedBody": "ABCD" * 9000},
            "memberIds": ["C1", "C2", "C3"],
        })
        self.lua.execute(r'''
            function forcePacked8191(raw)
                local text=_PersistenceTextKeyCodecLogic
                local compressed=text:Packed8191Compress(raw)
                assert(compressed.ok,compressed.code)
                local encoded=text:Packed8191Base64Encode(compressed.value)
                assert(encoded.ok,encoded.code)
                local checksum=text:Packed8191Adler32(raw)
                return '{"checksum":'..tostring(checksum)
                    ..',"data":"'..encoded.value
                    ..'","rawBytes":'..tostring(#raw)
                    ..',"schemaVersion":1,"storageCodec":"ACTIVE_RUN_PACKED_8191_1"}'
            end
        ''')

    def descriptor(self, codec_id=V4):
        return self.lua.table_from({"domainKey": "ActiveRun", "codecId": codec_id, "schemaVersion": 1})

    @property
    def payload(self):
        return self.lua.globals()._PersistencePayloadCodecLogic

    @property
    def text(self):
        return self.lua.globals()._PersistenceTextKeyCodecLogic

    def encode_current(self, raw=None):
        return self.payload.EncodePayload(self.payload, raw or self.raw, self.descriptor())

    def decode_current(self, raw):
        return self.payload.DecodePayload(self.payload, raw, self.descriptor())

    def text_encode(self, codec_id):
        result = self.text.EncodePayload(self.text, self.raw, self.descriptor(codec_id))
        self.assertTrue(result.ok, result.code)
        return str(result.storedJson)

    def force_pack(self, raw):
        return str(self.lua.globals().forcePacked8191(raw))

    def assert_logical_equal(self, decoded, expected=None):
        self.assertTrue(decoded.ok, decoded.code)
        self.assertEqual(json.loads(str(decoded.logicalJson)), json.loads(expected or self.raw))

    def test_validated_json_fast_path_preserves_strings_unknown_fields_and_unicode_prefixes(self):
        original = self.text.EncodeJsonTable
        calls = []

        def tracked(target, data):
            calls.append(True)
            return original(target, data)

        self.text.EncodeJsonTable = tracked
        try:
            raw = compact({"schemaVersion": 1, "run": {"runId": "문자열 검증",
                "unknown": {"hp": 12, "text": '"hp":99,\\끝', "empty": {},
                            "values": [False, 0, -3.125, "~@!`", "$1"]}}})
            encoded = self.encode_current(raw)
            self.assertTrue(encoded.ok, encoded.code)
            self.assertEqual(calls, [], "ordinary JSON repeated a recursive serialization")
            self.assert_logical_equal(self.decode_current(encoded.storedJson), raw)

            # Escaped prefixes are excluded without changing the stored JSON. Cover
            # escaped keys, surrogate pairs and literal backslashes too.
            for escaped in (
                r'{"schemaVersion":1,"run":{"text":"\u0024\u0031","hp":2}}',
                r'{"schemaVersion":1,"run":{"\u0068p":2,"text":"\ud83d\ude00"}}',
                r'{"schemaVersion":1,"run":{"text":"\u0024\u007e\u0040\u0021\u0060","literal":"\\u0024"}}',
            ):
                calls.clear()
                encoded = self.encode_current(escaped)
                self.assertTrue(encoded.ok, encoded.code)
                self.assertEqual(calls, [])
                self.assert_logical_equal(self.decode_current(encoded.storedJson), escaped)
        finally:
            self.text.EncodeJsonTable = original

    def test_span_match_preserves_frozen_bytewise_streams_and_work_accounting(self):
        self.lua.execute('''
            function spanInspect(raw)
                local text=_PersistenceTextKeyCodecLogic
                local packed=text:Packed8191Compress(raw)
                assert(packed.ok,packed.code)
                assert(packed.comparisons<=1000000 and packed.bucketCount<=4096)
                assert(packed.peakPositions<=16384 and packed.peakBucketPositions<=4)
                local encoded=text:Packed8191Base64Encode(packed.value)
                local decoded=text:Packed8191Decompress(packed.value,#raw,text:Packed8191Adler32(raw))
                assert(encoded.ok and decoded.ok and decoded.value==raw)
                return _HttpService:JSONEncode({wire=encoded.value,comparisons=packed.comparisons,
                    bucketCount=packed.bucketCount,peakPositions=packed.peakPositions,
                    peakBucketPositions=packed.peakBucketPositions})
            end
        ''')
        samples = [('ABCD:0123456789:' * 19000)[:size] for size in
                   (1, 2, 3, 7, 8, 9, 15, 16, 17, 264, 265, 266, 8190, 8191, 8192, 280000)]
        samples += ['abcdefgh' * 37 + 'abcdefgh'[:offset] + 'X' + 'abcdefgh' * 70
                    for offset in range(8)]
        observed = [json.loads(str(self.lua.globals().spanInspect(raw))) for raw in samples]
        digest = hashlib.sha256(json.dumps(observed, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        # Frozen from the previous byte-at-a-time compressor, including exact work counts.
        self.assertEqual(digest, '2105fd5958407699cf07dbc7ee64ff9bdfd5613457f0dabfe80f92c3840ee318')

    def test_canonical_reader_avoids_leaf_serialization_and_keeps_generic_compatibility(self):
        raw = compact({"schemaVersion": 1, "run": {"runId": "reader", "hp": 12,
            "unknown": {"text": 'quoted "hp":23 and slash\\', "empty": {}, "flag": False},
            "sequence": [0, -3.125, "unchanged"]}})
        wire = str(self.encode_current(raw).storedJson)
        original = self.text.EncodeJsonTable
        calls = []

        def tracked(target, data):
            calls.append(True)
            return original(target, data)

        self.text.EncodeJsonTable = tracked
        try:
            self.assert_logical_equal(self.decode_current(wire), raw)
            self.assertEqual(calls, [], "canonical read serialized every scalar again")
            envelope = json.loads(wire)
            variants = [
                json.dumps(envelope, ensure_ascii=True, indent=2),
                compact(dict(reversed(list(envelope.items())))),
                wire[:-1] + ',"futureEnvelopeMetadata":1}',
                wire[:-1] + ',"payload":' + compact(envelope["payload"]) + '}',
                wire.replace('"$1"', r'"\u00241"'),
            ]
            for variant in variants:
                calls.clear()
                self.assert_logical_equal(self.decode_current(variant), raw)
                self.assertTrue(calls, "noncanonical/escaped wire skipped the generic reader")
        finally:
            self.text.EncodeJsonTable = original

    def test_batched_checksum_and_base64_match_independent_standard_libraries(self):
        # Binary data is passed inside Lua so the host UTF-8 bridge cannot alter it.
        self.lua.execute('''
            function standardInspect(size)
                local parts={}
                for index=1,size do parts[index]=string.char((index*73+19)%256) end
                local raw=table.concat(parts)
                local text=_PersistenceTextKeyCodecLogic
                local encoded=text:Packed8191Base64Encode(raw)
                assert(encoded.ok)
                if size>0 then
                    local decoded=text:Packed8191Base64Decode(encoded.value)
                    assert(decoded.ok and decoded.value==raw)
                    local compressed=text:Packed8191Compress(raw)
                    assert(compressed.ok)
                    local restored=text:Packed8191Decompress(compressed.value,size,text:Packed8191Adler32(raw))
                    assert(restored.ok and restored.value==raw)
                    local rejected=text:Packed8191Decompress(compressed.value,size,(text:Packed8191Adler32(raw)+1)%4294967296)
                    assert(not rejected.ok and rejected.code=='CHECKSUM')
                end
                return _HttpService:JSONEncode({checksum=text:Packed8191Adler32(raw),wire=encoded.value})
            end
        ''')
        for size in (0, 1, 2, 3, 7, 8, 9, 255, 256, 511, 512, 513,
                     8190, 8191, 8192, 65535, 210000):
            with self.subTest(size=size):
                raw = bytes((index * 73 + 19) % 256 for index in range(1, size + 1))
                actual = json.loads(str(self.lua.globals().standardInspect(size)))
                self.assertEqual(actual["checksum"], zlib.adler32(raw))
                self.assertEqual(actual["wire"], base64.b64encode(raw).decode("ascii"))

    def test_writer_rollback_then_packed_positive_is_exact_old_wire_wrapper(self):
        self.assertFalse(bool(self.payload.EnableActiveRunPacked8191Writes))
        baseline = self.encode_current()
        self.assertTrue(baseline.ok, baseline.code)
        self.assertEqual(json.loads(str(baseline.storedJson))["storageCodec"], V4)

        self.payload.EnableActiveRunPacked8191Writes = True
        packed = self.encode_current()
        self.assertTrue(packed.ok, packed.code)
        wrapper = json.loads(str(packed.storedJson))
        self.assertEqual(wrapper["storageCodec"], PACKED)
        self.assertLess(math.ceil(int(packed.storedBytes) / 4000),
                        math.ceil(int(baseline.storedBytes) / 4000))

        expanded = self.text.DecodeActiveRunPacked8191(
            self.text, self.lua.table_from(wrapper, recursive=True))
        self.assertTrue(expanded.ok, expanded.code)
        self.assertEqual(str(expanded.value), str(baseline.storedJson))
        self.assertEqual(json.loads(str(expanded.value))["storageCodec"], V4)
        self.assert_logical_equal(self.decode_current(str(packed.storedJson)))

        # Writer rollback alone never removes reader support or requests a rewrite.
        self.payload.EnableActiveRunPacked8191Writes = False
        rollback = self.decode_current(str(packed.storedJson))
        self.assert_logical_equal(rollback)
        self.assertFalse(bool(rollback.needsRewrite))
        self.assertEqual(str(rollback.rewriteReason), "NONE")

    def test_packed_reader_preserves_v3_v4_v5_inner_migration_semantics(self):
        inner_v3 = self.text_encode(V3)
        inner_v4 = self.text_encode(V4)
        inner_v5 = self.text_encode(V5)
        outer = {codec: self.force_pack(raw) for codec, raw in (
            (V3, inner_v3), (V4, inner_v4), (V5, inner_v5))}

        self.payload.EnableActiveRunPacked8191Writes = False
        self.payload.EnableActiveRunV5Writes = False

        # Normal current reader: v3 still asks for the same v4 upgrade; v4/v5 do not downgrade.
        v3 = self.decode_current(outer[V3])
        self.assert_logical_equal(v3)
        self.assertTrue(bool(v3.needsRewrite))
        self.assertEqual(str(v3.rewriteReason), "CODEC_UPGRADE")
        for codec_id in (V4, V5):
            decoded = self.decode_current(outer[codec_id])
            self.assert_logical_equal(decoded)
            self.assertFalse(bool(decoded.needsRewrite), codec_id)
            self.assertEqual(str(decoded.rewriteReason), "NONE")

        # Pausing the v4 writer retains the historical v3 reader-first semantics through packing.
        self.payload.EnableActiveRunV4Writes = False
        v3_rollback = self.decode_current(outer[V3])
        self.assert_logical_equal(v3_rollback)
        self.assertFalse(bool(v3_rollback.needsRewrite))
        self.assertEqual(str(v3_rollback.rewriteReason), "NONE")

    def test_corruption_bounds_and_nested_or_wrong_descriptor_fail_closed(self):
        self.payload.EnableActiveRunPacked8191Writes = True
        positive = self.encode_current()
        self.assertTrue(positive.ok)
        wrapper = json.loads(str(positive.storedJson))
        self.assertEqual(wrapper["storageCodec"], PACKED)

        cases = []
        extra = dict(wrapper); extra["future"] = 1
        cases.append((extra, "PERSIST_ACTIVE_RUN_PACKED_ENVELOPE_FIELDS"))
        negative = dict(wrapper); negative["rawBytes"] = -1
        cases.append((negative, "PERSIST_ACTIVE_RUN_PACKED_DECODE_LIMIT"))
        noncanonical = dict(wrapper); noncanonical.update(data="AB==", rawBytes=1, checksum=1)
        cases.append((noncanonical, "PERSIST_ACTIVE_RUN_PACKED_BASE64_NONCANONICAL"))
        corrupted = dict(wrapper)
        corrupted["data"] = ("A" if corrupted["data"][0] != "A" else "B") + corrupted["data"][1:]
        cases.append((corrupted, None))
        for value, expected in cases:
            with self.subTest(expected=expected):
                result = self.decode_current(compact(value))
                self.assertFalse(result.ok)
                self.assertFalse(bool(result.needsRewrite))
                self.assertEqual(str(result.logicalJson), "")
                if expected is not None:
                    self.assertEqual(str(result.code), expected)
                else:
                    self.assertTrue(str(result.code).startswith("PERSIST_ACTIVE_RUN_PACKED_"))

        huge = {"storageCodec": PACKED, "schemaVersion": 1, "rawBytes": 1,
                "checksum": 1, "data": "A" * 280000}
        result = self.decode_current(compact(huge))
        self.assertFalse(result.ok)
        self.assertEqual(str(result.code), "PERSIST_ACTIVE_RUN_PACKED_ENVELOPE_LIMIT")

        # A second valid packed layer expands to PACKED, which the inner whitelist forbids.
        nested = self.force_pack(str(positive.storedJson))
        result = self.decode_current(nested)
        self.assertFalse(result.ok)
        self.assertEqual(str(result.code), "PERSIST_ACTIVE_RUN_PACKED_INNER_CODEC")

        # Packed wire belongs only to the public ActiveRun descriptor.
        for other in ("PASS_THROUGH", "CHARACTERS_TEXT_KEYS_3", "RUN_HISTORY_ROWS_1"):
            result = self.payload.DecodePayload(self.payload, str(positive.storedJson), self.descriptor(other))
            self.assertFalse(result.ok, other)
            self.assertEqual(str(result.code), "PERSIST_CODEC_UNSUPPORTED")

    def test_raw_fallback_preserves_small_no_tier_gain_and_over_cap_wires(self):
        small_raw = compact({"schemaVersion": 1, "run": {"runId": "small"}})
        self.payload.EnableActiveRunPacked8191Writes = False
        small_baseline = self.encode_current(small_raw)
        self.payload.EnableActiveRunPacked8191Writes = True
        small_packed_mode = self.encode_current(small_raw)
        self.assertTrue(small_baseline.ok and small_packed_mode.ok)
        self.assertEqual(str(small_packed_mode.storedJson), str(small_baseline.storedJson))
        self.assertEqual(json.loads(str(small_packed_mode.storedJson))["storageCodec"], V4)

        # The 280000 evidence cap is never widened to hide a late body: product returns its old wire.
        oversized_raw = compact({"schemaVersion": 1, "futurePayload": "Z" * 300000})
        self.payload.EnableActiveRunPacked8191Writes = False
        oversized_baseline = self.encode_current(oversized_raw)
        self.payload.EnableActiveRunPacked8191Writes = True
        oversized_packed_mode = self.encode_current(oversized_raw)
        self.assertTrue(oversized_baseline.ok and oversized_packed_mode.ok)
        self.assertGreater(len(str(oversized_baseline.storedJson)), 280000)
        self.assertEqual(str(oversized_packed_mode.storedJson), str(oversized_baseline.storedJson))
        self.assertEqual(json.loads(str(oversized_packed_mode.storedJson))["storageCodec"], V4)

        # Other writer descriptors are byte-identical while the ActiveRun packed gate is on.
        passthrough = '{"schemaVersion":1,"value":"unchanged"}'
        other = self.payload.EncodePayload(self.payload, passthrough, self.descriptor("PASS_THROUGH"))
        self.assertTrue(other.ok)
        self.assertEqual(str(other.storedJson), passthrough)

    def test_v5_writer_can_pack_and_packed_reader_survives_v5_and_pack_rollbacks(self):
        self.payload.EnableActiveRunV5Writes = True
        self.payload.EnableActiveRunPacked8191Writes = True
        packed_v5 = self.encode_current()
        self.assertTrue(packed_v5.ok, packed_v5.code)
        wrapper = json.loads(str(packed_v5.storedJson))
        self.assertEqual(wrapper["storageCodec"], PACKED)
        expanded = self.text.DecodeActiveRunPacked8191(
            self.text, self.lua.table_from(wrapper, recursive=True))
        self.assertTrue(expanded.ok)
        self.assertEqual(json.loads(str(expanded.value))["storageCodec"], V5)

        self.payload.EnableActiveRunV5Writes = False
        self.payload.EnableActiveRunPacked8191Writes = False
        rollback = self.decode_current(str(packed_v5.storedJson))
        self.assert_logical_equal(rollback)
        self.assertFalse(bool(rollback.needsRewrite))
        self.assertEqual(str(rollback.rewriteReason), "NONE")

    def test_checkpoint_cold_load_preserves_exact_prepack_wire_and_stored_chunk(self):
        self.lua.globals().packedColdRaw = self.raw
        self.lua.execute(r'''
            local payload=_PersistencePayloadCodecLogic
            payload.EnableActiveRunV5Writes=false
            payload.EnableActiveRunV4Writes=true
            payload.EnableActiveRunPacked8191Writes=false
            packedColdValue=_HttpService:JSONDecode(packedColdRaw)
            packedColdBaseline=_ExplorationCheckpointStorageLogic:EncodeValue(packedColdValue)
            assert(packedColdBaseline.ok)

            local text=_PersistenceTextKeyCodecLogic
            packedColdActualTry=text.TryEncodeActiveRunPacked8191
            packedColdObservedInner=''
            text.TryEncodeActiveRunPacked8191=function(self,raw)
                packedColdObservedInner=raw
                return packedColdActualTry(self,raw)
            end
            payload.EnableActiveRunPacked8191Writes=true
            packedColdSaved=_ExplorationCheckpointStorageLogic:Save(owner,packedColdValue)
            text.TryEncodeActiveRunPacked8191=packedColdActualTry
            assert(packedColdSaved.ok and packedColdSaved.reference.count==1)
            packedColdKey=packedColdSaved.reference.prefix..':1'
            packedColdStored=records[packedColdKey]
            packedColdStoredBefore=packedColdStored
            local outer=_HttpService:JSONDecode(packedColdStored)
            assert(outer.storageCodec=='ACTIVE_RUN_PACKED_8191_1')
            local expanded=text:DecodeActiveRunPacked8191(outer)
            assert(expanded.ok and expanded.value==packedColdObservedInner)
            assert(packedColdObservedInner==packedColdBaseline.storedJson)

            -- Cold/rollback read: no writer flag or in-memory encoded value is required.
            payload.EnableActiveRunPacked8191Writes=false
            collectgarbage('collect')
            packedColdLoaded=_ExplorationCheckpointStorageLogic:Load(owner,packedColdSaved.reference)
            assert(packedColdLoaded.ok)
            assert(records[packedColdKey]==packedColdStoredBefore)
            packedColdLoadedJson=_HttpService:JSONEncode(packedColdLoaded.value)
        ''')
        self.assertEqual(json.loads(str(self.lua.globals().packedColdLoadedJson)), json.loads(self.raw))
        self.assertEqual(str(self.lua.globals().packedColdObservedInner),
                         str(self.lua.globals().packedColdBaseline.storedJson))
        self.assertEqual(str(self.lua.globals().packedColdStored),
                         str(self.lua.globals().packedColdStoredBefore))


if __name__ == "__main__":
    unittest.main(verbosity=2)
