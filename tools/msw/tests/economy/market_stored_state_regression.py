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

    def test_maker_play_reads_the_same_global_aggregate_without_repair(self):
        # 2026-10-10: Maker test plays no longer keep the market in server memory; a restart must not
        # drop a released listing or an escrowed bid while the bidder's gold stays spent.
        self.lua.execute('''
            Environment.IsPublishedPlay = function() return false end
            local state = market:CreateState()
            state.schemaVersion = 2
            globalRaw = _HttpService:JSONEncode(state)
            local before = globalRaw
            local loaded = storage:LoadState(market:CreateState())
            assert(not loaded.ok and loaded.code == 'MARKET_STORAGE_INVALID' and loaded.durable)
            assert(globalRaw == before and globalUpdates == 0)
            globalRaw = _HttpService:JSONEncode(market:CreateState())
            local fresh = storage:LoadState(market:CreateState())
            assert(fresh.ok and fresh.durable and fresh.token == globalRaw, 'the CAS token is the stored payload')
            assert(storage.MakerState == nil and storage.MakerRetiredRecords == nil, 'no process-memory copy remains')
        ''')

    def test_maker_play_keeps_a_bid_across_a_server_restart(self):
        self.fixture.seed_bid_listing(deadline=5000)
        self.lua.execute('''
            Environment.IsPublishedPlay = function() return false end
            local fingerprint = _HttpService:JSONEncode({'bidder', 'listing:deadline', 10})
            local placed = app:ExecuteMarketCommand('BID', {listingId='listing:deadline', bidderProfileCode='bidder',
                bidderExpeditionName='Bidder', amount=10, expectedDebit=10, operationId='bid-op-restart',
                fingerprint=fingerprint, expectedMarketVersion=1})
            assert(placed.ok and placed.durable, placed.code)
            -- A Maker restart re-creates every @Logic; only the stored payload carries the bid across it.
            local storedAfterBid = globalRaw
            local view = app:ExecuteMarketCommand('REFRESH', {profileCode='bidder'})
            assert(view.ok, view.code)
            local seen = false
            for _, row in ipairs(view.market.listings) do
                if row.listingId == 'listing:deadline' then seen = row.myHighestBid == true and row.currentBid == 10 end
            end
            assert(seen and globalState().listings['listing:deadline'].currentBidderProfileCode == 'bidder',
                'the stored aggregate still names the bidder as the top bidder')
            assert(#storedAfterBid > 0)
        ''')

    def test_legacy_auction_led_by_its_releaser_still_returns_the_member(self):
        # 2026-10-21: released members are no longer listed. A legacy auction the releaser already leads keeps
        # settling to them; a legacy listing nobody bid on closes and refuses a first bid.
        self.lua.execute('''
            _SystemTextCatalogLogic = {Get=function(_, key) return key end, Format=function(_, key) return key end}
            DateTime.UtcNow.Elapsed = 2000
            local state = market:CreateState()
            setGlobalState(state)
            seedRelease('listing:own', 'owner-profile', 'BIDDING')
            seedRelease('listing:unbid', 'owner-profile', 'LISTED')
            state = globalState()
            local own = state.listings['listing:own']
            own.currentBid = 100; own.currentBidderProfileCode = 'owner-profile'
            own.currentBidderExpeditionName = 'Seller'; own.auctionEndsAtUtcMs = 9000
            setGlobalState(state)
            local fingerprint = _HttpService:JSONEncode({'owner-profile', 'listing:unbid', 100})
            local refused = app:ExecuteMarketCommand('BID', {listingId='listing:unbid', bidderProfileCode='owner-profile',
                bidderExpeditionName='Seller', amount=100, expectedDebit=100, operationId='bid-unbid-listing',
                fingerprint=fingerprint, expectedMarketVersion=globalState().version})
            assert(not refused.ok and refused.code == 'LISTING_NOT_AVAILABLE', refused.code)
            local stored = globalState().listings['listing:own']
            assert(stored.currentBidderProfileCode == 'owner-profile' and stored.currentBid == 100)
            local view = app:ExecuteMarketCommand('REFRESH', {profileCode='owner-profile'})
            local row = nil
            for _, listing in ipairs(view.market.listings) do if listing.listingId == 'listing:own' then row = listing end end
            assert(row ~= nil and row.isOwnListing and row.myHighestBid, 'the own listing shows as the top bid')
            local unbid = globalState().listings['listing:unbid']
            assert(unbid == nil or (unbid.state == 'DELETED' and unbid.character == nil), 'unbid legacy row closes')
            -- When the auction closes the releaser is the winner and gets the member back as an acquisition.
            DateTime.UtcNow.Elapsed = stored.auctionEndsAtUtcMs + 1
            local closed = app:ExecuteMarketCommand('REFRESH', {profileCode='owner-profile'})
            assert(closed.ok, closed.code)
            local won = closed.entitlements.acquisitions[1]
            assert(won ~= nil and won.listingId == 'listing:own' and won.character.characterId == 'C1',
                'the releaser wins its member back')
        ''')

    def test_own_top_bids_stay_visible_past_the_public_row_cap(self):
        # The "내 입찰 목록" tab must never lose a listing you lead because the public view is capped.
        self.lua.execute('''
            marketRules.PUBLIC_LISTING_MAX_ROWS = 1
            local state = market:CreateState()
            for _, row in ipairs({{'listing:soon', 3000, '', 0}, {'listing:late', 9000, 'bidder', 40}}) do
                state.listings[row[1]] = {schemaVersion=1, listingId=row[1], assetId=row[1], sourceType='NPC',
                    state=row[4] > 0 and 'BIDDING' or 'LISTED', character={characterId=row[1]}, sellerProfileCode='',
                    sellerExpeditionName='', createdAtUtcMs=1000, acceptUntilUtcMs=row[2], auctionEndsAtUtcMs=row[2],
                    startPrice=10, currentBid=row[4], currentBidderProfileCode=row[3],
                    currentBidderExpeditionName='', version=1, appliedOps={schemaVersion=1}}
                table.insert(state.listingOrder, row[1])
            end
            setGlobalState(state)
            local other = app:ExecuteMarketCommand('REFRESH', {profileCode='someone-else'})
            assert(other.ok and #other.market.listings == 1 and other.market.listings[1].listingId == 'listing:soon')
            local mine = app:ExecuteMarketCommand('REFRESH', {profileCode='bidder'})
            assert(mine.ok and #mine.market.listings == 2, 'the capped view still carries the top bid of the bidder')
            assert(mine.market.listings[2].listingId == 'listing:late' and mine.market.listings[2].myHighestBid)
        ''')

    def _install_initializer(self):
        self.lua.execute('''
            tickets, sets, setCode = {}, 0, 0
            _DataStorageService.GetSortableDataStorage = function(_, name)
                assert(name == 'DE_MARKET_INIT_V1')
                return {IncreaseAndWait=function(_, key, n) tickets[key] = (tickets[key] or 0) + n; return 0, tickets[key] end,
                    SetAndWait=function(_, key, n) tickets[key] = n; return 0 end}
            end
            globalStorage.SetAndWait = function(_, key, value)
                assert(key == storage.StateKey)
                sets = sets + 1
                if setCode ~= 0 then return setCode end
                assert(globalRaw == nil, 'an elected create never overwrites a stored market')
                globalRaw = value
                return 0
            end
        ''')

    def test_missing_market_is_created_once_by_the_elected_server(self):
        # Native UpdateAndWait cannot create a missing key (Maker 1000002, 2026-10-10).
        self._install_initializer()
        self.lua.execute('''
            globalRaw = nil
            local loaded = storage:LoadState(market:CreateState())
            assert(loaded.ok and loaded.durable and sets == 1 and globalUpdates == 0, loaded.code)
            assert(loaded.token == globalRaw and tickets[storage.StorageName .. ':' .. storage.StateKey] == 1)
            local again = storage:LoadState(market:CreateState())
            assert(again.ok and sets == 1, 'a stored market is read, never re-created')
            -- Another server that lost the election only re-reads; with nothing stored yet it retries later.
            globalRaw = nil
            local waiting = storage:LoadState(market:CreateState())
            assert(not waiting.ok and waiting.retryable and sets == 1, waiting.code)
        ''')

    def test_elected_server_never_writes_over_a_market_that_predates_the_election(self):
        # Builds before 2026-09-08 created the key with a plain Set; a first read that misses it must not let
        # the elected server replace it.
        self._install_initializer()
        self.lua.execute('''
            local legacy = market:CreateState(); legacy.version = 41
            local reads = 0
            local read = globalStorage.GetAndWait
            globalStorage.GetAndWait = function(self, key)
                if key == storage.StateKey then
                    reads = reads + 1
                    if reads == 1 then return 1000002, nil end
                    return 0, _HttpService:JSONEncode(legacy)
                end
                return read(self, key)
            end
            local loaded = storage:LoadState(market:CreateState())
            assert(loaded.ok and loaded.state.version == 41 and sets == 0, 'the stored market wins')
        ''')

    def test_quota_rejected_create_releases_the_election(self):
        self._install_initializer()
        self.lua.execute('''
            globalRaw, setCode = nil, 1000005
            local first = storage:LoadState(market:CreateState())
            assert(not first.ok and first.code == 'MARKET_STORAGE_INIT_1000005' and globalRaw == nil)
            assert(tickets[storage.StorageName .. ':' .. storage.StateKey] == 0, 'proven absence releases the ticket')
            setCode = 0
            local retried = storage:LoadState(market:CreateState())
            assert(retried.ok and globalRaw ~= nil and sets == 2, retried.code)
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
