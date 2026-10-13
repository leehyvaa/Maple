"""Exercise the authored market rollover and settlement bodies with bounded engine ports."""

from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class MarketDailyRolloverRegression(unittest.TestCase):
    def test_paid_daily_bids_survive_rollover_until_each_is_awarded(self):
        harness = create_harness()
        lua = harness.lua
        harness.load_class("TransferMarketLogic")
        lua.execute(r'''
            local market = _TransferMarketLogic
            market.EnsureReady = function() return true end
            market.Rule = function(_, key)
                local rules = {DAY_MS=1000, DAILY_LISTING_COUNT=3,
                    PUBLIC_LISTING_MAX_ROWS=2, MAIL_RETENTION_MS=10000, MAILBOX_MAX_ROWS=10,
                    BID_INCREMENT_MIN=1, BID_INCREMENT_BP=100, BID_AMOUNT_MAX=100000000}
                assert(rules[key] ~= nil, key)
                return rules[key]
            end
            market.BuildDailyCharacter = function(_, day, slot)
                return {characterId='new:' .. day .. ':' .. slot, displayName='New'}
            end
            market.AuctionStartPrice = function() return 10 end
            _CharacterDomainLogic = {SanitizeTransferCharacter=function(_, value) return copy(value) end}
            _FixedPointMathLogic = {
                MultiplyBasisPointsFloor=function(_, amount, bp) return math.floor(amount * bp / 10000) end,
            }
            _SystemTextCatalogLogic = {Get=function(_, key) return key end}
            _UtcSchedulePolicyLogic = {
                GetGameDayIndex=function(_, now) return math.floor(now / 1000) end,
                GetCycleStartInInputEpoch=function(_, cycle, now) return math.floor(now / 1000) * 1000 end,
            }

            local state = market:CreateState()
            state.dailyDayId = 1
            for index = 1, 3 do
                local id = 'daily:1:' .. index
                state.listings[id] = {schemaVersion=1, listingId=id, assetId=id,
                    sourceType='SYSTEM_DAILY', state='BIDDING',
                    character={characterId='paid:' .. index, displayName='Paid'},
                    sellerProfileCode='', sellerExpeditionName='', createdAtUtcMs=1000,
                    acceptUntilUtcMs=2000, auctionEndsAtUtcMs=2000, startPrice=10,
                    currentBid=20, currentBidderProfileCode='bidder:' .. index,
                    currentBidderExpeditionName='Bidder', version=1, appliedOps={schemaVersion=1}}
                table.insert(state.listingOrder, id)
            end
            state.listings['daily:1:unbid'] = {schemaVersion=1, listingId='daily:1:unbid',
                sourceType='SYSTEM_DAILY', state='LISTED', character={characterId='unbid'},
                sellerProfileCode='', currentBid=0, currentBidderProfileCode='',
                acceptUntilUtcMs=2500, auctionEndsAtUtcMs=2500, appliedOps={schemaVersion=1}}
            table.insert(state.listingOrder, 'daily:1:unbid')
            state.listings['daily:0:receipt'] = {schemaVersion=1, listingId='daily:0:receipt',
                sourceType='SYSTEM_DAILY', state='DELETED', sellerProfileCode='',
                currentBid=0, currentBidderProfileCode='', appliedOps={schemaVersion=1, receipt=true}}
            table.insert(state.listingOrder, 'daily:0:receipt')
            local first = market:ApplyAction(state, 'REFRESH', {profileCode='bidder:1'}, 2000)
            assert(first.ok and first.state.dailyDayId == 2)
            assert(first.state.listings['daily:1:unbid'] == nil)
            assert(first.state.listings['daily:0:receipt'] ~= nil)
            local surviving = 0
            for index = 1, 3 do
                local listing = first.state.listings['daily:1:' .. index]
                if listing.state == 'BIDDING' then
                    assert(listing.character ~= nil and listing.currentBid == 20)
                    surviving = surviving + 1
                end
            end
            assert(surviving == 0, 'all due paid listings settle in the first refresh')
            for index=1,3 do
                local rights=first.state.acquisitions['bidder:'..index]
                assert(#rights==1 and rights[1].character.characterId=='paid:'..index)
            end
            assert(#first.market.listings == 2)
            for _, listing in ipairs(first.market.listings) do
                assert(string.sub(listing.listingId, 1, 8) == 'daily:2:')
            end
            local second = market:ApplyAction(first.state, 'REFRESH', {profileCode='bidder:1'}, 2000)
            assert(second.ok)
            local third = market:ApplyAction(second.state, 'REFRESH', {profileCode='bidder:1'}, 3000)
            assert(third.ok and third.state.dailyDayId == 3)
            assert(third.state.listings['daily:1:3'].state == 'AWARDED')
            assert(third.state.listings['daily:1:3'].character == nil)
            for _, listing in ipairs(third.market.listings) do
                assert(string.sub(listing.listingId, 1, 8) == 'daily:3:')
            end
            local fourth = market:ApplyAction(third.state, 'REFRESH', {profileCode='bidder:1'}, 3000)
            assert(fourth.ok)
            local current = fourth.state
            for index = 1, 3 do
                local listing = current.listings['daily:1:' .. index]
                assert(listing.state == 'AWARDED')
                local rights = current.acquisitions['bidder:' .. index]
                assert(#rights == 1 and rights[1].character.characterId == 'paid:' .. index)
            end
        ''')


if __name__ == "__main__":
    unittest.main()
