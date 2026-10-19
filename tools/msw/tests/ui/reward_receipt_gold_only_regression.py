"""Receipt item rows survive the meso sequence, and the receipt shows meso only in its own center panel.

2026-10-15: the top-right wallet stand-in (SettlementHudProxy) and the coins flying into it were removed.
"""
import unittest
import reward_settlement_presentation_regression as receipts


class RewardReceiptGoldOnlyRegression(unittest.TestCase):
    def setUp(self):
        receipts.RewardSettlementRegression.setUp(self)
        self.h.classes.pop('ResourceHudPresentationLogic',None)
        self.h.load_class('ResourceHudPresentationLogic',{'BuildGoldOnlyText','ApplyGoldOnly'})

    def test_boss_items_stay_visible_after_mana_conversion_without_wallet_panel(self):
        self.h.lua.execute('''
            local p=receipt(2,100);p.energy={current=90,max=100};p.wallet={dimension_crystal=1000}
            p.cargo.items={{kind='EQUIPMENT',templateId='boss-sword',quantity=1},
                {kind='SKILL_STONE',templateId='skill_stone.boss',quantity=1}}
            v:OpenFinalSettlement(p);assert(#v.CurrentSummary.rows==5)
            assert(v.SettlementHudProxy==nil and v.SettlementHudGoldText==nil and v.FlyingCoinTemplate==nil)
            -- 2026-10-11: lowered entrance, card deal and a 1 s hold come first, so it ends within 4 s.
            advance(4.0);assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='500')
            assert(#v.CurrentSummary.rows==3 and not v.EmptyText.Entity.Enable)
            assert(v.CurrentSummary.rows[2].templateId=='boss-sword')
            assert(v.CurrentSummary.rows[3].templateId=='skill_stone.boss')
        ''')

    def test_skip_and_reduced_motion_land_on_the_receipt_meso_total(self):
        self.h.lua.execute('''
            local p=receipt(1,0);v:OpenFinalSettlement(p);v:Confirm()
            assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='300')
            reduced=true;p=receipt(0,0);v:OpenFinalSettlement(p)
            assert(not v.SettlementSequenceRunning and v.SettlementMesoAmount.Text=='200')
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
