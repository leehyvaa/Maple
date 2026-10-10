"""Authored detached-copy asset evaluation/apply contract; no account or native storage access."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class AssetMutationPlanTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('OperatorAssetMutationLogic')
        self.h.load_class('OperatorAccountFieldCatalogLogic')
        self.h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
        self.h.lua.execute('''
            mutation=_OperatorAssetMutationLogic
            resources={gold=10,wallet={token=8},dataVersion=4,extension=false}
            inventory={items={},stackables={ore=10},dataVersion=7,extension=false}
            function evaluate(assets)
                local result=mutation:Evaluate(resources,inventory,nil,nil,assets,true)
                assert(result.ok,result.code);return result
            end
        ''')

    def test_gold_effect_matches_the_revalidated_quantity_not_a_divergent_earlier_plan(self):
        self.h.lua.execute('''
            local plan=evaluate({{kind='GOLD',id='gold',quantity='5'}})
            plan.changes[1].quantity=100
            local result=mutation:Apply(resources,inventory,nil,nil,plan,true)
            assert(result.ok and result.changes[1].quantity==5,result.code)
            assert(resources.gold==5,'effect disagrees with its validated plan')
            assert(result.changes[1].before=='10' and result.changes[1].after=='5')
            assert(resources.extension==false and inventory.extension==false)
        ''')

    def test_stackable_effect_and_receipt_change_use_the_same_revalidated_plan(self):
        self.h.lua.execute('''
            local plan=evaluate({{kind='STACKABLE',id='ore',quantity='2'}})
            plan.changes[1].quantity=7
            local result=mutation:Apply(resources,inventory,nil,nil,plan,true)
            assert(result.ok and result.changes[1].quantity==2,result.code)
            assert(inventory.stackables.ore==8,'effect disagrees with returned committed changes')
            assert(result.changes[1].before=='10' and result.changes[1].after=='8')
        ''')

    def test_failed_revalidation_preserves_every_detached_copy(self):
        self.h.lua.execute('''
            local plan=evaluate({{kind='GOLD',id='gold',quantity='5'}, {kind='STACKABLE',id='ore',quantity='2'}})
            resources.gold=4
            local beforeResources=_HttpService:JSONEncode(resources)
            local beforeInventory=_HttpService:JSONEncode(inventory)
            local result=mutation:Apply(resources,inventory,nil,nil,plan,true)
            assert(not result.ok and result.code=='INSUFFICIENT_ASSET',result.code)
            assert(_HttpService:JSONEncode(resources)==beforeResources)
            assert(_HttpService:JSONEncode(inventory)==beforeInventory)
        ''')

    def test_valid_mixed_plan_keeps_original_effect_and_zero_stack_removal(self):
        self.h.lua.execute('''
            local plan=evaluate({{kind='GOLD',id='gold',quantity='5'}, {kind='STACKABLE',id='ore',quantity='10'}})
            local result=mutation:Apply(resources,inventory,nil,nil,plan,true)
            assert(result.ok and resources.gold==5 and inventory.stackables.ore==nil,result.code)
            assert(result.changes[1].after=='5' and result.changes[2].after=='0')
            assert(resources.wallet.token==8 and resources.extension==false and inventory.extension==false)
            assert(resources.dataVersion==5 and inventory.dataVersion==8)
        ''')

    def test_released_graded_crystal_plan_reclaims_only_the_selected_share(self):
        self.h.lua.execute('''
            for _,case in ipairs({
                {'dimension_crystal','5',15,7,'13','8'},
                {'paid_dimension_crystal','3',17,4,'7','4'}})do
                resources.wallet.dimension_crystal=20;resources.paidDimensionCrystal=7
                local plan=evaluate({{kind='WALLET',id=case[1],quantity=case[2]}})
                local result=mutation:Apply(resources,inventory,nil,nil,plan,true)
                assert(result.ok,result.code)
                assert(resources.wallet.dimension_crystal==case[3] and resources.paidDimensionCrystal==case[4])
                assert(result.changes[1].id==case[1] and result.changes[1].before==case[5] and result.changes[1].after==case[6])
                assert(resources.wallet.token==8 and resources.extension==false)
            end
        ''')


if __name__ == '__main__':
    unittest.main()
