"""Live-base-controlled old/new/old/new tests using already-local account copies.

No account values are printed or exported. Missing copies are SKIP, which B3
classifies NOT_RUN. A successful host run still does not certify Maker/native IO.
"""
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import presentation_repair_rollback_regression as released


class ResilienceRollbackCorpus(released.PresentationRepairRollbackRegression):
    @classmethod
    def setUpClass(cls):
        selected = os.environ.get('DE_RESILIENCE_LIVE_BASE')
        if not selected:
            raise AssertionError('DE_RESILIENCE_LIVE_BASE_REQUIRED')
        released.RELEASE = selected
        super().setUpClass()

    # Hide the inherited test names: this file owns only the explicit B3 methods below.
    test_released_code_reloads_repaired_legacy_account_and_keeps_quarantine = None
    test_released_code_reloads_repaired_bundled_account_and_keeps_quarantine = None
    test_quarantine_bounds_reject_before_mutating_batch = None
    test_released_reload_and_duplicate_pick_keep_stable_chest_journal_and_single_grant = None

    def assert_old_source_loads(self):
        old = self.make_case(self.copied_domains(), old=True)
        old.lua.execute('''
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded,
                'baseline old code cannot read source copy')
            assert(rewrite_kicks==0,'baseline old source kicked')
        ''')

    def test_old_new_old_new_legacy_preserves_repair_and_receipts(self):
        self.assert_old_source_loads()
        self.run_rollback(False)

    def test_old_new_old_new_bundle_preserves_repair_and_receipts(self):
        self.assert_old_source_loads()
        self.run_rollback(True)

    def normal_cost(self, physical, *, old):
        case = self.make_case(physical, old=old)
        case.lua.execute('''
            resilience_cost={Get=0,Set=0,Delete=0}
            local function credit(raw)return math.max(1,math.ceil(#(raw or '')/4000))end
            for owner,storage in pairs(rewrite_storages)do
                local read=storage.BatchGetAndWait
                storage.BatchGetAndWait=function(self,keys)
                    local durable=owner=='rewrite-profile' and rewrite_durable or rewrite_legacy_durable
                    for _,key in ipairs(keys)do resilience_cost.Get=resilience_cost.Get+credit(durable[key])end
                    return read(self,keys)
                end
                local atomic=storage.TransactSetAndWait
                storage.TransactSetAndWait=function(self,values)
                    for _,raw in pairs(values)do resilience_cost.Set=resilience_cost.Set+2*credit(raw)end
                    return atomic(self,values)
                end
            end
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_kicks==0)
            assert(#rewrite_unexpected_io==0,'unmetered storage API used')
        ''')
        return json.loads(case.lua.eval('_HttpService:JSONEncode(resilience_cost)'))

    def test_normal_login_credit_model_does_not_increase_against_live_base(self):
        physical = self.copied_domains()
        before = self.normal_cost(physical, old=True)
        after = self.normal_cost(physical, old=False)
        for group in ('Get', 'Set', 'Delete'):
            self.assertLessEqual(after[group], before[group], group + ' normal login credit regression')
        print('RESILIENCE_NORMAL_LOGIN_CREDITS ' + json.dumps({'baseline': before, 'candidate': after,
            'scope': 'one representative login; remaining normal gameplay paths are separate requirements'}))


if __name__ == '__main__':
    unittest.main(verbosity=2)
