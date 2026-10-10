"""Receipt item rows and every gold animation use authored final UI methods and the actual meso formatter."""
import unittest
import reward_settlement_presentation_regression as receipts


class RewardReceiptGoldOnlyRegression(unittest.TestCase):
    def setUp(self):
        receipts.RewardSettlementRegression.setUp(self)
        self.h.classes.pop('ResourceHudPresentationLogic',None)
        self.h.load_class('ResourceHudPresentationLogic',{'BuildGoldOnlyText','ApplyGoldOnly'})

    def test_boss_items_stay_visible_after_mana_conversion_and_gold_animation(self):
        self.h.lua.execute('''
            local p=receipt(2,100);p.energy={current=90,max=100};p.wallet={dimension_crystal=1000}
            p.cargo.items={{kind='EQUIPMENT',templateId='boss-sword',quantity=1},
                {kind='SKILL_STONE',templateId='skill_stone.boss',quantity=1}}
            v:OpenFinalSettlement(p);assert(#v.CurrentSummary.rows==5)
            local function assertGoldOnly(value)
                assert(v.SettlementHudGoldText.Text==_ResourceHudPresentationLogic:BuildGoldOnlyText(value))
                assert(not v.SettlementHudGoldText.Text:find('에너지',1,true))
                assert(not v.SettlementHudGoldText.Text:find('차원',1,true))
                assert(not v.SettlementHudGoldText.Text:find('90/100',1,true))
            end
            -- 2026-10-10: the conversion first waits for the shown screen to settle, so it ends within 2.9 s.
            assertGoldOnly(1000);advance(2.9);assertGoldOnly(1500)
            assert(#v.CurrentSummary.rows==3 and not v.EmptyText.Entity.Enable)
            assert(v.CurrentSummary.rows[2].templateId=='boss-sword')
            assert(v.CurrentSummary.rows[3].templateId=='skill_stone.boss')
        ''')

    def test_skip_and_reduced_motion_keep_only_the_final_meso_balance(self):
        self.h.lua.execute('''
            local p=receipt(1,0);v:OpenFinalSettlement(p);v:Confirm()
            assert(v.SettlementHudGoldText.Text==_ResourceHudPresentationLogic:BuildGoldOnlyText(1300))
            reduced=true;p=receipt(0,0);v:OpenFinalSettlement(p)
            assert(v.SettlementHudGoldText.Text==_ResourceHudPresentationLogic:BuildGoldOnlyText(1200))
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
