"""Measure authored live storage against distinct authored combat outputs.

Combat unit/catalog delivery and the exploration scheduler are explicit host ports.
Combat actions/ticks/results, live orchestration, codec and checkpoint I/O bodies are
authored. No existing test methods, Maker, network or production database are run.
"""
from __future__ import annotations

import importlib
import argparse
import csv
import datetime
import hashlib
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/msw"))
sys.path.insert(0, str(ROOT / "tools/msw/tests/exploration"))
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))

from gameplay_domain_review_combat_range_regression import GameplayDomainReviewCombatLivenessRegression
from checkpoint_decode_failure_regression import connect_actual_codec


class _RemovedLegacyFixture:
    """Lazy handle for a regression module deleted with the legacy exploration writer (c29c9abe).

    Codec/cost helpers in this probe stay importable; only the legacy writer measurements that
    need the old harness fail, with an explicit reason instead of an import-time crash."""

    def __init__(self, module_name):
        self._module_name = module_name

    def __getattr__(self, name):
        try:
            module = importlib.import_module(self._module_name)
        except ModuleNotFoundError as exc:
            raise RuntimeError("LEGACY_EXPLORATION_WRITER_REMOVED: " + self._module_name
                               + " was deleted with the legacy writer; measure EPHEMERAL_RUN_V1 via"
                               + " tools/msw/probes/credit_inline_selection_probe.py") from exc
        return getattr(module, name)

live_fixture = _RemovedLegacyFixture("live_auto_checkpoint_regression")
frozen_fixture = _RemovedLegacyFixture("frozen_session_schema_regression")


