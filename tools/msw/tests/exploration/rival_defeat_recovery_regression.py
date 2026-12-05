"""Defeated rivals flee before healing and preempt stale objectives/node waits.

Uses authored recovery/encounter policy, open-edge traversal, NPC dispatch and
command transactions. Combat outcomes and healing amounts are fixture inputs;
Maker separately verifies the same decisions against live catalogs.
"""
import unittest
from npc_command_normalization_regression import build_harness
from auto_decision_cache_regression import rows


class RivalDefeatRecoveryRegression(unittest.TestCase):
    def setUp(self):
        self.h = build_harness()
        self.h.lua.globals().monsterBands = self.h.lua.table_from([
            {'maximum': int(row['maxInclusive']), 'value': int(row['integerValue'])}
            for row in rows('AutoExplorationBandRuleData')
            if row['bandGroup'] == 'MONSTER_ENTRY_RISK_PERCENT' and row['enabled'] == 'true'
        ], recursive=True)
        self.h.lua.execute("""
        _ManualExplorationNodeFunctionLedgerSupportLogic={GetNodeFunctionStatus=function()
            return {applicable=true,available=true} end}
        _ManualExplorationEnvironmentDomainLogic.ResolveMoveDestination=function(_,run,party,nodeId)
            return nodeId end
        local previousBand=_AutoExplorationPolicyCatalogLogic.ResolveBand
        _AutoExplorationPolicyCatalogLogic.ResolveBand=function(self,kind,value)
            if kind~='MONSTER_ENTRY_RISK_PERCENT' then return previousBand(self,kind,value) end
            for _,band in ipairs(monsterBands) do if value<=band.maximum then return band.value end end
            return monsterBands[#monsterBands].value
        end
        function recoveryRun()
            local r=npcRun('HIDE')
            r.graph={graphId='recovery',nodeOrder={'A','B','C','D','X'},
                adjacency={A={'B'},B={'A','C','X'},C={'B','D'},D={'C'},X={'B'}},
                edgeOrder={{edgeId='AB',fromNodeId='A',toNodeId='B',cost=1},
                    {edgeId='BC',fromNodeId='B',toNodeId='C',cost=1},
                    {edgeId='CD',fromNodeId='C',toNodeId='D',cost=1},
                    {edgeId='BX',fromNodeId='B',toNodeId='X',cost=1}},bossNodeId='X'}
            r.frozenNodeLayout={A={nodeType='START'},B={nodeType='RESOURCE'},
                C={nodeType='RESOURCE'},D={nodeType='REST'},X={nodeType='MONSTER'}}
            r.parties.P.nodeId='A';r.environment.collapseTick=1000
            local p=r.parties.R;p.nodeId='B';p.lastNodeId='A'
            p.snapshots[1].characterId='c';p.memberHpBp={c=3000}
            p.hpPercent=30;p.averageMemberHpPercent=30
            p.discoveredNodeTypes={A='START',B='RESOURCE',C='RESOURCE',D='REST',X='MONSTER'}
            p.visited={A=true,B=true,C=true,D=true,X=true}
            p.lastCombatDefeat={battleKey='loss1',defeatNodeId='A',routed=false}
            _RivalEncounterPolicyLogic.GetKnownRivalNodeId=function(_,run,party,other)
                return other.partyId=='P' and 'A' or '' end
            _AutoExplorationDecisionLogic:EnsureAutoStrategyState(p)
            return r,p
        end
        """)

    def test_injury_ceilings_release_recovery_without_lowering_healthy_member_target(self):
        from injury_heal_cap_regression import numeric_rules
        previous = self.h.lua.globals()._ExplorationPartyHpDomainLogic
        hp = self.h.load_class('ExplorationPartyHpDomainLogic', {'GetInjuryHealCapBp'})
        for key, value in previous.items():
            if hp[key] is None:
                hp[key] = value
        self.h.lua.globals().injury_rules=self.h.lua.table_from(numeric_rules())
        self.h.lua.execute('''
        _ExplorationRuleCatalogLogic={GetInteger=function(_,key)return injury_rules[key] end}
        local r,p=recoveryRun();p.nodeId='D'
        for _,case in ipairs({{'LIGHT',8000},{'HEAVY',5000}}) do
            p.snapshots={{characterId='c',injurySeverity=case[1]}, {characterId='healthy',injurySeverity='NONE'}}
            p.memberHpBp={c=case[2]-1,healthy=9500};p.hpPercent=100;p.averageMemberHpPercent=100
            assert(_RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
            p.memberHpBp.c=case[2];p.memberHpBp.healthy=9400
            assert(_RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
            p.memberHpBp.healthy=9500
            assert(_AutoExplorationDecisionLogic:BtDefeatRecovery(r,p)==nil)
            p.memberHpBp.c=case[2]+500
            assert(not _RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
            p.memberHpBp.c=case[2]-1
            assert(_RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
        end
        -- Older runs without per-member HP still compare each snapshot's cap to the fallback percentage.
        p.snapshots={{characterId='c',injurySeverity='LIGHT'}};p.memberHpBp=nil
        p.averageMemberHpPercent=80;assert(not _RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
        p.averageMemberHpPercent=79;assert(_RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
        p.snapshots[1].injurySeverity='NONE'
        p.averageMemberHpPercent=80;assert(_RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
        p.averageMemberHpPercent=95;assert(not _RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
        ''')

    def test_flee_then_rest_without_reentering_combat_or_farming(self):
        self.h.lua.execute("""
        local r,p=recoveryRun()
        p.autoStrategyState.currentObjectiveNodeId='X'
        p.deferredNodeFunction=true;p.deferredNodeId='B';p.deferredNodeReason='NODE_FUNCTION_WAIT'
        local step=_ManualExplorationSimulationDomainLogic:SupportAdvanceNpcPartyStep(
            r,p,'P',8,r.runRuleVersion,r.runRulesVersion)
        assert(step.ok,tostring(step.code));p=r.parties.R
        assert(p.nodeId=='C' and r.selectedReason=='DEFEAT_RECOVERY_MOVE')
        assert(not p.deferredNodeFunction and p.pendingNodeBattle==nil)
        assert(p.autoStrategyState.currentObjectiveNodeId~='X')
        local decision=_AutoExplorationDecisionLogic:BtDefeatRecovery(r,p)
        assert(decision.command=='MOVE_PARTY' and decision.argument=='D')
        p.nodeId='D'
        -- Camping was retired (2026-10-24): standing on the rest the squad steps off to re-enter it.
        _ManualExplorationNodeFunctionLedgerSupportLogic.GetNodeFunctionStatus=function()
            return {applicable=true,available=true} end
        decision=_AutoExplorationDecisionLogic:BtDefeatRecovery(r,p)
        assert(decision.command=='MOVE_PARTY' and decision.argument=='C' and decision.reason=='DEFEAT_RECOVERY_MOVE')
        p.hpPercent=100;p.averageMemberHpPercent=100;p.memberHpBp.c=9400
        assert(_AutoExplorationDecisionLogic:BtDefeatRecovery(r,p)~=nil)
        p.memberHpBp.c=9500
        assert(_AutoExplorationDecisionLogic:BtDefeatRecovery(r,p)==nil)
        """)

    def test_no_rest_route_yields_to_shelter_rules_and_closed_edges_are_respected(self):
        self.h.lua.execute("""
        local r,p=recoveryRun();p.discoveredNodeTypes.D=nil
        assert(_AutoExplorationDecisionLogic:BtDefeatRecovery(r,p)==nil,'no WAIT camp without a known rest')
        p.discoveredNodeTypes.D='REST'
        p.nodeId='B';r.environment.closedEdges.BC=true
        assert(_AutoExplorationDecisionLogic:BtDefeatRecovery(r,p)==nil,'boxed-in rival must not enter known monster X')
        """)

    def test_a_rest_already_supplied_still_heals_on_entry(self):
        # 2026-10-24: every arrival on a rest heals, so a rest the squad already supplied at stays a recovery
        # target, while target scoring still treats its supply as depleted.
        self.h.lua.execute("""
        local r,p=recoveryRun()
        p.restSupplyClaimed={schemaVersion=1,D=true}
        local d=_AutoExplorationDecisionLogic:BtDefeatRecovery(r,p)
        assert(d.command=='MOVE_PARTY' and d.argument=='C' and d.targetNodeId=='D', tostring(d.targetNodeId))
        local kind=_AutoExplorationDecisionLogic:GetNodeEvaluationKind(r,p,'D')
        assert(kind.kind=='DEPLETED' and kind.consumed==true)
        p.restSupplyClaimed=nil
        assert(_AutoExplorationDecisionLogic:GetNodeEvaluationKind(r,p,'D').kind=='REST')
        assert(_AutoExplorationDecisionLogic:BtDefeatRecovery(r,p).targetNodeId=='D')
        """)

    def test_retreat_beats_hunt_and_player_or_healthy_squads_are_unchanged(self):
        self.h.lua.execute("""
        local r,p=recoveryRun()
        local context={scores={ATTACK=1000,COOPERATE=10,RETREAT=0},
            situation={retreatNeighborAvailable=true},powerRatio=100}
        local detail=_RivalEncounterPolicyLogic:SupportSelectEncounterActionFromScores(r,p,r.parties.P,context)
        assert(detail.action=='RETREAT' and detail.reason=='DEFEAT_RECOVERY')
        context.situation.retreatNeighborAvailable=false
        detail=_RivalEncounterPolicyLogic:SupportSelectEncounterActionFromScores(r,p,r.parties.P,context)
        assert(detail.action=='ATTACK' and detail.reason~='DEFEAT_RECOVERY')
        p.partyId=r.playerPartyId
        assert(not _RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
        p.partyId='R';p.memberHpBp.c=10000;p.hpPercent=100;p.averageMemberHpPercent=100
        assert(not _RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
        p.hpPercent=30;p.lastCombatDefeat=nil
        assert(not _RivalEncounterPolicyLogic:IsDefeatRecoveryRequired(r,p))
        """)

    def test_pending_rival_after_defeat_observes_shelter_without_recursive_choice(self):
        self.h.lua.execute("""
        local r,p=recoveryRun()
        p.pendingEncounter={kind='SQUAD',otherPartyId='P',retreatAvailable=true}
        local situation=_AutoExplorationDecisionLogic:BuildEncounterSituation(r,p)
        assert(situation.schemaVersion==1 and situation.retreatNeighborAvailable==true)
        local decision=_AutoExplorationDecisionLogic:GetForcedSurvivalTarget(r,p)
        assert(decision.forced==false and decision.recoveryChoice~=nil)
        assert(decision.recoveryChoice.command=='ENCOUNTER_CHOICE')
        assert(decision.recoveryChoice.encounterAction=='RETREAT')
        -- Shelter availability cannot override the actual pending choice gate.
        for _,available in ipairs({false, 'missing'}) do
            if available==false then p.pendingEncounter.retreatAvailable=false
            else p.pendingEncounter.retreatAvailable=nil end
            local blocked=_AutoExplorationDecisionLogic:GetForcedSurvivalTarget(r,p)
            assert(blocked.recoveryChoice==nil or blocked.recoveryChoice.encounterAction~='RETREAT')
        end
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
