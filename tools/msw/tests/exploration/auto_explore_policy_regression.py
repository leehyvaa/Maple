"""Auto AI explores instead of circling (2026-10-16).
Boss-sight seeking for BOSS/BALANCE, the balance boss gate, and the ready-node revisit that replaced the
RANDOM/rest circuit. Executes authored mLua with explicit ports; no Maker or live storage."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class AutoExplorePolicyRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('AutoExplorationDecisionLogic', {
            'BtSeekBossVision', 'BtBalance', 'BtRecheckBoss', 'RememberBossSighting', 'BtRevisitReadyNode',
            'IsRevisitKind', 'RememberObservedNodeFunction'})
        # The real "!" predicate the manual map shares (2026-10-22); its status read stays a port below.
        self.h.load_class('ManualExplorationNodeFunctionLedgerSupportLogic', {'IsArrivalReady'})
        self.h.lua.execute('''
            decision=_AutoExplorationDecisionLogic
            Environment={IsPublishedPlay=function() return true end}
            adj={A={'B','C'},B={'A','D'},C={'A','E'},D={'B','X'},E={'C'},X={'D'}}
            coords={A={x=0,y=0},B={x=1,y=0},C={x=-1,y=0},D={x=2,y=0},E={x=-2,y=0},X={x=3,y=0}}
            powerBp=10000; safeGate=true; engagedNow=false
            tuning={BALANCE_BOSS_STRONG_POWER_BP=14000,BALANCE_BOSS_RECHECK_TICKS=30}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function(_,k) return assert(tuning[k],k) end}
            _AutoExplorationPathfindingLogic={
                GetAvailableNeighbors=function(_,_,id) local t={} for _,v in ipairs(adj[id] or {}) do table.insert(t,v) end return t end,
                IsKnownLiveBossNode=function(_,_,p,id) return p.discoveredNodeTypes[id]=='BOSS' end,
                GetDiscoveredBossNodeId=function(_,p)
                    for k,v in pairs(p.discoveredNodeTypes) do if v=='BOSS' then return k end end return '' end,
                GetBossProximity=function() return {powerRatioBp=powerBp,safeToChallenge=safeGate} end,
                ReadRouteMetricsFromTable=function(_,t,_,to)
                    local c=t.distance[to]; if c then return {ok=true,cost=c} end return {ok=false} end}
            _ExplorationRunQueryLogic={GetNodeForRun=function(_,_,id) return coords[id] end,
                HasRandomNodes=function() return true end,
                GetRunNeighbors=function(_,_,id) return adj[id] or {} end,
                AreAdjacentForRun=function(_,_,a,b) for _,v in ipairs(adj[a] or {}) do if v==b then return true end end return false end}
            _PlayerRunStateClientProjectionSupportLogic={IsBossEngagedForProjection=function() return engagedNow end}
            seat={}
            _ManualExplorationNodeFunctionLedgerSupportLogic.GetNodeFunctionStatus=function(_,_,_,id)
                return seat[id] or {applicable=true,available=true} end
            _HiddenBossAltarDomainLogic={OfferingState=function() return {flowerEnabled=false,crystalEnabled=false} end}
            moves={}
            decision.BtMoveToward=function(_,_,_,target,reason) table.insert(moves,target)
                return {command='MOVE_PARTY',argument=target,reason=reason} end
            decision.BtOverlayPursuit=function() return nil end
            run={coarseCenterNodeId='X',elapsedTicks=10,environment={}}
            party={nodeId='A',visited={A=true},discoveredNodeTypes={},
                autoStrategyState={circuit={observedReadyTickByNode={}}}}
        ''')

    def test_boss_seek_heads_for_the_centre_through_known_ground(self):
        self.h.lua.execute('''
            local first=decision:BtSeekBossVision(run,party,'BOSS_SEEK')
            assert(first.command=='MOVE_PARTY' and first.argument=='B' and first.reason=='BOSS_SEEK',
                'adjacent unvisited node nearest the centre')
            party.nodeId='C'; party.visited.B=true; party.visited.C=true
            decision:BtSeekBossVision(run,party,'BOSS_SEEK')
            assert(moves[1]=='B', 'walk back to the junction that opens toward the centre, not into E')
        ''')

    def test_balance_seeks_boss_sight_first(self):
        self.h.lua.execute('''
            local seek=decision:BtBalance(run,party,{strategyId='BALANCE'})
            assert(seek.argument=='B' and seek.reason=='BALANCE_BOSS_SEEK')
        ''')

    def test_strong_balance_challenges_a_full_hp_boss(self):
        self.h.lua.execute('''
            party.nodeId='D'; party.visited.B=true; party.visited.D=true; party.discoveredNodeTypes.X='BOSS'
            run.environment={bossHp=1000,bossMaxHp=1000}
            decision:RememberBossSighting(run,party)
            powerBp=14000
            local challenge=decision:BtBalance(run,party,{strategyId='BALANCE'})
            assert(challenge.argument=='X' and challenge.reason=='BALANCE_BOSS_CHALLENGE_STRONG')
            safeGate=false; moves={}
            assert(decision:BtBalance(run,party,{strategyId='BALANCE'})==nil and #moves==0,
                'the boss safety gates (slot, time, supply, HP) still apply')
        ''')

    def test_weaker_balance_passes_a_full_hp_boss_and_waits_for_an_opening(self):
        self.h.lua.execute('''
            party.nodeId='D'; party.visited.B=true; party.visited.D=true; party.discoveredNodeTypes.X='BOSS'
            run.environment={bossHp=1000,bossMaxHp=1000}
            powerBp=13999
            decision:RememberBossSighting(run,party)
            local s=party.autoStrategyState.bossSighting
            assert(s.nodeId=='X' and s.tick==10 and s.wounded==false and s.engaged==false)
            assert(decision:BtBalance(run,party,{strategyId='BALANCE'})==nil and #moves==0,
                'full HP and nobody fighting: mark the boss and keep exploring')
            -- Someone wounds the boss out of view: the stale full-HP sighting keeps the squad away.
            party.nodeId='A'; run.environment.bossHp=600
            decision:RememberBossSighting(run,party)
            assert(party.autoStrategyState.bossSighting.wounded==false, 'HP is read only next to the boss')
            assert(decision:BtBalance(run,party,{strategyId='BALANCE'})==nil and #moves==0)
            -- Thirty ticks after the sighting it walks back next to the boss to look again.
            run.elapsedTicks=40; run.cachedOwnRoutes={distance={B=1,D=2}}
            local recheck=decision:BtBalance(run,party,{strategyId='BALANCE'})
            assert(recheck.argument=='D' and recheck.reason=='BALANCE_BOSS_RECHECK')
            party.nodeId='D'
            decision:RememberBossSighting(run,party)
            assert(party.autoStrategyState.bossSighting.wounded==true)
            local opened=decision:BtBalance(run,party,{strategyId='BALANCE'})
            assert(opened.argument=='X' and opened.reason=='BALANCE_BOSS_CHALLENGE_OPENED')
        ''')

    def test_weaker_balance_joins_a_boss_already_being_fought(self):
        self.h.lua.execute('''
            party.nodeId='D'; party.visited.B=true; party.visited.D=true; party.discoveredNodeTypes.X='BOSS'
            run.environment={bossHp=1000,bossMaxHp=1000}
            powerBp=9000; engagedNow=true
            decision:RememberBossSighting(run,party)
            local opened=decision:BtBalance(run,party,{strategyId='BALANCE'})
            assert(opened.argument=='X' and opened.reason=='BALANCE_BOSS_CHALLENGE_OPENED')
            run.environment.invasionActive=true; run.elapsedTicks=99
            decision:RememberBossSighting(run,party)
            assert(party.autoStrategyState.bossSighting.tick==10, 'a withdrawn boss is not observed')
        ''')

    def test_revisit_walks_to_a_ready_node_and_never_waits_on_a_cooling_one(self):
        self.h.lua.execute('''
            party.visited={A=true,B=true,C=true,E=true}
            party.discoveredNodeTypes={A='RANDOM',B='RANDOM',C='RANDOM',E='RANDOM'}
            run.cachedOwnRoutes={distance={B=1,C=1,E=2}}
            seat.B={applicable=true,available=false}
            local observed=party.autoStrategyState.circuit.observedReadyTickByNode
            observed.E=50
            local plan={strategyId='MONSTER_HUNT'}
            assert(decision:BtRevisitReadyNode(run,party,plan).argument=='C', 'cooling neighbour B skipped')
            seat.C={applicable=true,available=false}
            assert(decision:BtRevisitReadyNode(run,party,plan)==nil, 'nothing ready: caller camps')
            observed.E=-1
            assert(decision:BtRevisitReadyNode(run,party,plan)==nil, 'a spent node is never revisited')
            observed.E=5
            assert(decision:BtRevisitReadyNode(run,party,plan).argument=='E', 'remembered cooldown has passed')
        ''')

    def test_observed_cooldown_memory_marks_spent_nodes(self):
        self.h.lua.execute('''
            local observed=party.autoStrategyState.circuit.observedReadyTickByNode
            decision:RememberObservedNodeFunction(party,'B',{applicable=true,readyTick=40})
            decision:RememberObservedNodeFunction(party,'C',{applicable=true,permanentlyUnavailable=true})
            decision:RememberObservedNodeFunction(party,'D',{applicable=false})
            assert(observed.B==40 and observed.C==-1 and observed.D==nil)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
