"""Lossless immutable records, with adversarial readers and real mLua codec selection."""
import copy
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from credit_full_flow_probe import CodecMeter, value_credits


class RecordShapeCodecRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = CodecMeter(active_run_packed_8191=True)
        cls.codec = cls.m.lua.globals()._PersistencePayloadCodecLogic
        cls.shape = cls.m.lua.globals()._PersistenceRecordShapeCodecLogic

    def setUp(self):
        self.codec.EnableRecordShapeWrites = True
        self.codec.EnableActiveRunPacked8191Writes = True

    def decode_shape(self, wire):
        envelope = self.m.lua.globals()._HttpService.JSONDecode(self.m.lua.globals()._HttpService, wire)
        return self.shape.Decode(self.shape, wire, envelope)

    def test_scalar_spelling_unknown_fields_empty_kinds_and_order_survive(self):
        raw = r'''{"schemaVersion":1,"jobId":"roundtrip","replays":[{"unknown":{"empty":{},"array":[],"nil":null},"numbers":[-0,1e-20,1.234567890123456789,9007199254740991],"flags":[true,false],"text":"한글 \"quoted\" \\ path \u1234 : null"}],"future":[[],{},null,false]}'''
        original = json.loads(raw)
        encoded = self.shape.Encode(self.shape, raw)
        self.assertTrue(encoded.ok, encoded.code)
        decoded = self.decode_shape(encoded.value)
        self.assertTrue(decoded.ok, decoded.code)
        self.assertEqual(json.loads(decoded.value), original)
        for literal in ("-0", "1e-20", "1.234567890123456789", "9007199254740991", "null"):
            self.assertIn(literal, decoded.value)
        self.assertIsInstance(json.loads(decoded.value)["future"][0], list)
        self.assertIsInstance(json.loads(decoded.value)["future"][1], dict)

    def test_packed_selection_and_writer_rollback_preserve_all_events(self):
        rng = random.Random(9024)
        events = [dict(actorId="actor-" + str(i % 4), targetId="enemy-" + str(i % 3), frame=i,
                       damage=rng.randrange(1, 99999), hp=rng.randrange(1, 999999),
                       message="Repeated critical strike message", future={"a": i % 7, "b": rng.random()})
                  for i in range(400)]
        raw = json.dumps({"schemaVersion": 1, "jobId": "codec-test", "replays": events}, separators=(",", ":"))
        self.codec.EnableRecordShapeWrites = False
        old = self.m.encode("ActiveRun", raw)
        self.codec.EnableRecordShapeWrites = True
        new = self.m.encode("ActiveRun", raw)
        self.assertEqual(json.loads(new)["storageCodec"], "EXPLORATION_RECORD_PACKED_8191_1")
        self.assertLess(value_credits(new), value_credits(old))
        self.codec.EnableRecordShapeWrites = False
        self.codec.EnableActiveRunPacked8191Writes = False
        for stored in (new, old):
            self.assertEqual(json.loads(self.m.decode("ActiveRun", stored)), json.loads(raw))
        descriptor = self.m.lua.table_from(self.m.rows["ActiveRun"])
        self.assertFalse(self.codec.DecodePayload(self.codec, new, descriptor).needsRewrite)
        future_descriptor = self.m.lua.table_from(dict(self.m.rows["ActiveRun"], schemaVersion=2))
        restored = self.codec.DecodePayload(self.codec, new, future_descriptor)
        self.assertTrue(restored.ok, restored.code)
        self.assertEqual(json.loads(restored.logicalJson), json.loads(raw))
        for key in ("Inventory", "Characters", "AchievementProgress"):
            self.assertFalse(self.codec.DecodePayload(self.codec, new, self.m.lua.table_from(self.m.rows[key])).ok)

    def test_corrupt_dictionary_unknown_tags_duplicate_keys_and_non_record_fail_closed(self):
        ambiguous = r'{"schemaVersion":1,"jobId":"x","replays":[{"a":1,"\u0061":2}]}'
        self.assertFalse(self.shape.Encode(self.shape, ambiguous).ok)
        raw = '{"schemaVersion":1,"jobId":"test","replays":[{"a":1,"b":2}]}'
        good = json.loads(self.shape.Encode(self.shape, raw).value)
        cases = []
        for root in ([99999], [-1, 99999], [-7], [1], {"injected": True}):
            cases.append(dict(good, root=root))
        cases.extend((dict(good, schemaVersion=2), dict(good, extra=1), dict(good, strings=[12]),
                      dict(good, shapes=[None]), dict(good, root=[0, 1, 2])))
        duplicate = copy.deepcopy(good)
        duplicate["shapes"][0][1] = duplicate["shapes"][0][0]
        cases.append(duplicate)
        for bad in cases:
            with self.subTest(bad=bad):
                self.assertFalse(self.decode_shape(json.dumps(bad, separators=(",", ":"))).ok)
        # An encoded account must never become an accepted exploration record.
        account = self.shape.Encode(self.shape, '{"schemaVersion":1,"Resources":{"gold":999}}')
        self.assertFalse(self.decode_shape(account.value).ok)

    def test_expansion_and_depth_caps_small_fallback_and_no_input_mutation(self):
        token = '"' + "x" * 1000 + '"'
        attack = '{"schemaVersion":1,"storageCodec":"EXPLORATION_RECORD_SHAPES_1",' \
                 '"shapes":[],"strings":[' + token + '],"root":[0,' + ','.join(['[-1,1]'] * 400) + ']}'
        self.assertFalse(self.decode_shape(attack).ok)
        deep = '{"schemaVersion":1,"jobId":"x","replays":' + '[' * 61 + '0' + ']' * 61 + '}'
        self.assertFalse(self.shape.Encode(self.shape, deep).ok)
        for raw in ('{"schemaVersion":1,"jobId":"x","replays":[]}',
                    '{"schemaVersion":1,"run":{"runId":"mutable"}}'):
            self.codec.EnableRecordShapeWrites = False
            old = self.m.encode("ActiveRun", raw)
            self.codec.EnableRecordShapeWrites = True
            self.assertEqual(self.m.encode("ActiveRun", raw), old)


if __name__ == "__main__":
    unittest.main(verbosity=2)
