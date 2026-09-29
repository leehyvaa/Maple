"""Scheduled invader combat failures must reach the exploration advance caller.

Runs authored collision, actor selection, Step/AdvanceUntilStop, Auto combat
coordination, HP application, persistent boss outcome, erosion and reward code.
Reuses the existing collision fixture's explicit combat-result/native ports;
damage formulas and native IO are not exercised. Theme refusal is a typed port
input. The cargo failure comes from the actual economy loader receiving missing
native tables. Initial invasion spawning, whole-run persistence and Maker are
outside this scheduled-movement boundary. No MEMBER_HP_VALUE_INVALID input is used.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness
from hidden_boss_collision_regression import PORTS


class DimensionalBossStepRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name, methods in {
            "ManualExplorationDimensionalBossDomainLogic": None,
            "ManualExplorationNodeDomainLogic": {"SupportHandleDimensionalBossNode", "ResolveNodeBattle"},
            "ManualExplorationSimulationDomainLogic": {"SupportAdvanceDimensionalBossStep", "AdvanceUntilStop",
                "SelectNextSimulationActor", "TryResolveDeferredNodeFunctionIfReady"},
            "AutoExplorationCombatLogic": {"ResolveAutoMonsterBattle", "BuildContinuousCombatSnapshots",
                "ApplyContinuousBattleResult", "SupportResolveAutoMonsterOutcome"},
            "AutoExplorationPartyIdentityLogic": None,
            "ExplorationRunQueryLogic": {"PartyPower"},
            "ExplorationRunVersionLogic": {"BuildMonsterBattleKeyV1"},
            "ExplorationCombatDefeatDomainLogic": {"GetProcessedCombatDefeat"},
            "ExplorationPartyHpDomainLogic": None,
            "FixedPointMathLogic": None,
            "AsyncSnapshotLogic": {"CopyValue"},
            "ManualExplorationBossDomainLogic": {"ResolveDimensionalBossBattle", "ApplyBossDamageFromBattle",
                "GetPersistentBossHpState", "ApplyPersistentBossHpToEncounter"},
            "ManualRewardSummaryDomainLogic": None,
            "ManualProgressionCargoSupportLogic": {"GetOrderedResourceIds", "CreateRecoveredItems", "MaterializeAutomaticRewards",
                "MaterializeCombatRewards"},
            "DimensionalInvasionDomainLogic": {"IsEroded", "ErodeNode", "ApplyFailureLoss", "HasPendingPlayerBattle"},
            "ResourceEconomyCatalogLogic": {"EnsureSettlementLoaded", "NormalizeSettlementGrade",
                "GetSettlementGrade", "CopyValue"},
            "SettlementRewardPolicyLogic": {"NormalizeProgressionGrade"},
            "ValidationResultLogic": None,
            "DeterministicRandomLogic": {"HashV1"},
        }.items():
            cls.h.load_class(name, methods)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            values = {row["ruleId"]: int(row["integerValue"]) for row in csv.DictReader(stream)
                if row["enabled"] == "true"}
        cls.lua.globals()._AutoExplorationPolicyCatalogLogic = cls.lua.table_from({
            "GetInteger": lambda _, key: values[key],
        })
        cls.lua.execute(PORTS)
        ports = cls.lua.globals()._DungeonExplorationRulesLogic
        policy = cls.h.load_class("DungeonExplorationRulesLogic", {"GetDimensionalInvaderDestination", "HashDeterministic"})
        policy.ApplyThemeAction = ports.ApplyThemeAction
        policy.ApplyRunBossTierForGrade = ports.ApplyRunBossTierForGrade
        cls.lua.execute(SETUP)

    def setUp(self):
        self.lua.execute("makeDimensionalRun()")

    def test_theme_refusal_reaches_collision_step_support_and_advance(self):
        for boundary in ("collision", "step", "support", "advance"):
            with self.subTest(boundary=boundary):
                self.setUp()
                self.lua.globals().boundary = boundary
                self.lua.execute("""
                    failureMode='THEME'
                    local result=invokeBoundary(boundary)
                    if boundary=='collision' then
                        assert(result=='FIXTURE_THEME_FAILED','collision discarded theme refusal: '..tostring(result))
                    else
                        assert(result.ok==false and result.code=='FIXTURE_THEME_FAILED',
                            boundary..' reported success: '.._HttpService:JSONEncode(result))
                    end
                    assert(#battleCalls==1 and aborts[1]=='THEME_APPLY_FAILED')
                    assert(player.state=='ACTIVE' and npc.state=='ACTIVE' and run.elapsedTicks==20)
                    assert(npc.pendingNodeBattle.encounterKind=='DIMENSIONAL_BOSS')
                    assert(dimensional.encounterState=='ENGAGED' and dimensional.hp==1000)
                    assert(npc.invasionCargoLost~=true and run.stopReason~='USER_CHOICE')
                """)

    def test_actual_missing_reward_tables_propagate_after_boss_victory(self):
        self.lua.execute("""
            battleWinner='PARTY';run.carriedItemRuleVersion='manual-carried-items-v1'
            local result=invokeBoundary('advance')
            assert(result.ok==false and result.code=='AUTO_CARGO_SETTLEMENT_GRADE_MISSING_FAILED',
                'advance accepted unfinished cargo: '.._HttpService:JSONEncode(result))
            assert(#battleCalls==1 and dimensional.defeated==true)
            assert(npc.dimensionalBossReward.dimensionCrystal==1 and npc.pendingNodeBattle==nil)
            assert(player.state=='ACTIVE' and run.stopReason~='USER_CHOICE')
        """)

    def test_npc_victory_grants_once_and_stops_before_the_next_party(self):
        self.lua.execute("""
            battleWinner='PARTY'
            run.parties.P03=makeParty('P03',destination);table.insert(run.partyOrder,'P03')
            local result=invokeBoundary('advance')
            assert(result.ok and result.stopReason=='USER_CHOICE')
            assert(#battleCalls==1 and dimensional.defeated==true and dimensional.active==false)
            assert(dimensional.hp==0 and dimensional.defeatedByPartyId=='P02')
            assert(npc.recoveredResources.dimension_crystal==1 and npc.pendingNodeBattle==nil)
            assert(npc.memberHpBp['P02-member']==2500 and player.state=='ACTIVE')
            assert(run.parties.P03.pendingNodeBattle==nil and run.parties.P03.dimensionalBossReward==nil)
            assert(invokeBoundary('step').ok and #battleCalls==1)
            assert(npc.recoveredResources.dimension_crystal==1)
        """)

    def test_npc_defeat_preserves_boss_damage_and_player_continuation(self):
        self.lua.execute("""
            local result=invokeBoundary('advance')
            assert(result.ok and result.stopReason=='USER_CHOICE' and #battleCalls==1)
            assert(npc.state=='ROUTED' and npc.hpPercent==0 and npc.pendingNodeBattle==nil)
            assert(npc.invasionCargoLost==true and npc.retainedRewardBp==0)
            assert(dimensional.hp==700 and dimensional.encounterState=='FAILED')
            assert(player.state=='ACTIVE' and dimensional.active==true)
            assert(run.environment.erodedNodes[destination]==20 and run.elapsedTicks==20)
        """)

    def test_manual_player_collision_waits_for_replay_without_running_combat(self):
        self.lua.execute("""
            player.nodeId=destination;npc.nodeId=dimensional.nodeId
            local result=invokeBoundary('advance')
            assert(result.ok and result.stopReason=='REPLAY' and #battleCalls==0)
            assert(player.pendingNodeBattle.encounterKind=='DIMENSIONAL_BOSS')
            assert(dimensional.encounterState=='ENGAGED' and dimensional.engagedPartyId=='P01')
            local key=player.pendingNodeBattle.battleKey
            assert(invokeBoundary('advance').stopReason=='REPLAY')
            assert(player.pendingNodeBattle.battleKey==key and run.elapsedTicks==20 and #battleCalls==0)
        """)

    def test_pending_encounters_remain_owned_by_their_original_handlers(self):
        for pending in ("node", "rival", "boss"):
            with self.subTest(pending=pending):
                self.setUp()
                self.lua.globals().pendingKind = pending
                self.lua.execute("""
                    if pendingKind=='node' then npc.pendingNodeBattle={encounterKind='MONSTER',battleKey='original'}
                    elseif pendingKind=='rival' then npc.pendingEncounter={kind='SQUAD',otherPartyId='P03'}
                    else npc.bossEngaged=true end
                    local nodeBattle,rival,boss=npc.pendingNodeBattle,npc.pendingEncounter,npc.bossEngaged
                    local result=invokeBoundary('step')
                    assert(result.ok and result.stopReason=='NONE' and #battleCalls==0)
                    assert(npc.pendingNodeBattle==nodeBattle and npc.pendingEncounter==rival and npc.bossEngaged==boss)
                """)

    def test_automatic_player_victory_and_failure_use_the_same_boundary(self):
        for failure in (False, True):
            with self.subTest(failure=failure):
                self.setUp()
                self.lua.globals().refuseTheme = failure
                self.lua.execute("""
                    run.autoMode=true;player.nodeId=destination;npc.nodeId=dimensional.nodeId
                    battleWinner='PARTY';failureMode=refuseTheme and 'THEME' or ''
                    dropPresentations=0
                    -- Rendering is a port; replay capture and authoritative outcome remain authored.
                    _CombatDropPresentationLogic={Attach=function() dropPresentations=dropPresentations+1 end}
                    local result=invokeBoundary('advance')
                    assert(#battleCalls==1 and player.memberHpBp['P01-member']==2500)
                    if refuseTheme then
                        assert(result.ok==false and result.code=='FIXTURE_THEME_FAILED')
                        assert(player.pendingNodeBattle.encounterKind=='DIMENSIONAL_BOSS')
                        assert(run.autoBattleReplays==nil and dropPresentations==0)
                    else
                        assert(result.ok and result.stopReason=='USER_CHOICE')
                        assert(player.pendingNodeBattle==nil and player.recoveredResources.dimension_crystal==1)
                        assert(dimensional.defeatedByPartyId=='P01' and dimensional.defeated==true)
                        assert(#run.autoBattleReplays==1 and dropPresentations==1)
                    end
                """)


SETUP = r"""
_ManualExplorationPartyDomainLogic.IsGaugeFrozen=function() return false end
_ManualExplorationNodeFunctionLedgerSupportLogic.SupportClearDeferredNodeFunction=function() end
-- Native dataset absence is an input; the authored loader produces the failure.
_DataService={GetTable=function() return nil end}
function makeDimensionalRun()
    makeRun()
    dimensional=hidden;run.environment.hiddenBoss=nil;run.environment.dimensionalBoss=dimensional
    dimensional.monsterId='dimensional-fixture';dimensional.mobility=6;dimensional.actionGauge=200
    run.graph={nodeOrder={'N0','N1','N2'},dimensionalBossNodeId='N0'}
    run.frozenNodeLayout={N0={nodeId='N0'},N1={nodeId='N1'},N2={nodeId='N2'}}
    destination=_DungeonExplorationRulesLogic:GetDimensionalInvaderDestination(
        run.seed,run.elapsedTicks,'DIMENSIONAL_BOSS',run.graph.nodeOrder,'N0')
    npc.nodeId=destination;npc.actionGauge=0;npc.mobility=8
    player.nodeId=destination=='N1' and 'N2' or 'N1';player.actionGauge=100;player.mobility=8
    _ResourceEconomyCatalogLogic.SettlementReady=false
end
function invokeBoundary(boundary)
    if boundary=='collision' then
        return _ManualExplorationDimensionalBossDomainLogic:ApplyMoveAndResolveCollision(
            run,dimensional,dimensional.nodeId,destination)
    elseif boundary=='step' then
        return _ManualExplorationDimensionalBossDomainLogic:StepDimensionalBoss(run)
    elseif boundary=='support' then
        return _ManualExplorationSimulationDomainLogic:SupportAdvanceDimensionalBossStep(run,'P01',8,'fixture','fixture')
    end
    return _ManualExplorationSimulationDomainLogic:AdvanceUntilStop(run,'P01',2,2,8,'fixture','fixture')
end
"""


if __name__ == "__main__":
    unittest.main(verbosity=2)
