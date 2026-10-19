"""Authored sale indexes and encounter handlers with explicit native/UI ports.

Host tests do not verify Maker rendering or published play.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

CATALOGS = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def rows(name):
    with (CATALOGS / name).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


class WingSaleHoldTests(unittest.TestCase):
    def test_sale_hold_removes_listing_and_rejects_stale_orders_without_debit(self):
        h = create_harness()
        h.load_class('MonetizationCatalogLogic', {'LoadShopProductCatalog', 'GetShopProducts', 'GetShopCosmeticProducts', 'FindShopProduct'})
        h.load_class('CommerceEntitlementDomainLogic', {'PurchaseShopProductState', 'FindShopProduct', 'GetWingCosmeticRuid'})
        h.load_class('CommerceEntitlementLogic', {'GetWingCosmeticRuid'})
        h.load_class('CharacterMetaApplicationLogic', {'BuildSnapshotWingCosmetics'})
        shop = rows('ShopProductData.csv')
        ledger = {row['itemId']: row for row in rows('ResourceLedgerData.csv')}
        h.lua.globals()._ResourceLedgerCatalogLogic = h.lua.table_from({
            'Contains': lambda _, key: key in ledger and ledger[key]['enabled'] == 'true',
            'GetStore': lambda _, key: ledger.get(key, {}).get('store', ''),
        })
        h.lua.globals().shopRows = h.lua.table_from({
            'GetRowCount': lambda _: len(shop),
            'GetCell': lambda _, index, key: shop[int(index) - 1].get(key, ''),
        })
        h.lua.execute('''
            local catalog = _MonetizationCatalogLogic
            local loaded = catalog:LoadShopProductCatalog(shopRows)
            assert(loaded.ok, 'real shop catalog must still load')
            catalog.ShopProductById = loaded.shopProductById
            catalog.ShopProducts = loaded.shopProducts
            catalog.ShopCosmeticProducts = loaded.shopCosmeticProducts
            catalog.CatalogReady = true
            -- Account normalization is an explicit port; disabled lookup must return before any grant/debit.
            _EntitlementStateDomainLogic = {EnsureData=function() return {ok=true} end}
            local held = {CASH_WING_AURORA=true, CASH_INHERITANCE_BOOSTER=true, SUPPLY_INHERITANCE_BOOSTER=true}
            for _, product in ipairs(catalog:GetShopProducts()) do assert(not held[product.productId]) end
            local resource = {wallet={dimension_crystal=100,expedition_token=1000},
                convenience={cosmetics={WING_AURORA_ANGEL=true}}}
            for productId in pairs(held) do
                assert(catalog:FindShopProduct(productId)==nil)
                local result = _CommerceEntitlementDomainLogic:PurchaseShopProductState(
                    resource, {}, {}, productId, 1, 'stale-order', 1000, '')
                assert(not result.ok and result.code=='SHOP_PRODUCT_INVALID' and result.mutated==false)
                assert(resource.wallet.dimension_crystal==100 and resource.wallet.expedition_token==1000)
                assert(resource.convenience.cosmetics.WING_AURORA_ANGEL==true)
            end
            assert(catalog:FindShopProduct('CASH_PROMOTION_SPEED')~=nil, 'other offers must stay available')
            _SystemTextCatalogLogic={Get=function()return 'None'end}
            local refreshed={resourceData=resource}
            local wings=_CharacterMetaApplicationLogic:BuildSnapshotWingCosmetics(refreshed)
            assert(#wings.wingCosmetics==2 and wings.wingCosmetics[2]=='WING_AURORA_ANGEL')
            assert(wings.wingCosmeticOptions[2].localeKey=='shop.product.cash_wing_aurora.name')
            refreshed.resourceData.convenience.cosmetics={}
            wings=_CharacterMetaApplicationLogic:BuildSnapshotWingCosmetics(refreshed)
            assert(#wings.wingCosmetics==1, 'unowned held wings must not appear')
            refreshed.resourceData.convenience.cosmetics={UNKNOWN_WING=true}
            wings=_CharacterMetaApplicationLogic:BuildSnapshotWingCosmetics(refreshed)
            assert(#wings.wingCosmetics==1, 'unknown cosmetics must not appear')
        ''')
        wing = next(row for row in shop if row['productId'] == 'CASH_WING_AURORA')
        self.assertEqual((wing['enabled'], wing['price'], wing['cosmeticId']),
                         ('false', '16', 'WING_AURORA_ANGEL'))


class EncounterCooperationGateTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('LaunchFeatureGateLogic', {'IsMakerOnlyVisible'})
        self.h.load_class('LiveAutoExplorationHandoffLogic', {'HasLiveJob'})
        self.h.load_class('ManualExplorationUILogic', {'SetEncounterChoiceButtonsVisible', 'ChooseSquadEncounter'})
        self.h.lua.execute('''
            published = false
            _LiveAutoExplorationUILogic = {JobId='', WatchInput=function() end, IsExitRequested=function() return false end}
            Environment = {IsPublishedPlay=function() return published end}
            isvalid = function(value) return type(value)=='table' and value.destroyed~=true end
            view = _ManualExplorationUILogic
            for _, key in ipairs({'EncounterAttackButton','EncounterCooperateButton','EncounterRetreatButton'}) do
                view[key] = {Entity={Enable=false},Enable=false}
            end
            sent, renders = {}, 0
            view.SendCommand = function(_, command, choice)
                table.insert(sent, command..':'..choice)
            end
            view.Render = function() renders=renders+1 end
            mapWindow = {Enable=false}
            view.GetMapWindow = function() return mapWindow end
            function resetEncounter()
                view.RequestPhase='IDLE'
                view.EncounterRoot={Enable=true}
                view.ActivityRoot={Enable=true}
                view.EncounterSceneKey='approach'
                view.EncounterSceneReady=true
                view.MapDetailRenderSignature='original'
                mapWindow.Enable=false
                sent, renders = {}, 0
            end
            resetEncounter()
        ''')

    def test_repeated_show_hide_and_retreat_availability_in_maker_and_published_play(self):
        self.h.lua.execute('''
            _LaunchFeatureGateLogic.MakerBypass=true
            for _, live in ipairs({false,true,false,true}) do
                published=live
                for _, canRetreat in ipairs({true,false}) do
                    view:SetEncounterChoiceButtonsVisible(true,canRetreat)
                    assert(view.EncounterAttackButton.Entity.Enable and view.EncounterAttackButton.Enable)
                    assert(view.EncounterCooperateButton.Entity.Enable==not live)
                    assert(view.EncounterCooperateButton.Enable==not live)
                    assert(view.EncounterRetreatButton.Entity.Enable and view.EncounterRetreatButton.Enable==canRetreat)
                    view:SetEncounterChoiceButtonsVisible(false,canRetreat)
                    for _, key in ipairs({'EncounterAttackButton','EncounterCooperateButton','EncounterRetreatButton'}) do
                        assert(not view[key].Entity.Enable and not view[key].Enable)
                    end
                end
            end
            view.EncounterCooperateButton=nil
            view:SetEncounterChoiceButtonsVisible(true,true)
            view.EncounterAttackButton.Entity.destroyed=true
            view:SetEncounterChoiceButtonsVisible(false,false)
        ''')

    def test_hidden_cooperation_callback_does_not_close_live_encounter_or_send_request(self):
        self.h.lua.execute('''
            published=true
            view:ChooseSquadEncounter('COOPERATE')
            assert(#sent==0 and renders==0)
            assert(view.EncounterRoot.Enable and view.ActivityRoot.Enable and view.EncounterSceneReady)
            assert(view.EncounterSceneKey=='approach' and view.MapDetailRenderSignature=='original')
            for _, live in ipairs({true,false}) do
                published=live
                local choices=live and {'ATTACK','RETREAT'} or {'ATTACK','COOPERATE','RETREAT'}
                for _, choice in ipairs(choices) do
                    resetEncounter()
                    view:ChooseSquadEncounter(choice)
                    assert(#sent==1 and sent[1]=='ENCOUNTER_CHOICE:'..choice and renders==1)
                    assert(not view.EncounterRoot.Enable and not view.ActivityRoot.Enable and mapWindow.Enable)
                    assert(view.EncounterSceneKey=='' and not view.EncounterSceneReady)
                end
            end
        ''')

    def test_live_auto_observes_choices_without_allowing_player_commands(self):
        self.h.lua.execute('''
            _LiveAutoExplorationUILogic.JobId='live-auto'
            for _, live in ipairs({false,true}) do
                published=live
                resetEncounter()
                view:SetEncounterChoiceButtonsVisible(true,true)
                -- 2026-10-16: watched choices keep their available look; WatchInput withholds their taps instead.
                assert(view.EncounterAttackButton.Entity.Enable and view.EncounterAttackButton.Enable)
                assert(view.EncounterCooperateButton.Entity.Enable==not live)
                assert(view.EncounterCooperateButton.Enable==not live)
                assert(view.EncounterRetreatButton.Entity.Enable and view.EncounterRetreatButton.Enable)
                for _, choice in ipairs({'ATTACK','COOPERATE','RETREAT'}) do view:ChooseSquadEncounter(choice) end
                assert(#sent==0 and renders==0 and view.EncounterRoot.Enable)
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
