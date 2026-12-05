"""NPC normalization preserves decisions before the shared command transaction.

Executes authored strategy tick/forced survival/encounter overlay/trace ambush decisions,
NPC step/normalizer, command preconditions/copy/commit/trace/terminal dispatch.
Reuses the data-backed graph fixture from the decision-cache regression.
Ports isolate catalogs/native JSON, scheduler gauge admission, environment ticks,
HP/schema services, encounter resolution, and rest effects. Maker verification is
separate; these tests do not claim real combat or persistent reward delivery.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from auto_decision_cache_regression import build_harness as build_cache_harness, scores


def build_harness():
    h = build_cache_harness()
    methods = {
        'AutoExplorationPathfindingLogic': {
            'FindNearestEscapeRoute', 'GetKnownEscapeNodes', 'DijkstraFirstStepForRun',
            'FindVisitedFrontierRoute', 'IsKnownLiveBossNode'},
        'AutoExplorationDecisionLogic': {
            'GetForcedSurvivalTarget', 'BtForcedSurvival', 'BtMoveToward',
            'FindShelterRoute', 'BtDefeatRecovery', 'ChooseAltarGoal',
            'ChooseNextNode', 'BtPartyListOverlays', 'BtFootprintTactics',
            'BtKeepMoving', 'FindOpenNeighborStep', 'ShelterCommand', 'BtExploreFrontier', 'BtNearestKnownRest'},
        'ExplorationRunQueryLogic': {
            'AreAdjacentForRun', 'IsAvailableMove', 'BuildAvailableMoves',
            'IsPlayerTerminalForSettlement', 'GetDiscoveryNodeType'},
        'ExplorationRunVersionLogic': {'IsRivalSymmetryEnabled'},
        'ManualExplorationRunDomainLogic': {
            'BuildInitialPartyState', 'EnsureRunPartySchema', 'EnsureGraphSchema'},
        'ManualExplorationCommandDomainLogic': {
            'GetCommandAllowList', 'ValidateApplyCommandPreconditions',
            'ResolvePendingActivityGateCode', 'ExecuteApplyCommandAction',
            'SupportExecuteEncounterChoice', 'ApplyCommand', 'SupportApplyCommandCore',
            'AppendTrace', 'Failure', 'ReplaceTableContents'},
        'ManualExplorationSimulationDomainLogic': {
            'SupportAdvanceNpcPartyStep', 'SupportClearNpcStrategyObjective',
            'SupportResolveNpcMoveStep', 'SupportTryReuseNpcStrategyObjective',
            'SupportNormalizeNpcStrategyDecision', 'SupportNpcKeepMovingCommand', 'SupportResolveNpcStopReason',
            'TryResolveDeferredNodeFunctionIfReady'},
        'ManualExplorationEnvironmentDomainLogic': {'GetPortClockState', 'ResolveMoveDestination'},
        # The graph-only fixture predates carried-item runs. Execute the authored compatibility
        # guard instead of replacing the new shared reward boundary with an unconditional stub.
        'ManualProgressionCargoSupportLogic': {'CreateRecoveredItems', 'MaterializeAutomaticRewards'},
    }
    for name, selected in methods.items():
        old = h.classes.pop(name, None)
        current = h.load_class(name, selected)
        if old is not None:
            for key, value in old.items():
                if current[key] is None:
                    current[key] = value
    h.lua.globals().fallbackTicks = scores['ESCAPE_FALLBACK_TICKS', 'ANY', 'LOWER', 'DEFAULT']
    h.lua.execute("""
    _AutoExplorationPolicyCatalogLogic.GetEscapeFallbackTicks=function() return fallbackTicks end
    _AsyncSnapshotLogic={CopyValue=function(_,v) return copy(v) end}
    _ExplorationPartyHpDomainLogic={
        BuildFullMemberHpMap=function() return {ok=true,memberHpBp={}} end,
        EnsurePartyHp=function() return {ok=true} end}
    _ManualRewardSummaryDomainLogic={
        CreateRecoveredResources=function() return {} end,
        CaptureParty=function(_,p) return copy(p) end}
    _ExplorationCombatDefeatDomainLogic={EnsureCombatDefeatPolicy=function()
        return {ok=true,policy={algorithm='player-combat-defeat-v1'}} end}
    _ManualExplorationActivityDomainLogic={EnsureActivityToken=function() end}
    _TreasureChestDomainLogic={EnsureKeyState=function() end}
    _ManualExplorationPartyDomainLogic.EnsureWaitRecoveryPolicy=function() return {ok=true} end
    _ManualExplorationPartyDomainLogic.GetPartySchemaMobility=function(_,p) return p.mobility end
    _ManualExplorationPartyDomainLogic.GetPartySchemaExhaustionPenalty=function()
        return {powerBp=10000,healingBp=10000} end
    _ManualExplorationPartyDomainLogic.GetPartyVisionRadius=function() return 1 end
    _ManualExplorationPartyDomainLogic.EnsureDiscoveredNodeTypes=function(_,p)
        p.discoveredNodeTypes=p.discoveredNodeTypes or {} end
    _ManualExplorationPartyDomainLogic.ApplyExhaustionIfNeeded=function() end
    _ManualExplorationPartyDomainLogic.ApplyRestArrivalHeal=function(_,r,p)
        p.observedRestArrival=(p.observedRestArrival or 0)+1;return {ok=true,applied=false} end
    _ManualExplorationPartyDomainLogic.ApplyRest=function(_,r,p,kind)
        p.observedRestKind=kind;return {ok=true} end
    _ManualExplorationPartyDomainLogic.ApplyAmbush=function(_,r,p)
        p.observedAmbush=true;p.ambushBuff=true;return {ok=true} end
    _ManualExplorationEnvironmentDomainLogic.UpdateEarthquake=function() end
    _ManualExplorationEnvironmentDomainLogic.UpdateEnvironment=function() end
    _ManualExplorationRunEnvironmentSchemaSupportLogic={SupportEnsurePortClockSchema=function() end}
    _ManualExplorationEncounterDomainLogic.UpdateAlliances=function() end
    _DungeonExplorationRulesLogic.ApplyThemeAction=function() return {ok=true} end
    _DimensionalInvasionDomainLogic.HasPendingPlayerBattle=function() return false end
    _HiddenBossAltarDomainLogic={ChooseAltarGoal=function() return nil end}
    _DimensionalInvasionDomainLogic.ApplyFailureLoss=function() end
    _ManualExplorationRunDomainLogic.PrepareActionGauge=function(_,r,p)
        p.actionGauge=100;return {ok=true} end
    _BossContributionDomainLogic={ForfeitBossContributionOnExit=function(_,r,p,c)
        r.forfeitCalls=(r.forfeitCalls or 0)+1;r.forfeitCause=c end}
    -- Policy classification is a port; the authored overlay must choose the action.
    _RivalEncounterPolicyLogic.ClassifyPartyListKind=function(_,r) return r.testRelation end
    _RivalEncounterPolicyLogic.PassesHuntWinGate=function() return true end
    _RivalEncounterPolicyLogic.EstimateLegalWin=function() return {winBp=10000} end
    _AutoExplorationDecisionLogic.BtOverlayPursuit=function() return nil end
    _AutoExplorationDecisionLogic.BtRevisitReadyNode=function() return nil end
    _AutoExplorationDecisionLogic.BtMainStrategy=function() return nil end
    local actualTick=_AutoExplorationDecisionLogic.TickStrategyPlan
    _AutoExplorationDecisionLogic.TickStrategyPlan=function(self,r,p)
        local d=actualTick(self,r,p)
        r.selectedCommand=d.command;r.selectedArgument=d.argument;r.selectedReason=d.reason
        return d
    end
    function npcRun(kind)
        local r=newRun()
        r.autoMode=false;r.graphSchemaVersion=8;r.runtimeGraphSchemaReady=true
        r.runRuleVersion=_ExplorationRunVersionLogic.RunRuleVersion
        r.runRulesVersion=_ExplorationRunVersionLogic.RunRulesVersion
        -- This fixture begins after current schema normalization, including its cooldown version.
        r.nodeFunctionCooldownRuleVersion=_ExplorationRunVersionLogic.NodeFunctionCooldownRuleVersion
        r.decisionTrace={};r.stopReason='NONE'
        local nodeId=kind=='CENTRAL' and 'N21' or 'N34'
        if kind=='PORT' or kind=='EMERGENCY' then r.frozenNodeLayout[nodeId].nodeType='PORT' end
        local built=_ManualExplorationRunDomainLogic:BuildInitialPartyState({
            partyId='R',sourceKind='GENERATED',displayName='Rival',startNodeId=nodeId,
            snapshots=r.parties.R.snapshots,startingSupply=100,partyMobility=100,
            gaugeReady=100,percentCap=100,bpFull=10000,revealAdjacentLinkRisk=false})
        assert(built.ok)
        local npc=built.party
        npc.directive='TREASURE';npc.strategyPlan={strategyId='TREASURE'}
        for _,n in ipairs(r.graph.nodeOrder) do
            npc.visited[n]=true;npc.discoveredNodeTypes[n]=r.frozenNodeLayout[n].nodeType
        end
        r.parties.R=npc
        assert(npc.pendingEncounter.kind=='NONE' and npc.pendingActivity.kind=='NONE')
        assert(_ExplorationRunVersionLogic:IsRivalSymmetryEnabled(r.runRuleVersion))
        r.environment.collapseTick=r.elapsedTicks+2
        r.environment.portClockVersion=2;r.environment.portOpenTick=0
        r.environment.centralGateOpen=kind=='CENTRAL';r.environment.bossDefeated=kind=='CENTRAL'
        if kind=='EMERGENCY' then r.environment.portsUsed[nodeId]=true end
        if kind=='ROUT' or kind=='REST_SEEK' then npc.supply=0;npc.exhaustionCount=3;r.environment.collapseTick=1000 end
        if kind=='ROUT' then
            -- Every rest is already supplied at, so no shelter is left (2026-10-24 retreats include REST nodes).
            npc.restSupplyClaimed={schemaVersion=1}
            for _,n in ipairs(r.graph.nodeOrder) do
                local t=r.frozenNodeLayout[n].nodeType
                if t=='REST' or t=='PORT' then npc.restSupplyClaimed[n]=true end
            end
        end
        if kind=='ENCOUNTER' or kind=='HIDE' then r.environment.collapseTick=1000 end
        return r
    end
    function advanceNpc(r)
        local before=r.parties.R
        local result=_ManualExplorationSimulationDomainLogic:SupportAdvanceNpcPartyStep(
            r,before,'P',8,r.runRuleVersion,r.runRulesVersion)
        assert(result.ok, 'NPC step failed: '..tostring(result.code))
        assert(r.parties.R~=before, 'shared command must commit a detached copy')
        assert(#r.decisionTrace==1, 'exactly one command must be applied')
        assert(r.parties.P.state=='ACTIVE' and r.state=='ACTIVE' and r.stopReason=='NONE',
            'NPC outcome must not end the active player run')
        assert(r.parties.R.autoStrategyState.currentObjectiveNodeId=='',
            'non-move command must discard the previous movement objective')
    end
    """)
    return h


class NpcCommandNormalizationRegression(unittest.TestCase):
    def test_central_gate_exits_one_squad_then_stays_closed(self):
        # 2026-10-19: the boss-node gate is single-use like a rest port; the next squad neither picks it nor passes.
        h = build_harness()
        h.lua.execute("""
        local r=npcRun('CENTRAL')
        advanceNpc(r)
        assert(r.selectedCommand=='USE_CENTRAL_GATE' and r.parties.R.state=='FINISHED_CENTRAL_GATE')
        assert(r.environment.centralGateUsed==true and r.environment.centralGateOpen==true)
        local spent=npcRun('CENTRAL');spent.environment.centralGateUsed=true
        for _,exit in ipairs(_AutoExplorationPathfindingLogic:GetKnownEscapeNodes(spent,spent.parties.R,false)) do
            assert(exit.exitKind~='CENTRAL_GATE', 'a spent gate is still offered as an exit')
        end
        local direct=_ManualExplorationCommandDomainLogic:ApplyCommand(spent,'R','USE_CENTRAL_GATE','',1,'','')
        assert(not direct.ok and _HttpService:JSONEncode(direct):find('CENTRAL_GATE_USED',1,true),
            'a spent gate let a squad through')
        assert(spent.parties.R.state=='ACTIVE')
        """)

    def test_forced_exit_decisions_reach_party_local_terminal_states(self):
        h = build_harness()
        for kind, command, state, turn_delta in (
            ('CENTRAL', 'USE_CENTRAL_GATE', 'FINISHED_CENTRAL_GATE', 0),
            ('PORT', 'OPEN_REST_PORTS', 'FINISHED_PORT', 0),
            # 2026-10-17: escape ports are single-use, so a spent port no longer yields EMERGENCY_ESCAPE
            # (rejection and AI exclusion: injury_retire_port_plunder_regression.py).
            # 2026-10-25: AI squads never rout on their own (test_exhausted_squad_without_shelter_keeps_moving).
        ):
            for legacy in (False, True):
                with self.subTest(kind=kind, legacy=legacy):
                    h.lua.globals().case = h.lua.table_from(dict(
                        kind=kind, command=command, state=state, turnDelta=turn_delta, legacy=legacy))
                    h.lua.execute("""
                    local r=npcRun(case.kind);local oldTurn=r.turn
                    if case.legacy then r.parties.R.strategyPlan=nil end
                    advanceNpc(r)
                    assert(r.selectedCommand==case.command, 'fixture chose '..tostring(r.selectedCommand))
                    assert(r.decisionTrace[1].command==case.command,
                        'selected '..case.command..' became '..r.decisionTrace[1].command)
                    assert(r.parties.R.state==case.state)
                    assert(r.turn==oldTurn+case.turnDelta and r.forfeitCalls==1)
                    """)

    def test_exhausted_squad_walks_to_an_unsupplied_rest_instead_of_routing(self):
        # 2026-10-24: AI squads never camp; an exhausted squad heads for a rest it has not supplied at.
        h = build_harness()
        h.lua.execute("""
        local r=npcRun('REST_SEEK');local p=r.parties.R
        p.restSupplyClaimed={schemaVersion=1,[p.nodeId]=true}
        local shelter=_AutoExplorationDecisionLogic:FindShelterRoute(r,p,true)
        assert(shelter.ok and shelter.nodeId~=p.nodeId and shelter.exitKind=='REST_NODE', 'no unsupplied rest found')
        local d=_AutoExplorationDecisionLogic:TickStrategyPlan(r,p)
        assert(d.command=='MOVE_PARTY' and d.reason=='EXHAUSTION_SURVIVAL_ONLY', tostring(d.command)..' '..tostring(d.reason))
        assert(_ExplorationRunQueryLogic:IsAvailableMove(r,p.nodeId,d.argument))
        """)

    def test_exhausted_squad_without_shelter_keeps_moving(self):
        # 2026-10-25: with every rest already supplied the squad still walks on like a player would; no AI ROUT.
        h = build_harness()
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                h.lua.globals().legacy = legacy
                h.lua.execute("""
                local r=npcRun('ROUT')
                if legacy then r.parties.R.strategyPlan=nil end
                local forced=_AutoExplorationDecisionLogic:GetForcedSurvivalTarget(r,r.parties.R)
                assert(forced.forced==true and forced.rout==true, 'fixture lost its no-shelter state')
                local before=r.parties.R.nodeId
                -- The forced step may walk into the player's node, so a squad meeting is a valid outcome here.
                local result=_ManualExplorationSimulationDomainLogic:SupportAdvanceNpcPartyStep(
                    r,r.parties.R,'P',8,r.runRuleVersion,r.runRulesVersion)
                assert(result.ok and #r.decisionTrace==1, 'NPC step failed: '..tostring(result.code))
                assert(r.selectedCommand=='MOVE_PARTY', 'chose '..tostring(r.selectedCommand))
                assert(r.decisionTrace[1].command=='MOVE_PARTY')
                assert(r.parties.R.state=='ACTIVE' and r.parties.R.nodeId~=before)
                assert(r.parties.P.state=='ACTIVE' and r.state=='ACTIVE')
                """)

    def test_pending_encounter_preserves_each_selected_action(self):
        h = build_harness()
        for relation, action in (('AVOID', 'RETREAT'), ('COOPERATE', 'COOPERATE'), ('HUNT', 'ATTACK')):
            with self.subTest(action=action):
                h.lua.globals().case = h.lua.table_from(dict(relation=relation, action=action))
                h.lua.execute("""
                local r=npcRun('ENCOUNTER');local oldTurn=r.turn
                r.testRelation=case.relation
                r.parties.R.pendingEncounter={kind='SQUAD',otherPartyId='P'}
                advanceNpc(r)
                assert(r.selectedCommand=='ENCOUNTER_CHOICE' and r.selectedArgument==case.action)
                assert(r.decisionTrace[1].command=='ENCOUNTER_CHOICE')
                assert(r.observedAction==case.action and r.parties.R.pendingEncounter.kind=='NONE')
                assert(r.turn==oldTurn, 'encounter reply must not become a new WAIT turn')
                """)

    def test_observed_trace_strategy_dispatches_ambush(self):
        h = build_harness()
        h.lua.execute("""
        local r=npcRun('HIDE')
        local p=r.parties.R
        p.strategyPlan={strategyId='PARTY_HUNT'}
        p.directive='PARTY_HUNT'
        -- Isolate only observed evidence; the current tactic and ambush policy must select the command.
        _AutoExplorationTacticsLogic.SelectLocalLead=function(_,run,party)
            assert(party.partyId=='R')
            return {sourceKey='observed-trace',nodeId=party.nodeId,recent=true,directionKnown=false}
        end
        r.frozenNodeLayout[p.nodeId].nodeType='EMPTY'
        p.discoveredNodeTypes[p.nodeId]='EMPTY'
        local oldTurn=r.turn
        advanceNpc(r)
        assert(r.selectedCommand=='AMBUSH' and r.selectedReason=='TRACE_AMBUSH_AMBUSH')
        assert(r.decisionTrace[1].command=='AMBUSH', 'hide recovery became WAIT')
        assert(r.parties.R.observedAmbush==true and r.turn==oldTurn+1)
        """)

    def test_movement_and_legacy_aliases_keep_existing_contract(self):
        h = build_harness()
        h.lua.execute("""
        local r=npcRun('HIDE');local p=r.parties.R
        local sim=_ManualExplorationSimulationDomainLogic
        local path=_AutoExplorationPathfindingLogic:DijkstraFirstStepForRun(r,p.nodeId,'N21')
        assert(path.ok and path.nextNodeId~='N21', 'fixture needs a multi-hop goal')
        for _,d in ipairs({{command='MOVE_PARTY',argument='N21'},
            {command='MOVE_PARTY',targetNodeId='N21'},
            {command='LEGACY_MOVE',nodeId='N21'},
            {command='MOVE_PARTY',argument=path.nextNodeId}}) do
            p.autoStrategyState={currentObjectiveNodeId='N21'}
            local n=sim:SupportNormalizeNpcStrategyDecision(r,p,d)
            assert(n.command=='MOVE_PARTY' and n.argument==path.nextNodeId)
            assert(p.autoStrategyState.currentObjectiveNodeId=='N21')
        end
        -- AI squads have no WAIT (2026-10-24): stand-still choices and unroutable moves keep moving instead.
        local function movesOn(n)
            return n.command=='MOVE_PARTY' and _ExplorationRunQueryLogic:IsAvailableMove(r,p.nodeId,n.argument)
        end
        for _,command in ipairs({'REST','USE_NODE','','WAIT','RESOLVE_BOSS_TICK'}) do
            p.autoStrategyState={currentObjectiveNodeId='N21'}
            local n=sim:SupportNormalizeNpcStrategyDecision(r,p,{command=command,argument='ignored'})
            if command=='RESOLVE_BOSS_TICK' then
                assert(n.command==command and n.argument=='')
            else
                assert(movesOn(n), command..' became '..tostring(n.command)..' '..tostring(n.argument))
            end
            assert(p.autoStrategyState.currentObjectiveNodeId=='')
        end
        for _,d in ipairs({{command='MOVE_PARTY',argument=p.nodeId},
            {command='MOVE_PARTY',argument='MISSING'}, {command='UNKNOWN'}}) do
            p.autoStrategyState={currentObjectiveNodeId='N21'}
            local n=sim:SupportNormalizeNpcStrategyDecision(r,p,d)
            assert(movesOn(n) and p.autoStrategyState.currentObjectiveNodeId=='')
        end
        """)

    def test_nonmove_commands_ignore_stale_movement_targets(self):
        h = build_harness()
        h.lua.execute("""
        local r=npcRun('HIDE');local p=r.parties.R
        for _,command in ipairs({'USE_CENTRAL_GATE','OPEN_REST_PORTS','EMERGENCY_ESCAPE',
            'ROUT','AMBUSH','ENCOUNTER_CHOICE'}) do
            p.autoStrategyState={currentObjectiveNodeId='N21'}
            local n=_ManualExplorationSimulationDomainLogic:SupportNormalizeNpcStrategyDecision(r,p,
                {command=command,argument='RETREAT',nodeId='N21',targetNodeId='N21'})
            assert(n.command==command, 'stale target rewrote '..command..' to '..n.command)
            assert(n.argument==(command=='ENCOUNTER_CHOICE' and 'RETREAT' or ''))
            assert(p.autoStrategyState.currentObjectiveNodeId=='')
        end
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
