"""Actual strategy encoder bodies: owner-specific inputs and shared table payload."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class StrategyPlanPayloadRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('StrategyPlanSelectionLogic')
        # Observe the exact DTO offered to the native serializer, not a replacement encoder.
        self.h.lua.execute('''
            encoded = nil
            _HttpService = { JSONEncode = function(_, value)
                encoded = value
                return 'encoded'
            end }
        ''')

    def test_auto_encoder_preserves_selection_relations_and_mutation(self):
        self.h.lua.execute('''
            local logic = _StrategyPlanSelectionLogic
            local selection = logic:EnsureSelection(nil)
            local mutation = {monsterAtk=2}
            logic:SelectStrategy(selection, 'TREASURE_HUNTER')
            logic:SetRivalTokens(selection, {'B','A','B'})
            logic:CycleHuntToken(selection)
            logic:CycleAvoidToken(selection)
            logic:ToggleAggressiveFarming(selection)
            assert(logic:EncodePlanJson(logic:EnsureSelection(selection), mutation) == 'encoded')
            assert(encoded.schemaVersion == 1 and encoded.strategyId == 'TREASURE_HUNTER')
            assert(encoded.aggressiveFarming == true)
            assert(encoded.huntToken == 'B' and encoded.avoidToken == 'A')
            assert(#encoded.huntTokens == 1 and #encoded.avoidTokens == 1)
            assert(encoded.huntTokens.schemaVersion == 1 and encoded.cooperateTokens.schemaVersion == 1)
            assert(encoded.mutationDifficulty == mutation)
            assert(selection.strategyId == 'TREASURE_HUNTER')
        ''')

    def test_champions_encoder_does_not_read_undeclared_mutation_field(self):
        self.h.lua.execute('''
            local selection = setmetatable({strategyId='BALANCE'}, {
                __index=function(_, key)
                    if key=='MutationDifficulty' or key=='StrategySelection' then error('unexpected owner field: ' .. key) end
                    return nil
                end
            })
            local roster = {'member-a','member-b'}
            assert(_StrategyPlanSelectionLogic:EncodeChampionsSubmitJson(_StrategyPlanSelectionLogic:EnsureSelection(selection), roster, 'match', 3) == 'encoded')
            assert(encoded.matchId == 'match' and encoded.roundIndex == 3)
            assert(encoded.memberIds == roster and encoded.strategyId == 'BALANCE')
            assert(encoded.huntToken == '' and encoded.avoidToken == '')
            assert(encoded.strategyPlan.mutationDifficulty == nil)
            assert(encoded.strategyPlan.aggressiveFarming == false)
            assert(encoded.strategyPlan.huntTokens.schemaVersion == 1)
        ''')

    def test_table_builder_preserves_explicit_empty_and_existing_schema(self):
        self.h.lua.execute('''
            local choice = {strategyId='BOSS', huntTokens={schemaVersion=1,'rival'},
                avoidTokens={}, cooperateTokens={}, aggressiveFarming=false}
            local plan = _StrategyPlanSelectionLogic:BuildPlanTable(choice, nil)
            assert(plan.strategyId == 'BOSS' and plan.huntToken == 'rival')
            assert(plan.avoidToken == '' and plan.mutationDifficulty == nil)
            assert(plan.huntTokens == choice.huntTokens)
            assert(plan.avoidTokens == choice.avoidTokens and plan.avoidTokens.schemaVersion == 1)
            assert(plan.cooperateTokens == choice.cooperateTokens and plan.cooperateTokens.schemaVersion == 1)
        ''')


if __name__ == '__main__':
    unittest.main()