def canonical(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def prepare_current_cycle(*, corpus=None, directive: str = 'FAST'):
    """Dispatch on the current bootstrap's same owner/VM using real product methods.

    Only native DataService delivery and in-memory storage facilities are ports.
    Historical replay/session input and removed writer flags are not accepted here.
    """
    import credit_connected_bootstrap_probe as bootstrap
    from stage3_integration_completion_probe import _install_stage3_storage_observers

    if directive not in ('SAFE', 'FAST', 'TREASURE', 'BOSS'):
        raise ValueError('unknown exploration directive')
    if corpus is None:
        case = bootstrap.bootstrap_case()
        http = case.lua.globals()._HttpService
        native_encode = http.JSONEncode
        # Independent Lua VMs randomize table iteration. Stable native-port JSON
        # keeps compressed bytes comparable without changing any gameplay method.
        http.JSONEncode = lambda service, value: json.dumps(
            json.loads(str(native_encode(service, value))), ensure_ascii=False,
            separators=(',', ':'), sort_keys=True, allow_nan=False)
        corpus = bootstrap.run_dispatch_handoff_scenario(case=case)
    case = corpus['_case']
    g = case.lua.globals()
    actual = bootstrap._collect_current_logical(case)
    if actual != corpus['_logical'] or g.coordinator.IsDirty(g.coordinator):
        raise AssertionError('current dispatch requires the unchanged normal-flush handoff')
    tables = {}
    for path in (ROOT / 'RootDesk/MyDesk/Data/Catalogs').glob('*.csv'):
        with path.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        tables[path.stem] = case.lua.table_from({
            'GetRowCount': lambda _, data=rows: len(data),
            'GetCell': lambda _, index, key, data=rows: data[int(index) - 1].get(key, ''),
        })
    g._DataService = case.lua.table_from({'GetTable': lambda _, name: tables.get(name)})
    for name in (
        'FacilityJobApplicationLogic', 'PendingJobSupportLogic', 'PendingJobComponent',
        'AutoExplorationSimulationLogic', 'LiveAutoExplorationApplicationLogic',
        'CharacterDataSupportLogic', 'SharedEndgameStorageLogic', 'SharedEndgameStorageSupportLogic',
        'SnapshotMatchCatalogLogic', 'AsyncSnapshotLogic', 'EndgameSnapshotStorageLogic',
        'AutoSnapshotRetentionLogic', 'LeagueRivalRosterLogic', 'DungeonRivalMatchingLogic',
        'RivalSquadGenerationLogic', 'SnapshotMatchingPolicyLogic',
        'ExplorationFrozenLayoutSupportLogic', 'PlayerRunStateClientProjectionSupportLogic',
        'ManualExplorationProjectionPolicyLogic', 'ExplorationResultCodecLogic',
        # e26a75a43: StartAutoExploration publishes the committed RAM runtime through this owner.
        'AutoRuntimeRecoveryLogic',
    ):
        g['_' + name] = case.h.load_class(name)
    _install_stage3_storage_observers(case)
    # Native SortDirection members in current NativeScripts: Ascending=0, Descending=1.
    g.SortDirection = case.lua.table_from({'Ascending': 0, 'Descending': 1})
    squad_id = json.loads(actual['Squads'])['activeSquadId']
    g.pending = g.owner.GetComponent(g.owner, 'script.PendingJobComponent')
    g.resources = g.owner.GetComponent(g.owner, 'script.PlayerResourceComponent')
    g.authoredDispatchSquadId = squad_id
    g.bootPhase = 'CURRENT_DISPATCH'
    entry_start = len(bootstrap.plain(case, g.bootIo))
    app = g._FacilityJobApplicationLogic
    result = app.StartAutoExploration(app, g.owner, squad_id, 'DUN_LOW_FOREST',
                                     directive, 'diagnostic-start', '')
    if not result.ok:
        raise AssertionError('current authored dispatch failed: ' + str(result.code))
    header = json.loads(str(g.pending.PayloadJson))['jobs']['AUTO:' + squad_id]
    if header.get('storageModel') != 'EPHEMERAL_RUN_V1' or 'liveCheckpoint' in header:
        raise AssertionError('current dispatch did not publish an ephemeral thin header')
    runtime = g._PendingJobSupportLogic.SupportGetEphemeralAutoRuntime(
        g._PendingJobSupportLogic, g.pending, header['jobId'])
    if runtime is None:
        raise AssertionError('current dispatch lost its owner RAM runtime')
    case.current_dispatch = {
        'jobId': header['jobId'], 'squadId': squad_id, 'storageModel': header['storageModel'],
        'headerKeys': sorted(header), '_case': case,
        '_preDispatchAccount': corpus['_preDispatchAccount'],
        '_entryUserStorageIo': bootstrap.plain(case, g.bootIo)[entry_start:],
        '_pending': str(g.pending.PayloadJson), '_resources': str(g.resources.PayloadJson),
        '_runtimeSession': str(g._HttpService.JSONEncode(g._HttpService, runtime.session)),
        '_dispatchRecords': dict(bootstrap._profile_store(bootstrap.plain(case, g.bootStores))),
        '_profileCode': str(g.owner.PlayerComponent.ProfileCode),
        'preDispatchAccountApplied': True,
    }
    case.current_io_start = entry_start
    return case


def call_current_cycle(case, command: str = 'AUTO_LOAD', *, action_id: str = 'diagnostic-load'):
    """Call the actual current application; retain its result and exception unchanged."""
    g = case.lua.globals()
    dispatch = case.current_dispatch
    header = json.loads(str(g.pending.PayloadJson))['jobs']['AUTO:' + dispatch['squadId']]
    app = g._LiveAutoExplorationApplicationLogic
    return app.Execute(app, g.owner, dispatch['jobId'], command,
                       canonical({'squadId': dispatch['squadId']}), header['version'], action_id)


def value_credits(raw: str) -> int:
    return max(1, math.ceil(len(raw.encode("utf-8")) / 4000))


def produce_replays(hit_points: int, count: int) -> list[dict]:
    """Run actual combat loops, never pad or repeat an already-produced cue array."""
    case = GameplayDomainReviewCombatLivenessRegression()
    case.setUp()
    h, lua = case.h, case.lua
    h.load_class("MasterDataValueLogic", {"CopyJsonSafe", "CopyValue"})
    h.load_class("HeadlessCombatEngagementLogic")
    h.load_class("CombatElementKeyLogic")
    h.load_class("MonsterSkillV2CombatLogic")
    h.classes.pop("HeadlessCombatLogic")
    h.load_class("HeadlessCombatLogic", {
        "RunBattleTickLoop", "IsBattleActionStepDue", "FindNextRelevantBattleTick",
        "EmitBattleSpawnCues", "AssembleBattleResult",
    })
    h.classes.pop("HeadlessCombatUnitTargetLogic")
    h.load_class("HeadlessCombatUnitTargetLogic", {
        "GetUnitById", "PickByRule", "CountAlive", "HasAllyBelow", "SelectTarget"})
    runtime = lua.globals()._CombatRuntimeCatalogLogic
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv").open(
            encoding="utf-8-sig", newline="") as source:
        strings = {row["ruleId"]: row["stringValue"] for row in csv.DictReader(source)}
    runtime.GetString = lambda _, key: strings[key]
    lua.execute("""
        local battle=_HeadlessCombatLogic
        battle.StepMs=_CombatRuntimeCatalogLogic:GetInteger('STEP_MS')
        battle.NormalMaxTicks=_CombatRuntimeCatalogLogic:GetInteger('NORMAL_MAX_TICKS')
        battle.BossMaxTicks=_CombatRuntimeCatalogLogic:GetInteger('BOSS_MAX_TICKS')
        battle.MaxCues=_CombatRuntimeCatalogLogic:GetInteger('MAX_CUES')
        battle.MaxProjectiles=_CombatRuntimeCatalogLogic:GetInteger('MAX_PROJECTILES')
        battle.SimRuleVersion='placement-hex-56-monster-skills-v10'
        function produceCreditBattle(hp,seed)
            setupDuel('PARTY',hp)
            first.characterId='C001';first.displayName='Host warrior'
            second.monsterId='HOST_MONSTER'
            first.attack=101+(seed%17);second.attack=70+(seed%11)
            first.nextDecisionTick=1;second.nextDecisionTick=1
            rng.state=seed
            local encounter={kind='NORMAL',monsters={{monsterId='HOST_MONSTER'}}}
            _HeadlessCombatLogic:EmitBattleSpawnCues(units,cues)
            local outcome=_HeadlessCombatLogic:RunBattleTickLoop({units=units,cues=cues,
                projectiles=projectiles,rng=rng,coverage=coverage,encounter=encounter})
            return _HeadlessCombatLogic:AssembleBattleResult(units,cues,projectiles,coverage,rng,
                encounter,seed,outcome.winner,outcome.endTick,10000,outcome.maxTicks)
        end
    """)
    result = []
    for index in range(count):
        battle = lua.globals().produceCreditBattle(hit_points, 1701 + index)
        # Use the same authored JSON-safe boundary as the existing checkpoint writer.
        # This removes unsupported empty tables in BOTH comparison inputs, never cues.
        safe = lua.globals()._MasterDataValueLogic.CopyJsonSafe(lua.globals()._MasterDataValueLogic, battle)
        raw = lua.globals()._HttpService.JSONEncode(lua.globals()._HttpService, safe)
        value = json.loads(raw)
        if not value["budgetOk"]:
            raise AssertionError("Authored combat cue budget refused the workload")
        result.append(value)
    return result


