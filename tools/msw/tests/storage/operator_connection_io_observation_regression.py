"""Private configuration IO: actual storage/metrics logic, synthetic native ports.

Protects byte accounting without credential observation and preserves native
write -> cache invalidation -> readback order, including telemetry failures.
No Maker, live storage, platform billing or runtime claims are made here.
"""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class OperatorConnectionIOObservationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ("DiagnosticLogLogic", "MasterDataValueLogic", "OperatorConnectionStorageLogic"):
            self.h.load_class(name)
        self.payload = json.dumps({"enabled": True, "allowMaker": False,
                                   "url": "https://synthetic.invalid/private-endpoint",
                                   "token": "SYNTHETIC_SECRET_TOKEN", "worldId": "SYNTHETIC_WORLD",
                                   "retained": "한글" * 900}, ensure_ascii=False)
        self.lua.globals().encoded = self.payload
        self.lua.execute('''
            _UtilLogic.ElapsedSeconds=0
            _DiagnosticLogLogic:ConfigureStorageMetrics(true)
            events={}; beginArgs={}; finishArgs={}
            writeCode=0; readCode=0; raw=encoded; updated=nil
            local diag=_DiagnosticLogLogic
            local begin,finish=diag.BeginStorageObservation,diag.FinishStorageObservation
            diag.BeginStorageObservation=function(self,site,method,values,count,reason,attempt)
                table.insert(events,'begin:'..method)
                table.insert(beginArgs,{site=site,method=method,values=values,count=count,reason=reason,attempt=attempt})
                return begin(self,site,method,values,count,reason,attempt)
            end
            diag.FinishStorageObservation=function(self,observation,code,value)
                table.insert(events,'finish')
                table.insert(finishArgs,{code=code,value=value})
                return finish(self,observation,code,value)
            end
            storage={
                GetAndWait=function(_,key)
                    assert(key=='config');table.insert(events,'Get');return readCode,raw
                end,
                SetAndWait=function(_,key,value)
                    assert(key=='config' and value==encoded)
                    table.insert(events,'Set');return writeCode
                end,
                UpdateAndWait=function(_,key,expected,value)
                    assert(key=='config' and expected=='original-private-bytes' and value==encoded)
                    table.insert(events,'Update');return writeCode,updated or encoded
                end}
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_LIVEOPS_TRANSPORT_PRIVATE_V1');return storage
            end}
            _LiveOpsTransportStorageLogic={InvalidateConfiguration=function()
                table.insert(events,'invalidate')
            end}
        ''')

    def decode(self, value):
        http = self.lua.globals()._HttpService
        return json.loads(http.JSONEncode(http, value))

    def snapshot(self):
        diag = self.lua.globals()._DiagnosticLogLogic
        return self.decode(diag.StorageMetricsSnapshot(diag))

    def assert_private_observation(self):
        for row in self.decode(self.lua.globals().beginArgs):
            self.assertEqual((row["site"], row["count"], row["reason"], row["attempt"]),
                             ("LIVEOPS_STORAGE", 1, "", 1))
            for value in row.get("values", []):
                self.assertEqual(value, "0" * len(self.payload.encode("utf-8")))
        for row in self.decode(self.lua.globals().finishArgs):
            self.assertTrue(set(row["value"]) <= {"0"})
        evidence = json.dumps([self.snapshot(), self.decode(self.lua.globals().beginArgs),
                               self.decode(self.lua.globals().finishArgs)])
        for secret in ("SYNTHETIC_SECRET_TOKEN", "SYNTHETIC_WORLD", "private-endpoint", "한글"):
            self.assertNotIn(secret, evidence)

    def test_read_counts_utf8_bytes_without_observing_credentials(self):
        result = self.lua.eval("_OperatorConnectionStorageLogic:Read()")
        self.assertTrue(result.ok)
        self.assertEqual(result.raw, self.payload)
        self.assertEqual(self.decode(result.data), json.loads(self.payload))
        bucket, = self.snapshot()["buckets"]
        size = len(self.payload.encode("utf-8"))
        self.assertEqual((bucket["returnedBytes"], bucket["attemptedModelCredits"]),
                         (size, math.ceil(size / 4000)))
        self.assertEqual(self.decode(self.lua.globals().events), ["begin:GetAndWait", "Get", "finish"])
        self.assert_private_observation()

    def test_set_and_update_preserve_saved_bytes_order_and_readback_credits(self):
        for expected, method in (("", "Set"), ("original-private-bytes", "Update")):
            with self.subTest(method=method):
                self.setUp()
                self.lua.globals().expected = expected
                self.assertTrue(self.lua.eval("_OperatorConnectionStorageLogic:Save(expected,encoded)"))
                self.assertEqual(self.decode(self.lua.globals().events),
                                 ["begin:" + method + "AndWait", method, "finish", "invalidate",
                                  "begin:GetAndWait", "Get", "finish"])
                size = len(self.payload.encode("utf-8"))
                buckets = {row["group"]: row for row in self.snapshot()["buckets"]}
                self.assertEqual(buckets["Set"]["writeBytes"], size)
                self.assertEqual(buckets["Get"]["returnedBytes"], size)
                self.assertEqual(buckets["Get"]["attemptedModelCredits"], math.ceil(size / 4000))
                self.assert_private_observation()

    def test_rejected_write_and_cas_mismatch_invalidate_without_verify_or_retry(self):
        for expected, code, mismatch in (("", 1000004, False),
                                         ("original-private-bytes", 1000005, False),
                                         ("original-private-bytes", 0, True)):
            with self.subTest(expected=expected, code=code, mismatch=mismatch):
                self.setUp()
                self.lua.globals().expected = expected
                self.lua.globals().writeCode = code
                if mismatch:
                    self.lua.globals().updated = "different-private-value"
                self.assertFalse(self.lua.eval("_OperatorConnectionStorageLogic:Save(expected,encoded)"))
                events = self.decode(self.lua.globals().events)
                self.assertEqual(events[-1], "invalidate")
                self.assertEqual(len(events), 4)
                self.assertNotIn("Get", events)
                self.assert_private_observation()

    def test_failed_missing_or_different_readback_never_acknowledges_save(self):
        for code, raw in ((1000005, self.payload), (1000002, ""), (0, "different-private-value")):
            with self.subTest(code=code, raw=bool(raw)):
                self.setUp()
                self.lua.globals().readCode = code
                self.lua.globals().raw = raw
                self.assertFalse(self.lua.eval("_OperatorConnectionStorageLogic:Save('',encoded)"))
                events = self.decode(self.lua.globals().events)
                self.assertEqual([e for e in events if e in ("Set", "invalidate", "Get")],
                                 ["Set", "invalidate", "Get"])
                self.assert_private_observation()

    def test_observation_exceptions_are_fail_open_for_read_set_and_update(self):
        for faulty in ("BeginStorageObservation", "FinishStorageObservation"):
            for expected in ("", "original-private-bytes"):
                with self.subTest(faulty=faulty, update=bool(expected)):
                    self.setUp()
                    self.lua.execute("_DiagnosticLogLogic." + faulty + "=function()error('observer-only')end")
                    self.assertTrue(self.lua.eval("_OperatorConnectionStorageLogic:Read().ok"))
                    self.lua.globals().expected = expected
                    self.assertTrue(self.lua.eval("_OperatorConnectionStorageLogic:Save(expected,encoded)"))
                    events = self.decode(self.lua.globals().events)
                    self.assertEqual([e for e in events if e in ("Set", "Update", "invalidate", "Get")],
                                     ["Get", "Update" if expected else "Set", "invalidate", "Get"])

    def test_missing_failed_and_incompatible_reads_preserve_raw_without_writes(self):
        cases = ((1000002, "", True), (1000005, self.payload, False),
                 (0, "not-json", False), (0, '{"schemaVersion":99}', False),
                 (0, '{"enabled":"true"}', False))
        for code, raw, ok in cases:
            with self.subTest(code=code, ok=ok):
                self.setUp()
                self.lua.globals().readCode = code
                self.lua.globals().raw = raw
                result = self.lua.eval("_OperatorConnectionStorageLogic:Read()")
                self.assertEqual(result.ok, ok)
                self.assertEqual(result.raw, raw)
                self.assertEqual(self.decode(self.lua.globals().events), ["begin:GetAndWait", "Get", "finish"])
                self.assert_private_observation()


if __name__ == "__main__":
    unittest.main(verbosity=2)
