"""Authored market prices/catalog, with explicit native storage and dataset ports."""
import csv
from pathlib import Path
import unittest

import market_outbox_credit_regression as fixture

ROOT = Path(__file__).resolve().parents[4]


class MarketPricingRegression(unittest.TestCase):
    def setUp(self):
        self.base = fixture.MarketOutboxCreditRegression()
        self.base.setUp()
        self.h, self.lua = self.base.h, self.base.lua
        self.base.install_release_ports()
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/MarketRuleData.csv').open(encoding='utf-8-sig') as f:
            rows = list(csv.DictReader(f))
        self.lua.globals().marketRules = self.lua.table_from({r['ruleKey']: int(r['value']) for r in rows})
        self.lua.globals().priceRows = self.lua.table_from(rows, recursive=True)

    def test_moved_formula_and_exact_double_across_caps(self):
        self.lua.execute('''
            for _, score in ipairs({0, 99, 100, 101, 1000, 39799, 39800, 39801, 1000000}) do
                -- The growth coefficients are exercised below; isolate clamp edges here.
                local old=market.GrowthScore
                market.GrowthScore=function() return score end
                local payout=market:ReleasePayout({})
                assert(payout==math.max(1500,math.min(200000,1000+5*score)))
                assert(market:AuctionStartPrice({})==2*payout)
                market.GrowthScore=old
            end
            for level=1,100 do for promotion=0,5 do
                local c={level=level,promotion=promotion,ability=50,potential=100,
                    uniqueSkillLevel=3,skillSlots={'S1'},stats={str=20}}
                local score=marketRules.GROWTH_LEVEL_FACTOR*level+marketRules.GROWTH_PROMOTION_FACTOR*promotion
                    +500+400+600+150+100
                local expected=math.max(1500,math.min(200000,1000+5*score))
                assert(market:ReleasePayout(c)==expected)
                assert(market:AuctionStartPrice(c)==2*expected)
            end end
        ''')

    def test_quote_reservation_and_old_reservation_retry(self):
        self.lua.execute('''
            local quote=app:GetReleaseQuote(owner,'C1')
            assert(quote.ok)
            local payload=_HttpService:JSONDecode(quote.payloadJson)
            -- Lv1 (continuous scale) scores 50 for level plus the other authored terms.
            assert(payload.releasePayout==2250 and payload.startPrice==4500)
            local args={operationId='price-reserve',listingId='price-listing',
                sellerProfileCode='seller',sellerExpeditionName='Seller',releaseFingerprint='price-fp',
                character=characters:BuildMarketSnapshot('C1')}
            local state=market:CreateState()
            local result=market:ApplyAction(state,'RESERVE_RELEASE',args,1000)
            assert(result.ok and result.listing.releasePayout==2250 and result.listing.startPrice==4500)
            -- An old durable reservation must retain both agreed amounts on replay.
            result.listing.releasePayout=1400;result.listing.startPrice=2500
            local again=market:ApplyAction(state,'RESERVE_RELEASE',args,1001)
            assert(again.ok and again.duplicate)
            assert(again.listing.releasePayout==1400 and again.listing.startPrice==2500)
        ''')

    def test_actual_catalog_manifest_and_bid_ceiling(self):
        self.h.classes.pop('MarketCatalogLogic', None)
        self.h.load_class('MarketCatalogLogic', {'BuildRuleSpecs','ValidateRuleRelationships','LoadRules'})
        self.h.load_class('MasterDataValueLogic')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv').open(encoding='utf-8-sig') as f:
            row = next(r for r in csv.DictReader(f) if r['dataSetName'] == 'MarketRuleData')
        self.lua.globals().declaredRows = int(row['minRows'])
        self.lua.execute('''
            _DataSetManifestCatalogLogic={GetDeclaredMinimum=function() return declaredRows end}
            _DataService={GetTable=function(_,name)
                assert(name=='MarketRuleData')
                return {GetRowCount=function() return #priceRows end,
                    GetCell=function(_,row,key) return priceRows[row][key] end}
            end}
            local rules=_MarketCatalogLogic:LoadRules()
            assert(rules and #priceRows==33 and rules.AUCTION_PRICE_MIN==nil)
            rules.BID_AMOUNT_MAX.value=399999
            assert(not _MarketCatalogLogic:ValidateRuleRelationships(rules))
            rules.BID_AMOUNT_MAX.value=400000
            assert(_MarketCatalogLogic:ValidateRuleRelationships(rules))
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