def produce_frozen_session() -> dict:
    """Use the real layout/session producer with its documented five-node catalog port."""
    frozen_fixture.FrozenSessionSchemaRegression.setUpClass()
    case = frozen_fixture.FrozenSessionSchemaRegression()
    case.setUp()
    case.lua.execute('''
        -- The schema-only fixture omits catalog edge identities that the public
        -- graph projector requires. Supply the catalog's display metadata before
        -- the real frozen-session producer, not by changing its saved output.
        local graph=frozen.dungeonLayout.graph
        graph.presentationEdges={}
        for index,edge in ipairs(graph.edgeOrder) do
            edge.edgeId='fixture-edge-'..index
            table.insert(graph.presentationEdges,{edgeId=edge.edgeId,
                fromNodeId=edge.fromNodeId,toNodeId=edge.toNodeId,
                presentationOrder=index,presentationKey=edge.edgeId})
        end
        for index,node in ipairs(graph.presentationNodes) do
            node.presentationOrder=index;node.presentationKey=node.nodeId
        end
        local initialized=_LiveAutoExplorationApplicationLogic:Initialize(owner,job,frozen)
        assert(initialized.ok and #savedCheckpoints==1)
        creditFrozenJson=_HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(savedCheckpoints[1]))
    ''')
    return json.loads(case.lua.globals().creditFrozenJson)


