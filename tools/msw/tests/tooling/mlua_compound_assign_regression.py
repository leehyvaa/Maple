"""Execute compound RHS boundaries and the actual objective distinct-count method."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness,lower_compound_assignments,method_bodies

class CompoundAssignmentRegression(unittest.TestCase):
    def run_body(self,body):
        h=create_harness()
        return h.lua.execute(lower_compound_assignments(body))

    def test_nested_inline_blocks(self):
        self.assertEqual(3,self.run_body('local n=0\nfor i=1,3 do if i>0 then n += 1 end end\nreturn n'))

    def test_callback_ends_remain_inside_rhs(self):
        self.assertEqual(4,self.run_body('local n=0\nfor i=1,2 do if i>0 then n += (function() if true then return 2 end end)() end end\nreturn n'))

    def test_inline_return_follows_compound_expression(self):
        self.assertEqual(2.5,self.run_body('local n=4\nif true then n -= 3 / 2 return n end'))
        self.assertEqual(6,self.run_body('local n=2\nn += (function() return 4 end)() return n'))

    def test_multiline_rhs_inside_nested_inline_blocks(self):
        self.assertEqual(6,self.run_body('local n=0\nfor i=1,2 do if i>0 then n += (1 +\n2) end end\nreturn n'))

    def test_literal_end_words_are_preserved(self):
        self.assertEqual(' end end',self.run_body("local s=''\nif true then do s ..= ' end end' end end\nreturn s"))

    def test_multiline_rhs_and_following_statement(self):
        self.assertEqual(9,self.run_body('local n=2\nlocal next=0\nn += (2 +\n 3)\nif true then n += 2 next=1 end\nassert(next==1)\nreturn n'))

    def test_authored_objective_distinct_count(self):
        h=create_harness();h.load_class('ObjectiveProgressLogic',{'ApplyConditionValue'})
        h.lua.execute('''
            local row={values={}}
            local condition={operator='DISTINCT_COUNT',progressKey='maps',dimensionKey='map',targetValue=2}
            local logic=_ObjectiveProgressLogic
            assert(logic:ApplyConditionValue(row,{dimensions={map='A'}},condition)==1)
            assert(logic:ApplyConditionValue(row,{dimensions={map='A'}},condition)==1)
            assert(logic:ApplyConditionValue(row,{dimensions={map='B'}},condition)==2)
            assert(logic:ApplyConditionValue(row,{dimensions={map='C'}},condition)==2)
        ''')

    def test_method_body_ignores_block_indentation(self):
        source='''@Logic
script Example extends Logic
    method integer Count()
    local n=0
    for i=1,3 do
        do n += 1 end
    end
    -- end method
    local s="end method"
    return n
    end
end
'''
        definitions=list(method_bodies(source))
        self.assertEqual(1,len(definitions))
        self.assertEqual(3,self.run_body(definitions[0][2]))

    def test_authored_frozen_metadata_compiles_in_full(self):
        h=create_harness()
        logic=h.load_class('ExplorationFrozenLayoutSupportLogic',{'ApplyFrozenDispatchMetadata'})
        self.assertIsNotNone(logic.ApplyFrozenDispatchMetadata)

if __name__=='__main__':unittest.main()
