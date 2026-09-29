"""Host regressions for bounded DataStorage credit observation.

These execute authored mLua helper/storage bodies through mlua_test_harness.
Native JSON, clock, and DataStorage are explicit host ports; this is not a
Maker build or a published DataStorage integration test.
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))
sys.path.insert(0, str(ROOT / "tools" / "msw" / "probes"))

from mlua_test_harness import create_harness


class StorageCreditObservationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.diag = self.h.load_class("DiagnosticLogLogic")
        self.shared = self.h.load_class("SharedStorageLogic")
        # Explicit deterministic clock port. JSON is the harness's native JSON port.
        self.lua.globals()._UtilLogic.ElapsedSeconds = 100
        self.diag.ConfigureStorageMetrics(self.diag, True)

    def snapshot(self):
        value = self.diag.StorageMetricsSnapshot(self.diag)
        http = self.lua.globals()._HttpService
        return json.loads(http.JSONEncode(http, value))

    def begin(self, site, method, values=None, requested=0, reason="", attempt=1):
        if values is None:
            values = self.lua.table()
        return self.diag.BeginStorageObservation(
            self.diag, site, method, values, requested, reason, attempt
        )

    def finish(self, token, code=0, returned=None):
        self.diag.FinishStorageObservation(self.diag, token, code, returned)

    def rows(self, values):
        return self.lua.table_from(
            [{"KeyInfo": {"Key": f"k{index}"}, "Value": value}
             for index, value in enumerate(values, start=1)],
            recursive=True,
        )

    def test_storage_value_credit_boundaries(self):
        expected = {
            0: 1, 1: 1, 3999: 1, 4000: 1,
            4001: 2, 8000: 2, 8001: 3,
        }
        for byte_count, credits in expected.items():
            with self.subTest(byte_count=byte_count):
                self.assertEqual(
                    self.diag.StorageValueCredits(self.diag, byte_count), credits
                )

    def test_tagged_batch_prices_each_value_and_list_prices_the_request(self):
        values = self.lua.table_from({"one": "A" * 4000, "two": "B" * 4001})
        token = self.begin("TAGGED_WRITE", "BatchSetByInfoAndWait", values)
        self.finish(token)
        self.assertEqual(self.snapshot()["buckets"][0]["attemptedModelCredits"], 3)
        self.diag.ConfigureStorageMetrics(self.diag, True)
        token = self.begin("TAGGED_READ", "GetPagesAndWait")
        self.finish(token)
        self.diag.ObserveStorageReadPage(self.diag, token, self.rows(["A" * 4000, "B" * 4001]), True)
        bucket = self.snapshot()["buckets"][0]
        self.assertEqual(bucket["group"], "List")
        self.assertEqual(bucket["attemptedModelCredits"], 1)
        self.assertEqual(bucket["returnedBytes"], 8001)
        self.assertEqual(bucket["observedKeys"], 2)

    def test_unicode_write_and_read_use_final_utf8_bytes(self):
        raw = "한🙂" * 572  # 7 UTF-8 bytes each; crosses one 4,000-byte boundary.
        byte_count = len(raw.encode("utf-8"))
        expected_credits = (byte_count + 3999) // 4000

        token = self.begin("SHARED_SET", "SetAndWait", self.lua.table_from({"secret": raw}))
        self.finish(token, 0)
        write_bucket = self.snapshot()["buckets"][0]
        self.assertEqual(write_bucket["writeBytes"], byte_count)
        self.assertEqual(write_bucket["attemptedModelCredits"], expected_credits)

        self.diag.ConfigureStorageMetrics(self.diag, True)
        token = self.begin("SHARED_GET", "GetAndWait")
        self.finish(token, 0, raw)
        read_bucket = self.snapshot()["buckets"][0]
        self.assertEqual(read_bucket["returnedBytes"], byte_count)
        self.assertEqual(read_bucket["attemptedModelCredits"], expected_credits)

    def test_batch_get_26_charges_first_25_then_actual_next_page_and_missing(self):
        token = self.begin("BOOTSTRAP_READ", "BatchGetAndWait", requested=26)
        self.finish(token, 0)
        self.diag.ObserveStorageReadPage(
            self.diag, token, self.rows(["x"] * 25), False
        )
        first = self.snapshot()["buckets"][0]
        self.assertEqual(first["attemptedModelCredits"], 25)
        self.assertEqual(first["requestedKeys"], 25)
        self.assertEqual(first["missingKeys"], 0)
        self.assertEqual(first["incompleteReads"], 1)

        self.diag.BeginStoragePageObservation(self.diag, token)
        self.finish(token, 0)
        self.diag.ObserveStorageReadPage(self.diag, token, self.rows([]), True)
        final = self.snapshot()["buckets"][0]
        self.assertEqual(final["pageLoads"], 1)
        self.assertEqual(final["attemptedModelCredits"], 26)
        self.assertEqual(final["requestedKeys"], 26)
        self.assertEqual(final["observedKeys"], 25)
        self.assertEqual(final["missingKeys"], 1)
        self.assertEqual(final["incompleteReads"], 0)

    def test_failed_page_load_does_not_finalize_missing_count(self):
        token = self.begin("BOOTSTRAP_READ", "BatchGetAndWait", requested=26)
        self.finish(token, 0)
        self.diag.ObserveStorageReadPage(
            self.diag, token, self.rows(["x"] * 25), False
        )
        self.diag.BeginStoragePageObservation(self.diag, token)
        self.finish(token, 1000004)
        bucket = self.snapshot()["buckets"][0]
        self.assertEqual(bucket["pageLoads"], 1)
        self.assertEqual(bucket["requestedKeys"], 26)
        self.assertEqual(bucket["observedKeys"], 25)
        self.assertEqual(bucket["missingKeys"], 0)
        self.assertEqual(bucket["incompleteReads"], 1)
        self.assertEqual(bucket["lastResultCode"], 1000004)
        self.assertEqual(bucket["lastErrorCode"], 1000004)

    def test_transact_write_includes_final_receipt_and_double_multiplier(self):
        values = self.lua.table_from({
            "domain-a-secret-id": "a" * 4000,
            "domain-b-secret-id": "b" * 4001,
            "receipt-secret-id": "영수증🙂",
        })
        receipt_bytes = len("영수증🙂".encode("utf-8"))
        token = self.begin("PLAYER_ATOMIC", "TransactSetAndWait", values)
        self.finish(token, 0)
        bucket = self.snapshot()["buckets"][0]
        expected_bytes = 4000 + 4001 + receipt_bytes
        expected_credits = 2 * (1 + 2 + 1)
        self.assertEqual(bucket["requestedKeys"], 3)
        self.assertEqual(bucket["writeBytes"], expected_bytes)
        self.assertEqual(bucket["attemptedModelCredits"], expected_credits)

    def test_snapshot_is_detached_private_bounded_and_reset_invalidates_tokens(self):
        secret_site = "profile:raw-secret-id"
        secret_reason = "reason:raw-secret-id"
        secret_value = "raw-secret-payload"
        token = self.begin(
            secret_site, "GetAndWait",
            self.lua.table_from({"secret-key": secret_value}),
            reason=secret_reason,
        )
        self.finish(token, 1000005, "raw-secret-return")
        snap = self.diag.StorageMetricsSnapshot(self.diag)
        http = self.lua.globals()._HttpService
        encoded = http.JSONEncode(http, snap)
        self.assertNotIn("raw-secret", encoded)
        first = self.snapshot()["buckets"][0]
        self.assertEqual(first["site"], "OTHER")
        self.assertEqual(first["reason"], "OTHER")
        self.assertEqual(first["lastResultCode"], 1000005)
        self.assertEqual(first["lastErrorCode"], 1000005)
        self.assertIsInstance(first["lastResultCode"], int)

        snap.buckets[1].attempts = 9999
        snap.buckets[1].errors[1] = 9999
        detached = self.snapshot()["buckets"][0]
        self.assertNotEqual(detached["attempts"], 9999)
        self.assertNotEqual(detached["errors"][0], 9999)

        old_token = self.begin("SHARED_GET", "GetAndWait")
        self.diag.ConfigureStorageMetrics(self.diag, True)
        self.finish(old_token, 0, "ignored-old-generation")
        self.assertEqual(len(self.snapshot()["buckets"]), 0)

        # Fill 128 detail buckets, then force every supported method through overflow.
        self.lua.execute("""
            local made = 0
            for site,_ in pairs(_DiagnosticLogLogic.StorageMetricSites) do
                for reason,_ in pairs(_DiagnosticLogLogic.StorageMetricReasons) do
                    if made >= 128 then break end
                    local t = _DiagnosticLogLogic:BeginStorageObservation(
                        site, 'GetAndWait', {}, 0, reason, 1)
                    _DiagnosticLogLogic:FinishStorageObservation(t, 0, '')
                    made = made + 1
                end
                if made >= 128 then break end
            end
            local methods = {
                'GetAndWait', 'BatchGetAndWait', 'GetSortedAndWait',
                'DeleteAndWait', 'BatchDeleteAndWait', 'SortableSetAndWait',
                'SetAndWait', 'BatchSetAndWait', 'SetByInfoAndWait',
                'UpdateAndWait', 'TransactSetAndWait', 'Activity', 'IncreaseAndWait'
            }
            for _,methodName in ipairs(methods) do
                local values = {}
                if methodName == 'SetAndWait' or methodName == 'BatchSetAndWait'
                    or methodName == 'SetByInfoAndWait' or methodName == 'UpdateAndWait'
                    or methodName == 'TransactSetAndWait' then
                    values = { x = 'v' }
                end
                local t = _DiagnosticLogLogic:BeginStorageObservation(
                    'unknown-site', methodName, values, 1, 'unknown-reason', 1)
                assert(t ~= nil, 'every listed supported method must remain measurable')
                _DiagnosticLogLogic:FinishStorageObservation(t, 0, '')
            end
        """)
        bounded = self.snapshot()
        self.assertLessEqual(len(bounded["buckets"]), 128)

    def install_shared_storage_port(self):
        self.diag.ConfigureStorageMetrics(self.diag, True)
        self.shared.LastKnownGood = self.lua.table()
        self.shared.FailureInjection = self.lua.table()
        self.lua.execute("""
            native_calls = { get = 0, set = 0, update = 0 }
            native = {
                GetAndWait = function(self, key)
                    native_calls.get = native_calls.get + 1
                    return 0, 'native-read-value'
                end,
                SetAndWait = function(self, key, value)
                    native_calls.set = native_calls.set + 1
                    return 0
                end,
                UpdateAndWait = function(self, key, expected, value)
                    native_calls.update = native_calls.update + 1
                    return 0, 'native-update-result'
                end
            }
            _DataStorageService = {
                GetGlobalDataStorage = function(self, name)
                    assert(name == 'test-store')
                    return native
                end
            }
            _SharedStoragePolicyCatalogLogic = {
                EnsureLoaded = function() return true end,
                GetInteger = function() return 32768 end,
                WaitBeforeCasRetry = function() end,
                GetString = function() return '' end
            }
        """)

    def test_shared_storage_integration_preserves_native_results_cache_and_observes(self):
        self.install_shared_storage_port()
        get_result = self.shared.Get(self.shared, "test-store", "secret-get-key")
        set_result = self.shared.Set(self.shared, "test-store", "secret-set-key", "set-value")
        cas_result = self.shared.CompareAndSwap(
            self.shared, "test-store", "secret-cas-key", "old-value", "new-value"
        )
        calls = self.lua.globals().native_calls
        self.assertEqual((calls.get, calls.set, calls.update), (1, 1, 1))
        self.assertTrue(get_result.ok)
        self.assertEqual(get_result.value, "native-read-value")
        self.assertTrue(set_result.ok)
        self.assertTrue(cas_result.ok)
        self.assertEqual(cas_result.value, "native-update-result")
        self.assertEqual(
            self.shared.LastKnownGood["test-store|secret-get-key"], "native-read-value"
        )
        self.assertEqual(
            self.shared.LastKnownGood["test-store|secret-set-key"], "set-value"
        )
        self.assertEqual(
            self.shared.LastKnownGood["test-store|secret-cas-key"], "new-value"
        )
        buckets = {
            (row["site"], row["methodName"]): row
            for row in self.snapshot()["buckets"]
        }
        self.assertIn(("SHARED_GET", "GetAndWait"), buckets)
        self.assertIn(("SHARED_SET", "SetAndWait"), buckets)
        self.assertIn(("SHARED_CAS", "UpdateAndWait"), buckets)

    def test_shared_storage_telemetry_exception_isolated_and_disabled_is_empty(self):
        self.install_shared_storage_port()
        self.lua.execute("""
            telemetry_calls = 0
            _DiagnosticLogLogic.BeginStorageObservation = function()
                telemetry_calls = telemetry_calls + 1
                error('telemetry-begin-failure')
            end
            _DiagnosticLogLogic.FinishStorageObservation = function()
                telemetry_calls = telemetry_calls + 1
                error('telemetry-finish-failure')
            end
        """)
        get_result = self.shared.Get(self.shared, "test-store", "throw-get")
        set_result = self.shared.Set(self.shared, "test-store", "throw-set", "value")
        cas_result = self.shared.CompareAndSwap(
            self.shared, "test-store", "throw-cas", "old", "new"
        )
        self.assertTrue(get_result.ok)
        self.assertTrue(set_result.ok)
        self.assertTrue(cas_result.ok)
        self.assertGreater(self.lua.globals().telemetry_calls, 0)
        calls = self.lua.globals().native_calls
        self.assertEqual((calls.get, calls.set, calls.update), (1, 1, 1))

        # Restore authored helper methods, disable observation, and prove native behavior remains.
        # Functions are runtime-local; reload the current harness class instead of cross-runtime assignment.
        self.h.classes.pop("DiagnosticLogLogic")
        self.diag = self.h.load_class("DiagnosticLogLogic")
        self.lua.globals()._DiagnosticLogLogic = self.diag
        self.diag.ConfigureStorageMetrics(self.diag, False)
        self.shared.LastKnownGood = self.lua.table()
        disabled_get = self.shared.Get(self.shared, "test-store", "disabled-get")
        self.assertTrue(disabled_get.ok)
        self.assertEqual(len(self.snapshot()["buckets"]), 0)

    def test_authored_report_roundtrips_through_offline_group_budget_analyzer(self):
        # Clock, instance identity and logging are explicit ports. The report body and
        # offline parser execute unchanged; this is not a platform billing measurement.
        self.lua.execute("""
            _WorldInstanceService = { WorldInstanceId = 'host-metrics-integration' }
            _DeterministicRandomLogic = { HashV1 = function() return 17 end }
            emitted = {}
            log = function(message) table.insert(emitted, message) end
        """)
        activity = self.begin("ACCOUNT_OPERATION", "Activity")
        write = self.begin("SHARED_SET", "SetAndWait", self.lua.table_from({"hidden": "x" * 4001}))
        self.lua.globals()._UtilLogic.ElapsedSeconds += 0.03125
        self.finish(write)
        read = self.begin("SHARED_GET", "GetAndWait")
        self.lua.globals()._UtilLogic.ElapsedSeconds += 0.125
        self.finish(read, returned="y" * 8001)
        self.finish(activity)
        self.lua.globals()._UtilLogic.ElapsedSeconds = 160
        self.diag.ReportStorageMetrics(self.diag)
        self.diag.ReportStorageMetrics(self.diag)
        lines = [self.lua.globals().emitted[index] for index in range(1, len(self.lua.globals().emitted) + 1)]
        result = subprocess.run(
            ["node", str(ROOT / "tools/msw/storage_credit_report.cjs"), "--users", "25"],
            input="\n".join(lines), text=True, encoding="utf-8", cwd=ROOT,
            capture_output=True, timeout=30, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertTrue(report["ok"])
        self.assertEqual(report["byGroup"]["Set"]["estimatedCredits"], 2)
        self.assertEqual(report["byGroup"]["Get"]["estimatedCredits"], 3)
        scenario = report["scenario"]
        self.assertFalse(scenario["actualPlatformBalanceKnown"])
        self.assertFalse(scenario["operationalPassClaimed"])
        self.assertIsNone(scenario["combinedGroupRateComparison"])
        groups = scenario["windowComparisons"][0]["groupComparisons"]
        self.assertEqual(groups["Set"]["assumedBudgetCreditsPerMinute"], 350)
        self.assertEqual(groups["Get"]["assumedBudgetCreditsPerMinute"], 350)
        self.assertEqual((groups["Set"]["observedEstimatedCreditsPerMinute"],
                          groups["Get"]["observedEstimatedCreditsPerMinute"]), (2, 3))
        self.assertEqual(len(report["selectedWindows"]), 1)
        self.assertTrue(report["fieldAvailability"]["latencyHistogram"])
        self.assertTrue(report["fieldAvailability"]["unverifiedChargeAttempts"])
        self.assertFalse(report["fieldAvailability"]["exactP95P99"])
        latency = report["latencyByEpoch"][0]["byGroup"]
        self.assertEqual(latency["Set"]["percentileRanges"]["p95"],
                         {"lowerMs": 10, "lowerInclusive": False, "upperMs": 50})
        self.assertEqual(latency["Get"]["percentileRanges"]["p99"],
                         {"lowerMs": 100, "lowerInclusive": False, "upperMs": 250})
        self.assertEqual(report["totals"]["calls"], 2)
        activities = report["activityByEpoch"][0]["activities"]
        self.assertEqual((len(activities), activities[0]["site"], activities[0]["elapsedMs"]),
                         (1, "ACCOUNT_OPERATION", 156.25))

    def test_activity_is_zero_credit_bounded_and_not_native_failure_billing(self):
        token = self.begin("LOGIN_TOTAL", "Activity", requested=99)
        self.lua.globals()._UtilLogic.ElapsedSeconds += 0.5
        self.finish(token, 1)
        bucket = self.snapshot()["buckets"][0]
        self.assertEqual(bucket["group"], "Observation")
        self.assertEqual((bucket["requestedKeys"], bucket["writeBytes"], bucket["attemptedModelCredits"]), (0, 0, 0))
        self.assertEqual((bucket["failures"], bucket["unverifiedChargeAttempts"]), (1, 0))
        self.assertEqual(bucket["elapsedMs"], 500)
        self.diag.ConfigureStorageMetrics(self.diag, False)
        self.assertIsNone(self.begin("LOGIN_TOTAL", "Activity"))
        self.finish(token)
        self.assertEqual(len(self.snapshot()["buckets"]), 0)

    def test_actual_stale_fallback_is_observed_without_another_native_read(self):
        self.install_shared_storage_port()
        self.shared.LastKnownGood["test-store|cached-key"] = "previous-value"
        self.lua.execute("""
            native.GetAndWait=function()
                native_calls.get=native_calls.get+1
                return 1000005,''
            end
        """)
        result = self.shared.Get(self.shared, "test-store", "cached-key")
        self.assertTrue(result.stale)
        self.assertEqual(result.value, "previous-value")
        self.assertEqual(self.lua.globals().native_calls.get, 1)
        buckets = {row["site"]: row for row in self.snapshot()["buckets"]}
        self.assertEqual(buckets["SHARED_GET"]["exhausted"], 1)
        self.assertEqual((buckets["SHARED_STALE_FALLBACK"]["attempts"],
                          buckets["SHARED_STALE_FALLBACK"]["attemptedModelCredits"]), (1, 0))


if __name__ == "__main__":
    unittest.main()
