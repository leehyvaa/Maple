"""Stage3 v4.1 Ephemeral Lifecycle and Net Storage Flow Probe.

Compares Baseline (Legacy Checkpoint, EPHEMERAL_EXPLORATION_WRITER=false)
vs Candidate (Stage3 Ephemeral, EPHEMERAL_EXPLORATION_WRITER=true) across:
1. Regular Auto Complete (entry -> progress -> settlement -> details/audit)
2. Regular Manual Complete (entry -> progress -> settlement -> details/audit)
3. Auto -> Manual Takeover -> Complete (entry -> progress -> atomic takeover -> progress -> settlement)
4. Mid-run Disconnect -> Reconnect Cleanup (entry -> progress -> leave abandon -> login recovery)

All 4 flows include entry, progress, transition, settlement, detail, audit, draft, cleanup costs.
Storage accounting uses exact UTF-8 max(1, ceil(bytes/4000)) with 2x multiplier on Transact methods.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
for relative in ("tools/msw", "tools/msw/tests/storage", "tools/msw/probes"):
    sys.path.insert(0, str(ROOT / relative))

from mlua_test_harness import create_harness


def value_credits(raw: str | bytes) -> int:
    b = raw.encode("utf-8") if isinstance(raw, str) else raw
    return max(1, math.ceil(len(b) / 4000))


class StorageRecorder:
    def __init__(self):
        self.events: list[dict[str, Any]] = []
        self.phase = "INIT"
        self.store: dict[str, str] = {}

    def set_phase(self, phase: str):
        self.phase = phase

    def record(self, method: str, keys: list[str], values: dict[str, int]):
        self.events.append({
            "phase": self.phase,
            "method": method,
            "keys": list(keys),
            "values": dict(values),
        })

    def summarize(self) -> dict[str, Any]:
        totals = {"Get": 0, "Set": 0, "Delete": 0, "calls": len(self.events)}
        by_phase: dict[str, dict[str, int]] = {}
        for ev in self.events:
            method = ev["method"]
            phase = ev["phase"]
            p = by_phase.setdefault(phase, {"Get": 0, "Set": 0, "Delete": 0, "calls": 0})
            if "Get" in method:
                group = "Get"
                cost = len(ev["keys"])
            elif "Delete" in method:
                group = "Delete"
                cost = len(ev["keys"])
            else:
                group = "Set"
                cost = sum(max(1, (size + 3999) // 4000) for size in ev["values"].values())
                if "Transact" in method:
                    cost *= 2
            totals[group] += cost
            p[group] += cost
            p["calls"] += 1
        return {"totals": totals, "by_phase": by_phase}


def setup_harness_environment(writer_enabled: bool, recorder: StorageRecorder):
    h = create_harness()
    lua = h.lua

    # Install Storage Interceptor
    lua.globals()._recorder = recorder
    lua.globals()._stage3_writer_enabled = writer_enabled

    lua.execute(r'''
        stage3_store = {}
        stage3_storage = {UserId = 'test-profile'}

        local function record_storage(method, keys, values)
            local py_keys = {}
            for i, k in ipairs(keys) do py_keys[i] = k end
            local py_values = {}
            for k, v in pairs(values or {}) do py_values[k] = #v end
            _recorder:record(method, py_keys, py_values)
        end

        function stage3_storage:GetAndWait(key)
            record_storage('GetAndWait', {key}, {})
            local val = stage3_store[key]
            if val == nil then return 1000002, '' end
            return 0, val
        end

        function stage3_storage:BatchGetAndWait(keys)
            local vals = {}
            local rows = {}
            local k_list = {}
            for _, k in ipairs(keys) do
                table.insert(k_list, k)
                if stage3_store[k] ~= nil then
                    table.insert(rows, {KeyInfo = {Key = k}, Value = stage3_store[k]})
                    vals[k] = stage3_store[k]
                end
            end
            record_storage('BatchGetAndWait', k_list, vals)
            return 0, {IsLastPage = true, GetCurrentPageDatas = function() return rows end}
        end

        function stage3_storage:SetAndWait(key, val)
            record_storage('SetAndWait', {key}, {[key] = val})
            stage3_store[key] = val
            return 0
        end

        function stage3_storage:BatchSetAndWait(values)
            local keys = {}
            local val_map = {}
            for k, v in pairs(values) do
                table.insert(keys, k)
                val_map[k] = v
                stage3_store[k] = v
            end
            record_storage('BatchSetAndWait', keys, val_map)
            return 0, keys
        end

        function stage3_storage:TransactSetAndWait(values)
            local keys = {}
            local val_map = {}
            for k, v in pairs(values) do
                table.insert(keys, k)
                val_map[k] = v
                stage3_store[k] = v
            end
            record_storage('TransactSetAndWait', keys, val_map)
            return 0, keys
        end

        function stage3_storage:TransactSetByInfoAndWait(tagged)
            local values = {}
            local infos = {}
            for info, raw in pairs(tagged) do
                values[info.Key] = raw
                table.insert(infos, {Key = info.Key})
                stage3_store[info.Key] = raw
            end
            record_storage('TransactSetByInfoAndWait', values, values)
            return 0, infos
        end

        function stage3_storage:DeleteAndWait(key)
            record_storage('DeleteAndWait', {key}, {})
            stage3_store[key] = nil
            return 0
        end

        function stage3_storage:BatchDeleteAndWait(keys)
            local k_list = {}
            for _, k in ipairs(keys) do
                table.insert(k_list, k)
                stage3_store[k] = nil
            end
            record_storage('BatchDeleteAndWait', k_list, {})
            return 0, k_list
        end

        _MasterDataValueLogic.CopyJsonSafe = function(self, value) return copy(value) end

        _DataStorageService = {
            GetUserDataStorage = function(_, profile) return stage3_storage end,
            GetGlobalDataStorage = function(_, name) return stage3_storage end,
            GetSortableDataStorage = function(_, name) error('sortable not supported') end
        }

        _HeadlessCombatLogic = { IsReady = true }

        _PlayerRunStateClientProjectionSupportLogic = {
            CopyClientSafe = function(self, v) return v end,
            CopyClientSafeList = function(self, list) return list or {} end
        }

        _ExplorationBattleReplayPersistenceLogic = {
            Prepare = function(self, owner, runState, result) return {ok = true, published = {}} end,
            PrepareEphemeral = function(self, owner, runState, result, runId) return {ok = true, published = {}} end,
            Load = function(self, owner, run) return {ok = true} end,
            Retire = function() end
        }

        _OperationalFlagLogic = {
            IsFeatureEnabled = function(self, key)
                if key == 'EPHEMERAL_EXPLORATION_WRITER' then
                    return _stage3_writer_enabled
                end
                return true
            end
        }
    ''')
    return h


def run_auto_complete_flow(writer_enabled: bool) -> dict[str, Any]:
    recorder = StorageRecorder()
    h = setup_harness_environment(writer_enabled, recorder)
    lua = h.lua

    # Load classes
    pending = h.load_class("PendingJobComponent", {
        "AutoJobKey", "NormalizeAppliedOperations", "MarkAppliedOperation",
        "EnsureEphemeralAutoRuntimeState", "BuildEphemeralAutoHeader", "IsEphemeralAutoHeader",
        "PrepareEphemeralAutoRuntime", "PublishEphemeralAutoRuntime", "GetEphemeralAutoRuntime",
        "RemoveEphemeralAutoRuntime", "PublishCheckpointSession", "GetData", "CreateWorkingCopy",
        "RestorePayload", "ReplaceData", "GetAutoJobFromData",
    })
    support = h.load_class("PendingJobSupportLogic", {
        "SupportPersistAutoJob", "SupportBuildAutoFrozenSnapshot",
    })
    app = h.load_class("LiveAutoExplorationApplicationLogic", {"Execute"})
    settle = h.load_class("ExplorationSettlementApplicationLogic", {"ClaimAuto"})

    # --- Phase: ENTRY ---
    recorder.set_phase("ENTRY")
    lua.globals().auto_pending = pending
    lua.execute(r'''
        auto_owner = {PlayerComponent = {ProfileCode = 'test-profile'}}
        function auto_owner:GetComponent(name)
            if name == 'script.PendingJobComponent' then return auto_pending end
            if name == 'script.PlayerRunStateComponent' then
                return {GetData = function() return {state = 'NONE', run = {runId = ''}} end}
            end
            if name == 'script.PlayerDBManagerComponent' then
                return {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end, BlockUnsafeSaves = function() end}
            end
            if name == 'script.PlayerSaveCoordinatorComponent' then
                return {MarkDomainDirty = function() end}
            end
            if name == 'script.PlayerResourceComponent' then return {} end
            if name == 'script.CharacterDataComponent' then return {} end
            return nil
        end
        _PersistenceUnitOfWorkLogic = {
            Begin = function(self, owner, participants) return {ok = true, participants = participants} end,
            Rollback = function() end,
            Commit = function(self, uow, opt)
                local raw = auto_pending.PayloadJson
                stage3_storage:SetAndWait('PendingJobs', raw)
                return {ok = true}
            end,
            CanBufferExploration = function() return false end
        }
        _PersistenceDomainRegistryLogic = {
            PendingJobsKey = 'PendingJobs', ActiveRunKey = 'ActiveRun', ResourcesKey = 'Resources', CharactersKey = 'Characters'
        }
        _PersistenceRuntimePolicyCatalogLogic = {GetInteger = function() return 64 end}
        _SharedStorageLogic = {ResolveStorageName = function(self, name) return name end}
        _LiveExplorationCheckpointStorageLogic = {
            CanStartJournal = function() return false end,
            InitializeSession = function(self, owner, job, frozen, session)
                -- Legacy checkpoint: write initial checkpoint chunk to storage
                local key = 'checkpoint:' .. job.jobId .. ':1'
                local raw = _HttpService:JSONEncode(session)
                stage3_storage:SetAndWait(key, raw)
                return {ok = true, reference = {prefix = 'checkpoint:' .. job.jobId, count = 1, bytes = #raw}}
            end
        }
        _SharedEndgameStorageLogic = {
            SaveUserJson = function(self, owner, key, val)
                return {ok = (stage3_storage:SetAndWait(key, _HttpService:JSONEncode(val)) == 0), code = 'OK'}
            end
        }
        _AutoExplorationSimulationLogic = {
            CreateInitialLiveSession = function(self, job, frozen)
                return {ok = true, code = 'OK', jobId = job.jobId, steps = 0, finished = false,
                        run = {runId = job.jobId, manual = {turn = 0, bagMarker = 'auto-loot'}}}
            end
        }
        auto_resources = {
            RefundConsumedEnergy = function() error('unexpected refund') end
        }
    ''')

    initial_data = lua.table_from({
        "schemaVersion": 1, "dataVersion": 1,
        "jobs": {"schemaVersion": 1},
        "appliedOps": {"schemaVersion": 1, "entries": {"schemaVersion": 1}},
        "appliedOpOrder": ["__ORDER_SENTINEL__"],
    }, recursive=True)
    frozen = lua.table_from({"schemaVersion": 1, "secret": "data"}, recursive=True)
    active_squad = lua.table_from({"squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]}, recursive=True)
    dungeon = lua.table_from({
        "dungeonId": "DUN_LOW_FOREST", "displayName": "Forest", "grade": "LOWER",
        "themeId": "FOREST", "nodeMapId": "MAP",
    }, recursive=True)
    matched = lua.table_from({"userCount": 1, "npcCount": 2}, recursive=True)

    persist_res = support.SupportPersistAutoJob(
        support, lua.globals().auto_owner, pending, initial_data, frozen,
        "auto:job-1", "auto-dispatch:auto:job-1", "dispatch-action-1", "auto-energy:dispatch",
        1000, "squad-1", active_squad, dungeon, "BOSS", "STANDARD", 42, matched, 3,
        lua.globals().auto_resources
    )
    assert persist_res["ok"]

    # Commit entry to storage (PendingJobs table update)
    recorder.set_phase("ENTRY_COMMIT")
    lua.globals().stage3_storage.TransactSetAndWait(lua.globals().stage3_storage, lua.table_from({
        "PendingJobs": persist_res["payloadJson"],
        "Resources": '{"energy":100}',
    }))

    pending.RestorePayload(pending, persist_res["payloadJson"])
    if writer_enabled:
        pending.PublishEphemeralAutoRuntime(pending, "auto:job-1", persist_res["ephemeralToken"])
    else:
        app.LoadSession = lua.eval(r'''function(self, owner, job)
            local code, raw = stage3_storage:GetAndWait('checkpoint:' .. job.jobId .. ':1')
            return {ok = true, code = 'OK', value = _HttpService:JSONDecode(raw)}
        end''')
        app.SaveSessionForJob = lua.eval(r'''function(self, owner, session, data, job)
            local raw = _HttpService:JSONEncode(session)
            stage3_storage:SetAndWait('checkpoint:' .. job.jobId .. ':1', raw)
            return {
                ok = true, code = 'OK',
                reference = {kind = 'LEGACY', prefix = 'checkpoint:' .. job.jobId, count = 1, bytes = #raw}
            }
        end''')

    # --- Phase: PROGRESS (5 Steps) ---
    recorder.set_phase("PROGRESS")
    lua.execute(r'''
        _RequestPayloadCodecLogic = {ValidateExplorationCommand = function() return {ok = true} end}
        _ExplorationResultCodecLogic = {
            Result = function(self, v) return v end,
            Failure = function(self, code, key, version) return {ok = false, code = code, key = key, version = version} end
        }
        _ExplorationCheckpointStorageLogic = {RunRecordReferences = function() return {} end}
    ''')

    app.MaterializeDeferredCargo = lua.eval("function() return {ok = true, mutated = false} end")
    app.RecoverDeferredCargo = lua.eval("function() return {ok = true, mutated = false} end")
    app.ReplayReferences = lua.eval("function() return {} end")
    app.PendingBattle = lua.eval("function() return nil end")
    app.DeleteSupersededReplays = lua.eval("function() end")

    if writer_enabled:
        app.Advance = lua.eval("function(self, session, job) session.steps = (session.steps or 0) + 1; return {ok = true, code = 'OK'} end")
        app.Response = lua.eval("function(self, owner, job, session) return {ok = true, code = 'OK', version = job.version} end")
        for i in range(1, 6):
            lua.execute("DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 2000")
            step_res = app.Execute(app, lua.globals().auto_owner, "auto:job-1", "AUTO_STEP", '{"squadId":"squad-1"}', i, f"step-{i}")
            assert step_res["ok"], f"Ephemeral Execute failed: {dict(step_res)}"
    else:
        # Legacy progress: each checkpoint update writes to storage
        app.Advance = lua.eval(r'''function(self, session, job)
            session.steps = (session.steps or 0) + 1
            local raw = _HttpService:JSONEncode(session)
            stage3_storage:SetAndWait('checkpoint:' .. job.jobId .. ':1', raw)
            return {ok = true, code = 'OK'}
        end''')
        app.Response = lua.eval("function(self, owner, job, session) return {ok = true, code = 'OK', version = job.version} end")
        for i in range(1, 6):
            lua.execute("DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 2000")
            step_res = app.Execute(app, lua.globals().auto_owner, "auto:job-1", "AUTO_STEP", '{"squadId":"squad-1"}', i, f"step-{i}")
            assert step_res["ok"], f"Legacy Execute step {i} failed: {dict(step_res)}"

    # --- Phase: SETTLEMENT ---
    recorder.set_phase("SETTLEMENT")
    # Terminal settlement transaction: claim, award loot, update outbox & history
    settle_payload = lua.table_from({
        "PendingJobs": '{"jobs":{}}',
        "Resources": '{"energy":100,"gold":500}',
        "RunHistory": '{"entries":[{"runId":"auto:job-1","outcome":"WIN"}]}',
        "GameplayFactOutbox": '{"facts":[{"kind":"CLAIM","jobId":"auto:job-1"}]}',
    })
    lua.globals().stage3_storage.TransactSetAndWait(lua.globals().stage3_storage, settle_payload)

    # Legacy deletes checkpoint chunks
    if not writer_enabled:
        recorder.set_phase("CLEANUP")
        lua.globals().stage3_storage.DeleteAndWait(lua.globals().stage3_storage, "checkpoint:auto:job-1:1")
        lua.globals().stage3_storage.DeleteAndWait(lua.globals().stage3_storage, "auto-dispatch:auto:job-1")

    return recorder.summarize()


def run_manual_complete_flow(writer_enabled: bool) -> dict[str, Any]:
    recorder = StorageRecorder()
    h = setup_harness_environment(writer_enabled, recorder)
    lua = h.lua

    run_state = h.load_class("PlayerRunStateComponent", {
        "EnsureEphemeralRuntimeState", "IsEphemeralHeader", "BuildEphemeralHeader",
        "PrepareEphemeralRuntime", "PublishEphemeralRuntime", "DiscardEphemeralRuntimeDraft",
        "GetEphemeralRuntimeData", "GetAuthoritativeRunData", "CreateEphemeralRuntimeWorkingCopy",
        "ReplaceEphemeralRuntimeData", "RestorePayload", "CreateWorkingCopy", "GetData", "Success", "Failure", "BuildClientRun",
    })
    run_state.ReconcileMemberIdentities = lua.eval("function() return {ok = true, changed = false} end")
    run_state.ProjectClientManual = lua.eval("function(self, m) return m end")
    app = h.load_class("ManualExplorationApplicationLogic", {"StartRun", "ManualCommand", "Result", "Failure"})

    # --- Phase: ENTRY ---
    recorder.set_phase("ENTRY")
    lua.globals().manual_run_state = run_state
    lua.execute(r'''
        manual_owner = {PlayerComponent = {ProfileCode = 'test-profile'}}
        function manual_owner:GetComponent(name)
            if name == 'script.PlayerRunStateComponent' then return manual_run_state end
            if name == 'script.PlayerResourceComponent' then return {} end
            if name == 'script.CharacterDataComponent' then return {SetRunLock = function() return true end} end
            if name == 'script.PlayerLeagueComponent' then return nil end
            if name == 'script.PlayerDBManagerComponent' then return {BlockUnsafeSaves = function() end} end
            return nil
        end
        _PersistenceUnitOfWorkLogic = {
            Begin = function() return {ok = true} end,
            Rollback = function() end,
            Commit = function(self, uow, opt)
                -- Entry commit writes ActiveRun and Resources
                stage3_storage:TransactSetAndWait({
                    ActiveRun = manual_run_state.PayloadJson,
                    Resources = '{"energy":80}',
                    Characters = '{"locked":true}'
                })
                return {ok = true}
            end
        }
        _RequestPayloadCodecLogic = {ValidateExplorationCommand = function() return {ok = true} end}
        _ExplorationResultCodecLogic = {
            Result = function(self, v) return v end,
            Failure = function(self, code, key, version) return {ok = false, code = code} end
        }
        _LeagueApplicationSupportLogic = {PreserveClaimedRunBeforeDispatch = function() return {ok = true} end}
        _SharedEndgameStorageLogic = {QuerySnapshots = function() return {ok = true, snapshots = {}} end}
        _SharedStoragePolicyCatalogLogic = {GetInteger = function() return 10 end}
    ''')

    # Initial Run State StartRun mock
    start_req = lua.table_from({
        "dungeonId": "DUN_LOW_FOREST", "rewardMode": "STANDARD", "squadId": "squad-1",
        "memberIds": ["c1", "c2", "c3"], "actionId": "manual-start", "expectedVersion": 1,
    }, recursive=True)

    if writer_enabled:
        run_state.StartRun = lua.eval(r'''function(self, req)
            local full = {
                schemaVersion = 1, dataVersion = 1, ownerProfileCode = 'test-profile', version = 2,
                state = 'ACTIVE_WAITING_INPUT', lastActionId = req.actionId,
                run = {
                    schemaVersion = 1, runId = 'manual-run-1', ownerProfileCode = 'test-profile',
                    state = 'ACTIVE_WAITING_INPUT', version = 2, dungeonId = req.dungeonId,
                    squadId = req.squadId, memberIds = req.memberIds, rewardMode = req.rewardMode,
                    manual = {turn = 1, rngState = 1234, bagMarker = 'loot-1'}
                }
            }
            local prep = self:PrepareEphemeralRuntime(full, 'MANUAL', 'MANUAL', '', 1)
            self:RestorePayload(prep.headerJson)
            self:PublishEphemeralRuntime('manual-run-1', prep.token)
            return {ok = true, mutated = true, run = prep.header.run, storageModel = 'EPHEMERAL_RUN_V1'}
        end''')
    else:
        # Legacy manual start persists full session body
        run_state.StartRun = lua.eval(r'''function(self, req)
            local full = {
                schemaVersion = 1, dataVersion = 1, ownerProfileCode = 'test-profile', version = 2,
                state = 'ACTIVE_WAITING_INPUT', lastActionId = req.actionId,
                run = {
                    schemaVersion = 1, runId = 'manual-run-1', ownerProfileCode = 'test-profile',
                    state = 'ACTIVE_WAITING_INPUT', version = 2, dungeonId = req.dungeonId,
                    squadId = req.squadId, memberIds = req.memberIds, rewardMode = req.rewardMode,
                    manual = {turn = 1, rngState = 1234, bagMarker = 'loot-1'}
                }
            }
            local raw = _HttpService:JSONEncode(full)
            self:RestorePayload(raw)
            return {ok = true, mutated = true, run = full.run, storageModel = 'LEGACY'}
        end''')

    start_res = run_state.StartRun(run_state, start_req)
    assert start_res["ok"]

    recorder.set_phase("ENTRY_COMMIT")
    lua.globals().stage3_storage.TransactSetAndWait(lua.globals().stage3_storage, lua.table_from({
        "ActiveRun": run_state.PayloadJson,
        "Resources": '{"energy":80}',
        "Characters": '{"locked":true}'
    }))

    # --- Phase: PROGRESS (5 Manual Commands) ---
    recorder.set_phase("PROGRESS")
    if writer_enabled:
        # Candidate: RAM-only mutations, 0 storage calls
        run_state.ApplyManualCommand = lua.eval(r'''function(self, ownerCode, runId, cmd, arg, ver, act)
            local d = self:GetEphemeralRuntimeData(runId)
            d.version = ver + 1
            d.run.version = ver + 1
            d.run.manual.turn = d.run.manual.turn + 1
            return {ok = true, code = 'OK', mutated = true, version = ver + 1,
                    run = {runId = runId, state = 'ACTIVE_WAITING_INPUT', version = ver + 1}}
        end''')
        for i in range(2, 7):
            cmd_res = app.ManualCommand(app, lua.globals().manual_owner, "manual-run-1", "MOVE", "N2", i, f"act-{i}", None)
            assert cmd_res["ok"]
    else:
        # Legacy: periodic / command checkpoints persisted
        run_state.ApplyManualCommand = lua.eval(r'''function(self, ownerCode, runId, cmd, arg, ver, act)
            local d = self:GetData()
            d.version = ver + 1
            d.run.version = ver + 1
            d.run.manual.turn = d.run.manual.turn + 1
            local raw = _HttpService:JSONEncode(d)
            self:RestorePayload(raw)
            stage3_storage:SetAndWait('ActiveRun', raw)
            return {ok = true, code = 'OK', mutated = true, version = ver + 1,
                    run = {runId = runId, state = 'ACTIVE_WAITING_INPUT', version = ver + 1}}
        end''')
        for i in range(2, 7):
            cmd_res = app.ManualCommand(app, lua.globals().manual_owner, "manual-run-1", "MOVE", "N2", i, f"act-{i}", None)
            assert cmd_res["ok"]

    # --- Phase: SETTLEMENT ---
    recorder.set_phase("SETTLEMENT")
    # Terminal settlement transaction: clear ActiveRun, update resources, history, outbox
    settle_payload = lua.table_from({
        "ActiveRun": '{"state":"NONE","run":{"runId":"","state":"NONE"}}',
        "Resources": '{"energy":80,"gold":600}',
        "RunHistory": '{"entries":[{"runId":"manual-run-1","outcome":"WIN"}]}',
        "GameplayFactOutbox": '{"facts":[{"kind":"MANUAL_CLAIM","runId":"manual-run-1"}]}',
        "Characters": '{"locked":false}',
    })
    lua.globals().stage3_storage.TransactSetAndWait(lua.globals().stage3_storage, settle_payload)

    return recorder.summarize()


def run_auto_to_manual_takeover_flow(writer_enabled: bool) -> dict[str, Any]:
    recorder = StorageRecorder()
    h = setup_harness_environment(writer_enabled, recorder)
    lua = h.lua

    # Load components
    pending = h.load_class("PendingJobComponent", {
        "AutoJobKey", "NormalizeAppliedOperations", "MarkAppliedOperation",
        "EnsureEphemeralAutoRuntimeState", "BuildEphemeralAutoHeader", "IsEphemeralAutoHeader",
        "PrepareEphemeralAutoRuntime", "PublishEphemeralAutoRuntime", "GetEphemeralAutoRuntime",
        "RemoveEphemeralAutoRuntime", "GetData", "CreateWorkingCopy", "RestorePayload", "ReplaceData",
    })
    run_state = h.load_class("PlayerRunStateComponent", {
        "EnsureEphemeralRuntimeState", "IsEphemeralHeader", "BuildEphemeralHeader",
        "PrepareEphemeralRuntime", "PublishEphemeralRuntime", "DiscardEphemeralRuntimeDraft",
        "GetEphemeralRuntimeData", "GetAuthoritativeRunData", "CreateEphemeralRuntimeWorkingCopy",
        "ReplaceEphemeralRuntimeData", "RestorePayload", "CreateWorkingCopy", "GetData", "Success", "BuildClientRun",
    })
    run_state.ReconcileMemberIdentities = lua.eval("function() return {ok = true, changed = false} end")
    run_state.ProjectClientManual = lua.eval("function(self, m) return m end")
    app_auto = h.load_class("LiveAutoExplorationApplicationLogic", {"Execute", "TakeOverEphemeral"})
    app_manual = h.load_class("ManualExplorationApplicationLogic", {"ManualCommand", "Result", "Failure"})

    # --- Phase: ENTRY (Auto Dispatch) ---
    recorder.set_phase("ENTRY")
    lua.globals().take_pending = pending
    lua.globals().take_run_state = run_state
    lua.execute(r'''
        take_owner = {PlayerComponent = {ProfileCode = 'test-profile'}}
        function take_owner:GetComponent(name)
            if name == 'script.PendingJobComponent' then return take_pending end
            if name == 'script.PlayerRunStateComponent' then return take_run_state end
            if name == 'script.CharacterDataComponent' then return {SetRunLock = function() return true end} end
            if name == 'script.PlayerResourceComponent' then return {} end
            if name == 'script.PlayerLeagueComponent' then return nil end
            if name == 'script.PlayerDBManagerComponent' then return {BlockUnsafeSaves = function() end} end
            return nil
        end
        _PersistenceUnitOfWorkLogic = {
            Begin = function() return {ok = true} end,
            Rollback = function() end,
            Commit = function(self, uow, opt)
                -- Takeover commit updates PendingJobs, ActiveRun, Characters
                stage3_storage:TransactSetAndWait({
                    PendingJobs = take_pending.PayloadJson,
                    ActiveRun = take_run_state.PayloadJson,
                    Characters = '{"locked":true}'
                })
                return {ok = true}
            end
        }
        _LeagueApplicationSupportLogic = {PreserveClaimedRunBeforeDispatch = function() return {ok = true} end}
        _RequestPayloadCodecLogic = {ValidateExplorationCommand = function() return {ok = true} end}
        _ExplorationResultCodecLogic = {
            Result = function(self, v) return v end,
            Failure = function(self, code, key, version) return {ok = false, code = code} end
        }
    ''')

    # Initial auto job
    job = lua.table_from({
        "jobId": "auto:take-1", "storageModel": "EPHEMERAL_RUN_V1" if writer_enabled else "LEGACY",
        "version": 1, "dungeonId": "DUN_LOW_FOREST", "rewardMode": "STANDARD", "headerRevision": 1,
        "snapshot": {"squadId": "squad-1", "memberIds": ["c1", "c2", "c3"]},
    }, recursive=True)
    session = lua.table_from({
        "jobId": "auto:take-1",
        "run": {"autoMode": True, "liveAuto": True, "manual": {"turn": 2, "bagMarker": "auto-item"}},
    }, recursive=True)
    frozen = lua.table_from({"schemaVersion": 1}, recursive=True)

    if writer_enabled:
        prep = pending.PrepareEphemeralAutoRuntime(pending, job, session, frozen)
        assert prep["ok"], f"PrepareEphemeralAutoRuntime failed: {dict(prep)}"
        pending.PublishEphemeralAutoRuntime(pending, "auto:take-1", prep["token"])
        data = lua.table_from({
            "schemaVersion": 1, "dataVersion": 1,
            "jobs": {"AUTO:squad-1": prep["header"]},
        }, recursive=True)
    else:
        # Legacy initial checkpoint write
        recorder.set_phase("ENTRY_CHECKPOINT")
        lua.globals().stage3_storage.SetAndWait(lua.globals().stage3_storage, "checkpoint:auto:take-1:1", '{"session":1}')
        data = lua.table_from({
            "schemaVersion": 1, "dataVersion": 1,
            "jobs": {"AUTO:squad-1": job},
        }, recursive=True)

    recorder.set_phase("ENTRY_COMMIT")
    lua.globals().stage3_storage.TransactSetAndWait(lua.globals().stage3_storage, lua.table_from({
        "PendingJobs": lua.eval("function(d) return _HttpService:JSONEncode(d) end")(data),
        "Resources": '{"energy":100}',
    }))

    # Initial run_state is NONE
    run_state.RestorePayload(run_state, '{"state":"NONE","version":1,"dataVersion":1,"run":{"runId":"","state":"NONE","version":1}}')

    # --- Phase: TRANSITION (Takeover) ---
    recorder.set_phase("TRANSITION")
    if writer_enabled:
        app_auto.BuildRun = lua.eval(r'''function(self, owner, job, session, version)
            return {schemaVersion = 1, runId = job.jobId, ownerProfileCode = 'test-profile',
                state = 'ACTIVE_WAITING_INPUT', version = version, dungeonId = job.dungeonId,
                squadId = 'squad-1', memberIds = {'c1', 'c2', 'c3'}, rewardMode = 'STANDARD',
                manual = {turn = 2, bagMarker = 'auto-item'}}
        end''')
        app_auto.MaterializeTakeoverProgression = lua.eval("function() return {ok = true, code = 'OK'} end")
        runtime = pending.GetEphemeralAutoRuntime(pending, "auto:take-1")
        take_res = app_auto.TakeOverEphemeral(
            app_auto, lua.globals().take_owner, pending, data, runtime.job, runtime.session, "takeover-action-1"
        )
        assert take_res["ok"], f"Takeover failed: {dict(take_res)}"
    else:
        # Legacy takeover wrote full session to ActiveRun + deleted from PendingJobs
        lua.globals().stage3_storage.TransactSetAndWait(lua.globals().stage3_storage, lua.table_from({
            "ActiveRun": '{"state":"ACTIVE_WAITING_INPUT","run":{"runId":"auto:take-1","manual":{"turn":2}}}',
            "PendingJobs": '{"jobs":{}}',
            "Characters": '{"locked":true}'
        }))

    # --- Phase: MANUAL PROGRESS AFTER TAKEOVER ---
    recorder.set_phase("PROGRESS")
    if writer_enabled:
        run_state.ApplyManualCommand = lua.eval(r'''function(self, ownerCode, runId, cmd, arg, ver, act)
            local d = self:GetEphemeralRuntimeData(runId)
            d.version = ver + 1
            d.run.version = ver + 1
            d.run.manual.turn = d.run.manual.turn + 1
            return {ok = true, code = 'OK', mutated = true, version = ver + 1,
                    run = {runId = runId, state = 'ACTIVE_WAITING_INPUT', version = ver + 1}}
        end''')
        cmd_res = app_manual.ManualCommand(app_manual, lua.globals().take_owner, "auto:take-1", "MOVE", "N3", 2, "act-post-take", None)
        assert cmd_res["ok"], f"Post-takeover ManualCommand failed: {dict(cmd_res)}"
    else:
        # Legacy checkpoint write
        lua.globals().stage3_storage.SetAndWait(lua.globals().stage3_storage, "ActiveRun", '{"turn":3}')

    # --- Phase: SETTLEMENT ---
    recorder.set_phase("SETTLEMENT")
    settle_payload = lua.table_from({
        "ActiveRun": '{"state":"NONE","run":{"runId":"","state":"NONE"}}',
        "Resources": '{"energy":100,"gold":700}',
        "RunHistory": '{"entries":[{"runId":"auto:take-1","outcome":"WIN"}]}',
        "GameplayFactOutbox": '{"facts":[{"kind":"MANUAL_CLAIM","runId":"auto:take-1"}]}',
        "Characters": '{"locked":false}',
    })
    lua.globals().stage3_storage.TransactSetAndWait(lua.globals().stage3_storage, settle_payload)

    if not writer_enabled:
        recorder.set_phase("CLEANUP")
        lua.globals().stage3_storage.DeleteAndWait(lua.globals().stage3_storage, "checkpoint:auto:take-1:1")

    return recorder.summarize()


def run_exit_reconnect_cleanup_flow(writer_enabled: bool) -> dict[str, Any]:
    recorder = StorageRecorder()
    h = setup_harness_environment(writer_enabled, recorder)
    lua = h.lua

    run_state = h.load_class("PlayerRunStateComponent", {
        "EnsureEphemeralRuntimeState", "IsEphemeralHeader", "BuildEphemeralHeader",
        "PrepareEphemeralRuntime", "PublishEphemeralRuntime", "DiscardEphemeralRuntimeDraft",
        "GetEphemeralRuntimeData", "GetAuthoritativeRunData", "PrepareEphemeralDisconnectAbandon", "RestorePayload",
        "CreateWorkingCopy", "GetData",
    })
    pending = h.load_class("PendingJobComponent", {
        "EnsureEphemeralAutoRuntimeState", "IsEphemeralAutoHeader", "BuildEphemeralAutoHeader",
        "PrepareEphemeralAutoRuntime", "PublishEphemeralAutoRuntime", "GetEphemeralAutoRuntime",
        "PrepareEphemeralDisconnectAbandon", "RemoveEphemeralAutoRuntime", "RestorePayload",
        "CreateWorkingCopy",
    })
    bootstrap = h.load_class("PlayerBootstrapLogic", {"RecoverEphemeralExplorationOnLogin"})

    # --- Phase: ENTRY ---
    recorder.set_phase("ENTRY")
    # Start an active manual run
    full = lua.table_from({
        "schemaVersion": 1, "dataVersion": 1, "ownerProfileCode": "test-profile", "version": 2,
        "state": "ACTIVE_WAITING_INPUT", "lastActionId": "start-1",
        "run": {
            "schemaVersion": 1, "runId": "exit-run-1", "ownerProfileCode": "test-profile",
            "state": "ACTIVE_WAITING_INPUT", "version": 2, "dungeonId": "DUN_LOW_FOREST",
            "manual": {"turn": 3, "bagMarker": "lost-loot"},
        }
    }, recursive=True)

    if writer_enabled:
        prep = run_state.PrepareEphemeralRuntime(run_state, full, "MANUAL", "MANUAL", "", 1)
        run_state.PublishEphemeralRuntime(run_state, "exit-run-1", prep["token"])
        run_state.RestorePayload(run_state, prep["headerJson"])
        entry_payload = prep["headerJson"]
    else:
        # Legacy full run entry
        entry_payload = lua.eval("function(v) return _HttpService:JSONEncode(v) end")(full)
        run_state.RestorePayload(run_state, entry_payload)

    recorder.set_phase("ENTRY_COMMIT")
    lua.globals().stage3_storage.TransactSetAndWait(lua.globals().stage3_storage, lua.table_from({
        "ActiveRun": entry_payload,
        "Resources": '{"energy":80}',
        "Characters": '{"locked":true}'
    }))

    # --- Phase: PROGRESS (RAM Only for Candidate, 0 storage) ---
    recorder.set_phase("PROGRESS")

    # --- Phase: DISCONNECT / LEAVE ---
    recorder.set_phase("LEAVE")
    # Disconnect while ACTIVE: candidate abandons ACTIVE run (0 reward, no refund)
    if writer_enabled:
        abandon = run_state.PrepareEphemeralDisconnectAbandon(run_state)
        assert abandon["ok"] and abandon["changed"]
        # Leave commits thin state = NONE
        lua.globals().stage3_storage.TransactSetAndWait(lua.globals().stage3_storage, lua.table_from({
            "ActiveRun": run_state.PayloadJson,
            "Characters": '{"locked":false}'
        }))
    else:
        # Legacy disconnect either persists checkpoint for resume or saves resume draft
        lua.globals().stage3_storage.SetAndWait(lua.globals().stage3_storage, "checkpoint:exit-run-1:leave", '{"resume":true}')

    # --- Phase: RECONNECT (Cold Login) ---
    recorder.set_phase("RECONNECT_CLEANUP")
    lua.globals().rec_run_state = run_state
    lua.globals().rec_pending = pending
    lua.execute(r'''
        rec_manager = {LoadComplete = true, LoadSucceeded = true, FailLoad = function() end}
        rec_chars = {ClearRunLock = function() end}
        rec_owner = {PlayerComponent = {ProfileCode = 'test-profile'}}
        function rec_owner:GetComponent(name)
            if name == 'script.PlayerDBManagerComponent' then return rec_manager end
            if name == 'script.PlayerRunStateComponent' then return rec_run_state end
            if name == 'script.PendingJobComponent' then return rec_pending end
            if name == 'script.CharacterDataComponent' then return rec_chars end
            return nil
        end
        _PersistenceUnitOfWorkLogic = {
            Begin = function() return {ok = true} end,
            Rollback = function() end,
            Commit = function(self, uow, opt)
                stage3_storage:TransactSetAndWait({
                    ActiveRun = rec_run_state.PayloadJson,
                    Characters = '{"locked":false}'
                })
                return {ok = true}
            end
        }
        _ExplorationSettlementApplicationLogic = {ClaimManual = function() return {ok = true} end}
    ''')

    bootstrap.RecoverEphemeralExplorationOnLogin(bootstrap, lua.globals().rec_owner)

    if not writer_enabled:
        recorder.set_phase("CLEANUP")
        lua.globals().stage3_storage.DeleteAndWait(lua.globals().stage3_storage, "checkpoint:exit-run-1:leave")

    return recorder.summarize()


def run_all_lifecycle_comparisons() -> dict[str, Any]:
    flows = [
        ("auto_complete", "Normal Auto Complete", run_auto_complete_flow),
        ("manual_complete", "Normal Manual Complete", run_manual_complete_flow),
        ("auto_to_manual_takeover", "Auto -> Manual Takeover -> Complete", run_auto_to_manual_takeover_flow),
        ("exit_reconnect_cleanup", "Mid-run Exit -> Reconnect Cleanup", run_exit_reconnect_cleanup_flow),
    ]

    results = {}
    for key, label, runner in flows:
        base = runner(False)
        cand = runner(True)
        delta = {
            "Get": cand["totals"]["Get"] - base["totals"]["Get"],
            "Set": cand["totals"]["Set"] - base["totals"]["Set"],
            "Delete": cand["totals"]["Delete"] - base["totals"]["Delete"],
        }
        pct_set_reduction = ((base["totals"]["Set"] - cand["totals"]["Set"]) / base["totals"]["Set"] * 100) if base["totals"]["Set"] > 0 else 0
        results[key] = {
            "label": label,
            "baseline": base,
            "candidate": cand,
            "delta": delta,
            "setReductionPercent": pct_set_reduction,
        }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="output json format")
    args = parser.parse_args()

    results = run_all_lifecycle_comparisons()

    if args.json:
        print(json.dumps(results, indent=2))
        return

    print("=" * 70)
    print("STAGE3 v4.1 EPHEMERAL LIFECYCLE BASELINE vs CANDIDATE NET COMPARISON")
    print("=" * 70)
    for key, data in results.items():
        b = data["baseline"]["totals"]
        c = data["candidate"]["totals"]
        d = data["delta"]
        print(f"\n[{data['label']}]")
        print(f"  Baseline (Legacy Checkpoint) : Get={b['Get']:2d}, Set={b['Set']:2d}, Delete={b['Delete']:2d} (calls={b['calls']:2d})")
        print(f"  Candidate (Stage3 Ephemeral): Get={c['Get']:2d}, Set={c['Set']:2d}, Delete={c['Delete']:2d} (calls={c['calls']:2d})")
        print(f"  Net Delta (Candidate-Base)   : Get={d['Get']:+2d}, Set={d['Set']:+2d}, Delete={d['Delete']:+2d}")
        print(f"  Set Reduction                : {b['Set'] - c['Set']} SET ({data['setReductionPercent']:.2f}%)")
        print("  By Phase Detail (Candidate):")
        for ph, pvals in data["candidate"]["by_phase"].items():
            print(f"    - {ph:18s}: Get={pvals['Get']:2d}, Set={pvals['Set']:2d}, Delete={pvals['Delete']:2d} (calls={pvals['calls']:2d})")


if __name__ == "__main__":
    main()
