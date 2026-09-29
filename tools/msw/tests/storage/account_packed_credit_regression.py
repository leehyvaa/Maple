"""Real mLua account codecs; host JSON/storage ports, never native billing evidence."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from credit_full_flow_probe import CodecMeter, value_credits


class AccountPackedCreditRegression(unittest.TestCase):
    def setUp(self):
        self.meter = CodecMeter(active_run_packed_8191=True)
        self.codec = self.meter.lua.globals()._PersistencePayloadCodecLogic
        self.text = self.meter.lua.globals()._PersistenceTextKeyCodecLogic

    def payload(self, key):
        return json.dumps({"schemaVersion": self.meter.rows[key]["schemaVersion"],
                           "future": {"emptyObject": {}, "emptyArray": [], "nullable": None,
                                      "flag": False, "precise": 0.000000123456789},
                           "items": [{"id": f"item-{i}", "name": "repeated equipment",
                                      "amount": i, "message": '한글 "quoted" \\ path'}
                                     for i in range(70)]}, ensure_ascii=False, separators=(",", ":"))

    def test_three_domains_legacy_new_rollback_and_exact_inner_wire(self):
        for key in ("Inventory", "Characters", "AchievementProgress"):
            with self.subTest(key=key):
                raw = self.payload(key)
                self.codec.EnableAccountPacked8191Writes = False
                old = self.meter.encode(key, raw)
                self.codec.EnableAccountPacked8191Writes = True
                new = self.meter.encode(key, raw)
                outer = json.loads(new)
                self.assertIn("PACKED_8191", outer["storageCodec"])
                restored = self.text.DecodePacked8191(self.text,
                    self.meter.lua.table_from(outer), outer["storageCodec"])
                self.assertTrue(restored.ok)
                self.assertEqual(restored.value, old)
                self.assertLess(value_credits(new), value_credits(old))
                for enabled in (True, False):
                    self.codec.EnableAccountPacked8191Writes = enabled
                    self.assertEqual(json.loads(self.meter.decode(key, new)), json.loads(raw))
                    self.assertEqual(json.loads(self.meter.decode(key, old)), json.loads(raw))
                # Re-encoding stored input must unwrap once, not nest compression.
                self.assertEqual(self.meter.encode(key, new), old)

    def test_reader_rejects_other_domains_nested_packing_and_wrong_schema(self):
        key = "Inventory"
        new = self.meter.encode(key, self.payload(key))
        outer = json.loads(new)
        descriptor = self.meter.lua.table_from(self.meter.rows[key])
        for wrong_key in ("AchievementProgress", "ActiveRun", "PlayerCore", "Characters"):
            result = self.codec.DecodePayload(self.codec, new,
                self.meter.lua.table_from(self.meter.rows[wrong_key]))
            self.assertFalse(result.ok)
        for inner in (new, '{"schemaVersion":999,"items":[]}',
                      '{"schemaVersion":2,"storageCodec":"UNKNOWN"}'):
            packed = self.text.TryEncodePacked8191(self.text, inner, outer["storageCodec"])
            if not packed.selected:
                # Use a compressible invalid body without altering its meaning.
                inner = inner[:-1] + ',"padding":"' + "x" * 6000 + '"}'
                packed = self.text.TryEncodePacked8191(self.text, inner, outer["storageCodec"])
            self.assertTrue(packed.selected)
            result = self.codec.DecodePayload(self.codec, packed.value, descriptor)
            self.assertFalse(result.ok)
        for mutation in ({"checksum": outer["checksum"] + 1}, {"rawBytes": 280001},
                         {"data": outer["data"][:-4]}, {"unexpected": True}):
            bad = dict(outer, **mutation)
            result = self.codec.DecodePayload(self.codec, json.dumps(bad), descriptor)
            self.assertFalse(result.ok)
            self.assertFalse(result.needsRewrite)

    def test_old_schema_reaches_migration_unchanged_and_bad_schema_is_not_newly_packed(self):
        for key in ("Inventory", "Characters", "AchievementProgress"):
            raw = self.payload(key)
            stored = self.meter.encode(key, raw)
            future_descriptor = self.meter.lua.table_from(dict(self.meter.rows[key],
                schemaVersion=self.meter.rows[key]["schemaVersion"] + 1))
            restored = self.codec.DecodePayload(self.codec, stored, future_descriptor)
            self.assertTrue(restored.ok, restored.code)
            self.assertEqual(json.loads(restored.logicalJson), json.loads(raw))
            self.assertEqual(self.codec.EncodePayload(self.codec, raw, future_descriptor).storedJson, stored)
        for schema in (0, 1.5, 999, "2", None):
            raw = json.dumps({"schemaVersion": schema, "padding": "x" * 6000})
            for key in ("Inventory", "AchievementProgress"):
                self.assertEqual(self.meter.encode(key, raw), raw)

    def test_small_and_unrelated_domains_retain_the_original_format(self):
        for key in ("Inventory", "AchievementProgress", "Resources", "PlayerCore"):
            raw = json.dumps({"schemaVersion": self.meter.rows[key]["schemaVersion"], "flag": False})
            self.assertEqual(self.meter.encode(key, raw), raw)
        large = self.payload("Inventory")
        descriptor = self.meter.lua.table_from({"domainKey": "ActiveRun", "codecId": "PASS_THROUGH", "schemaVersion": 2})
        self.assertEqual(self.codec.EncodePayload(self.codec, large, descriptor).storedJson, large)


if __name__ == "__main__":
    unittest.main(verbosity=2)
