"""Authored bootstrap/retry methods with explicit storage, pages and timer doubles.

This is a host Lua regression, not a Maker build or DataStorage integration test.
"""
import csv
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class BootstrapLoadRetryRegressionTests(unittest.TestCase):
    def make_case(self, owner="current", stage="initial", code=1000004,
                  attempt=0, delay=None, timer_id=41):
        harness = create_harness()
        lua = harness.lua
        harness.load_class("MasterDataValueLogic", {"ReadStoragePages"})
        harness.load_class("PersistenceBootstrapWriteBatchLogic")
        harness.load_class("PlayerDBManagerComponent", {
            "LoadAndBootstrap", "LoadBootstrapStoragePayloads", "GetStorageKeys",
            "GetLegacyStorageKeys", "FailLoad", "HandleTerminalLoadFailure",
        })
        catalogs = ROOT / "RootDesk" / "MyDesk" / "Data" / "Catalogs"
        with (catalogs / "PersistenceDomainData.csv").open(encoding="utf-8-sig", newline="") as src:
            domains = sorted((row for row in csv.DictReader(src) if row["enabled"] == "true"),
                             key=lambda row: int(row["sortOrder"]))
        with (catalogs / "PersistenceRuntimePolicyData.csv").open(encoding="utf-8-sig", newline="") as src:
            policy = {row["policyKey"]: int(row["numberValue"]) for row in csv.DictReader(src)
                      if row["enabled"] == "true"}
        if delay is not None:
            policy["LOAD_RETRY_DELAY_SECONDS"] = delay
        lua.globals().test_keys = lua.table_from([row["domainKey"] for row in domains])
        lua.globals().test_legacy_keys = lua.table_from(
            [row["domainKey"] for row in domains if row["legacy"] == "true"])
        lua.globals().test_policy = lua.table_from(policy)
        lua.globals().test_owner = owner
        lua.globals().test_stage = stage
        lua.globals().test_code = code
        lua.globals().test_timer_id = timer_id
        lua.execute("""
            test_reads = {}
            test_timers = {}
            test_catalog_ready = true
            _ProjectReadinessLogic = { EnsureReady = function() return test_catalog_ready end }
            _PersistenceDomainRegistryLogic.GetStorageKeys = function() return test_keys end
            _PersistenceDomainRegistryLogic.GetLegacyStorageKeys = function() return test_legacy_keys end
            _PersistenceRuntimePolicyCatalogLogic.GetInteger = function(self, key) return test_policy[key] end
            _StorageRetryBackoffLogic = { SpreadDelaySeconds = function(self, attempt, delay, low, high)
                assert(low == test_policy.LOAD_RETRY_JITTER_MAX_MS and low == high)
                return delay + 0.25
            end }
            _TimerService = { SetTimerOnce = function(self, callback, delay)
                table.insert(test_timers, { callback = callback, delay = delay })
                return test_timer_id
            end }
            local function storage(owner)
                return { BatchGetAndWait = function(self, keys)
                    assert(#keys == #test_keys)
                    for i, key in ipairs(test_keys) do assert(keys[i] == key) end
                    table.insert(test_reads, owner)
                    local fail = owner == test_owner
                    if fail and test_stage == 'initial' then return test_code, nil end
                    return 0, {
                        IsLastPage = not (fail and test_stage == 'page'),
                        GetCurrentPageDatas = function() return {} end,
                        LoadNextPageAndWait = function() return test_code end,
                        MoveToNextPageAndWait = function() error('must not move after failed page load') end
                    }
                end }
            end
            _DataStorageService = { GetUserDataStorage = function(self, id)
                assert(id == 'stable-profile' or id == 'legacy-user')
                return storage(id == 'stable-profile' and 'current' or 'legacy')
            end }
            test_manager = _PlayerDBManagerComponent
            test_manager.Entity = { PlayerComponent = { ProfileCode = 'stable-profile', UserId = 'legacy-user' } }
        """)
        lua.globals().test_manager.LoadAttempt = attempt
        return lua

    def assert_failed_state(self, lua):
        manager = lua.globals().test_manager
        for field in ("RequestReady", "IsLoading", "LoadComplete", "LoadSucceeded"):
            self.assertFalse(manager[field], field)

    def terminal_logs(self, lua):
        return [value for _, value in lua.globals().security_error_logs.items()
                if "LOAD_TERMINAL" in value]

    def test_timeout_retries_both_storage_addresses_and_page_stages(self):
        for owner in ("current", "legacy"):
            for stage in ("initial", "page"):
                with self.subTest(owner=owner, stage=stage):
                    lua = self.make_case(owner, stage)
                    lua.execute("test_manager:LoadAndBootstrap()")
                    self.assert_failed_state(lua)
                    self.assertEqual(len(lua.globals().test_reads), 1 if owner == "current" else 2)
                    self.assertEqual(len(lua.globals().test_timers), 1)
                    self.assertEqual(lua.globals().test_manager.LoadRetryTimerId, 41)
                    self.assertEqual(lua.globals().test_timers[1].delay, 2.25)
                    self.assertEqual(self.terminal_logs(lua), [])

    def test_resource_exhaustion_never_retries(self):
        for owner in ("current", "legacy"):
            for stage in ("initial", "page"):
                with self.subTest(owner=owner, stage=stage):
                    lua = self.make_case(owner, stage, code=1000005)
                    lua.execute("test_manager:LoadAndBootstrap()")
                    self.assert_failed_state(lua)
                    self.assertEqual(len(lua.globals().test_timers), 0)
                    self.assertEqual(len(self.terminal_logs(lua)), 1)
                    self.assertIn("1000005", self.terminal_logs(lua)[0])

    def test_attempt_limit_and_disabled_delay_remain_terminal(self):
        for owner in ("current", "legacy"):
            for options in ({"attempt": 2}, {"delay": 0}):
                with self.subTest(owner=owner, options=options):
                    lua = self.make_case(owner, **options)
                    lua.execute("test_manager:LoadAndBootstrap()")
                    self.assert_failed_state(lua)
                    self.assertEqual(len(lua.globals().test_timers), 0)
                    self.assertEqual(len(self.terminal_logs(lua)), 1)

    def test_timer_reservation_failure_is_terminal(self):
        for owner in ("current", "legacy"):
            with self.subTest(owner=owner):
                lua = self.make_case(owner, timer_id=0)
                lua.execute("test_manager:LoadAndBootstrap()")
                self.assertEqual(len(lua.globals().test_timers), 1)
                self.assertEqual(lua.globals().test_manager.LoadRetryTimerId, 0)
                self.assertEqual(len(self.terminal_logs(lua)), 1)
                self.assertTrue(self.terminal_logs(lua)[0].endswith("1000004_TIMER"))

    def test_non_read_errors_do_not_retry(self):
        for reason in ("PARTIAL_LEGACY_PROFILE_4", "LEGACY_USERID_PROFILE_PARTIAL",
                       "PAYLOAD_DECODE_PlayerCore_INVALID", "BOOTSTRAP_WRITE_1000004"):
            with self.subTest(reason=reason):
                lua = self.make_case()
                manager = lua.globals().test_manager
                manager.FailLoad(manager, reason)
                self.assert_failed_state(lua)
                self.assertEqual(len(lua.globals().test_timers), 0)
                self.assertEqual(self.terminal_logs(lua), ["DE-PH3 LOAD_TERMINAL reason=" + reason])

    def test_retry_callback_clears_id_and_reenters_authored_bootstrap(self):
        for owner in ("current", "legacy"):
            with self.subTest(owner=owner):
                lua = self.make_case(owner, attempt=1)
                lua.execute("test_manager:LoadAndBootstrap()")
                self.assertEqual(len(lua.globals().test_timers), 1)
                lua.execute("test_catalog_ready = false; test_timers[1].callback()")
                self.assert_failed_state(lua)
                self.assertEqual(lua.globals().test_manager.LoadRetryTimerId, 0)
                self.assertEqual(lua.globals().test_manager.LoadAttempt, 3)
                self.assertEqual(len(lua.globals().test_timers), 1)
                self.assertEqual(self.terminal_logs(lua),
                                 ["DE-PH3 LOAD_TERMINAL reason=CATALOG_NOT_READY"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
