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


if __name__ == '__main__':
    unittest.main(verbosity=2)