def prepare_cycle(replays: list[dict], *, baseline: bool = False, initial_session: dict | None = None,
                  inline: bool = False, buffered: bool = False, fixed: bool = False):
    """Use authored storage/coordinator/UoW with explicitly ported domain collection.

    The fixture provides a known session and public projection. Its one-battle
    simulator is replaced with independently generated authored combat results.
    Non-combat scheduler effects remain a port, never a native gameplay claim.
    """
    raise RuntimeError('LEGACY_EXPLORATION_WRITER_REMOVED: synthetic replay/session writer cycles '
                       'are unsupported; use prepare_current_cycle for actual current dispatch/load')
    if baseline and inline:
        raise ValueError('Compare inline with the current segmented writer, not the pre-v3 cumulative fixture')
    live_fixture.LiveAutoCheckpointRegression.setUpClass()
    case = live_fixture.LiveAutoCheckpointRegression()
    case.setUp()
    h, lua = case.h, case.lua
    connect_actual_codec(h)
    h.classes.pop("MasterDataValueLogic", None)
    h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe", "IsInteger", "ContainsEveryKey"})
    h.load_class("LiveOpsJournalStorageLogic")
    h.load_class("OperatorOperationReceiptLogic", {"Normalize", "ValidKey"})
    h.load_class("PlayerSaveCoordinatorComponent")
    h.load_class("PendingJobSupportLogic")
    h.load_class("PlayerDBManagerComponent", {"SaveDomainsAtomicAndWait", "MarkDomainsDirty", "BlockUnsafeSaves"})
    h.load_class("PersistenceBootstrapWriteBatchLogic", {"ReportAutosaveWriteBudget", "EvaluateAutosaveWriteBudget"})
    if initial_session:
        prior_query = lua.globals()._ExplorationRunQueryLogic
        h.load_class('DimensionalInvasionDomainLogic', {'IsEroded'})
        query = h.load_class('ExplorationRunQueryLogic', {'GetNodeForRun'})
        query.BuildAvailableMoves = prior_query.BuildAvailableMoves
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(
            encoding="utf-8-sig", newline="") as source:
        descriptors = {row['domainKey']: row for row in csv.DictReader(source)}
    for descriptor in descriptors.values():
        for key in ("schemaVersion", "warnBytes", "maxBytes"):
            descriptor[key] = int(descriptor[key])
    lua.globals().cycleDescriptors = lua.table_from(descriptors, recursive=True)
    lua.globals().cycleReplays = lua.table_from(replays, recursive=True)
    lua.globals().cycleInitialSession = lua.table_from(initial_session, recursive=True) if initial_session else None
    if baseline:
        old = json.loads((ROOT / 'tools/msw/fixtures/credit_replay_cumulative_baseline.json').read_text(encoding='utf-8'))
        assert hashlib.sha256(old['saveSessionBody'].encode()).hexdigest() == old['bodySha256']
        lua.globals()._LiveAutoExplorationApplicationLogic.SaveSession = lua.eval(
            'function(self,owner,session)\n' + old['saveSessionBody'] + '\nend')
        lua.globals()._LiveAutoExplorationApplicationLogic.SaveSessionForJob = lua.eval(
            'function(self,owner,session,data,job) return self:SaveSession(owner,session) end')
    # Existing per-action durability regressions explicitly retain their old writer contract.
    # Buffered integration tests and production cost probes opt into the new contract here.
    lua.globals().cycleBufferExploration = buffered
    lua.globals().cycleFixedSession = fixed
    lua.execute(CYCLE_PORTS)
    # Include the actual aggregate validators/overflow escape in BOTH measured modes.
    # Other domain payload collection and native I/O remain the explicitly documented ports.
    h.load_class('PendingJobComponent', {'ValidatePayload', 'ValidateInlineCheckpoint',
                                       'PrepareInlineCheckpointsForPersistence', 'PrepareInlineOverflow', 'PrepareSettledInline',
                                       'ConfirmBufferedCheckpoints', 'DiscardInlinePreparation',
                                       'ProjectAutoJobForClient'})
    lua.execute('''
        pending.Entity=owner
        pending.ValidatePayload=_PendingJobComponent.ValidatePayload
        pending.ValidateInlineCheckpoint=_PendingJobComponent.ValidateInlineCheckpoint
        pending.PrepareInlineCheckpointsForPersistence=_PendingJobComponent.PrepareInlineCheckpointsForPersistence
        pending.PrepareInlineOverflow=_PendingJobComponent.PrepareInlineOverflow
        pending.PrepareSettledInline=_PendingJobComponent.PrepareSettledInline
        pending.CompactSettledCheckpointsEnabled=true
        pending.ConfirmBufferedCheckpoints=_PendingJobComponent.ConfirmBufferedCheckpoints
        pending.DiscardInlinePreparation=_PendingJobComponent.DiscardInlinePreparation
        pending.ProjectAutoJobForClient=_PendingJobComponent.ProjectAutoJobForClient
        local collect=_PersistenceDomainRegistryLogic.CollectPayloadsResult
        _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(self,entity,keys)
            for _,key in ipairs(keys) do
                if key=='PendingJobs' and not pending:ValidatePayload() then
                    return {ok=false,code='PERSIST_PAYLOAD_INVALID'}
                end
            end
            return collect(self,entity,keys)
        end
    ''')
    # The dispatch/main construction remains identical; migration starts at the first real command.
    lua.globals()._LiveExplorationCheckpointStorageLogic.InlineSessionWritesEnabled = inline
    return case


