"""Actual login hooks, deferred attendance and required atomic-save failures.

Runs authored mLua through the Lua 5.4 host harness. Native storage, timer,
clock and catalog/codec boundaries are explicit doubles; this does not verify
Maker build, published kicks or real disconnect ordering.
"""
import csv
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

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
        cls.h.load_class("ObjectiveProgressPayloadPolicyLogic")
        cls.lua = cls.h.lua
        cls.h.load_class("PersistenceCompositionLogic", {"InstallLoadIsolationPorts", "InstallResilienceRecoveryPorts"})
        cls.lua.execute('_PersistenceCompositionLogic:InstallLoadIsolationPorts();_PersistenceCompositionLogic:InstallResilienceRecoveryPorts()')
        cls.h.load_class("AccountLoginHookRegistryLogic")
        cls.h.load_class("PlayerDBManagerComponent", {
            "SupportFinalizeBootstrapSuccess", "EnsureAutosaveTimer",
            "SaveDomainsAtomicAndWait", "BlockUnsafeSaves", "FailLoad",
            "HandleTerminalLoadFailure", "CapturePersistenceFailure",
            "MarkDomainsDirty", "HoldUnconfirmedWrite", "ResumeConfirmedWriteRecovery",
        })
        cls.h.load_class("LiveOpsJournalStorageLogic")
        cls.h.load_class("PersistenceWriteRecoveryLogic")
        cls.h.load_class("PersistenceRecoveryStepLogic")
        cls.h.load_class("OperatorOperationReceiptLogic", {"Normalize"})
        cls.h.load_class("PlayerSaveCoordinatorComponent")
        cls.h.load_class("GameplayFactOutboxLogic", {
            "Stage", "Append", "Drain", "PrepareDrain", "OnAccountLogin", "CheckOnlineAttendance",
        })
        cls.h.load_class("PlayerGameplayFactOutboxComponent")
        cls.h.load_class("MasterDataValueLogic", {
            "CopyValue", "CopyJsonSafe", "ContainsEveryKey",
        })
        cls.h.load_class("PersistenceBootstrapWriteBatchLogic", {
            "EvaluateLoginWriteBudget", "ReportLoginWriteBudget",
            "EvaluateAutosaveWriteBudget", "ReportAutosaveWriteBudget",
        })
        cls.h.load_class("ArchitectureContractFixtureLogic", {"VerifyLoginHooks"})
        cls.h.load_class("LeagueSeasonRewardDomainLogic", {"ResolveMilestones"})
        cls.h.load_class("OperationalFlagBridgeValidatorLogic", {"IsFeatureEnabled"})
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
            _UtilLogic.ElapsedSeconds = 0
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
            timer_calls, exploration_timer_calls, timers_cleared = 0, 0, {}
            _TimerService = {
                SetTimerRepeat = function(self, callback, interval, delay)
                    if interval == 30 then
                        assert(delay == 30)
                        exploration_timer_calls = exploration_timer_calls + 1
                        return 42
                    end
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
                _T={}, WriteInProgress=false, OperationInProgress=false, Closing=false
            }, {__index=_PlayerSaveCoordinatorComponent})
            manager = setmetatable({
                _T={},
                RequestReady=false, LoadComplete=false, LoadSucceeded=false,
                IsLoading=true, LoadAttempt=1, AutosaveTimerId=0,
                LoginBootstrapWriteCalls=0, LoginReconcileWriteCalls=0
            }, {__index=_PlayerDBManagerComponent})
            outbox = setmetatable({_T={}}, {__index=_PlayerGameplayFactOutboxComponent})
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
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Tag=tag}end
            writes, storage_code, incomplete_ack = 0, 0, false
            _DataStorageService = { GetUserDataStorage = function(self, profile)
                assert(profile == "login-test-profile")
                return { TransactSetByInfoAndWait = function(self, tagged)
                    local values,infos={},{}
                    for key,raw in pairs(tagged)do values[key.Key]=raw;table.insert(infos,key)end
                    writes = writes + 1
                    assert(values.GameplayFactOutbox ~= nil)
                    if storage_code ~= 0 then return storage_code, nil end
                    return 0, incomplete_ack and {} or infos
                end }
            end }
            registry = _AccountLoginHookRegistryLogic
            registry.Hooks = {}
            registry.RequiredHookIds = {"LOGIN_FACT", "MAILBOX_MAINTENANCE", "GLOBAL_MAIL", "PERSONAL_MAIL"}
            registry:RegisterOrdered("LOGIN_FACT", 100, function(entity)
                table.insert(hook_order, "LOGIN_FACT")
                assert(not manager.RequestReady, "bootstrap hooks must run before request readiness")
                _GameplayFactOutboxLogic:OnAccountLogin(entity)
            end)
            for index, id in ipairs({"MAILBOX_MAINTENANCE", "GLOBAL_MAIL", "PERSONAL_MAIL"}) do
                registry:RegisterOrdered(id, (index + 1) * 100, function()
                    table.insert(hook_order, id)
                end)
            end
            function finish_login()
                manager:SupportFinalizeBootstrapSuccess({"GameplayFactOutbox"}, 0, {changedCount=0})
            end
            function require_login_commit()
                registry:RegisterOrdered("LOGIN_FACT", 100, function(entity)
                    table.insert(hook_order, "LOGIN_FACT")
                    assert(not manager.RequestReady)
                    _GameplayFactOutboxLogic:OnAccountLogin(entity)
                    -- Ordinary attendance is deferred. A required business commit still
                    -- uses the real atomic boundary and must stop bootstrap on uncertainty.
                    manager:SaveDomainsAtomicAndWait({"GameplayFactOutbox"}, "REQUIRED_LOGIN_TRANSACTION")
                end)
            end
            function assert_protected_load(reason)
                assert(not manager.RequestReady and not manager.LoadComplete and not manager.LoadSucceeded)
                assert(not manager.IsLoading and manager.AutosaveTimerId == 0 and timer_calls == 0)
                assert(kicked == 0 and manager._T.protectedShell == true)
                assert(manager._T.protectedShellReason == reason)
                assert(not table.concat(test_logs, "|"):find("DE-PH3 LOAD_OK", 1, true))
            end
            function assert_scoped_pending(reason)
                assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
                assert(not manager.IsLoading and timer_calls == 1 and kicked == 0)
                assert(coordinator._T.isolatedDomains.GameplayFactOutbox == reason)
                assert(coordinator._T.isolatedDomains.GeneralMail == nil)
                assert(not coordinator.WriteInProgress and coordinator:IsDirty())
            end
        """)

    def test_required_atomic_failure_isolates_fact_and_keeps_independent_login_hooks(self):
        self.lua.execute("""
            storage_code = 1000001
            require_login_commit()
            finish_login()
            assert_scoped_pending("ATOMIC_COMMIT_UNCERTAIN")
            assert(writes == 1 and table.concat(hook_order, ",") == "LOGIN_FACT,MAILBOX_MAINTENANCE,GLOBAL_MAIL,PERSONAL_MAIL")
            assert(not coordinator.WriteInProgress and coordinator:IsDirty())
            assert(outbox:GetData().pending["login:login-test-user:day:1"] ~= nil)
        """)

    def test_incomplete_atomic_ack_keeps_play_and_fact_barrier(self):
        self.lua.execute("""
            incomplete_ack = true
            require_login_commit()
            finish_login()
            assert_scoped_pending("ATOMIC_COMMIT_UNCERTAIN")
            assert(writes == 1 and #hook_order == 4)
        """)

    def test_success_keeps_order_and_opens_readiness_after_hooks(self):
        self.lua.execute("""
            finish_login()
            assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded)
            assert(not manager.IsLoading and timer_calls == 1 and manager.AutosaveTimerId == 101)
            assert(kicked == 0 and writes == 0 and coordinator:IsDirty())
            assert(outbox:GetData().pending["login:login-test-user:day:1"] ~= nil)
            assert(table.concat(hook_order, ",") == "LOGIN_FACT,MAILBOX_MAINTENANCE,GLOBAL_MAIL,PERSONAL_MAIL")
            assert(#security_error_logs == 0)
            assert(table.concat(test_logs, "|"):find("DE-PH3 LOAD_OK", 1, true))
        """)

    def test_last_hook_uncertainty_keeps_scoped_barrier_without_kick(self):
        self.lua.execute("""
            registry:RegisterOrdered("PERSONAL_MAIL", 400, function(entity)
                table.insert(hook_order, "PERSONAL_MAIL")
                manager:BlockUnsafeSaves("LAST_HOOK_UNCERTAIN")
            end)
            finish_login()
            assert_scoped_pending("LAST_HOOK_UNCERTAIN")
            assert(#hook_order == 4 and writes == 0 and coordinator:IsDirty())
        """)

    def test_hook_exception_enters_protected_home_and_skips_following_side_effects(self):
        self.lua.execute("""
            registry:RegisterOrdered("MAILBOX_MAINTENANCE", 200, function()
                table.insert(hook_order, "MAILBOX_MAINTENANCE")
                error("injected login hook failure")
            end)
            finish_login()
            assert_protected_load("LOGIN_HOOK_FAILED")
            assert(table.concat(hook_order, ",") == "LOGIN_FACT,MAILBOX_MAINTENANCE")
        """)

    def test_hook_exception_preserves_prior_write_failure_context(self):
        self.lua.execute("""
            registry:RegisterOrdered("MAILBOX_MAINTENANCE", 200, function()
                table.insert(hook_order, "MAILBOX_MAINTENANCE")
                manager:BlockUnsafeSaves("ORIGINAL_UNCERTAIN")
                error("exception after terminal storage failure")
            end)
            finish_login()
            assert_protected_load("LOGIN_HOOK_FAILED")
            assert(manager._T.persistenceFailureSnapshot.requestOperation == "ORIGINAL_UNCERTAIN")
            assert(#hook_order == 2)
        """)

    def test_missing_required_hook_fails_before_any_side_effect(self):
        self.lua.execute("""
            registry.Hooks.PERSONAL_MAIL = nil
            finish_login()
            assert_protected_load("LOGIN_HOOK_FAILED")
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
            registry:RegisterOrdered("MAILBOX_MAINTENANCE", 200, function()
                table.insert(hook_order, "MAILBOX_MAINTENANCE")
                owner.destroyed = true
            end)
            finish_login()
            assert(#hook_order == 2 and timer_calls == 0 and kicked == 0)
            assert(not manager.RequestReady)
            assert(not table.concat(test_logs, "|"):find("DE-PH3 LOAD_OK", 1, true))
        """)

    def test_destroyed_manager_during_hook_stops_bootstrap_continuation(self):
        self.lua.execute("""
            registry:RegisterOrdered("MAILBOX_MAINTENANCE", 200, function()
                table.insert(hook_order, "MAILBOX_MAINTENANCE")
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

    def prepare_attendance_backlog(self):
        # Use actual fact application and all three state components for backlog
        # recovery. Raw payload collection/native IO and an empty catalog remain
        # explicit ports; the production outbox PASS_THROUGH byte limit is used.
        for name in ("PlayerQuestProgressComponent", "PlayerAchievementProgressComponent"):
            self.h.load_class(name)
        original_read = Path.read_text

        def read_for_lua(path, *args, **kwargs):
            content = original_read(path, *args, **kwargs)
            if path.name == "ObjectiveProgressLogic.mlua":
                content = content.replace("count += 1 end end", "count = count + 1 end end")
            return content

        self.h.classes.pop("ObjectiveProgressLogic", None)
        self.h.load_class("LeagueSeasonRewardDomainLogic", {"ResolveMilestones"})
        with patch.object(Path, "read_text", read_for_lua):
            self.h.load_class("ObjectiveProgressLogic", {
                "CycleStartUtcMs", "ApplyCycleReset", "SeedLifetimeCounters",
                "IsCounterMilestone", "UpgradeDailyAttemptObjectives", "RefreshMilestones", "IsAvailable",
                "EnsureConditionValues", "RefreshCompletion", "MatchesCondition",
                "ApplyConditionValue", "ApplyFactRecord",
            })
        self.lua.execute("""
            now, objectives_enabled, save_failure = 86400000, false, ""
            _UtcSchedulePolicyLogic.NowUtcMs = function() return now end
            _UtcSchedulePolicyLogic.GetGameDayIndex = function() return math.floor(now / 86400000) end
            _UtcSchedulePolicyLogic.GetCycleStartUtcMs = function(self, cycle, at)
                local duration = cycle == "WEEK" and 604800000 or 86400000
                return math.floor(at / duration) * duration
            end
            _UtcSchedulePolicyLogic.NormalizePersistedUtcMs = function(self, value) return value end
            _OperationalFlagLogic = setmetatable({IsFeatureEnabled=function() return objectives_enabled end},{__index=_OperationalFlagLogic})
            _ObjectiveCatalogLogic = {EnsureLoaded=function() return true end, Objectives={}}
            manager.LoadComplete, manager.LoadSucceeded, manager.RequestReady = true, true, true
            manager.IsLoading = false
            quests, achievements = _PlayerQuestProgressComponent, _PlayerAchievementProgressComponent
            quests.Entity, achievements.Entity = owner, owner
            quests:Hydrate(quests:BuildDefaultPayload())
            achievements:Hydrate(achievements:BuildDefaultPayload())
            components["script.PlayerQuestProgressComponent"] = quests
            components["script.PlayerAchievementProgressComponent"] = achievements
            _PersistenceDomainRegistryLogic.QuestProgressKey = "QuestProgress"
            _PersistenceDomainRegistryLogic.AchievementProgressKey = "AchievementProgress"
            _PersistenceDomainRegistryLogic.GetStorageKeys = function()
                return {"GameplayFactOutbox", "QuestProgress", "AchievementProgress"}
            end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult = function(self, entity, keys)
                local values = {}
                for _, key in ipairs(keys) do
                    values[key] = entity:GetComponent(test_descriptors[key].componentType).PayloadJson
                end
                return {ok=true, values=values}
            end
            coordinator:Initialize()
            durable = {GameplayFactOutbox=outbox.PayloadJson,
                QuestProgress=quests.PayloadJson, AchievementProgress=achievements.PayloadJson}
            local function persist(values)
                writes = writes + 1
                if save_failure == "ERROR" then return 1000001, nil end
                if save_failure == "EXCEPTION" then error("injected backlog save exception") end
                local keys = {}
                for key, value in pairs(values) do durable[key] = value table.insert(keys, key) end
                return 0, save_failure == "ACK" and {} or keys
            end
            _DataStorageService.GetUserDataStorage = function()
                return {BatchSetAndWait=function(_,values) return persist(values) end,
                    TransactSetByInfoAndWait=function(self, tagged)
                    local values,infos={},{}
                    for key,raw in pairs(tagged)do values[key.Key]=raw;table.insert(infos,key)end
                    local code, keys=persist(values)
                    return code, keys~=nil and #keys==#infos and infos or keys
                end}
            end
            function fill_attendance_backlog()
                overflow_day = 0
                for day = 1, 200 do
                    now = day * 86400000
                    _GameplayFactOutboxLogic:OnAccountLogin(owner)
                    if #outbox.PayloadJson > test_descriptors.GameplayFactOutbox.maxBytes then
                        overflow_day = day
                        break
                    end
                    assert(coordinator:SaveDirtyAndWait("PERIODIC_5M_SERIALIZED"))
                end
                assert(overflow_day > 1, "producer did not reach the authored byte limit")
                assert(#durable.GameplayFactOutbox <= test_descriptors.GameplayFactOutbox.maxBytes)
                assert(manager.RequestReady and coordinator:IsDirty())
            end
            function reload_attendance()
                outbox:Hydrate(durable.GameplayFactOutbox)
                quests:Hydrate(durable.QuestProgress)
                achievements:Hydrate(durable.AchievementProgress)
                coordinator:Initialize()
            end
            function assert_attendance_recovered()
                assert(achievements:GetData().facts.LOGIN == overflow_day,
                    "reenabled objectives did not recover the produced attendance backlog")
                assert(achievements:GetData().lastAttendanceDay == now)
                assert(quests:GetData().facts.LOGIN == 1)
                assert(#durable.GameplayFactOutbox <= test_descriptors.GameplayFactOutbox.maxBytes)
                local data = outbox:GetData()
                for id, _ in pairs(data.pending) do assert(id == "schemaVersion") end
                for day = 1, overflow_day do
                    assert(data.receipts["login:login-test-user:day:" .. tostring(day)] ~= nil)
                end
            end
        """)

    def test_attendance_backlog_recovers_after_reenable_in_memory_and_reload(self):
        for reload_first in (False, True):
            with self.subTest(reload_first=reload_first):
                self.setUp()
                self.prepare_attendance_backlog()
                self.lua.globals().reload_first = reload_first
                self.lua.execute("""
                    fill_attendance_backlog()
                    if reload_first then reload_attendance() end
                    objectives_enabled = true
                    _GameplayFactOutboxLogic:OnAccountLogin(owner)
                    assert_attendance_recovered()
                    local saved_writes = writes
                    _GameplayFactOutboxLogic:OnAccountLogin(owner)
                    assert_attendance_recovered()
                    assert(writes == saved_writes, "same-day retry performed another save")
                """)

    def test_attendance_backlog_bootstrap_recovers_before_request_readiness(self):
        self.prepare_attendance_backlog()
        self.lua.execute("""
            fill_attendance_backlog()
            reload_attendance()
            objectives_enabled = true
            manager.RequestReady, manager.LoadComplete, manager.LoadSucceeded = false, false, false
            manager.IsLoading = true
            finish_login()
            assert_attendance_recovered()
            assert(manager.RequestReady and timer_calls == 1 and kicked == 0)
            assert(table.concat(hook_order, ",") == "LOGIN_FACT,MAILBOX_MAINTENANCE,GLOBAL_MAIL,PERSONAL_MAIL")
        """)

    def test_confirmed_backlog_survives_required_atomic_failure_without_appending_today(self):
        for failure in ("ERROR", "ACK", "EXCEPTION"):
            with self.subTest(failure=failure):
                self.setUp()
                self.prepare_attendance_backlog()
                self.lua.globals().failure = failure
                self.lua.execute("""
                    _GameplayFactOutboxLogic:OnAccountLogin(owner)
                    assert(coordinator:SaveDirtyAndWait("PERIODIC_5M_SERIALIZED"))
                    local old_outbox, old_quests, old_achievements = outbox.PayloadJson, quests.PayloadJson, achievements.PayloadJson
                    now, objectives_enabled, save_failure = 2 * 86400000, true, failure
                    local before = writes
                    assert(not manager:SaveDomainsAtomicAndWait({"GameplayFactOutbox"},"REQUIRED_TRANSACTION"))
                    _GameplayFactOutboxLogic:OnAccountLogin(owner)
                    assert(manager.LoadComplete and manager.LoadSucceeded and manager.RequestReady and kicked == 0)
                    assert(writes == before + 1 and not coordinator.WriteInProgress)
                    assert(outbox.PayloadJson == old_outbox, "terminal drain failure staged today's new fact")
                    assert(quests.PayloadJson == old_quests and achievements.PayloadJson == old_achievements)
                    assert(outbox:GetData().pending["login:login-test-user:day:2"] == nil)
                    save_failure = ""
                    manager.LoadComplete, manager.LoadSucceeded, manager.RequestReady = true, true, true
                    reload_attendance()
                    _GameplayFactOutboxLogic:OnAccountLogin(owner)
                    assert(achievements:GetData().facts.LOGIN == 2 and quests:GetData().facts.LOGIN == 1)
                    assert(outbox:GetData().receipts["login:login-test-user:day:1"] ~= nil)
                    assert(outbox:GetData().receipts["login:login-test-user:day:2"] ~= nil)
                    local recovered_writes = writes
                    _GameplayFactOutboxLogic:OnAccountLogin(owner)
                    assert(writes == recovered_writes and achievements:GetData().facts.LOGIN == 2)
                """)

    def test_attendance_backlog_preserves_current_receipt_upgrade_order(self):
        self.prepare_attendance_backlog()
        self.lua.execute("""
            _GameplayFactOutboxLogic:OnAccountLogin(owner)
            now, objectives_enabled = 2 * 86400000, true
            local data = outbox:CreateWorkingCopy()
            data.receipts["login:login-test-user:day:2"] = now
            outbox:Hydrate(_HttpService:JSONEncode(data))
            _GameplayFactOutboxLogic:OnAccountLogin(owner)
            assert(achievements:GetData().facts.LOGIN == 1, "receipt upgrade counted old attendance again")
            assert(achievements:GetData().lastAttendanceDay == now and quests:GetData().facts.LOGIN == 1)
            assert(outbox:GetData().pending["login:login-test-user:day:1"] == nil)
        """)

    def test_pending_attendance_preserves_frozen_generation_then_resumes_on_existing_tick(self):
        self.prepare_attendance_backlog()
        original_enabled = self.lua.globals()._ResiliencePolicyLogic.IsEnabled
        try:
            self.lua.execute("""
                _ResiliencePolicyLogic.IsEnabled = function() return true end
                recovery_timers, recovery_reads = {}, 0
                _TimerService.SetTimerOnce = function(self, callback, delay)
                    recovery_timers[#recovery_timers + 1] = {callback=callback, delay=delay}
                    return #recovery_timers
                end
                _UserService.UserEntities = {Values={owner}}
                _GameplayFactOutboxLogic:OnAccountLogin(owner)
                assert(coordinator:SaveDirtyAndWait("PERIODIC_5M_SERIALIZED"))
                now, objectives_enabled, save_failure = 2 * 86400000, true, "ACK"
                local before, generation = outbox.PayloadJson, coordinator.DomainGenerations.GameplayFactOutbox
                assert(not manager:SaveDomainsAtomicAndWait({"GameplayFactOutbox"},"REQUIRED_TRANSACTION"))
                local pending = coordinator._T.pendingWriteRecovery
                assert(pending ~= nil and pending.payloads.GameplayFactOutbox == before)
                local frozen = _HttpService:JSONEncode(pending.values)
                local writes_before = writes
                _GameplayFactOutboxLogic:OnAccountLogin(owner)
                _GameplayFactOutboxLogic:CheckOnlineAttendance()
                assert(outbox.PayloadJson == before and coordinator.DomainGenerations.GameplayFactOutbox == generation)
                assert(_HttpService:JSONEncode(pending.values) == frozen and writes == writes_before)
                assert(manager.RequestReady and kicked == 0 and #recovery_timers == 1)
                local original_storage = _DataStorageService.GetUserDataStorage
                _DataStorageService.GetUserDataStorage = function(...)
                    local storage = original_storage(...)
                    storage.BatchGetAndWait = function(self, keys)
                        recovery_reads = recovery_reads + 1
                        local rows = {}
                        for _, key in ipairs(keys) do
                            if durable[key] ~= nil then rows[#rows+1] = {KeyInfo={Key=key}, Value=durable[key]} end
                        end
                        return 0, {IsLastPage=true, GetCurrentPageDatas=function() return rows end}
                    end
                    return storage
                end
                save_failure = ""
                _UtilLogic.ElapsedSeconds = _UtilLogic.ElapsedSeconds + recovery_timers[1].delay
                recovery_timers[1].callback()
                assert(recovery_reads == 1 and coordinator._T.pendingWriteRecovery == nil)
                assert(coordinator:GetBlockedDomains().GameplayFactOutbox == nil and writes == writes_before)
                _GameplayFactOutboxLogic:CheckOnlineAttendance()
                assert(achievements:GetData().facts.LOGIN == 2 and quests:GetData().facts.LOGIN == 1)
                assert(outbox:GetData().receipts["login:login-test-user:day:2"] ~= nil)
                local resumed = outbox.PayloadJson
                _GameplayFactOutboxLogic:CheckOnlineAttendance()
                assert(outbox.PayloadJson == resumed and writes == writes_before and kicked == 0)
            """)
        finally:
            self.lua.globals()._ResiliencePolicyLogic.IsEnabled = original_enabled

    def prepare_objective_read(self):
        # Exercise the authored read dispatcher and caller validation after load.
        # Transport and objective projection are observation ports: this checks
        # whether a snapshot is requested, not the contents of the objective rows.
        self.lua.execute("""
            manager.LoadComplete, manager.LoadSucceeded, manager.RequestReady = true, true, true
            manager.IsLoading = false
            coordinator:Initialize()
            objective_responses, snapshot_calls, objectives_enabled = {}, 0, true
            _ProjectReadinessLogic = {EnsureReady=function() return true end}
            _OperationalFlagLogic = setmetatable({IsFeatureEnabled=function() return objectives_enabled end},{__index=_OperationalFlagLogic})
            _ObjectiveProgressLogic = {BuildSnapshot=function(self, entity)
                assert(entity == owner)
                snapshot_calls = snapshot_calls + 1
                return {}
            end}
            components["script.PlayerIdentityComponent"] = {MatchesCurrentPlayer=function() return true end}
            bridge = setmetatable({Entity=owner, SecurityReady=true, _T={}},
                {__index=_GameRequestBridgeComponent})
            function bridge:SendApplicationResult(operation, result, userId)
                assert(operation == "GetObjectives" and userId == "login-test-user")
                table.insert(objective_responses, result)
            end
            function bridge:SendLegacyResult(operation, ok, code, messageKey, payloadJson, version, userId)
                assert(operation == "GetObjectives" and userId == "login-test-user")
                table.insert(objective_responses, {ok=ok, code=code, payloadJson=payloadJson, version=version})
            end
            function read_objectives()
                _GameRequestBridgeObjectiveLogic:GetObjectives(bridge, "login-test-user", "objective-read-1")
                return objective_responses[#objective_responses]
            end
        """)

    def test_objective_read_rejects_atomic_failure_before_snapshot(self):
        self.prepare_objective_read()
        self.lua.execute("""
            storage_code = 1000001
            _GameplayFactOutboxLogic:OnAccountLogin(owner)
            assert(not manager:SaveDomainsAtomicAndWait({"GameplayFactOutbox"},"REQUIRED_TRANSACTION"))
            local result = read_objectives()
            assert(manager.RequestReady and writes == 1 and kicked == 0)
            assert(result.ok == false and result.code == "PERSISTENCE_DOMAIN_UNAVAILABLE",
                "objective read reported success after attendance save blocked the account")
            -- Admission rejects before the objective callback's v2 DTO exists.
            assert(result.payloadJson == "" and result.version == 0)
            assert(snapshot_calls == 0, "blocked account still built an objective snapshot")
            assert(outbox:GetData().pending["login:login-test-user:day:1"] ~= nil)
            assert(not read_objectives().ok and writes == 1 and snapshot_calls == 0)
        """)

    def test_objective_read_rejects_incomplete_ack_before_snapshot(self):
        self.prepare_objective_read()
        self.lua.execute("""
            incomplete_ack = true
            _GameplayFactOutboxLogic:OnAccountLogin(owner)
            assert(not manager:SaveDomainsAtomicAndWait({"GameplayFactOutbox"},"REQUIRED_TRANSACTION"))
            local result = read_objectives()
            assert(manager.RequestReady and writes == 1 and kicked == 0)
            assert(result.ok == false and result.code == "PERSISTENCE_DOMAIN_UNAVAILABLE")
            assert(snapshot_calls == 0)
        """)

    def test_objective_read_rejects_save_exception_before_snapshot(self):
        self.prepare_objective_read()
        self.lua.execute("""
            _DataStorageService.GetUserDataStorage = function()
                return {TransactSetByInfoAndWait=function()
                    writes = writes + 1
                    error("injected native save exception")
                end}
            end
            _GameplayFactOutboxLogic:OnAccountLogin(owner)
            assert(not manager:SaveDomainsAtomicAndWait({"GameplayFactOutbox"},"REQUIRED_TRANSACTION"))
            local result = read_objectives()
            assert(manager.RequestReady and writes == 1 and kicked == 0)
            assert(result.ok == false and result.code == "PERSISTENCE_DOMAIN_UNAVAILABLE")
            assert(snapshot_calls == 0 and not coordinator.WriteInProgress)
            assert(coordinator:GetBlockedDomains().GameplayFactOutbox ~= nil and kicked == 0)
        """)

    def test_objective_read_success_and_feature_disabled_keep_existing_contract(self):
        self.prepare_objective_read()
        self.lua.execute("""
            local result = read_objectives()
            assert(result.ok and result.code == "OK" and result.version == 2)
            local payload=_HttpService:JSONDecode(result.payloadJson)
            assert(payload.requestId=='objective-read-1' and #payload.objectives==0)
            assert(manager.RequestReady and writes == 0 and snapshot_calls == 1 and coordinator:IsDirty())
            objectives_enabled = false
            result = read_objectives()
            assert(not result.ok and result.code == "FEATURE_DISABLED")
            assert(writes == 0 and snapshot_calls == 1)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)

