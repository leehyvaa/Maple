"""Decision caches must expire before moves, encounters, and later party queries.

Actual authored methods: strategy tick/finish, weighted pathfinding and edge index,
auto simulation step/stop, move/relocation, encounter preparation and score/action
selection. The encounter graph, scalar rules, and scores come from current CSVs.
The earthquake test uses a five-node graph with actual finish, pre-zone closure/restore,
and NPC objective-reuse methods; its idle pending fields stay nil.

Ports isolate scheduler admission, one selected strategy leaf, native catalog/JSON,
command outer validation/gauge debit, sensing/appearance/trace projection, and
encounter action application. This does not execute combat, Maker, or storage.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
p=ROOT / 'RootDesk/MyDesk/Data/Catalogs'
def rows(n):
 with (p/(n+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
scalar={r['ruleId']:int(r['integerValue']) for r in rows('AutoExplorationScalarRuleData') if r['enabled']=='true'}
scores={(r['scoreKind'],r['policyKey'],r['nodeKind'],r['variant']):int(r['integerValue']) for r in rows('AutoExplorationScoreRuleData') if r['enabled']=='true'}
nodes=[r['nodeId'] for r in rows('DungeonGraphNodeData') if r['graphId']=='GRAPH_39_LOWER' and r['enabled']=='true']
edges=[dict(edgeId=e['edgeId'],fromNodeId=e['fromNodeId'],toNodeId=e['toNodeId'],cost=float(e['cost'])) for e in rows('DungeonEdgeData') if e['fromNodeId'] in nodes and e['toNodeId'] in nodes]
adj={n:[] for n in nodes}
for e in edges:adj[e['fromNodeId']].append(e['toNodeId']);adj[e['toNodeId']].append(e['fromNodeId'])
for v in adj.values():v.sort()
graph=dict(graphId='GRAPH_39_LOWER',nodeOrder=nodes,adjacency=adj,edgeOrder=edges,bossNodeId='N21',partyCount=4)

def build_harness():
    h=create_harness(); lua=h.lua
    h.load_class('AutoExplorationPathIndexDomainLogic')
    P=h.load_class('AutoExplorationPathfindingLogic',{'GetNodeIds','EnsureSearchCounts','AddSearchCount','GetRemainingClosureTicks','GetMoveTicks','GetClosureTimeFactor10','GetEntryRiskCost','GetKnownNodeType','GetIndexedEdgeCost','IsIndexedEdgeOpen','ResolveSearchEdgeIndex','SupportRunDijkstraSearch','SupportRunDijkstraSearchLegacy','IsLegalTraversal','DijkstraWeightedForParty','ReadRouteMetricsFromTable','GetBossProximity','GetDiscoveredBossNodeId','GetBossNodeId','IsBossSlotAvailable','HasHeavyInjury','GetBossRecommendedPower','ChooseVacantRetreatNeighbor','GetAvailableNeighbors','ApplyBoldnessToRisk'})
    h.load_class('DeterministicRandomLogic')
    h.load_class('AutoExplorationRouteTableSupportLogic',{'BuildPartyRouteTable','BuildMoveTowardChoice'})
    h.load_class('AutoExplorationPriorityQueueShadowLogic',{'BuildRoute'})
    h.load_class('ExplorationRunQueryLogic',{'GetDiscoveryNodeType','BuildRunEdgeIndex','GetRunNeighbors','IsEdgeClosed','GetNodeForRun','GetEncounterForRun','GetObstacleDefinition','PartyPower','GetBestSense','IsAmbushing','GetRivalSense','GetReconSense','CountActivePartiesAtNode','HasBlockingPartyAtNode','FindOtherPartyAtNode','GetBossNodeId','AreAdjacentForRun'})
    h.load_class('AutoExplorationDecisionLogic',{'TrackInterruptedHop','EnsureAutoStrategyState','TickStrategyPlan','BtVisit','FinishBtTick','ClearDecisionCaches','BuildEncounterSituation','GetNodeEvaluationKind'})
    h.load_class('AutoExplorationTacticsLogic')
    h.load_class('AutoExplorationSimulationLogic',{'SimulateFrozenSnapshotStep','ResolveAutoStop'})
    h.load_class('AutoExplorationEncounterLogic',{'ResolveActingDirective','ResolveAutoEncounter','ChooseEncounterActionDetail','BuildCooperationResponseContext'})
    h.load_class('RivalEncounterPolicyLogic',{'GetDefeatRecoveryHpPercent','IsDefeatRecoveryRequired','GetEncounterDirectiveScores','AddScores','ChooseEncounterActionDetail','SupportScoreEncounterActions','SupportSelectEncounterActionFromScores','BuildCooperationResponseContext','GetAiBoldness','GetBoldnessShift','IsRecklessAiSquad'})
    h.load_class('ManualExplorationCommandDomainLogic',{'ApplyMovePartyCommand'})
    h.load_class('ManualExplorationPartyDomainLogic',{'AfterPartyRelocated','ResolveDepartureTrace'})
    h.load_class('ManualExplorationEncounterDomainLogic',{'PrepareSquadEncounter'})
    lua.globals().scalar=lua.table_from(scalar)
    base={d:{a:scores['ENCOUNTER_BASE',d,a,'DEFAULT'] for a in ('ATTACK','COOPERATE','RETREAT')} for d in ('SAFE','FAST','TREASURE','BOSS')}
    ctx={v:{a:scores['ENCOUNTER_CONTEXT','ANY',a,v] for a in ('ATTACK','COOPERATE','RETREAT')} for v in ('LOW_HP','LOW_SUPPLY','UNILATERAL_DETECTION','BOSS_VERY_CLOSE','TREASURE_FARMING_STAGE0')}
    lua.globals().bases=lua.table_from(base,recursive=True);lua.globals().contexts=lua.table_from(ctx,recursive=True)
    lua.globals().graphTemplate=lua.table_from(graph,recursive=True)
    lua.execute("""
    Environment.IsPublishedPlay=function() return true end
    _UtilLogic.ElapsedSeconds=0
    _AutoExplorationPolicyCatalogLogic={
     GetInteger=function(_,k) assert(scalar[k]~=nil,k);return scalar[k] end,
     ResolveBand=function(_,kind,value) if kind=='CLOSURE_TIME_FACTOR_10' then return value<=40 and 25 or (value<=80 and 15 or 10) end; error(kind) end,
     NormalizeStrategyPlan=function(_,plan)return plan end,
     HasStrategyPlan=function(_,party)return party.strategyPlan~=nil end,
     GetGradeRecommendedPower=function()return 2100 end,
     GetDirective=function(_,d)return {directiveId=d} end,
     GetEncounterDirectiveScores=function(_,d)return copy(bases[d]) end,
     GetEncounterContextAdjustment=function(_,v)return copy(contexts[v]) end,
     GetEncounterActions=function()return {'ATTACK','COOPERATE','RETREAT'} end,
     GetDirectiveForProfile=function()return 'TREASURE' end,
     GetSurvivalDirective=function()return 'SAFE' end}
    _PersonalityPolicyLogic={BuildPartyAdjustedSnapshots=function(_,s)return s end,GetDungeonPartyModifiers=function()return {} end}
    _DungeonExplorationRulesLogic={GetMoveSupplyCost=function()return 1 end,HashDeterministic=function()return 0 end}
    _RivalEncounterPolicyLogic.ResolveActingDirective=function(_,run,p,d)return p.directive end
    _RivalEncounterPolicyLogic.GetKnownRivalNodeId=function()return '' end
    _RivalEncounterPolicyLogic.EstimateLegalWin=function()return {known=false} end
    _DimensionalInvasionDomainLogic={IsEroded=function()return false end}
    -- Danger-sense skulls are off in these route fixtures (type-based entry risk);
    -- ai_sense_temperament_regression.py runs the authored skull read and temperament.
    _ExplorationDangerSensePolicyLogic={ReadNodeSkulls=function()return -1 end}
    _ManualExplorationEnvironmentDomainLogic={ResolveMoveDestination=function(_,r,p,n)return n end}
    _ExplorationResourceDeltaDomainLogic={ApplyThemeActionResult=function(self,p,r) if type(r)=='table' and r.supplyAfter~=nil then self:SetSupply(p,r.supplyAfter) end return r end,SetSupply=function(_,p,v)p.supply=v end}
    _AutoExplorationPartyIdentityLogic={TreatAsPlayerParty=function(_,r,p)return p.partyId==r.playerPartyId end}
    _ManualExplorationPartyDomainLogic.RecordPartyTrace=function()end
    -- Departure dispatch is actual code; trace persistence remains the existing trace port.
    -- exploration_journal_regression.py exercises the real writers, scans, and lifetime projection.
    _ManualExplorationPartyDomainLogic.RecordPartyTraceAt=function()end
    -- These route-only fixtures earn no loot. The cargo boundary is a checked no-op port;
    -- live_auto_bag_rewards_regression.py owns materialization/storage assertions.
    _ManualProgressionCargoSupportLogic={MaterializeAutomaticRewards=function(_,run,party)
     assert((party.rewardEligibleMonsterKills or 0)==0 and (party.pendingEquipmentRewardRolls or 0)==0)
     return {ok=true,mutated=false}
    end}
    _ManualExplorationPartyDomainLogic.ResolveArrivalTraceIntel=function()end
    _ManualExplorationPartyDomainLogic.RefreshProximityIntelAfterRelocation=function()end
    _ManualExplorationEncounterDomainLogic.BuildSquadEncounterIntel=function()return {} end
    _ManualExplorationEncounterDomainLogic.ResolveEncounterChoice=function(_,r,p,action)
     r.observedAction=action;p.pendingEncounter={kind='NONE'};return 'NONE'
    end
    _RivalEncounterPolicyLogic.CanSenseAdjacentRival=function()return true end
    _AppearanceCodeLogic={EnsureCode=function()return '' end,Decode=function()return {} end}
    _AvatarEquipmentAppearanceLogic={BuildWithWeaponTemplate=function()return {} end,BuildWithEquipment=function()return {} end}
    _CombatSpatialCatalogLogic={ GetDeploymentRules=function() return authoredCombatDeployment end,GetInteger=function()return 1000 end}
    _AutoExplorationTraceLogic={AttachDecisionContext=function(_,r,p,c)return c end,AppendAutoTrace=function()end,AppendAutoDecisionTrace=function()end,
     AppendAutoEncounterTrace=function(_,r,p,o,detail,stop)r.observedDetail=detail end}
    _ExplorationRunVersionLogic={}
    _ManualExplorationSimulationDomainLogic={SelectNextActingParty=function(_,r)return r.parties.P end}
    _AutoExplorationSimulationLogic.BuildSchedulerProgressSignature=function()return '' end
    _AutoExplorationSimulationLogic.BuildAutoStepProgressResult=function()return {ok=true,shouldContinue=true} end
    _AutoExplorationSimulationLogic.IsAutoSimulationHardFailure=function()return false end
    _AutoExplorationDecisionLogic.BuildLegalIntelView=function()return {} end
    -- Observed node cooldown memory and the ready-node revisit are covered by auto_explore_policy_regression.py.
    _ManualExplorationNodeFunctionLedgerSupportLogic={GetNodeFunctionStatus=function()return {applicable=false} end}
    _AutoExplorationDecisionLogic.RememberObservedNodeFunction=function()end
    _AutoExplorationDecisionLogic.BtRevisitReadyNode=function()return nil end
    -- Route-cache fixtures keep a healthy, supplied squad far from closure;
    -- forced-survival policy is covered by auto_exploration_policy_regression.py.
    _AutoExplorationDecisionLogic.GetForcedSurvivalTarget=function(_,r,p)
     assert(p.supply>=99 and p.hpPercent==100 and r.environment.collapseTick-r.elapsedTicks>100)
     return {forced=false,reason='NONE'}
    end
    -- Encounter scoring now reads the non-recursive shelter prelude. This fixture has
    -- no discovered port and keeps the same healthy/supplied assertions on that port.
    _AutoExplorationDecisionLogic.GetForcedShelterTarget=_AutoExplorationDecisionLogic.GetForcedSurvivalTarget
    local actualSearch=_AutoExplorationPathfindingLogic.SupportRunDijkstraSearch
    pathSearchCount=0
    _AutoExplorationPathfindingLogic.SupportRunDijkstraSearch=function(self,...)
     pathSearchCount=pathSearchCount+1;return actualSearch(self,...)
    end
    _AutoExplorationDecisionLogic.BtForcedSurvival=function(_,r,p,plan)
     local m=_AutoExplorationPathfindingLogic:ReadRouteMetricsFromTable(r.cachedOwnRoutes,p.nodeId,'N21')
     assert(m.ok and m.edgeCount==3,'fixture must start three edges away')
     local before=pathSearchCount
     local proximity=_AutoExplorationPathfindingLogic:GetBossProximity(r,p)
     assert(proximity.path.edgeCount==3 and pathSearchCount==before,
      'queries within one strategy tick must reuse its route table')
     r.probeReuseVerified=true
     if r.probeWait then return {status='SUCCESS',command='WAIT',reason='PROBE_WAIT'} end
     return {status='SUCCESS',command='MOVE_PARTY',nodeId=m.nextNodeId,targetNodeId='N21',reason='PROBE_SELECTED_MOVE'}
    end
    _ManualExplorationCommandDomainLogic.ApplyCommandForAutoSimulation=function(self,r,id,command,arg)
     assert(command=='MOVE_PARTY');local p=r.parties[id];p.actionGauge=0
     return {ok=true,stopReason=self:ApplyMovePartyCommand(r,p,arg,100,'N21')}
    end
    function newRun()
     local r={graph=copy(graphTemplate),autoMode=true,playerPartyId='P',partyOrder={'P','R','I1','I2'},
      parties={},frozenNodeLayout={},frozenEncounterLayout={},environment={closedEdges={},portsUsed={},collapseTick=1000,
      bossHp=1000,bossMaxHp=1000,bossSession={durationTicks=10,participantOrder={},maxParties=3}},
      dungeonGrade='LOWER',dungeonTheme='',elapsedTicks=10,turn=1,seed=1,state='ACTIVE',nodeStates={},resourceStages={}}
     for _,n in ipairs(r.graph.nodeOrder)do r.frozenNodeLayout[n]={nodeType=n=='N21' and 'BOSS' or 'REST'}end
     for _,id in ipairs(r.partyOrder)do
      local p={partyId=id,nodeId='N17',lastNodeId='N17',state=(id=='P' or id=='R') and 'ACTIVE' or 'FINISHED_ESCAPE',
       supply=100,mobility=100,actionGauge=100,hpPercent=100,snapshots={{power=2100,stats={sense=50}}},
       trace=0,allianceId='',discoveredNodeTypes={},visited={},directive='TREASURE',strategyPlan={strategyId='TREASURE'},pendingEncounter={kind='NONE'}}
      for _,n in ipairs(r.graph.nodeOrder)do p.visited[n]=true;p.discoveredNodeTypes[n]=r.frozenNodeLayout[n].nodeType end
      r.parties[id]=p
     end
     local m=_AutoExplorationPathfindingLogic:DijkstraWeightedForParty(r,r.parties.P,'N17','N21')
     assert(m.edgeCount==3);r.parties.R.nodeId=m.nextNodeId
     return r
    end
    """)
    return h


class AutoDecisionCacheRegression(unittest.TestCase):
    def setUp(self):
        self.h = build_harness()

    def test_moved_party_pending_encounter_uses_current_boss_distance(self):
        self.h.lua.execute("""
        local r=newRun();local p=r.parties.P
        local s={playerMoveCount=0,rivalMoveCount=0,encounterCount=0,cooperationCount=0}
        local first=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(r,s,'TREASURE','D')
        assert(first.ok and p.nodeId=='N34' and p.pendingEncounter.kind=='SQUAD')
        assert(r.probeReuseVerified and r.searchCounts.ownRouteTables==1)
        local second=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(r,s,'TREASURE','D')
        assert(second.ok and s.encounterCount==1)
        assert(r.observedDetail.bossVeryClose==true, 'moved party retained old three-edge boss distance')
        -- The player's automatic squad cannot cooperate while that feature is gated. The current boss
        -- distance must still affect scores; among eligible actions RETREAT wins over ATTACK.
        assert(r.observedAction=='RETREAT', 'moved party chose '..tostring(r.observedAction))
        assert(r.observedDetail.weights.COOPERATE==nil)
        assert(r.observedDetail.scores.ATTACK==0 and r.observedDetail.scores.COOPERATE==20
            and r.observedDetail.scores.RETREAT==15, 'encounter lost current boss-proximity adjustment')
        local current=_AutoExplorationPathfindingLogic:GetBossProximity(r,p)
        assert(current.path.edgeCount==2 and current.veryClose)
        """)

    def test_arrival_prepares_other_party_with_its_current_route(self):
        self.h.lua.execute("""
        local r=newRun();local p=r.parties.P;local other=r.parties.R
        assert(p.nodeId=='N17' and other.nodeId=='N34')
        local s={playerMoveCount=0,rivalMoveCount=0,encounterCount=0,cooperationCount=0}
        local first=_AutoExplorationSimulationLogic:SimulateFrozenSnapshotStep(r,s,'TREASURE','D')
        assert(first.ok and p.pendingEncounter.kind=='SQUAD')
        assert(p.pendingEncounter.otherPartyId=='R')
        assert(p.pendingEncounter.rivalChoice=='COOPERATE',
            'arrival froze other party choice from acting party route: '..tostring(p.pendingEncounter.rivalChoice))
        local context=_AutoExplorationEncounterLogic:BuildCooperationResponseContext(r,p,other,'TREASURE')
        assert(context.scores.ATTACK==0 and context.scores.COOPERATE==20 and context.scores.RETREAT==15,
            'cooperation responder reused previous decision routes')
        """)

    def test_wait_reuses_routes_inside_tick_and_releases_all_decision_caches(self):
        self.h.lua.execute("""
        local r=newRun();r.probeWait=true;local p=r.parties.P
        -- These legacy fields also share the existing cleanup helper's lifetime.
        r.cachedDecisionRisk=77;r.cachedOuterHopByNode={N17=99};r.cachedEscapeIndex={eta={N17=99}}
        local searchesBefore=pathSearchCount
        local choice=_AutoExplorationDecisionLogic:TickStrategyPlan(r,p)
        assert(choice.command=='WAIT' and p.autoStrategyState.lastCommand=='WAIT')
        assert(r.probeReuseVerified and pathSearchCount==searchesBefore+1,
            'one tick rebuilt a shared route more than once')
        assert(r.searchCounts.ownRouteTables==1 and r.searchCounts.perCandidateFullSearch==0)
        assert(r.legalPathParty==nil)
        for _,key in ipairs({'cachedEdgeIndex','cachedOwnRoutes','cachedDecisionRisk',
            'cachedOuterHopByNode','cachedEscapeIndex'})do
            assert(r[key]==nil, 'completed WAIT retained '..key)
        end
        -- One later query must read the new party state rather than the finished tick.
        p.nodeId='N34';p.actionGauge=0
        local current=_AutoExplorationPathfindingLogic:GetBossProximity(r,p)
        assert(current.path.edgeCount==2 and current.veryClose)
        assert(pathSearchCount==searchesBefore+2)
        """)

    def test_npc_objective_reuse_reads_closed_and_restored_edges_after_finish(self):
        # Keep the dynamic-edge fixture independent of the encounter-only ports above.
        h = create_harness()
        h.load_class('AutoExplorationPathIndexDomainLogic')
        for name, methods in {
            'AutoExplorationDecisionLogic': {'FinishBtTick', 'ClearDecisionCaches'},
            'ExplorationRunQueryLogic': {'BuildRunEdgeIndex', 'GetRunNeighbors',
                'BuildAvailableMoves', 'IsAvailableMove', 'IsEdgeClosed'},
            'AutoExplorationPathfindingLogic': {'DijkstraFirstStepForRun',
                'ResolveSearchEdgeIndex', 'IsIndexedEdgeOpen', 'IsLegalTraversal',
                'GetNodeIds', 'HasHeavyInjury'},
            'ManualExplorationEnvironmentDomainLogic': {'IsEarthquakeActive', 'UpdateEarthquake'},
            'ManualExplorationSimulationDomainLogic': {'SupportTryReuseNpcStrategyObjective',
                'SupportResolveNpcMoveStep', 'SupportClearNpcStrategyObjective'},
        }.items():
            h.load_class(name, methods)
        h.lua.globals()._AutoExplorationPolicyCatalogLogic = h.lua.table_from({
            'GetInteger': lambda _, key: scalar[key]})
        h.lua.execute("""
        function newDynamicRun()
            local r={seed=1,turn=10,elapsedTicks=10,graph={nodeOrder={'A','B','C','D','E'},
                adjacency={A={'B','C'},B={'A','E'},C={'A','D'},D={'C','E'},E={'B','D'}},
                edgeOrder={
                    {edgeId='AB',fromNodeId='A',toNodeId='B',closeable=true,cost=1},
                    {edgeId='BE',fromNodeId='B',toNodeId='E',closeable=true,cost=1},
                    {edgeId='AC',fromNodeId='A',toNodeId='C',closeable=true,cost=1},
                    {edgeId='CD',fromNodeId='C',toNodeId='D',closeable=true,cost=1},
                    {edgeId='DE',fromNodeId='D',toNodeId='E',closeable=true,cost=1}}},
                environment={closedEdges={schemaVersion=1},
                    gimmicks={earthquake={edgeIds={'BE'},durationTicks=1}}}}
            local npc={partyId='P02',state='ACTIVE',nodeId='A',supply=100,
                exhaustionCount=0,snapshots={},autoStrategyState={btVisits=1}}
            return r,npc
        end
        -- Quakes became collapsing node zones (2026-10-24); a temporary B-E close is the shape a pre-zone
        -- save still carries, and what this test needs to change one edge under a cached index.
        function closeBE(r)
            r.environment.earthquakeState={schemaVersion=3,cycle=1,activeEdgeId='BE',restoreTick=11,
                overrides={schemaVersion=1,BE=true},restoreTicks={schemaVersion=1,BE=11}}
            return true
        end
        """)
        for reopens in (False, True):
            with self.subTest(change='restore' if reopens else 'close'):
                h.lua.globals().quakeReopens = reopens
                h.lua.execute("""
                local r,npc=newDynamicRun()
                local query=_ExplorationRunQueryLogic
                local environment=_ManualExplorationEnvironmentDomainLogic
                local simulation=_ManualExplorationSimulationDomainLogic
                if quakeReopens then assert(closeBE(r)) end
                r.cachedEdgeIndex=query:BuildRunEdgeIndex(r)
                local before=_AutoExplorationPathfindingLogic:DijkstraFirstStepForRun(r,'A','E')
                assert(before.ok and before.nextNodeId==(quakeReopens and 'C' or 'B'),
                    'dynamic fixture must start on the expected open route')
                r.legalPathParty=npc
                _AutoExplorationDecisionLogic:FinishBtTick(r,npc,{strategyId='TREASURE_HUNTER'},
                    {command='MOVE_PARTY',nodeId=before.nextNodeId,targetNodeId='E',reason='BT_OBJECTIVE'})
                assert(r.legalPathParty==nil and npc.autoStrategyState.currentObjectiveNodeId=='E',
                    'finishing one decision must preserve the strategic objective')
                if quakeReopens then
                    r.elapsedTicks=11
                    environment:UpdateEarthquake(r)
                    assert(not query:IsEdgeClosed(r,'B','E'))
                else
                    assert(closeBE(r))
                    assert(query:IsEdgeClosed(r,'B','E'))
                end
                -- A-B remains a legal first edge even when the later B-E edge closes.
                assert(query:IsAvailableMove(r,'A','B') and query:IsAvailableMove(r,'A','C'))
                assert(npc.pendingEncounter==nil and npc.pendingActivity==nil)
                local reused=simulation:SupportTryReuseNpcStrategyObjective(r,npc)
                local expected=quakeReopens and 'B' or 'C'
                assert(reused.ok and reused.nextNodeId==expected,
                    'NPC objective reused stale edge index: expected '..expected..', got '..tostring(reused.nextNodeId))
                assert(reused.targetNodeId=='E' and npc.autoStrategyState.currentObjectiveNodeId=='E')
                """)


class AutoFrontierRoutingRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('AutoExplorationDecisionLogic', {'BtExploreFrontier'})
        self.h.load_class('AutoExplorationPathfindingLogic',
                          {'GetAvailableNeighbors', 'FindVisitedFrontierRoute', 'IsKnownLiveBossNode'})
        self.h.load_class('ExplorationRunQueryLogic', {'GetRunNeighbors', 'IsEdgeClosed'})
        self.h.lua.execute('''
            decision=_AutoExplorationDecisionLogic
            decision.Tuning={centerBonus=1}
            run={coarseCenterNodeId='',environment={closedEdges={}},graph={
                adjacency={A={'B','C'},B={'A'},C={'A','D'},D={'C'}},
                edgeOrder={{edgeId='AB',fromNodeId='A',toNodeId='B'},
                    {edgeId='AC',fromNodeId='A',toNodeId='C'},
                    {edgeId='CD',fromNodeId='C',toNodeId='D'}}}}
            party={nodeId='A',visited={A=true,B=true,C=true},autoStrategyState={}}
            plan={strategyId='TREASURE_HUNTER'}
        ''')

    def test_visited_junction_returns_to_unexplored_branch_instead_of_oscillating(self):
        self.h.lua.execute('''
            party.nodeId='B'
            local route={party.nodeId}
            for i=1,3 do
                local choice=decision:BtExploreFrontier(run,party,plan)
                assert(choice and choice.command=='MOVE_PARTY' and choice.reason=='EXPLORE_FRONTIER')
                if i<3 then assert(choice.targetNodeId=='C', 'only a known junction is remembered') end
                party.nodeId=choice.argument
                party.visited[party.nodeId]=true
                table.insert(route,party.nodeId)
            end
            assert(table.concat(route,',')=='B,A,C,D' and party.visited.D)
        ''')

    def test_adjacent_unvisited_priority_still_beats_a_visited_center(self):
        self.h.lua.execute('''
            party.visited.B=nil;run.coarseCenterNodeId='C';decision.Tuning.centerBonus=100
            local choice=decision:BtExploreFrontier(run,party,plan)
            assert(choice.argument=='B' and choice.targetNodeId==nil)
        ''')

    def test_backtracking_never_reads_unvisited_corridors_or_mutates_run_state(self):
        self.h.lua.execute('''
            local query=_ExplorationRunQueryLogic.GetRunNeighbors
            _ExplorationRunQueryLogic.GetRunNeighbors=function(self,r,node)
                assert(party.visited[node]==true, 'hidden corridor read: '..node)
                return query(self,r,node)
            end
            local before=_HttpService:JSONEncode(run)
            local first=decision:BtExploreFrontier(run,party,plan)
            assert(first.argument=='C' and first.targetNodeId=='C')
            assert(_HttpService:JSONEncode(run)==before)
            run.graph.adjacency.D={'SECRET_ONE','SECRET_TWO'}
            local second=decision:BtExploreFrontier(run,party,plan)
            assert(second.argument==first.argument and second.targetNodeId==first.targetNodeId)
            assert(party.autoStrategyState.currentObjectiveNodeId==nil)
        ''')

    def test_closed_corridor_and_earthquake_reopening_use_current_edges(self):
        self.h.lua.execute('''
            run.environment.closedEdges.AC=true
            local closed=decision:BtExploreFrontier(run,party,plan)
            assert(closed==nil, 'the only way to D is closed: nothing unexplored is reachable')
            run.environment.earthquakeState={overrides={AC=false}}
            local reopened=decision:BtExploreFrontier(run,party,plan)
            assert(reopened.argument=='C' and reopened.targetNodeId=='C')
            assert(run.environment.closedEdges.AC==true, 'routing cannot edit closures')
        ''')

    def test_equal_distance_uses_stable_hops_without_sorting_authored_adjacency(self):
        self.h.lua.execute('''
            run.graph.adjacency.A={'C','B'}
            run.graph.adjacency.B={'E','A'}
            run.graph.adjacency.E={'B'}
            table.insert(run.graph.edgeOrder,{edgeId='BE',fromNodeId='B',toNodeId='E'})
            local choice=decision:BtExploreFrontier(run,party,plan)
            assert(choice.argument=='B' and choice.targetNodeId=='B')
            assert(run.graph.adjacency.A[1]=='C' and run.graph.adjacency.B[1]=='E')
        ''')

    def test_fully_explored_or_isolated_graph_yields_instead_of_pacing(self):
        # 2026-10-16: no unexplored ground left means the caller revisits a ready node or camps.
        self.h.lua.execute('''
            party.visited.D=true
            assert(not _AutoExplorationPathfindingLogic:FindVisitedFrontierRoute(run,party).ok)
            assert(decision:BtExploreFrontier(run,party,plan)==nil)
            run.environment.closedEdges={AB=true,AC=true}
            assert(decision:BtExploreFrontier(run,party,plan)==nil)
        ''')

    def test_sighted_live_boss_is_not_an_exploration_target(self):
        self.h.lua.execute('''
            party.visited.B=nil;party.discoveredNodeTypes={B='BOSS'}
            local choice=decision:BtExploreFrontier(run,party,plan)
            assert(choice.argument=='C' and choice.targetNodeId=='C', 'boss skipped, D reached through C')
            run.environment.centralGateOpen=true
            assert(decision:BtExploreFrontier(run,party,plan).argument=='B', 'an open central gate is fair ground')
        ''')


class AutoMovementChoiceRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('AutoExplorationDecisionLogic', {'BtMoveToward'})
        self.h.load_class('AutoTreasureHunterStrategyLogic', {'MoveToward'})
        self.h.load_class('AutoExplorationRouteTableSupportLogic', {'BuildMoveTowardChoice'})
        self.h.lua.execute('''
            run={cachedOwnRoutes={distance={D=10}}};party={nodeId='A'}
            reads,searches,counts=0,0,0
            pathResult={ok=true,nextNodeId='C'}
            _AutoExplorationPathfindingLogic={
                ReadRouteMetricsFromTable=function(_,routes,start,target)
                    assert(routes==run.cachedOwnRoutes and start=='A' and target=='D')
                    reads=reads+1;return pathResult end,
                DijkstraWeightedForParty=function(_,r,p,start,target)
                    assert(r==run and p==party and start=='A' and target=='D')
                    searches=searches+1;return pathResult end,
                AddSearchCount=function(_,r,key,amount)
                    assert(r==run and key=='perCandidateFullSearch' and amount==1)
                    counts=counts+amount end}
            function both(target)
                return {_AutoExplorationDecisionLogic:BtMoveToward(run,party,target,'FIXTURE'),
                    _AutoTreasureHunterStrategyLogic:MoveToward(run,party,target,'FIXTURE')}
            end
            function assertChoices()
                local choices=both('D');assert(#choices==2)
                for _,choice in ipairs(choices) do
                    assert(choice.status=='RUNNING' and choice.command=='MOVE_PARTY')
                    assert(choice.argument=='C' and choice.nodeId=='C'
                        and choice.targetNodeId=='D' and choice.reason=='FIXTURE')
                end
            end
        ''')

    def test_both_strategies_reuse_routes_and_keep_the_same_command_contract(self):
        self.h.lua.execute('assertChoices();assert(reads==2 and searches==0 and counts==0)')

    def test_both_strategies_search_once_each_when_cache_is_absent(self):
        self.h.lua.execute('run.cachedOwnRoutes=nil;assertChoices();assert(reads==0 and searches==2 and counts==2)')

    def test_invalid_or_unreachable_targets_never_emit_a_move(self):
        self.h.lua.execute('''
            assert(next(both(nil))==nil and next(both(''))==nil and next(both('A'))==nil)
            assert(reads==0 and searches==0 and counts==0)
            for _,result in ipairs({{ok=false},{ok=true},{ok=true,nextNodeId=''}}) do
                pathResult=result
                assert(next(both('D'))==nil)
            end
            assert(reads==6 and searches==0 and counts==0, 'an unreachable cached target is authoritative')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
