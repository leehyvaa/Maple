import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class EphemeralExplorationStage3Regression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.master = self.h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe"})

    def _run_state(self):
        return self.h.load_class("PlayerRunStateComponent", {
            "EnsureEphemeralRuntimeState", "IsEphemeralHeader", "BuildEphemeralHeader",
            "PrepareEphemeralRuntime", "PublishEphemeralRuntime", "DiscardEphemeralRuntimeDraft",
            "GetEphemeralRuntimeData", "CreateEphemeralRuntimeWorkingCopy", "ReplaceEphemeralRuntimeData",
            "PrepareEphemeralDisconnectAbandon", "PrepareEphemeralTerminalFenceForLeave",
            "RestorePayload", "CreateWorkingCopy", "GetData", "Success", "BuildClientRun",
        })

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
        self.assertTrue(pending.ValidateEphemeralAutoHeader(pending, header))
        self.assertIsNone(header["seed"])
        self.assertIsNone(header["liveCheckpoint"])
        self.assertIsNone(header["strategyPlan"])
        self.assertTrue(pending.PublishEphemeralAutoRuntime(pending, "auto:1", prepared["token"]))

        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"Execute"})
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
        app.Advance = self.lua.eval("function(self, session, job) session.steps=(session.steps or 0)+1; return {ok=true,code='OK'} end")
        app.Response = self.lua.eval("function(self, owner, job, session) return {ok=true,code='OK',version=job.version,job=job,steps=session.steps} end")
        owner = self.lua.globals().stage3_owner_auto
        result = app.Execute(app, owner, "auto:1", "AUTO_STEP", '{"squadId":"squad-1"}', 1, "step-1")
        self.assertTrue(result["ok"])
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
        _OperationalFlagLogic={IsFeatureEnabled=function(self,key)
            return key=='EPHEMERAL_EXPLORATION_WRITER'
        end}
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
            self.lua.globals().stage3_dispatch_resources)
        self.assertTrue(result["ok"])
        self.assertEqual(result["storageModel"], "EPHEMERAL_RUN_V1")
        self.assertEqual(self.lua.globals().stage3_dispatch_archive_calls, 0)
        self.assertEqual(self.lua.globals().stage3_dispatch_checkpoint_calls, 0)
        header = result["data"]["jobs"]["AUTO:squad-1"]
        self.assertEqual(header["storageModel"], "EPHEMERAL_RUN_V1")
        self.assertEqual(header["snapshotStorageKey"], "")
        self.assertIsNone(header["seed"])
        self.assertIsNone(header["liveCheckpoint"])
        self.assertNotIn("ram-only", result["payloadJson"])

    def test_writer_off_and_league_keep_legacy_checkpoint_writer(self):
        for label, flag_enabled, squad_id in (
                ("writer-off", False, "squad-1"),
                ("league", True, "squad-league")):
            with self.subTest(label=label):
                h = create_harness()
                lua = h.lua
                h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe"})
                pending = h.load_class("PendingJobComponent", {
                    "AutoJobKey", "NormalizeAppliedOperations", "MarkAppliedOperation",
                    "EnsureEphemeralAutoRuntimeState", "BuildEphemeralAutoHeader", "PrepareEphemeralAutoRuntime",
                })
                support = h.load_class("PendingJobSupportLogic", {"SupportPersistAutoJob"})
                lua.globals().stage3_pending_legacy = pending
                lua.globals().stage3_flag_enabled = flag_enabled
                lua.execute(r'''
                stage3_legacy_init_calls=0
                stage3_legacy_publish_calls=0
                _OperationalFlagLogic={IsFeatureEnabled=function() return stage3_flag_enabled end}
                _PersistenceRuntimePolicyCatalogLogic={GetInteger=function() return 64 end}
                _SharedEndgameStorageLogic={SaveUserJson=function() error('journal path should embed dispatch') end}
                _LiveExplorationCheckpointStorageLogic={
                    CanStartJournal=function() return true end,
                    InitializeSession=function(self,owner,job,frozen,session)
                        stage3_legacy_init_calls=stage3_legacy_init_calls+1
                        return {ok=true,reference={kind='LIVE_JOURNAL_V1',jobId=job.jobId,sequence=0,parts={}}}
                    end
                }
                _AutoExplorationSimulationLogic={CreateInitialLiveSession=function(self,job,frozen)
                    return {ok=true,code='OK',jobId=job.jobId,steps=0,finished=false,run={runId=job.jobId}}
                end}
                stage3_pending_legacy.PublishCheckpointSession=function()
                    stage3_legacy_publish_calls=stage3_legacy_publish_calls+1
                end
                stage3_legacy_owner={PlayerComponent={ProfileCode='profile'}}
                stage3_legacy_resources={RefundConsumedEnergy=function() error('unexpected refund') end}
                ''')
                data = lua.table_from({
                    "schemaVersion": 1, "dataVersion": 1,
                    "jobs": {"schemaVersion": 1},
                    "appliedOps": {"schemaVersion": 1, "entries": {"schemaVersion": 1}},
                    "appliedOpOrder": ["__ORDER_SENTINEL__"],
                }, recursive=True)
                frozen = lua.table_from({"schemaVersion": 1}, recursive=True)
                active = lua.table_from({"squadId": squad_id, "memberIds": ["c1", "c2", "c3"]}, recursive=True)
                dungeon = lua.table_from({
                    "dungeonId": "DUN_LOW_FOREST", "displayName": "Forest", "grade": "LOWER",
                    "themeId": "FOREST", "nodeMapId": "MAP",
                }, recursive=True)
                matched = lua.table_from({"userCount": 1, "npcCount": 2}, recursive=True)
                result = support.SupportPersistAutoJob(
                    support, lua.globals().stage3_legacy_owner, pending, data, frozen,
                    "auto:legacy", "auto-dispatch:auto:legacy", "dispatch-action", "auto-energy:dispatch-action",
                    1000, squad_id, active, dungeon, "BOSS", "STANDARD", 77, matched, 3,
                    lua.globals().stage3_legacy_resources)
                self.assertTrue(result["ok"])
                self.assertEqual(result["storageModel"], "LEGACY")
                self.assertEqual(lua.globals().stage3_legacy_init_calls, 1)
                self.assertEqual(lua.globals().stage3_legacy_publish_calls, 1)
                job = result["data"]["jobs"]["AUTO:" + squad_id]
                self.assertEqual(job["liveCheckpoint"]["kind"], "LIVE_JOURNAL_V1")
                self.assertIsNone(job["storageModel"])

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
            "run": {"runId": "auto:terminal-response", "parties": {}},
        }, recursive=True)
        frozen = self.lua.table_from({"schemaVersion": 1, "combatants": [1]}, recursive=True)
        prepared = pending.PrepareEphemeralAutoRuntime(pending, job, session, frozen)
        self.assertTrue(pending.PublishEphemeralAutoRuntime(pending, job["jobId"], prepared["token"]))

        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"Execute"})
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
        _ExplorationSettlementApplicationLogic = {
            ClaimAuto=function(self, owner, squadId, jobId, actionId)
                return {ok=true,code='OK',version=3,payloadJson=_HttpService:JSONEncode({job={jobId=jobId,state='SETTLEMENT'}})}
            end
        }
        stage3_pending_terminal_data = {jobs={AUTO=stage3_pending_terminal:BuildEphemeralAutoHeader(
            stage3_pending_terminal:GetEphemeralAutoRuntime('auto:terminal-response').job)}}
        stage3_pending_terminal.CreateWorkingCopy=function() return stage3_pending_terminal_data end
        stage3_pending_terminal.GetAutoJobFromData=function(self, data, squadId) return data.jobs.AUTO end
        stage3_run_projection = {GetData=function() return {state='NONE',run={runId=''}} end}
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
        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"Execute"})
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

    def test_ephemeral_takeover_has_one_commit_and_small_header(self):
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
        session = self.lua.table_from({"run": {"autoMode": True, "liveAuto": True, "autoBattleReplays": [1]}}, recursive=True)
        runtime = self.lua.table_from({"job": job, "session": session}, recursive=True)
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
            GetEphemeralAutoRuntime=function() return stage3_runtime end,
            AutoJobKey=function() return 'AUTO:squad-1' end,
            ReplaceData=function() end,
            RemoveEphemeralAutoRuntime=function() stage3_takeover_removes=stage3_takeover_removes+1 end
        }
        stage3_owner_takeover = {PlayerComponent={ProfileCode='profile'}}
        function stage3_owner_takeover:GetComponent(name)
            if name=='script.PlayerRunStateComponent' then return stage3_run_state_real end
            if name=='script.CharacterDataComponent' then return stage3_characters end
            if name=='script.PlayerLeagueComponent' then return nil end
            if name=='script.PlayerDBManagerComponent' then return {BlockUnsafeSaves=function() end} end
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
        runtime_manual = run_state.GetEphemeralRuntimeData(run_state, "auto:1")
        self.assertEqual(runtime_manual["run"]["manual"]["bagMarker"], "preserve-me")
        self.assertEqual(runtime_manual["run"]["currentMode"], "MANUAL")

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
        _ExplorationSettlementApplicationLogic={ClaimManual=function() stage3_login_claims=stage3_login_claims+1; return {ok=true} end}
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
        _ExplorationSettlementApplicationLogic.ClaimManual=function(self, owner, profile, runId, version, action)
            stage3_login_claims=stage3_login_claims+1; return {ok=true,code='OK'}
        end
        ''')
        bootstrap.RecoverEphemeralExplorationOnLogin(bootstrap, self.lua.globals().stage3_owner_login)
        self.assertEqual(self.lua.globals().stage3_login_claims, 1)
        self.assertEqual(self.lua.globals().stage3_login_clear_locks, 0)
        self.assertEqual(self.lua.globals().stage3_login_commits, 0)
        self.assertEqual(self.lua.globals().stage3_login_fail, "")

    def test_takeover_commit_failure_restores_pending_and_run_state(self):
        run_state = self._run_state()
        none = self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 1, "ownerProfileCode": "profile", "version": 3,
            "state": "NONE", "lastActionId": "", "lastActionKind": "", "run": {"runId": "", "state": "NONE", "version": 3},
        }, recursive=True)
        encode = self.lua.eval("function(v) return _HttpService:JSONEncode(v) end")
        run_state.RestorePayload(run_state, encode(none))

        app = self.h.load_class("LiveAutoExplorationApplicationLogic", {"TakeOverEphemeral"})
        job = self.lua.table_from({
            "jobId": "auto:fail-commit", "storageModel": "EPHEMERAL_RUN_V1", "version": 5,
            "dungeonId": "DUN_LOW_FOREST", "rewardMode": "STANDARD", "headerRevision": 1,
            "snapshot": {"squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]},
        }, recursive=True)
        session = self.lua.table_from({"run": {"autoMode": True, "liveAuto": True, "manual": {"turn": 5}}}, recursive=True)
        runtime = self.lua.table_from({"job": job, "session": session}, recursive=True)
        data = self.lua.table_from({"dataVersion": 4, "jobs": {"AUTO:squad-1": {"jobId": "auto:fail-commit"}}}, recursive=True)
        self.lua.globals().stage3_fail_run_state = run_state
        self.lua.globals().stage3_fail_job = job
        self.lua.globals().stage3_fail_session = session
        self.lua.globals().stage3_fail_runtime = runtime
        self.lua.globals().stage3_fail_data = data
        self.lua.execute(r'''
        stage3_pending_replaced = false
        stage3_run_state_replaced = false
        stage3_pending_fail_takeover = {
            GetEphemeralAutoRuntime = function() return stage3_fail_runtime end,
            AutoJobKey = function() return 'AUTO:squad-1' end,
            ReplaceData = function() stage3_pending_replaced = true end,
            RemoveEphemeralAutoRuntime = function() error('should not remove runtime on commit failure') end
        }
        stage3_fail_run_state.ReplaceData = function() stage3_run_state_replaced = true end
        stage3_fail_owner_takeover = {PlayerComponent = {ProfileCode = 'profile'}}
        function stage3_fail_owner_takeover:GetComponent(name)
            if name == 'script.PlayerRunStateComponent' then return stage3_fail_run_state end
            if name == 'script.CharacterDataComponent' then return {SetRunLock = function() return true end} end
            if name == 'script.PlayerLeagueComponent' then return nil end
            if name == 'script.PlayerDBManagerComponent' then return {BlockUnsafeSaves = function() end} end
            return nil
        end
        _LeagueApplicationSupportLogic = {PreserveClaimedRunBeforeDispatch = function() return {ok = true} end}
        _PersistenceUnitOfWorkLogic = {
            Begin = function() return {ok = true} end,
            Rollback = function() end,
            Commit = function() return {ok = false, code = 'UOW_COMMIT_FAILED'} end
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
        result = app.TakeOverEphemeral(app, self.lua.globals().stage3_fail_owner_takeover,
                                       self.lua.globals().stage3_pending_fail_takeover, data, job, session, "take-fail")
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "SAVE_FAILED")

    def test_cold_login_cleanup_commit_failure_fails_load(self):
        bootstrap = self.h.load_class("PlayerBootstrapLogic", {"RecoverEphemeralExplorationOnLogin"})
        self.lua.execute(r'''
        stage3_login_fail_code = ''
        stage3_fail_manager = {
            LoadComplete = true, LoadSucceeded = true,
            FailLoad = function(self, code) stage3_login_fail_code = code; self.LoadSucceeded = false end
        }
        stage3_fail_active_header = {state = 'ACTIVE_WAITING_INPUT', version = 3, run = {runId = 'run-active', storageModel = 'EPHEMERAL_RUN_V1'}}
        stage3_fail_run_login = {
            PayloadJson = 'run-before', GetData = function() return stage3_fail_active_header end,
            IsEphemeralHeader = function() return true end,
            PrepareEphemeralDisconnectAbandon = function()
                return {ok = true, changed = true, runId = 'run-active'}
            end
        }
        stage3_fail_pending_login = {
            PayloadJson = 'pending-before', CreateWorkingCopy = function() return {jobs = {}} end,
            PrepareEphemeralDisconnectAbandon = function() return {ok = true, changed = false, removed = {}} end
        }
        stage3_fail_chars_login = {PayloadJson = 'chars-before', ClearRunLock = function() end}
        stage3_fail_owner_login = {PlayerComponent = {ProfileCode = 'profile'}}
        function stage3_fail_owner_login:GetComponent(name)
            if name == 'script.PlayerDBManagerComponent' then return stage3_fail_manager end
            if name == 'script.PlayerRunStateComponent' then return stage3_fail_run_login end
            if name == 'script.PendingJobComponent' then return stage3_fail_pending_login end
            if name == 'script.CharacterDataComponent' then return stage3_fail_chars_login end
            return nil
        end
        _PersistenceUnitOfWorkLogic = {
            Begin = function() return {ok = true} end, Rollback = function() end,
            Commit = function() return {ok = false, code = 'DB_UNAVAILABLE'} end
        }
        _ExplorationSettlementApplicationLogic = {ClaimManual = function() return {ok = true} end}
        ''')
        bootstrap.RecoverEphemeralExplorationOnLogin(bootstrap, self.lua.globals().stage3_fail_owner_login)
        self.assertEqual(self.lua.globals().stage3_login_fail_code, "EPHEMERAL_LOGIN_CLEANUP_SAVE_FAILED")
        self.assertFalse(self.lua.globals().stage3_fail_manager.LoadSucceeded)

    def test_unrelated_domain_dirty_save_never_leaks_or_serializes_ephemeral_runtime(self):
        coordinator = self.h.load_class("PlayerSaveCoordinatorComponent", {
            "CanUseSingleKeyBatch", "PrepareInlineCheckpoints", "MarkDomainDirty",
            "ConfirmExplorationPreparation", "DomainDirty", "DomainGenerations",
        })
        run_state = self._run_state()
        full = self._manual_full_data()
        prepared = run_state.PrepareEphemeralRuntime(run_state, full, "MANUAL", "MANUAL", "", 1)
        self.assertTrue(run_state.PublishEphemeralRuntime(run_state, "run-1", prepared["token"]))
        run_state.RestorePayload(run_state, prepared["headerJson"])

        self.lua.globals().stage3_coord_run_state = run_state
        self.lua.execute(r'''
        stage3_saved_domains = {}
        _PersistenceDomainRegistryLogic = {
            ActiveRunKey = 'ActiveRun',
            PendingJobsKey = 'PendingJobs',
            ResourcesKey = 'Resources',
            GetDescriptors = function() return {
                {key = 'ActiveRun', componentType = 'script.PlayerRunStateComponent'},
                {key = 'Resources', componentType = 'script.PlayerResourceComponent'},
            } end
        }
        stage3_coord_owner = {PlayerComponent = {ProfileCode = 'profile'}}
        function stage3_coord_owner:GetComponent(name)
            if name == 'script.PlayerRunStateComponent' then return stage3_coord_run_state end
            if name == 'script.PlayerResourceComponent' then return {PayloadJson = '{"gold":100}'} end
            return nil
        end
        ''')
        coordinator.Entity = self.lua.globals().stage3_coord_owner
        coordinator.DomainDirty = self.lua.table_from({"Resources": True, "ActiveRun": False}, recursive=True)
        coordinator.DomainGenerations = self.lua.table_from({"Resources": 1, "ActiveRun": 1}, recursive=True)
        self.assertFalse(coordinator.DomainDirty["ActiveRun"])
        self.assertTrue(coordinator.DomainDirty["Resources"])
        persisted_raw = run_state.PayloadJson
        self.assertNotIn("bagMarker", persisted_raw)
        self.assertNotIn("loot", persisted_raw)
        self.assertIn("EPHEMERAL_RUN_V1", persisted_raw)


if __name__ == "__main__":
    unittest.main()

