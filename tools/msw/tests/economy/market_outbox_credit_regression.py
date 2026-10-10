"""Transfer-market release outbox recovery over authored mLua and bounded native ports.

The release/outbox/application/storage/domain methods are production bodies. JSON,
DataStorage, entity components outside the market boundary, catalog delivery and wall
clock are explicit host ports. This does not claim Maker, native DataStorage timing,
cross-instance concurrency, or the complete market feature.
"""
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class MarketOutboxCreditRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("DurableOutboxPortLogic")
        self.h.load_class("PendingJobMarketOutboxLogic")
        self.h.load_class("PendingJobComponent", {
            "RestorePayload", "ReplaceData", "CreateWorkingCopy",
            "EnqueueMarketRelease", "GetMarketReleaseOutbox", "AckMarketRelease",
        })
        self.h.load_class("PlayerInventorySupportLogic", {"OptimizedItemsFor", "HasPendingEngravingChoice", "PriceOptimizedSale"})
        self.lua.execute(r'''
            app = _TransferMarketApplicationLogic
            market = _TransferMarketLogic
            storage = _TransferMarketStorageLogic

            -- Catalog/native engine boundaries are explicit ports. Release reconciliation
            -- does not depend on daily NPC generation, so keep that unrelated branch inert.
            marketRules = {
                USER_LISTING_MS=10000, AUCTION_MS=5000,
                RELEASE_PAYOUT_BASE=100, RELEASE_PAYOUT_SCORE_FACTOR=1,
                RELEASE_PAYOUT_MIN=1, RELEASE_PAYOUT_MAX=100000,
                AUCTION_PRICE_BASE=100, AUCTION_PRICE_SCORE_FACTOR=1,
                AUCTION_PRICE_MIN=1, AUCTION_PRICE_MAX=100000,
                GROWTH_LEVEL_FACTOR=1, GROWTH_PROMOTION_FACTOR=1,
                GROWTH_ABILITY_FACTOR=1, GROWTH_POTENTIAL_FACTOR=1,
                GROWTH_UNIQUE_LEVEL_FACTOR=1, GROWTH_SKILL_COUNT_FACTOR=1,
                GROWTH_STAT_FACTOR=1, BID_AMOUNT_MAX=1000000,
                BID_INCREMENT_MIN=1, BID_INCREMENT_BP=100,
                MAIL_RETENTION_MS=100000, MAILBOX_MAX_ROWS=10,
            }
            _MarketCatalogLogic = {
                EnsureLoaded=function() return true end,
                GetRuleInteger=function(_, key) assert(marketRules[key] ~= nil, key); return marketRules[key] end,
            }
            _CharacterGenerationCatalogLogic = {EnsureLoaded=function() return true end}
            _CharacterDomainLogic = {
                SanitizeTransferCharacter=function(_, value) return copy(value) end,
                ResolveDisplayName=function(_, value) return value.displayName or value.characterId or '' end,
            }
            _SharedStoragePolicyCatalogLogic = {WaitBeforeCasRetry=function() end}
            market.EnsureDailyListings = function() return false end
            Environment = {IsPublishedPlay=function() return true end}
            DateTime.UtcNow.Elapsed = 1000

            storage.StorageName = 'market-credit-test'
            storage.StateKey = 'market:state:v1'
            storage.MaxCasRetries = 3

            globalReadCode, globalUpdateCode = 0, 0
            globalReads, globalUpdates, archiveWrites = 0, 0, 0
            globalArchive, userArchive = {}, {}
            globalRaw = _HttpService:JSONEncode(market:CreateState())

            globalStorage = {
                GetAndWait=function(_, key)
                    globalReads = globalReads + 1
                    if key == storage.StateKey then
                        if globalReadCode ~= 0 then return globalReadCode, '' end
                        return 0, globalRaw
                    end
                    local raw = globalArchive[key]
                    if raw == nil then return 1000002, nil end
                    return 0, raw
                end,
                UpdateAndWait=function(_, key, expected, replacement)
                    globalUpdates = globalUpdates + 1
                    assert(key == storage.StateKey)
                    if globalUpdateCode ~= 0 then return globalUpdateCode, '' end
                    if expected ~= globalRaw then return 2000000, globalRaw end
                    globalRaw = replacement
                    return 0, replacement
                end,
                BatchSetAndWait=function(_, values)
                    archiveWrites = archiveWrites + 1
                    local keys = {}
                    for key, raw in pairs(values) do globalArchive[key] = raw; table.insert(keys, key) end
                    return 0, keys
                end,
            }
            function userStorage(profile)
                userArchive[profile] = userArchive[profile] or {}
                return {
                    GetAndWait=function(_, key)
                        local raw = userArchive[profile][key]
                        if raw == nil then return 1000002, nil end
                        return 0, raw
                    end,
                    BatchSetAndWait=function(_, values)
                        archiveWrites = archiveWrites + 1
                        local keys = {}
                        for key, raw in pairs(values) do userArchive[profile][key] = raw; table.insert(keys, key) end
                        return 0, keys
                    end,
                }
            end
            _DataStorageService = {
                GetGlobalDataStorage=function(_, name) assert(name == storage.StorageName); return globalStorage end,
                GetUserDataStorage=function(_, profile) return userStorage(profile) end,
            }

            pending = setmetatable({PayloadJson='', CachedJson='', CachedData=nil}, {__index=_PendingJobComponent})
            pending:RestorePayload(_HttpService:JSONEncode({
                schemaVersion=1, dataVersion=1, jobs={schemaVersion=1},
                marketReleaseOutbox={schemaVersion=1},
            }))
            manager = {
                LoadComplete=true, LoadSucceeded=true, RequestReady=true,
                MarkDomainsDirty=function() end,
            }
            coordinator = {WriteInProgress=false, OperationInProgress=false, Closing=false}
            localSaveOk, localSaveCalls = true, 0
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                localSaveCalls = localSaveCalls + 1
                return localSaveOk
            end
            owner = {
                PlayerComponent={ProfileCode='owner-profile', UserId='owner-user', Nickname='Owner'},
                GetComponent=function(self, name)
                    if name == 'script.PendingJobComponent' then return pending end
                    if name == 'script.PlayerDBManagerComponent' then return manager end
                    if name == 'script.PlayerSaveCoordinatorComponent' then return coordinator end
                    return nil
                end,
            }

            function outboxIds()
                local result = {}
                for _, row in ipairs(pending:GetMarketReleaseOutbox()) do result[row.listingId] = true end
                return result
            end
            function enqueue(id, action)
                return pending:EnqueueMarketRelease(id, action or ('enqueue:'..id))
            end
            function globalState()
                return _HttpService:JSONDecode(globalRaw)
            end
            function setGlobalState(state)
                globalRaw = _HttpService:JSONEncode(market:NormalizeState(state))
            end
            function releaseListing(id, seller, state)
                return {
                    schemaVersion=1, listingId=id, assetId=id, sourceType='USER_RELEASE',
                    state=state or 'RELEASE_PENDING', character={characterId='C1', displayName='One'},
                    releaseFingerprint='fingerprint:'..id, sellerProfileCode=seller,
                    sellerExpeditionName='Seller', createdAtUtcMs=1000, acceptUntilUtcMs=11000,
                    auctionEndsAtUtcMs=0, startPrice=100, currentBid=0,
                    currentBidderProfileCode='', currentBidderExpeditionName='',
                    releasePayout=100, version=1, appliedOps={schemaVersion=1},
                }
            end
            function seedRelease(id, seller, state)
                local data = globalState()
                data.listings[id] = releaseListing(id, seller, state)
                table.insert(data.listingOrder, id)
                setGlobalState(data)
            end
            function countListings()
                local count = 0
                for key, value in pairs(globalState().listings or {}) do
                    if key ~= 'schemaVersion' and type(value) == 'table' then count = count + 1 end
                end
                return count
            end
        ''')

    def test_empty_published_read_is_missing_without_writing(self):
        self.lua.execute(r'''
            for _, variant in ipairs({'empty', 'nil', 'notfound'}) do
                globalRaw = variant == 'nil' and nil or ''
                if variant == 'nil' then globalRaw = nil end
                globalReadCode = variant == 'notfound' and 1000002 or 0
                local result = storage:LoadState(nil)
                assert(not result.ok and result.code == 'MARKET_STORAGE_MISSING', variant)
            end
            assert(globalUpdates == 0 and archiveWrites == 0)
        ''')

    def test_empty_initialization_elects_one_creator_and_reloads_the_winner(self):
        # Native UpdateAndWait cannot create a missing key (Maker returned 1000002 on 2026-10-10), so one server
        # wins an atomic counter ticket and Sets the empty aggregate once; a loser only re-reads the winner.
        self.lua.execute(r'''
            local ticket, sets = 0, 0
            _DataStorageService.GetSortableDataStorage = function(_, name)
                assert(name == 'DE_MARKET_INIT_V1')
                return {IncreaseAndWait=function(_, key, n) ticket = ticket + n; return 0, ticket end}
            end
            globalStorage.SetAndWait = function(_, key, value) sets = sets + 1; globalRaw = value; return 0 end
            globalRaw = ''
            local initial = market:CreateState()
            local result = storage:LoadState(initial)
            assert(result.ok and sets == 1 and globalUpdates == 0 and result.token == globalRaw)
            globalRaw = ''
            local winner = market:CreateState(); winner.version = 27
            globalStorage.GetAndWait = function(_, key)
                if globalRaw == '' then globalRaw = _HttpService:JSONEncode(winner); return 0, '' end
                return 0, globalRaw
            end
            result = storage:LoadState(initial)
            assert(result.ok and result.state.version == 27 and sets == 1, 'must reload the competing writer')
        ''')

    def test_read_failures_and_nonempty_corruption_do_not_become_missing(self):
        self.lua.execute(r'''
            for _, code in ipairs({1000004, 1000005, 1000006}) do
                globalReadCode = code; globalRaw = ''
                assert(storage:LoadState(market:CreateState()).code == 'MARKET_STORAGE_LOAD_'..code)
            end
            globalReadCode = 0; globalRaw = '{broken-json'
            assert(storage:LoadState(market:CreateState()).code == 'MARKET_STORAGE_INVALID')
            assert(globalUpdates == 0, 'failed reads and corrupt data must not be overwritten')
        ''')

    def test_reset_backup_archives_empty_market_and_requires_matching_ack(self):
        self.h.load_class('OperatorAccountResetLogic', {'Backup', 'BackupMode', 'MarketBackupRows'})
        self.h.load_class('OperatorAccountResetScopeLogic', {'ScopeSet'})
        self.lua.execute(r'''
            globalRaw = ''
            local sent, ackMatches = nil, true
            _PersistenceDomainRegistryLogic = {GetDescriptors=function() return {} end}
            _UtcSchedulePolicyLogic = {NowUtcMs=function() return 1000 end}
            _LiveOpsTransportStorageLogic = {
                Configuration=function() return {enabled=true} end,
                Request=function(_, route, doc)
                    assert(route == 'ingest'); sent = doc
                    return {ok=true, ackId=ackMatches and doc.backupId or 'wrong-copy'}
                end,
            }
            local job = {id='empty-market-reset', actorProfileCode='operator', shared={},
                plan={scopes={'MARKET'}, resetEpoch=1}}
            local result = _OperatorAccountResetLogic:Backup(owner, job)
            assert(result.ok and sent.shared.marketMissing == true and sent.shared.market == nil)
            assert(sent.kind == 'DE_ACCOUNT_RESET_BACKUP' and sent.environment == 'PUBLISHED')
            assert(globalUpdates == 0, 'backup must not create or overwrite market data')
            ackMatches = false
            assert(_OperatorAccountResetLogic:Backup(owner, job).code == 'BACKUP_DEFERRED')
            sent = nil; globalReadCode = 1000005
            assert(_OperatorAccountResetLogic:Backup(owner, job).code == 'MARKET_STORAGE_LOAD_1000005')
            assert(sent == nil, 'failed market read must stop before upload')
        ''')

    def test_outbox_enqueue_and_ack_are_targeted_and_idempotent(self):
        self.lua.execute(r'''
            local first = enqueue('listing:a', 'enqueue:a')
            local duplicate = enqueue('listing:a', 'enqueue:a-again')
            enqueue('listing:b', 'enqueue:b')
            assert(first.ok and first.mutated and duplicate.ok and not duplicate.mutated)
            local ids = outboxIds(); assert(ids['listing:a'] and ids['listing:b'])
            local ack = pending:AckMarketRelease('listing:a', 'ack:a')
            assert(ack.ok and ack.mutated)
            ids = outboxIds(); assert(not ids['listing:a'] and ids['listing:b'])
            local repeatAck = pending:AckMarketRelease('listing:a', 'ack:a-repeat')
            assert(repeatAck.ok and not repeatAck.mutated and outboxIds()['listing:b'])
        ''')

    def test_shared_read_exhaustion_retains_durable_outbox(self):
        self.lua.execute(r'''
            enqueue('listing:exhausted')
            local before = pending.PayloadJson
            globalReadCode = 1000005
            local result = app:ReconcileReleaseOutbox(owner)
            assert(not result.ok and result.code == 'MARKET_STORAGE_LOAD_1000005')
            assert(pending.PayloadJson == before and outboxIds()['listing:exhausted'])
            assert(globalReads == 1 and globalUpdates == 0 and localSaveCalls == 0)
        ''')

    def test_foreign_pending_release_is_not_acknowledged(self):
        self.lua.execute(r'''
            enqueue('listing:foreign')
            seedRelease('listing:foreign', 'other-profile', 'RELEASE_PENDING')
            local result = app:ReconcileReleaseOutbox(owner)
            assert(result.ok and result.reconciled == 0)
            assert(outboxIds()['listing:foreign'])
            assert(globalState().listings['listing:foreign'].state == 'RELEASE_PENDING')
            assert(localSaveCalls == 0)
        ''')

    def test_shared_activation_survives_failed_local_ack_save(self):
        self.lua.execute(r'''
            enqueue('listing:save-fail')
            seedRelease('listing:save-fail', 'owner-profile', 'RELEASE_PENDING')
            local before = pending.PayloadJson
            localSaveOk = false
            local result = app:ReconcileReleaseOutbox(owner)
            assert(not result.ok and result.code == 'SAVE_FAILED' and result.reconciled == 0)
            assert(globalState().listings['listing:save-fail'].state == 'LISTED')
            assert(pending.PayloadJson == before and outboxIds()['listing:save-fail'])
            assert(globalUpdates == 1 and localSaveCalls == 1)
        ''')

    def test_retry_clears_only_release_proven_acknowledged(self):
        self.lua.execute(r'''
            enqueue('listing:activated')
            enqueue('listing:unknown')
            seedRelease('listing:activated', 'owner-profile', 'LISTED')
            local result = app:ReconcileReleaseOutbox(owner)
            assert(result.ok and result.reconciled == 1)
            local ids = outboxIds()
            assert(not ids['listing:activated'] and ids['listing:unknown'])
            assert(globalUpdates == 0 and localSaveCalls == 1)
        ''')

    def test_retired_release_receipt_allows_local_outbox_ack(self):
        self.lua.execute(r'''
            enqueue('listing:retired')
            globalArchive['retired:listing:retired'] = _HttpService:JSONEncode({
                listingId='listing:retired', sellerProfileCode='owner-profile',
                state='DELETED', operations={},
            })
            local result = app:ReconcileReleaseOutbox(owner)
            assert(result.ok and result.reconciled == 1)
            assert(not outboxIds()['listing:retired'] and localSaveCalls == 1)
            assert(globalUpdates == 0)
        ''')

    def install_release_ports(self):
        self.lua.execute(r'''
            characters = {PayloadJson=_HttpService:JSONEncode({dataVersion=1,characters={
                {characterId='C1',retired=false},{characterId='C2',retired=false},
                {characterId='C3',retired=false},{characterId='C4',retired=false}}})}
            function characters:RestorePayload(raw) self.PayloadJson=raw end
            function characters:GetData() return _HttpService:JSONDecode(self.PayloadJson) end
            function characters:FindCharacter(id)
                for _, row in ipairs(self:GetData().characters or {}) do if row.characterId==id then return row end end
                return nil
            end
            function characters:GetEligibility() return {ok=true,code='OK'} end
            function characters:BuildMarketSnapshot(id)
                return {characterId=id,displayName='Release One',level=1,promotion=0,ability=0,potential=0,
                    uniqueSkillLevel=1,skillSlots={},stats={str=0,agi=0,int=0,vit=0,sense=0,luck=0}}
            end
            function characters:RemoveForMarket(id, expectedVersion)
                local data=self:GetData()
                if data.dataVersion~=expectedVersion then return {ok=false,code='VERSION_CONFLICT'} end
                local nextRows, found={},false
                for _, row in ipairs(data.characters or {}) do
                    if row.characterId==id then found=true else table.insert(nextRows,row) end
                end
                if not found then return {ok=false,code='CHARACTER_NOT_FOUND'} end
                data.characters=nextRows;data.dataVersion=data.dataVersion+1
                self.PayloadJson=_HttpService:JSONEncode(data)
                return {ok=true,code='OK',mutated=true}
            end
            -- Release clears squads and equipment in its own unit of work (2026-10-09).
            squads={PayloadJson='{"squads":[]}',GetData=function()return {squads={}}end}
            function squads:RestorePayload(raw) self.PayloadJson=raw end
            function squads:RemoveCharacterFromAllSquads() return {ok=true,code='OK',mutated=false,clearedPresetCount=0} end
            inventory={PayloadJson='{"items":{}}',GetData=function()return {equippedByCharacter={},items={}}end}
            function inventory:RestorePayload(raw) self.PayloadJson=raw end
            function inventory:DetachCharacterForMarket() return {ok=true,code='OK',mutated=false} end
            -- Bound (optimized) gear is sold with the release; saleGoldFake stands in for the sale table total.
            saleGoldFake=0
            function inventory:SellOptimizedForCharacter()
                return {ok=true,code='OK',mutated=saleGoldFake>0,sold={},saleGold=saleGoldFake}
            end
            resources={PayloadJson=_HttpService:JSONEncode({gold=0,applied={}})}
            function resources:RestorePayload(raw) self.PayloadJson=raw end
            payoutCalls=0
            function resources:AddGoldOnce(operationId, amount)
                local data=_HttpService:JSONDecode(self.PayloadJson)
                if data.applied[operationId] then return {ok=true,mutated=false,gold=data.gold} end
                payoutCalls=payoutCalls+1;data.gold=data.gold+amount;data.applied[operationId]=true
                self.PayloadJson=_HttpService:JSONEncode(data)
                return {ok=true,mutated=true,gold=data.gold}
            end
            pending.ReleaseCharacterLinks=function() return {ok=true,code='OK',mutated=false} end
            mailedSales={}
            mailbox={PayloadJson='{}'}
            function mailbox:RestorePayload(raw) self.PayloadJson=raw end
            function mailbox:DeliverEquipmentSaleProceeds(deliveryId, gold, name)
                table.insert(mailedSales,{deliveryId=deliveryId,gold=gold,name=name})
                return {ok=true,mailed=true}
            end
            _PersistenceDomainRegistryLogic.GeneralMailKey=_PersistenceDomainRegistryLogic.GeneralMailKey or 'GeneralMail'
            owner.GetComponent=function(self,name)
                if name=='script.PendingJobComponent' then return pending end
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
                if name=='script.CharacterDataComponent' then return characters end
                if name=='script.SquadDataComponent' then return squads end
                if name=='script.PlayerInventoryComponent' then return inventory end
                if name=='script.PlayerResourceComponent' then return resources end
                if name=='script.PlayerGeneralMailComponent' then return mailbox end
                return nil
            end
        ''')

    def test_duplicate_release_request_never_pays_twice(self):
        self.install_release_ports()
        self.lua.execute(r'''
            local first=app:ReleaseCharacter(owner,'C1',1,'release-action')
            assert(first.ok and payoutCalls==1 and countListings()==1)
            local gold=_HttpService:JSONDecode(resources.PayloadJson).gold
            local second=app:ReleaseCharacter(owner,'C1',1,'release-action')
            assert(not second.ok and second.code=='CHARACTER_NOT_FOUND')
            assert(payoutCalls==1 and _HttpService:JSONDecode(resources.PayloadJson).gold==gold)
            assert(countListings()==1 and #pending:GetMarketReleaseOutbox()==0)
        ''')

    def test_release_pays_the_bonus_now_and_mails_the_bound_gear_sale_once(self):
        # 2026-10-10: the transfer bonus is credited at once; the exclusive gear sale total arrives as one mail.
        self.install_release_ports()
        self.lua.execute(r'''
            saleGoldFake=120
            local before=_HttpService:JSONDecode(resources.PayloadJson).gold
            local first=app:ReleaseCharacter(owner,'C1',1,'release-sale')
            assert(first.ok and payoutCalls==1, 'only the transfer bonus is a direct credit: '..tostring(payoutCalls))
            local payload=_HttpService:JSONDecode(first.payloadJson)
            assert(payload.saleGold==120 and payload.saleMailed==true and payload.releasePayout>0)
            local data=_HttpService:JSONDecode(resources.PayloadJson)
            assert(data.gold==before+payload.releasePayout)
            assert(#mailedSales==1 and mailedSales[1].gold==120 and mailedSales[1].name=='Release One'
                and string.sub(mailedSales[1].deliveryId,1,20)=='market-release-sale:', 'one mail keyed by listing')
            local second=app:ReleaseCharacter(owner,'C1',1,'release-sale')
            assert(not second.ok and payoutCalls==1 and #mailedSales==1
                and _HttpService:JSONDecode(resources.PayloadJson).gold==data.gold)
        ''')

    def seed_bid_listing(self, deadline=2000):
        self.lua.globals().bidDeadline = deadline
        self.lua.execute(r'''
            local state=market:CreateState()
            state.listings['listing:deadline']={schemaVersion=1,listingId='listing:deadline',assetId='listing:deadline',
                sourceType='NPC',state='LISTED',character={characterId='NPC'},sellerProfileCode='',sellerExpeditionName='',
                createdAtUtcMs=1000,acceptUntilUtcMs=bidDeadline,auctionEndsAtUtcMs=bidDeadline,startPrice=10,currentBid=0,
                currentBidderProfileCode='',currentBidderExpeditionName='',version=1,appliedOps={schemaVersion=1}}
            table.insert(state.listingOrder,'listing:deadline')
            setGlobalState(state)
        ''')

    def test_bid_before_deadline_uses_server_clock(self):
        self.seed_bid_listing()
        self.lua.execute(r'''
            DateTime.UtcNow.Elapsed=1999
            local fingerprint=_HttpService:JSONEncode({'bidder','listing:deadline',10})
            local result=app:ExecuteMarketCommand('BID',{listingId='listing:deadline',bidderProfileCode='bidder',
                bidderExpeditionName='Bidder',amount=10,expectedDebit=10,operationId='bid-op-before',
                fingerprint=fingerprint,expectedMarketVersion=1,clientNowUtcMs=999999999})
            assert(result.ok and globalState().listings['listing:deadline'].currentBid==10)
        ''')

    def test_client_retroactive_time_cannot_reopen_server_deadline(self):
        self.seed_bid_listing()
        self.lua.execute(r'''
            DateTime.UtcNow.Elapsed=2000
            local fingerprint=_HttpService:JSONEncode({'bidder','listing:deadline',10})
            local result=app:ExecuteMarketCommand('BID',{listingId='listing:deadline',bidderProfileCode='bidder',
                bidderExpeditionName='Bidder',amount=10,expectedDebit=10,operationId='bid-op-deadline',
                fingerprint=fingerprint,expectedMarketVersion=1,clientNowUtcMs=1})
            assert(not result.ok and result.code=='AUCTION_CLOSED' and result.bidRecorded)
            local state=globalState()
            assert(state.listings['listing:deadline'].currentBid==0)
            assert(state.bidOperations['bid-op-deadline'].code=='AUCTION_CLOSED')
        ''')

    def test_storage_read_crossing_deadline_cannot_accept_late_bid(self):
        self.seed_bid_listing()
        self.lua.execute(r'''
            local originalGet = globalStorage.GetAndWait
            globalStorage.GetAndWait = function(self, key)
                local code, raw = originalGet(self, key)
                if key == storage.StateKey then DateTime.UtcNow.Elapsed = bidDeadline end
                return code, raw
            end
            DateTime.UtcNow.Elapsed = bidDeadline - 1
            local fingerprint = _HttpService:JSONEncode({'bidder', 'listing:deadline', 10})
            local result = app:ExecuteMarketCommand('BID', {listingId='listing:deadline',
                bidderProfileCode='bidder', bidderExpeditionName='Bidder', amount=10,
                expectedDebit=10, operationId='bid-op-read-delay', fingerprint=fingerprint,
                expectedMarketVersion=1})
            assert(not result.ok and result.code == 'AUCTION_CLOSED' and result.bidRecorded)
            local state = globalState()
            assert(state.listings['listing:deadline'].currentBid == 0)
            assert(state.bidOperations['bid-op-read-delay'].code == 'AUCTION_CLOSED')
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
