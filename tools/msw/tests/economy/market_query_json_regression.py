"""Market query DTOs against the previously observed native empty-table error.

Production QueryMarket, Result, BuildPendingAcquisitionSummary, market view and
entitlement projections, and CopyJsonSafe execute. Storage/account/catalog ports
are controlled; this does not execute CAS, account saves, real RPC or Maker.
The JSON port is the same observed failure model as mailbox_json_response_regression.
"""
import json
from pathlib import Path
import sys
import unittest
from lupa import lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class MarketQueryJsonRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("MasterDataValueLogic", only={"CopyJsonSafe"})
        self.h.load_class("CoreSchemaLogic")
        self.h.load_class("TransferMarketApplicationLogic", only={
            "Result", "QueryMarket", "QueryMarketWithOptions", "ProjectAfterEntitlements",
            "BuildPendingAcquisitionSummary", "PlaceBid", "QueryMailbox", "MailboxResult"})
        self.h.load_class("TransferMarketLogic", only={
            "BuildPublicListing", "BuildMarketView", "BuildEntitlements", "CharacterDisplayName"})
        self.lua = self.h.lua
        http = self.lua.globals()._HttpService
        original_encode = http.JSONEncode

        def reject_empty(value):
            if lua_type(value) == "table":
                entries = list(value.items())
                if not entries:
                    raise RuntimeError("LuaTableToJsonType.UnknownType")
                for _, child in entries:
                    reject_empty(child)

        def native_encode(receiver, value):
            reject_empty(value)
            return original_encode(receiver, value)

        http.JSONEncode = native_encode
        self.lua.execute(r'''
            app, market = _TransferMarketApplicationLogic, _TransferMarketLogic
            now, reads, syncs, writes = 900, 0, 0, 0
            mode = "EMPTY"
            DateTime = {UtcNow={Elapsed=900}}
            market.Rule = function(_, key)
                if key == "PUBLIC_LISTING_MAX_ROWS" then return 24 end
                if key == "BID_INCREMENT_MIN" then return 100 end
                if key == "BID_INCREMENT_BP" then return 500 end
                if key == "BID_AMOUNT_MAX" then return 100000000 end
                error("Unexpected rule " .. key)
            end
            originalCharacter = {characterId="source",displayName="Original",skillSlots={}}
            listing = {listingId="listing",sourceType="USER_RELEASE",state="LISTED",
                character=originalCharacter,sellerExpeditionName="Seller",startPrice=1500,
                currentBid=0,currentBidderProfileCode="",acceptUntilUtcMs=1000,version=1}
            shared = {listingOrder={"listing"},listings={listing=listing},refunds={},acquisitions={}}
            resources = {GetData=function()return {gold=42,financialOps={}}end}
            chars = {GetData=function()return {characters={}}end,
                FindMarketAcquisitionReceipt=function()return nil end}
            owner = {PlayerComponent={ProfileCode="buyer"},GetComponent=function(_, name)
                if name == "script.PlayerResourceComponent" then return resources end
                if name == "script.CharacterDataComponent" then return chars end
                error("Unexpected component " .. name)
            end}
            _CharacterMetaDomainLogic = {ValidateRosterCapacityData=function()
                return {ok=true,current=3,capacity=60}
            end}
            _CharacterDomainLogic = {ResolveDisplayName=function(_, character)
                return character.displayName or character.characterId
            end}
            app.ReconcileBids = function()return {ok=true}end
            app.ReconcileReleaseOutbox = function()return {ok=true}end
            app.SyncEntitlements = function(_, actualOwner, first)
                assert(actualOwner == owner and reads == 1)
                assert(#first.entitlements.acquisitions == (mode == 'NEW_AWARD' and 1 or 0))
                syncs = syncs + 1
                return {ok=true}
            end
            app.ExecuteMarketCommand = function(_, action, args)
                assert(action == "REFRESH" and args.profileCode == "buyer")
                reads = reads + 1
                if mode == 'EMPTY' or mode == 'NEW_AWARD' or mode == 'READ_FAILURE' then
                    now, DateTime.UtcNow.Elapsed = 1100, 1100
                    if mode == "READ_FAILURE" then return {ok=false,code="MARKET_READ_FAILED"} end
                    if mode == "NEW_AWARD" then
                        listing.state, listing.character = "AWARDED", nil
                        shared.acquisitions.buyer = {{state="PENDING",entitlementId="acquire:listing",
                            listingId="listing",character=originalCharacter}}
                    end
                end
                return {ok=true,code="OK",market=market:BuildMarketView(shared,"buyer",now),
                    entitlements=market:BuildEntitlements(shared,"buyer")}
            end
        ''')

    def query(self, mode="EMPTY"):
        self.lua.globals().mode = mode
        result = self.lua.eval("app:QueryMarket(owner)")
        return result, json.loads(result.payloadJson)

    def test_legacy_encode_fails_on_empty_public_market(self):
        value = self.lua.eval("{market={schemaVersion=1,serverNowUtcMs=1100,listings={}},gold=42}")
        http = self.lua.globals()._HttpService
        with self.assertRaisesRegex(RuntimeError, "UnknownType"):
            http.JSONEncode(http, value)

    def test_confirmed_empty_view_encodes_without_redundant_refresh(self):
        result, payload = self.query()
        self.assertTrue(result.ok)
        self.assertEqual(result.code, "OK")
        self.assertNotIn("listings", payload["market"])
        self.assertEqual(payload["market"]["serverNowUtcMs"], 1100)
        self.assertEqual(payload["gold"], 42)
        self.assertEqual(payload["pendingAcquisitions"]["count"], 0)
        self.assertEqual((self.lua.globals().reads, self.lua.globals().syncs), (1, 1))
        self.assertEqual(self.lua.globals().writes, 0)

    def test_confirmed_award_is_pending_without_extra_read_or_local_grant(self):
        result, payload = self.query("NEW_AWARD")
        self.assertTrue(result.ok)
        pending = payload["pendingAcquisitions"]
        self.assertEqual(pending["count"], 1)
        self.assertEqual(pending["rows"][0]["listingId"], "listing")
        self.assertEqual(pending["rows"][0]["characterName"], "Original")
        self.assertEqual(pending["rows"][0]["reason"], "MARKET_SYNC_PENDING")
        self.assertEqual(pending["retryAction"], "REFRESH")
        self.assertEqual(payload["gold"], 42)
        self.assertEqual(self.lua.eval("shared.acquisitions.buyer[1].state"), "PENDING")
        self.assertEqual(self.lua.globals().syncs, 1)
        self.assertEqual(self.lua.globals().reads, 1)

    def test_populated_projection_keeps_false_and_price_and_does_not_mutate_source(self):
        result = self.lua.eval('app:Result(true,"OK",{market=market:BuildMarketView(shared,"buyer",900),gold=42})')
        payload = json.loads(result.payloadJson)
        row = payload["market"]["listings"][0]
        self.assertEqual(row["listingId"], "listing")
        self.assertFalse(row["myHighestBid"])
        self.assertEqual(row["minimumBid"], 1500)
        self.assertEqual(row["maximumBid"], 100000000)
        self.assertFalse(row["isOwnListing"])
        self.assertEqual(row["remainingMs"], 100)
        self.assertNotIn("skillSlots", row["character"])
        self.assertTrue(self.lua.eval("originalCharacter.skillSlots ~= nil and next(originalCharacter.skillSlots) == nil"))

    def test_failed_confirmed_read_preserves_failure_code_and_does_not_sync(self):
        self.lua.globals().mode = "READ_FAILURE"
        result = self.lua.eval("app:QueryMarket(owner)")
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "MARKET_READ_FAILED")
        self.assertEqual(result.payloadJson, "")
        self.assertEqual(self.lua.globals().syncs, 0)
        self.assertEqual(self.lua.globals().reads, 1)

    def test_nil_failure_payload_preserves_empty_response(self):
        result = self.lua.eval('app:Result(false,"LOAD_NOT_READY",nil)')
        self.assertFalse(result.ok)
        self.assertEqual(result.payloadJson, "")

    def test_sync_failure_is_not_reported_as_a_successful_market_or_mailbox_read(self):
        for method in ('QueryMarket', 'QueryMailbox'):
            with self.subTest(method=method):
                self.setUp()
                self.lua.execute('''
                    app.SyncEntitlements=function()
                        return {ok=false,code='MARKET_GRANT_SAVE_FAILED'}
                    end
                ''')
                result = self.lua.eval(f'app:{method}(owner)')
                self.assertFalse(result.ok)
                self.assertEqual(result.code, 'MARKET_GRANT_SAVE_FAILED')
                self.assertEqual(self.lua.globals().reads, 1)
                self.assertEqual(self.lua.globals().writes, 0)

    def test_failed_refund_sync_stops_before_preparing_another_bid(self):
        self.lua.execute('''
            prepares=0
            app.ExpeditionName=function()return 'Buyer' end
            app.SyncEntitlements=function()return {ok=false,code='REFUND_SAVE_FAILED'}end
            app.PrepareBid=function()
                prepares=prepares+1
                return {ok=false,code='PREPARE_ENTERED'}
            end
        ''')
        result = self.lua.eval('app:PlaceBid(owner,"listing",1500,"client-action-1")')
        self.assertFalse(result.ok)
        self.assertEqual(result.code, 'REFUND_SAVE_FAILED')
        self.assertEqual(self.lua.globals().prepares, 0)

    def test_public_bid_policy_is_viewer_specific_without_mutating_stored_listing(self):
        self.lua.execute('''
            listing.sellerProfileCode='buyer'
            local before=_HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(listing))
            local mine=market:BuildPublicListing(listing,'buyer',900)
            local other=market:BuildPublicListing(listing,'other',900)
            assert(mine.isOwnListing and not other.isOwnListing)
            assert(mine.maximumBid==100000000 and other.maximumBid==100000000)
            assert(listing.maximumBid==nil and listing.isOwnListing==nil)
            assert(_HttpService:JSONEncode(_MasterDataValueLogic:CopyJsonSafe(listing))==before)
        ''')


if __name__ == "__main__":
    unittest.main()
