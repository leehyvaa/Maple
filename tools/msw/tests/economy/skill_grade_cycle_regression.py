"""Actual grade parser and reward fallback with deterministic catalog ports."""
from pathlib import Path
import csv
import sys
import unittest
from lupa.lua54 import LuaRuntime

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments


class SkillGradeCycleRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        for name, methods in {
            'SkillEconomyCatalogLogic': {'EnsureLoaded_ParseGradeEconomy'},
            'SettlementRewardPolicyLogic': {'SelectDroppedSkillId'},
        }.items():
            obj = self.lua.table()
            self.lua.globals()['_' + name] = obj
            p = next((ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua'))
            for method, params, body in method_bodies(p.read_text(encoding='utf-8-sig')):
                if method in methods:
                    args = [x.strip().split()[-1] for x in params.split(',') if x.strip()]
                    obj[method] = self.lua.eval('function(self,'+','.join(args)+')\n'+lower_compound_assignments(body)+'\nend')
        self.lua.execute('''
            grades={'COMMON','RARE','EPIC','LEGENDARY','ULTIMATE'};rows={}
            for i,grade in ipairs(grades) do rows[i]={enabled='true',grade=grade,
                lowerGrade=i>1 and grades[i-1] or '',fragmentId='fragment.'..grade,
                characterBalanceKey=grade,dismantleYield='1',exchangeCost='0',exchangeSkillId='',
                uiPriority=tostring(i),retirementLegacyLevel=tostring(i),awakeningStoneId='',awakeningPotentialMin='0',awakeningPotentialCap='0'} end
            dataset={GetRowCount=function()return #rows end,GetCell=function(_,i,key)return rows[i][key]end}
            _SkillInheritanceCatalogLogic={GetGradeLevel=function()return 5 end}
            _ValidationResultLogic={FailFalse=function(_,code,dataset,row,column)fault=code;return false end}
            policy=_SettlementRewardPolicyLogic
            policy.StableRewardRoll=function()return 0 end
            policy.ReportRewardFault=function(_,code)fault=code end
            economy=_SkillEconomyCatalogLogic;economy.EnsureLoaded=function()return true end
            economy.LowerGrade=function(_,grade)
                lookups=lookups+1
                assert(lookups<20,'original reward fallback exceeded its grade ladder')
                return links[grade] or ''
            end
            _SkillDefinitionCatalogLogic={EnsureLoaded=function()return true end,
                GetSkillIdsByGrade=function(_,grade)return pools[grade] or {}end}
            links={COMMON='',RARE='COMMON',EPIC='RARE',LEGENDARY='EPIC',ULTIMATE='LEGENDARY'}
            pools={};lookups=0;fault=nil
        ''')

    def test_normal_authored_ladder_parses_and_preserves_entries(self):
        self.lua.execute('''
            local result=economy:EnsureLoaded_ParseGradeEconomy(dataset)
            assert(type(result)=='table' and result.RARE.lowerGrade=='COMMON')
            assert(result.ULTIMATE.fragmentId=='fragment.ULTIMATE' and result.ULTIMATE.retirementLegacyLevel==5)
        ''')

    def test_catalog_rejects_self_and_multi_grade_cycle_without_publishing(self):
        self.lua.execute('''
            for _,target in ipairs({'COMMON','RARE'}) do
                rows[1].lowerGrade=target
                assert(economy:EnsureLoaded_ParseGradeEconomy(dataset)==false)
                assert(fault=='DE-DATA SKILL_ECONOMY_CATALOG_INVALID')
            end
            rows[1].lowerGrade='';assert(type(economy:EnsureLoaded_ParseGradeEconomy(dataset))=='table')
        ''')

    def test_runtime_empty_cyclic_pool_stops_before_repeating_grade(self):
        self.lua.execute('''
            links.COMMON='RARE';local run={marker='original'}
            assert(policy:SelectDroppedSkillId(run,'RARE','salt')=='')
            assert(lookups==2 and fault=='SETTLEMENT_SKILL_GRADE_CYCLE' and run.marker=='original')
        ''')

    def test_runtime_valid_fallback_keeps_selected_skill_and_empty_fault(self):
        self.lua.execute('''
            pools.COMMON={'skill-original'}
            assert(policy:SelectDroppedSkillId({},'ULTIMATE','salt')=='skill-original' and lookups==4)
            pools={};lookups=0;assert(policy:SelectDroppedSkillId({},'ULTIMATE','salt')=='')
            assert(lookups==5 and fault=='SETTLEMENT_SKILL_POOL_EMPTY')
        ''')

    def test_current_published_catalog_rows_still_parse_without_changes(self):
        p = ROOT / 'RootDesk/MyDesk/Data/Catalogs/SkillGradeEconomyData.csv'
        with p.open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.lua.globals().rows = self.lua.table_from(rows, recursive=True)
        self.lua.execute('''
            _SkillInheritanceCatalogLogic.GetGradeLevel=function()return 4 end
            local result=economy:EnsureLoaded_ParseGradeEconomy(dataset)
            assert(type(result)=='table' and result.COMMON.lowerGrade=='')
            assert(result.ULTIMATE.lowerGrade=='LEGENDARY')
        ''')


if __name__ == '__main__':
    unittest.main()
