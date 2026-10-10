"""Initial invasion collision failures must survive tick and command boundaries.

Actual spawn selection, collision/combat coordination, ticking, gauge selection,
command dispatch and copy-on-success publication execute in Lua54. Reuses only
the existing fixture's battle-result/native ports, not its completed tests.
Graph migration admission and unrelated global clocks/weather/intel are ports.
The forced-invasion flag is an authored development input. No Maker, native
storage/RPC or complete automatic exploration is exercised.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness
from hidden_boss_collision_regression import PORTS


class DimensionalSpawnFailureRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        selections = {
            "SharedBossEncounterDomainLogic": None,
            "DimensionalInvasionDomainLogic": None,
            "HiddenBossAltarDomainLogic": None,
            "ManualExplorationDimensionalBossDomainLogic": None,
            "ManualExplorationNodeDomainLogic": {"SupportHandleDimensionalBossNode", "ResolveNodeBattle"},
            "ManualExplorationSimulationDomainLogic": {"AdvanceUntilStop", "SelectNextSimulationActor",
                "SelectNextActingParty", "SelectNextRivalParty", "SupportAdvanceDimensionalBossStep",
                "TryResolveDeferredNodeFunctionIfReady"},
            "ManualExplorationRunDomainLogic": {"AdvanceDungeonTick", "PrepareActionGauge"},
            "ManualExplorationEnvironmentDomainLogic": {"UpdateEnvironment"},
            "ManualExplorationCommandDomainLogic": {"ApplyCommand", "SupportApplyCommandCore", "ReplaceTableContents",
                "GetCommandAllowList", "ValidateApplyCommandPreconditions", "ResolvePendingActivityGateCode",
                "ExecuteApplyCommandAction", "Failure", "AppendTrace"},
            "ManualExplorationLogic": {"PrepareActionGauge", "UpdateEnvironment"},
            "AutoExplorationSimulationLogic": {"SimulateFrozenSnapshotStep"},
            "LiveAutoExplorationApplicationLogic": {"Advance"},
            "AutoExplorationCombatLogic": {"ResolveAutoMonsterBattle", "BuildContinuousCombatSnapshots",
                "ApplyContinuousBattleResult", "SupportResolveAutoMonsterOutcome"},
            "AutoExplorationPartyIdentityLogic": None,
            "ExplorationRunQueryLogic": {"PartyPower", "GetBossNodeId"},
            "ExplorationRunVersionLogic": {"BuildMonsterBattleKeyV1"},
            "ExplorationCombatDefeatDomainLogic": {"GetProcessedCombatDefeat"},
            "ExplorationPartyHpDomainLogic": None,
            "FixedPointMathLogic": None,
            "AsyncSnapshotLogic": {"CopyValue"},
            "ManualExplorationBossDomainLogic": {"ResolveDimensionalBossBattle", "ApplyBossDamageFromBattle",
                "GetPersistentBossHpState", "ApplyPersistentBossHpToEncounter"},
            "ManualRewardSummaryDomainLogic": None,
            "ManualProgressionCargoSupportLogic": {"GetOrderedResourceIds", "CreateRecoveredItems", "MaterializeAutomaticRewards"},
            "DeterministicRandomLogic": {"HashV1"},
        }
        for name, methods in selections.items():
            cls.h.load_class(name, methods)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            values = {r["ruleId"]: int(r["integerValue"]) for r in csv.DictReader(stream) if r["enabled"] == "true"}
        cls.lua.globals()._AutoExplorationPolicyCatalogLogic = cls.lua.table_from({
            "GetInteger": lambda _, key: values[key],
        })
        cls.lua.execute(PORTS)
        ports = cls.lua.globals()._DungeonExplorationRulesLogic
        policy = cls.h.load_class("DungeonExplorationRulesLogic", {"HashDeterministic", "ShouldTriggerInvasion",
            "ClampInteger", "BasisPoints"})
        policy.ApplyThemeAction = ports.ApplyThemeAction
        policy.ApplyRunBossTierForGrade = ports.ApplyRunBossTierForGrade
        cls.lua.execute(SETUP)

    def setUp(self):
        self.lua.execute("makeSpawnRun()")

    def test_spawn_failure_reaches_tick_gauge_and_actor_callers(self):
        for boundary in ("invasion", "tick", "prepare", "actor", "acting", "rival", "advance", "facade_prepare"):
            with self.subTest(boundary=boundary):
                self.setUp()
                self.lua.globals().boundary = boundary
                self.lua.execute("""
                    failureMode='THEME'
                    if boundary=='rival' then npc.actionGauge=90;npc.mobility=10 end
                    if boundary=='invasion' then run.elapsedTicks=1 end
                    local result=spawnBoundary(boundary)
                    assert(result~=nil and result.ok==false and result.code=='FIXTURE_THEME_FAILED',
                        boundary..' discarded spawn failure: '..tostring(result~=nil and result.code))
                    assert(#battleCalls==1 and run.elapsedTicks==1 and run.turn==1)
                    assert(run.environment.dimensionalBoss.encounterState=='ENGAGED')
                    assert(player.commandIndex==2 and run.stopReason~='USER_CHOICE')
                """)

    def test_failed_gauge_command_does_not_publish_the_working_copy(self):
        self.lua.execute("""
            failureMode='THEME'
            local before=_HttpService:JSONEncode(run)
            local result=applySpawnCommand('CLOSE_DUNGEON')
            assert(result.ok==false and result.code=='FIXTURE_THEME_FAILED')
            assert(_HttpService:JSONEncode(run)==before,'failed spawn published command copy')
            assert(#battleCalls==1 and run.elapsedTicks==0 and player.commandIndex==2)
        """)

    def test_adjacent_environment_refresh_preserves_error_and_command_ownership(self):
        for boundary in ("environment", "facade_environment", "command"):
            with self.subTest(boundary=boundary):
                self.setUp()
                self.lua.globals().boundary = boundary
                self.lua.execute("""
                    failureMode='THEME';run.elapsedTicks=1
                    local before=_HttpService:JSONEncode(run)
                    local result=spawnBoundary(boundary)
                    assert(result~=nil and result.ok==false and result.code=='FIXTURE_THEME_FAILED',
                        boundary..' discarded post-command spawn failure')
                    assert(#battleCalls==1)
                    if boundary=='command' then
                        assert(_HttpService:JSONEncode(run)==before,'environment failure published command copy')
                    end
                """)

    def test_boss_wait_tick_returns_failure_instead_of_waiting_success(self):
        self.lua.execute("""
            failureMode='THEME';player.bossEngaged=true
            run.environment.bossSession={schemaVersion=2}
            local before=_HttpService:JSONEncode(run)
            local result=applySpawnCommand('RESOLVE_BOSS_TICK')
            assert(result.ok==false and result.code=='FIXTURE_THEME_FAILED')
            assert(#battleCalls==1 and _HttpService:JSONEncode(run)==before)
        """)

    def test_successful_spawn_and_reward_are_not_repeated(self):
        for boundary in ("invasion", "tick", "prepare", "advance", "environment", "command"):
            with self.subTest(boundary=boundary):
                self.setUp()
                self.lua.globals().boundary = boundary
                self.lua.execute("""
                    battleWinner='PARTY'
                    if boundary=='invasion' or boundary=='environment' or boundary=='command' then run.elapsedTicks=1 end
                    local result=spawnBoundary(boundary)
                    -- The old void entry points also completed successfully without a return value.
                    assert(result==nil or result.ok==true,boundary..' rejected successful spawn')
                    local invader=run.environment.dimensionalBoss
                    local winner=run.parties.P02
                    assert(invader.defeated and invader.hp==0 and invader.defeatedByPartyId=='P02')
                    assert(winner.recoveredResources.dimension_crystal==1 and #battleCalls==1)
                    assert(run.environment.erodedNodes[spawnNode]==1 and run.elapsedTicks==1)
                    local again=_DimensionalInvasionDomainLogic:Advance(run)
                    assert(again==nil or again.ok)
                    assert(#battleCalls==1 and winner.recoveredResources.dimension_crystal==1)
                """)

    def test_npc_loss_and_player_replay_remain_normal_outcomes(self):
        self.lua.execute("""
            local result=spawnBoundary('advance')
            assert(result.ok and result.stopReason=='USER_CHOICE')
            assert(npc.state=='ROUTED' and npc.invasionCargoLost and player.state=='ACTIVE')
            assert(run.environment.dimensionalBoss.encounterState=='FAILED' and #battleCalls==1)
            makeSpawnRun();player.nodeId=spawnNode;npc.nodeId=otherNode;run.graph.bossNodeId=otherNode
            result=applySpawnCommand('CLOSE_DUNGEON')
            assert(result.ok and result.stopReason=='REPLAY' and #battleCalls==0)
            assert(run.elapsedTicks==1 and run.turn==1 and run.parties.P01.commandIndex==2)
            assert(run.parties.P01.pendingNodeBattle.encounterKind=='DIMENSIONAL_BOSS')
        """)

    def test_no_trigger_and_timeout_do_not_create_an_invader(self):
        self.lua.execute("""
            run.environment.testForceInvasion=false
            local result=_DimensionalInvasionDomainLogic:Advance(run)
            assert((result==nil or result.ok) and run.environment.dimensionalBoss==nil)
            run.environment.testForceInvasion=true;run.state='TIMEOUT';run.elapsedTicks=1
            result=_DimensionalInvasionDomainLogic:Advance(run)
            assert((result==nil or result.ok) and #battleCalls==0)
            assert(run.environment.dimensionalBoss==nil)
        """)

    def test_auto_scheduler_and_live_step_do_not_complete_failed_spawn(self):
        for live in (False, True):
            with self.subTest(live=live):
                self.setUp()
                self.lua.globals().useLiveStep = live
                self.lua.execute("""
                    run.autoMode=true;failureMode='THEME'
                    local session={run=run,summary={combatCount=0},steps=0,noProgressRepeat=0}
                    local result
                    if useLiveStep then
                        result=_LiveAutoExplorationApplicationLogic:Advance(session,{directive='SAFE',dungeonId=run.dungeonId})
                    else
                        result=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(run,session.summary,'SAFE',run.dungeonId)
                    end
                    assert(result.ok==false and result.code=='FIXTURE_THEME_FAILED')
                    assert(result.shouldContinue==false and session.steps==0 and session.finished==nil)
                    assert(#battleCalls==1 and run.elapsedTicks==1 and player.commandIndex==2)
                """)


class DimensionalSpawnDataReferenceRegression(unittest.TestCase):
    """A valid retained layout can outlive its live dungeon-to-boss pool mapping."""

    @classmethod
    def setUpClass(cls):
        DimensionalSpawnFailureRegression.setUpClass()
        cls.h, cls.lua = DimensionalSpawnFailureRegression.h, DimensionalSpawnFailureRegression.lua
        cls.h.load_class("DungeonContentRepositoryLogic", {"EnsureLoaded", "GetDungeonDimensionalBossPool"})
        cls.h.load_class("ExplorationFrozenLayoutSupportLogic", {"BuildGraphFromLayoutSnapshot",
            "ValidateFrozenLayoutNodes", "ValidateFrozenLayoutAdjacency", "ValidateFrozenLayoutReachability",
            "ValidateFrozenLayoutSnapshot"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/DungeonDimensionalBossPoolData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            pools = {r["dungeonId"]: [{"monsterId": r["monsterId"], "mobility": int(r["mobility"]),
                "weight": int(r["weight"])}] for r in csv.DictReader(stream)}
        # Native catalog delivery is hydrated from CSV; repository lookup remains authored.
        repo = cls.lua.globals()._DungeonContentRepositoryLogic
        repo.DungeonContentReady = True
        repo.DungeonDimensionalBossPools = cls.lua.table_from(pools, recursive=True)

    def setUp(self):
        self.lua.execute("makeSpawnRun();run.dungeonId='DUN_LOW_FOREST'")

    def test_retained_dungeon_reference_without_live_pool_is_not_success(self):
        for boundary in ("invasion", "tick", "command"):
            with self.subTest(boundary=boundary):
                self.setUp()
                self.lua.globals().boundary = boundary
                self.lua.execute("""
                    run.dungeonId='DUN_RETIRED_FOREST'
                    local nodes={}
                    for index,id in ipairs(run.graph.nodeOrder) do
                        local node=copy(run.frozenNodeLayout[id])
                        node.nodeType=id=='N1' and 'MONSTER' or 'START';node.deterministicSalt=index
                        table.insert(nodes,node)
                    end
                    local graph=copy(run.graph);graph.startOrder={'N0','N2'}
                    local layout={schemaVersion=3,nodeLayoutVersion=2,dungeonId=run.dungeonId,
                        nodes=nodes,graph=graph,startOrder=graph.startOrder,partyCount=2,encounters={}}
                    assert(_ExplorationFrozenLayoutSupportLogic:ValidateFrozenLayoutSnapshot(layout).ok)
                    if boundary=='invasion' then run.elapsedTicks=1 end
                    local before=_HttpService:JSONEncode(run)
                    local result=boundary=='command' and applySpawnCommand('CLOSE_DUNGEON') or spawnBoundary(boundary)
                    assert(result.ok==false and result.code=='INVASION_SPAWN_DATA_MISSING',
                        'retained snapshot silently skipped required spawn: '.._HttpService:JSONEncode(result))
                    assert(run.environment.invasionActive~=true and run.environment.dimensionalBoss==nil)
                    assert(run.environment.erodedNodes==nil and #battleCalls==0)
                    if boundary~='tick' then assert(_HttpService:JSONEncode(run)==before) end
                """)

    def test_valid_catalog_reference_still_spawns_the_authored_boss(self):
        self.lua.execute("""
            battleWinner='PARTY'
            local expected=_DungeonContentRepositoryLogic:GetDungeonDimensionalBossPool(run.dungeonId)[1]
            assert(expected~=nil)
            local result=spawnBoundary('tick')
            assert(result.ok and #battleCalls==1 and run.environment.invasionActive)
            assert(run.environment.dimensionalBoss.monsterId==expected.monsterId)
            assert(run.environment.dimensionalBoss.mobility==expected.mobility)
            assert(npc.recoveredResources.dimension_crystal==1)
        """)


SETUP = r"""
-- Isolate the collision refusal from the later command's unrelated theme application.
_DungeonExplorationRulesLogic.ApplyThemeAction=function(self,party,theme,action)
    local refused=failureMode=='THEME' and action=='COMBAT_END'
    return {ok=not refused,code=refused and 'FIXTURE_THEME_FAILED' or 'OK'}
end
_ManualExplorationRunDomainLogic.EnsureGraphSchema=function(self,r) return r.graph~=nil end
_ManualExplorationPartyDomainLogic.IsGaugeFrozen=function() return false end
_ManualExplorationPartyDomainLogic.EnsureDiscoveredNodeTypes=function() end
_ManualExplorationPartyDomainLogic.ExpireRivalIntel=function() end
_ManualExplorationPartyDomainLogic.ApplyExhaustionIfNeeded=function() end
_ManualExplorationEncounterDomainLogic={UpdateAlliances=function() end}
_ManualExplorationNodeFunctionLedgerSupportLogic.SupportClearDeferredNodeFunction=function() end
_ExplorationResourceDeltaDomainLogic.ExpireMobility=function() end
_ExplorationResourceDeltaDomainLogic.ExpireEventEffects=function() end
_ExplorationResourceDeltaDomainLogic.CaptureReplay=function() return {} end
_ManualExplorationEnvironmentDomainLogic.UpdateDungeonGlobalClocks=function() return {ok=true,timeout=false} end
_ManualExplorationEnvironmentDomainLogic.UpdateEarthquake=function() end
_ManualExplorationEnvironmentDomainLogic.UpdateFog=function() end
_ManualExplorationEnvironmentDomainLogic.SupportExpireEnvironmentTraces=function() end
_ManualExplorationEnvironmentDomainLogic.SupportUpdateHiddenBossEnvironment=function() end
_DungeonContentRepositoryLogic={GetDungeonDimensionalBossPool=function()
    return {{monsterId='spawn-fixture',mobility=6}}
end}
function makeSpawnRun()
    makeRun();run.environment={testForceInvasion=true};run.elapsedTicks=0
    run.graph={nodeOrder={'N0','N1','N2'},adjacency={N0={'N1'},N1={'N0','N2'},N2={'N1'}}}
    run.frozenNodeLayout={N0={nodeId='N0',x=0,y=0},N1={nodeId='N1',x=1,y=1},N2={nodeId='N2',x=2,y=2}}
    spawnNode=_DimensionalInvasionDomainLogic:ChooseCornerNode(run)
    otherNode=spawnNode=='N0' and 'N2' or 'N0'
    npc.nodeId=spawnNode;npc.actionGauge=0;npc.mobility=0
    player.nodeId=otherNode;player.actionGauge=90;player.mobility=10;player.trace=0
    run.graph.bossNodeId=player.nodeId;run.partyOrder={'P01','P02'};run.decisionTrace={}
end
function applySpawnCommand(command)
    return _ManualExplorationCommandDomainLogic:ApplyCommand(run,'P01',command,'',8,'fixture','fixture')
end
function spawnBoundary(boundary)
    if boundary=='invasion' then return _DimensionalInvasionDomainLogic:Advance(run)
    elseif boundary=='tick' then return _ManualExplorationRunDomainLogic:AdvanceDungeonTick(run)
    elseif boundary=='prepare' then return _ManualExplorationRunDomainLogic:PrepareActionGauge(run,player)
    elseif boundary=='facade_prepare' then return _ManualExplorationLogic:PrepareActionGauge(run,player)
    elseif boundary=='actor' then return _ManualExplorationSimulationDomainLogic:SelectNextSimulationActor(run,2)
    elseif boundary=='acting' then return _ManualExplorationSimulationDomainLogic:SelectNextActingParty(run,2)
    elseif boundary=='rival' then return _ManualExplorationSimulationDomainLogic:SelectNextRivalParty(run)
    elseif boundary=='environment' then return _ManualExplorationEnvironmentDomainLogic:UpdateEnvironment(run)
    elseif boundary=='facade_environment' then return _ManualExplorationLogic:UpdateEnvironment(run)
    elseif boundary=='command' then return applySpawnCommand('SKIP_NODE') end
    return _ManualExplorationSimulationDomainLogic:AdvanceUntilStop(run,'P01',2,2,8,'fixture','fixture')
end
"""


if __name__ == "__main__":
    unittest.main(verbosity=2)
