import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness as _create_harness


EPHEMERAL_PENDING_SUPPORT_METHODS = {
    "SupportNormalizeAppliedOperations", "SupportNormalizePersistedSquadIds",
    "SupportCaptureEquipmentReservation", "SupportCopyEquipmentReservation",
    "SupportEnsureEphemeralAutoRuntimeState", "SupportIsEphemeralAutoHeader",
    "SupportValidateEphemeralAutoHeader", "SupportBuildEphemeralAutoHeader",
    "SupportPrepareEphemeralAutoRuntime", "SupportPublishEphemeralAutoRuntime",
    "SupportDiscardEphemeralAutoDraft", "SupportGetEphemeralAutoRuntime",
    "SupportRemoveEphemeralAutoRuntime", "SupportPrepareEphemeralDisconnectAbandon",
    "SupportPrepareEphemeralTerminalFencesForLeave",
}


def create_harness():
    """Adapt legacy regression calls to the current PendingJobSupportLogic ownership."""
    h = _create_harness()
    # Request steps now use the authored frame-budget boundary; no native wait is needed
    # while this storage-only harness has no active simulation budget.
    h.load_class("HeadlessCombatLogic", {"YieldSimulationFrame", "IsAtomicSimulation",
                                       "CanContinueSimulationFrame", "HasSimulationFrameBudget"})
    # Dispatch now pins the current league reward rule; execute that authored rule as well.
    integer_port = h.lua.globals()._SquadRuleCatalogLogic.GetInteger
    squad_rules = h.load_class("SquadRuleCatalogLogic", {"ResolveLeagueRewardRule"})
    squad_rules.GetInteger = integer_port
    original_load = h.load_class

    def empty_equipment_reservation(job):
        snapshot = job["snapshot"]
        members = [snapshot["memberIds"][i] for i in range(1, len(snapshot["memberIds"]) + 1)]
        return h.lua.table_from({
            "squadId": snapshot["squadId"], "memberIds": members,
            "itemIdsByMember": {member: [] for member in members},
        }, recursive=True)

    def load_class(name, methods=None):
        requested = None if methods is None else set(methods)
        if name == "PendingJobSupportLogic" and requested is not None:
            requested |= EPHEMERAL_PENDING_SUPPORT_METHODS
            previous = h.classes.pop(name, None)
            obj = original_load(name, requested)
            if previous is not None:
                for key, value in previous.items():
                    if obj[key] is None:
                        obj[key] = value
            return obj
        if name == "PendingJobComponent" and requested is not None:
            requested.add("GetAutoJobFromData")
        obj = original_load(name, requested)
        if name != "PendingJobComponent":
            return obj
        support = original_load("PendingJobSupportLogic", EPHEMERAL_PENDING_SUPPORT_METHODS)
        proxies = {
            "EnsureEphemeralAutoRuntimeState": ("SupportEnsureEphemeralAutoRuntimeState", True),
            "IsEphemeralAutoHeader": ("SupportIsEphemeralAutoHeader", False),
            "ValidateEphemeralAutoHeader": ("SupportValidateEphemeralAutoHeader", False),
            "BuildEphemeralAutoHeader": ("SupportBuildEphemeralAutoHeader", False),
            "PrepareEphemeralAutoRuntime": ("SupportPrepareEphemeralAutoRuntime", True),
            "PublishEphemeralAutoRuntime": ("SupportPublishEphemeralAutoRuntime", True),
            "DiscardEphemeralAutoDraft": ("SupportDiscardEphemeralAutoDraft", True),
            "GetEphemeralAutoRuntime": ("SupportGetEphemeralAutoRuntime", True),
            "RemoveEphemeralAutoRuntime": ("SupportRemoveEphemeralAutoRuntime", True),
            "PrepareEphemeralDisconnectAbandon": ("SupportPrepareEphemeralDisconnectAbandon", True),
            "PrepareEphemeralTerminalFencesForLeave": ("SupportPrepareEphemeralTerminalFencesForLeave", True),
        }
        for legacy_name, (support_name, takes_pending) in proxies.items():
            support_method = support[support_name]
            if legacy_name == "PrepareEphemeralAutoRuntime":
                obj[legacy_name] = (
                    lambda pending_jobs, job, session, frozen, reservation=None,
                    _method=support_method, _support=support:
                        _method(_support, pending_jobs, job, session, frozen,
                                reservation if reservation is not None else empty_equipment_reservation(job))
                )
                continue
            if takes_pending:
                obj[legacy_name] = (
                    lambda pending_jobs, *args, _method=support_method, _support=support:
                        _method(_support, pending_jobs, *args)
                )
            else:
                obj[legacy_name] = (
                    lambda _pending_jobs, *args, _method=support_method, _support=support:
                        _method(_support, *args)
                )
        return obj

    h.load_class = load_class
    return h


