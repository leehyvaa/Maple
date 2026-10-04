"""Regional permissions on the actual instant-complete entry and natural claim path."""
import unittest
import csv
from scout_instant_deadline_regression import ScoutInstantDeadlineRegression
from scout_instant_deadline_regression import ROOT


class ScoutRegionalClaimRegression(unittest.TestCase):
    def setUp(self):
        ScoutInstantDeadlineRegression.setUp(self)
        self.h.load_class('PaidRandomPolicyLogic')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CommerceRuleData.csv').open(encoding='utf-8-sig') as source:
            rules = {row['ruleId']: {'integerValue': int(row['integerValue'])} for row in csv.DictReader(source)}
        self.lua.globals()._MonetizationCatalogLogic.Rules = self.lua.table_from(rules, recursive=True)
        self.lua.globals()._MonetizationCatalogLogic.CatalogReady = True
        self.lua.execute('''
        restricted = true
        _PolicyService={GetPolicyInfoForUserAsync=function(_,id,callback)
            callback({ArePaidRandomItemsRestricted=restricted})
        end}
        function sourceJob(free)
            local data=pending:CreateWorkingCopy()
            data.lifecycle.jobs.JOB_1.costSnapshot=free and {scout_ticket_free=1} or {scout_ticket=1}
            pending:ReplaceData(data)
            initial,saved=payloads(),payloads()
            _PaidRandomPolicyLogic:OnEndPlay()
        end
        ''')

    def tearDown(self):
        ScoutInstantDeadlineRegression.tearDown(self)

    def test_true_can_spend_paid_accelerator_on_a_free_draw(self):
        self.lua.execute('''
        fixture(1000,"RUNNING",3);sourceJob(true)
        local result=instant()
        assert(result.ok,result.code);assertClaimed(2)
        local after=payloads();assert(instant().ok);assertUnchanged(after)
        assert(generated==1 and saveAttempts==1)
        ''')

    def test_true_free_natural_completion_and_duplicate_reveal_succeed(self):
        self.lua.execute('''
        fixture(0,"RUNNING",3);sourceJob(true)
        local result=instant()
        assert(result.ok,result.code);assertClaimed(3)
        local after=payloads()
        assert(instant().ok);assertUnchanged(after)
        assert(generated==1 and saveAttempts==1)
        ''')

    def test_true_free_acceleration_preserves_paid_stock_and_retries_once(self):
        self.lua.execute('''
        fixture(1000,"RUNNING",3);sourceJob(true)
        local d=resources:CreateWorkingCopy();d.wallet.promotion_speed_ticket_free=1
        resources:ReplaceData(d);initial,saved=payloads(),payloads()
        saveFails=true
        assert(instant().code=='SAVE_FAILED');assertUnchanged(initial)
        saveFails=false
        assert(instant().ok);assertClaimed(3)
        assert(resources:GetData().wallet.promotion_speed_ticket_free==0)
        assert(pending:GetData().lifecycle.jobs.JOB_1.instantCostSnapshot.promotion_speed_ticket_free==1)
        local after=payloads();assert(instant().ok);assertUnchanged(after)
        assert(saveAttempts==2)
        security_error_logs={}
        ''')

    def test_free_accelerator_does_not_allow_paid_job(self):
        self.lua.execute('''
        fixture(1000,"RUNNING",3);sourceJob(false)
        local d=resources:CreateWorkingCopy();d.wallet.promotion_speed_ticket_free=1
        resources:ReplaceData(d)
        local before=payloads()
        assert(instant().code=='PAID_RANDOM_RESTRICTED')
        assertUnchanged(before);assert(generated==0 and saveAttempts==0)
        ''')

    def test_true_paid_ready_job_cannot_roll(self):
        self.lua.execute('''
        fixture(-1,"READY",3);sourceJob(false)
        local before=payloads()
        local result=instant()
        assert(not result.ok and result.code=="PAID_RANDOM_RESTRICTED",result.code)
        assertUnchanged(before);assert(generated==0 and saveAttempts==0)
        ''')

    def test_false_paid_acceleration_preserves_existing_atomic_claim(self):
        self.lua.execute('''
        restricted=false
        fixture(1000,"RUNNING",3);sourceJob(false)
        local result=instant()
        assert(result.ok,result.code);assertClaimed(2)
        assert(generated==1 and saveAttempts==1)
        ''')

    def test_maker_nil_does_not_block_paid_draw_completion_or_accelerator(self):
        self.lua.execute('''
        _PolicyService.GetPolicyInfoForUserAsync=function(_,id,callback) callback(nil) end
        fixture(1000,"RUNNING",3);sourceJob(false)
        local result=instant()
        assert(result.ok,result.code);assertClaimed(2)
        assert(generated==1 and saveAttempts==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
