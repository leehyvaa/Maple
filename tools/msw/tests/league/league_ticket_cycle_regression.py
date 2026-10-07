"""Free-grant cadence must not reset already-current paid recharge history.

Runs authored ticket/application/UoW/Resources and UTC boundary methods with
copied schema-1 records and the existing fixture's native storage port.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/league'))
import league_transaction_review as FIXTURE


class LeagueTicketCycles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        FIXTURE.LeagueTransactionReview.setUpClass()
        cls.h, cls.lua = FIXTURE.LeagueTransactionReview.harness, FIXTURE.LeagueTransactionReview.lua
        cls.clock = cls.h.load_class('UtcSchedulePolicyLogic')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LeagueRuleData.csv').open(encoding='utf-8-sig') as stream:
            cls.rules = {row['ruleKey']: int(row['value']) for row in csv.DictReader(stream)
                         if row['ruleKey'].startswith('TICKET_')}

    def setUp(self):
        FIXTURE.LeagueTransactionReview().setUp()
        self.lua.globals().realClock = self.clock
        self.lua.globals().ticketRules = self.lua.table_from(self.rules)
        self.lua.execute('''
            _UtcSchedulePolicyLogic=realClock
            now=20000*86400000+1000
            DateTime={UtcNow={Elapsed=realClock.UnixEpochOffsetMs+now}}
            local originalRule=_LeagueCatalogLogic.GetRuleInteger
            _LeagueCatalogLogic.GetRuleInteger=function(self,key)
                if ticketRules[key]~=nil then return ticketRules[key] end
                return originalRule(self,key)
            end
            current=_UtcSchedulePolicyLogic:GetCycleId('DAY',now)
            prior=_UtcSchedulePolicyLogic:GetCycleId('DAY',now-86400000)
            future=_UtcSchedulePolicyLogic:GetCycleId('DAY',now+86400000)
            function setTicket(grantCycle,rechargeCycle,count,balance)
                local data=_HttpService:JSONDecode(league:BuildDefaultPayload())
                data.ticket={grantCycleId=grantCycle,rechargeCycleId=rechargeCycle,rechargeCount=count,balance=balance,
                    paidReceipt={operationId='existing-paid-operation',quantity=5}}
                league:Hydrate(_HttpService:JSONEncode(data))
            end
        ''')

    def test_old_free_grant_marker_cannot_reopen_current_paid_daily_limit(self):
        self.lua.execute('''
            setTicket(prior,current,ticketRules.TICKET_RECHARGE_DAILY_LIMIT,0)
            local beforeLeague,beforeResources=league.PayloadJson,resources.PayloadJson
            local result=purchase('paid-limit-must-stay-closed')
            assert(not result.ok and result.code=='LEAGUE_TICKET_RECHARGE_LIMIT',result.code)
            assert(#writes==0 and league.PayloadJson==beforeLeague and resources.PayloadJson==beforeResources)
            assert(league:GetData().ticket.paidReceipt.operationId=='existing-paid-operation')
        ''')

    def test_old_free_marker_preserves_future_paid_cycle_and_receipts_after_reload(self):
        self.lua.execute('''
            setTicket(prior,future,ticketRules.TICKET_RECHARGE_DAILY_LIMIT,0)
            local data=league:GetData()
            local refreshed=_LeagueTicketPolicyLogic:RefreshDailyGrant(data.ticket,now)
            assert(refreshed.changed and refreshed.granted==ticketRules.TICKET_DAILY_GRANT)
            assert(data.ticket.rechargeCycleId==future and data.ticket.rechargeCount==ticketRules.TICKET_RECHARGE_DAILY_LIMIT)
            league:Store(data);league:Hydrate(league.PayloadJson)
            local restored=league:GetData().ticket
            assert(restored.paidReceipt.quantity==5 and restored.rechargeCycleId==future)
            assert(not _LeagueTicketPolicyLogic:RefreshDailyGrant(restored,now).changed)
            assert(not _LeagueTicketPolicyLogic:EvaluateRecharge(restored,now).ok)
        ''')

    def test_current_free_marker_still_refreshes_expired_paid_cycle_for_view(self):
        self.lua.execute('''
            setTicket(current,prior,ticketRules.TICKET_RECHARGE_DAILY_LIMIT,15)
            local state=league:GetData().ticket
            local refreshed=_LeagueTicketPolicyLogic:RefreshDailyGrant(state,now)
            assert(refreshed.changed and refreshed.granted==0)
            assert(state.balance==15 and state.grantCycleId==current)
            assert(state.rechargeCount==0 and state.rechargeCycleId==current)
            local view=_LeagueTicketPolicyLogic:BuildTicketView(state,now)
            assert(view.rechargeRemaining==ticketRules.TICKET_RECHARGE_DAILY_LIMIT)
            assert(view.rechargeCost==ticketRules.TICKET_RECHARGE_COST)
            assert(not _LeagueTicketPolicyLogic:RefreshDailyGrant(state,now).changed)
        ''')

    def test_normal_both_expired_cycles_refresh_once_without_losing_paid_overflow(self):
        self.lua.execute('''
            setTicket(prior,prior,2,15)
            local state=league:GetData().ticket
            assert(_LeagueTicketPolicyLogic:RefreshDailyGrant(state,now).changed)
            assert(state.balance==15 and state.rechargeCount==0 and state.rechargeCycleId==current)
            assert(state.paidReceipt.quantity==5)
            assert(not _LeagueTicketPolicyLogic:RefreshDailyGrant(state,now).changed)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