class EphemeralExplorationStage3Regression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self._entity_serial = 0
        self.master = self.h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe"})
        self.h.load_class("PendingJobSupportLogic", EPHEMERAL_PENDING_SUPPORT_METHODS)
        self.h.load_class("InventoryEquipmentBindingPolicyLogic", {"IsValidEquippedItem"})
        # League scoring is exercised by tools/msw/tests/league; these cases only need a no-pending-match port.
        self.lua.execute(r'''
        stage3_league_settle_calls = {}
        _LeagueApplicationSupportLogic = {
            SettleMatch=function(self, owner, runId) table.insert(stage3_league_settle_calls, 'MANUAL:' .. tostring(runId))
                return {ok=true, code='LEAGUE_NO_PENDING_MATCH'} end,
            SettleAutoMatch=function(self, owner, jobId) table.insert(stage3_league_settle_calls, 'AUTO:' .. tostring(jobId))
                return {ok=true, code='LEAGUE_NO_PENDING_MATCH'} end,
            ResolveEntryAfterAbandon=function() return {ok=true, code='OK'} end }
        ''')

    def _run_state(self):
        run_state = self.h.load_class("PlayerRunStateComponent", {
            "EnsureEphemeralRuntimeState", "IsEphemeralHeader", "BuildEphemeralHeader",
            "PrepareEphemeralRuntime", "PublishEphemeralRuntime", "DiscardEphemeralRuntimeDraft",
            "AttachEphemeralEquipmentReservation", "CheckExplorationEquipmentReservation",
            "GetEphemeralRuntimeData", "CreateEphemeralRuntimeWorkingCopy", "ReplaceEphemeralRuntimeData",
            "PrepareEphemeralDisconnectAbandon", "PrepareEphemeralTerminalFenceForLeave",
            "RestorePayload", "CreateWorkingCopy", "GetData", "Success", "BuildClientRun",
            "ProjectClientManual", "PrepareRunClaim", "Failure",
        })
        inventory = self.lua.table()
        inventory_data = self.lua.table_from({"items": {}, "equippedByCharacter": {}}, recursive=True)
        inventory["GetData"] = lambda _: inventory_data
        pending = self.lua.table()
        components = self.lua.table_from({
            "script.PlayerInventoryComponent": inventory,
            "script.PendingJobComponent": pending,
            "script.PlayerRunStateComponent": run_state,
        })
        entity = self.lua.table()
        self._entity_serial += 1
        entity["Id"] = "stage3-player-" + str(self._entity_serial)
        entity["GetComponent"] = lambda _, name: components[name]
        run_state["Entity"] = entity
        run_state.EnsureEphemeralRuntimeState(run_state)
        return run_state

    def _manual_full_data(self, state="ACTIVE_WAITING_INPUT", version=4):
        return self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 7, "ownerProfileCode": "profile", "version": version,
            "state": state, "lastActionId": "start-1", "lastActionKind": "START_RUN",
            "run": {
                "schemaVersion": 1, "runId": "run-1", "ownerProfileCode": "profile",
                "state": state, "version": version, "dungeonId": "DUN_LOW_FOREST",
                "dungeonName": "Forest", "dungeonGrade": "LOWER", "dungeonTheme": "FOREST",
                "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"],
                "rewardMode": "STANDARD", "settlementId": "claim:run-1",
                "startActionId": "start-1", "entryChargeOperationId": "manual-charge:start-1",
                "seed": 991, "pendingBattle": {"battleId": "b-1", "storageKey": "secret"},
                "manual": {"turn": 9, "elapsedTicks": 123, "rngState": 777, "bagMarker": "loot"},
            },
        }, recursive=True)

    def test_manual_header_keeps_identity_but_never_progress(self):
        run_state = self._run_state()
        prepared = run_state.PrepareEphemeralRuntime(
            run_state, self._manual_full_data(), "MANUAL", "MANUAL", "", 1)
        self.assertTrue(prepared["ok"])
        header = prepared["header"]
        run = header["run"]
        self.assertEqual(run["storageModel"], "EPHEMERAL_RUN_V1")
        self.assertEqual(run["runId"], "run-1")
        self.assertEqual(run["entryChargeOperationId"], "manual-charge:start-1")
        self.assertIsNone(run["manual"])
        self.assertIsNone(run["seed"])
        self.assertIsNone(run["pendingBattle"])
        self.assertNotIn("bagMarker", prepared["headerJson"])
        self.assertTrue(run_state.PublishEphemeralRuntime(run_state, "run-1", prepared["token"]))
        self.assertEqual(run_state.GetEphemeralRuntimeData(run_state, "run-1")["run"]["manual"]["turn"], 9)

    def _install_native_strict_encoder(self):
        # MSW native JSONEncode throws LEA-3001 UnknownType on an empty table nested in another table
        # (top-level {} is accepted). Measured in Maker 2026-09-27 (plan §19.10.1).
        original = self.lua.globals()._HttpService.JSONEncode
        lua_type = self.lua.globals().type

        def reject_nested_empty(value, depth=0):
            if lua_type(value) != "table":
                return
            entries = list(value.items())
            if depth > 0 and not entries:
                raise ValueError("LEA-3001 LuaTableToJsonType.UnknownType")
            for _, child in entries:
                reject_nested_empty(child, depth + 1)

        def strict(http, value):
            reject_nested_empty(value)
            return original(http, value)

        self.lua.globals()._HttpService.JSONEncode = strict

    def test_login_discards_pre_ephemeral_active_run_and_auto_job(self):
        # Legacy full ActiveRun bodies and checkpoint auto jobs are no longer playable or resumable.
        run_state = self._run_state()
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        legacy = self._manual_full_data(state="ACTIVE_WAITING_INPUT", version=12)
        legacy["run"]["pendingBattle"] = None
        run_state.RestorePayload(run_state, encode(legacy))
        cleaned = run_state.PrepareEphemeralDisconnectAbandon(run_state)
        self.assertTrue(cleaned["ok"])
        self.assertTrue(cleaned["changed"])
        self.assertTrue(cleaned["legacy"])
        self.assertEqual(cleaned["runId"], "run-1")
        after = run_state.CreateWorkingCopy(run_state)
        self.assertEqual(after["state"], "NONE")
        self.assertEqual(after["version"], 13)
        self.assertEqual(after["lastActionKind"], "LEGACY_RUN_DISCARD")
        support = self.h.load_class("PendingJobSupportLogic", EPHEMERAL_PENDING_SUPPORT_METHODS)
        pending_data = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 3,
            "jobs": {"schemaVersion": 1,
                     "AUTO:squad-1": {"jobId": "auto:legacy", "jobType": "AUTO_EXPLORATION", "state": "RUNNING",
                                      "liveAuto": True, "liveCheckpoint": {"kind": "LIVE_JOURNAL_V1"},
                                      "snapshot": {"squadId": "squad-1", "memberIds": ["c1"]}},
                     "LIFE:1": {"jobId": "JOB_1", "jobType": "HEAL_HEAVY", "state": "RUNNING"}},
        }, recursive=True)
        self.lua.globals().stage3_legacy_pending_data = pending_data
        pending = self.lua.eval('''{
            CreateWorkingCopy=function(self) return stage3_legacy_pending_data end,
            ReplaceData=function(self, data) stage3_legacy_pending_data = data end }''')
        removed = support.SupportPrepareEphemeralDisconnectAbandon(support, pending)
        self.assertTrue(removed["ok"])
        self.assertTrue(removed["changed"])
        self.assertEqual(removed["removed"][1]["jobId"], "auto:legacy")
        self.assertTrue(removed["removed"][1]["legacy"])
        jobs = self.lua.globals().stage3_legacy_pending_data["jobs"]
        self.assertIsNone(jobs["AUTO:squad-1"])
        self.assertEqual(jobs["LIFE:1"]["jobId"], "JOB_1")

    def test_unit_of_work_defer_keys_mark_dirty_without_immediate_write(self):
        uow = self.h.load_class("PersistenceUnitOfWorkLogic", {"ChangedEntries", "CanBufferExploration", "Commit", "Rollback"})
        self.lua.execute(r'''
        stage3_uow_saved, stage3_uow_dirty = {}, {}
        _LiveOpsObservationLogic = {ObserveCommit=function() end}
        _LiveOpsAnalyticsLogic = {ObserveCommit=function() end}
        stage3_uow_manager = {
            MarkDomainsDirty=function(self, keys) for _, k in ipairs(keys) do table.insert(stage3_uow_dirty, k) end end,
            SaveDomainsAtomicAndWait=function(self, keys, reason)
                for _, k in ipairs(keys) do table.insert(stage3_uow_saved, k) end return true end }
        function stage3_uow_work()
            local a = {PayloadJson='new-a', RestorePayload=function(self, v) self.PayloadJson=v end}
            local b = {PayloadJson='{"characters":[],"dataVersion":2}', RestorePayload=function(self, v) self.PayloadJson=v end}
            return {ok=true, manager=stage3_uow_manager, owner={}, entries={
                {target=a, domainKey='ActiveRun', payloadJson='old-a'},
                {target=b, domainKey='Characters', payloadJson='{"characters":[],"dataVersion":1}'}}}
        end
        ''')
        partial = uow.Commit(uow, self.lua.eval("stage3_uow_work()"),
            self.lua.table_from({"reason": "MANUAL_DISPATCH", "deferKeys": ["Characters"]}, recursive=True))
        self.assertTrue(partial["ok"])
        self.assertEqual(list(self.lua.globals().stage3_uow_saved.values()), ["ActiveRun"])
        self.assertEqual(sorted(self.lua.globals().stage3_uow_dirty.values()), ["ActiveRun", "Characters"])
        self.lua.execute("stage3_uow_saved, stage3_uow_dirty = {}, {}")
        deferred = uow.Commit(uow, self.lua.eval("stage3_uow_work()"),
            self.lua.table_from({"reason": "SETTLEMENT_ACK", "deferKeys": ["ActiveRun", "Characters"]}, recursive=True))
        self.assertTrue(deferred["ok"])
        self.assertTrue(deferred["deferred"])
        self.assertEqual(len(list(self.lua.globals().stage3_uow_saved.values())), 0)
        self.assertEqual(len(list(self.lua.globals().stage3_uow_dirty.values())), 2)
        # A paid receipt never defers: it must reach its receipt-bound atomic save.
        self.lua.execute('''stage3_uow_saved = {}
            stage3_uow_manager.SavePaidCrystalAndWait=function(self, keys) for _, k in ipairs(keys) do table.insert(stage3_uow_saved, k) end return true end''')
        paid = uow.Commit(uow, self.lua.eval("stage3_uow_work()"),
            self.lua.table_from({"reason": "PAID", "deferKeys": ["ActiveRun", "Characters"], "paidReceipt": {"id": "r"}}, recursive=True))
        self.assertTrue(paid["ok"])
        self.assertEqual(sorted(self.lua.globals().stage3_uow_saved.values()), ["ActiveRun", "Characters"])

    def test_manual_header_encodes_with_native_strict_encoder(self):
        self._install_native_strict_encoder()
        run_state = self._run_state()
        full = self._manual_full_data()
        full["run"]["pendingBattle"] = None
        prepared = run_state.PrepareEphemeralRuntime(run_state, full, "MANUAL", "MANUAL", "", 1)
        self.assertTrue(prepared["ok"])
        run = prepared["header"]["run"]
        self.assertIsNone(run["resultReport"])
        self.assertEqual(run["combat"]["status"], "PENDING")
        # Terminal header with empty combat/report/settlement facts must also encode.
        terminal = self._manual_full_data(state="FINISHED_UNCLAIMED", version=9)
        terminal["run"]["pendingBattle"] = None
        terminal["run"]["combat"] = self.lua.table()
        terminal["run"]["resultReport"] = self.lua.table()
        terminal["run"]["settlement"] = self.lua.table_from({"state": "COMPLETE", "reportFacts": self.lua.table()})
        header = run_state.BuildEphemeralHeader(run_state, terminal, "MANUAL", "MANUAL", "", 1)
        encoded = self.lua.globals()._HttpService.JSONEncode(self.lua.globals()._HttpService, header)
        self.assertIn('"storageModel":"EPHEMERAL_RUN_V1"', encoded)

    def test_disconnect_abandons_active_manual_but_preserves_terminal_draft(self):
        run_state = self._run_state()
        full = self._manual_full_data()
        full["run"]["pendingBattle"] = None
        prepared = run_state.PrepareEphemeralRuntime(run_state, full, "MANUAL", "MANUAL", "", 1)
        self.assertTrue(run_state.PublishEphemeralRuntime(run_state, "run-1", prepared["token"]))
        run_state.RestorePayload(run_state, prepared["headerJson"])
        abandoned = run_state.PrepareEphemeralDisconnectAbandon(run_state)
        self.assertTrue(abandoned["ok"])
        self.assertTrue(abandoned["changed"])
        self.assertEqual(abandoned["runId"], "run-1")
        self.assertEqual(run_state.CreateWorkingCopy(run_state)["state"], "NONE")

        prepared = run_state.PrepareEphemeralRuntime(run_state, full, "MANUAL", "MANUAL", "", 1)
        self.assertTrue(run_state.PublishEphemeralRuntime(run_state, "run-1", prepared["token"]))
        prepared["header"]["run"]["settlementDraftStorageKey"] = "manual-settlement-draft:run-1"
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        run_state.RestorePayload(run_state, encode(prepared["header"]))
        preserved = run_state.PrepareEphemeralDisconnectAbandon(run_state)
        self.assertTrue(preserved["ok"])
        self.assertFalse(preserved["changed"])
        self.assertTrue(preserved["preserved"])

    def test_manual_ordinary_command_never_opens_persistence_uow(self):
        app = self.h.load_class("ManualExplorationApplicationLogic", {"ManualCommand", "Result", "Failure"})
        self.lua.execute(r'''
        stage3_uow_calls = 0
        _PersistenceUnitOfWorkLogic = {
            Begin = function(self, owner, participants) stage3_uow_calls = stage3_uow_calls + 1; error('unexpected uow') end
        }
        _RequestPayloadCodecLogic = { ValidateExplorationCommand = function() return {ok=true} end }
        _ExplorationResultCodecLogic = {
            Result = function(self, value) return value end,
            Failure = function(self, code, key, version) return {ok=false,code=code,version=version,mutated=false} end
        }
        stage3_runtime_data = {schemaVersion=1,dataVersion=1,ownerProfileCode='profile',version=4,
            state='ACTIVE_WAITING_INPUT',lastActionId='old',run={runId='run-1',ownerProfileCode='profile',
            state='ACTIVE_WAITING_INPUT',version=4,pendingBattle=nil}}
        stage3_header = {schemaVersion=1,dataVersion=1,ownerProfileCode='profile',version=4,
            state='ACTIVE_WAITING_INPUT',run={runId='run-1',storageModel='EPHEMERAL_RUN_V1'}}
        stage3_run_state = {
            _T = {}, GetData=function() return stage3_header end,
            IsEphemeralHeader=function() return true end,
            GetAuthoritativeRunData=function() return stage3_runtime_data end,
            ReconcileMemberIdentities=function() return {ok=true,changed=false} end,
            CreateEphemeralRuntimeWorkingCopy=function() return copy(stage3_runtime_data) end,
            ApplyManualCommand=function(self, ownerCode, runId, command, argument, version, actionId, cells)
                stage3_runtime_data.version=version+1; stage3_runtime_data.run.version=version+1
                return {ok=true,code='OK',mutated=true,version=version+1,stopReason='INPUT',
                    run={runId=runId,state='ACTIVE_WAITING_INPUT',version=version+1,pendingBattleId=''}}
            end
        }
        stage3_owner = {PlayerComponent={ProfileCode='profile'}}
        function stage3_owner:GetComponent(name)
            if name=='script.PlayerRunStateComponent' then return stage3_run_state end
            if name=='script.PlayerResourceComponent' then return {} end
            if name=='script.CharacterDataComponent' then return {} end
            return nil
        end
        ''')
        owner = self.lua.globals().stage3_owner
        result = app.ManualCommand(app, owner, "run-1", "WAIT", "", 4, "step-1", None)
        self.assertTrue(result["ok"])
        self.assertEqual(self.lua.globals().stage3_uow_calls, 0)

    def test_manual_replay_stage_failure_restores_runtime_command(self):
        app = self.h.load_class("ManualExplorationApplicationLogic", {"ManualCommand", "Result", "Failure"})
        self.lua.execute(r'''
        stage3_manual_value=4
        stage3_manual_before={schemaVersion=1,dataVersion=1,ownerProfileCode='profile',version=4,
            state='ACTIVE_WAITING_INPUT',run={runId='run-1',ownerProfileCode='profile',state='ACTIVE_WAITING_INPUT',
            version=4,pendingBattle=nil}}
        stage3_manual_header={state='ACTIVE_WAITING_INPUT',version=4,run={runId='run-1',storageModel='EPHEMERAL_RUN_V1'}}
        stage3_manual_run_state={_T={},GetData=function() return stage3_manual_header end,
            IsEphemeralHeader=function() return true end,
            GetAuthoritativeRunData=function() return stage3_manual_before end,
            ReconcileMemberIdentities=function() return {ok=true,changed=false} end,
            CreateEphemeralRuntimeWorkingCopy=function()
                return {schemaVersion=1,dataVersion=1,ownerProfileCode='profile',version=stage3_manual_value,
                    state='ACTIVE_WAITING_INPUT',run={runId='run-1',ownerProfileCode='profile',
                    state='ACTIVE_WAITING_INPUT',version=stage3_manual_value}}
            end,
            ReplaceEphemeralRuntimeData=function(self,runId,data) stage3_manual_value=data.version; return true end,
            ApplyManualCommand=function(self,ownerCode,runId,command,argument,version,action,cells)
                stage3_manual_value=version+1
                return {ok=true,code='OK',mutated=true,version=version+1,
                    run={runId=runId,state='ACTIVE_WAITING_INPUT',version=version+1,pendingBattleId='b1'},
                    replay={schemaVersion=1}}
            end}
        stage3_manual_owner={PlayerComponent={ProfileCode='profile'}}
        function stage3_manual_owner:GetComponent(name)
            if name=='script.PlayerRunStateComponent' then return stage3_manual_run_state end
            if name=='script.PlayerResourceComponent' then return {} end
            if name=='script.CharacterDataComponent' then return {} end
            return nil
        end
        _RequestPayloadCodecLogic={ValidateExplorationCommand=function() return {ok=true} end}
        _ExplorationResultCodecLogic={Result=function(self,v) return v end,
            Failure=function(self,code,key,version) return {ok=false,code=code,version=version} end}
        _ExplorationBattleReplayPersistenceLogic={PrepareEphemeral=function() return {ok=false,code='REPLAY_STAGE_FAILED'} end}
        ''')
        result = app.ManualCommand(app, self.lua.globals().stage3_manual_owner,
                                   "run-1", "WAIT", "", 4, "step-fail", None)
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "REPLAY_STAGE_FAILED")
        self.assertEqual(self.lua.globals().stage3_manual_value, 4)

    def test_auto_header_and_ordinary_step_never_write_progress(self):
        pending = self.h.load_class("PendingJobComponent", {
            "EnsureEphemeralAutoRuntimeState", "IsEphemeralAutoHeader", "ValidateEphemeralAutoHeader",
            "BuildEphemeralAutoHeader", "PrepareEphemeralAutoRuntime", "PublishEphemeralAutoRuntime",
            "GetEphemeralAutoRuntime", "RemoveEphemeralAutoRuntime",
        })
        job = self.lua.table_from({
            "schemaVersion": 1, "jobId": "auto:1", "jobType": "AUTO_EXPLORATION", "state": "RUNNING",
            "dungeonId": "DUN_LOW_FOREST", "dungeonName": "Forest", "dungeonGrade": "LOWER",
            "dungeonTheme": "FOREST", "nodeMapId": "MAP", "directive": "BOSS", "rewardMode": "STANDARD",
            "seed": 55, "startedAtUtcMs": 100, "version": 1, "entryEnergyOperationId": "auto-energy:start",
            "snapshot": {"schemaVersion": 1, "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]},
            "result": {"status": "PENDING"}, "liveAuto": True,
        }, recursive=True)
        session = self.lua.table_from({"jobId": "auto:1", "finished": False, "steps": 0, "run": {"marker": "ram"}}, recursive=True)
        frozen = self.lua.table_from({"schemaVersion": 1, "combatants": [1], "secretFrozen": "ram-only"}, recursive=True)
        prepared = pending.PrepareEphemeralAutoRuntime(pending, job, session, frozen)
        self.assertTrue(prepared["ok"])
        header = prepared["header"]
        self.assertTrue(
            pending.ValidateEphemeralAutoHeader(pending, header),
            str(self.lua.globals()._HttpService.JSONEncode(self.lua.globals()._HttpService, header)))
        self.assertIsNone(header["seed"])
        self.assertIsNone(header["liveCheckpoint"])
        self.assertIsNone(header["strategyPlan"])
        self.assertTrue(pending.PublishEphemeralAutoRuntime(pending, "auto:1", prepared["token"]))

        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"Execute", "GetTuning"})
        self.lua.globals().stage3_pending = pending
        self.lua.execute(r'''
        stage3_auto_uow_calls = 0
        _PersistenceUnitOfWorkLogic = {
            Begin = function() stage3_auto_uow_calls = stage3_auto_uow_calls + 1; error('unexpected uow') end
        }
        _RequestPayloadCodecLogic = { ValidateExplorationCommand = function() return {ok=true} end }
        _ExplorationResultCodecLogic = {
            Result = function(self, value) return value end,
            Failure = function(self, code, key, version) return {ok=false,code=code,version=version} end
        }
        _ExplorationCheckpointStorageLogic = { RunRecordReferences = function() return {} end }
        stage3_pending_data = {jobs={AUTO=stage3_pending:BuildEphemeralAutoHeader(stage3_pending:GetEphemeralAutoRuntime('auto:1').job)}}
        stage3_pending.CreateWorkingCopy = function() return stage3_pending_data end
        stage3_pending.GetAutoJobFromData = function(self, data, squadId) return data.jobs.AUTO end
        stage3_owner_auto = {PlayerComponent={ProfileCode='profile'}}
        function stage3_owner_auto:GetComponent(name)
            if name=='script.PendingJobComponent' then return stage3_pending end
            return nil
        end
        ''')
        app.MaterializeDeferredCargo = self.lua.eval("function() return {ok=true,mutated=false} end")
        app.ReplayReferences = self.lua.eval("function() return {} end")
        app.PendingBattle = self.lua.eval("function() return nil end")
        app.Advance = self.lua.eval("function(self, session, job) session.steps=(session.steps or 0)+1; return {ok=true,code='OK',playerActed=true} end")
        app.Response = self.lua.eval("function(self, owner, job, session) return {ok=true,code='OK',version=job.version,job=job,steps=session.steps} end")
        owner = self.lua.globals().stage3_owner_auto
        result = app.Execute(app, owner, "auto:1", "AUTO_STEP", '{"squadId":"squad-1"}', 1, "step-1")
        self.assertTrue(result["ok"], str(result["code"]))
        self.assertEqual(self.lua.globals().stage3_auto_uow_calls, 0)
        self.assertEqual(pending.GetEphemeralAutoRuntime(pending, "auto:1")["job"]["version"], 2)

    def test_auto_dispatch_ephemeral_writer_skips_frozen_archive_and_checkpoint(self):
        pending = self.h.load_class("PendingJobComponent", {
            "AutoJobKey", "NormalizeAppliedOperations", "MarkAppliedOperation",
            "EnsureEphemeralAutoRuntimeState", "BuildEphemeralAutoHeader", "PrepareEphemeralAutoRuntime",
        })
        support = self.h.load_class("PendingJobSupportLogic", {"SupportPersistAutoJob"})
        self.lua.globals().stage3_pending_dispatch = pending
        self.lua.execute(r'''
        stage3_dispatch_archive_calls=0
        stage3_dispatch_checkpoint_calls=0
        _SharedEndgameStorageLogic={SaveUserJson=function()
            stage3_dispatch_archive_calls=stage3_dispatch_archive_calls+1
            return {ok=true,code='OK'}
        end}
        _LiveExplorationCheckpointStorageLogic={
            CanStartJournal=function() return true end,
            InitializeSession=function()
                stage3_dispatch_checkpoint_calls=stage3_dispatch_checkpoint_calls+1
                return {ok=true,reference={kind='SHOULD_NOT_EXIST'}}
            end
        }
        _AutoExplorationSimulationLogic={CreateInitialLiveSession=function(self,job,frozen)
            return {ok=true,code='OK',jobId=job.jobId,steps=0,finished=false,
                run={runId=job.jobId,manual={turn=0,bagMarker='ram-only'}}}
        end}
        stage3_dispatch_owner={PlayerComponent={ProfileCode='profile'}}
        stage3_dispatch_resources={RefundConsumedEnergy=function() error('unexpected refund') end}
        _PersistenceRuntimePolicyCatalogLogic={GetInteger=function() return 64 end}
        ''')
        data = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 1,
            "jobs": {"schemaVersion": 1},
            "appliedOps": {"schemaVersion": 1, "entries": {"schemaVersion": 1}},
            "appliedOpOrder": ["__ORDER_SENTINEL__"],
        }, recursive=True)
        frozen = self.lua.table_from({
            "schemaVersion": 1, "strategyPlan": {"directive": "BOSS"}, "secretFrozen": "ram-only",
        }, recursive=True)
        active = self.lua.table_from({"squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]}, recursive=True)
        dungeon = self.lua.table_from({
            "dungeonId": "DUN_LOW_FOREST", "displayName": "Forest", "grade": "LOWER",
            "themeId": "FOREST", "nodeMapId": "MAP",
        }, recursive=True)
        matched = self.lua.table_from({"userCount": 1, "npcCount": 2}, recursive=True)
        result = support.SupportPersistAutoJob(
            support, self.lua.globals().stage3_dispatch_owner, pending, data, frozen,
            "auto:dispatch", "auto-dispatch:auto:dispatch", "dispatch-action", "auto-energy:dispatch-action",
            1000, "squad-1", active, dungeon, "BOSS", "STANDARD", 77, matched, 3,
            self.lua.globals().stage3_dispatch_resources,
            self.lua.table_from({"squadId": "squad-1", "memberIds": ["c1", "c2", "c3"],
                                 "itemIdsByMember": {"c1": [], "c2": [], "c3": []}}, recursive=True))
        self.assertTrue(result["ok"], str(result["code"]))
        self.assertEqual(result["storageModel"], "EPHEMERAL_RUN_V1")
        self.assertEqual(self.lua.globals().stage3_dispatch_archive_calls, 0)
        self.assertEqual(self.lua.globals().stage3_dispatch_checkpoint_calls, 0)
        header = result["data"]["jobs"]["AUTO:squad-1"]
        self.assertEqual(header["storageModel"], "EPHEMERAL_RUN_V1")
        self.assertEqual(header["snapshotStorageKey"], "")
        self.assertIsNone(header["seed"])
        self.assertIsNone(header["liveCheckpoint"])
        self.assertNotIn("ram-only", result["payloadJson"])

    def test_league_auto_dispatch_uses_ephemeral_writer_without_checkpoint(self):
        # The legacy checkpoint/journal writer was removed: league squads use the same RAM-only runtime.
        h = create_harness()
        lua = h.lua
        h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe"})
        h.load_class("PendingJobSupportLogic", EPHEMERAL_PENDING_SUPPORT_METHODS)
        pending = h.load_class("PendingJobComponent", {
            "AutoJobKey", "NormalizeAppliedOperations", "MarkAppliedOperation",
            "EnsureEphemeralAutoRuntimeState", "BuildEphemeralAutoHeader", "PrepareEphemeralAutoRuntime",
        })
        support = h.load_class("PendingJobSupportLogic", {"SupportPersistAutoJob"})
        lua.execute(r'''
        _PersistenceRuntimePolicyCatalogLogic={GetInteger=function() return 64 end}
        _SharedEndgameStorageLogic={SaveUserJson=function() error('ephemeral dispatch must not archive') end}
        _LiveExplorationCheckpointStorageLogic=nil
        _AutoExplorationSimulationLogic={CreateInitialLiveSession=function(self,job,frozen)
            return {ok=true,code='OK',jobId=job.jobId,steps=0,finished=false,run={runId=job.jobId}}
        end}
        stage3_league_owner={PlayerComponent={ProfileCode='profile'}}
        stage3_league_resources={RefundConsumedEnergy=function() error('unexpected refund') end}
        ''')
        data = lua.table_from({
            "schemaVersion": 1, "dataVersion": 1,
            "jobs": {"schemaVersion": 1},
            "appliedOps": {"schemaVersion": 1, "entries": {"schemaVersion": 1}},
            "appliedOpOrder": ["__ORDER_SENTINEL__"],
        }, recursive=True)
        frozen = lua.table_from({"schemaVersion": 1}, recursive=True)
        active = lua.table_from({"squadId": "squad-league", "memberIds": ["c1", "c2", "c3"]}, recursive=True)
        dungeon = lua.table_from({
            "dungeonId": "DUN_LOW_FOREST", "displayName": "Forest", "grade": "LOWER",
            "themeId": "FOREST", "nodeMapId": "MAP",
        }, recursive=True)
        matched = lua.table_from({"userCount": 1, "npcCount": 2}, recursive=True)
        result = support.SupportPersistAutoJob(
            support, lua.globals().stage3_league_owner, pending, data, frozen,
            "auto:league", "auto-dispatch:auto:league", "dispatch-action", "auto-energy:dispatch-action",
            1000, "squad-league", active, dungeon, "BOSS", "STANDARD", 77, matched, 3,
            lua.globals().stage3_league_resources,
            lua.table_from({"squadId": "squad-league", "memberIds": ["c1", "c2", "c3"],
                            "itemIdsByMember": {"c1": [], "c2": [], "c3": []}}, recursive=True))
        self.assertTrue(result["ok"], str(result["code"]))
        self.assertEqual(result["storageModel"], "EPHEMERAL_RUN_V1")
        header = result["data"]["jobs"]["AUTO:squad-league"]
        self.assertEqual(header["storageModel"], "EPHEMERAL_RUN_V1")
        self.assertIsNone(header["liveCheckpoint"])

    def test_auto_terminal_settlement_returns_manual_command_compatible_result(self):
        pending = self.h.load_class("PendingJobComponent", {
            "EnsureEphemeralAutoRuntimeState", "IsEphemeralAutoHeader", "BuildEphemeralAutoHeader",
            "PrepareEphemeralAutoRuntime", "PublishEphemeralAutoRuntime", "GetEphemeralAutoRuntime",
        })
        job = self.lua.table_from({
            "schemaVersion": 1, "jobId": "auto:terminal-response", "jobType": "AUTO_EXPLORATION", "state": "RUNNING",
            "dungeonId": "DUN_LOW_FOREST", "dungeonName": "Forest", "dungeonGrade": "LOWER",
            "dungeonTheme": "FOREST", "nodeMapId": "MAP", "directive": "BOSS", "rewardMode": "STANDARD",
            "seed": 55, "startedAtUtcMs": 100, "version": 1, "entryEnergyOperationId": "auto-energy:start",
            "snapshot": {"schemaVersion": 1, "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]},
            "result": {"status": "PENDING"}, "liveAuto": True,
        }, recursive=True)
        session = self.lua.table_from({
            "jobId": "auto:terminal-response", "finished": False, "steps": 0,
            "run": {"runId": "auto:terminal-response", "parties": {},
                "liveNodePresentation": {"partyBefore": {"hpPercent": 50}}},
        }, recursive=True)
        frozen = self.lua.table_from({"schemaVersion": 1, "combatants": [1]}, recursive=True)
        prepared = pending.PrepareEphemeralAutoRuntime(pending, job, session, frozen)
        self.assertTrue(pending.PublishEphemeralAutoRuntime(pending, job["jobId"], prepared["token"]))

        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"Execute", "GetTuning"})
        self.lua.globals().stage3_pending_terminal = pending
        self.lua.execute(r'''
        _RequestPayloadCodecLogic = {ValidateExplorationCommand=function() return {ok=true} end}
        _ExplorationCheckpointStorageLogic = {RunRecordReferences=function() return {} end}
        _ExplorationResultCodecLogic = {
            Result=function(self, v)
                return {ok=v.ok,code=v.code,version=v.version or 0,payloadJson=_HttpService:JSONEncode(v),updateActiveVersion=true}
            end,
            Failure=function(self, code, key, version) return {ok=false,code=code,version=version,payloadJson=''} end
        }
        _ExplorationSettlementServiceLogic = {
            ClaimAuto=function(self, owner, squadId, jobId, actionId)
                -- Terminal preparation strips RAM-only display facts before persistence.
                local runtime=stage3_pending_terminal:GetEphemeralAutoRuntime(jobId)
                runtime.session.run.liveNodePresentation.partyBefore=nil
                return {ok=true,code='OK',version=3,payloadJson=_HttpService:JSONEncode({job={jobId=jobId,state='SETTLEMENT'}})}
            end
        }
        stage3_pending_terminal_data = {jobs={AUTO=stage3_pending_terminal:BuildEphemeralAutoHeader(
            stage3_pending_terminal:GetEphemeralAutoRuntime('auto:terminal-response').job)}}
        stage3_pending_terminal.CreateWorkingCopy=function() return stage3_pending_terminal_data end
        stage3_pending_terminal.GetAutoJobFromData=function(self, data, squadId) return data.jobs.AUTO end
        stage3_run_projection = {GetData=function() return {state='NONE',run={runId=''}} end, BuildClientRun=function(self, run) return run end}
        stage3_owner_terminal={PlayerComponent={ProfileCode='profile'}}
        function stage3_owner_terminal:GetComponent(name)
            if name=='script.PendingJobComponent' then return stage3_pending_terminal end
            if name=='script.PlayerRunStateComponent' then return stage3_run_projection end
            return nil
        end
        ''')
        app.MaterializeDeferredCargo = self.lua.eval("function() return {ok=true,mutated=false} end")
        app.ReplayReferences = self.lua.eval("function() return {} end")
        app.PendingBattle = self.lua.eval("function() return nil end")
        app.Advance = self.lua.eval("function(self, session, job) session.finished=true; return {ok=true,code='OK'} end")
        app.ProjectNodePresentation = self.lua.eval(r'''function(self, run, runId, version)
            return {sequence=1,partyBefore=copy(run.liveNodePresentation.partyBefore),
                rewardSummary={version=version,runId=runId,sourceActionId=runId..':node:1'}} end''')
        app.ProjectActivityReward = self.lua.eval(r'''function(self, session, runId, version)
            return {version=version,runId=runId,sourceActionId=runId..':input:1',sourceKind='RIVAL',outcome='LOSS'} end''')
        app.BuildRun = self.lua.eval(r'''function(self, owner, job, session, version)
            return {runId=job.jobId,state='FINISHED_UNCLAIMED',version=version,dungeonId=job.dungeonId,
                dungeonName=job.dungeonName,dungeonGrade=job.dungeonGrade,dungeonTheme=job.dungeonTheme,
                squadId=job.snapshot.squadId,memberIds=job.snapshot.memberIds,rewardMode=job.rewardMode,
                pendingBattleId='',manual={turn=1}}
        end''')
        result = app.Execute(app, self.lua.globals().stage3_owner_terminal, job["jobId"], "AUTO_STEP",
                             '{"squadId":"squad-1"}', 1, "terminal-step")
        self.assertTrue(result["ok"])
        payload = self.lua.globals()._HttpService.JSONDecode(self.lua.globals()._HttpService, result["payloadJson"])
        self.assertTrue(payload["autoSettled"])
        self.assertTrue(payload["autoFinished"])
        self.assertEqual(payload["run"]["runId"], job["jobId"])
        self.assertEqual(payload["run"]["state"], "CLAIMED")
        self.assertIn("SETTLEMENT", payload["settlementPayloadJson"])
        self.assertEqual(payload["nodePresentation"]["partyBefore"]["hpPercent"], 50)
        self.assertEqual(payload["nodePresentation"]["rewardSummary"]["version"], 3)
        self.assertEqual(payload["activityRewardSummary"]["version"], 3)
        self.assertEqual(payload["activityRewardSummary"]["outcome"], "LOSS")

    def test_auto_step_failure_restores_runtime_progress(self):
        pending = self.h.load_class("PendingJobComponent", {
            "EnsureEphemeralAutoRuntimeState", "IsEphemeralAutoHeader", "BuildEphemeralAutoHeader",
            "PrepareEphemeralAutoRuntime", "PublishEphemeralAutoRuntime", "GetEphemeralAutoRuntime",
        })
        job = self.lua.table_from({
            "schemaVersion": 1, "jobId": "auto:fail", "jobType": "AUTO_EXPLORATION", "state": "RUNNING",
            "dungeonId": "DUN_LOW_FOREST", "dungeonName": "Forest", "dungeonGrade": "LOWER",
            "dungeonTheme": "FOREST", "nodeMapId": "MAP", "directive": "BOSS", "rewardMode": "STANDARD",
            "seed": 1, "startedAtUtcMs": 100, "version": 1, "entryEnergyOperationId": "auto-energy:start",
            "snapshot": {"schemaVersion": 1, "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]},
            "result": {"status": "PENDING"}, "liveAuto": True,
        }, recursive=True)
        session = self.lua.table_from({"jobId": "auto:fail", "finished": False, "steps": 0, "run": {"runId": "auto:fail"}}, recursive=True)
        prepared = pending.PrepareEphemeralAutoRuntime(pending, job, session,
                                                       self.lua.table_from({"schemaVersion": 1}, recursive=True))
        self.assertTrue(pending.PublishEphemeralAutoRuntime(pending, "auto:fail", prepared["token"]))
        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"Execute", "GetTuning"})
        self.lua.globals().stage3_pending_fail = pending
        self.lua.execute(r'''
        _RequestPayloadCodecLogic={ValidateExplorationCommand=function() return {ok=true} end}
        _ExplorationResultCodecLogic={Result=function(self,v) return v end,
            Failure=function(self,code,key,version) return {ok=false,code=code,version=version} end}
        _ExplorationCheckpointStorageLogic={RunRecordReferences=function() return {} end}
        stage3_pending_fail_data={jobs={AUTO=stage3_pending_fail:BuildEphemeralAutoHeader(
            stage3_pending_fail:GetEphemeralAutoRuntime('auto:fail').job)}}
        stage3_pending_fail.CreateWorkingCopy=function() return stage3_pending_fail_data end
        stage3_pending_fail.GetAutoJobFromData=function(self,data,squadId) return data.jobs.AUTO end
        stage3_auto_fail_owner={PlayerComponent={ProfileCode='profile'}}
        function stage3_auto_fail_owner:GetComponent(name)
            if name=='script.PendingJobComponent' then return stage3_pending_fail end
            return nil
        end
        ''')
        app.MaterializeDeferredCargo = self.lua.eval("function() return {ok=true,mutated=false} end")
        app.ReplayReferences = self.lua.eval("function() return {} end")
        app.PendingBattle = self.lua.eval("function() return nil end")
        app.Advance = self.lua.eval("function(self,session,job) session.steps=99; job.nextStepUtcMs=9999; return {ok=false,code='STEP_FAILED'} end")
        result = app.Execute(app, self.lua.globals().stage3_auto_fail_owner, "auto:fail", "AUTO_STEP",
                             '{"squadId":"squad-1"}', 1, "step-fail")
        self.assertFalse(result["ok"])
        runtime = pending.GetEphemeralAutoRuntime(pending, "auto:fail")
        self.assertEqual(runtime["session"]["steps"], 0)
        self.assertIsNone(runtime["job"]["nextStepUtcMs"])

        for fault in ("THROW", "TUNING_THROW", "INVALID_RESULT"):
            with self.subTest(fault=fault):
                runtime = pending.GetEphemeralAutoRuntime(pending, "auto:fail")
                runtime["session"]["steps"] = 0
                runtime["session"]["run"]["partialReward"] = None
                runtime["job"]["version"] = 1
                runtime["job"]["nextStepUtcMs"] = None
                self.lua.globals().stage3_step_fault = fault
                app.Advance = self.lua.eval('''function(self,session,job)
                    session.steps=99;session.run.partialReward={quantity=7}
                    job.nextStepUtcMs=9999;job.version=99
                    if stage3_step_fault=='THROW' then error('catalog failed after mutation') end
                    if stage3_step_fault=='INVALID_RESULT' then return nil end
                    return {ok=true,code='OK'}
                end''')
                app.GetTuning = self.lua.eval('''function()
                    if stage3_step_fault=='TUNING_THROW' then error('tuning failed after mutation') end
                    return {stepInterval=1250,stepBudget=64}
                end''')
                protected = self.lua.eval('''function(app,owner)
                    return pcall(function() return app:Execute(owner,'auto:fail','AUTO_STEP',
                        '{"squadId":"squad-1"}',1,'step-exception') end)
                end''')
                executed, failed = protected(app, self.lua.globals().stage3_auto_fail_owner)
                self.assertTrue(executed, str(failed))
                self.assertFalse(failed["ok"])
                self.assertEqual(failed["version"], 1)
                runtime = pending.GetEphemeralAutoRuntime(pending, "auto:fail")
                self.assertEqual(runtime["session"]["steps"], 0)
                self.assertIsNone(runtime["session"]["run"]["partialReward"])
                self.assertEqual(runtime["job"]["version"], 1)
                self.assertIsNone(runtime["job"]["nextStepUtcMs"])

        self.lua.globals().stage3_step_fault = "CLEARED"
        app.Advance = self.lua.eval('''function(self,session,job)
            session.steps=session.steps+1;session.run.partialReward={quantity=7}
            return {ok=true,code='OK',playerActed=true}
        end''')
        retried = app.AdvanceRuntimeStep(app, runtime)
        self.assertTrue(retried["ok"])
        self.assertEqual(runtime["session"]["steps"], 1)
        self.assertEqual(runtime["session"]["run"]["partialReward"]["quantity"], 7)
        self.assertEqual(runtime["job"]["version"], 1)
        self.assertIsNotNone(runtime["job"]["nextStepUtcMs"])

    def test_ephemeral_takeover_has_one_commit_and_small_header(self):
        self.h.load_class('SharedBossEncounterDomainLogic', {'ClearAutoReplayObservers'})
        run_state = self._run_state()
        none = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 1, "ownerProfileCode": "profile", "version": 3,
            "state": "NONE", "lastActionId": "", "lastActionKind": "", "run": {"runId": "", "state": "NONE", "version": 3},
        }, recursive=True)
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        run_state.RestorePayload(run_state, encode(none))
        run_state.Success = self.lua.eval("function(self, run, version, mutated) return {ok=true,code='OK',run=run,version=version,mutated=mutated} end")

        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"TakeOverEphemeral"})
        job = self.lua.table_from({
            "jobId": "auto:1", "storageModel": "EPHEMERAL_RUN_V1", "version": 5,
            "dungeonId": "DUN_LOW_FOREST", "rewardMode": "STANDARD", "headerRevision": 1,
            "snapshot": {"squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]},
        }, recursive=True)
        session = self.lua.table_from({"run": {"autoMode": True, "liveAuto": True, "autoBattleReplays": [1],
            "environment": {"bossEncounters": {"boss": {"autoReplayObservers": {"P01": {"privateCursor": 23}}}}},
            "liveNodePresentation": {"activity": {"kind": "EVENT"},
                "partyBefore": {"privateSnapshot": "x" * 12000}, "partyAfter": {"privateSnapshot": "y" * 12000},
                "gatheringPhases": [{"partyAfter": {"privateSnapshot": "z" * 12000}}]}}}, recursive=True)
        runtime = self.lua.table_from({"job": job, "session": session}, recursive=True)
        runtime["equipmentReservation"] = self.lua.table_from({
            "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"],
            "itemIdsByMember": {"c1": ["snapshot-item-X"], "c2": [], "c3": []},
        }, recursive=True)
        data = self.lua.table_from({"dataVersion": 4, "jobs": {"AUTO:squad-1": {"jobId": "auto:1"}}}, recursive=True)
        self.lua.globals().stage3_run_state_real = run_state
        self.lua.globals().stage3_job = job
        self.lua.globals().stage3_session = session
        self.lua.globals().stage3_runtime = runtime
        self.lua.globals().stage3_data = data
        self.lua.execute(r'''
        stage3_takeover_commits = 0
        stage3_takeover_removes = 0
        stage3_characters = {SetRunLock=function() return true end}
        stage3_pending_takeover = {
            _T={ephemeralAutoRuns={['auto:1']=stage3_runtime},ephemeralAutoDrafts={}},
            AutoJobKey=function() return 'AUTO:squad-1' end,
            ReplaceData=function() end,
            BuildSupportHandle=function(self) return self end
        }
        local stage3_actual_remove=_PendingJobSupportLogic.SupportRemoveEphemeralAutoRuntime
        _PendingJobSupportLogic.SupportRemoveEphemeralAutoRuntime=function(self,pending,jobId)
            stage3_takeover_removes=stage3_takeover_removes+1
            return stage3_actual_remove(self,pending,jobId)
        end
        stage3_owner_takeover = {PlayerComponent={ProfileCode='profile'}}
        function stage3_owner_takeover:GetComponent(name)
            if name=='script.PlayerRunStateComponent' then return stage3_run_state_real end
            if name=='script.CharacterDataComponent' then return stage3_characters end
            if name=='script.PendingJobComponent' then return stage3_pending_takeover end
            if name=='script.PlayerLeagueComponent' then return nil end
            if name=='script.PlayerDBManagerComponent' then return {RequestReady=true,IsLoading=false,BlockUnsafeSaves=function() end} end
            return nil
        end
        _LeagueApplicationSupportLogic = {PreserveClaimedRunBeforeDispatch=function() return {ok=true} end}
        _PersistenceUnitOfWorkLogic = {
            Begin=function() return {ok=true} end,
            Rollback=function() end,
            Commit=function() stage3_takeover_commits=stage3_takeover_commits+1; return {ok=true} end
        }
        _ExplorationResultCodecLogic = {
            Result=function(self, v) return v end,
            Failure=function(self, code, key, version) return {ok=false,code=code,version=version} end
        }
        ''')
        app.BuildRun = self.lua.eval(r'''function(self, owner, job, session, version)
            assert(session.run.environment.bossEncounters.boss.autoReplayObservers==nil)
            assert(session.run.liveNodePresentation.partyBefore==nil)
            assert(session.run.liveNodePresentation.partyAfter==nil)
            assert(session.run.liveNodePresentation.gatheringPhases==nil)
            return {schemaVersion=1,runId=job.jobId,ownerProfileCode='profile',state='ACTIVE_WAITING_INPUT',version=version,
                dungeonId=job.dungeonId,dungeonName='Forest',dungeonGrade='LOWER',dungeonTheme='FOREST',squadId='squad-1',
                memberIds={'c1','c2','c3'},rewardMode='STANDARD',settlementId='claim:'..job.jobId,
                startActionId='auto-start',entryChargeOperationId='auto-energy:start',seed=42,
                manual={turn=5,elapsedTicks=90,bagMarker='preserve-me'}} end''')
        app.MaterializeTakeoverProgression = self.lua.eval("function() return {ok=true,code='OK'} end")
        result = app.TakeOverEphemeral(app, self.lua.globals().stage3_owner_takeover,
                                       self.lua.globals().stage3_pending_takeover, data, job, session, "take-1")
        self.assertTrue(result["ok"])
        self.assertEqual(self.lua.globals().stage3_takeover_commits, 1)
        self.assertEqual(self.lua.globals().stage3_takeover_removes, 1)
        persisted = run_state.CreateWorkingCopy(run_state)
        self.assertEqual(persisted["run"]["storageModel"], "EPHEMERAL_RUN_V1")
        self.assertIsNone(persisted["run"]["manual"])
        self.assertIsNone(persisted["run"]["seed"])
        self.assertIsNone(persisted["run"]["equipmentReservation"])
        runtime_manual = run_state.GetEphemeralRuntimeData(run_state, "auto:1")
        self.assertEqual(runtime_manual["run"]["manual"]["bagMarker"], "preserve-me")
        self.assertEqual(runtime_manual["run"]["currentMode"], "MANUAL")
        manual_sidecar = run_state["_T"]["ephemeralRuns"]["auto:1"]["equipmentReservation"]
        self.assertEqual(manual_sidecar["itemIdsByMember"]["c1"][1], "snapshot-item-X")

    def test_terminal_fences_store_exact_draft_but_only_small_owner_header(self):
        run_state = self._run_state()
        terminal = self._manual_full_data("FINISHED_UNCLAIMED", 8)
        terminal["run"]["state"] = "FINISHED_UNCLAIMED"
        terminal["run"]["pendingBattle"] = None
        terminal["run"]["winner"] = "PARTY"
        terminal["run"]["resultReport"] = self.lua.table_from({"summary": {"outcomeCode": "SUCCESS"}}, recursive=True)
        prepared = run_state.PrepareEphemeralRuntime(run_state, terminal, "MANUAL", "MANUAL", "", 1)
        self.assertTrue(run_state.PublishEphemeralRuntime(run_state, "run-1", prepared["token"]))
        run_state.RestorePayload(run_state, prepared["headerJson"])
        self.lua.globals().stage3_run_state_fence = run_state
        self.lua.execute(r'''
        stage3_draft_writes = 0
        stage3_draft_body = nil
        stage3_owner_fence = {PlayerComponent={ProfileCode='profile'}}
        _SharedEndgameStorageLogic = {
            SaveUserJson=function(self, owner, key, value)
                stage3_draft_writes=stage3_draft_writes+1; stage3_draft_body=value
                return {ok=true,code='OK'}
            end
        }
        stage3_run_state_fence.Entity = stage3_owner_fence
        ''')
        fenced = run_state.PrepareEphemeralTerminalFenceForLeave(run_state)
        self.assertTrue(fenced["ok"])
        self.assertTrue(fenced["changed"])
        self.assertEqual(self.lua.globals().stage3_draft_writes, 1)
        self.assertEqual(self.lua.globals().stage3_draft_body["runData"]["run"]["manual"]["bagMarker"], "loot")
        persisted = run_state.CreateWorkingCopy(run_state)
        self.assertEqual(persisted["run"]["settlementDraftStorageKey"], "manual-settlement-draft:run-1")
        self.assertIsNone(persisted["run"]["manual"])
        self.assertIsNone(persisted["run"]["seed"])

        pending = self.h.load_class("PendingJobComponent", {
            "EnsureEphemeralAutoRuntimeState", "IsEphemeralAutoHeader", "BuildEphemeralAutoHeader",
            "PrepareEphemeralAutoRuntime", "PublishEphemeralAutoRuntime", "GetEphemeralAutoRuntime",
            "PrepareEphemeralTerminalFencesForLeave", "RestorePayload", "CreateWorkingCopy", "ReplaceData",
        })
        job = self.lua.table_from({
            "schemaVersion": 1, "jobId": "auto:terminal", "jobType": "AUTO_EXPLORATION", "state": "RUNNING",
            "dungeonId": "DUN_LOW_FOREST", "dungeonName": "Forest", "dungeonGrade": "LOWER",
            "dungeonTheme": "FOREST", "nodeMapId": "MAP", "directive": "BOSS", "rewardMode": "STANDARD",
            "seed": 99, "startedAtUtcMs": 10, "version": 4, "entryEnergyOperationId": "auto-energy:x",
            "snapshot": {"schemaVersion": 1, "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]},
            "result": {"status": "PENDING"}, "liveAuto": True,
        }, recursive=True)
        session = self.lua.table_from({
            "jobId": "auto:terminal", "finished": True, "steps": 3, "summary": {"score": 1},
            "normalized": {"n": 1}, "run": {"turn": 7, "autoBattleReplays": [1], "parties": {"p": {"state": "DONE"}}},
        }, recursive=True)
        frozen = self.lua.table_from({
            "schemaVersion": 1, "combatants": [1], "contentVersion": "c", "balanceVersion": "b", "runRulesVersion": "r",
        }, recursive=True)
        auto_prepared = pending.PrepareEphemeralAutoRuntime(pending, job, session, frozen)
        self.assertTrue(pending.PublishEphemeralAutoRuntime(pending, "auto:terminal", auto_prepared["token"]))
        pending_data = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 2, "jobs": {"AUTO:squad-1": auto_prepared["header"]},
        }, recursive=True)
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        pending.RestorePayload(pending, encode(pending_data))
        self.lua.globals().stage3_pending_fence = pending
        self.lua.execute(r'''
        stage3_auto_draft_writes = 0
        stage3_auto_draft_body = nil
        _ExplorationCheckpointCodecLogic = {PendingBattle=function() return nil end}
        _AutoExplorationSimulationLogic = {
            BuildFrozenSimulationResult=function(self, run, summary, directive, normalized)
                return {ok=true,winner='PARTY',traceCount=1,signature='sig',report={summary={outcomeCode='SUCCESS'}},
                    run={turn=run.turn or 0,runRulesVersion='r'}}
            end
        }
        _SharedEndgameStorageLogic = {
            SaveUserJson=function(self, owner, key, value)
                stage3_auto_draft_writes=stage3_auto_draft_writes+1; stage3_auto_draft_body=value; return {ok=true}
            end
        }
        stage3_pending_fence.Entity = {PlayerComponent={ProfileCode='profile'}}
        ''')
        auto_fenced = pending.PrepareEphemeralTerminalFencesForLeave(pending)
        self.assertTrue(auto_fenced["ok"])
        self.assertTrue(auto_fenced["changed"])
        self.assertEqual(self.lua.globals().stage3_auto_draft_writes, 1)
        self.assertEqual(self.lua.globals().stage3_auto_draft_body["frozenSnapshot"]["runId"], "auto:terminal")
        stored = pending.CreateWorkingCopy(pending)["jobs"]["AUTO:squad-1"]
        self.assertEqual(stored["settlementDraftStorageKey"], "auto-settlement-draft:auto:terminal")
        self.assertIsNone(stored["seed"])
        self.assertIsNone(stored["liveCheckpoint"])

    def test_cold_login_never_restores_active_runtime_and_only_retries_durable_settlement(self):
        bootstrap = self.h.load_class("PlayerBootstrapLogic", {"RecoverEphemeralExplorationOnLogin"})
        self.lua.execute(r'''
        stage3_login_commits=0; stage3_login_clear_locks=0; stage3_login_claims=0; stage3_login_fail=''
        stage3_manager={LoadComplete=true,LoadSucceeded=true,FailLoad=function(self, code) stage3_login_fail=code; self.LoadSucceeded=false end}
        stage3_active_header={state='ACTIVE_WAITING_INPUT',version=3,run={runId='run-active',storageModel='EPHEMERAL_RUN_V1',settlementDraftStorageKey=''}}
        stage3_run_login={
            PayloadJson='run-before', GetData=function() return stage3_active_header end,
            IsEphemeralHeader=function() return true end,
            PrepareEphemeralDisconnectAbandon=function()
                stage3_active_header={state='NONE',version=4,run={runId='',state='NONE'}}
                return {ok=true,changed=true,runId='run-active'}
            end
        }
        stage3_pending_login={PayloadJson='pending-before',CreateWorkingCopy=function() return {jobs={}} end,
            BuildSupportHandle=function(self) return self end,
            PrepareEphemeralDisconnectAbandon=function() return {ok=true,changed=false,removed={}} end}
        stage3_chars_login={PayloadJson='chars-before',ClearRunLock=function() stage3_login_clear_locks=stage3_login_clear_locks+1 end}
        stage3_owner_login={PlayerComponent={ProfileCode='profile'}}
        function stage3_owner_login:GetComponent(name)
            if name=='script.PlayerDBManagerComponent' then return stage3_manager end
            if name=='script.PlayerRunStateComponent' then return stage3_run_login end
            if name=='script.PendingJobComponent' then return stage3_pending_login end
            if name=='script.CharacterDataComponent' then return stage3_chars_login end
            return nil
        end
        _PersistenceUnitOfWorkLogic={
            Begin=function() return {ok=true} end, Rollback=function() end,
            Commit=function() stage3_login_commits=stage3_login_commits+1; return {ok=true} end
        }
        _ExplorationSettlementServiceLogic={ClaimManual=function() stage3_login_claims=stage3_login_claims+1; return {ok=true} end}
        ''')
        bootstrap.RecoverEphemeralExplorationOnLogin(bootstrap, self.lua.globals().stage3_owner_login)
        self.assertEqual(self.lua.globals().stage3_login_claims, 0)
        self.assertEqual(self.lua.globals().stage3_login_clear_locks, 1)
        self.assertEqual(self.lua.globals().stage3_login_commits, 1)
        self.assertEqual(self.lua.globals().stage3_login_fail, "")

        self.lua.execute(r'''
        stage3_login_commits=0; stage3_login_clear_locks=0; stage3_login_claims=0; stage3_login_fail=''
        stage3_manager.LoadSucceeded=true
        stage3_active_header={state='FINISHED_UNCLAIMED',version=8,
            run={runId='run-terminal',storageModel='EPHEMERAL_RUN_V1',settlementDraftStorageKey='manual-settlement-draft:run-terminal'}}
        stage3_run_login.PrepareEphemeralDisconnectAbandon=function() return {ok=true,changed=false,preserved=true,runId='run-terminal'} end
        _ExplorationSettlementServiceLogic.ClaimManual=function(self, owner, profile, runId, version, action)
            stage3_login_claims=stage3_login_claims+1; return {ok=true,code='OK'}
        end
        ''')
        bootstrap.RecoverEphemeralExplorationOnLogin(bootstrap, self.lua.globals().stage3_owner_login)
        self.assertEqual(self.lua.globals().stage3_login_claims, 1)
        self.assertEqual(self.lua.globals().stage3_login_clear_locks, 0)
        self.assertEqual(self.lua.globals().stage3_login_commits, 0)
        self.assertEqual(self.lua.globals().stage3_login_fail, "")

    def test_takeover_commit_failure_restores_pending_and_run_state(self):
        # T-F1: Verify full before/after rollback across all participants on UoW Commit refusal
        run_state = self._run_state()
        none = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 1, "ownerProfileCode": "profile", "version": 3,
            "state": "NONE", "lastActionId": "", "lastActionKind": "", "run": {"runId": "", "state": "NONE", "version": 3},
        }, recursive=True)
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        run_state.RestorePayload(run_state, encode(none))

        pending = self.h.load_class("PendingJobComponent", {
            "AutoJobKey", "EnsureEphemeralAutoRuntimeState", "BuildEphemeralAutoHeader", "IsEphemeralAutoHeader",
            "ValidateEphemeralAutoHeader", "PrepareEphemeralAutoRuntime", "PublishEphemeralAutoRuntime", "GetEphemeralAutoRuntime",
            "RemoveEphemeralAutoRuntime", "RestorePayload", "ReplaceData", "CreateWorkingCopy", "GetData",
        })

        chars = self.h.load_class("CharacterDataComponent", {
            "RestorePayload", "CreateWorkingCopy", "ReplaceData", "SetRunLock", "ClearRunLock", "FindCharacter", "GetData",
        })
        chars.RestorePayload(chars, encode(self.lua.table_from({
            "schemaVersion": 2, "dataVersion": 1, "characters": [{"characterId": "c1", "runLockId": ""}, {"characterId": "c2", "runLockId": ""}, {"characterId": "c3", "runLockId": ""}]
        }, recursive=True)))

        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"TakeOverEphemeral"})
        job = self.lua.table_from({
            "schemaVersion": 1, "jobId": "auto:fail-commit", "jobType": "AUTO_EXPLORATION", "state": "RUNNING",
            "dungeonId": "DUN_LOW_FOREST", "dungeonName": "Forest", "dungeonGrade": "LOWER",
            "dungeonTheme": "FOREST", "nodeMapId": "MAP", "directive": "BOSS", "rewardMode": "STANDARD",
            "seed": 55, "startedAtUtcMs": 100, "version": 5, "entryEnergyOperationId": "auto-energy:start",
            "snapshot": {"schemaVersion": 1, "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]},
            "result": {"status": "PENDING"}, "liveAuto": True,
            "originMode": "LIVE_AUTO", "currentMode": "LIVE_AUTO", "headerRevision": 1,
            "storageModel": "EPHEMERAL_RUN_V1",
        }, recursive=True)
        session = self.lua.table_from({"jobId": "auto:fail-commit", "finished": False, "steps": 0, "run": {"autoMode": True, "liveAuto": True, "manual": {"turn": 5}}}, recursive=True)
        frozen = self.lua.table_from({"schemaVersion": 1, "combatants": [1]}, recursive=True)

        self.lua.execute(r'''
        _ExplorationRuleCatalogLogic = {
            GetInteger = function(self, key)
                if key == 'MANUAL_RUN_SQUAD_MEMBER_COUNT' then return 3 end
                return 1
            end
        }
        ''')

        pending.EnsureEphemeralAutoRuntimeState(pending)
        reserved = self.lua.table_from({
            "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"],
            "itemIdsByMember": {"c1": ["gear:fail-commit"], "c2": [], "c3": []},
        }, recursive=True)
        prep = pending.PrepareEphemeralAutoRuntime(pending, job, session, frozen, reserved)
        self.assertTrue(prep["ok"])
        pending.PublishEphemeralAutoRuntime(pending, "auto:fail-commit", prep["token"])
        runtime = pending.GetEphemeralAutoRuntime(pending, "auto:fail-commit")
        job = runtime["job"]
        session = runtime["session"]
        pending.RestorePayload(pending, encode(self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 4, "jobs": {
                "AUTO:squad-1": prep["header"]
            }
        }, recursive=True)))

        self.lua.globals().stage3_fail_run_state = run_state
        self.lua.globals().stage3_fail_pending = pending
        self.lua.globals().stage3_fail_chars = chars
        self.lua.execute(r'''
        stage3_fail_owner_takeover = {PlayerComponent = {ProfileCode = 'profile'}}
        function stage3_fail_owner_takeover:GetComponent(name)
            if name == 'script.PlayerRunStateComponent' then return stage3_fail_run_state end
            if name == 'script.PendingJobComponent' then return stage3_fail_pending end
            if name == 'script.CharacterDataComponent' then return stage3_fail_chars end
            if name == 'script.PlayerLeagueComponent' then return nil end
            if name == 'script.PlayerDBManagerComponent' then return {BlockUnsafeSaves = function() end} end
            return nil
        end
        _LeagueApplicationSupportLogic = {PreserveClaimedRunBeforeDispatch = function() return {ok = true} end}
        _PersistenceDomainRegistryLogic = {
            PendingJobsKey = 'PendingJobs', ActiveRunKey = 'ActiveRun', CharactersKey = 'Characters',
            InventoryKey = 'Inventory', ResourcesKey = 'Resources', LeagueKey = 'League', PlayerCoreKey = 'PlayerCore',
            QuestProgressKey = 'QuestProgress', AchievementProgressKey = 'AchievementProgress', GameplayFactOutboxKey = 'GameplayFactOutbox',
            GetDescriptor = function(_, k)
                if k == 'PendingJobs' then return {componentType = 'script.PendingJobComponent'} end
                if k == 'ActiveRun' then return {componentType = 'script.PlayerRunStateComponent'} end
                if k == 'Characters' then return {componentType = 'script.CharacterDataComponent'} end
                return nil
            end
        }
        _PersistenceUnitOfWorkLogic = {
            Begin = function(self, owner, participants)
                local entries = {}
                for _, p in ipairs(participants) do
                    table.insert(entries, {target = p.target, domainKey = p.domainKey, payloadJson = p.target.PayloadJson or ''})
                end
                return {ok = true, entries = entries, manager = {}}
            end,
            Rollback = function(self, uow)
                for _, e in ipairs(uow.entries) do e.target:RestorePayload(e.payloadJson) end
            end,
            Commit = function(self, uow, opt)
                self:Rollback(uow)
                return {ok = false, code = 'SAVE_FAILED'}
            end
        }
        _ExplorationResultCodecLogic = {
            Result = function(self, v) return v end,
            Failure = function(self, code, key, version) return {ok = false, code = code, version = version} end
        }
        ''')
        app.BuildRun = self.lua.eval(r'''function(self, owner, job, session, version)
            return {schemaVersion = 1, runId = job.jobId, ownerProfileCode = 'profile', state = 'ACTIVE_WAITING_INPUT', version = version,
                dungeonId = job.dungeonId, squadId = 'squad-1', memberIds = {'c1', 'c2', 'c3'}, rewardMode = 'STANDARD',
                manual = {turn = 5}} end''')
        app.MaterializeTakeoverProgression = self.lua.eval("function() return {ok = true, code = 'OK'} end")
        data = pending.CreateWorkingCopy(pending)
        result = app.TakeOverEphemeral(app, self.lua.globals().stage3_fail_owner_takeover,
                                       pending, data, job, session, "take-fail")
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "SAVE_FAILED")

        # Verify full restoration: pending still has job, run_state is still NONE, runtime preserved
        retained = pending.GetEphemeralAutoRuntime(pending, "auto:fail-commit")
        self.assertIsNotNone(retained)
        self.assertEqual(retained["equipmentReservation"]["itemIdsByMember"]["c1"][1], "gear:fail-commit")
        self.assertIsNone(run_state["_T"]["ephemeralDrafts"]["auto:fail-commit"])
        self.assertIsNone(run_state["_T"]["ephemeralRuns"]["auto:fail-commit"])
        self.assertEqual(run_state.GetData(run_state)["state"], "NONE")
        self.assertIn("auto:fail-commit", pending.PayloadJson)

    def test_takeover_explicit_quota_rejection_restores_and_keeps_ready(self):
        # T-F2: Native quota rejection confirms no key landed; restore RAM without an uncertainty barrier.
        run_state = self._run_state()
        none = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 1, "ownerProfileCode": "profile", "version": 3,
            "state": "NONE", "lastActionId": "", "lastActionKind": "", "run": {"runId": "", "state": "NONE", "version": 3},
        }, recursive=True)
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        run_state.RestorePayload(run_state, encode(none))

        pending = self.h.load_class("PendingJobComponent", {
            "AutoJobKey", "EnsureEphemeralAutoRuntimeState", "BuildEphemeralAutoHeader", "IsEphemeralAutoHeader",
            "ValidateEphemeralAutoHeader", "PrepareEphemeralAutoRuntime", "PublishEphemeralAutoRuntime", "GetEphemeralAutoRuntime",
            "RestorePayload", "ReplaceData", "CreateWorkingCopy",
        })

        chars = self.h.load_class("CharacterDataComponent", {
            "RestorePayload", "CreateWorkingCopy", "ReplaceData", "SetRunLock", "ClearRunLock", "FindCharacter", "GetData",
        })
        chars.RestorePayload(chars, encode(self.lua.table_from({
            "schemaVersion": 2, "dataVersion": 1, "characters": [{"characterId": "c1", "runLockId": ""}, {"characterId": "c2", "runLockId": ""}, {"characterId": "c3", "runLockId": ""}]
        }, recursive=True)))

        coord = self.h.load_class("PlayerSaveCoordinatorComponent", {
            "Initialize", "SaveAtomicKeysAndWait", "RunSerializedSave", "WriteAtomicKeysAndWait",
            "CanUseSingleKeyBatch", "IncludeBufferedExploration", "MarkDomainsDirty", "MarkDomainDirty",
            "IsDirty", "GetStorageKeys", "GetDirtyKeys", "SnapshotGenerations", "AcknowledgeSaved",
            "BuildByteReport", "PrepareInlineCheckpoints", "ConfirmExplorationPreparation",
            "CollectWritePayloads", "PrepareResourcesForPersistence",
        })

        self.h.load_class("PersistenceUnitOfWorkLogic", {
            "Begin", "Rollback", "Commit", "ChangedEntries", "CanBufferExploration",
        })

        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"TakeOverEphemeral"})
        job = self.lua.table_from({
            "schemaVersion": 1, "jobId": "auto:db-err", "jobType": "AUTO_EXPLORATION", "state": "RUNNING",
            "dungeonId": "DUN_LOW_FOREST", "dungeonName": "Forest", "dungeonGrade": "LOWER",
            "dungeonTheme": "FOREST", "nodeMapId": "MAP", "directive": "BOSS", "rewardMode": "STANDARD",
            "seed": 55, "startedAtUtcMs": 100, "version": 5, "entryEnergyOperationId": "auto-energy:start",
            "snapshot": {"schemaVersion": 1, "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]},
            "result": {"status": "PENDING"}, "liveAuto": True,
            "originMode": "LIVE_AUTO", "currentMode": "LIVE_AUTO", "headerRevision": 1,
            "storageModel": "EPHEMERAL_RUN_V1",
        }, recursive=True)
        session = self.lua.table_from({"jobId": "auto:db-err", "finished": False, "steps": 0, "run": {"autoMode": True, "liveAuto": True, "manual": {"turn": 5}}}, recursive=True)
        frozen = self.lua.table_from({"schemaVersion": 1, "combatants": [1]}, recursive=True)

        self.lua.execute(r'''
        _ExplorationRuleCatalogLogic = {
            GetInteger = function(self, key)
                if key == 'MANUAL_RUN_SQUAD_MEMBER_COUNT' then return 3 end
                return 1
            end
        }
        ''')

        pending.EnsureEphemeralAutoRuntimeState(pending)
        reserved = self.lua.table_from({
            "squadId": "squad-1", "memberIds": ["c1", "c2", "c3"],
            "itemIdsByMember": {"c1": ["gear:db-err"], "c2": [], "c3": []},
        }, recursive=True)
        prep = pending.PrepareEphemeralAutoRuntime(pending, job, session, frozen, reserved)
        self.assertTrue(prep["ok"])
        pending.PublishEphemeralAutoRuntime(pending, "auto:db-err", prep["token"])
        runtime = pending.GetEphemeralAutoRuntime(pending, "auto:db-err")
        job = runtime["job"]
        session = runtime["session"]
        pending.RestorePayload(pending, encode(self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 4, "jobs": {
                "AUTO:squad-1": prep["header"]
            }
        }, recursive=True)))

        self.lua.globals().stage3_tf2_run_state = run_state
        self.lua.globals().stage3_tf2_pending = pending
        self.lua.globals().stage3_tf2_chars = chars
        self.lua.globals().stage3_tf2_coord = coord
        self.lua.execute(r'''
        stage3_tf2_blocked_reason = ''
        stage3_tf2_manager = {
            _T = {},
            LoadComplete = true, LoadSucceeded = true, RequestReady = true,
            MarkDomainsDirty = function(self, keys)
                stage3_tf2_coord:MarkDomainsDirty(keys)
            end,
            SaveDomainsAtomicAndWait = function(self, keys, reason)
                if not self.LoadComplete or not self.LoadSucceeded then return false end
                return stage3_tf2_coord:SaveAtomicKeysAndWait(keys, reason)
            end,
            BlockUnsafeSaves = function(self, reason)
                stage3_tf2_blocked_reason = reason
                self.LoadSucceeded = false
                self.RequestReady = false
                self.UnsafeSession = true
            end
        }
        stage3_tf2_storage = {
            TransactSetByInfoAndWait = function(self, tagged)
                -- Native storage returns non-zero error code indicating DB transact failure
                return 1000005, {}
            end
        }
        _DataStorageService = {
            GetUserDataStorage = function() return stage3_tf2_storage end
        }
        stage3_tf2_owner = {PlayerComponent = {ProfileCode = 'profile'}}
        function stage3_tf2_owner:GetComponent(name)
            if name == 'script.PlayerRunStateComponent' then return stage3_tf2_run_state end
            if name == 'script.PendingJobComponent' then return stage3_tf2_pending end
            if name == 'script.CharacterDataComponent' then return stage3_tf2_chars end
            if name == 'script.PlayerDBManagerComponent' then return stage3_tf2_manager end
            if name == 'script.PlayerSaveCoordinatorComponent' then return stage3_tf2_coord end
            return nil
        end
        stage3_tf2_coord.Entity = stage3_tf2_owner
        stage3_tf2_coord._T = { accountLayout = { bundles = {}, confirmed = {} }, liveOpsBalances = {} }
        stage3_tf2_coord.DomainGenerations = {PendingJobs = 1, ActiveRun = 1, Characters = 1}
        stage3_tf2_coord.SavedDomainGenerations = {PendingJobs = 0, ActiveRun = 0, Characters = 0}
        stage3_tf2_coord.DataGeneration = 3
        stage3_tf2_coord.SavedGeneration = 0

        _PersistenceDomainRegistryLogic = {
            DecodePayloads = function(_, values) return {ok=true,values=values} end,
            PendingJobsKey = 'PendingJobs', ActiveRunKey = 'ActiveRun', CharactersKey = 'Characters',
            InventoryKey = 'Inventory', ResourcesKey = 'Resources', LeagueKey = 'League', PlayerCoreKey = 'PlayerCore',
            QuestProgressKey = 'QuestProgress', AchievementProgressKey = 'AchievementProgress', GameplayFactOutboxKey = 'GameplayFactOutbox',
            GetStorageKeys = function() return {'PendingJobs', 'ActiveRun', 'Characters'} end,
            GetDescriptor = function(_, k)
                return {maxBytes = 50000, warnBytes = 30000,
                        componentType = (k == 'PendingJobs' and 'script.PendingJobComponent'
                                         or k == 'ActiveRun' and 'script.PlayerRunStateComponent'
                                         or 'script.CharacterDataComponent')}
            end,
            CollectPayloadsResult = function(_, entity, keys)
                local values = {}
                for _, k in ipairs(keys) do
                    local comp = entity:GetComponent(k == 'PendingJobs' and 'script.PendingJobComponent'
                                                     or k == 'ActiveRun' and 'script.PlayerRunStateComponent'
                                                     or 'script.CharacterDataComponent')
                    values[k] = comp.PayloadJson or '{}'
                end
                return {ok = true, values = values}
            end
        }
        _PersistenceAccountLayoutLogic = {
            Prepare = function(self, layout, values, keys) return {ok = true, values = values, keys = keys} end,
            Acknowledge = function() return {} end
        }
        _MasterDataValueLogic.ContainsEveryKey = function(self, a, b) return false end
        _LiveOpsJournalStorageLogic = {
            Balances = function() return {} end,
            Prepare = function() return {ok = true, changeCount = 0, key = 'opsjournal', raw = '', balances = {}} end,
            Write = function(self, entity, values, journal, reason)
                local code, keys = stage3_tf2_storage:TransactSetByInfoAndWait(values)
                return {code = code, keys = keys}
            end
        }
        _LeagueApplicationSupportLogic = {PreserveClaimedRunBeforeDispatch = function() return {ok = true} end}
        _ExplorationResultCodecLogic = {
            Result = function(self, v) return v end,
            Failure = function(self, code, key, version) return {ok = false, code = code, version = version} end
        }
        ''')
        app.BuildRun = self.lua.eval(r'''function(self, owner, job, session, version)
            return {schemaVersion = 1, runId = job.jobId, ownerProfileCode = 'profile', state = 'ACTIVE_WAITING_INPUT', version = version,
                dungeonId = job.dungeonId, squadId = 'squad-1', memberIds = {'c1', 'c2', 'c3'}, rewardMode = 'STANDARD',
                manual = {turn = 5}} end''')
        app.MaterializeTakeoverProgression = self.lua.eval("function() return {ok = true, code = 'OK'} end")
        data = pending.CreateWorkingCopy(pending)
        result = app.TakeOverEphemeral(app, self.lua.globals().stage3_tf2_owner,
                                       pending, data, job, session, "take-tf2")
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "SAVE_FAILED")
        self.assertEqual(self.lua.globals().stage3_tf2_blocked_reason, "")
        self.assertTrue(self.lua.globals().stage3_tf2_manager.LoadSucceeded)
        self.assertTrue(self.lua.globals().stage3_tf2_manager.RequestReady)

        # Verify full restoration: pending still has runtime, run_state is still NONE
        retained = pending.GetEphemeralAutoRuntime(pending, "auto:db-err")
        self.assertIsNotNone(retained)
        self.assertEqual(retained["equipmentReservation"]["itemIdsByMember"]["c1"][1], "gear:db-err")
        self.assertIsNone(run_state["_T"]["ephemeralDrafts"]["auto:db-err"])
        self.assertIsNone(run_state["_T"]["ephemeralRuns"]["auto:db-err"])
        self.assertEqual(run_state.GetData(run_state)["state"], "NONE")

    def test_takeover_response_lost_causes_coordinator_uncertainty_lockout(self):
        # T-F3: Native transact actually succeeded in storage backend, but returned timeout 1000004 / response lost
        coord = self.h.load_class("PlayerSaveCoordinatorComponent", {
            "WriteAtomicKeysAndWait", "CollectWritePayloads", "PrepareResourcesForPersistence", "BuildByteReport", "SnapshotGenerations",
            "CanUseSingleKeyBatch", "PrepareInlineCheckpoints", "AcknowledgeSaved", "ConfirmExplorationPreparation",
            "IsDirty", "GetStorageKeys",
        })
        self.lua.execute(r'''
        stage3_tf3_blocked = ''
        stage3_tf3_backend_store = {}
        stage3_tf3_manager = {
            _T = {},
            BlockUnsafeSaves = function(self, reason) stage3_tf3_blocked = reason end
        }
        stage3_tf3_storage = {
            TransactSetByInfoAndWait = function(self, tagged)
                -- 1. Storage write actually committed in database backend:
                for info, raw in pairs(tagged or {}) do
                    local k = type(info) == "table" and info.Key or tostring(info)
                    stage3_tf3_backend_store[k] = raw
                end
                -- 2. But client timed out waiting for response packet (code 1000004):
                return 1000004, {}
            end
        }
        _DataStorageService = {
            GetUserDataStorage = function() return stage3_tf3_storage end
        }
        _PersistenceDomainRegistryLogic = {
            DecodePayloads = function(_, values) return {ok=true,values=values} end,
            GetDescriptor = function(_, k) return {maxBytes = 50000, warnBytes = 30000} end,
            CollectPayloadsResult = function(_, entity, keys)
                local values = {}
                for _, k in ipairs(keys) do values[k] = '{}' end
                return {ok = true, values = values}
            end,
            ResourcesKey = 'Resources', PlayerCoreKey = 'PlayerCore'
        }
        _PersistenceAccountLayoutLogic = {
            Prepare = function(self, layout, values, keys) return {ok = true, values = values, keys = keys} end,
            Acknowledge = function() return {} end
        }
        _MasterDataValueLogic.ContainsEveryKey = function(self, a, b) return false end
        _LiveOpsJournalStorageLogic = {
            Balances = function() return {} end,
            Prepare = function() return {ok = true, changeCount = 0, key = 'opsjournal', raw = '', balances = {}} end,
            Write = function(self, entity, values, journal, reason)
                local code, keys = stage3_tf3_storage:TransactSetByInfoAndWait(values)
                return {code = code, keys = keys}
            end
        }
        stage3_tf3_owner = {PlayerComponent = {ProfileCode = 'profile'}}
        function stage3_tf3_owner:GetComponent(name)
            if name == 'script.PlayerDBManagerComponent' then return stage3_tf3_manager end
            return nil
        end
        ''')
        coord.Entity = self.lua.globals().stage3_tf3_owner
        coord._T = self.lua.table_from({"accountLayout": {"bundles": {}, "confirmed": {}}, "liveOpsBalances": {}}, recursive=True)
        coord.DomainGenerations = self.lua.table_from({"PendingJobs": 1, "ActiveRun": 1, "Characters": 1}, recursive=True)
        res = coord.WriteAtomicKeysAndWait(coord, self.lua.table_from(["PendingJobs", "ActiveRun", "Characters"]), "AUTO_TAKEOVER", None, None)
        self.assertFalse(res)
        self.assertEqual(self.lua.globals().stage3_tf3_blocked, "ATOMIC_COMMIT_UNCERTAIN")
        # Verify that storage backend DID receive the writes despite the response timeout:
        backend_keys = list(self.lua.globals().stage3_tf3_backend_store.keys())
        self.assertIn("PendingJobs", backend_keys)
        self.assertIn("ActiveRun", backend_keys)

    def test_takeover_idempotency_and_retry_rejections(self):
        # T-F4: Retrying takeover public request returning current runtime without second commit after lost response
        run_state = self._run_state()
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        active = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 2, "ownerProfileCode": "profile", "version": 4,
            "state": "ACTIVE_WAITING_INPUT", "lastActionId": "take-prior", "lastActionKind": "AUTO_TAKEOVER",
            "run": {
                "runId": "auto:run-1", "state": "ACTIVE_WAITING_INPUT", "version": 4,
                "squadId": "squad-1", "transferredFromAuto": True, "ownerProfileCode": "profile",
                "storageModel": "EPHEMERAL_RUN_V1", "manual": {"turn": 3},
            },
        }, recursive=True)
        run_state.RestorePayload(run_state, encode(active))

        pending = self.h.load_class("PendingJobComponent", {
            "AutoJobKey", "GetEphemeralAutoRuntime", "RestorePayload", "CreateWorkingCopy", "GetAutoJobFromData",
        })
        pending.RestorePayload(pending, encode(self.lua.table_from({"schemaVersion": 1, "jobs": {}}, recursive=True)))
        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"TakeOverEphemeral", "Execute"})

        self.lua.globals().stage3_tf4_run_state = run_state
        self.lua.globals().stage3_tf4_pending = pending
        self.lua.globals().stage3_tf4_commit_count = 0
        self.lua.globals().stage3_tf4_owner = {
            "PlayerComponent": {"ProfileCode": "profile"},
            "GetComponent": self.lua.eval(r'''function(self, name)
                if name == 'script.PlayerRunStateComponent' then return stage3_tf4_run_state end
                if name == 'script.PendingJobComponent' then return stage3_tf4_pending end
                return nil
            end''')
        }
        self.lua.execute(r'''
        _PersistenceUnitOfWorkLogic = {
            Begin = function() stage3_tf4_commit_count = stage3_tf4_commit_count + 1; error('unexpected second commit') end
        }
        _RequestPayloadCodecLogic = {
            ValidateExplorationCommand = function() return {ok = true} end
        }
        _ExplorationResultCodecLogic = {
            Result = function(self, v) return v end,
            Failure = function(self, code, key, version) return {ok = false, code = code, version = version} end
        }
        _PlayerRunStateClientProjectionSupportLogic = {
            ProjectClientManual = function(self, m) return m end,
            ProjectClientManualWithGraphCache = function(self, m) return m end,
            CopyClientSafe = function(self, v) return v end,
            CopyClientSafeList = function(self, v) return v or {} end
        }
        ''')

        # 1. Genuine public request retry via Execute with same squad and jobId:
        # Detects that run was already transferred and returns active runtime without second commit!
        retry_res = app.Execute(app, self.lua.globals().stage3_tf4_owner, "auto:run-1", "AUTO_TAKEOVER",
                                '{"squadId":"squad-1"}', 4, "take-prior")
        self.assertTrue(retry_res["ok"])
        self.assertEqual(retry_res["run"]["runId"], "auto:run-1")
        self.assertEqual(self.lua.globals().stage3_tf4_commit_count, 0)

        # 2. Retrying with a non-matching squad returns JOB_NOT_FOUND without commit
        mismatch_res = app.Execute(app, self.lua.globals().stage3_tf4_owner, "auto:run-1", "AUTO_TAKEOVER",
                                   '{"squadId":"squad-2"}', 4, "take-mismatch")
        self.assertFalse(mismatch_res["ok"])
        self.assertEqual(mismatch_res["code"], "JOB_NOT_FOUND")
        self.assertEqual(self.lua.globals().stage3_tf4_commit_count, 0)

        # 3. Direct TakeOverEphemeral invocation rejects because ACTIVE_RUN_EXISTS
        job = self.lua.table_from({"jobId": "auto:run-1", "storageModel": "EPHEMERAL_RUN_V1", "version": 4}, recursive=True)
        session = self.lua.table_from({}, recursive=True)
        data = self.lua.table_from({"jobs": {}}, recursive=True)
        direct_takeover = app.TakeOverEphemeral(app, self.lua.globals().stage3_tf4_owner, pending, data, job, session, "take-new")
        self.assertFalse(direct_takeover["ok"])
        self.assertEqual(direct_takeover["code"], "ACTIVE_RUN_EXISTS")

    def test_settlement_vs_leave_race_preserves_settlement_and_rejects_concurrent_claim(self):
        # 7.2: Claim and leave race conditions with all settlement domains supplied
        run_state = self._run_state()
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        none = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 5, "ownerProfileCode": "profile", "version": 6,
            "state": "NONE", "run": {"runId": "", "state": "NONE", "version": 6},
        }, recursive=True)
        run_state.RestorePayload(run_state, encode(none))
        abandon_result = run_state.PrepareEphemeralDisconnectAbandon(run_state)
        self.assertTrue(abandon_result["ok"])
        self.assertFalse(abandon_result["changed"])

        settle_app = self.h.load_class("ExplorationSettlementServiceLogic", {"ClaimManual"})
        self.lua.globals().stage3_race_run_state = run_state
        self.lua.execute(r'''
        stage3_race_owner = {PlayerComponent = {ProfileCode = 'profile'}}
        function stage3_race_owner:GetComponent(name)
            if name == 'script.PlayerRunStateComponent' then return stage3_race_run_state end
            if name == 'script.PlayerResourceComponent' then return {PayloadJson = '{"schemaVersion":1,"dataVersion":1,"gold":100}', GetData = function() return {gold = 100} end} end
            if name == 'script.PlayerInventoryComponent' then return {PayloadJson = '{"schemaVersion":1,"dataVersion":1}'} end
            if name == 'script.CharacterDataComponent' then return {PayloadJson = '{"schemaVersion":1,"dataVersion":1}'} end
            if name == 'script.RunHistoryComponent' then return {PayloadJson = '{"schemaVersion":1,"dataVersion":1,"entries":{}}', GetData = function() return {} end} end
            if name == 'script.PlayerGameplayFactOutboxComponent' then return {PayloadJson = '{"schemaVersion":1,"dataVersion":1}'} end
            if name == 'script.PlayerQuestProgressComponent' then return {PayloadJson = '{"schemaVersion":1,"dataVersion":1}'} end
            if name == 'script.PlayerAchievementProgressComponent' then return {PayloadJson = '{"schemaVersion":1,"dataVersion":1}'} end
            if name == 'script.PlayerCoreDataComponent' then return {PayloadJson = '{"schemaVersion":1,"dataVersion":1}'} end
            return nil
        end
        _PersistenceDomainRegistryLogic = {
            ActiveRunKey = 'ActiveRun', ResourcesKey = 'Resources', InventoryKey = 'Inventory',
            CharactersKey = 'Characters', RunHistoryKey = 'RunHistory', GameplayFactOutboxKey = 'GameplayFactOutbox',
            QuestProgressKey = 'QuestProgress', AchievementProgressKey = 'AchievementProgress',
            PlayerCoreKey = 'PlayerCore'
        }
        _PersistenceUnitOfWorkLogic = {
            Begin = function(self, owner, participants) return {ok = true, participants = participants} end,
            Rollback = function() end
        }
        _ExplorationSettlementServiceLogic = {
            Result = function(self, v) return v end,
            Failure = function(self, code) return {ok = false, code = code} end
        }
        ''')
        claim_res = settle_app.ClaimManual(settle_app, self.lua.globals().stage3_race_owner, "profile", "run-1", 6, "claim-race")
        self.assertFalse(claim_res["ok"])
        self.assertNotEqual(claim_res["code"], "SETTLEMENT_DOMAIN_MISSING")
        self.assertIn(claim_res["code"], ("RUN_NOT_FOUND", "INVALID_STATE", "RUN_NOT_CLAIMABLE", "NOT_OWNER"))

    def test_cold_login_cleanup_failure_with_real_components_fails_load(self):
        # 7.3: Real component wiring for RecoverEphemeralExplorationOnLogin failure
        bootstrap = self.h.load_class("PlayerBootstrapLogic", {"RecoverEphemeralExplorationOnLogin"})
        run_state = self._run_state()
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        active_ephemeral = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 2, "ownerProfileCode": "profile", "version": 3,
            "state": "ACTIVE_WAITING_INPUT", "run": {"runId": "run-cold", "storageModel": "EPHEMERAL_RUN_V1", "version": 3},
        }, recursive=True)
        run_state.RestorePayload(run_state, encode(active_ephemeral))

        pending = self.h.load_class("PendingJobComponent", {"CreateWorkingCopy", "PrepareEphemeralDisconnectAbandon", "RestorePayload"})
        pending.RestorePayload(pending, encode(self.lua.table_from({"schemaVersion": 1, "jobs": {}}, recursive=True)))

        chars = self.h.load_class("CharacterDataComponent", {"ClearRunLock", "RestorePayload", "CreateWorkingCopy"})
        chars.RestorePayload(chars, encode(self.lua.table_from({
            "schemaVersion": 2, "dataVersion": 1, "characters": [{"characterId": "c1", "runLockId": "run-cold"}]
        }, recursive=True)))

        self.lua.globals().stage3_real_run_state = run_state
        self.lua.globals().stage3_real_pending = pending
        self.lua.globals().stage3_real_chars = chars
        self.lua.execute(r'''
        stage3_real_fail_code = ''
        stage3_real_manager = {
            LoadComplete = true, LoadSucceeded = true,
            FailLoad = function(self, code)
                stage3_real_fail_code = code
                self.LoadSucceeded = false
            end
        }
        stage3_real_owner = {PlayerComponent = {ProfileCode = 'profile'}}
        function stage3_real_owner:GetComponent(name)
            if name == 'script.PlayerDBManagerComponent' then return stage3_real_manager end
            if name == 'script.PlayerRunStateComponent' then return stage3_real_run_state end
            if name == 'script.PendingJobComponent' then return stage3_real_pending end
            if name == 'script.CharacterDataComponent' then return stage3_real_chars end
            return nil
        end
        _PersistenceDomainRegistryLogic = {
            PendingJobsKey = 'PendingJobs', ActiveRunKey = 'ActiveRun', CharactersKey = 'Characters',
            InventoryKey = 'Inventory', ResourcesKey = 'Resources', LeagueKey = 'League', PlayerCoreKey = 'PlayerCore',
            QuestProgressKey = 'QuestProgress', AchievementProgressKey = 'AchievementProgress', GameplayFactOutboxKey = 'GameplayFactOutbox',
            GetDescriptor = function(_, k)
                if k == 'PendingJobs' then return {componentType = 'script.PendingJobComponent'} end
                if k == 'ActiveRun' then return {componentType = 'script.PlayerRunStateComponent'} end
                if k == 'Characters' then return {componentType = 'script.CharacterDataComponent'} end
                return nil
            end
        }
        _PersistenceUnitOfWorkLogic = {
            Begin = function(self, owner, participants) return {ok = true, participants = participants} end,
            Rollback = function() end,
            Commit = function(self, uow, opt)
                stage3_real_commit_reason = opt.reason
                return {ok = false, code = 'DB_ERROR'}
            end
        }
        _ExplorationSettlementServiceLogic = {ClaimManual = function() return {ok = true} end}
        ''')
        result = bootstrap.RecoverEphemeralExplorationOnLogin(bootstrap, self.lua.globals().stage3_real_owner)
        # 01953d0ef: a failed cleanup save is deferred to the account recovery tick; this owner has no
        # save coordinator, so the deferral cannot be recorded and the load must fail closed.
        self.assertEqual(self.lua.globals().stage3_real_commit_reason, "EPHEMERAL_LOGIN_ABANDON")
        self.assertFalse(result["ok"])
        self.assertEqual(self.lua.globals().stage3_real_fail_code, "EPHEMERAL_LOGIN_PROTECTION_FAILED")
        self.assertFalse(self.lua.globals().stage3_real_manager.LoadSucceeded)

    def test_periodic_and_checkpoint_autosave_never_leaks_ephemeral_runtime(self):
        # 7.4: 5m periodic autosave with real codec decoding never leaks the RAM-only runtime
        coord = self.h.load_class("PlayerSaveCoordinatorComponent", {
            "SaveDirtySerialized", "WriteAtomicKeysAndWait",
            "CollectWritePayloads", "PrepareResourcesForPersistence", "BuildByteReport", "SnapshotGenerations", "AcknowledgeSaved",
            "ConfirmExplorationPreparation", "PrepareInlineCheckpoints", "IncludeBufferedExploration",
            "CanUseSingleKeyBatch", "IsDirty", "GetStorageKeys", "GetDirtyKeys", "Initialize",
            "BufferExplorationEnabled", "MarkDomainDirty",
            "SaveDirtyAndWait", "WriteDirtyAndWait", "RunSerializedSave",
        })
        self.h.load_class("PersistencePayloadCodecLogic")
        run_state = self._run_state()
        full = self._manual_full_data()
        prep = run_state.PrepareEphemeralRuntime(run_state, full, "MANUAL", "MANUAL", "", 1)
        self.assertTrue(prep["ok"])
        run_state.PublishEphemeralRuntime(run_state, "run-1", prep["token"])
        run_state.RestorePayload(run_state, prep["headerJson"])

        self.lua.globals().stage3_leak_run_state = run_state
        self.lua.execute(r'''
        stage3_captured_storage_writes = {}
        stage3_leak_storage = {
            BatchSetAndWait = function(self, values)
                for k, v in pairs(values) do stage3_captured_storage_writes[k] = v end
                local keys = {}
                for k in pairs(values) do table.insert(keys, k) end
                return 0, keys
            end,
            TransactSetByInfoAndWait = function(self, tagged)
                local keys = {}
                for info, raw in pairs(tagged) do
                    stage3_captured_storage_writes[info.Key] = raw
                    table.insert(keys, {Key = info.Key})
                end
                return 0, keys
            end
        }
        _DataStorageService = {
            GetUserDataStorage = function() return stage3_leak_storage end
        }
        _PersistenceDomainRegistryLogic = {
            GetStorageKeys = function() return {'ActiveRun', 'Resources'} end,
            GetDescriptor = function(_, k)
                return {domainKey = k, schemaVersion = 1, warnBytes = 30000, maxBytes = 50000,
                        componentType = (k == 'ActiveRun' and 'script.PlayerRunStateComponent' or 'script.PlayerResourceComponent')}
            end,
            CollectPayloadsResult = function(_, entity, keys)
                local values = {}
                for _, k in ipairs(keys) do
                    local comp = entity:GetComponent(k == 'ActiveRun' and 'script.PlayerRunStateComponent' or 'script.PlayerResourceComponent')
                    values[k] = comp.PayloadJson or '{}'
                end
                return {ok = true, values = values}
            end,
            ActiveRunKey = 'ActiveRun', ResourcesKey = 'Resources', PendingJobsKey = 'PendingJobs'
        }
        _PersistenceAccountLayoutLogic = {
            Prepare = function(self, layout, values, keys) return {ok = true, values = values, keys = keys} end,
            Acknowledge = function() return {} end
        }
        _MasterDataValueLogic = {
            ContainsEveryKey = function() return true end
        }
        _LiveOpsJournalStorageLogic = {
            Balances = function() return {} end,
            Prepare = function() return {ok = true, changeCount = 0} end,
            WriteValuesBatch = function(self, entity, values, reason, group)
                local code, keys = stage3_leak_storage:BatchSetAndWait(values)
                return {code = code, keys = keys}
            end
        }
        stage3_leak_manager = {
            _T = {},
            LoadComplete = true, LoadSucceeded = true, RequestReady = true,
            MarkDomainsDirty = function() end,
            IsAnyDomainDirty = function() return true end,
            BlockUnsafeSaves = function() end,
        }
        stage3_leak_owner = {PlayerComponent = {ProfileCode = 'profile'}}
        function stage3_leak_owner:GetComponent(name)
            if name == 'script.PlayerRunStateComponent' then return stage3_leak_run_state end
            if name == 'script.PlayerResourceComponent' then return {PayloadJson = '{"gold":500}', PrepareForPersistence = function() end} end
            if name == 'script.PlayerDBManagerComponent' then return stage3_leak_manager end
            return nil
        end
        ''')
        coord.Entity = self.lua.globals().stage3_leak_owner
        coord._T = self.lua.table_from({"accountLayout": {"bundles": {}, "confirmed": {}}, "liveOpsBalances": {}}, recursive=True)
        coord.BufferExplorationEnabled = True
        coord.Initialize(coord)

        # The 30s exploration checkpoint timer was removed with the legacy writer; the ephemeral
        # header rides the ordinary periodic flush. Dirty the header too so that flush must write it.
        coord.MarkDomainDirty(coord, "ActiveRun")

        # 2. Mark Resources dirty and trigger SaveDirtySerialized (5m periodic autosave entrypoint)
        coord.MarkDomainDirty(coord, "Resources")
        coord.SaveDirtySerialized(coord, "PERIODIC_5M")

        writes = dict(self.lua.globals().stage3_captured_storage_writes)
        self.assertIn("Resources", writes)

        # Decode and inspect every captured storage write using real payload codec
        import json
        for key, raw_val in writes.items():
            if key == "opsjournal":
                continue
            desc = self.lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor(None, key)
            decoded = self.lua.globals()._PersistencePayloadCodecLogic.DecodePayload(
                self.lua.globals()._PersistencePayloadCodecLogic, raw_val, desc
            )
            self.assertTrue(decoded["ok"], f"Codec decode failed for {key}")
            logical_payload = json.loads(str(decoded["logicalJson"]))
            self.assertNotIn("bagMarker", str(logical_payload), f"Ephemeral RAM leak detected in key {key}")
            self.assertNotIn("loot", str(logical_payload), f"Ephemeral RAM leak detected in key {key}")
            self.assertNotIn("rngState", str(logical_payload), f"Ephemeral RAM leak detected in key {key}")

        # If ActiveRun was saved, verify with real codec decoding
        if "ActiveRun" in writes:
            desc = self.lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor(None, "ActiveRun")
            decoded_active = self.lua.globals()._PersistencePayloadCodecLogic.DecodePayload(
                self.lua.globals()._PersistencePayloadCodecLogic, writes["ActiveRun"], desc
            )
            self.assertTrue(decoded_active["ok"])
            active_data = json.loads(str(decoded_active["logicalJson"]))
            self.assertEqual(active_data.get("run", {}).get("storageModel"), "EPHEMERAL_RUN_V1")
            self.assertIsNone(active_data.get("run", {}).get("manual"))



