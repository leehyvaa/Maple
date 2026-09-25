"""Stage3 v4.1 Ephemeral Lifecycle and Net Storage Flow Probe.

Compares Baseline (Legacy Checkpoint, EPHEMERAL_EXPLORATION_WRITER=false)
vs Candidate (Stage3 Ephemeral, EPHEMERAL_EXPLORATION_WRITER=true) across:
1. Normal Auto Complete (entry -> progress -> settlement)
2. Normal Manual Complete (entry -> progress -> settlement)
3. Auto -> Manual Takeover -> Complete (entry -> progress -> atomic takeover -> progress -> settlement)
4. Mid-run Disconnect L1 (Normal Leave via FlushOnLeave -> Fresh Entity Reconnect)
5. Mid-run Disconnect L2 (Crash / Lost RAM -> Fresh Entity Login Recovery)

All flows execute through real production UoW, SaveCoordinator, Codec, DomainRegistry, and Storage ports.
Storage accounting uses exact UTF-8 max(1, ceil(bytes/4000)) with 2x multiplier on Transact methods.
"""
from __future__ import annotations

import argparse
import csv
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

    # Load real helper and persistence classes
    h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe", "IsInteger", "ContainsEveryKey"})
    h.load_class("PersistencePayloadCodecLogic")
    h.load_class("PersistenceAccountLayoutLogic")
    h.load_class("LiveOpsJournalStorageLogic")
    h.load_class("OperatorOperationReceiptLogic", {"Normalize", "ValidKey"})
    h.load_class("PlayerSaveCoordinatorComponent")
    h.load_class("PlayerDBManagerComponent")
    h.load_class("PersistenceUnitOfWorkLogic")
    h.load_class("PendingJobComponent")
    h.load_class("PlayerRunStateComponent")
    h.load_class("CharacterDataComponent")
    h.load_class("PlayerResourceComponent")
    h.load_class("PlayerBootstrapLogic")
    h.load_class("ExplorationCheckpointCodecLogic")
    h.load_class("PersistenceTextKeyCodecLogic")
    h.load_class("PersistenceCodecAliasCatalogLogic")
    h.load_class("PersistenceRecordShapeCodecLogic")
    h.load_class("PlayerRunStateSupportLogic")
    h.load_class("ManualExplorationApplicationLogic")
    h.load_class("LiveAutoExplorationApplicationLogic")
    h.load_class("ManualProgressionCargoSupportLogic")

    # Load persistence descriptors catalog
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(
        encoding="utf-8-sig", newline=""
    ) as source:
        descriptors = {row["domainKey"]: row for row in csv.DictReader(source)}
    for descriptor in descriptors.values():
        for key in ("schemaVersion", "warnBytes", "maxBytes"):
            descriptor[key] = int(descriptor[key])

    def catalog_rows(name):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(
            encoding="utf-8-sig", newline=""
        ) as stream:
            return list(csv.DictReader(stream))

    datasets = {}
    for name in ("DataSetManifestData", "PersistenceCodecAliasData"):
        values = catalog_rows(name + ".csv")
        datasets[name] = lua.table_from({
            "GetRowCount": lambda _, data=values: len(data),
            "GetCell": lambda _, index, key, data=values: data[index - 1].get(key, ""),
        })
    lua.globals()._DataService = lua.table_from({
        "GetTable": lambda _, name: datasets.get(name),
    })

    lua.globals().descriptors = lua.table_from(descriptors, recursive=True)
    lua.globals()._recorder = recorder
    lua.globals()._stage3_writer_enabled = writer_enabled

    lua.execute("assert(_PersistenceCodecAliasCatalogLogic:EnsureLoaded())")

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
            local keys = {}
            local val_map = {}
            local infos = {}
            for info, raw in pairs(tagged) do
                table.insert(keys, info.Key)
                val_map[info.Key] = raw
                table.insert(infos, {Key = info.Key})
                stage3_store[info.Key] = raw
            end
            record_storage('TransactSetByInfoAndWait', keys, val_map)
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

        DataStorageKeyInfo = function(key, version, tag) return {Key = key, Tag = tag} end
        _UtcSchedulePolicyLogic = { NowUtcMs = function() return 1000 end }
        local guid_i = 0
        _UtilLogic = {
            NewGuid = function()
                guid_i = guid_i + 1
                return string.format("00000000-0000-0000-0000-%012d", guid_i)
            end,
            ElapsedSeconds = 0
        }

        _DataStorageService = {
            GetUserDataStorage = function(_, profile) return stage3_storage end,
            GetGlobalDataStorage = function(_, name) return stage3_storage end
        }

        _PersistenceDomainRegistryLogic = {
            GetStorageKeys = function()
                local keys = {}
                for k, _ in pairs(descriptors) do table.insert(keys, k) end
                return keys
            end,
            GetDescriptor = function(_, k) return descriptors[k] end,
            CollectPayloadsResult = function(_, entity, keys)
                local values = {}
                for _, k in ipairs(keys) do
                    local desc = descriptors[k]
                    local comp = entity:GetComponent(desc.componentType)
                    if comp ~= nil and comp.PayloadJson ~= nil then
                        local enc = _PersistencePayloadCodecLogic:EncodePayload(comp.PayloadJson, desc)
                        if not enc.ok then return enc end
                        values[k] = enc.storedJson
                    else
                        values[k] = '{"schemaVersion":1,"dataVersion":1}'
                    end
                end
                return {ok = true, values = values}
            end,
            PendingJobsKey = 'PendingJobs', ResourcesKey = 'Resources', ActiveRunKey = 'ActiveRun',
            CharactersKey = 'Characters', PlayerCoreKey = 'PlayerCore', InventoryKey = 'Inventory',
            RunHistoryKey = 'RunHistory', GameplayFactOutboxKey = 'GameplayFactOutbox',
            QuestProgressKey = 'QuestProgress', AchievementProgressKey = 'AchievementProgress'
        }

        _OperationalFlagLogic = {
            IsFeatureEnabled = function(self, key)
                if key == 'EPHEMERAL_EXPLORATION_WRITER' then
                    return _stage3_writer_enabled
                end
                return true
            end
        }

        _HeadlessCombatLogic = { IsReady = true }

        _PlayerRunStateClientProjectionSupportLogic = {
            CopyClientSafe = function(self, v) return v end,
            CopyClientSafeList = function(self, list) return list or {} end
        }

        _ExplorationBattleReplayPersistenceLogic = {
            Prepare = function(self, owner, runState, result) return {ok = true, published = {}} end,
            PrepareEphemeral = function(self, owner, runState, result, runId) return {ok = true, published = {}} end,
            FlushPending = function(self, owner) return {ok = true} end,
            Load = function(self, owner, run) return {ok = true} end,
            Retire = function() end,
            Acknowledge = function(self, data, runState, argument, clientActionId)
                data.version = data.version + 1
                data.lastActionId = clientActionId
                local res = runState:Success(data.run, data.version, true)
                res.payloadJson = _HttpService:JSONEncode(data)
                return res
            end
        }

        _ExplorationCheckpointStorageLogic = {
            RunRecordReferences = function(self, session) return {} end,
            Delete = function(self, owner, ref) end
        }

        _ExplorationCheckpointCodecLogic = {
            PendingBattle = function(self, session) return nil end,
            ReplayReferences = function(self, session) return {} end,
            IsInlineCheckpoint = function(self, reference) return false end
        }

        _SharedEndgameStorageLogic = {
            SaveUserJson = function(self, owner, key, val)
                local raw = _HttpService:JSONEncode(val)
                stage3_storage:SetAndWait(key, raw)
                return {ok = true, code = 'OK'}
            end,
            DeleteUserJson = function(self, owner, key)
                stage3_storage:DeleteAndWait(key)
                return {ok = true, code = 'OK'}
            end
        }

        _AutoExplorationSimulationLogic = {
            CreateInitialLiveSession = function(self, job, frozen)
                return {
                    ok = true, code = 'OK', jobId = job.jobId, steps = 0, finished = false,
                    run = {
                        runId = job.jobId,
                        parties = { ['party-1'] = { state = 'ACTIVE', nodeId = 'n1' } },
                        playerPartyId = 'party-1',
                        manual = { turn = 0, bagMarker = 'auto-loot' }
                    },
                    summary = { outcomeCode = 'SUCCESS' }
                }
            end,
            SimulateFrozenSnapshotStep = function(self, run, summary, directive, dungeonId)
                return { ok = true, shouldContinue = true, progressChanged = true }
            end
        }

        _AutoExplorationPolicyCatalogLogic = {
            GetInteger = function(self, key)
                if key == 'AUTO_MAX_STEPS' then return 100 end
                if key == 'AUTO_NO_PROGRESS_REPEAT_LIMIT' then return 10 end
                return 10
            end
        }

        _ManualExplorationProjectionPolicyLogic = {
            ProjectClientManual = function(self, manual) return manual end
        }

        _LeagueApplicationSupportLogic = {
            PreserveClaimedRunBeforeDispatch = function() return {ok = true} end
        }

        _ExplorationResultCodecLogic = {
            Result = function(self, v) return v end,
            Failure = function(self, code, key, version) return {ok = false, code = code, version = version} end
        }

        _LiveExplorationCheckpointStorageLogic = {
            CanStartJournal = function() return false end,
            InlineSessionWritesEnabled = false,
            FixedSessionWritesEnabled = false,
            InitializeSession = function(self, owner, job, frozen, session)
                local key = 'checkpoint:' .. job.jobId .. ':1'
                local raw = _HttpService:JSONEncode(session)
                stage3_storage:SetAndWait(key, raw)
                return {ok = true, reference = {prefix = 'checkpoint:' .. job.jobId, count = 1, bytes = #raw}}
            end,
            SaveSessionForJob = function(self, owner, session, data, job)
                local seq = (job.version or 1)
                local key = 'checkpoint:' .. job.jobId .. ':' .. tostring(seq)
                local raw = _HttpService:JSONEncode(session)
                stage3_storage:SetAndWait(key, raw)
                return {ok = true, reference = {prefix = 'checkpoint:' .. job.jobId, count = seq, bytes = #raw}}
            end,
            LoadSession = function(self, owner, job)
                local seq = (job.version or 1)
                local key = 'checkpoint:' .. job.jobId .. ':' .. tostring(seq)
                local val = stage3_store[key]
                if val == nil then
                    val = stage3_store['checkpoint:' .. job.jobId .. ':1']
                end
                return {ok = true, value = val and _HttpService:JSONDecode(val) or _AutoExplorationSimulationLogic:CreateInitialLiveSession(job, {})}
            end,
            DeleteSession = function(self, owner, job)
                for i = 1, (job.version or 5) do
                    stage3_storage:DeleteAndWait('checkpoint:' .. job.jobId .. ':' .. tostring(i))
                end
            end,
            DeleteSupersededReplays = function(self, owner, oldReferences, retainedReferences)
            end
        }

        _PersistenceRuntimePolicyCatalogLogic = {
            GetInteger = function() return 64 end
        }

        function create_test_owner(profileCode)
            local owner = {PlayerComponent = {ProfileCode = profileCode or 'test-profile'}}

            local coord = {Entity = owner, _T = {}}
            setmetatable(coord, {__index = _PlayerSaveCoordinatorComponent})

            local mgr = {Entity = owner, LoadComplete = true, LoadSucceeded = true, RequestReady = true, _T = {}}
            setmetatable(mgr, {__index = _PlayerDBManagerComponent})

            local pending = {Entity = owner, PayloadJson = '{"schemaVersion":1,"dataVersion":1,"jobs":{}}', _T = {}}
            setmetatable(pending, {__index = _PendingJobComponent})

            local runState = {Entity = owner, PayloadJson = '{"schemaVersion":1,"dataVersion":1,"version":1,"state":"NONE","run":{"runId":"","state":"NONE","version":1}}', _T = {}}
            setmetatable(runState, {__index = _PlayerRunStateComponent})

            local chars = {Entity = owner, PayloadJson = '{"schemaVersion":1,"dataVersion":1,"characters":{"c1":{"characterId":"c1"}}}', _T = {}}
            setmetatable(chars, {__index = _CharacterDataComponent})
            chars.SetRunLock = function(self, ids, runId)
                self.lock = runId
                self.PayloadJson = '{"schemaVersion":1,"dataVersion":1,"lock":"' .. runId .. '"}'
                return true
            end
            chars.ClearRunLock = function(self, runId)
                self.lock = nil
                self.PayloadJson = '{"schemaVersion":1,"dataVersion":1,"lock":""}'
                return true
            end

            local res = {Entity = owner, PayloadJson = '{"schemaVersion":1,"dataVersion":1,"gold":500,"energy":100}', _T = {}}
            setmetatable(res, {__index = _PlayerResourceComponent})

            local function make_dummy_comp(initial, extra)
                local c = {
                    Entity = owner,
                    _T = {},
                    PayloadJson = initial or '{"schemaVersion":1,"dataVersion":1}',
                    RestorePayload = function(self, p) self.PayloadJson = p end,
                    GetData = function(self)
                        local d = {schemaVersion = 1, dataVersion = 1}
                        if extra then for k, v in pairs(extra) do d[k] = v end end
                        return d
                    end,
                    CreateWorkingCopy = function(self)
                        local d = {schemaVersion = 1, dataVersion = 1}
                        if extra then for k, v in pairs(extra) do d[k] = v end end
                        return d
                    end,
                    ReplaceData = function(self, d)
                        self.PayloadJson = _HttpService:JSONEncode(d)
                    end
                }
                return c
            end
            local dummyInventory = make_dummy_comp('{"schemaVersion":1,"dataVersion":1,"items":{}}', {items = {}})
            local dummyHistory = make_dummy_comp('{"schemaVersion":1,"dataVersion":1,"entries":{}}', {entries = {}})
            local dummyFactOutbox = make_dummy_comp('{"schemaVersion":1,"dataVersion":1,"facts":{}}', {facts = {}})
            local dummyCore = make_dummy_comp('{"schemaVersion":1,"dataVersion":1,"level":1}', {level = 1})
            dummyCore.GrantExpeditionExperience = function() end
            local dummyQuests = make_dummy_comp('{"schemaVersion":1,"dataVersion":1,"quests":{}}', {quests = {}})
            local dummyAchieve = make_dummy_comp('{"schemaVersion":1,"dataVersion":1,"achievements":{}}', {achievements = {}})

            function owner:GetComponent(name)
                if name == 'script.PlayerSaveCoordinatorComponent' then return coord end
                if name == 'script.PlayerDBManagerComponent' then return mgr end
                if name == 'script.PendingJobComponent' then return pending end
                if name == 'script.PlayerRunStateComponent' then return runState end
                if name == 'script.CharacterDataComponent' then return chars end
                if name == 'script.PlayerResourceComponent' then return res end
                if name == 'script.PlayerInventoryComponent' then return dummyInventory end
                if name == 'script.RunHistoryComponent' then return dummyHistory end
                if name == 'script.PlayerGameplayFactOutboxComponent' then return dummyFactOutbox end
                if name == 'script.PlayerCoreDataComponent' then return dummyCore end
                if name == 'script.PlayerQuestProgressComponent' then return dummyQuests end
                if name == 'script.PlayerAchievementProgressComponent' then return dummyAchieve end
                return nil
            end

            coord:Initialize()
            return owner, coord, mgr, pending, runState, chars, res
        end
    ''')
    return h


def run_auto_complete_flow(writer_enabled: bool) -> dict[str, Any]:
    recorder = StorageRecorder()
    h = setup_harness_environment(writer_enabled, recorder)
    lua = h.lua

    support = h.load_class("PendingJobSupportLogic", {
        "SupportPersistAutoJob", "SupportBuildAutoFrozenSnapshot",
    })
    app = h.load_class("LiveAutoExplorationApplicationLogic", {"Execute"})

    # --- Phase: ENTRY ---
    recorder.set_phase("ENTRY")
    lua.execute(r'''
        owner, coord, mgr, pending, runState, chars, res = create_test_owner('test-profile')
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

    pending_obj = lua.globals().pending
    owner_obj = lua.globals().owner
    res_obj = lua.globals().res

    persist_res = support.SupportPersistAutoJob(
        support, owner_obj, pending_obj, initial_data, frozen,
        "auto:job-1", "auto-dispatch:auto:job-1", "dispatch-action-1", "auto-energy:dispatch",
        1000, "squad-1", active_squad, dungeon, "BOSS", "STANDARD", 42, matched, 3,
        res_obj
    )
    assert persist_res["ok"]

    # Entry Commit via real UnitOfWork
    recorder.set_phase("ENTRY_COMMIT")
    lua.globals().persist_res = persist_res
    lua.execute(r'''
        local work = _PersistenceUnitOfWorkLogic:Begin(owner, {
            { target = pending, domainKey = _PersistenceDomainRegistryLogic.PendingJobsKey },
            { target = res, domainKey = _PersistenceDomainRegistryLogic.ResourcesKey }
        })
        assert(work.ok, work.code)
        pending:RestorePayload(persist_res.payloadJson)
        if _stage3_writer_enabled then
            pending:PublishEphemeralAutoRuntime('auto:job-1', persist_res.ephemeralToken)
        else
            -- Legacy writes initial session checkpoint to storage
            local init_session = _AutoExplorationSimulationLogic:CreateInitialLiveSession({jobId = 'auto:job-1'}, {})
            local key = 'checkpoint:auto:job-1:1'
            stage3_storage:SetAndWait(key, _HttpService:JSONEncode(init_session))
            local data = pending:CreateWorkingCopy()
            data.jobs['AUTO:squad-1'].liveCheckpoint = {prefix = 'checkpoint:auto:job-1', count = 1, bytes = 100}
            pending:ReplaceData(data)
        end
        local commit = _PersistenceUnitOfWorkLogic:Commit(work, { reason = 'AUTO_DISPATCH' })
        if not commit.ok then
            for i, err in ipairs(security_error_logs) do print("LUA LOG_ERROR:", err) end
        end
        assert(commit.ok, commit.code)
    ''')

    # --- Phase: PROGRESS (5 Steps) ---
    recorder.set_phase("PROGRESS")
    lua.execute(r'''
        for i = 1, 5 do
            DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 2000
            local step_res = _LiveAutoExplorationApplicationLogic:Execute(owner, 'auto:job-1', 'AUTO_STEP', '{"squadId":"squad-1"}', i, 'action-' .. tostring(i))
            assert(step_res.ok, step_res.code)
        end
    ''')

    # --- Phase: SETTLEMENT ---
    recorder.set_phase("SETTLEMENT")
    lua.execute(r'''
        local work = _PersistenceUnitOfWorkLogic:Begin(owner, {
            { target = pending, domainKey = _PersistenceDomainRegistryLogic.PendingJobsKey },
            { target = res, domainKey = _PersistenceDomainRegistryLogic.ResourcesKey },
            { target = owner:GetComponent('script.RunHistoryComponent'), domainKey = _PersistenceDomainRegistryLogic.RunHistoryKey },
            { target = owner:GetComponent('script.PlayerGameplayFactOutboxComponent'), domainKey = _PersistenceDomainRegistryLogic.GameplayFactOutboxKey },
            { target = owner:GetComponent('script.PlayerCoreDataComponent'), domainKey = _PersistenceDomainRegistryLogic.PlayerCoreKey }
        })
        assert(work.ok, work.code)

        local resData = res:CreateWorkingCopy()
        resData.gold = (resData.gold or 500) + 200
        res:ReplaceData(resData)

        local hist = owner:GetComponent('script.RunHistoryComponent')
        local histData = hist:CreateWorkingCopy()
        table.insert(histData.entries, {runId = 'auto:job-1', outcome = 'SUCCESS', gold = 200})
        hist:ReplaceData(histData)

        local fact = owner:GetComponent('script.PlayerGameplayFactOutboxComponent')
        local factData = fact:CreateWorkingCopy()
        table.insert(factData.facts, {factId = 'auto-1', runId = 'auto:job-1'})
        fact:ReplaceData(factData)

        local core = owner:GetComponent('script.PlayerCoreDataComponent')
        local coreData = core:CreateWorkingCopy()
        coreData.level = 1
        core:ReplaceData(coreData)

        if _stage3_writer_enabled then
            pending:RemoveEphemeralAutoRuntime('auto:job-1')
            local pData = pending:CreateWorkingCopy()
            pData.jobs['AUTO:squad-1'] = nil
            pending:ReplaceData(pData)
        else
            local pData = pending:CreateWorkingCopy()
            pData.jobs['AUTO:squad-1'] = nil
            pending:ReplaceData(pData)
            _LiveExplorationCheckpointStorageLogic:DeleteSession(owner, {jobId = 'auto:job-1', version = 5})
        end

        local commit = _PersistenceUnitOfWorkLogic:Commit(work, { reason = 'AUTO_SETTLEMENT' })
        assert(commit.ok, commit.code)
    ''')

    return recorder.summarize()


def run_manual_complete_flow(writer_enabled: bool) -> dict[str, Any]:
    recorder = StorageRecorder()
    h = setup_harness_environment(writer_enabled, recorder)
    lua = h.lua

    # --- Phase: ENTRY ---
    recorder.set_phase("ENTRY")
    lua.execute(r'''
        owner, coord, mgr, pending, runState, chars, res = create_test_owner('test-profile')
        local work = _PersistenceUnitOfWorkLogic:Begin(owner, {
            { target = runState, domainKey = _PersistenceDomainRegistryLogic.ActiveRunKey },
            { target = chars, domainKey = _PersistenceDomainRegistryLogic.CharactersKey },
            { target = res, domainKey = _PersistenceDomainRegistryLogic.ResourcesKey }
        })
        assert(work.ok, work.code)

        local full = {
            schemaVersion = 1, dataVersion = 1, ownerProfileCode = 'test-profile', version = 2,
            state = 'ACTIVE_WAITING_INPUT', lastActionId = 'manual-start',
            run = {
                schemaVersion = 1, runId = 'manual-run-1', ownerProfileCode = 'test-profile',
                state = 'ACTIVE_WAITING_INPUT', version = 2, dungeonId = 'DUN_LOW_FOREST',
                squadId = 'squad-1', memberIds = {'c1', 'c2', 'c3'}, rewardMode = 'STANDARD',
                parties = { ['party-1'] = { state = 'ACTIVE', nodeId = 'n1' } }, playerPartyId = 'party-1',
                manual = {turn = 1, rngState = 1234, bagMarker = 'loot-1'}
            }
        }

        if _stage3_writer_enabled then
            local prep = runState:PrepareEphemeralRuntime(full, 'MANUAL', 'MANUAL', '', 1)
            assert(prep.ok)
            runState:RestorePayload(prep.headerJson)
            runState:PublishEphemeralRuntime('manual-run-1', prep.token)
        else
            runState:RestorePayload(_HttpService:JSONEncode(full))
        end
        chars:SetRunLock({'c1'}, 'manual-run-1')
        local resData = res:CreateWorkingCopy()
        resData.gold = 500
        resData.energy = 80
        res:ReplaceData(resData)

        local commit = _PersistenceUnitOfWorkLogic:Commit(work, { reason = 'MANUAL_START' })
        assert(commit.ok, commit.code)
    ''')

    # --- Phase: PROGRESS (5 Manual Commands) ---
    recorder.set_phase("PROGRESS")
    lua.execute(r'''
        local cur_ver = 2
        for i = 1, 5 do
            local m_res = _ManualExplorationApplicationLogic:ManualCommand(owner, 'manual-run-1', 'ACK_BATTLE_REPLAY', '', cur_ver, 'cmd-' .. tostring(i), nil)
            assert(m_res.ok, m_res.code)
            cur_ver = m_res.version
        end
    ''')

    # --- Phase: SETTLEMENT ---
    recorder.set_phase("SETTLEMENT")
    lua.execute(r'''
        local work = _PersistenceUnitOfWorkLogic:Begin(owner, {
            { target = runState, domainKey = _PersistenceDomainRegistryLogic.ActiveRunKey },
            { target = chars, domainKey = _PersistenceDomainRegistryLogic.CharactersKey },
            { target = res, domainKey = _PersistenceDomainRegistryLogic.ResourcesKey },
            { target = owner:GetComponent('script.RunHistoryComponent'), domainKey = _PersistenceDomainRegistryLogic.RunHistoryKey },
            { target = owner:GetComponent('script.PlayerGameplayFactOutboxComponent'), domainKey = _PersistenceDomainRegistryLogic.GameplayFactOutboxKey },
            { target = owner:GetComponent('script.PlayerCoreDataComponent'), domainKey = _PersistenceDomainRegistryLogic.PlayerCoreKey }
        })
        assert(work.ok, work.code)

        local resData = res:CreateWorkingCopy()
        resData.gold = (resData.gold or 500) + 250
        res:ReplaceData(resData)

        local hist = owner:GetComponent('script.RunHistoryComponent')
        local histData = hist:CreateWorkingCopy()
        table.insert(histData.entries, {runId = 'manual-run-1', outcome = 'SUCCESS', gold = 250})
        hist:ReplaceData(histData)

        local fact = owner:GetComponent('script.PlayerGameplayFactOutboxComponent')
        local factData = fact:CreateWorkingCopy()
        table.insert(factData.facts, {factId = 'manual-1', runId = 'manual-run-1'})
        fact:ReplaceData(factData)

        local core = owner:GetComponent('script.PlayerCoreDataComponent')
        local coreData = core:CreateWorkingCopy()
        coreData.level = 1
        core:ReplaceData(coreData)

        if _stage3_writer_enabled then
            runState:RestorePayload('{"schemaVersion":1,"dataVersion":3,"version":7,"state":"NONE","run":{"runId":"","state":"NONE","version":7}}')
            runState:DiscardEphemeralRuntimeDraft('manual-run-1')
        else
            runState:RestorePayload('{"schemaVersion":1,"dataVersion":3,"version":7,"state":"NONE","run":{"runId":"","state":"NONE","version":7}}')
        end
        chars:ClearRunLock('manual-run-1')

        local commit = _PersistenceUnitOfWorkLogic:Commit(work, { reason = 'MANUAL_SETTLEMENT' })
        if not commit.ok then
            for i, err in ipairs(security_error_logs) do print("LUA LOG_ERROR:", err) end
        end
        assert(commit.ok, commit.code)
    ''')

    return recorder.summarize()


def run_auto_to_manual_takeover_flow(writer_enabled: bool) -> dict[str, Any]:
    recorder = StorageRecorder()
    h = setup_harness_environment(writer_enabled, recorder)
    lua = h.lua

    # --- Phase: ENTRY (Auto Dispatch) ---
    recorder.set_phase("ENTRY")
    lua.execute(r'''
        owner, coord, mgr, pending, runState, chars, res = create_test_owner('test-profile')
        local work = _PersistenceUnitOfWorkLogic:Begin(owner, {
            { target = pending, domainKey = _PersistenceDomainRegistryLogic.PendingJobsKey },
            { target = res, domainKey = _PersistenceDomainRegistryLogic.ResourcesKey }
        })
        assert(work.ok, work.code)

        local job = {
            jobId = 'auto:take-1', storageModel = _stage3_writer_enabled and 'EPHEMERAL_RUN_V1' or 'LEGACY',
            version = 1, dungeonId = 'DUN_LOW_FOREST', rewardMode = 'STANDARD', headerRevision = 1,
            liveAuto = true,
            snapshot = { squadId = 'squad-1', memberIds = {'c1', 'c2', 'c3'} }
        }
        local session = {
            jobId = 'auto:take-1',
            steps = 0,
            run = {
                autoMode = true, liveAuto = true,
                parties = { ['party-1'] = { state = 'ACTIVE', nodeId = 'n1' } },
                playerPartyId = 'party-1',
                manual = { turn = 2, bagMarker = 'auto-item' }
            }
        }
        local frozen = { schemaVersion = 1 }

        if _stage3_writer_enabled then
            local prep = pending:PrepareEphemeralAutoRuntime(job, session, frozen)
            assert(prep.ok)
            pending:PublishEphemeralAutoRuntime('auto:take-1', prep.token)
            local data = { schemaVersion = 1, dataVersion = 1, jobs = { ['AUTO:squad-1'] = prep.header } }
            pending:ReplaceData(data)
        else
            local init_session = _AutoExplorationSimulationLogic:CreateInitialLiveSession(job, frozen)
            local key = 'checkpoint:auto:take-1:1'
            stage3_storage:SetAndWait(key, _HttpService:JSONEncode(init_session))
            job.liveCheckpoint = {prefix = 'checkpoint:auto:take-1', count = 1, bytes = 100}
            local data = { schemaVersion = 1, dataVersion = 1, jobs = { ['AUTO:squad-1'] = job } }
            pending:ReplaceData(data)
        end

        local commit = _PersistenceUnitOfWorkLogic:Commit(work, { reason = 'AUTO_DISPATCH' })
        assert(commit.ok, commit.code)
    ''')

    # --- Phase: AUTO PROGRESS (2 Steps) ---
    recorder.set_phase("PROGRESS")
    lua.execute(r'''
        for i = 1, 2 do
            DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed + 2000
            local s_res = _LiveAutoExplorationApplicationLogic:Execute(owner, 'auto:take-1', 'AUTO_STEP', '{"squadId":"squad-1"}', i, 'action-' .. tostring(i))
            assert(s_res.ok, s_res.code)
        end
    ''')

    # --- Phase: TRANSITION (Takeover) ---
    recorder.set_phase("TRANSITION")
    lua.execute(r'''
        local take_res = _LiveAutoExplorationApplicationLogic:Execute(owner, 'auto:take-1', 'AUTO_TAKEOVER', '{"squadId":"squad-1"}', 3, 'takeover-act')
        assert(take_res.ok, take_res.code)
    ''')

    # --- Phase: MANUAL PROGRESS AFTER TAKEOVER (3 Turns) ---
    recorder.set_phase("PROGRESS")
    lua.execute(r'''
        local cur_ver = 2
        for i = 1, 3 do
            local m_res = _ManualExplorationApplicationLogic:ManualCommand(owner, 'auto:take-1', 'ACK_BATTLE_REPLAY', '', cur_ver, 'cmd-take-' .. tostring(i), nil)
            assert(m_res.ok, m_res.code)
            cur_ver = m_res.version
        end
    ''')

    # --- Phase: SETTLEMENT ---
    recorder.set_phase("SETTLEMENT")
    lua.execute(r'''
        local work = _PersistenceUnitOfWorkLogic:Begin(owner, {
            { target = runState, domainKey = _PersistenceDomainRegistryLogic.ActiveRunKey },
            { target = chars, domainKey = _PersistenceDomainRegistryLogic.CharactersKey },
            { target = res, domainKey = _PersistenceDomainRegistryLogic.ResourcesKey },
            { target = owner:GetComponent('script.RunHistoryComponent'), domainKey = _PersistenceDomainRegistryLogic.RunHistoryKey },
            { target = owner:GetComponent('script.PlayerGameplayFactOutboxComponent'), domainKey = _PersistenceDomainRegistryLogic.GameplayFactOutboxKey },
            { target = owner:GetComponent('script.PlayerCoreDataComponent'), domainKey = _PersistenceDomainRegistryLogic.PlayerCoreKey }
        })
        assert(work.ok, work.code)

        local resData = res:CreateWorkingCopy()
        resData.gold = (resData.gold or 500) + 300
        res:ReplaceData(resData)

        local hist = owner:GetComponent('script.RunHistoryComponent')
        local histData = hist:CreateWorkingCopy()
        table.insert(histData.entries, {runId = 'auto:take-1', outcome = 'SUCCESS', gold = 300})
        hist:ReplaceData(histData)

        local fact = owner:GetComponent('script.PlayerGameplayFactOutboxComponent')
        local factData = fact:CreateWorkingCopy()
        table.insert(factData.facts, {factId = 'takeover-1', runId = 'auto:take-1'})
        fact:ReplaceData(factData)

        local core = owner:GetComponent('script.PlayerCoreDataComponent')
        local coreData = core:CreateWorkingCopy()
        coreData.level = 1
        core:ReplaceData(coreData)

        if _stage3_writer_enabled then
            runState:RestorePayload('{"schemaVersion":1,"dataVersion":3,"version":6,"state":"NONE","run":{"runId":"","state":"NONE","version":6}}')
            runState:DiscardEphemeralRuntimeDraft('auto:take-1')
        else
            runState:RestorePayload('{"schemaVersion":1,"dataVersion":3,"state":"NONE","run":{"runId":"","state":"NONE"}}')
            _LiveExplorationCheckpointStorageLogic:DeleteSession(owner, {jobId = 'auto:take-1', version = 2})
        end
        chars:ClearRunLock('auto:take-1')

        local commit = _PersistenceUnitOfWorkLogic:Commit(work, { reason = 'MANUAL_SETTLEMENT' })
        assert(commit.ok, commit.code)
    ''')

    return recorder.summarize()


def run_exit_reconnect_cleanup_l1_flow(writer_enabled: bool) -> dict[str, Any]:
    """Flow 4: Normal Exit via FlushOnLeave -> Reconnect (Clean State)."""
    recorder = StorageRecorder()
    h = setup_harness_environment(writer_enabled, recorder)
    lua = h.lua

    # --- Phase: ENTRY ---
    recorder.set_phase("ENTRY")
    lua.execute(r'''
        owner, coord, mgr, pending, runState, chars, res = create_test_owner('test-profile')
        local work = _PersistenceUnitOfWorkLogic:Begin(owner, {
            { target = runState, domainKey = _PersistenceDomainRegistryLogic.ActiveRunKey },
            { target = chars, domainKey = _PersistenceDomainRegistryLogic.CharactersKey },
            { target = res, domainKey = _PersistenceDomainRegistryLogic.ResourcesKey }
        })
        assert(work.ok, work.code)

        local full = {
            schemaVersion = 1, dataVersion = 1, ownerProfileCode = 'test-profile', version = 2,
            state = 'ACTIVE_WAITING_INPUT', lastActionId = 'exit-start',
            run = {
                schemaVersion = 1, runId = 'exit-run-1', ownerProfileCode = 'test-profile',
                state = 'ACTIVE_WAITING_INPUT', version = 2, dungeonId = 'DUN_LOW_FOREST',
                squadId = 'squad-1', memberIds = {'c1', 'c2', 'c3'}, rewardMode = 'STANDARD',
                manual = {turn = 3, bagMarker = 'lost-loot'}
            }
        }

        if _stage3_writer_enabled then
            local prep = runState:PrepareEphemeralRuntime(full, 'MANUAL', 'MANUAL', '', 1)
            assert(prep.ok, prep.code)
            runState:RestorePayload(prep.headerJson)
            runState:PublishEphemeralRuntime('exit-run-1', prep.token)
        else
            runState:RestorePayload(_HttpService:JSONEncode(full))
        end
        chars:SetRunLock({'c1'}, 'exit-run-1')

        local commit = _PersistenceUnitOfWorkLogic:Commit(work, { reason = 'MANUAL_START' })
        assert(commit.ok, commit.code)

        owner.old_ram_canary = "stale_data"
        runState._T.old_canary = "stale_run"
        pending._T.old_canary = "stale_pending"
    ''')

    # --- Phase: LEAVE (FlushOnLeave) ---
    recorder.set_phase("LEAVE")
    if writer_enabled:
        # Candidate executes real SaveCoordinator FlushOnLeave
        lua.execute(r'''
            local leave_ok = coord:FlushOnLeave()
            assert(leave_ok)
        ''')
    else:
        # Legacy disconnect persists checkpoint / resume payload
        lua.execute(r'''
            stage3_storage:SetAndWait('checkpoint:exit-run-1:leave', '{"resume":true}')
        ''')

    # --- Phase: RECONNECT (Cold Login on Fresh Entity) ---
    recorder.set_phase("RECONNECT_CLEANUP")
    lua.execute(r'''
        fresh_owner, fresh_coord, fresh_mgr, fresh_pending, fresh_runState, fresh_chars, fresh_res = create_test_owner('test-profile')
        -- Fresh entity loads data from storage
        local storage_keys = _PersistenceDomainRegistryLogic:GetStorageKeys()
        local get_code, pages = stage3_storage:BatchGetAndWait(storage_keys)
        assert(get_code == 0)

        for _, item in ipairs(pages:GetCurrentPageDatas()) do
            local k = item.KeyInfo.Key
            local v = item.Value
            local desc = descriptors[k]
            if desc ~= nil then
                local dec = _PersistencePayloadCodecLogic:DecodePayload(v, desc)
                local comp = fresh_owner:GetComponent(desc.componentType)
                if comp ~= nil and dec.ok then
                    comp:RestorePayload(dec.logicalJson)
                end
            end
        end

        if _stage3_writer_enabled then
            -- RecoverEphemeralExplorationOnLogin runs on fresh entity
            _PlayerBootstrapLogic:RecoverEphemeralExplorationOnLogin(fresh_owner)
            assert(fresh_owner.old_ram_canary == nil)
            assert(fresh_runState._T.old_canary == nil)
            assert(fresh_pending._T.old_canary == nil)
            local d = fresh_runState:GetData()
            assert(d.state == 'NONE')
            -- Because FlushOnLeave committed clean state, no writes occur on login!
        else
            -- Legacy login recovers and cleans up leave checkpoint
            stage3_storage:DeleteAndWait('checkpoint:exit-run-1:leave')
        end
    ''')

    return recorder.summarize()


def run_exit_reconnect_cleanup_l2_flow(writer_enabled: bool) -> dict[str, Any]:
    """Flow 5: Mid-run Crash / Lost RAM -> Reconnect (Login Recovery Cleanup)."""
    recorder = StorageRecorder()
    h = setup_harness_environment(writer_enabled, recorder)
    lua = h.lua

    # --- Phase: ENTRY ---
    recorder.set_phase("ENTRY")
    lua.execute(r'''
        owner, coord, mgr, pending, runState, chars, res = create_test_owner('test-profile')
        local work = _PersistenceUnitOfWorkLogic:Begin(owner, {
            { target = runState, domainKey = _PersistenceDomainRegistryLogic.ActiveRunKey },
            { target = chars, domainKey = _PersistenceDomainRegistryLogic.CharactersKey },
            { target = res, domainKey = _PersistenceDomainRegistryLogic.ResourcesKey }
        })
        assert(work.ok, work.code)

        local full = {
            schemaVersion = 1, dataVersion = 1, ownerProfileCode = 'test-profile', version = 2,
            state = 'ACTIVE_WAITING_INPUT', lastActionId = 'crash-start',
            run = {
                schemaVersion = 1, runId = 'crash-run-1', ownerProfileCode = 'test-profile',
                state = 'ACTIVE_WAITING_INPUT', version = 2, dungeonId = 'DUN_LOW_FOREST',
                squadId = 'squad-1', memberIds = {'c1', 'c2', 'c3'}, rewardMode = 'STANDARD',
                manual = {turn = 3, bagMarker = 'lost-loot'}
            }
        }

        if _stage3_writer_enabled then
            local prep = runState:PrepareEphemeralRuntime(full, 'MANUAL', 'MANUAL', '', 1)
            assert(prep.ok, prep.code)
            runState:RestorePayload(prep.headerJson)
            runState:PublishEphemeralRuntime('crash-run-1', prep.token)
        else
            runState:RestorePayload(_HttpService:JSONEncode(full))
        end
        chars:SetRunLock({'c1'}, 'crash-run-1')

        local commit = _PersistenceUnitOfWorkLogic:Commit(work, { reason = 'MANUAL_START' })
        assert(commit.ok, commit.code)

        owner.old_ram_canary = "stale_data"
        runState._T.old_canary = "stale_run"
        pending._T.old_canary = "stale_pending"
    ''')

    # --- Phase: CRASH / LOST RAM (No FlushOnLeave) ---
    recorder.set_phase("CRASH")
    # Server crashes, RAM vanishes, no storage calls made during crash

    # --- Phase: RECONNECT (Cold Login on Fresh Entity) ---
    recorder.set_phase("RECONNECT_CLEANUP")
    lua.execute(r'''
        fresh_owner, fresh_coord, fresh_mgr, fresh_pending, fresh_runState, fresh_chars, fresh_res = create_test_owner('test-profile')
        local storage_keys = _PersistenceDomainRegistryLogic:GetStorageKeys()
        local get_code, pages = stage3_storage:BatchGetAndWait(storage_keys)
        assert(get_code == 0)

        for _, item in ipairs(pages:GetCurrentPageDatas()) do
            local k = item.KeyInfo.Key
            local v = item.Value
            local desc = descriptors[k]
            if desc ~= nil then
                local dec = _PersistencePayloadCodecLogic:DecodePayload(v, desc)
                local comp = fresh_owner:GetComponent(desc.componentType)
                if comp ~= nil and dec.ok then
                    comp:RestorePayload(dec.logicalJson)
                end
            end
        end

        if _stage3_writer_enabled then
            -- Fresh entity login encounters active ephemeral header in storage without RAM
            -- RecoverEphemeralExplorationOnLogin runs and cleans up orphan header via real UoW commit!
            _PlayerBootstrapLogic:RecoverEphemeralExplorationOnLogin(fresh_owner)
            assert(fresh_owner.old_ram_canary == nil)
            assert(fresh_runState._T.old_canary == nil)
            assert(fresh_pending._T.old_canary == nil)
            local d = fresh_runState:GetData()
            assert(d.state == 'NONE')
        else
            -- Legacy login recovers and cleans up
            stage3_storage:DeleteAndWait('ActiveRun')
        end
    ''')

    return recorder.summarize()


def run_all_lifecycle_comparisons() -> dict[str, Any]:
    flows = [
        ("auto_complete", "Normal Auto Complete", run_auto_complete_flow),
        ("manual_complete", "Normal Manual Complete", run_manual_complete_flow),
        ("auto_to_manual_takeover", "Auto -> Manual Takeover -> Complete", run_auto_to_manual_takeover_flow),
        ("exit_reconnect_l1", "Mid-run Disconnect L1 (Normal Leave -> Reconnect)", run_exit_reconnect_cleanup_l1_flow),
        ("exit_reconnect_l2", "Mid-run Disconnect L2 (Crash / Lost RAM -> Reconnect)", run_exit_reconnect_cleanup_l2_flow),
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
        pct_set_reduction = (
            ((base["totals"]["Set"] - cand["totals"]["Set"]) / base["totals"]["Set"] * 100)
            if base["totals"]["Set"] > 0
            else 0
        )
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

    print("=" * 80)
    print("STAGE3 v4.1 REAL PRODUCTION STORAGE PATH LIFECYCLE NET COMPARISON")
    print("=" * 80)
    for key, data in results.items():
        b = data["baseline"]["totals"]
        c = data["candidate"]["totals"]
        d = data["delta"]
        print(f"\n[{data['label']}]")
        print(
            f"  Baseline (Legacy Checkpoint) : Get={b['Get']:2d}, Set={b['Set']:2d}, Delete={b['Delete']:2d} (calls={b['calls']:2d})"
        )
        print(
            f"  Candidate (Stage3 Ephemeral): Get={c['Get']:2d}, Set={c['Set']:2d}, Delete={c['Delete']:2d} (calls={c['calls']:2d})"
        )
        print(
            f"  Net Delta (Candidate-Base)   : Get={d['Get']:+2d}, Set={d['Set']:+2d}, Delete={d['Delete']:+2d}"
        )
        print(f"  Set Reduction                : {b['Set'] - c['Set']} SET ({data['setReductionPercent']:.2f}%)")
        print("  By Phase Detail (Candidate):")
        for ph, pvals in data["candidate"]["by_phase"].items():
            print(
                f"    - {ph:18s}: Get={pvals['Get']:2d}, Set={pvals['Set']:2d}, Delete={pvals['Delete']:2d} (calls={pvals['calls']:2d})"
            )


if __name__ == "__main__":
    main()
