"""Exercise authored retreat selection and defeat commits with isolated run tables."""
from pathlib import Path
import unittest
import injury_v3_regression

ROOT = Path(__file__).resolve().parents[4]


class BossRetreatRegression(unittest.TestCase):
    def setUp(self):
        self.base = injury_v3_regression.InjuryV3Regression()
        self.base.setUp()
        self.h = self.base.h
        for name in ('AutoExplorationPathfindingLogic', 'ExplorationRunQueryLogic'):
            self.h.load_class(name)

    def test_destinations_and_fallbacks(self):
        self.h.lua.execute((ROOT / 'tools/msw/fixtures/boss_retreat_cases.lua').read_text(encoding='utf-8'))

    def test_ordinary_retreat_avoids_occupancy_and_isolation(self):
        self.h.lua.execute((ROOT / 'tools/msw/fixtures/ordinary_retreat_cases.lua').read_text(encoding='utf-8'))

    def test_shared_boss_loss_detaches_and_commits_two_hop_retreat(self):
        self.h.load_class('ExplorationPartyHpDomainLogic')
        self.h.load_class('SharedBossEncounterDomainLogic')
        self.h.lua.execute('''
            fixture('NONE');forcedRoll=9999
            party.nodeId='B';party.lastNodeId='A';party.bossEngaged=true
            party.memberHpBp={schemaVersion=2,hero=0}
            _FixedPointMathLogic.BasisPointsPerPercent=function() return 100 end
            run.partyOrder={party.partyId};run.environment={closedEdges={}}
            run.graph={bossNodeId='B',adjacency={B={'A'},A={'B','X'},X={'A'}},
                edgeOrder={{edgeId='BA',fromNodeId='B',toNodeId='A'},{edgeId='AX',fromNodeId='A',toNodeId='X'}}}
            local participation='boss:party'
            local info={active=true,state='ENGAGED',slotId=1,participationId=participation}
            local units={}
            for i,snapshot in ipairs(party.snapshots) do
                table.insert(units,{id=participation..':'..i,characterId=snapshot.characterId,
                    team='PARTY',partyId=party.partyId,participationId=participation,hp=0,maxHp=100,alive=false})
            end
            local enc={bossInstanceId='boss',bossKind='MAIN',state='ENGAGED',hp=500,maxHp=500,
                slots={participation,'',''},participantsByParty={[party.partyId]=info},contributionLedger={},
                runtime={units=units,projectiles={},currentTick=40,cues={}}}
            run.environment.bossEncounters={boss=enc}
            _SharedBossEncounterDomainLogic:SweepDeadParties(run,enc)
            assert(not party.bossEngaged and not info.active)
            assert(party.nodeId=='X' and party.lastNodeId=='B' and enc.hp==500)
            assert(party.lastCombatDefeat.defeatKind=='BOSS' and party.lastCombatDefeat.destinationNodeId=='X')
            assert(run.stopReason=='COMBAT_DEFEAT_PUSHBACK')
            local again=_SharedBossEncounterDomainLogic:DetachParty(run,party.partyId,'boss','DEFEATED',false)
            assert(again.ok and again.code=='NOT_ACTIVE' and party.nodeId=='X')
        ''')

    def test_commit_retry_and_retirement_across_policy_versions(self):
        self.h.lua.execute("""
            for version=1,3 do
                for kind,cause in pairs({BOSS='BOSS_FAILURE',HIDDEN_BOSS='HIDDEN_BOSS_FAILURE',
                    DIMENSIONAL_BOSS='DIMENSIONAL_BOSS_FAILURE'}) do
                    fixture('NONE'); forcedRoll=9999
                    party.nodeId='B'; party.lastNodeId='A'
                    run.partyOrder={party.partyId}
                    run.environment={closedEdges={}}
                    run.graph={bossNodeId='B',adjacency={B={'A'},A={'B','X'},X={'A'}},
                        edgeOrder={{edgeId='BA',fromNodeId='B',toNodeId='A'},
                            {edgeId='AX',fromNodeId='A',toNodeId='X'}}}
                    if version==1 then run.combatDefeatPolicy=domain:CreateLegacyCombatDefeatPolicy()
                    elseif version==2 then
                        run.combatDefeatPolicy.schemaVersion=2
                        run.combatDefeatPolicy.algorithm='player-combat-injury-v2'
                    end
                    local result=domain:ApplyRegularCombatDefeat(run,party,'first',kind,cause,{})
                    assert(result.ok and not result.outcome.routed and party.nodeId=='X')
                    assert(result.outcome.destinationNodeId=='X' and party.lastNodeId=='B')
                    local duplicate=domain:ApplyRegularCombatDefeat(run,party,'first',kind,cause,{})
                    assert(duplicate.ok and duplicate.duplicate and party.nodeId=='X')
                    party.nodeId='B'; party.snapshots[1].injurySeverity='HEAVY'
                    local retired=domain:ApplyRegularCombatDefeat(run,party,'second',kind,cause,{})
                    assert(retired.ok and retired.outcome.routed and party.state=='ROUTED')
                    assert(party.nodeId=='B')
                end
            end
        """)

    def test_shared_time_limit_loss_retreats_without_healing_boss(self):
        self.h.load_class('ExplorationPartyHpDomainLogic')
        self.h.load_class('SharedBossEncounterDomainLogic')
        self.h.lua.execute('''
            fixture('NONE');forcedRoll=9999
            _FixedPointMathLogic.BasisPointsPerPercent=function() return 100 end
            party.nodeId='B';party.lastNodeId='A';party.bossEngaged=true
            party.memberHpBp={schemaVersion=2,hero=10000}
            run.partyOrder={party.partyId};run.environment={closedEdges={}}
            run.graph={bossNodeId='B',adjacency={B={'A'},A={'B','X'},X={'A'}},
                edgeOrder={{edgeId='BA',fromNodeId='B',toNodeId='A'},{edgeId='AX',fromNodeId='A',toNodeId='X'}}}
            local participation='boss:party'
            local enc={bossInstanceId='boss',bossKind='MAIN',state='ENGAGED',hp=321,maxHp=500,
                combatSerial=1,slots={participation,'',''},contributionLedger={},
                participantsByParty={[party.partyId]={active=true,state='ENGAGED',slotId=1,participationId=participation}},
                runtime={currentTick=2400,cues={},projectiles={},units={{id=participation..':1',
                    characterId='hero',team='PARTY',partyId=party.partyId,participationId=participation,hp=70,maxHp=100,alive=true}}}}
            run.environment.bossEncounters={boss=enc}
            _SharedBossEncounterDomainLogic:EndRound(run,enc,'TIME_LIMIT')
            assert(party.nodeId=='X' and not party.bossEngaged and party.state=='ACTIVE')
            assert(enc.hp==321 and enc.state=='IDLE')
            assert(run.stopReason=='COMBAT_DEFEAT_PUSHBACK' and party.lastCombatDefeat.defeatKind=='BOSS')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
