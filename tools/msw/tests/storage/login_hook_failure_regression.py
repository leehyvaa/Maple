"""Actual login-hook orchestration and attendance atomic-save failure regression.

Runs authored mLua through the Lua 5.4 host harness. Native storage, timer,
clock and catalog/codec boundaries are explicit doubles; this does not verify
Maker build, published kicks or real disconnect ordering.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class LoginHookFailureRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class("AccountLoginHookRegistryLogic")
        cls.h.load_class("PlayerDBManagerComponent", {
            "SupportFinalizeBootstrapSuccess", "EnsureAutosaveTimer",
            "SaveDomainsAtomicAndWait", "BlockUnsafeSaves", "FailLoad",
            "HandleTerminalLoadFailure",
        })
        cls.h.load_class("PlayerSaveCoordinatorComponent")
        cls.h.load_class("GameplayFactOutboxLogic", {
            "Stage", "Append", "Drain", "OnAccountLogin",
        })
        cls.h.load_class("PlayerGameplayFactOutboxComponent")
        cls.h.load_class("MasterDataValueLogic", {
            "CopyValue", "CopyJsonSafe", "ContainsEveryKey",
        })
        cls.h.load_class("PersistenceBootstrapWriteBatchLogic", {
            "EvaluateLoginWriteBudget", "ReportLoginWriteBudget",
        })
        cls.h.load_class("ArchitectureContractFixtureLogic", {"VerifyLoginHooks"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(
            encoding="utf-8-sig", newline=""
        ) as rows:
            cls.descriptors = {
                row["domainKey"]: {
                    "componentType": row["componentType"],
                    "maxBytes": int(row["maxBytes"]),
                    "warnBytes": int(row["warnBytes"]),
                }
                for row in csv.DictReader(rows) if row["enabled"] == "true"
            }

    def setUp(self):
        self.lua.globals().test_descriptors = self.lua.table_from(
            self.descriptors, recursive=True
        )
        self.lua.execute("""
            security_error_logs, test_logs, hook_order = {}, {}, {}
            function log(message) table.insert(test_logs, tostring(message)) end
            function log_error(message)
                table.insert(security_error_logs, tostring(message))
                table.insert(test_logs, tostring(message))
            end
            function log_warning(message) table.insert(test_logs, tostring(message)) end
            function isvalid(value) return value ~= nil and value.destroyed ~= true end
            _UtcSchedulePolicyLogic = {
                NowUtcMs = function() return 86400000 end,
                GetGameDayIndex = function() return 1 end,
                GetCycleStartUtcMs = function() return 86400000 end
            }
            Environment = {
                IsPublishedPlay = function() return true end,
                IsMakerPlay = function() return true end
            }
            kicked = 0
            KickReason = { WorldError = "WorldError" }
            _UserService = { KickUser = function(self, id, reason)
                assert(id == "login-test-user" and reason == KickReason.WorldError)
                kicked = kicked + 1
            end }
            timer_calls, timers_cleared = 0, {}
            _TimerService = {
                SetTimerRepeat = function(self, callback, interval, delay)
                    assert(interval == 300 and delay == 300)
                    timer_calls = timer_calls + 1
                    return 100 + timer_calls
                end,
                SetTimerOnce = function() error("unexpected load retry") end,
                ClearTimer = function(self, id) table.insert(timers_cleared, id) end
            }
            _PersistenceRuntimePolicyCatalogLogic.GetAutosaveIntervalSeconds = function() return 300 end
            _PersistenceRuntimePolicyCatalogLogic.GetLoadRetryMaxAttempts = function() return 3 end
            _PersistenceRuntimePolicyCatalogLogic.GetLoadRetryDelaySeconds = function() return 1 end
            _PersistenceDomainRegistryLogic.GameplayFactOutboxKey = "GameplayFactOutbox"
            _PersistenceDomainRegistryLogic.GetStorageKeys = function()
                return {"GameplayFactOutbox"}
            end
            _PersistenceDomainRegistryLogic.GetDescriptor = function(self, key)
                return test_descriptors[key]
            end
            -- The outbox is PASS_THROUGH in the authored descriptor CSV.
            -- Other domain codecs are outside this bootstrap failure test.
            _PersistenceDomainRegistryLogic.CollectPayloadsResult = function(self, entity, keys)
                assert(#keys == 1 and keys[1] == "GameplayFactOutbox")
                return {ok=true, values={GameplayFactOutbox=outbox.PayloadJson}}
            end
            coordinator = setmetatable({
                WriteInProgress=false, OperationInProgress=false, Closing=false
            }, {__index=_PlayerSaveCoordinatorComponent})
            manager = setmetatable({
                RequestReady=false, LoadComplete=false, LoadSucceeded=false,
                IsLoading=true, LoadAttempt=1, AutosaveTimerId=0,
                LoginBootstrapWriteCalls=0, LoginReconcileWriteCalls=0
            }, {__index=_PlayerDBManagerComponent})
            outbox = setmetatable({}, {__index=_PlayerGameplayFactOutboxComponent})
            owner = {
                PlayerComponent={UserId="login-test-user", ProfileCode="login-test-profile"},
                GetComponent=function(self, name)
                    return components[name]
                end
            }
            components = {
                ["script.PlayerDBManagerComponent"]=manager,
                ["script.PlayerSaveCoordinatorComponent"]=coordinator,
                ["script.PlayerGameplayFactOutboxComponent"]=outbox,
                ["script.CharacterDataComponent"]={
                    ReconcileRunLocks=function() return {changed=false} end
                },
                ["script.PlayerRunStateComponent"]={GetData=function() return {} end},
                ["script.PlayerAchievementProgressComponent"]={
                    GetData=function() return {lastAttendanceDay=-1} end
                }
            }
            manager.Entity, coordinator.Entity, outbox.Entity = owner, owner, owner
            outbox:Hydrate(outbox:BuildDefaultPayload())
            writes, storage_code, incomplete_ack = 0, 0, false
            _DataStorageService = { GetUserDataStorage = function(self, profile)
                assert(profile == "login-test-profile")
                return { TransactSetAndWait = function(self, values)
                    writes = writes + 1
                    assert(values.GameplayFactOutbox ~= nil)
                    if storage_code ~= 0 then return storage_code, nil end
                    return 0, incomplete_ack and {} or {"GameplayFactOutbox"}
                end }
            end }
            registry = _AccountLoginHookRegistryLogic
            registry.Hooks = {}
            registry.RequiredHookIds = {"LOGIN_FACT", "WELCOME_MAIL", "GLOBAL_MAIL", "PERSONAL_MAIL"}
            registry:RegisterOrdered("LOGIN_FACT", 100, function(entity)
                table.insert(hook_order, "LOGIN_FACT")
                assert(not manager.RequestReady, "bootstrap hooks must run before request readiness")
                _GameplayFactOutboxLogic:OnAccountLogin(entity)
            end)
            for index, id in ipairs({"WELCOME_MAIL", "GLOBAL_MAIL", "PERSONAL_MAIL"}) do
                registry:RegisterOrdered(id, (index + 1) * 100, function()
                    table.insert(hook_order, id)
                end)
            end
            function finish_login()
                manager:SupportFinalizeBootstrapSuccess({"GameplayFactOutbox"}, 0, {changedCount=0})
            end
            function assert_terminal(reason)
                assert(not manager.RequestReady, "terminal login reopened RequestReady")
                assert(not manager.LoadComplete and not manager.LoadSucceeded)
                assert(not manager.IsLoading and manager.AutosaveTimerId == 0)
                assert(timer_calls == 0, "terminal login installed an autosave")
                assert(kicked == 1, "terminal failure must be handled exactly once")
                assert(not table.concat(test_logs, "|"):find("DE-PH3 LOAD_OK", 1, true))
                assert(not table.concat(test_logs, "|"):find("LOGIN_HOOKS_DONE", 1, true))
                local terminal_count = 0
                for _, message in ipairs(security_error_logs) do
                    if message:find("DE-PH3 LOAD_TERMINAL", 1, true) then
                        terminal_count = terminal_count + 1
                        assert(message == "DE-PH3 LOAD_TERMINAL reason=" .. reason, message)
                    end
                end
                assert(terminal_count == 1)
            end
        """)

    def test_attendance_atomic_failure_stops_following_hooks_and_preserves_reason(self):
        self.lua.execute("""
            storage_code = 1000001
            finish_login()
            assert_terminal("ATOMIC_COMMIT_UNCERTAIN")
            assert(writes == 1 and table.concat(hook_order, ",") == "LOGIN_FACT")
            assert(not coordinator.WriteInProgress and coordinator:IsDirty())
            assert(outbox:GetData().pending["login:login-test-user:day:1"] ~= nil)
        """)

    def test_incomplete_atomic_ack_is_also_terminal(self):
        self.lua.execute("""
            incomplete_ack = true
            finish_login()
            assert_terminal("ATOMIC_COMMIT_UNCERTAIN")
            assert(writes == 1 and #hook_order == 1)
        """)

    def test_success_keeps_order_and_opens_readiness_after_hooks(self):
        self.lua.execute("""
            finish_login()
            assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
            assert(not manager.IsLoading and timer_calls == 1 and manager.AutosaveTimerId == 101)
            assert(kicked == 0 and writes == 1 and not coordinator:IsDirty())
            assert(table.concat(hook_order, ",") == "LOGIN_FACT,WELCOME_MAIL,GLOBAL_MAIL,PERSONAL_MAIL")
            assert(#security_error_logs == 0)
            assert(table.concat(test_logs, "|"):find("DE-PH3 LOAD_OK", 1, true))
        """)

    def test_last_hook_failure_cannot_report_success(self):
        self.lua.execute("""
            registry:RegisterOrdered("PERSONAL_MAIL", 400, function(entity)
                table.insert(hook_order, "PERSONAL_MAIL")
                manager:BlockUnsafeSaves("LAST_HOOK_UNCERTAIN")
            end)
            finish_login()
            assert_terminal("LAST_HOOK_UNCERTAIN")
            assert(#hook_order == 4 and writes == 1)
        """)

    def test_hook_exception_is_terminal_and_skips_following_side_effects(self):
        self.lua.execute("""
            registry:RegisterOrdered("WELCOME_MAIL", 200, function()
                table.insert(hook_order, "WELCOME_MAIL")
                error("injected login hook failure")
            end)
            finish_login()
            assert_terminal("LOGIN_HOOK_FAILED")
            assert(table.concat(hook_order, ",") == "LOGIN_FACT,WELCOME_MAIL")
        """)

    def test_exception_after_storage_block_keeps_original_terminal_reason(self):
        self.lua.execute("""
            registry:RegisterOrdered("WELCOME_MAIL", 200, function()
                table.insert(hook_order, "WELCOME_MAIL")
                manager:BlockUnsafeSaves("ORIGINAL_UNCERTAIN")
                error("exception after terminal storage failure")
            end)
            finish_login()
            assert_terminal("ORIGINAL_UNCERTAIN")
            assert(#hook_order == 2)
        """)

    def test_missing_required_hook_fails_before_any_side_effect(self):
        self.lua.execute("""
            registry.Hooks.PERSONAL_MAIL = nil
            finish_login()
            assert_terminal("LOGIN_HOOK_FAILED")
            assert(#hook_order == 0 and writes == 0)
        """)

    def test_missing_or_false_continuation_gate_runs_no_hooks(self):
        self.lua.execute("""
            assert(not registry:RunLogin(owner))
            assert(not registry:RunLogin(owner, function() return false end))
            assert(#hook_order == 0 and writes == 0 and timer_calls == 0)
        """)

    def test_destroyed_owner_during_hook_stops_bootstrap_continuation(self):
        self.lua.execute("""
            registry:RegisterOrdered("WELCOME_MAIL", 200, function()
                table.insert(hook_order, "WELCOME_MAIL")
                owner.destroyed = true
            end)
            finish_login()
            assert(#hook_order == 2 and timer_calls == 0 and kicked == 0)
            assert(not manager.RequestReady)
            assert(not table.concat(test_logs, "|"):find("DE-PH3 LOAD_OK", 1, true))
        """)

    def test_destroyed_manager_during_hook_stops_bootstrap_continuation(self):
        self.lua.execute("""
            registry:RegisterOrdered("WELCOME_MAIL", 200, function()
                table.insert(hook_order, "WELCOME_MAIL")
                manager.destroyed = true
            end)
            finish_login()
            assert(#hook_order == 2 and timer_calls == 0 and kicked == 0)
            assert(not manager.RequestReady)
            assert(not table.concat(test_logs, "|"):find("DE-PH3 LOAD_OK", 1, true))
        """)

    def test_authored_fixture_keeps_order_replacement_and_registry_restoration(self):
        self.lua.execute("""
            local saved = registry.Hooks
            local result = _ArchitectureContractFixtureLogic:VerifyLoginHooks(owner)
            assert(result.ok and result.callbacks == 6 and result.storageCalls == 0)
            assert(registry.Hooks == saved and writes == 0)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)

