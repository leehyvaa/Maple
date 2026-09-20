"""Review probes; run from repository root. Native services use existing host ports.

Market aggregate bodies and CSV prices are real; account persistence/JSON/identity
use the existing market fixture. Effect probes isolate traversal, not damage math.
"""
from pathlib import Path
import csv
import sys
import unittest

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "tools/msw/tests/economy"))
import market_outbox_credit_regression as market_fixture


class BusinessRuleInteractionProbe(unittest.TestCase):
    def setUp(self):
        self.base = market_fixture.MarketOutboxCreditRegression()
        self.base.setUp()
        self.h, self.lua = self.base.h, self.base.lua
        self.h.load_class("FixedPointMathLogic")
        # Text localization is an explicit port; only mail identity/count is under test.
        self.lua.execute('_SystemTextCatalogLogic={Get=function(_,k)return k end, Format=function(_,k)return k end}')
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/MarketRuleData.csv").open(encoding="utf-8-sig") as f:
            rules = {r["ruleKey"]: int(r["value"]) for r in csv.DictReader(f) if r["enabled"] == "true"}
        self.lua.globals().marketRules = self.lua.table_from(rules)

    def test_outbid_raise_expiry_and_wrong_owner_ack(self):
        self.lua.execute('''
            local state=market:NormalizeState(market:CreateState())
            local listing={listingId='listing:review',assetId='listing:review',sourceType='USER_RELEASE',
                state='LISTED',character={characterId='C1',displayName='Review'},sellerProfileCode='seller',
                sellerExpeditionName='Seller',createdAtUtcMs=1000,acceptUntilUtcMs=99999999,
                auctionEndsAtUtcMs=0,startPrice=1000,currentBid=0,currentBidderProfileCode='',
                currentBidderExpeditionName='',version=1}
            state.listings[listing.listingId]=listing
            table.insert(state.listingOrder,listing.listingId)
            local function bid(who,amount,debit,id)
                return market:ApplyRecordedBid(state,{listingId=listing.listingId,
                    bidderProfileCode=who,bidderExpeditionName=who,amount=amount,expectedDebit=debit,
                    operationId=id,fingerprint=_HttpService:JSONEncode({who,listing.listingId,amount})},1000,false)
            end
            assert(bid('A',1000,1000,'review-bid-1').ok)
            assert(bid('A',1100,100,'review-bid-2').ok)
            assert(state.refunds.A==nil,'self raise refunded escrow')
            assert(bid('B',1200,1200,'review-bid-3').ok)
            assert(#state.refunds.A==1 and state.refunds.A[1].amount==1100)
            local again=bid('B',1200,1200,'review-bid-3')
            assert(again.ok and again.duplicate and #state.refunds.A==1)
            assert(not bid('seller',1300,1300,'review-bid-4').ok)
            local refundId=state.refunds.A[1].entitlementId
            market:ApplyAction_HandleAckEntitlements(state,{profileCode='B',ids={[refundId]=true}},false)
            assert(state.refunds.A[1].state=='PENDING','foreign ACK consumed refund')
            assert(market:ProcessDueListings(state,listing.auctionEndsAtUtcMs))
            assert(not market:ProcessDueListings(state,listing.auctionEndsAtUtcMs+1))
            assert(#state.acquisitions.B==1 and state.acquisitions.seller==nil)
            assert(state.refunds.seller==nil and state.refunds.B==nil)
            assert(#state.mails.seller==1,'seller receives only notification')
            -- Escrow deltas 1000 + 100 + 1200 minus one refund 1100 = winning price.
            assert(1000+100+1200-state.refunds.A[1].amount==listing.currentBid)
        ''')

    def test_current_price_blocks_unchanged_character_buy_release_profit(self):
        self.lua.execute('''
            local checked,mismatches=0,0
            for level=1,10 do for promotion=0,4 do
                for _,ability in ipairs({0,10,50,100,200}) do
                    local c={level=level,promotion=promotion,ability=ability,potential=200,
                        uniqueSkillLevel=5,skillSlots={},stats={str=ability}}
                    local payout,start=market:ReleasePayout(c),market:AuctionStartPrice(c)
                    assert(start>payout,'unchanged resale profit')
                    if start~=2*payout then mismatches=mismatches+1 end
                    checked=checked+1
                end
            end end
            assert(checked==250)
            print('PRICE_PROBE samples='..checked..' differsFrom2n='..mismatches)
        ''')

    def test_effect_cycle_terminates_and_repeat_is_capped(self):
        self.h.classes.pop("HeadlessCombatEffectLogic", None)
        self.h.load_class("HeadlessCombatEffectLogic", {
            "ApplyEffect", "ApplySecondaryKindEffects", "ApplyProjectileKindEffects"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv").open(encoding="utf-8-sig") as f:
            rules = {r["ruleId"]: int(r["integerValue"]) for r in csv.DictReader(f) if r["valueType"] == "INTEGER"}
        self.lua.globals().effectRules = self.lua.table_from(rules)
        self.lua.execute('''
            _CombatRuntimeCatalogLogic={GetInteger=function(_,key) return effectRules[key] end}
            local effectLogic=_HeadlessCombatEffectLogic
            local hits=0
            effectLogic.ApplyDamageKindEffect=function() hits=hits+1 end
            local cyclic={kind='SEQUENCE',effects={}}
            cyclic.effects[1]=cyclic
            local ctx={source={id='A',team='A'},target={id='B',team='B'},effect=cyclic}
            effectLogic:ApplyEffect(ctx)
            assert(hits==0)
            ctx.effect={kind='REPEAT',count=1000000,effect={kind='DAMAGE'}}
            effectLogic:ApplyEffect(ctx)
            assert(hits==effectRules.MAX_REPEAT_COUNT)
            ctx.depth=effectRules.MAX_EFFECT_DEPTH+1
            effectLogic:ApplyEffect(ctx)
            assert(hits==effectRules.MAX_REPEAT_COUNT,'depth gate bypassed')
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
