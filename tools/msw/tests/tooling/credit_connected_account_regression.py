"""Regression checks for the connected 13-domain account/bootstrap credit probe."""
from __future__ import annotations

import sys
import unittest
import uuid
from functools import cached_property
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

import credit_connected_bootstrap_probe as probe


class CreditConnectedAccountRegression(unittest.TestCase):
    # Exact-case runs must not execute unrelated account scenarios in setUpClass.
    # Each property still executes the same real probe, once per test instance.
    @cached_property
    def base(self):
        return probe.run_probe()

    @cached_property
    def exhaustion(self):
        return probe.run_exhaustion_scenario()

    @cached_property
    def mail_enabled(self):
        return probe.run_mail_enabled_scenario()

    @cached_property
    def partial(self):
        return probe.run_partial_domain_scenario(self.base["_afterLeaveStores"])

    @cached_property
    def after_commit(self):
        return probe.run_after_commit_failure_scenario()

    @cached_property
    def dirty_all(self):
        return probe.run_dirty_all13_scenario(self.base["_afterLeaveStores"])

    @cached_property
    def engine_context(self):
        return {
            "utcMs": 62135596800000 + 1789876800000,
            "elapsedSeconds": 100,
            "guidNamespace": str(uuid.UUID("1f2d15d3-a6d1-4d98-9f8a-4b1ebd892f77")),
            "guidCounter": 0,
        }

    @cached_property
    def dispatch_handoff(self):
        return probe.run_dispatch_handoff_scenario(engine_context=self.engine_context)

    def test_readiness_first_login_four_hooks_leave_and_cold_are_actual_and_exact(self):
        first = self.base["firstLogin"]
        cold = self.base["coldLogin"]
        self.assertTrue(first["projectReadinessReady"])
        self.assertEqual("OK", first["projectReadinessCode"])
        self.assertTrue(first["contentValidation"]["ok"])
        self.assertEqual("OK", first["contentValidation"]["code"])
        self.assertGreater(first["contentValidation"]["dataSetCount"], 0)
        self.assertEqual(13, first["registeredDomainCount"])
        self.assertEqual(13, first["hydratedDomainCount"])
        self.assertEqual(13, first["preHookDomainCount"])
        self.assertEqual(4, first["loginHookCount"])
        self.assertTrue(first["requestReady"])
        self.assertFalse(first["generalMailEnabled"])
        self.assertIn("LOGIN_FACT", first["storage"]["byPhase"])
        self.assertGreater(first["storage"]["byPhase"]["LOGIN_FACT"]["Set"], 0)
        self.assertTrue(cold["requestReady"])
        self.assertEqual(13, cold["hydratedDomainCount"])
        self.assertEqual(4, cold["loginHookCount"])
        self.assertTrue(all(self.base["sameStoredDomainBytesOnColdLogin"].values()))
        self.assertEqual(0, cold["storage"]["byPhase"].get("BOOTSTRAP_COMMIT", {}).get("nativeCalls", 0))
        self.assertIn("FindRow(string columnName,string value)",
                      self.base["nativeUserDataSetPortContract"]["FindRow"])
        self.assertIn("index_1based", self.base["nativeUserDataSetPortContract"]["GetRow"])
        self.assertIn("GetItem(string columnName)", self.base["nativeUserDataSetPortContract"]["GetItem"])

    def test_mail_enabled_native_document_is_separate_and_same_day_is_idempotent(self):
        scenario = self.mail_enabled
        first = scenario["firstLogin"]
        cold = scenario["coldLogin"]
        self.assertTrue(first["generalMailEnabled"])
        self.assertTrue(cold["generalMailEnabled"])
        self.assertEqual(1, scenario["welcomeMailCount"])
        self.assertEqual(1, scenario["attendanceCount"])
        self.assertEqual(0, scenario["sameDayDuplicateMail"])
        self.assertEqual(0, scenario["sameDayDuplicateAttendance"])
        self.assertEqual(0, scenario["sameDayExtraGold"])
        self.assertGreater(scenario["leaveStorage"]["totals"]["Set"], 0)
        self.assertFalse(cold["dirtyAfterLogin"])
        flags = (ROOT / "RootDesk/MyDesk/Data/Catalogs/OperationalFlagData.csv").read_text(encoding="utf-8-sig")
        self.assertIn("GENERAL_MAIL_ENABLED,boolean,false,true,true", flags)
        source = (ROOT / "tools/msw/probes/credit_connected_bootstrap_probe.py").read_text(encoding="utf-8")
        compact = source.replace(" ", "")
        self.assertNotIn("_OperationalFlagLogic.IsFeatureEnabled=function", compact)
        self.assertNotIn("OverrideAuthority=function", compact)

    def test_storage_exhaustion_1000005_is_terminal_without_retry_or_success(self):
        scenario = self.exhaustion
        login = scenario["login"]
        self.assertFalse(login["requestReady"])
        self.assertFalse(login["loadSucceeded"])
        self.assertEqual(1, login["loadAttempt"])
        self.assertEqual(0, login["loadRetryTimerId"])
        self.assertEqual(0, login["oneShotTimerCount"])
        self.assertEqual("BATCH_GET_1000005", login["terminalReason"])
        self.assertEqual(1, login["kickCount"])
        self.assertFalse(scenario["retryScheduled"])
        self.assertTrue(scenario["profileStoreUnchanged"])
        self.assertEqual([], scenario["successfulStorageWrites"])

    def test_partial_thirteen_domain_account_is_rejected_without_overwrite(self):
        scenario = self.partial
        login = scenario["login"]
        self.assertFalse(login["requestReady"])
        self.assertFalse(login["loadSucceeded"])
        self.assertEqual("ACCOUNT_DOMAIN_MISSING_RECOVERY_REQUIRED", login["terminalReason"])
        self.assertEqual(12, len(login["persistedDomains"]))
        self.assertTrue(scenario["profileUnchanged"])
        self.assertEqual(0, scenario["userWriteCalls"])

    def test_failed_after_commit_bootstrap_cold_loads_exact_committed_state(self):
        scenario = self.after_commit
        failed = scenario["failedLogin"]
        cold = scenario["coldLogin"]
        self.assertFalse(failed["requestReady"])
        self.assertFalse(failed["loadSucceeded"])
        self.assertTrue(failed["unsafeSession"])
        self.assertEqual("BOOTSTRAP_WRITE_1000004", failed["terminalReason"])
        self.assertEqual(13, scenario["committedDomainCount"])
        self.assertTrue(scenario["coldPreHookExact"])
        self.assertEqual(0, scenario["coldBootstrapWriteCalls"])
        self.assertTrue(cold["requestReady"])
        self.assertEqual(13, cold["preHookDomainCount"])

    def test_periodic_and_leave_dirty_save_all_thirteen_domains_exactly_once(self):
        scenario = self.dirty_all
        self.assertEqual(13, scenario["domainCount"])
        self.assertTrue(scenario["periodicExact"])
        self.assertTrue(scenario["leaveExact"])
        periodic = scenario["periodicStorage"]
        leave = scenario["leaveStorage"]
        self.assertEqual(1, periodic["totals"]["nativeCalls"])
        self.assertEqual(1, leave["totals"]["nativeCalls"])
        self.assertGreater(periodic["totals"]["Set"], 0)
        self.assertGreater(leave["totals"]["Set"], 0)
        self.assertEqual(periodic["totals"]["Set"], leave["totals"]["Set"])

    def test_first_login_normal_dirty_flush_exports_exact_dispatch_account_and_engine_context(self):
        scenario = self.dispatch_handoff
        self.assertEqual(13, scenario["domainCount"])
        self.assertEqual(["ActiveRun", "Characters", "GeneralMail", "Inventory", "League",
                          "PendingJobs", "PlayerCore", "QuestProgress", "RunHistory", "Squads"],
                         scenario["bootstrapMissingOnlyKeys"])
        # LOGIN_FACT currently commits Quest/Achievement/Outbox through the actual
        # persistence UoW before the hook returns, so the final normal dirty flush
        # is intentionally a zero-I/O guard rather than a fabricated dirty write.
        self.assertEqual([], scenario["dirtyKeysBeforeFlush"])
        self.assertTrue(scenario["logicalStoredEquivalent"])
        self.assertTrue(scenario["requestReadyAfterFlush"])
        self.assertFalse(scenario["login"]["generalMailEnabled"])
        for write_keys in scenario["loginFactWriteKeys"]:
            self.assertEqual(["QuestProgress"], [key for key in write_keys
                                                 if not key.startswith("opsjournal:")])
            self.assertEqual(1, sum(key.startswith("opsjournal:") for key in write_keys))
        self.assertEqual(2, len(scenario["loginFactWriteKeys"]))
        self.assertEqual(8, scenario["loginFactStorage"]["totals"]["Set"])
        self.assertEqual(0, scenario["normalFlushStorage"]["totals"]["nativeCalls"])
        self.assertEqual(0, scenario["normalFlushStorage"]["totals"]["Set"])
        self.assertEqual(set(scenario["bootstrapMissingOnlyKeys"]), set(scenario["_stored"]))
        self.assertEqual(set(scenario["_logical"]),
                         set(probe._expand_profile_store(scenario["_case"], scenario["_stored"])))
        self.assertEqual(scenario["_preDispatchAccount"], {
            "logical": scenario["_logical"], "stored": scenario["_stored"]})
        self.assertIs(scenario["_engineContext"], self.engine_context)
        self.assertGreater(self.engine_context["guidCounter"], 0)
        self.assertGreaterEqual(self.engine_context["utcMs"], 62135596800000 + 1789876800000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
