"""Frozen manual loot receipts survive duplicate claims and minimal headers without another grant."""
import json
import unittest
import manual_claim_recovery_regression as claims


class ManualClaimReceiptRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        claims.ManualClaimRecoveryRegression.setUpClass.__func__(cls)
        cls.harness.load_class('SettlementRewardSupportLogic', {'BuildHistorySummary'})

    def setUp(self):
        claims.ManualClaimRecoveryRegression.setUp(self)
        self.lua.execute('''
            local d=runState:GetData()
            d.run.settlement.cargo.items={{kind='EQUIPMENT',templateId='boss-sword',quantity=1},
                {kind='SKILL_STONE',templateId='skill_stone.boss',quantity=1},
                {kind='CONSUMABLE',templateId='engraving_refine_stone_free',quantity=2}}
            d.run.settlement.cargo.manaSettlement={rows={{resourceId='low_mana_stone',quantity=2,mesoAmount=100}},totalMeso=100}
            d.run.settlement.cargo.mesoBonus={baseMeso=5,bonusMeso=0,totalMeso=5}
            runState:RestorePayload(_HttpService:JSONEncode(d))
        ''')

    def test_original_and_saved_duplicate_return_the_same_items_without_grant(self):
        original = self.lua.execute('''
            local first=claimNormally();assert(#first.cargo.items==3)
            local original=_HttpService:JSONEncode(first.cargo)
            reloadClaimBoundary()
            return original
        ''')
        for action in ('claim-original', 'claim-new'):
            with self.subTest(action=action):
                self.lua.globals().receiptAction = action
                duplicate = self.lua.execute('''
                    local result=_ExplorationSettlementServiceLogic:ClaimManual(
                        owner,'private-owner','run-league',7,receiptAction)
                    assert(result.ok and result.duplicate)
                    assert(grants==1 and #writes==1 and resources:GetData().gold==25)
                    return _HttpService:JSONEncode(result.cargo)
                ''')
                # Object member order is not part of JSON identity; every cargo value is.
                self.assertEqual(json.loads(duplicate), json.loads(original))

    def test_minimal_claimed_header_reads_existing_matching_history_summary(self):
        self.lua.execute('''
            local first=claimNormally();local cargo=first.cargo
            _SettlementRewardPolicyLogic={GetExplorationParty=function() return nil end}
            local summary=_SettlementRewardSupportLogic:BuildHistorySummary(runState:GetData().run,{cargo=cargo})
            history:RestorePayload(_HttpService:JSONEncode({entries={['private-settlement']={runId='run-league',summary=summary}}}))
            local d=runState:GetData();d.run.settlement.cargo=nil
            runState:RestorePayload(_HttpService:JSONEncode(d));local before=runState.PayloadJson
            local result=_ExplorationSettlementServiceLogic:ClaimManual(owner,'private-owner','run-league',7,'recovered')
            assert(result.ok and result.duplicate and #result.cargo.items==3)
            assert(result.cargo.items[2].templateId=='skill_stone.boss' and result.cargo.items[3].quantity==2)
            assert(result.cargo.manaSettlement.totalMeso==100 and result.cargo.gold==5)
            assert(grants==1 and #writes==1 and runState.PayloadJson==before)
            local bad=history:GetData();bad.entries['private-settlement'].runId='other-run'
            history:RestorePayload(_HttpService:JSONEncode(bad))
            result=_ExplorationSettlementServiceLogic:ClaimManual(owner,'private-owner','run-league',7,'wrong-history')
            assert(result.cargo==nil and grants==1)
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
