"""Frozen mining boundaries; monster tier drops are covered by mana_stone_drop_regression."""
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

def harness():
    h=create_harness()
    h.load_class('ManaStoneGradeUpDropPolicyLogic')
    h.load_class('ManualRewardSummaryDomainLogic',{'GetManaDropTuning','BuildMiningResourceBundleWithDungeon'})
    h.lua.execute('''
        _ResourceEconomyCatalogLogic={GetSettlementNumber=function(_,key)assert(key=='BASIS_POINTS');return 10000 end}
        _DungeonCatalogLogic={GetDungeon=function()return {gradeOrder=inputGrade}end}
        _DungeonContentRepositoryLogic={GetMonsterDefinition=function()return {role=inputRole}end}
        _SettlementRewardPolicyLogic={StableRewardRoll=function(_,run,salt,scale)
            assert(scale==10000);table.insert(rollCalls,salt);return inputRoll
        end}
        _ManualRewardSummaryDomainLogic.SplitMiningResourceUnits=function()return {low_ore=0,high_ore=0}end
        function executeReward(kind,grade,roll,ratio)
            inputGrade=grade;inputRole=kind;inputRoll=roll;rollCalls={}
            local run={dungeonId='FIXTURE'}
            local result
            if kind=='ORE' then
                result=_ManualRewardSummaryDomainLogic:BuildMiningResourceBundleWithDungeon(
                    100,100,ratio,10000,false,'ORE',0,0,grade,run,'mining-fixture')
            else
                result=_ManaStoneGradeUpDropPolicyLogic:RollForDefeatedMonster(run,{},'battle-fixture',1,'monster-fixture',ratio)
            end
            return _HttpService:JSONEncode({result=result or false,calls=rollCalls})
        end
    ''')
    return h

class ManaDropTuningRegression(unittest.TestCase):
    def test_frozen_outputs_and_roll_order_match_at_all_probability_edges(self):
        h=harness()
        fixture=json.loads((ROOT/'tools/msw/fixtures/mana_drop_tuning_boundaries.json').read_text(encoding='utf-8'))
        for case in fixture['cases']:
            # Monster drops intentionally moved to SettlementRuleData tier rows in the merged economy.
            if case['input'][0] != 'ORE':
                continue
            with self.subTest(input=case['input']):
                actual=json.loads(h.lua.globals().executeReward(*case['input']))
                self.assertEqual(actual,case['expected'])

if __name__=='__main__':unittest.main(verbosity=2)
