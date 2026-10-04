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
        h.load_class('ExpeditionMaintenanceGrowthItemPolicyLogic',{'BuildGrowthItemView','DecorateGrowthSlots','AppendUnlistedOwnedSlots'})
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

    def test_disabled_shop_rows_stay_out_of_the_sale_index_and_purchase(self):
        h = create_harness()
        shop = rows("ShopProductData.csv")
        h.load_class("MonetizationCatalogLogic", only={
            "LoadShopProductCatalog", "RegisterShopProduct", "EnsureLoaded", "FindShopProduct", "CopyValue"})
        h.load_class("CommerceEntitlementDomainLogic", only={"PurchaseShopProductState", "FindShopProduct"})
        h.lua.globals()._DataService = h.lua.table_from({"GetTable": lambda _, name: None})
        h.lua.globals()._ResourceLedgerCatalogLogic = h.lua.table_from({
            "Contains": lambda _, item_id: True,
            "GetStore": lambda _, item_id: "WALLET"})
        h.lua.globals().shopRows = h.lua.table_from({
            "GetRowCount": lambda _: len(shop),
            "GetCell": lambda _, index, key: shop[index - 1].get(key, ""),
        })
        h.lua.execute("""
            local loaded=_MonetizationCatalogLogic:LoadShopProductCatalog(shopRows)
            assert(loaded.ok)
            _MonetizationCatalogLogic.ShopProductById=loaded.shopProductById
            _MonetizationCatalogLogic.ShopProducts=loaded.shopProducts
            _MonetizationCatalogLogic.CatalogReady=true
            _EntitlementStateDomainLogic={EnsureData=function() return {ok=true} end}
            local retired={'CASH_MINOR_REMEDY','CASH_MAJOR_REMEDY','SUPPLY_MINOR_REMEDY','SUPPLY_MAJOR_REMEDY'}
            local wallet={dimension_crystal=100,expedition_token=1000,minor_remedy=0,major_remedy=0,promotion_speed_ticket=0}
            local resource={wallet=wallet,convenience={}}
            saleMiss, purchaseMiss = 0, 0
            for _, productId in ipairs(retired) do
                if _MonetizationCatalogLogic:FindShopProduct(productId)==nil then saleMiss=saleMiss+1 end
                local before=wallet.dimension_crystal+wallet.expedition_token
                local result=_CommerceEntitlementDomainLogic:PurchaseShopProductState(resource,{},{stackables={schemaVersion=1}},
                    productId,1,'retired-sale',1000)
                if not result.ok and result.code=='SHOP_PRODUCT_INVALID' and result.mutated~=true
                    and wallet.dimension_crystal+wallet.expedition_token==before
                    and wallet.minor_remedy==0 and wallet.major_remedy==0 then
                    purchaseMiss=purchaseMiss+1
                end
            end
            listedGrant=0
            for _, product in ipairs(loaded.shopProducts) do
                local grant=product.grantItemId or ''
                if grant=='minor_remedy' or grant=='major_remedy' then
                    listedGrant=listedGrant+1
                end
            end
            -- The promotion instant-complete ticket is sold again: 1 crystal or 200 expedition tokens.
            local cash=_MonetizationCatalogLogic:FindShopProduct('CASH_PROMOTION_SPEED')
            local supply=_MonetizationCatalogLogic:FindShopProduct('SUPPLY_PROMOTION_SPEED')
            ticketOffers = (cash~=nil and cash.grantItemId=='promotion_speed_ticket'
                and cash.currencyKey=='dimension_crystal' and cash.price==1 and 1 or 0)
                + (supply~=nil and supply.grantItemId=='promotion_speed_ticket'
                and supply.currencyKey=='expedition_token' and supply.price==200 and 1 or 0)
            counts={saleMiss,purchaseMiss,listedGrant,#retired,ticketOffers}
        """)
        self.assertEqual(list(h.lua.globals().counts.values()), [4, 4, 0, 4, 2])

    def test_starter_grant_adds_scout_tickets_only(self):
        h = create_harness()
        h.load_class("TutorialProgressSupportLogic", only={"GrantStarter"})
        h.lua.execute("""
            local resource = { PayloadJson = "{}" }
            function resource:CreateWorkingCopy()
                return { tutorialState = { grantGeneration = 1 }, dataVersion = 1 }
            end
            function resource:AddWalletOnce(operationId, amounts)
                grantOperationId = operationId
                local names = {}
                for key, value in pairs(amounts) do table.insert(names, key .. "=" .. tostring(value)) end
                table.sort(names)
                grantText = table.concat(names, ",")
                return { ok = true }
            end
            function resource:ApplySupportPayload() end
            function resource:RestorePayload() end
            local save = {}
            function save:MarkDomainDirty() end
            function save:SaveAtomicKeysAndWait() return true end
            local owner = {}
            function owner:GetComponent(name)
                if name == "script.PlayerResourceComponent" then return resource end
                if name == "script.PlayerSaveCoordinatorComponent" then return save end
                return nil
            end
            local result = _TutorialProgressSupportLogic:GrantStarter(owner, 1)
            grantOk, grantCode = result.ok, result.code
        """)
        g = h.lua.globals()
        self.assertTrue(g.grantOk)
        self.assertEqual(g.grantCode, "OK")
        self.assertEqual(g.grantOperationId, "tutorial-starter-grant:1")
        self.assertEqual(g.grantText, "promotion_speed_ticket=1,scout_ticket=1")

if __name__=='__main__': unittest.main(verbosity=2)
