"""An uncertain personal grant must keep its shared shop reservation.

Actual application/claim/Resources/UoW/coordinator execute. Native IO uses the
existing donation fixture's committed-error/ACK ports; no native DB or Maker.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/economy'))
import alliance_donation_regression as DONATION


class AllianceShopCommitOutcome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        DONATION.AllianceDonationRegression.setUpClass()
        cls.h, cls.lua = DONATION.AllianceDonationRegression.h, DONATION.AllianceDonationRegression.lua
        cls.h.load_class('EndgameApplicationSupportLogic', {
            'SupportPurchaseAllianceShop', 'SupportAcknowledgeAllianceShopGrant'})
        cls.h.load_class('AllianceEconomyDomainLogic', {'PurchaseShop', 'CancelShopReservation', 'AcknowledgeShopDelivery'})
        cls.h.load_class('AsyncSnapshotLogic', {'CopyValue'})

    def setUp(self):
        DONATION.AllianceDonationRegression().setUp()
        self.lua.execute("""
            financial_key='alliance-shop:shop-action-0001'
            _AllianceEconomyDomainLogic.GetShopDefinition=function(_,id)
                return {ok=true,itemId=id,contributionCost=10,grant={expedition_token=10},grantFingerprint='catalog-grant-v1'}
            end
            function purchase()
                return _EndgameApplicationSupportLogic:SupportPurchaseAllianceShop(owner,'probe-alliance','shop-item','shop-action-0001')
            end
            function assertReservation(status,contribution)
                local shared=_HttpService:JSONDecode(shared_durable)
                assert(shared.shopClaims['shop-action-0001'].status==status,shared.shopClaims['shop-action-0001'].status)
                assert(shared.members['login-test-profile'].contribution==contribution)
            end
        """)

    def test_submitted_uncertain_outcomes_keep_reservation_and_reload_pays_once(self):
        for mode in ('ERROR', 'ERROR_COMMITTED', 'ACK_COMMITTED', 'EXCEPTION', 'EXCEPTION_COMMITTED'):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().shopMode = mode
                self.lua.execute("""
                    local before=resources.PayloadJson
                    stage_modes.GRANTED=shopMode
                    local failed=purchase()
                    assert(not failed.ok and failed.code=='ALLIANCE_SHOP_GRANT_SAVE_FAILED',failed.code)
                    assertReservation('RESERVED',20)
                    assert(failed.retryable and not failed.personalSaveOk and failed.durable)
                    assert(resources.PayloadJson==before)
                    assert(manager.RequestReady and manager.LoadSucceeded)
                    assert(not coordinator:CanWriteDomains({'Resources'}))
                    local committed=shopMode:find('COMMITTED',1,true)~=nil
                    local saved=_HttpService:JSONDecode(durable)
                    assert(saved.wallet.expedition_token==(committed and 110 or 100))
                    fresh_load();stage_modes={}
                    local restored=purchase()
                    assert(restored.ok and restored.personalSaveOk,restored.code)
                    assertReservation('DELIVERED',20)
                    assert(_HttpService:JSONDecode(durable).wallet.expedition_token==110)
                    local saved_writes=writes
                    assert(purchase().ok)
                    assert(writes==saved_writes and _HttpService:JSONDecode(durable).wallet.expedition_token==110)
                """)

    def test_proven_before_submit_failure_can_cancel_without_grant(self):
        self.lua.execute("""
            stage_modes.GRANTED='CODEC'
            local before=resources.PayloadJson
            local witness=coordinator:GetAtomicOwnerWriteWitness()
            local failed=purchase()
            assert(not failed.ok and failed.code=='ALLIANCE_SHOP_GRANT_SAVE_FAILED')
            assertReservation('CANCELLED',30)
            assert(coordinator:GetAtomicOwnerWriteWitness()==witness,'codec failure submitted owner bytes')
            assert(writes==0 and manager.RequestReady and resources.PayloadJson==before)
            assert(_HttpService:JSONDecode(durable).wallet.expedition_token==100)
        """)

    def test_unknown_submission_evidence_preserves_reservation(self):
        self.lua.execute("""
            coordinator.GetAtomicOwnerWriteWitness=false
            stage_modes.GRANTED='CODEC'
            local failed=purchase()
            assert(not failed.ok and failed.retryable)
            assertReservation('RESERVED',20)
            assert(writes==0 and _HttpService:JSONDecode(durable).wallet.expedition_token==100)
            coordinator.GetAtomicOwnerWriteWitness=nil
        """)

    def test_disabled_catalog_does_not_block_frozen_reservation_recovery(self):
        self.lua.execute("""
            stage_modes.GRANTED='ERROR_COMMITTED'
            assert(not purchase().ok)
            assertReservation('RESERVED',20)
            fresh_load();stage_modes={}
            _AllianceEconomyDomainLogic.GetShopDefinition=function() return {ok=false} end
            local recovered=purchase()
            assert(recovered.ok,recovered.code)
            assertReservation('DELIVERED',20)
            assert(_HttpService:JSONDecode(durable).wallet.expedition_token==110)
            local saved_writes=writes
            assert(purchase().ok and writes==saved_writes)
            local other=_AllianceEconomyDomainLogic:PurchaseShop(
                _HttpService:JSONDecode(shared_durable),'login-test-profile','shop-item',0,'new-shop-action')
            assert(not other.ok and other.code=='ALLIANCE_SHOP_ITEM_NOT_FOUND')
        """)

    def test_retry_failure_cannot_refund_previously_paid_reservation(self):
        self.lua.execute("""
            stage_modes.GRANTED='ERROR_COMMITTED'
            assert(not purchase().ok)
            assertReservation('RESERVED',20)
            fresh_load();stage_modes={}
            local original=owner.GetComponent
            owner.GetComponent=function(self,key)
                if key=='script.PlayerResourceComponent' then return nil end
                return original(self,key)
            end
            local unavailable=purchase()
            owner.GetComponent=original
            assert(not unavailable.ok and unavailable.code=='ALLIANCE_RESOURCE_DOMAIN_MISSING')
            assertReservation('RESERVED',20)
            assert(unavailable.retryable and unavailable.durable)
            assert(purchase().ok)
            assertReservation('DELIVERED',20)
            assert(_HttpService:JSONDecode(durable).wallet.expedition_token==110)
        """)

    def test_delivered_shared_claim_survives_personal_receipt_eviction(self):
        self.lua.execute("""
            assert(purchase().ok)
            assertReservation('DELIVERED',20)
            local uow=_PersistenceUnitOfWorkLogic:Begin(owner,{
                {target=resources,domainKey=_PersistenceDomainRegistryLogic.ResourcesKey}})
            assert(uow.ok)
            for n=1,probe_limit do
                assert(resources:GrantWalletOperation('later-grant:'..n,'later|'..n,{expedition_token=1}).ok)
            end
            assert(_PersistenceUnitOfWorkLogic:Commit(uow,{reason='TEST_RECEIPT_EVICTION',forceSave=false}).ok)
            assert(resources:GetData().financialOps[financial_key]==nil,'terminal receipt not evicted')
            fresh_load()
            local before=_HttpService:JSONDecode(durable).wallet.expedition_token
            local saved_writes=writes
            local replay=purchase()
            assert(replay.ok and replay.personalSaveOk)
            assertReservation('DELIVERED',20)
            assert(_HttpService:JSONDecode(durable).wallet.expedition_token==before,'delivered shop granted twice')
            assert(writes==saved_writes,'completed replay wrote personal bytes')
        """)

    def test_unknown_claim_state_cannot_be_treated_as_an_unpaid_reservation(self):
        self.lua.execute("""
            local reserved=_EndgameAllianceCommandLogic:ExecuteAllianceCommand(
                'probe-alliance','login-test-profile','SHOP','shop-item',0,'shop-action-0001')
            assert(reserved.ok)
            local shared=_HttpService:JSONDecode(shared_durable)
            shared.shopClaims['shop-action-0001'].status='FUTURE_STATE'
            shared_durable=_HttpService:JSONEncode(shared)
            local before,personal=shared_durable,durable
            local saved_writes=writes
            local failed=purchase()
            assert(not failed.ok and failed.code=='ALLIANCE_SHOP_STATE_INVALID',failed.code)
            assert(durable==personal and writes==saved_writes,'unknown shared state paid a grant')
            assert(shared_durable==before,'unknown claim state rewritten')
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