class EphemeralAutoFinalizationIdentityRegression(unittest.TestCase):
    """Real finalization/header/UOW bodies; account save, facts and draft IO are ports.

    These cases start at a valid persisted CLAIMABLE header on a fresh owner,
    after exact draft simulation/settlement supplied its result. They do not
    execute rewards, Bootstrap recovery, native storage or replay simulation.
    """

    def setUp(self):
        self.h = _create_harness()
        self.lua = self.h.lua
        for name, methods in (
            ("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe"}),
            ("PendingJobSupportLogic", {"SupportIsEphemeralAutoHeader",
                "SupportValidateEphemeralAutoHeader", "SupportBuildEphemeralAutoHeader"}),
            ("PendingJobComponent", {"AutoJobKey", "ProjectAutoJobForClient",
                "RestorePayload", "ReplaceData", "CreateWorkingCopy"}),
            ("PersistenceUnitOfWorkLogic", {"ChangedEntries", "Rollback", "Commit", "CanBufferExploration"}),
            ("ExplorationSettlementServiceLogic", {"ClaimAutoFinalizeResponse", "AutoEnvelope"}),
        ):
            self.h.load_class(name, methods)
        self.lua.execute(r'''
            saveCalls=0; dirtyCalls=0; deleteCalls=0; rollbackCalls=0; runtimeRemovals=0
            saveSucceeds=true; deleteSucceeds=true; persistedRaw=nil
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                assert(key=='MANUAL_RUN_SQUAD_MEMBER_COUNT'); return 3 end}
            _LiveOpsObservationLogic={ObserveCommit=function()end}
            _LiveOpsAnalyticsLogic={ObserveCommit=function()end}
            _GameplayFactOutboxLogic={Stage=function()return true end,StageExplorationAttempt=function()return true end,Drain=function()end}
            _AutoSnapshotRetentionLogic={LoadArchive=function()return nil end}
            _SharedEndgameStorageLogic={DeleteUserJson=function(_,entity,key)
                assert(key=='auto-settlement-draft:cold-job'); deleteCalls=deleteCalls+1
                assert(saveCalls==1 and persistedRaw~=nil,'draft removed before confirmed account save')
                return {ok=deleteSucceeds} end}
            local master=_MasterDataValueLogic
            support=_PendingJobSupportLogic; pending=_PendingJobComponent
            owner={PlayerComponent={ProfileCode='profile'},Id='fresh-cold-owner'}
            pending.Entity=owner; pending._T={}
            support.SupportRemoveEphemeralAutoRuntime=function(_,handle,id)
                assert(id=='cold-job'); runtimeRemovals=runtimeRemovals+1 end
            local rawJob={schemaVersion=1,jobId='cold-job',jobType='AUTO_EXPLORATION',liveAuto=true,
                storageModel='EPHEMERAL_RUN_V1',state='CLAIMABLE',version=3,
                dungeonId='DUN_LOW_FOREST',squadId='squad-1',startedAtUtcMs=25,
                snapshot={schemaVersion=1,squadId='squad-1',memberIds={'c1','c2','c3'}},
                result={status='PENDING'},settlementDraftStorageKey='auto-settlement-draft:cold-job'}
            local header=support:SupportBuildEphemeralAutoHeader(rawJob)
            assert(support:SupportValidateEphemeralAutoHeader(header))
            assert(header.memberIds==nil,'cold header must not gain top-level members')
            priorData={schemaVersion=1,dataVersion=2,jobs={['AUTO:squad-1']=header}}
            priorRaw=_HttpService:JSONEncode(priorData); pending:RestorePayload(priorRaw)
            data=master:CopyValue(priorData); job=data.jobs['AUTO:squad-1']
            assert(job.memberIds==nil and next(pending._T)==nil,'fixture must start without RAM runtime')
            sourceSnapshot=job.snapshot
            job.state='SETTLEMENT'; job.snapshotStorageKey='auto-snapshot:cold-job'
            job.settlementDraftStorageKey=nil
            job.result={status='COMPLETE',settlement={settlementAtUtcMs=50},
                replay={schemaVersion=1,memberIds={'c1','c2','c3'},detailMarker='exact-draft-result'}}
            manager={Entity=owner,MarkDomainsDirty=function(_,keys)
                assert(#keys==1 and keys[1]=='PendingJobs'); dirtyCalls=dirtyCalls+1 end,
                SaveDomainsAtomicAndWait=function(_,keys,reason)
                    saveCalls=saveCalls+1; assert(reason=='AUTO_SETTLEMENT')
                    assert(#keys==1 and keys[1]=='PendingJobs')
                    if saveSucceeds then persistedRaw=pending.PayloadJson end
                    return saveSucceeds end}
            unit={ok=true,owner=owner,manager=manager,entries={{target=pending,domainKey='PendingJobs',payloadJson=priorRaw}}}
            local originalRollback=_PersistenceUnitOfWorkLogic.Rollback
            _PersistenceUnitOfWorkLogic.Rollback=function(self,work)
                rollbackCalls=rollbackCalls+1; return originalRollback(self,work) end
            result={ok=true,code='OK',mutated=true,job=job,
                settlementDraftStorageKey='auto-settlement-draft:cold-job'}
            function finish()
                return _ExplorationSettlementServiceLogic:ClaimAutoFinalizeResponse(owner,unit,
                    {pending=pending,resources={GetData=function() return {gold=0} end}},
                    data,result,{mutated=false},'cold-job')
            end
            function assertCompleted(response)
                assert(response.ok and response.code=='OK')
                local stored=pending:CreateWorkingCopy().jobs['AUTO:squad-1']
                assert(support:SupportValidateEphemeralAutoHeader(stored))
                assert(stored.state=='SETTLEMENT' and stored.result.status=='COMPLETE')
                assert(stored.memberIds==nil and stored.result.replay==nil)
                assert(table.concat(stored.snapshot.memberIds,',')=='c1,c2,c3')
                assert(stored.snapshotStorageKey=='auto-snapshot:cold-job')
                local delivered=_HttpService:JSONDecode(response.payloadJson).job
                assert(table.concat(delivered.snapshot.memberIds,',')=='c1,c2,c3')
                assert(delivered.result.replay.detailMarker=='exact-draft-result')
                assert(saveCalls==1 and dirtyCalls==1 and deleteCalls==1 and rollbackCalls==0)
                assert(runtimeRemovals==1 and sourceSnapshot.memberIds[1]=='c1')
                sourceSnapshot.memberIds[1]='changed-after-finalization'
                assert(pending:CreateWorkingCopy().jobs['AUTO:squad-1'].snapshot.memberIds[1]=='c1')
            end
        ''')

    def test_cold_header_finalizes_and_deletes_draft_after_one_account_save(self):
        self.lua.execute("assertCompleted(finish())")

    def test_account_save_failure_rolls_back_without_draft_delete_or_success_payload(self):
        self.lua.execute(r'''
            saveSucceeds=false
            local response=finish()
            assert(not response.ok and response.code=='SAVE_FAILED' and response.payloadJson=='')
            assert(saveCalls==1 and deleteCalls==0 and rollbackCalls==1 and runtimeRemovals==0)
            assert(pending.PayloadJson==priorRaw and persistedRaw==nil)
            assert(pending:CreateWorkingCopy().jobs['AUTO:squad-1'].state=='CLAIMABLE')
        ''')

    def test_draft_delete_failure_keeps_completed_account_header(self):
        self.lua.execute("deleteSucceeds=false;assertCompleted(finish())")

    def test_missing_original_members_are_not_invented(self):
        self.lua.execute(r'''
            job.snapshot.memberIds=nil
            local response=finish()
            assert(not response.ok and response.code=='EPHEMERAL_AUTO_HEADER_INVALID')
            assert(saveCalls==0 and deleteCalls==0 and rollbackCalls==1 and runtimeRemovals==0)
            assert(pending.PayloadJson==priorRaw)
        ''')

    def test_warm_job_members_do_not_override_frozen_snapshot_members(self):
        self.lua.execute(r'''
            job.memberIds={'current1','current2','current3'}
            job.seed=123; job.liveCheckpoint={volatileMarker='must-not-persist'}
            assertCompleted(finish())
            local stored=pending:CreateWorkingCopy().jobs['AUTO:squad-1']
            assert(stored.memberIds==nil and stored.seed==nil and stored.liveCheckpoint==nil)
        ''')


if __name__ == "__main__":
    unittest.main()