CYCLE_PORTS = r'''
    cycleRecords,cycleIo,cycleArchiveValues={}, {}, {}
    cyclePhase='INITIAL_SESSION';cycleBattleIndex=0;cycleActionCount=0
    _UtilLogic.ElapsedSeconds=0
    local serial=0
    _UtilLogic.NewGuid=function()
        serial=serial+1
        return string.format('00000000-0000-0000-0000-%012d',serial)
    end
    local function record(method,values,keys)
        local event={phase=cyclePhase,method=method,values={}}
        -- Keep only final argument byte counts; retained measurement copies must not
        -- inflate the apparent heap/cost advantage of immutable replay reuse.
        if values then for key,raw in pairs(values) do event.values[key]=#raw end end
        if keys then event.keys=copy(keys) end
        table.insert(cycleIo,event)
    end
    local storage={}
    function storage:BatchSetAndWait(values)
        record('BatchSetAndWait',values)
        local keys={}
        for key,raw in pairs(values) do
            assert(#key<=100 and #raw<=300000)
            cycleRecords[key]=raw;table.insert(keys,key)
        end
        return 0,keys
    end
    function storage:TransactSetAndWait(values)
        record('TransactSetAndWait',values)
        local keys={}
        for key,raw in pairs(values) do
            assert(#key<=100 and #raw<=300000)
            cycleRecords[key]=raw;table.insert(keys,key)
        end
        assert(#keys<=20)
        return 0,keys
    end
    DataStorageKeyInfo=function(key,version,tag)return {Key=key,Tag=tag}end
    function storage:TransactSetByInfoAndWait(tagged)
        local values={}
        for info,raw in pairs(tagged)do values[info.Key]=raw end
        local code,keys=self:TransactSetAndWait(values)
        cycleIo[#cycleIo].method='TransactSetByInfoAndWait'
        local infos={};for _,key in ipairs(keys)do table.insert(infos,{Key=key})end
        return code,infos
    end
    function storage:BatchGetAndWait(keys)
        local values,rows={},{}
        for _,key in ipairs(keys) do
            values[key]=cycleRecords[key] or ''
            if cycleRecords[key] then table.insert(rows,{KeyInfo={Key=key},Value=cycleRecords[key]}) end
        end
        record('BatchGetAndWait',values,keys)
        assert(#keys<=25,'this workload unexpectedly requires native pagination')
        return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
    end
    function storage:BatchDeleteAndWait(keys)
        record('BatchDeleteAndWait',nil,keys)
        for _,key in ipairs(keys) do cycleRecords[key]=nil end
        return 0,keys
    end
    _DataStorageService={GetUserDataStorage=function(_,profile)
        assert(profile==owner.PlayerComponent.ProfileCode);return storage end}
    cycleStorage=storage
    characters.PayloadJson=_HttpService:JSONEncode({schemaVersion=2,lock=''})
    characters.SetRunLock=function(self,ids,runId)
        self.PayloadJson=_HttpService:JSONEncode({schemaVersion=2,lock=runId,ids=ids});return true
    end
    _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'PendingJobs','ActiveRun','Characters'} end
    _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)return cycleDescriptors[key] end
    -- Domain validators not required by the input fixture remain explicit ports.
    -- Encoding, final key collection, native method selection and complete ACK are real.
    _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
        local values={}
        for _,key in ipairs(keys) do
            local descriptor=cycleDescriptors[key]
            local component=entity:GetComponent(descriptor.componentType)
            assert(component and component.PayloadJson)
            local encoded=_PersistencePayloadCodecLogic:EncodePayload(component.PayloadJson,descriptor)
            if not encoded.ok then return encoded end
            values[key]=encoded.storedJson
        end
        return {ok=true,values=values}
    end
    setmetatable(coordinator,{__index=_PlayerSaveCoordinatorComponent})
    coordinator.Entity=owner;coordinator._T={accountLayout={bundles={},confirmed={}}};coordinator:Initialize()
    coordinator.BufferExplorationEnabled=cycleBufferExploration==true
    _LiveExplorationCheckpointStorageLogic.FixedSessionWritesEnabled=cycleFixedSession==true
    setmetatable(manager,{__index=_PlayerDBManagerComponent})
    manager.RequestReady=true;manager._T={};manager.Entity=owner
    manager.MarkDomainsDirty=_PlayerDBManagerComponent.MarkDomainsDirty
    manager.SaveDomainsAtomicAndWait=_PlayerDBManagerComponent.SaveDomainsAtomicAndWait
    manager.HandleTerminalLoadFailure=function(_,reason)cycleBlocked=reason end
    _DiagnosticLogLogic:ConfigureStorageMetrics(true)
    local app=_LiveAutoExplorationApplicationLogic
    if cycleInitialSession then
        session=copy(cycleInitialSession)
        session.jobId=job.jobId;session.run.runId=job.jobId
        -- This excluded setup fixture has its own identity. The connected runner replaces
        -- these records with the exact dispatch records before any measured command.
        session.fixedRunCheckpoint=nil;session.fixedRunOmissions=nil;session._fixedRunSnapshot=nil
        job.snapshot.memberIds={}
        for _,member in ipairs(session.run.parties[session.run.playerPartyId].snapshots) do
            table.insert(job.snapshot.memberIds,member.characterId)
        end
    end
    -- Mirror Initialize's identity binding for BOTH comparison modes. The small
    -- response fixture bypasses Initialize, but a real initialized live run never does.
    session.run.runId=job.jobId
    local realEncode=_ExplorationCheckpointStorageLogic.EncodeValue
    _ExplorationCheckpointStorageLogic.EncodeValue=function(self,value)
        local result=realEncode(self,value)
        if value.replays and result.ok then
            table.insert(cycleArchiveValues,{firstReplayIndex=value.firstReplayIndex or 1,
                replayCount=#value.replays,storedBytes=#result.storedJson})
        end
        return result
    end
    _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function(_,run,summary)
        cycleActionCount=cycleActionCount+1
        run.turn=run.turn+1
        if cyclePhase=='BATTLE' then
            cycleBattleIndex=#(run.autoBattleReplays or {})+1
            assert(cycleReplays[cycleBattleIndex])
            run.autoBattleReplays=run.autoBattleReplays or {}
            table.insert(run.autoBattleReplays,{turn=run.turn,partyId='P01',
                replay=copy(cycleReplays[cycleBattleIndex])})
            -- The real combat producer also retains this same result on the party.
            -- Omitting it underprices every subsequent main checkpoint (producer line 220).
            run.parties[run.playerPartyId].lastCombatReplay=run.autoBattleReplays[#run.autoBattleReplays].replay
            summary.combatCount=summary.combatCount+1
        else summary.playerMoveCount=summary.playerMoveCount+1 end
        return {ok=true,shouldContinue=true,progressChanged=true}
    end
    job.liveCheckpoint=app:SaveSession(owner,session).reference
    assert(job.liveCheckpoint)
    pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job}})
    cyclePhase='INITIAL_PENDING_COMMIT'
    assert(coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_DISPATCH'))
    function cycleCall(command,argument,action)
        DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
        _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+2
        local current=pending:CreateWorkingCopy().jobs['AUTO:S01']
        local result=executeAuto(command,argument or '',current.version,action)
        assert(result.ok,tostring(result.code)..' reference='.._HttpService:JSONEncode(current.liveCheckpoint))
        return result.payloadJson
    end
    function cycleReconnect()
        -- Native account bootstrap is separate; exercise persisted PendingJobs read
        -- and actual live-cache reconstruction, not a synthetic cached load.
        local code,pages=storage:BatchGetAndWait({'PendingJobs'})
        assert(code==0)
        local row=pages:GetCurrentPageDatas()[1]
        assert(row~=nil)
        local decoded=_PersistencePayloadCodecLogic:DecodePayload(row.Value,cycleDescriptors.PendingJobs)
        assert(decoded.ok,decoded.code)
        pending:RestorePayload(decoded.logicalJson)
        pending._T={}
        return cycleCall('AUTO_LOAD','','reload')
    end
    function cycleSessionJson()
        local current=pending:CreateWorkingCopy().jobs['AUTO:S01']
        local loaded=app:LoadSession(owner,current)
        assert(loaded.ok,loaded.code)
        return _HttpService:JSONEncode(loaded.value)
    end
    function cycleCleanup()
        local current=pending:CreateWorkingCopy().jobs['AUTO:S01']
        cyclePhase='TERMINAL_OWNER_REMOVAL_PORT'
        -- Terminal eligibility/reward settlement belongs to a separately validated
        -- application; this port isolates its storage-lifetime consequence only.
        pending:ReplaceData({schemaVersion=1,dataVersion=99,jobs={}})
        assert(coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_SETTLEMENT_ACK'))
        cyclePhase='TERMINAL_CLEANUP'
        app:DeleteSession(owner,current)
        pending._T={}
    end
'''


