"""Market raw aggregate admission must precede domain repair and any CAS.

Authored read/command/expiry/ACK bodies run against the existing host JSON and
storage ports; no live data, Maker or native CAS timing is exercised.
"""
import unittest
import market_outbox_credit_regression as fixture


class MarketStoredStateRegression(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture.MarketOutboxCreditRegression()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        self.lua.execute('marketRules.PUBLIC_LISTING_MAX_ROWS = 24')

    def test_future_root_is_not_settled_or_written(self):
        self.fixture.seed_bid_listing(deadline=1000)
        self.lua.execute('''
            local state = globalState()
            state.schemaVersion = 2
            state.futureAudit = {original='future-v2'}
            globalRaw = _HttpService:JSONEncode(state)
            local before = globalRaw
            local result = app:ExecuteMarketCommand('REFRESH', {profileCode='buyer-profile'})
            assert(not result.ok and result.code == 'MARKET_STORAGE_INVALID')
            assert(globalRaw == before and globalUpdates == 0 and archiveWrites == 0)
        ''')

    def test_false_collections_cannot_be_backfilled_and_saved(self):
        for field in ('listings', 'listingOrder', 'refunds', 'acquisitions', 'mails', 'appliedOps', 'bidOperations'):
            with self.subTest(field=field):
                self.setUp()
                self.fixture.seed_bid_listing(deadline=1000)
                self.lua.globals().brokenField = field
                self.lua.execute('''
                    local state = globalState()
                    state[brokenField] = false
                    globalRaw = _HttpService:JSONEncode(state)
                    local before = globalRaw
                    local result = app:ExecuteMarketCommand('REFRESH', {profileCode='buyer-profile'})
                    assert(not result.ok and result.code == 'MARKET_STORAGE_INVALID', brokenField)
                    assert(globalRaw == before and globalUpdates == 0 and archiveWrites == 0, brokenField)
                ''')

    def test_legacy_missing_headers_and_held_rights_survive_ack_reload(self):
        self.lua.execute('''
            local state = market:CreateState()
            state.schemaVersion = nil
            state.listings.schemaVersion = nil
            state.refunds.schemaVersion = nil
            state.refunds['buyer-profile'] = {
                {entitlementId='refund:old', listingId='retired-listing', amount=77,
                 state='PENDING', audit={source='released-copy'}},
                {entitlementId='refund:held', listingId='retired-held', amount=99,
                 state='PENDING', audit={source='held-copy'}}}
            state.appliedOps['release:owner-profile:legacy'] = 'listing:held'
            state.listings['listing:held'] = releaseListing('listing:held', 'owner-profile', 'RELEASE_PENDING')
            table.insert(state.listingOrder, 'listing:held')
            state.bidOperations = {['bid:old']={profileCode='buyer-profile',fingerprint='old-fingerprint',
                ok=true,code='OK',marketVersion=1,unknownEvidence={stamp='retain'}}}
            state.futureAudit = {stamp='legacy-extension'}
            globalRaw = _HttpService:JSONEncode(state)
            local ack = app:ExecuteMarketCommand('ACK_ENTITLEMENTS', {
                profileCode='buyer-profile', ids={['refund:old']=true}})
            assert(ack.ok and ack.mutated and globalUpdates == 1)
            local loaded = storage:LoadState(market:CreateState())
            assert(loaded.ok and loaded.token == globalRaw)
            assert(loaded.state.schemaVersion == 1 and loaded.state.version == 3)
            local refund = loaded.state.refunds['buyer-profile'][1]
            assert(refund.entitlementId == 'refund:held' and refund.state == 'PENDING')
            assert(refund.amount == 99 and refund.audit.source == 'held-copy')
            local held = loaded.state.listings['listing:held']
            assert(held.state == 'RELEASE_PENDING' and held.releasePayout == 100)
            assert(loaded.state.appliedOps['release:owner-profile:legacy'] == 'listing:held')
            assert(loaded.state.bidOperations['bid:old'].unknownEvidence.stamp == 'retain')
            assert(loaded.state.futureAudit.stamp == 'legacy-extension')
        ''')

    def test_invalid_header_and_progress_stop_before_command_writes(self):
        self.lua.execute('''
            for _, patch in ipairs({
                {schemaVersion=false}, {schemaVersion=0}, {schemaVersion='future'},
                {refunds={schemaVersion=2}}, {version=1e308}, {dailyDayId=0.5},
                {listingOrder={['ignored']='listing:lost'}}}) do
                local state = market:CreateState()
                for field, value in pairs(patch) do state[field] = value end
                globalRaw = _HttpService:JSONEncode(state)
                local before = globalRaw
                local result = app:ExecuteMarketCommand('ACK_ENTITLEMENTS', {profileCode='buyer-profile',ids={}})
                assert(not result.ok and result.code == 'MARKET_STORAGE_INVALID')
                assert(globalRaw == before and globalUpdates == 0 and archiveWrites == 0)
            end
        ''')

    def test_host_memory_read_uses_same_raw_boundary_without_repair(self):
        self.lua.execute('''
            Environment.IsPublishedPlay = function() return false end
            storage.MakerState = market:CreateState()
            storage.MakerState.schemaVersion = 2
            storage.MakerRevision = 27
            local before = _HttpService:JSONEncode(storage.MakerState)
            local loaded = storage:LoadState(market:CreateState())
            assert(not loaded.ok and loaded.code == 'MARKET_STORAGE_INVALID' and not loaded.durable)
            assert(_HttpService:JSONEncode(storage.MakerState) == before and storage.MakerRevision == 27)
        ''')

    def test_future_listing_record_cannot_be_settled_as_current_schema(self):
        self.fixture.seed_bid_listing(deadline=1000)
        self.lua.execute('''
            local state = globalState()
            state.listings['listing:deadline'].schemaVersion = 2
            state.listings['listing:deadline'].currentBid = 10
            state.listings['listing:deadline'].currentBidderProfileCode = 'buyer-profile'
            globalRaw = _HttpService:JSONEncode(state)
            local before = globalRaw
            local result = app:ExecuteMarketCommand('REFRESH', {profileCode='buyer-profile'})
            assert(not result.ok and result.code == 'MARKET_STORAGE_INVALID')
            assert(globalRaw == before and globalUpdates == 0 and archiveWrites == 0)
        ''')

    def test_invalid_profile_rights_cannot_be_acknowledged_or_dropped(self):
        for shape in ('false', "{lost={entitlementId='refund:lost',listingId='old',amount=77,state='PENDING'}}"):
            with self.subTest(shape=shape):
                self.setUp()
                self.lua.globals().invalidRights = self.lua.eval(shape)
                self.lua.execute('''
                local state = market:CreateState()
                state.refunds['buyer-profile'] = invalidRights
                globalRaw = _HttpService:JSONEncode(state)
                local before = globalRaw
                local result = app:ExecuteMarketCommand('ACK_ENTITLEMENTS', {profileCode='buyer-profile',ids={['refund:lost']=true}})
                assert(not result.ok and result.code == 'MARKET_STORAGE_INVALID')
                assert(globalRaw == before and globalUpdates == 0 and archiveWrites == 0)
                ''')


if __name__ == '__main__':
    unittest.main()
