"""Terminal market archives must pass the native empty-table JSON boundary.

Production bidding/expiry/entitlement ACK/archive/CAS code runs through the
existing market fixture. Empty-table rejection models the locally documented
native JSON failure; catalog, character, storage and clock remain host ports.
No Maker or native DataStorage timing is exercised.
"""
import unittest
from lupa import lua_type
import market_outbox_credit_regression as fixture


class MarketArchiveJsonRegression(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture.MarketOutboxCreditRegression()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe", "ContainsEveryKey"})
        self.lua.execute("marketRules.PUBLIC_LISTING_MAX_ROWS = 24")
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

    def test_empty_json_port_rejects_unsanitized_archive(self):
        raw = self.lua.eval('{listingId="daily:1:1",state="AWARDED",operations={}}')
        http = self.lua.globals()._HttpService
        with self.assertRaisesRegex(RuntimeError, "UnknownType"):
            http.JSONEncode(http, raw)

    def test_awarded_system_listing_archives_after_acquisition_ack(self):
        self.lua.execute(r"""
            local state = market:NormalizeState(market:CreateState())
            state.listings['daily:1:1'] = releaseListing('daily:1:1', '', 'BIDDING')
            local listing = state.listings['daily:1:1']
            listing.sourceType = 'SYSTEM_DAILY'
            listing.currentBid, listing.currentBidderProfileCode = 10, 'buyer-profile'
            listing.auctionEndsAtUtcMs = DateTime.UtcNow.Elapsed
            table.insert(state.listingOrder, listing.listingId)
            setGlobalState(state)
            local award = app:ExecuteMarketCommand('REFRESH', {profileCode='buyer-profile'})
            assert(award.ok and #award.entitlements.acquisitions == 1)
            assert(globalState().listings['daily:1:1'].state == 'AWARDED')
            assert(archiveWrites == 0, 'pending acquisition must retain its source')
            assert(app:ExecuteMarketCommand('ACK_ENTITLEMENTS', {
                profileCode='buyer-profile', ids={['acquire:daily:1:1']=true}}).ok)
            assert(archiveWrites == 0)
            local retired = app:ExecuteMarketCommand('REFRESH', {profileCode='buyer-profile'})
            assert(retired.ok and globalState().listings['daily:1:1'] == nil)
            assert(archiveWrites == 1)
            local receipt = storage:ReadRetiredRecord('', 'retired:daily:1:1')
            assert(receipt.ok and not receipt.missing)
            assert(receipt.record.state == 'AWARDED' and receipt.record.sellerProfileCode == '')
            assert(not retired.entitlements.acquisitions[1], 'ACKed acquisition must not reappear')
            local repeated = app:ExecuteMarketCommand('REFRESH', {profileCode='buyer-profile'})
            assert(repeated.ok and archiveWrites == 1, 'terminal archive must remain idempotent')
        """)

    def test_release_archive_preserves_operation_and_owner_evidence(self):
        self.lua.execute(r"""
            local listingId, operationId = 'listing:release-json', 'release:owner-profile:release-json-action'
            seedRelease(listingId, 'owner-profile', 'DELETED')
            local state = globalState()
            state.listings[listingId].character = nil
            state.appliedOps[operationId] = listingId
            setGlobalState(state)
            assert(app:ExecuteMarketCommand('REFRESH', {profileCode='owner-profile'}).ok)
            assert(globalState().listings[listingId] == nil and globalState().appliedOps[operationId] == nil)
            local key = storage:RetiredReleaseKey('owner-profile', operationId)
            local receipt = storage:ReadRetiredRecord('owner-profile', key)
            assert(receipt.ok and receipt.record.sellerProfileCode == 'owner-profile')
            assert(receipt.record.operations[1] == operationId)
            -- 2026-10-21: user releases are no longer listed, so the former reservation command is refused outright.
            local retry = app:ExecuteMarketCommand('RESERVE_RELEASE', {
                sellerProfileCode='owner-profile', operationId=operationId})
            assert(not retry.ok and retry.code == 'MARKET_ACTION_INVALID')
            assert(storage:ReadRetiredRecord('owner-profile', key).ok, 'archived release evidence stays readable')
        """)


if __name__ == "__main__":
    unittest.main()
