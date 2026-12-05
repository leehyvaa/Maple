"""Existing donation business, account storage and shared CAS through automatic continuation."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'economy'))
import alliance_donation_regression as base
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'league'))
import alliance_shop_commit_outcome_regression as shop


class AllianceContinuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base.AllianceDonationRegression.setUpClass()

    def setUp(self):
        self.fixture=base.AllianceDonationRegression();self.fixture.setUp()
        self.h,self.lua=self.fixture.h,self.fixture.lua
        self.h.load_class('EndgameApplicationSupportLogic', {'SupportDonateAlliance', 'ReconcileConfirmedAccountWrite'})
        self.h.load_class('PlayerSaveCoordinatorComponent', {'QueueBusinessContinuation','BuildPersistenceContext','ScheduleWriteRecovery'})
        self.lua.execute('''
            for _,name in ipairs({'QueueBusinessContinuation','BuildPersistenceContext','ScheduleWriteRecovery'})do
                coordinator[name]=_PlayerSaveCoordinatorComponent[name]
            end
            _ResiliencePolicyLogic={IsEnabled=function()return true end}
            notifications=0
            bridge.ReceiveBusinessReconciliation=function(_,id,operation,storageOperation,family)
                assert(family=='ALLIANCE_FINANCIAL');notifications=notifications+1
            end
            function resume_alliance()
                local pending=coordinator._T.pendingBusinessContinuations.ALLIANCE_FINANCIAL
                assert(pending~=nil,'confirmed debit has no automatic continuation')
                _UtilLogic.ElapsedSeconds=pending.nextCheckAt
                _PersistenceRecoverySupportLogic:ResumeBusinessContinuation(coordinator:BuildPersistenceContext(),'ALLIANCE_FINANCIAL')
            end
        ''')

    def test_shared_error_does_not_refund_and_recovers_without_new_client_mutation(self):
        for mode in ('ERROR','ERROR_COMMITTED','EXCEPTION','EXCEPTION_COMMITTED','CONFLICT'):
            with self.subTest(mode=mode):
                self.setUp();self.lua.globals().shared_mode=mode
                self.lua.execute('''
                    local failed=donate();assert(failed and not failed.ok)
                    assert(balances().wallet==90 and balances().receipt=='DEBITED')
                    assert(manager.RequestReady and not coordinator.WriteInProgress and not coordinator.OperationInProgress)
                    local sharedBefore=shared_writes
                    shared_mode='OK';resume_alliance()
                    assert(coordinator._T.pendingBusinessContinuations.ALLIANCE_FINANCIAL==nil)
                    local state=balances();assert(state.wallet==90 and state.treasury==1010 and state.receipt=='COMMITTED')
                    assert(state.contribution==40)
                    local writesBefore=writes
                    assert(donate().ok and writes==writesBefore)
                ''')

    def test_catalog_limit_reduction_does_not_reject_already_debited_amount(self):
        self.lua.execute('''
            shared_mode='ERROR';assert(not donate().ok)
            alliance_rules.DONATION_AMOUNT_MAX=1
            shared_mode='OK';resume_alliance()
            assert(balances().wallet==90 and balances().treasury==1010 and balances().receipt=='COMMITTED')
        ''')

    def test_fingerprint_mismatch_never_invents_amount_or_shared_payment(self):
        self.lua.execute('''
            shared_mode='ERROR';assert(not donate().ok)
            local d=resources:CreateWorkingCopy()
            d.financialOps[financial_key].fingerprint='DONATE|probe-alliance|different-profile|999'
            resources:ReplaceData(d)
            local oldWrites,oldShared=writes,shared_writes
            resume_alliance()
            assert(writes==oldWrites and shared_writes==oldShared)
            assert(coordinator._T.pendingBusinessContinuations.ALLIANCE_FINANCIAL.requiresRepair)
        ''')

    def test_next_login_discovers_saved_debit_with_zero_discovery_io(self):
        self.lua.execute('''
            shared_mode='ERROR';assert(not donate().ok)
            fresh_load();shared_mode='OK'
            local beforeReads,beforeWrites=shared_reads,writes
            _PersistenceRecoverySupportLogic:DiscoverSavedBusinessContinuations(coordinator:BuildPersistenceContext())
            assert(shared_reads==beforeReads and writes==beforeWrites)
            resume_alliance()
            assert(balances().wallet==90 and balances().receipt=='COMMITTED' and balances().treasury==1010)
            _PersistenceRecoverySupportLogic:DiscoverSavedBusinessContinuations(coordinator:BuildPersistenceContext())
            assert(coordinator._T.pendingBusinessContinuations.ALLIANCE_FINANCIAL==nil)
        ''')


class AllianceShopContinuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shop.AllianceShopCommitOutcome.setUpClass()

    def setUp(self):
        self.fixture=shop.AllianceShopCommitOutcome();self.fixture.setUp()
        self.h,self.lua=self.fixture.h,self.fixture.lua
        self.h.load_class('EndgameApplicationSupportLogic',{'ReconcileConfirmedAccountWrite'})
        self.h.load_class('PlayerSaveCoordinatorComponent',{'QueueBusinessContinuation','BuildPersistenceContext'})
        self.lua.execute('''
            _ResiliencePolicyLogic={IsEnabled=function()return true end}
            for _,name in ipairs({'QueueBusinessContinuation','BuildPersistenceContext'})do
                coordinator[name]=_PlayerSaveCoordinatorComponent[name]
            end
            shopAckFailure='OK';shopNotifications=0
            bridge._T.authorizedRequestId='shop-action-0001'
            bridge._T.activeOperation='RequestPurchaseAllianceShop'
            bridge.ReceiveBusinessReconciliation=function(_,id,operation,storage,family)
                assert(id=='shop-action-0001' and operation=='RequestPurchaseAllianceShop' and family=='ALLIANCE_FINANCIAL')
                shopNotifications=shopNotifications+1
            end
            local execute=_EndgameAllianceCommandLogic.ExecuteAllianceCommand
            _EndgameAllianceCommandLogic.ExecuteAllianceCommand=function(self,id,profile,action,arg,amount,op)
                if action=='SHOP_ACK' then shared_mode=shopAckFailure end
                return execute(self,id,profile,action,arg,amount,op)
            end
            function resume_shop()
                local pending=coordinator._T.pendingBusinessContinuations.ALLIANCE_FINANCIAL
                assert(pending~=nil,'durable shop grant has no automatic continuation')
                _UtilLogic.ElapsedSeconds=pending.nextCheckAt
                _PersistenceRecoverySupportLogic:ResumeBusinessContinuation(coordinator:BuildPersistenceContext(),'ALLIANCE_FINANCIAL')
            end
        ''')

    def test_shared_ack_failure_recovers_without_regrant_or_current_catalog(self):
        for mode in ('ERROR','ERROR_COMMITTED','EXCEPTION','EXCEPTION_COMMITTED'):
            with self.subTest(mode=mode):
                self.setUp();self.lua.globals().shopAckFailure=mode
                self.lua.execute('''
                    local failed=purchase();assert(not failed.ok)
                    assert(_HttpService:JSONDecode(durable).wallet.expedition_token==110)
                    assert(resources:GetData().financialOps[financial_key].marketAckPending)
                    _AllianceEconomyDomainLogic.GetShopDefinition=function()error('old claim must not need catalog')end
                    shopAckFailure='OK';shared_mode='OK';resume_shop()
                    assert(coordinator._T.pendingBusinessContinuations.ALLIANCE_FINANCIAL==nil)
                    assertReservation('DELIVERED',20)
                    local d=_HttpService:JSONDecode(durable)
                    assert(d.wallet.expedition_token==110 and d.financialOps[financial_key].marketAckPending==false)
                    assert(shopNotifications==1)
                    local before=writes
                    assert(_EndgameApplicationSupportLogic:ReconcileConfirmedAccountWrite(owner).ok)
                    assert(writes==before and shopNotifications==1)
                ''')

    def test_mismatched_shared_claim_is_not_acknowledged_or_regranted(self):
        self.lua.execute('''
            shopAckFailure='ERROR';assert(not purchase().ok)
            local a=_HttpService:JSONDecode(shared_durable)
            a.shopClaims['shop-action-0001'].grantFingerprint='different'
            shared_durable=_HttpService:JSONEncode(a)
            shopAckFailure='OK';shared_mode='OK'
            local before=writes;resume_shop()
            assert(writes==before and shopNotifications==0)
            assert(coordinator._T.pendingBusinessContinuations.ALLIANCE_FINANCIAL.requiresRepair)
            assert(resources:GetData().financialOps[financial_key].marketAckPending)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
