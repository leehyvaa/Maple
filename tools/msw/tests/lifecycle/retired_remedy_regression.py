"""Retired remedies: authored acquisition, old saved balances, stale client use and inventory view."""
from pathlib import Path
import csv
import json
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness
REMEDIES={'minor_remedy','major_remedy'}

def rows(name):
    with (ROOT/'RootDesk/MyDesk/Data/Catalogs'/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

class RetiredRemedyRegression(unittest.TestCase):
    def test_authored_acquisition_and_display_are_removed(self):
        for name,key in [('ShopProductData.csv','grantItemId'),('EntitlementProductData.csv','walletKey'),
                         ('GrowthItemCatalogData.csv','itemId')]:
            for row in rows(name):
                if row.get(key) in REMEDIES or 'REMEDY' in row.get('productId',''):
                    self.assertEqual(row['enabled'],'false',(name,row))
        for row in rows('ObjectiveDefinitionData.csv'):
            self.assertFalse(any(item in json.dumps(row) for item in REMEDIES))

    def test_old_wallet_ids_remain_known_but_have_no_effect_or_starting_grant(self):
        saved_ids={r['itemId']:r for r in rows('ResourceLedgerData.csv')}
        for item in REMEDIES:
            row=saved_ids[item]
            self.assertEqual((row['enabled'],row['store'],row['category']),('true','WALLET','LEGACY'))
            self.assertEqual((row['initialAmount'],row['makerTestMinimum'],row['effectKind'],row['effectValue']),('0','0','',''))

    def test_stale_requests_cannot_touch_character_or_wallet_and_old_balances_are_hidden(self):
        h=create_harness()
        h.load_class('SkillEquipmentApplicationLogic',{'UseInjuryRemedy','Result'})
        h.load_class('ExpeditionMaintenanceActionControllerLogic',{'UseInjuryRemedyExplicit'})
        h.load_class('ExpeditionMaintenanceGrowthItemPolicyLogic',{'BuildGrowthItemView','DecorateGrowthSlots'})
        h.lua.execute("""
            local owner={GetComponent=function() error('retired remedy touched account') end}
            for _,item in ipairs({'minor_remedy','major_remedy'}) do
                local result=_SkillEquipmentApplicationLogic:UseInjuryRemedy(owner,'hero',item,'old-action')
                assert(not result.ok and result.code=='ITEM_RETIRED' and result.payloadJson=='')
                result=_ExpeditionMaintenanceActionControllerLogic:UseInjuryRemedyExplicit({}, {}, item, nil)
                assert(not result.handled and result.code=='ITEM_RETIRED')
            end
            local view=_ExpeditionMaintenanceGrowthItemPolicyLogic
            for _,method in ipairs({'GetSkillRuleSnapshot','FindFragmentExchange','FindEngravingCandidate',
                'AppendGrowthFragmentSlots','AppendGrowthAwakeningSlots','AppendGrowthEngravingSlots'}) do
                view[method]=function() return nil end
            end
            view.FindOwnedSkillStone=function() return '' end
            view.FindAwakeningTier=function() return '' end
            _GrowthItemCatalogLogic={GetSnapshot=function() return {} end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            local snapshot={wallet={minor_remedy=5,major_remedy=9}}
            local result=view:BuildGrowthItemView(snapshot,{injury={severity='HEAVY'}},'hero','','CONSUMABLE')
            assert(#result.slots==0 and not result.remedyEnabled)
            assert(snapshot.wallet.minor_remedy==5 and snapshot.wallet.major_remedy==9)
        """)

if __name__=='__main__': unittest.main(verbosity=2)