def cycle(replays: list[dict], *, moves_per_battle: int = 2, baseline: bool = False,
          initial_session: dict | None = None, inline: bool = False) -> dict:
    case = prepare_cycle(replays, baseline=baseline, initial_session=initial_session, inline=inline)
    lua = case.lua
    commands = []
    timings, reconnect_timings = [], []
    heap_peak = lua.eval("collectgarbage('count')")
    def timed_call(command, argument, action):
        nonlocal heap_peak
        before = time.perf_counter()
        raw = lua.globals().cycleCall(command, argument, action)
        timings.append((time.perf_counter()-before)*1000)
        heap_peak = max(heap_peak, lua.eval("collectgarbage('count')"))
        return raw
    start = time.perf_counter()
    for index in range(len(replays)):
        for move in range(moves_per_battle):
            lua.globals().cyclePhase = "MOVE"
            raw = timed_call("AUTO_STEP", "", f"move-{index}-{move}")
            commands.append(json.loads(raw))
        lua.globals().cyclePhase = "BATTLE"
        raw = timed_call("AUTO_STEP", "", f"battle-{index}")
        reply = json.loads(raw)
        commands.append(reply)
        lua.globals().cyclePhase = "RECONNECT"
        before_reconnect = time.perf_counter()
        recovered = json.loads(lua.globals().cycleReconnect())
        reconnect_timings.append((time.perf_counter()-before_reconnect)*1000)
        assert recovered["replay"] == reply["replay"]
        lua.globals().cyclePhase = "ACK"
        raw = timed_call("AUTO_ACK_REPLAY", reply["run"]["pendingBattleId"], f"ack-{index}")
        commands.append(json.loads(raw))
    logical = json.loads(lua.globals().cycleSessionJson())
    lua.globals().cycleCleanup()
    http = lua.globals()._HttpService
    events = json.loads(http.JSONEncode(http, lua.globals().cycleIo))
    remaining = json.loads(http.JSONEncode(http, lua.globals().cycleRecords))
    assert not any(key.startswith('exploration-checkpoint:') for key in remaining)
    totals = {"Get": 0, "Set": 0, "Delete": 0, "nativeCalls": len(events)}
    checkpoint_writes, checkpoint_deletes = 0, 0
    by_phase = {}
    for event in events:
        method = event["method"]
        group = 'Delete' if 'Delete' in method else 'Get' if 'Get' in method else 'Set'
        credits = len(event['keys']) if group == 'Delete' else sum(max(1, (size+3999)//4000) for size in event['values'].values())
        if method in ('TransactSetAndWait', 'TransactSetByInfoAndWait'):
            credits *= 2
        totals[group] += credits
        phase = by_phase.setdefault(event['phase'], {"Get": 0, "Set": 0, "Delete": 0, "calls": 0})
        phase[group] += credits
        phase['calls'] += 1
        if group == 'Set':
            checkpoint_writes += sum(key.startswith('exploration-checkpoint:') for key in event['values'])
        elif group == 'Delete':
            checkpoint_deletes += sum(key.startswith('exploration-checkpoint:') for key in event['keys'])
    for key in ('battleReplayCheckpoint', 'battleReplaySegments', 'savedBattleReplayCount'):
        logical.pop(key, None)  # Physical storage metadata only; all game state stays.
    def percentiles(values):
        if not values:
            return {f'p{p}': None for p in (50, 95, 99)}
        ordered = sorted(values)
        return {f'p{p}': ordered[max(0, math.ceil(len(ordered)*p/100)-1)] for p in (50, 95, 99)}
    archives = json.loads(http.JSONEncode(http, lua.globals().cycleArchiveValues))
    owner_sizes = [event['values']['PendingJobs'] for event in events
                   if 'Set' in event['method'] and 'PendingJobs' in event.get('values', {})]
    return {"mode": 'owned-inline' if inline else 'cumulative-baseline' if baseline else 'bounded-segments',
        "battleCount": len(replays), "moveCount": len(replays)*moves_per_battle,
        "sessionInput": 'authored-frozen-five-node-catalog-port' if initial_session else 'live-response-fixture',
        "commandCount": len(commands), "totals": totals, "byPhase": by_phase,
        "hostSeconds": time.perf_counter()-start,
        "hostCallMs": percentiles(timings), "hostReconnectMs": percentiles(reconnect_timings),
        "sampledLuaHeapPeakKiB": heap_peak,
        "timingScope": "Host wall time includes Python JSON/storage ports; not native I/O/network/render latency. Heap sampled after calls, not exact peak. Fixture UTC increments are not used as production step rates.",
        "logicalSha256": hashlib.sha256(canonical(logical).encode()).hexdigest(),
        "publicRepliesSha256": hashlib.sha256(canonical(commands).encode()).hexdigest(),
        "remainingCheckpointKeys": 0,
        "checkpointKeysCreated": checkpoint_writes, "checkpointKeysDeleted": checkpoint_deletes,
        "maximumPendingJobsStoredBytes": max(owner_sizes, default=0),
        "excludedPhases": ['initial account creation/full login hooks', 'dispatch energy and snapshot creation',
            'reward/RunHistory/fact-outbox settlement', 'external market/mail/LiveOps/other users',
            'failed candidates/orphan discovery', 'native calls and rendered play latency'],
        "archiveWrites": archives}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--battle-only", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    results = []
    for hp in (1000, 20000):
        start = time.perf_counter()
        rows = produce_replays(hp, 2 if args.battle_only else 8)
        print(json.dumps({"hp": hp, "bytes": [len(json.dumps(row, ensure_ascii=False,
            separators=(',', ':')).encode('utf-8')) for row in rows],
            "cues": [len(row['cues']) for row in rows],
            "ticks": [row['endTick'] for row in rows],
            "elapsedSeconds": time.perf_counter() - start}, ensure_ascii=True), flush=True)
        if not args.battle_only:
            before, measured = cycle(rows, baseline=True), cycle(rows)
            assert before['logicalSha256'] == measured['logicalSha256'], 'Game state changed'
            assert before['publicRepliesSha256'] == measured['publicRepliesSha256'], 'Public response changed'
            results.append({'combatHpInput': hp, 'before': before, 'after': measured})
            for item in (before, measured):
                print(json.dumps({key: value for key, value in item.items() if key != 'archiveInputs'}), flush=True)
    if args.output:
        output = args.output.resolve()
        if not output.is_relative_to(ROOT / 'Docs/Operations/ReviewEvidence/2026-09-19') or output.exists():
            raise ValueError('Choose a new approved evidence path')
        with output.open('x', encoding='utf-8') as stream:
            json.dump({'recordedAtUtc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'scope': __doc__, 'results': results}, stream, ensure_ascii=True, indent=2)


if __name__ == "__main__":
    main()
