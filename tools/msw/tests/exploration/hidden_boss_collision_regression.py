"""Hidden-boss movement must enter the existing NPC combat pipeline.

Collision, encounter creation, auto resolution, exact-ID HP application, persistent
boss HP, hidden-boss rewards and step error propagation are authored mLua. Native
combat completion uses explicit winner/HP inputs; this suite does not test damage
formulas. Navigation, encounter catalog, theme application, drop recording and trace
presentation are ports. The checkpoint omits carried-item migration and does not
exercise loot rolls, storage, RPC, Maker or full exploration simulation.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class HiddenBossCollisionRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name, methods in {
            "ManualExplorationHiddenBossDomainLogic": None,
            "ManualExplorationNodeDomainLogic": {"HandleNode", "SupportHandleHiddenBossNode", "ResolveNodeBattle"},
            "ManualExplorationSimulationDomainLogic": {"SupportAdvanceHiddenBossStep", "SupportResolveNpcStopReason"},
            "AutoExplorationCombatLogic": {"ResolveAutoMonsterBattle", "BuildContinuousCombatSnapshots",
                "ApplyContinuousBattleResult", "SupportResolveAutoMonsterOutcome"},
            "AutoExplorationPartyIdentityLogic": None,
            "ExplorationRunVersionLogic": {"BuildMonsterBattleKeyV1", "IsRivalSymmetryEnabled"},
            "ExplorationRunQueryLogic": {"PartyPower"},
            "ExplorationCombatDefeatDomainLogic": {"GetProcessedCombatDefeat"},
            "ExplorationPartyHpDomainLogic": None,
            "FixedPointMathLogic": None,
            "AsyncSnapshotLogic": {"CopyValue"},
            "ManualExplorationBossDomainLogic": {"ResolveHiddenBossBattle", "ApplyBossDamageFromBattle",
                "GetPersistentBossHpState", "ApplyPersistentBossHpToEncounter"},
            "ManualRewardSummaryDomainLogic": None,
            "ManualProgressionCargoSupportLogic": {"GetOrderedResourceIds", "CreateRecoveredItems", "MaterializeAutomaticRewards"},
            "DimensionalInvasionDomainLogic": {"ApplyFailureLoss", "IsEroded"},
            # Fixed boss seats never hold a RANDOM roll; the actual post-handler hook stays a no-op.
            "ManualExplorationRandomNodeSupportLogic": {"FinishRandomNodeHandling"},
        }.items():
            cls.h.load_class(name, methods)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        values = {row["ruleId"]: int(row["integerValue"]) for row in rows if row["enabled"] == "true"}
        cls.lua.globals()._AutoExplorationPolicyCatalogLogic = cls.lua.table_from({
            "GetInteger": lambda _, key: values[key],
        })
        cls.lua.execute(PORTS)

    def setUp(self):
        self.lua.execute("makeRun()")

    def test_npc_collision_uses_battle_hp_instead_of_power_survival(self):
        for power in (1, 10000):
            with self.subTest(power=power):
                self.setUp()
                self.lua.globals().inputPower = power
                self.lua.execute("""
                    npc.snapshots[1].power=inputPower
                    local stop=collide()
                    assert(#battleCalls==1,'NPC collision did not run combat; state='..npc.state
                        ..' hpPercent='..tostring(npc.hpPercent)..' bossHp='..tostring(hidden.hp))
                    assert(stop=='NONE' and run.stopReason=='NONE')
                    assert(npc.memberHpBp[npc.snapshots[1].characterId]==0 and npc.hpPercent==0)
                    assert(npc.state=='ROUTED' and player.state=='ACTIVE')
                    assert(hidden.hp==700 and hidden.encounterState=='FAILED')
                    assert(npc.pendingNodeBattle==nil and npc.lastCombatReplay.winner=='MONSTER')
                    assert(battleCalls[1].kind=='HIDDEN_BOSS' and battleCalls[1].monsterId=='hidden-fixture')
                    assert(battleCalls[1].entryHp==1000 and battleCalls[1].memberHpBp==10000)
                """)

    def test_player_collision_remains_a_pending_replay(self):
        self.lua.execute("""
            player.nodeId='N1';npc.nodeId='N2';run.partyOrder={'P01','P02'}
            assert(collide()=='REPLAY' and run.stopReason=='REPLAY')
            assert(#battleCalls==0 and player.pendingNodeBattle.encounterKind=='HIDDEN_BOSS')
            assert(hidden.encounterState=='ENGAGED' and hidden.engagedPartyId=='P01')
        """)

    def test_shared_boss_join_pauses_hidden_boss_simulation(self):
        self.lua.execute("""
            player.nodeId='N1';npc.nodeId='N2';run.partyOrder={'P01','P02'}
            local nodeLogic=_ManualExplorationNodeDomainLogic
            local original=nodeLogic.SupportHandleHiddenBossNode
            nodeLogic.SupportHandleHiddenBossNode=function(self,r,p,node)
                p.bossEngaged=true
                return 'BOSS_SESSION_WAITING'
            end
            local result=_ManualExplorationSimulationDomainLogic:SupportAdvanceHiddenBossStep(
                run,'P01',8,'fixture','fixture')
            nodeLogic.SupportHandleHiddenBossNode=original
            assert(result.ok==true and run.stopReason=='BOSS_SESSION_WAITING')
            assert(player.bossEngaged==true and #battleCalls==0)
        """)

    def test_failed_shared_join_is_not_reported_as_an_empty_node(self):
        self.lua.execute("""
            run.rules={bossCombatMode='SHARED_INCREMENTAL_V1'}
            _SharedBossEncounterDomainLogic={TryJoinFromLegacy=function()
                return {ok=false,code='JOIN_COMMIT_FAILED',joined=false}
            end}
            assert(_ManualExplorationNodeDomainLogic:SupportHandleHiddenBossNode(
                run,npc,{nodeId='N0'})=='FAILURE:JOIN_COMMIT_FAILED')
            assert(collide()=='JOIN_COMMIT_FAILED')
            assert(#battleCalls==0 and npc.bossEngaged~=true)
        """)

    def test_normal_shared_join_rejections_keep_existing_battle_or_consumed_node(self):
        self.lua.execute("""
            run.rules={bossCombatMode='SHARED_INCREMENTAL_V1'}
            _SharedBossEncounterDomainLogic={TryJoinFromLegacy=function()
                return {ok=true,code=joinCode,joined=false}
            end}
            joinCode='OTHER_BATTLE_ACTIVE'
            assert(_ManualExplorationNodeDomainLogic:SupportHandleHiddenBossNode(
                run,npc,{nodeId='N0'})=='REPLAY')
            joinCode='BOSS_NOT_JOINABLE'
            assert(_ManualExplorationNodeDomainLogic:SupportHandleHiddenBossNode(
                run,npc,{nodeId='N0'})=='NODE_CONSUMED')
            assert(collide()=='NONE' and #battleCalls==0)
        """)

    def test_defeated_hidden_boss_no_longer_owns_its_last_node(self):
        # Actual helper in both contracts; no combat, rewards or underlying-node ports run.
        self.lua.execute("""
            hidden.defeated=true;hidden.active=false;hidden.hp=0
            local originalShared=_SharedBossEncounterDomainLogic
            local before=_HttpService:JSONEncode(hidden)
            for _,shared in ipairs({false,true}) do
                run.rules=shared and {bossCombatMode='SHARED_INCREMENTAL_V1'} or nil
                _SharedBossEncounterDomainLogic=shared and {TryJoinFromLegacy=function()
                    error('defeated hidden boss must never be joined again')
                end} or nil
                assert(_ManualExplorationNodeDomainLogic:SupportHandleHiddenBossNode(
                    run,player,{nodeId='N0'})=='')
                assert(_HttpService:JSONEncode(hidden)==before)
                assert(player.pendingNodeBattle==nil and #battleCalls==0)
            end
            _SharedBossEncounterDomainLogic=originalShared
        """)

    def test_main_boss_node_dispatch_survives_hidden_boss_defeat_there(self):
        # Actual HandleNode -> base BOSS dispatch; only catalog/obstacle/join/scalar ports.
        # Shared combat initialization, full movement, rewards and storage are not executed.
        self.lua.execute("""
            hidden.nodeId='N21';hidden.defeated=true;hidden.active=false;hidden.hp=0
            player.nodeId='N21';player.trace=0;player.maxSupply=100
            run.rules={bossCombatMode='SHARED_INCREMENTAL_V1'}
            local savedNode=_ExplorationRunQueryLogic.GetNodeForRun
            local savedEncounter=_ExplorationRunQueryLogic.GetEncounterForRun
            local savedLedger=_ManualExplorationNodeFunctionLedgerSupportLogic
            local savedActivity=_ManualExplorationActivityDomainLogic
            local savedDelta=_ExplorationResourceDeltaDomainLogic
            local savedShared=_SharedBossEncounterDomainLogic
            local hiddenBefore=_HttpService:JSONEncode(hidden)
            local mainJoins=0
            _ExplorationRunQueryLogic.GetNodeForRun=function(self,r,id)
                return {nodeId=id,nodeType='BOSS',encounterId='main-fixture'}
            end
            _ExplorationRunQueryLogic.GetEncounterForRun=function()
                return {handlerKind='BOSS',supplyDelta=0,traceDelta=0}
            end
            _ManualExplorationNodeFunctionLedgerSupportLogic={
                SupportEnsureNodeState=function() return {} end,
                GetNodeFunctionStatus=function() return {applicable=false,available=true} end}
            _ManualExplorationActivityDomainLogic={ResolveObstacleGate=function()
                return {ok=true,stop=''} end}
            _ExplorationResourceDeltaDomainLogic={SetSupply=function(self,p,value) p.supply=value end}
            _SharedBossEncounterDomainLogic={TryJoinFromLegacy=function(self,r,p,kind)
                assert(kind=='MAIN','defeated hidden boss intercepted the main boss')
                mainJoins=mainJoins+1;p.bossEngaged=true
                return {ok=true,joined=true,code='JOINED'}
            end}
            assert(_ManualExplorationNodeDomainLogic:HandleNode(run,player)=='BOSS_SESSION_WAITING')
            assert(mainJoins==1 and player.bossEngaged==true and player.pendingNodeBattle==nil)
            assert(_HttpService:JSONEncode(hidden)==hiddenBefore and #battleCalls==0)
            _ExplorationRunQueryLogic.GetNodeForRun=savedNode
            _ExplorationRunQueryLogic.GetEncounterForRun=savedEncounter
            _ManualExplorationNodeFunctionLedgerSupportLogic=savedLedger
            _ManualExplorationActivityDomainLogic=savedActivity
            _ExplorationResourceDeltaDomainLogic=savedDelta
            _SharedBossEncounterDomainLogic=savedShared
        """)

    def test_collision_and_node_entry_create_the_same_battle_identity(self):
        self.lua.execute("""
            local referenceRun=copy(run)
            referenceRun.environment.hiddenBoss.nodeId='N1'
            local referenceParty=referenceRun.parties.P02
            assert(_ManualExplorationNodeDomainLogic:SupportHandleHiddenBossNode(
                referenceRun,referenceParty,{nodeId='N1'})=='REPLAY')
            npc.memberHpBp[npc.snapshots[1].characterId]=-1
            assert(collide()=='MEMBER_HP_INVALID')
            assert(_HttpService:JSONEncode(npc.pendingNodeBattle)~='null')
            local expected=referenceParty.pendingNodeBattle
            for key,value in pairs(expected) do assert(npc.pendingNodeBattle[key]==value,key) end
            assert(#battleCalls==0)
        """)

    def test_existing_encounters_are_not_replaced_by_a_moving_boss(self):
        for pending in ("node", "rival", "boss"):
            with self.subTest(pending=pending):
                self.setUp()
                self.lua.globals().pendingKind = pending
                self.lua.execute("""
                    if pendingKind=='node' then npc.pendingNodeBattle={encounterKind='MONSTER',battleKey='existing'}
                    elseif pendingKind=='rival' then npc.pendingEncounter={kind='CHOICE',otherPartyId='P03'}
                    else npc.bossEngaged=true end
                    local before=_HttpService:JSONEncode(npc)
                    assert(collide()=='NONE')
                    assert(#battleCalls==0 and _HttpService:JSONEncode(npc)==before)
                """)

    def test_boss_defeat_stops_collision_before_the_next_party(self):
        self.lua.execute("""
            battleWinner='PARTY';run.parties.P03=makeParty('P03','N1')
            table.insert(run.partyOrder,'P03')
            assert(collide()=='NONE' and #battleCalls==1)
            assert(hidden.defeated==true and hidden.hp==0 and hidden.active==false)
            assert(npc.memberHpBp[npc.snapshots[1].characterId]==2500)
            assert(npc.hiddenBossReward~=nil and npc.bossRewardEligible==true)
            assert(run.parties.P03.hiddenBossReward==nil and run.parties.P03.pendingNodeBattle==nil)
            assert(_ManualExplorationHiddenBossDomainLogic:StepHiddenBoss(run).ok and #battleCalls==1)
        """)

    def test_typed_combat_failure_reaches_the_simulation_caller(self):
        for mode, expected in (("INPUT_HP", "MEMBER_HP_INVALID"),
                               ("OUTPUT_HP", "MEMBER_HP_INVALID"),
                               ("THEME", "FIXTURE_THEME_FAILED")):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().failureMode, self.lua.globals().expectedCode = mode, expected
                self.lua.execute("""
                    if failureMode=='INPUT_HP' then npc.memberHpBp[npc.snapshots[1].characterId]=-1 end
                    local result=_ManualExplorationSimulationDomainLogic:SupportAdvanceHiddenBossStep(
                        run,'P01',8,'fixture','fixture')
                    assert(result.ok==false and result.code==expectedCode,'combat failure reported as success')
                    assert(player.state=='ACTIVE' and npc.state=='ACTIVE')
                    assert(hidden.defeated~=true and npc.pendingNodeBattle.encounterKind=='HIDDEN_BOSS')
                    assert(#battleCalls==(failureMode=='INPUT_HP' and 0 or 1))
                """)

    def test_wounded_boss_enters_the_next_real_battle_without_healing(self):
        self.lua.execute("""
            hidden.hp=400
            assert(collide()=='NONE' and #battleCalls==1)
            assert(battleCalls[1].entryHp==400 and hidden.hp==400)
        """)

    def test_npc_node_entry_already_propagates_invalid_battle_hp(self):
        self.lua.execute("""
            hidden.nodeId='N1';run.graph.hiddenBossNodeId='N1';failureMode='OUTPUT_HP'
            local stop=_ManualExplorationNodeDomainLogic:SupportHandleHiddenBossNode(run,npc,{nodeId='N1'})
            assert(stop=='REPLAY')
            local before=_HttpService:JSONEncode(npc.memberHpBp)
            local result=_ManualExplorationSimulationDomainLogic:SupportResolveNpcStopReason(run,npc,{stopReason=stop})
            assert(result.ok==false and result.code=='MEMBER_HP_INVALID' and result.stopReason=='SIMULATION_ERROR')
            assert(#battleCalls==1 and aborts[1]=='MEMBER_HP_APPLY_FAILED')
            assert(_HttpService:JSONEncode(npc.memberHpBp)==before and npc.hpPercent==100)
            assert(npc.state=='ACTIVE' and player.state=='ACTIVE')
            assert(npc.pendingNodeBattle.encounterKind=='HIDDEN_BOSS' and hidden.hp==1000)
        """)


PORTS = r"""
-- The encounter catalog is an explicit fixture port, including the tier-loadout dungeon lookup.
_DungeonCatalogLogic={GetDungeon=function(_,id) return {dungeonId=id,gradeOrder=1} end}
_ExplorationRunQueryLogic.GetNodeForRun=function(self,r,id) return {nodeId=id,nodeType='MONSTER'} end
_ExplorationRunQueryLogic.BuildAvailableMoves=function() return {'N1'} end
_DungeonCombatCatalogLogic={ApplyEventEncounterOptions=function(self,encounter,pending)
    assert(pending.eventEncounter~=true,'event combat is outside this collision fixture')
    return encounter
end,BuildDungeonCombatEncounter=function(self,dungeon,kind,seed,grade,theme,monster)
    return {kind=kind,monsterId=monster,monsters={{id=monster,boss=true,maxHp=1000,hp=1000}}}
end}
-- Skill construction is outside this battle-result fixture; fake monsters have no authored loadout.
_BossSkillLoadoutPolicyLogic={ApplyToEncounter=function(self,encounter,kind)
    assert(kind=='HIDDEN_BOSS' or kind=='DIMENSIONAL_BOSS')
    return encounter
end}
_DungeonExplorationRulesLogic={ApplyRunBossTierForGrade=function(self,encounter) return encounter end,
    ApplyThemeAction=function()
        return {ok=failureMode~='THEME',code=failureMode=='THEME' and 'FIXTURE_THEME_FAILED' or 'OK'}
    end}
_HeadlessCombatLogic={RunBattle=function(self,snapshots,encounter,seed)
    table.insert(battleCalls,{kind=encounter.kind,monsterId=encounter.monsterId,seed=seed,
        entryHp=encounter.monsters[1].hp,memberHpBp=snapshots[1].currentHpBp})
    return {winner=battleWinner,partyStates={{characterId=failureMode=='OUTPUT_HP' and 'wrong-id' or snapshots[1].characterId,
        hpBp=battleWinner=='PARTY' and 2500 or 0}},monsterDefeated=battleWinner=='PARTY' and 1 or 0,
        bossMaxHpTotal=1000,bossHpRemaining=battleWinner=='PARTY' and 0 or 700,
        partyDamageDealt=300,partyDamageTaken=100,partyHealing=0,partyPrevented=0,endTick=42,cues={}}
end}
_SettlementRewardSupportLogic={RecordDefeatedMonsterDrops=function() end}
_ExplorationDefeatedMonsterRewardDomainLogic={Record=function() end}
_DungeonExperienceLogic={RecordBoss=function() end}
-- These collision inputs carry no event effects; effect expiry and stat formulas have separate fixtures.
_ExplorationResourceDeltaDomainLogic={BuildEventCombatStatuses=function() return {} end,
    GetEventEffectBp=function() return 0 end,ApplyThemeActionResult=function(_,_,result) return result end}
_ManualExplorationNodeFunctionLedgerSupportLogic={SupportReleaseGlobalNodeFunction=function() end,
    SupportAbortGlobalNodeFunction=function(self,r,p,node,reason)
    table.insert(aborts,reason)
end}
_AutoExplorationTraceLogic={AppendAutoTrace=function() end}
_ManualExplorationPartyDomainLogic={RecordPartyTrace=function() end,FreezeActionGauge=function() end}
function makeParty(id,node)
    return {partyId=id,nodeId=node,state='ACTIVE',sourceKind='GENERATED',commandIndex=2,
        snapshots={{characterId=id..'-member',power=1}},memberHpBp={schemaVersion=2,[id..'-member']=10000},
        hpPercent=100,averageMemberHpPercent=100,supply=100,recoveredResources={schemaVersion=2}}
end
function makeRun()
    failureMode='';battleWinner='MONSTER';battleCalls={};aborts={};security_error_logs={}
    hidden={active=true,defeated=false,nodeId='N0',hp=1000,maxHp=1000,monsterId='hidden-fixture',
        encounterState='AWAKENED',actionGauge=100,actionIndex=0}
    player=makeParty('P01','N2');npc=makeParty('P02','N1')
    run={seed=1,turn=1,elapsedTicks=20,dungeonId='DUN_TEST',dungeonTheme='',dungeonGradeOrder=1,
        state='ACTIVE',stopReason='NONE',playerPartyId='P01',partyOrder={'P02','P01'},
        parties={P01=player,P02=npc},environment={hiddenBoss=hidden},graph={hiddenBossNodeId='N0'}}
end
function collide()
    return _ManualExplorationHiddenBossDomainLogic:ApplyMoveAndResolveCollision(run,hidden,'N0','N1')
end
"""


if __name__ == "__main__":
    unittest.main(verbosity=2)
