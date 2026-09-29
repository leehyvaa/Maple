"""Untrusted ticket boundary retains normalization before typed field access."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LeagueTicketInputRegression(unittest.TestCase):
    def test_invalid_input_and_numeric_normalization_preserve_original_payload(self):
        h = create_harness()
        h.load_class('LeagueTicketPolicyLogic')
        h.lua.execute('''
            local p=_LeagueTicketPolicyLogic
            local function empty(source)
                local result=p:NormalizeTicketState(source)
                assert(result.balance==0 and result.rechargeCount==0
                    and result.grantCycleId=='' and result.rechargeCycleId=='')
            end
            empty(nil);empty(false);empty(7);empty('invalid');empty(function()end)
            empty({balance=-1,rechargeCount='invalid'})
            empty({balance=0/0,rechargeCount=-4})
            local source={balance='5.9',rechargeCount=2.9,grantCycleId=123,rechargeCycleId='DAY:2026'}
            local out=p:NormalizeTicketState(source)
            assert(out.balance==5 and out.rechargeCount==2 and out.grantCycleId=='123')
            assert(out.rechargeCycleId=='DAY:2026' and out~=source)
            assert(source.balance=='5.9' and source.rechargeCount==2.9 and source.grantCycleId==123)
            local again=p:NormalizeTicketState(out)
            assert(again~=out and again.balance==5 and again.rechargeCount==2)
        ''')
        text = (ROOT/'RootDesk/MyDesk/League/Policy/LeagueTicketPolicyLogic.mlua').read_text(encoding='utf-8')
        self.assertIn('NormalizeTicketState(any source)', text)
        self.assertIn('NormalizeTicketTable(table source)', text)


if __name__ == '__main__':
    unittest.main(verbosity=2)
