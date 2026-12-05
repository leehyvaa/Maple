"""Authored bootstrap/retry methods with explicit storage, pages and timer doubles.

This is a host Lua regression, not a Maker build or DataStorage integration test.
"""
import csv
import json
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
        harness.load_class("PlayerSaveCoordinatorComponent", {"IsolateUnrecoverableWrite"})
        harness.load_class("PlayerDBManagerComponent", {
            "LoadAndBootstrap", "LoadBootstrapStoragePayloads", "GetStorageKeys",
            "GetLegacyStorageKeys", "FailLoad", "HandleTerminalLoadFailure", "CapturePersistenceFailure", "BlockUnsafeSaves",
            "EnterProtectedShell", "IsProtectedQuotaRead", "IsProtectedLegacyRead", "IsProtectedResetRead", "ScheduleProtectedReadRetry", "OnUpdate",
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
            test_resilience_enabled = false
            _UtilLogic.ElapsedSeconds = 0
            _UtilLogic.RandomDouble = function() return 0.5 end
            _ResiliencePolicyLogic = { IsEnabled=function() return test_resilience_enabled end }
            _ProjectReadinessLogic = { EnsureReady = function() return test_catalog_ready end }
            _PersistenceDomainRegistryLogic.GetStorageKeys = function() return test_keys end
            _PersistenceDomainRegistryLogic.GetLegacyStorageKeys = function() return test_legacy_keys end
            _PersistenceRuntimePolicyCatalogLogic.GetInteger = function(self, key) return test_policy[key] end
            _StorageRetryBackoffLogic = { SpreadDelaySeconds = function(self, attempt, delay, low, high)
                assert(low == test_policy.LOAD_RETRY_JITTER_MAX_MS and low == high)
                return delay + 0.25
            end }
            _TimerService = { SetTimerOnce = function(self, callback, delay)
                -- These tests assert the state after the notice interval; retry timers stay queued.
                if delay == 5 and test_manager._T.persistenceTerminal then
                    if test_timer_id > 0 then callback() end
                    return test_timer_id
                end
                table.insert(test_timers, { callback = callback, delay = delay })
                return test_timer_id
            end, ClearTimer=function() end }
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

            Environment.IsMakerPlay=function()return false end

            -- Session ownership is an explicit port here; exercised by live_release_safety_regression.
            test_save = {_T={}, Closing=false}
            test_manager.Entity = { PlayerComponent = { ProfileCode = 'stable-profile', UserId = 'legacy-user' },
                GetComponent = function(_,name)
                    if name=='script.PlayerSaveCoordinatorComponent' then return test_save end
                    if name=='script.PlayerDBManagerComponent' then return test_manager end
                end }
        """)
        lua.globals().test_manager.LoadAttempt = attempt
        return lua

    def assert_failed_state(self, lua):
        manager = lua.globals().test_manager
        for field in ("RequestReady", "IsLoading", "LoadComplete", "LoadSucceeded"):
            self.assertFalse(manager[field], field)

    def test_write_failure_preserves_ready_state_and_uses_scoped_barrier(self):
        lua = self.make_case()
        lua.execute("""
            local manager=test_manager
            local save={_T={},GetStorageKeys=function()return {'League','Resources'}end,
                IsolateUnrecoverableWrite=_PlayerSaveCoordinatorComponent.IsolateUnrecoverableWrite,
                PhysicalDomainClosure=function()return {League=true,Resources=true}end}
            manager.Entity.GetComponent=function(_,name)
                if name=='script.PlayerSaveCoordinatorComponent' then return save end
            end
            manager.LoadComplete=true;manager.LoadSucceeded=true;manager.RequestReady=true
            manager.IsLoading=false;manager.UnsafeSession=false
            manager._T.bootstrapMigrationStage='READY'
            manager._T.persistenceNativeCode=1000001
            manager._T.persistenceOperation='LEAGUE_REWARD_CHEST'
            manager._T.resilienceRequestContext={requestKind='USER_MUTATION',requestOperation='PickLeagueRewardChest',
                requestPhase='STORAGE_STARTED',confirmationReadCode=1000006}
            manager:BlockUnsafeSaves('ATOMIC_COMMIT_UNCERTAIN')
            local captured=manager._T.persistenceFailureSnapshot
            assert(captured.preFailure.LoadComplete and captured.preFailure.RequestReady)
            assert(manager.LoadComplete and manager.LoadSucceeded and manager.RequestReady)
            assert(save._T.isolatedDomains.League=='ATOMIC_COMMIT_UNCERTAIN')
            assert(not manager.UnsafeSession and not manager._T.persistenceTerminal)
            assert(captured.originEventType=='WRITE_UNCERTAIN')
            assert(captured.requestOperation=='PickLeagueRewardChest' and captured.requestKind=='USER_MUTATION')
            assert(captured.nativeWriteCode==1000001 and captured.confirmationReadCode==1000006)
            assert(captured.terminalTransitionLocation==nil)
            manager:CapturePersistenceFailure('OTHER','LOAD_FAILED','other')
            assert(manager._T.persistenceFailureSnapshot==captured and captured.preFailure.RequestReady)
        """)

    def terminal_logs(self, lua):
        return [value for _, value in lua.globals().security_error_logs.items()
                if "LOAD_TERMINAL" in value]

    def test_unhandled_load_stages_stop_loading_preserve_data_and_do_not_retry(self):
        for stage in ('STORAGE_HANDLE', 'HYDRATE', 'FINALIZE'):
            with self.subTest(stage=stage):
                lua = self.make_case()
                lua.globals().failure_stage = stage
                lua.execute('''
                    durable={Resources='owned-resources',Characters='owned-roster',
                        PendingJobs='unclaimed-job-receipt',RunHistory='old-run-receipt'}
                    local before=_HttpService:JSONEncode(durable)
                    writes=0;kicks=0
                    Environment.IsPublishedPlay=function() return true end
                    KickReason={WorldError='WorldError'}
                    _UserService.KickUser=function(_,id,reason)
                        assert(id=='legacy-user' and reason==KickReason.WorldError);kicks=kicks+1 end
                    if failure_stage=='STORAGE_HANDLE' then
                        _DataStorageService.GetUserDataStorage=function() error('private source payload') end
                    else
                        test_manager.LoadBootstrapStoragePayloads=function()
                            return {ok=true,payloads=durable,physicalValues=durable,physicalRoots={}} end
                        test_manager.MigrateBootstrapPayloads=function(_,_,payloads)
                            return {ok=true,payloads=payloads,migratedKeyCount=0} end
                        _PersistenceDomainRegistryLogic.GetStorageKeys=function() return {'Resources','Characters','PendingJobs','RunHistory'} end
                        test_manager.RunBootstrapMigrationStages=function(_,_,payloads)
                            return {ok=true,payloads=payloads,schemaMigration={changedCount=0}} end
                        test_manager.HydrateDomains=function()
                            if failure_stage=='HYDRATE' then error('private source payload') end
                            return true end
                        test_manager.SupportFinalizeBootstrapSuccess=function(self)
                            self.IsLoading=false;self.LoadComplete=true;self.LoadSucceeded=true
                            error('private source payload') end
                    end
                    local ok=pcall(function() test_manager:LoadAndBootstrap() end)
                    assert(ok,'load exception left IsLoading/readiness hanging')
                    assert(not test_manager.IsLoading and not test_manager.RequestReady)
                    assert(not test_manager.LoadComplete and not test_manager.LoadSucceeded)
                    assert(test_manager.UnsafeSession and #test_timers==0 and writes==0 and kicks==0 and test_manager._T.protectedShell)
                    assert(_HttpService:JSONEncode(durable)==before)
                ''')
                self.assertEqual(self.terminal_logs(lua), [])
                self.assertTrue(lua.globals().test_manager._T.protectedShell)
                self.assertFalse(any('private source payload' in value for _, value
                                     in lua.globals().security_error_logs.items()))

    def test_terminal_validation_failure_does_not_require_retry_catalog(self):
        lua = self.make_case()
        lua.execute('''
            _PersistenceRuntimePolicyCatalogLogic.GetLoadRetryMaxAttempts=function()
                error('retry catalog unavailable') end
            _PersistenceRuntimePolicyCatalogLogic.GetLoadRetryDelaySeconds=function()
                error('retry catalog unavailable') end
            local ok=pcall(function() test_manager:FailLoad('HYDRATE_FAILED') end)
            assert(ok,'terminal data failure depended on another validation pass')
            assert(#test_timers==0 and not test_manager.IsLoading and not test_manager.RequestReady)
        ''')
        self.assertEqual(self.terminal_logs(lua), [])
        self.assertTrue(lua.globals().test_manager._T.protectedShell)

    def test_maker_exception_detail_is_bounded_and_published_detail_stays_private(self):
        lua = self.make_case()
        lua.execute('''
            Environment.IsMakerPlay=function()return true end
            test_manager._T.bootstrapMigrationStage='DOMAIN_MIGRATION'
            test_manager:LogBootstrapException('fixture', 'string', 'bad\\n'..string.rep('x',600))
            assert(security_error_logs[1]=='fixture errorType=string stage=DOMAIN_MIGRATION')
            local detail=security_error_logs[2]
            assert(#detail==#'fixture_DETAIL error='+512 and not string.find(detail,'\\n',1,true))
            Environment.IsPublishedPlay=function()return true end
            test_manager:LogBootstrapException('published', 'string', 'private source payload')
            assert(#security_error_logs==3 and not string.find(security_error_logs[3],'private',1,true))
        ''')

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

    def test_resource_exhaustion_off_preserves_protected_shell_without_retries(self):
        for owner in ("current", "legacy"):
            for stage in ("initial", "page"):
                with self.subTest(owner=owner, stage=stage):
                    lua = self.make_case(owner, stage, code=1000005)
                    lua.execute("test_manager:LoadAndBootstrap()")
                    self.assert_failed_state(lua)
                    self.assertEqual(len(lua.globals().test_timers), 0)
                    self.assertEqual(self.terminal_logs(lua), [])
                    self.assertTrue(lua.globals().test_manager._T.protectedShell)
                    self.assertIn("1000005", lua.globals().test_manager._T.protectedShellReason)

    def test_quota_retry_uses_sparse_backoff_and_kill_switch_preserves_barriers(self):
        lua = self.make_case(code=1000005)
        lua.execute('''
            test_resilience_enabled=true
            test_manager:LoadAndBootstrap()
            for round,delay in ipairs({67.5,127.5,247.5,307.5})do
                assert(#test_reads==round and #test_timers==round)
                assert(test_timers[round].delay==delay)
                assert(test_manager._T.protectedShell and test_save._T.isolatedDomains.Resources=='PROTECTED_SHELL')
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+delay
                if round<4 then test_timers[round].callback()end
            end
            test_resilience_enabled=false
            test_timers[4].callback()
            assert(#test_reads==4 and test_manager.LoadRetryTimerId==0)
            assert(test_save._T.isolatedDomains.Resources=='PROTECTED_SHELL')
            test_manager:OnUpdate(1)
            assert(#test_timers==4 and #test_reads==4)
            test_resilience_enabled=true
            test_manager:OnUpdate(1)
            assert(#test_timers==5 and test_timers[5].delay>=60 and #test_reads==4)
            assert(not test_manager:IsProtectedQuotaRead('BOOTSTRAP_WRITE_1000005'))
        ''')

    def test_catalog_activation_resumes_only_once_without_removing_other_barriers(self):
        lua = self.make_case()
        lua.execute('''
            test_catalog_ready=false
            test_manager:LoadAndBootstrap()
            assert(#test_reads==0 and #test_timers==0 and test_manager._T.protectedShell)
            test_save._T.isolatedDomains.Inventory='OTHER_ISOLATION'
            _ProjectReadinessLogic.IsReady=true
            test_manager:OnUpdate(1)
            assert(test_manager._T.protectedShell and #test_reads==0)
            local resumed=0
            test_manager.LoadAndBootstrap=function()resumed=resumed+1 end
            test_resilience_enabled=true
            test_manager:OnUpdate(1)
            assert(resumed==1 and not test_manager._T.protectedShell and test_manager._T.notifyProfileRecovered)
            assert(test_save._T.isolatedDomains.Resources==nil and test_save._T.isolatedDomains.Inventory=='OTHER_ISOLATION')
        ''')

    def test_late_native_profile_resumes_without_storage_poll_or_invented_identity(self):
        lua = self.make_case()
        lua.execute('''
            test_resilience_enabled=true
            test_manager.Entity.PlayerComponent.ProfileCode=''
            test_manager:LoadAndBootstrap()
            assert(test_manager._T.protectedShellReason=='PLAYER_ID_MISSING')
            assert(#test_reads==0 and #test_timers==0 and not test_manager.RequestReady)
            test_save._T.isolatedDomains.Inventory='OTHER_ISOLATION'
            for i=1,120 do test_manager:OnUpdate(1/60)end
            assert(#test_reads==0 and #test_timers==0)
            assert(test_manager.Entity.PlayerComponent.ProfileCode=='')
            test_manager.Entity.PlayerComponent.ProfileCode='stable-profile'
            test_manager:OnUpdate(1/60)
            -- The authored bootstrap resumes once and reaches the injected native read timeout.
            assert(#test_reads==1 and #test_timers==1 and test_manager.LoadAttempt==2)
            assert(test_manager.LoadRetryTimerId>0 and not test_manager.RequestReady)
            assert(test_manager._T.protectedShell==nil and test_manager._T.notifyProfileRecovered)
            assert(test_save._T.isolatedDomains.Inventory=='OTHER_ISOLATION')
        ''')
        self.assertEqual(self.terminal_logs(lua), [])

    def test_late_native_profile_switch_off_and_closing_preserve_the_existing_barrier(self):
        lua = self.make_case()
        lua.execute('''
            test_manager.Entity.PlayerComponent.ProfileCode=''
            test_manager:LoadAndBootstrap()
            test_manager.Entity.PlayerComponent.ProfileCode='stable-profile'
            test_manager:OnUpdate(1)
            assert(#test_reads==0 and test_manager._T.protectedShell)
            test_resilience_enabled=true;test_save.Closing=true
            test_manager:OnUpdate(1)
            assert(#test_reads==0 and #test_timers==0 and test_manager._T.protectedShell)
            assert(test_save._T.isolatedDomains.Resources=='PROTECTED_SHELL')
        ''')
        self.assertEqual(self.terminal_logs(lua), [])

    def test_terminal_reference_transient_read_auto_resumes_but_data_failure_does_not_poll(self):
        lua = self.make_case()
        lua.execute('''
            test_resilience_enabled=true
            test_manager:FailLoad('LEGACY_TERMINAL_READ_1000004')
            assert(test_manager._T.protectedShell and #test_timers==1 and test_timers[1].delay==17.5)
            local resumed=0
            test_manager.LoadAndBootstrap=function()resumed=resumed+1 end
            test_timers[1].callback()
            assert(resumed==1 and not test_manager._T.protectedShell and test_manager._T.notifyProfileRecovered)
            test_manager:FailLoad('LEGACY_TERMINAL_AUTO_FROZEN_INPUT_REQUIRED')
            test_manager:OnUpdate(1)
            assert(test_manager._T.protectedShell and #test_timers==1 and resumed==1)
            assert(not test_manager:IsProtectedLegacyRead('LEGACY_TERMINAL_READ_1000002'))
            assert(not test_manager:IsProtectedLegacyRead('LEGACY_TERMINAL_READ_1000003'))
        ''')

    def test_initial_migration_off_during_backup_resumes_on_verified_enable(self):
        lua = self.make_case()
        lua.execute('''
            test_manager:FailLoad('LEGACY_TERMINAL_MIGRATION_DISABLED')
            assert(test_manager._T.protectedShell and not test_manager.RequestReady)
            local resumed=0
            test_manager.LoadAndBootstrap=function()resumed=resumed+1 end
            test_manager:OnUpdate(1);assert(resumed==0 and #test_reads==0)
            test_resilience_enabled=true
            test_manager:OnUpdate(1)
            assert(resumed==1 and not test_manager._T.protectedShell and test_manager._T.notifyProfileRecovered)
        ''')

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
                self.assertEqual(self.terminal_logs(lua), [])
                self.assertEqual(lua.globals().test_manager._T.protectedShellReason, reason)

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
                self.assertEqual(self.terminal_logs(lua), [])
                self.assertEqual(lua.globals().test_manager._T.protectedShellReason, "CATALOG_NOT_READY")

    def test_catalog_readiness_exception_protects_without_reparsing_and_keeps_log_private(self):
        for error_kind in ("string", "object"):
            with self.subTest(error_kind=error_kind):
                lua = self.make_case()
                lua.globals().test_error_kind = error_kind
                lua.execute("""
                    local failure = 'private catalog payload'
                    if test_error_kind == 'object' then
                        failure = setmetatable({}, { __tostring = function()
                            error('error formatting must not run')
                        end })
                    end
                    _ProjectReadinessLogic.EnsureReady = function() error(failure) end
                    test_manager:LoadAndBootstrap()
                    assert(not test_manager.IsLoading and not test_manager.RequestReady)
                    assert(#test_timers == 0 and #test_reads == 0 and test_manager._T.protectedShell)
                """)
                self.assert_failed_state(lua)
                logs = list(lua.globals().security_error_logs.values())
                error_type = "table" if error_kind == "object" else "string"
                self.assertTrue(any("CATALOG_READINESS_EXCEPTION errorType=" + error_type
                                    in entry for entry in logs))
                self.assertFalse(any("private catalog payload" in entry for entry in logs))


class BootstrapCodecRewriteRegressionTests(unittest.TestCase):
    """Actual login/codec/commit gates; native IO and unrelated schemas are ports."""

    def make_case(self, *, backfill_owner=False, legacy_owner=False):
        harness = create_harness()
        lua = harness.lua
        # Reuse the existing CSV-backed codec fixture, never its test bodies.
        lua.execute("""
            _PersistenceRecoveryLogic={Preserve=function() return {ok=true} end}
            _UtilLogic={ElapsedSeconds=0,NewGuid=function() return 'rewrite-session' end}
        """)
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from checkpoint_decode_failure_regression import connect_actual_codec
        harness.load_class("ExplorationCheckpointStorageLogic", set())
        connect_actual_codec(harness)
        # Isolate the existing RunHistory rewrite on a legacy layout. Enabled bundle
        # conversion and its original-copy/commit gates have their own lifecycle tests.
        lua.execute('_PersistenceAccountLayoutLogic.EnableBundleMigrations=false')
        for name in ("MasterDataValueLogic", "PersistenceDomainRegistryLogic",
                     "PlayerDBManagerComponent", "LiveOpsJournalStorageLogic", "PlayerSaveCoordinatorComponent",
                     "RunHistoryComponent", "PersistenceBootstrapWriteBatchLogic",
                     "PaidCrystalLedgerLogic", "AccountMigrationLogic", "AccountLoginHookRegistryLogic"):
            harness.classes.pop(name, None)
            harness.load_class(name)
        harness.load_class("DeterministicRandomLogic", {"HashV1"})
        catalogs = ROOT / "RootDesk/MyDesk/Data/Catalogs"
        with (catalogs / "PersistenceDomainData.csv").open(encoding="utf-8-sig", newline="") as src:
            descriptors = sorted((row for row in csv.DictReader(src) if row["enabled"] == "true"),
                                 key=lambda row: int(row["sortOrder"]))
        for row in descriptors:
            row["key"] = row["domainKey"]
            for field in ("sortOrder", "schemaVersion", "warnBytes", "maxBytes"):
                row[field] = int(row[field])
            for field in ("legacy", "validate", "enabled"):
                row[field] = row[field] == "true"
        with (catalogs / "PersistenceRuntimePolicyData.csv").open(encoding="utf-8-sig", newline="") as src:
            policy = {row["policyKey"]: int(row["numberValue"]) for row in csv.DictReader(src)
                      if row["enabled"] == "true" and row["valueType"] == "INTEGER"}
        with (catalogs / "CharacterLifecycleRuleData.csv").open(encoding="utf-8-sig", newline="") as src:
            history_limit = int(next(csv.DictReader(src))["historyMaxEntries"])
        lua.globals().rewrite_descriptors = lua.table_from(descriptors, recursive=True)
        lua.globals().rewrite_policy = lua.table_from(policy)
        lua.globals().rewrite_history_limit = history_limit
        lua.globals().rewrite_backfill_owner = backfill_owner
        lua.globals().rewrite_legacy_owner = legacy_owner
        lua.execute(r'''
            local encode=_HttpService.JSONEncode
            _HttpService.JSONEncode=function(self,value)
                assert(type(value)=='table','JSONEncode requires a table')
                return encode(self,value)
            end
            rewrite_logs={}
            function log(message) table.insert(rewrite_logs,tostring(message)) end
            function log_error(message) table.insert(rewrite_logs,tostring(message)) end
            function log_warning(message) table.insert(rewrite_logs,tostring(message)) end
            local registry=_PersistenceDomainRegistryLogic
            registry.IsReady=true;registry.CachedDescriptors=rewrite_descriptors
            registry.CachedDescriptorsByKey={};registry.CachedStorageKeys={}
            rewrite_logical={}
            for _,descriptor in ipairs(rewrite_descriptors) do
                registry.CachedDescriptorsByKey[descriptor.key]=descriptor
                table.insert(registry.CachedStorageKeys,descriptor.key)
                rewrite_logical[descriptor.key]=_HttpService:JSONEncode({schemaVersion=descriptor.schemaVersion,
                    dataVersion=7,characters={schemaVersion=1},futureField={keep=false}})
            end
            rewrite_logical.PlayerCore=_HttpService:JSONEncode({schemaVersion=2,dataVersion=7,
                ownerProfileCode='rewrite-profile',publicOwnerId=rewrite_backfill_owner and '' or 'public-original',
                resetEpoch=0,paidCrystalLedger=_PaidCrystalLedgerLogic:NewLedger(true,1000)})
            local entries={schemaVersion=1}
            -- A stored-profile fixture, not a gameplay-size or settlement-production claim.
            for index=1,3 do
                local id='stored-run-'..index
                entries[id]={sequence=index,settlementId=id,runId=id,replayAvailable=true,
                    replayStorageKey='manual-replay:'..id,summary={dungeonId='DUN_LOW_FOREST',gold=index,
                        members={{characterId='C1',displayName='\u{D55C}\u{AE00}'}},
                        items={{kind='MATERIAL',templateId='MAT_SLIME_GEL',quantity=index}}},
                    reportFacts={{messageKey='report.gold',values={amount=index}}},
                    unknownField={enabled=false,text='quoted " \\ $$'}}
            end
            rewrite_logical.RunHistory=_HttpService:JSONEncode({schemaVersion=1,dataVersion=9,
                nextSequence=3,maxEntries=rewrite_history_limit,entries=entries,
                pendingReplayDeletes={schemaVersion=1,['old-archive']=true},futureField={keep=false}})
            local encoded=registry:EncodePayloads(rewrite_logical)
            assert(encoded.ok,encoded.code)
            rewrite_durable=encoded.values
            local previous=_PersistencePayloadCodecLogic:EncodePayload(rewrite_logical.RunHistory,
                {codecId='RUN_HISTORY_TEXT_KEYS_1',schemaVersion=1})
            assert(previous.ok,previous.code)
            rewrite_durable.RunHistory=previous.storedJson
            rewrite_original=copy(rewrite_durable)
            rewrite_legacy_durable=rewrite_legacy_owner and copy(rewrite_original) or {}
            if rewrite_legacy_owner then rewrite_durable={} end
            rewrite_reads=0;rewrite_writes=0;rewrite_batches={};rewrite_hooks=0;rewrite_kicks=0
            rewrite_read_owners={};rewrite_write_owners={};rewrite_unexpected_io={}
            rewrite_timers={};rewrite_mode='OK';rewrite_persist=true;rewrite_ack='ALL'
            _ProjectReadinessLogic={EnsureReady=function() return true end}
            _PersistenceRuntimePolicyCatalogLogic.GetInteger=function(_,key)
                assert(rewrite_policy[key]~=nil,key);return rewrite_policy[key]
            end
            _UtcSchedulePolicyLogic.NowUtcMs=function() return 1000 end
            _WorldInstanceService={WorldInstanceId='rewrite-instance'}
            _AccountInitializationLogic={BuildExpansionPayloads=function() return {} end}
            _SkillProjectionDomainLogic={FoldLegacyCharacterFragmentBalances=function() return false end}
            Environment.IsPublishedPlay=function() return true end
            Environment.IsMakerPlay=function() return false end
            KickReason={WorldError='WorldError'}
            _UserService={KickUser=function(_,id,reason)
                assert(id=='rewrite-user' and reason==KickReason.WorldError);rewrite_kicks=rewrite_kicks+1
            end}
            _TimerService={SetTimerRepeat=function(_,callback,interval,delay)
                local kind=interval==30 and 'exploration' or 'autosave'
                assert((interval==30 or interval==rewrite_policy.AUTOSAVE_INTERVAL_SECONDS) and delay==interval)
                table.insert(rewrite_timers,{kind=kind,callback=callback});return #rewrite_timers
            end,SetTimerOnce=function(_,callback,delay)
                -- Fast-forward only the terminal notice, not bootstrap retries or autosaves.
                if delay==5 and rewrite_manager._T.persistenceTerminal then callback();return 99 end
                table.insert(rewrite_timers,{kind='retry',callback=callback});return #rewrite_timers
            end,ClearTimer=function() end}
            local function make_storage(owner)
                local storage={}
                function storage:BatchGetAndWait(keys)
                    rewrite_reads=rewrite_reads+1
                    table.insert(rewrite_read_owners,owner)
                    local durable=owner=='rewrite-profile' and rewrite_durable or rewrite_legacy_durable
                    local items={}
                    for _,key in ipairs(keys) do
                        if durable[key] then table.insert(items,{KeyInfo={Key=key},Value=durable[key]}) end
                    end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function() return items end}
                end
                function storage:TransactSetAndWait(values)
                    table.insert(rewrite_write_owners,owner)
                    assert(owner=='rewrite-profile','bootstrap wrote to the legacy source')
                    assert(rewrite_manager.IsLoading and not rewrite_manager.RequestReady)
                    assert(not rewrite_manager.LoadComplete and not rewrite_manager.LoadSucceeded)
                    assert(rewrite_coordinator:RunAccountOperation('DURING_BOOTSTRAP',false,function()
                        error('mutation executed during bootstrap') end).code=='PROFILE_NOT_LOADED')
                    local previous=_PersistencePayloadCodecLogic:DecodePayload(rewrite_original.RunHistory,
                        registry:GetDescriptor('RunHistory'))
                    assert(previous.ok and previous.rewriteReason=='CODEC_UPGRADE')
                    assert(_HttpService:JSONDecode(values.RunHistory).storageCodec=='RUN_HISTORY_ROWS_1')
                    rewrite_writes=rewrite_writes+1
                    table.insert(rewrite_batches,copy(values))
                    if rewrite_persist then for key,value in pairs(values) do rewrite_durable[key]=value end end
                    if rewrite_mode=='THROW' then error('injected bootstrap storage exception') end
                    local keys={}
                    if rewrite_ack=='ALL' then for key in pairs(values) do table.insert(keys,key) end
                    elseif rewrite_ack=='OTHER' then keys={'PlayerCore'}
                    elseif rewrite_ack=='NIL' then keys=nil
                    elseif rewrite_ack=='MISSING_HISTORY' or rewrite_ack=='MISSING_RESOURCES' then
                        local missing=rewrite_ack=='MISSING_HISTORY' and 'RunHistory' or 'Resources'
                        for key in pairs(values) do if key~=missing then table.insert(keys,key) end end
                    end
                    return rewrite_mode=='ERROR' and 1000004 or 0,keys
                end
                -- Record unexpected writes/deletes even when authored code catches their errors.
                return setmetatable(storage,{__index=function(_,method)
                    return function()
                        table.insert(rewrite_unexpected_io,{owner=owner,method=method})
                        error('unexpected storage IO: '..owner..':'..method)
                    end
                end})
            end
            rewrite_storages={['rewrite-profile']=make_storage('rewrite-profile'),
                ['rewrite-user']=make_storage('rewrite-user')}
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(rewrite_storages[profile]~=nil,profile);return rewrite_storages[profile]
            end}
            -- Observe the real staged batch and its result, without choosing either.
            local stages=_PlayerDBManagerComponent.RunBootstrapMigrationStages
            _PlayerDBManagerComponent.RunBootstrapMigrationStages=function(self,context,payloads,keys)
                rewrite_last_input=copy(payloads);rewrite_last_batch=context.batch
                rewrite_pre_migration_batch=copy(context.batch)
                local result=stages(self,context,payloads,keys)
                rewrite_last_result=result
                return result
            end
            function rewrite_new_session()
                rewrite_components={}
                rewrite_owner={PlayerComponent={ProfileCode='rewrite-profile',UserId='rewrite-user'},
                    GetComponent=function(_,name) return rewrite_components[name] end}
                for _,descriptor in ipairs(rewrite_descriptors) do
                    local expected=descriptor.schemaVersion
                    -- Unrelated domains have already-current schemas. Their gameplay
                    -- validators/migrations are ports, as in the existing promotion fixture.
                    rewrite_components[descriptor.componentType]={PayloadJson='',_T={},Entity=rewrite_owner,
                        Hydrate=function(self,raw) self.PayloadJson=raw end,
                        GetData=function(self) return _HttpService:JSONDecode(self.PayloadJson) end,
                        CreateWorkingCopy=function(self) return _HttpService:JSONDecode(self.PayloadJson) end,
                        ValidatePayload=function(self) return self:GetData().schemaVersion==expected end,
                        MigrateToCurrent=function() return {ok=true,changed=false} end}
                end
                rewrite_history=setmetatable({Entity=rewrite_owner,_T={}},{__index=_RunHistoryComponent})
                rewrite_components['script.RunHistoryComponent']=rewrite_history
                rewrite_components['script.CharacterDataComponent'].ReconcileRunLocks=function()
                    return {changed=false} end
                rewrite_manager=setmetatable({Entity=rewrite_owner,_T={}},{__index=_PlayerDBManagerComponent})
                rewrite_coordinator=setmetatable({Entity=rewrite_owner,_T={}},{__index=_PlayerSaveCoordinatorComponent})
                rewrite_bridge=setmetatable({Entity=rewrite_owner,SecurityReady=true,_T={}},
                    {__index=_GameRequestBridgeComponent})
                rewrite_components['script.PlayerDBManagerComponent']=rewrite_manager
                rewrite_components['script.PlayerSaveCoordinatorComponent']=rewrite_coordinator
                rewrite_components['script.PlayerIdentityComponent']={MatchesCurrentPlayer=function() return true end}
                _AccountLoginHookRegistryLogic.Hooks={}
                for index,id in ipairs(_AccountLoginHookRegistryLogic.RequiredHookIds) do
                    _AccountLoginHookRegistryLogic:RegisterOrdered(id,index,function(owner)
                        assert(owner==rewrite_owner and not rewrite_manager.RequestReady)
                        assert(rewrite_manager.LoadComplete and rewrite_manager.LoadSucceeded)
                        rewrite_hooks=rewrite_hooks+1
                    end)
                end
            end
            function rewrite_assert_blocked()
                assert(not rewrite_manager.IsLoading and not rewrite_manager.LoadComplete)
                assert(not rewrite_manager.LoadSucceeded and not rewrite_manager.RequestReady)
                assert(rewrite_manager.LoadRetryTimerId==0 and rewrite_manager.AutosaveTimerId==0)
                assert(rewrite_hooks==0 and #rewrite_timers==0)
                local writes=rewrite_writes
                assert(not rewrite_manager:SaveAllAndWait('FAILED_BOOTSTRAP'))
                assert(not rewrite_manager:SaveDomainsAtomicAndWait({'RunHistory'},'FAILED_BOOTSTRAP'))
                rewrite_manager:SaveDirtySerialized('PERIODIC_5M')
                assert(not rewrite_coordinator:SaveAtomicKeysAndWait({'RunHistory'},'FAILED_BOOTSTRAP'))
                assert(rewrite_coordinator:RunAccountOperation('FAILED_BOOTSTRAP',false,function()
                    error('mutation executed after failed bootstrap') end).code=='PROFILE_NOT_LOADED')
                assert(_GameRequestBridgeSupportLogic:AuthorizeRead(rewrite_bridge,'rewrite-user',
                    'rewrite-read-001')=='LOAD_NOT_READY')
                assert(rewrite_writes==writes)
            end
            function rewrite_assert_ready()
                assert(rewrite_manager.LoadComplete and rewrite_manager.LoadSucceeded and rewrite_manager.RequestReady)
                assert(not rewrite_manager.IsLoading and rewrite_manager.LoadRetryTimerId==0)
                assert(rewrite_hooks==#_AccountLoginHookRegistryLogic.RequiredHookIds)
                -- The 30s exploration checkpoint timer was removed with the legacy writer; only autosave remains.
                assert(#rewrite_timers==1 and rewrite_timers[1].kind=='autosave')
                local previousOperation=rewrite_bridge._T.activeOperation
                rewrite_bridge._T.activeOperation='RequestScreenData'
                assert(_GameRequestBridgeSupportLogic:AuthorizeRead(rewrite_bridge,'rewrite-user',
                    'rewrite-read-002')=='OK')
                rewrite_bridge._T.activeOperation=previousOperation
                assert(_HttpService:JSONDecode(rewrite_durable.RunHistory).storageCodec=='RUN_HISTORY_ROWS_1')
                assert(not rewrite_coordinator:IsDirty())
            end
            rewrite_new_session()
        ''')
        self.h, self.lua = harness, lua
        return lua

    def assert_history_preserved(self):
        lua = self.lua
        actual = json.loads(lua.eval("_HttpService:JSONEncode(rewrite_history:GetData())"))
        expected = json.loads(lua.globals().rewrite_logical.RunHistory)
        self.assertEqual(expected, actual)
        for key, value in lua.globals().rewrite_original.items():
            if key not in {"RunHistory", "PlayerCore"}:
                self.assertEqual(value, lua.globals().rewrite_durable[key], key)

    def test_postcommit_login_write_budget_alert_does_not_revoke_loaded_account(self):
        lua = self.make_case()
        lua.execute('''
            budget_events={}
            _ResilienceReportLogic={Record=function(_,owner,event)
                if event.eventType=='WRITE_BUDGET_EXCEEDED' then
                    assert(owner==rewrite_owner);table.insert(budget_events,event)
                end
            end}
            local activate=rewrite_manager.SupportFinalizeBootstrapSuccess
            rewrite_manager.SupportFinalizeBootstrapSuccess=function(self,...)
                self.LoginBootstrapWriteCalls=2
                return activate(self,...)
            end
            rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
            assert(rewrite_kicks==0 and rewrite_writes==1 and rewrite_reads==1)
            assert(#budget_events==1 and budget_events[1].code=='LOGIN_WRITE_BUDGET_EXCEEDED')
            assert(budget_events[1].ruleId=='PERSIST.LOGIN.WRITE_BUDGET'
                and budget_events[1].requestPhase=='POST_COMMIT'
                and budget_events[1].action=='CONTINUE_CONFIRMED_LOGIN')
            assert(rewrite_manager._T.protectedShell==nil)
        ''')
        self.assert_history_preserved()

    def test_login_budget_observer_and_report_exceptions_cannot_fail_confirmed_login(self):
        for report_throws in (False, True):
            with self.subTest(report_throws=report_throws):
                lua = self.make_case()
                lua.globals().budget_report_throws = report_throws
                lua.execute('''
                    budget_events=0
                    _PersistenceBootstrapWriteBatchLogic.ReportLoginWriteBudget=function()
                        error('private diagnostic exception')end
                    _ResilienceReportLogic={Record=function(_,owner,event)
                        if event.eventType=='WRITE_BUDGET_EXCEEDED' then
                            budget_events=budget_events+1
                            assert(event.code=='LOGIN_WRITE_BUDGET_OBSERVATION_FAILED')
                            if budget_report_throws then error('private transport exception')end
                        end
                    end}
                    rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
                    assert(budget_events==1 and rewrite_writes==1 and rewrite_reads==1 and rewrite_kicks==0)
                    for _,message in ipairs(rewrite_logs)do assert(not string.find(message,'private',1,true))end
                ''')
                self.assert_history_preserved()

    def test_normal_login_budget_has_no_alert_or_additional_storage(self):
        lua = self.make_case()
        lua.execute('''
            budget_events=0
            _ResilienceReportLogic={Record=function(_,owner,event)
                if event.eventType=='WRITE_BUDGET_EXCEEDED' then budget_events=budget_events+1 end
            end}
            rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
            assert(budget_events==0 and rewrite_writes==1 and rewrite_reads==1 and rewrite_kicks==0)
        ''')
        self.assert_history_preserved()

    def install_presentation_repair_case(self, bundled=False):
        lua = self.make_case()
        self.h.load_class('PlayerResourceMigrationSupportLogic')
        lua.globals().repair_bundled = bundled
        lua.execute('''
            _ResiliencePolicyLogic={IsEnabled=function(_,flag)
                return flag=='RESILIENCE_REPAIR_AUDIO_V1_ENABLED' or flag=='RESILIENCE_REPAIR_DISPLAY_V1_ENABLED' end}
            _ResourceLedgerCatalogLogic={GetStore=function()return 'WALLET'end}
            _ResourceEconomyCatalogLogic={EnsureLoaded=function()return true end,
                BuildInitialWallet=function()return {schemaVersion=1,ore=0,
                    low_mana_stone=0,mid_mana_stone=0,high_mana_stone=0}end,
                GetNumber=function(_,key)return ({ENERGY_MAX=100,ENERGY_RECHARGE_INTERVAL_MS=1000,
                    ENERGY_COST_PER_EXPEDITION=10})[key]end}
            _EntitlementStateDomainLogic={EnsureData=function()return {ok=true,changed=false}end}
            local data={schemaVersion=4,dataVersion=7,gold=77,wallet={schemaVersion=1,ore=123},
                appliedOps={schemaVersion=1,['old-receipt']=true},
                financialOps={schemaVersion=1,pending={status='DEBITED',fingerprint='keep'}},unknown={keep=true}}
            assert(_PlayerResourceMigrationSupportLogic:SupportMigrateToCurrent(data,{}).ok)
            repair_ledger_normalizations=0
            local normalize=_PlayerResourceSupportLogic.SupportNormalizeAppliedLedger
            _PlayerResourceSupportLogic.SupportNormalizeAppliedLedger=function(self,...)
                repair_ledger_normalizations=repair_ledger_normalizations+1
                return normalize(self,...)
            end
            data.audioSettings={schemaVersion=1,masterVolume='invalid',bgmVolume=0.25,sfxVolume=9,extra='retain'}
            data.displaySettings='invalid'
            repair_original_resource=_HttpService:JSONEncode(data)
            rewrite_durable.Resources=repair_original_resource
            if repair_bundled then
                _PersistenceAccountLayoutLogic.EnableBundleMigrations=true
                local state=_PersistenceAccountLayoutLogic:Expand(rewrite_durable,{'PlayerCore','Resources'}).state
                local packed=_PersistenceAccountLayoutLogic:Prepare(state,rewrite_durable,{'PlayerCore','Resources'},true)
                assert(packed.ok);rewrite_durable.PlayerCore=packed.values.PlayerCore
                _PersistenceAccountLayoutLogic.EnableBundleMigrations=false
            end
            repair_source=repair_bundled and 'PlayerCore' or 'Resources'
            repair_original_physical=rewrite_durable[repair_source]
            local create=rewrite_new_session
            rewrite_new_session=function()
                create()
                local resource=rewrite_components['script.PlayerResourceComponent']
                resource.MigrateToCurrent=function(self)
                    local result=_PlayerResourceMigrationSupportLogic:SupportMigrateToCurrent(self:CreateWorkingCopy(),{})
                    if result.payloadJson~=nil then self.PayloadJson=result.payloadJson end
                    return result
                end
            end
            rewrite_new_session()
            function repair_assert_preserved()
                local copies=0
                for key,raw in pairs(rewrite_durable)do
                    if string.sub(key,1,24)=='quarantine:presentation:' then
                        copies=copies+1;assert(raw==repair_original_physical,'quarantine must retain exact physical bytes')
                    end
                end
                assert(copies==1,'repair must create one atomic source copy')
                local data=rewrite_components['script.PlayerResourceComponent']:GetData()
                assert(data.gold==77 and data.wallet.ore==123 and data.appliedOps['old-receipt'])
                assert(data.financialOps.pending.fingerprint=='keep' and data.unknown.keep)
                assert(data.audioSettings.masterVolume==1 and data.audioSettings.bgmVolume==0.25)
                assert(data.audioSettings.sfxVolume==1 and data.audioSettings.extra=='retain')
                assert(data.displaySettings.reducedMotion==false)
                assert(repair_ledger_normalizations==0,'presentation repair must not prune economic receipts')
            end
        ''')
        return lua

    def test_presentation_repair_preserves_source_and_loads_without_kick_on_legacy_and_bundled_accounts(self):
        for bundled in (False, True):
            with self.subTest(bundled=bundled):
                lua = self.install_presentation_repair_case(bundled)
                lua.execute('''
                    rewrite_manager:LoadAndBootstrap();rewrite_assert_ready();repair_assert_preserved()
                    assert(rewrite_kicks==0 and rewrite_writes==1)
                    assert(#rewrite_last_batch.quarantineKeys==1 and rewrite_last_batch.quarantineKeys[1]=='Resources')
                    rewrite_hooks=0;rewrite_timers={};rewrite_new_session()
                    rewrite_manager:LoadAndBootstrap();rewrite_assert_ready();repair_assert_preserved()
                    assert(rewrite_writes==1 and rewrite_kicks==0,'clean reload must not repair or create another copy')
                ''')

    def test_presentation_repair_failed_transaction_cannot_overwrite_source_without_copy(self):
        for persisted in (False, True):
            with self.subTest(persisted=persisted):
                lua = self.install_presentation_repair_case()
                lua.globals().rewrite_persist = persisted
                lua.execute("rewrite_mode='ERROR';rewrite_manager:LoadAndBootstrap();rewrite_assert_blocked()")
                lua.execute('''
                    local sent=rewrite_batches[1]
                    assert(sent.Resources~=repair_original_resource)
                    assert(sent['quarantine:presentation:rewrite-session:Resources']==repair_original_resource)
                    if not rewrite_persist then
                        assert(rewrite_durable.Resources==repair_original_resource)
                        assert(rewrite_durable['quarantine:presentation:rewrite-session:Resources']==nil)
                    end
                    rewrite_persist=true;rewrite_mode='OK';rewrite_hooks=0;rewrite_timers={};rewrite_new_session()
                    rewrite_manager:LoadAndBootstrap();rewrite_assert_ready();repair_assert_preserved()
                ''')

    def test_presentation_repair_flags_off_preserve_source_without_copy_or_repair(self):
        for enabled_audio in (False, True):
            with self.subTest(enabled_audio=enabled_audio):
                lua = self.install_presentation_repair_case()
                lua.globals().repair_audio_enabled = enabled_audio
                lua.execute('''
                    _ResiliencePolicyLogic.IsEnabled=function(_,flag)
                        return repair_audio_enabled and flag=='RESILIENCE_REPAIR_AUDIO_V1_ENABLED' end
                    local before=rewrite_durable.Resources
                    rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
                    assert(rewrite_kicks==0 and rewrite_durable.Resources==before)
                    local reason=repair_audio_enabled and 'MIGRATION_RESOURCE_DISPLAY_REPAIR_DISABLED'
                        or 'MIGRATION_RESOURCE_AUDIO_REPAIR_DISABLED'
                    assert(rewrite_manager._T.loadIsolatedDomains.Resources==reason)
                    for _,values in ipairs(rewrite_batches)do
                        assert(values.Resources==nil)
                        for key,_ in pairs(values)do assert(string.sub(key,1,11)~='quarantine:')end
                    end
                    assert(repair_ledger_normalizations==0)
                ''')

    def test_economic_failure_keeps_leaf_reason_and_does_not_apply_presentation_defaults(self):
        lua = self.install_presentation_repair_case()
        lua.execute('''
            local data=_HttpService:JSONDecode(rewrite_durable.Resources)
            data.paidDimensionCrystal='broken-economic-evidence'
            rewrite_durable.Resources=_HttpService:JSONEncode(data)
            local before=rewrite_durable.Resources
            rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
            assert(rewrite_kicks==0 and rewrite_durable.Resources==before)
            assert(rewrite_manager._T.loadIsolatedDomains.Resources=='MIGRATION_RESOURCE_PAID_CRYSTAL_INVALID')
            assert(rewrite_coordinator._T.isolatedDomains.Resources~=nil)
            assert(rewrite_coordinator._T.isolatedDomains.PlayerCore~=nil)
            assert(rewrite_components['script.PlayerResourceComponent'].PayloadJson==before)
            assert(repair_ledger_normalizations==0)
            -- Only the independent, pre-existing history codec upgrade may write.
            assert(rewrite_writes==1 and #rewrite_last_batch.keys==1 and rewrite_last_batch.keys[1]=='RunHistory')
            for _,values in ipairs(rewrite_batches) do
                assert(values.Resources==nil and values.PlayerCore==nil)
                for key,_ in pairs(values) do assert(string.sub(key,1,11)~='quarantine:') end
            end
        ''')

    def test_current_codec_upgrade_commits_once_and_clean_reload_skips_write(self):
        lua = self.make_case()
        lua.execute('''
            rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
            assert(rewrite_writes==1 and rewrite_reads==1)
            assert(#rewrite_last_batch.keys==1 and rewrite_last_batch.keys[1]=='RunHistory')
            assert(rewrite_last_batch.validated and rewrite_last_batch.stages[1]=='codecRewrite:1')
            assert(rewrite_last_input.RunHistory==rewrite_original.RunHistory)
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_writes==1 and rewrite_reads==1,'completed load executed again')
            rewrite_hooks=0;rewrite_timers={};rewrite_new_session()
            rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
            assert(rewrite_writes==1 and rewrite_reads==2 and #rewrite_last_batch.keys==0)
            assert(rewrite_manager.LoginBootstrapWriteCalls==0)
        ''')
        self.assert_history_preserved()

    def test_failed_upgrade_blocks_requests_and_fresh_load_retries_durable_input(self):
        for mode in ("ERROR", "THROW"):
            for persisted in (False, True):
                with self.subTest(mode=mode, persisted=persisted):
                    lua = self.make_case()
                    lua.globals().rewrite_mode = mode
                    lua.globals().rewrite_persist = persisted
                    lua.execute('''
                        rewrite_manager:LoadAndBootstrap();rewrite_assert_blocked()
                        assert(rewrite_writes==1 and rewrite_reads==1 and rewrite_kicks==0)
                        assert(rewrite_manager._T.pendingBootstrapCommit~=nil and rewrite_manager._T.protectedShell)
                        assert(rewrite_last_batch.validated and #rewrite_last_batch.keys==1)
                        assert(rewrite_last_input.RunHistory==rewrite_original.RunHistory)
                        if not rewrite_persist then assert(rewrite_durable.RunHistory==rewrite_original.RunHistory) end
                        expectedRewriteWrites=rewrite_persist and 1 or 2
                    ''')
                    self.assert_history_preserved()
                    lua.execute('''
                        rewrite_mode='OK';rewrite_persist=true;rewrite_new_session()
                        rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
                        assert(rewrite_reads==2 and rewrite_writes==expectedRewriteWrites)
                        assert(rewrite_manager.LoginBootstrapWriteCalls==expectedRewriteWrites-1)
                    ''')
                    self.assert_history_preserved()

    def test_incomplete_ack_blocks_readiness_even_when_all_values_were_stored(self):
        for ack in ("EMPTY", "NIL", "OTHER"):
            for persisted in (False, True):
                with self.subTest(ack=ack, persisted=persisted):
                    lua = self.make_case(backfill_owner=True)
                    lua.globals().rewrite_ack = ack
                    lua.globals().rewrite_persist = persisted
                    lua.execute('''
                        rewrite_manager:LoadAndBootstrap();rewrite_assert_blocked()
                        assert(rewrite_last_result.code=='BOOTSTRAP_WRITE_0')
                        assert(rewrite_manager.LoginBootstrapWriteCalls==1 and rewrite_writes==1)
                        assert(#rewrite_last_batch.keys==2 and rewrite_last_batch.keys[1]=='RunHistory')
                        assert(rewrite_last_batch.keys[2]=='PlayerCore' and rewrite_kicks==0)
                        assert(rewrite_manager._T.pendingBootstrapCommit~=nil and rewrite_manager._T.protectedShell)
                        if not rewrite_persist then
                            for key,value in pairs(rewrite_original) do assert(rewrite_durable[key]==value,key) end
                        end
                        expectedRewriteWrites=rewrite_persist and 1 or 2
                        committedCore=rewrite_persist and rewrite_durable.PlayerCore or nil
                        rewrite_ack='ALL';rewrite_persist=true;rewrite_new_session()
                        rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
                        assert(rewrite_writes==expectedRewriteWrites and rewrite_reads==2)
                        if committedCore then assert(rewrite_durable.PlayerCore==committedCore) end
                        assert(rewrite_manager.LoginBootstrapWriteCalls==expectedRewriteWrites-1)
                    ''')
                    self.assert_history_preserved()

    def assert_legacy_source_preserved(self, expected=None):
        globals_ = self.lua.globals()
        source = dict(globals_.rewrite_legacy_durable.items())
        self.assertEqual(dict(globals_.rewrite_original.items()) if expected is None else expected, source)
        self.assertEqual([globals_.rewrite_write_owners[i] for i in range(1, len(globals_.rewrite_write_owners) + 1)],
                         ["rewrite-profile"] * globals_.rewrite_writes)
        self.assertEqual(len(globals_.rewrite_unexpected_io), 0)

    def assert_legacy_destination_preserved(self):
        lua = self.lua
        # Copied domains are re-encoded by CollectPayloadsResult. Object key order
        # may change; preserve logical values here, but source bytes above stay exact.
        lua.execute('''
            rewrite_decoded_destination=_PersistenceDomainRegistryLogic:DecodePayloads(
                rewrite_durable,_PersistenceDomainRegistryLogic:GetStorageKeys())
            assert(rewrite_decoded_destination.ok,rewrite_decoded_destination.code)
            assert(#rewrite_decoded_destination.rewriteKeys==0)
        ''')
        decoded = lua.globals().rewrite_decoded_destination["values"]
        self.assertEqual(set(decoded.keys()), set(lua.globals().rewrite_logical.keys()))
        for key, raw in lua.globals().rewrite_logical.items():
            expected, actual = json.loads(raw), json.loads(decoded[key])
            if key == "PlayerCore":
                self.assertTrue(actual["publicOwnerId"])
                expected["publicOwnerId"] = actual["publicOwnerId"]
            self.assertEqual(expected, actual, key)
        self.assertEqual(json.loads(lua.globals().rewrite_logical.RunHistory),
                         json.loads(lua.eval("_HttpService:JSONEncode(rewrite_history:GetData())")))

    def assert_legacy_copy_batch(self):
        self.lua.execute('''
            assert(rewrite_storages['rewrite-profile']~=rewrite_storages['rewrite-user'])
            local before=rewrite_pre_migration_batch
            local batch=rewrite_last_batch
            assert(#before.keys==#rewrite_descriptors and #batch.keys==#rewrite_descriptors)
            assert(#before.stages==1 and before.stages[1]=='legacyOwnerCopy:'..#rewrite_descriptors)
            assert(batch.validated and #batch.stages==3)
            assert(batch.stages[1]==before.stages[1] and batch.stages[2]=='codecRewrite:1')
            assert(batch.stages[3]=='publicOwnerId:1')
            local seen={}
            for index,descriptor in ipairs(rewrite_descriptors) do
                local key=descriptor.key
                assert(before.keys[index]==key and batch.keys[index]==key and not seen[key],key)
                seen[key]=true
                assert(before.values[key]==rewrite_original[key],key)
                assert(rewrite_last_input[key]==rewrite_original[key],key)
                assert(batch.values[key]~=nil,key)
            end
            for key in pairs(batch.values) do assert(seen[key],key) end
            assert(_HttpService:JSONDecode(batch.values.RunHistory).storageCodec=='RUN_HISTORY_ROWS_1')
            local core=_HttpService:JSONDecode(batch.values.PlayerCore)
            assert(core.publicOwnerId~='' and core.publicOwnerId~=nil)
        ''')

    def test_legacy_copy_coalesces_upgrade_and_preserves_source_on_clean_reload(self):
        lua = self.make_case(backfill_owner=True, legacy_owner=True)
        lua.execute('''
            assert(next(rewrite_durable)==nil)
            rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
            assert(rewrite_writes==1 and rewrite_reads==2 and rewrite_manager.LoginBootstrapWriteCalls==1)
            assert(rewrite_read_owners[1]=='rewrite-profile' and rewrite_read_owners[2]=='rewrite-user')
        ''')
        self.assert_legacy_copy_batch()
        self.assert_legacy_source_preserved()
        self.assert_legacy_destination_preserved()
        committed = dict(lua.globals().rewrite_durable.items())
        lua.execute('''
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_writes==1 and rewrite_reads==2)
            rewrite_hooks=0;rewrite_timers={};rewrite_new_session()
            rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
            assert(rewrite_writes==1 and rewrite_reads==3 and rewrite_read_owners[3]=='rewrite-profile')
            assert(#rewrite_last_batch.keys==0 and #rewrite_last_batch.stages==0)
            assert(rewrite_manager.LoginBootstrapWriteCalls==0)
        ''')
        self.assertEqual(committed, dict(lua.globals().rewrite_durable.items()))
        self.assert_legacy_source_preserved()
        self.assert_legacy_destination_preserved()

    def assert_failed_legacy_copy_recovers(self, *, mode="OK", ack="ALL", persisted):
        lua = self.make_case(backfill_owner=True, legacy_owner=True)
        globals_ = lua.globals()
        globals_.rewrite_mode, globals_.rewrite_ack, globals_.rewrite_persist = mode, ack, persisted
        lua.execute('''
            rewrite_manager:LoadAndBootstrap();rewrite_assert_blocked()
            assert(rewrite_writes==1 and rewrite_reads==2 and rewrite_kicks==0)
            assert(rewrite_manager._T.pendingBootstrapCommit~=nil and rewrite_manager._T.protectedShell)
            assert(rewrite_read_owners[1]=='rewrite-profile' and rewrite_read_owners[2]=='rewrite-user')
        ''')
        self.assert_legacy_copy_batch()
        self.assert_legacy_source_preserved()
        self.assertEqual(json.loads(globals_.rewrite_logical.RunHistory),
                         json.loads(lua.eval("_HttpService:JSONEncode(rewrite_history:GetData())")))
        reason = "BOOTSTRAP_WRITE_-1" if mode == "THROW" else (
            "BOOTSTRAP_WRITE_1000004" if mode == "ERROR" else "BOOTSTRAP_WRITE_0")
        self.assertFalse(any("LOAD_TERMINAL" in entry for entry in globals_.rewrite_logs.values()))
        self.assertEqual(globals_.rewrite_last_result.code, reason)
        self.assertEqual(globals_.rewrite_manager.LoginBootstrapWriteCalls, 1)
        committed = dict(globals_.rewrite_durable.items())
        if persisted:
            self.assertEqual(set(committed), set(globals_.rewrite_original.keys()))
        else:
            self.assertEqual(committed, {})
        lua.execute('''
            rewrite_mode='OK';rewrite_ack='ALL';rewrite_persist=true;rewrite_new_session()
            rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
        ''')
        self.assertEqual(globals_.rewrite_writes, 1 if persisted else 2)
        self.assertEqual(globals_.rewrite_reads, 3 if persisted else 4)
        self.assertEqual(globals_.rewrite_read_owners[3], "rewrite-profile")
        self.assertEqual(globals_.rewrite_manager.LoginBootstrapWriteCalls, 0 if persisted else 1)
        if persisted:
            self.assertEqual(len(globals_.rewrite_last_batch["keys"]), 0)
            self.assertEqual(len(globals_.rewrite_last_batch["stages"]), 0)
            self.assertEqual(committed, dict(globals_.rewrite_durable.items()))
        else:
            self.assertEqual(globals_.rewrite_read_owners[4], "rewrite-user")
            self.assert_legacy_copy_batch()
        self.assert_legacy_source_preserved()
        self.assert_legacy_destination_preserved()

    def test_legacy_copy_error_or_exception_recovers_from_actual_destination(self):
        for mode in ("ERROR", "THROW"):
            for persisted in (False, True):
                with self.subTest(mode=mode, persisted=persisted):
                    self.assert_failed_legacy_copy_recovers(mode=mode, persisted=persisted)

    def test_bootstrap_exception_keeps_blocked_state_and_log_private(self):
        for error_kind in ("string", "object"):
            with self.subTest(error_kind=error_kind):
                lua = self.make_case(backfill_owner=True, legacy_owner=True)
                lua.globals().test_error_kind = error_kind
                lua.execute("""
                    local failure = 'private bootstrap payload'
                    if test_error_kind == 'object' then
                        failure = setmetatable({}, { __tostring = function()
                            error('error formatting must not run')
                        end })
                    end
                    rewrite_storages['rewrite-profile'].TransactSetAndWait = function()
                        error(failure)
                    end
                    rewrite_manager:LoadAndBootstrap()
                    rewrite_assert_blocked()
                    assert(not rewrite_manager.UnsafeSession and rewrite_kicks == 0)
                    assert(rewrite_manager._T.protectedShell and rewrite_manager._T.pendingBootstrapCommit.code == -1)
                    assert(not rewrite_manager._T.pendingBootstrapCommit.nativeCompleted)
                """)
                logs = list(lua.globals().rewrite_logs.values())
                self.assertFalse(any("LOAD_TERMINAL" in entry for entry in logs))
                self.assertFalse(any("private bootstrap payload" in entry for entry in logs))

    def test_legacy_copy_requires_ack_for_rewritten_and_unchanged_keys(self):
        for ack in ("MISSING_HISTORY", "MISSING_RESOURCES"):
            for persisted in (False, True):
                with self.subTest(ack=ack, persisted=persisted):
                    self.assert_failed_legacy_copy_recovers(ack=ack, persisted=persisted)

    def test_partial_profiles_are_not_copied_or_merged_from_legacy_source(self):
        for partial_owner in ("legacy", "current"):
            with self.subTest(partial_owner=partial_owner):
                lua = self.make_case(backfill_owner=True, legacy_owner=True)
                globals_ = lua.globals()
                lua.execute("assert(_PersistenceDomainRegistryLogic:GetDescriptor('Resources').legacy)")
                if partial_owner == "legacy":
                    lua.execute("rewrite_legacy_durable.Resources=nil")
                else:
                    lua.execute("rewrite_durable=copy(rewrite_original);rewrite_durable.Resources=nil")
                source = dict(globals_.rewrite_legacy_durable.items())
                destination = dict(globals_.rewrite_durable.items())
                if partial_owner == "legacy":
                    lua.execute('''
                        rewrite_manager:LoadAndBootstrap();rewrite_assert_blocked()
                        assert(rewrite_writes==0 and rewrite_kicks==0 and rewrite_last_batch==nil)
                        assert(rewrite_manager._T.protectedShell and rewrite_manager._T.pendingBootstrapCommit==nil)
                        assert(rewrite_history.PayloadJson=='')
                    ''')
                else:
                    lua.execute('''
                        rewrite_manager:LoadAndBootstrap();rewrite_assert_ready()
                        assert(rewrite_kicks==0 and rewrite_durable.Resources==nil)
                        assert(rewrite_manager._T.loadIsolatedDomains.Resources=='DOMAIN_MISSING')
                        assert(rewrite_components['script.PlayerResourceComponent'].PayloadJson=='')
                        assert(rewrite_coordinator._T.isolatedDomains.Resources~=nil)
                        assert(rewrite_writes==1 and #rewrite_last_batch.keys==1
                            and rewrite_last_batch.keys[1]=='RunHistory')
                        for _,values in ipairs(rewrite_batches) do
                            assert(values.Resources==nil and values.PlayerCore==nil)
                        end
                    ''')
                self.assertEqual(globals_.rewrite_reads, 2 if partial_owner == "legacy" else 1)
                self.assertEqual(globals_.rewrite_read_owners[1], "rewrite-profile")
                if partial_owner == "legacy":
                    self.assertTrue(any("LOAD_PROTECTED reason=LEGACY_USERID_PROFILE_PARTIAL" in entry
                                        for entry in globals_.rewrite_logs.values()))
                    self.assertEqual(destination, dict(globals_.rewrite_durable.items()))
                else:
                    current = dict(globals_.rewrite_durable.items())
                    self.assertEqual(set(destination), set(current))
                    self.assertEqual({k:v for k,v in destination.items() if k!='RunHistory'},
                                     {k:v for k,v in current.items() if k!='RunHistory'})
                    self.assertEqual(json.loads(globals_.rewrite_logical.RunHistory),
                                     json.loads(lua.eval('_HttpService:JSONEncode(rewrite_history:GetData())')))
                self.assert_legacy_source_preserved(source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
