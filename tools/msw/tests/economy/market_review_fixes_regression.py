"""Market review fixes over authored mLua bodies; native I/O and clock are explicit host ports.

These are released-format fixtures, not copies of live accounts. No Maker or live DB is used.
"""
import csv
from pathlib import Path
import unittest

import market_outbox_credit_regression as fixture

ROOT = Path(__file__).resolve().parents[4]


class MarketReviewFixture(unittest.TestCase):
    def setUp(self):
        self.base = fixture.MarketOutboxCreditRegression()
        self.base.setUp()
        self.h, self.lua = self.base.h, self.base.lua
        self.h.load_class('PlayerResourceMarketDomainLogic')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/MarketRuleData.csv').open(encoding='utf-8-sig') as stream:
            self.lua.globals().marketRules = self.lua.table_from({r['ruleKey']: int(r['value']) for r in csv.DictReader(stream)})
        self.lua.execute('''
            _SystemTextCatalogLogic={Get=function(_,key)return key end,Format=function(_,key)return key end}
            partWrites,partDeletes,partPages=0,0,0
            failPartWrite,failPartPage,failHeadAfterCommit=false,false,false
            local nativeUpdate=globalStorage.UpdateAndWait
            globalStorage.UpdateAndWait=function(self,key,expected,value)
                assert(#value<=50000,'native Update bound')
                local code,raw=nativeUpdate(self,key,expected,value)
                if code==0 and failHeadAfterCommit then failHeadAfterCommit=false; return 1000004,'' end
                return code,raw
            end
            globalStorage.BatchSetAndWait=function(_,values)
                local saved={}
                for key,value in pairs(values) do
                    assert(#key<=100 and #value<=300000,'native Set bounds')
                    globalArchive[key]=value;partWrites=partWrites+1;table.insert(saved,key)
                    if failPartWrite then return 1000006,saved end
                end
                return 0,saved
            end
            globalStorage.BatchGetAndWait=function(_,keys)
                if partReadHook then local f=partReadHook;partReadHook=nil;f() end
                local rows={}
                for _,key in ipairs(keys) do
                    if globalArchive[key]~=nil then table.insert(rows,{KeyInfo={Key=key},Value=globalArchive[key]}) end
                end
                local pages={index=1,IsLastPage=#rows<=7}
                function pages:GetCurrentPageDatas()
                    local page={}
                    for i=self.index,math.min(#rows,self.index+6) do table.insert(page,rows[i]) end
                    return page
                end
                function pages:LoadNextPageAndWait() if failPartPage then return 1000004 end return 0 end
                function pages:MoveToNextPageAndWait()
                    self.index=self.index+7;self.IsLastPage=self.index+6>=#rows;partPages=partPages+1
                end
                return 0,pages
            end
            globalStorage.BatchDeleteAndWait=function(_,keys)
                for _,key in ipairs(keys) do globalArchive[key]=nil;partDeletes=partDeletes+1 end
                return 0,keys
            end
            function readState()
                local r=storage:LoadState(nil);assert(r.ok,r.code);return r.state
            end
            function largeLegacy()
                local s=market:NormalizeState(market:CreateState())
                s.legacyExtension={text=string.rep('기존원문보존',4000),stamp='unknown-field-kept'}
                s.refunds['offline']={{entitlementId='refund:old',listingId='old',amount=900,state='PENDING'}}
                s.acquisitions['winner']={{entitlementId='acquire:old',listingId='old',state='PENDING',
                    character={characterId='legacy-member',skillFailStreak=2}}}
                s.listings['pending']=releaseListing('pending','seller','RELEASE_PENDING')
                table.insert(s.listingOrder,'pending')
                s.appliedOps['release:seller:old-action']='pending'
                s.bidOperations['bid:old']={profileCode='buyer',fingerprint='["buyer","pending",200]',accepted=true,code='OK'}
                return s
            end
            function migrateLarge()
                globalRaw=_HttpService:JSONEncode(largeLegacy())
                local loaded=storage:LoadState(nil)
                assert(loaded.ok)
                loaded.state.version=loaded.state.version+1
                local r=storage:CompareAndSwap(loaded.token,loaded.state)
                assert(r.ok,r.code)
                return _HttpService:JSONDecode(globalRaw)
            end
        ''')


class MarketPartsStorageRegression(MarketReviewFixture):
    def test_released_sized_flat_state_can_grow_without_dropping_its_original_snapshot(self):
        self.lua.execute('''
            local old=largeLegacy();old.legacyExtension.text='released-sized'
            globalRaw=_HttpService:JSONEncode(old);local original=globalRaw
            assert(#original<49968,'input fits the released writer')
            local loaded=storage:LoadState(nil)
            for i=1,700 do loaded.state.refunds['offline-'..i]={{entitlementId='refund:new:'..i,
                listingId='new',amount=i,state='PENDING'}} end
            loaded.state.version=loaded.state.version+1
            assert(storage:CompareAndSwap(loaded.token,loaded.state).ok)
            local head=_HttpService:JSONDecode(globalRaw)
            assert(head.storageCodec=='MARKET_PARTS_1')
            assert(storage:ReadParts({legacy=head.legacyBackup}).texts.legacy==original)
            local restored=readState()
            assert(restored.refunds.offline[1].amount==900 and restored.refunds['offline-700'][1].amount==700)
            assert(restored.listings.pending.state=='RELEASE_PENDING' and restored.bidOperations['bid:old'].accepted)
        ''')

    def test_legacy_roundtrip_preserves_rights_pending_work_unknown_fields_and_exact_backup(self):
        self.lua.execute('''
            local legacy=_HttpService:JSONEncode(largeLegacy());globalRaw=legacy
            local loaded=storage:LoadState(nil);loaded.state.version=loaded.state.version+1
            assert(storage:CompareAndSwap(loaded.token,loaded.state).ok)
            local head=_HttpService:JSONDecode(globalRaw)
            assert(head.schemaVersion==2 and head.storageCodec=='MARKET_PARTS_1' and #globalRaw<4000)
            local restored=readState()
            assert(restored.legacyExtension.stamp=='unknown-field-kept')
            assert(restored.refunds.offline[1].amount==900 and restored.refunds.offline[1].state=='PENDING')
            assert(restored.acquisitions.winner[1].character.skillFailStreak==2)
            assert(restored.listings.pending.state=='RELEASE_PENDING')
            assert(restored.appliedOps['release:seller:old-action']=='pending' and restored.bidOperations['bid:old'].accepted)
            local backup=storage:ReadParts({legacy=head.legacyBackup})
            assert(backup.ok and backup.texts.legacy==legacy,'byte-identical pre-migration backup')
            assert(partPages>0,'all BatchGet pages are drained')
            assert(not storage:ValidateStoredState(head),'the released v1 admission rejects the physical v2 head')
        ''')

    def test_partial_fragment_ack_never_publishes_a_head_or_replaces_original(self):
        self.lua.execute('''
            globalRaw=_HttpService:JSONEncode(largeLegacy());local original=globalRaw
            local state=readState();state.version=state.version+1;failPartWrite=true
            local r=storage:CompareAndSwap(original,state)
            assert(not r.ok and r.code=='MARKET_PART_SAVE_FAILED' and globalRaw==original and globalUpdates==0)
            failPartWrite=false
            assert(storage:CompareAndSwap(original,state).ok and readState().refunds.offline[1].amount==900)
        ''')

    def test_missing_corrupt_and_failed_page_reads_fail_closed(self):
        self.lua.execute('''
            local head=migrateLarge();local original=globalRaw
            local key=head.parts.metadata.prefix..':1';local content=globalArchive[key]
            globalArchive[key]=nil
            local missing=storage:LoadState(market:CreateState())
            assert(not missing.ok and missing.code=='MARKET_PART_MISSING' and globalRaw==original)
            globalArchive[key]=content..'!'
            local corrupt=storage:LoadState(nil)
            assert(not corrupt.ok and corrupt.code=='MARKET_PART_CORRUPT' and globalRaw==original)
            globalArchive[key]=content;failPartPage=true
            local page=storage:LoadState(nil)
            assert(not page.ok and page.code=='MARKET_PART_PAGE_FAILED' and globalRaw==original)
            failPartPage=false;assert(storage:LoadState(nil).ok)
        ''')

    def test_concurrent_migration_loser_cannot_overwrite_winner(self):
        self.lua.execute('''
            globalRaw=_HttpService:JSONEncode(largeLegacy())
            local a=storage:LoadState(nil);local b=storage:LoadState(nil)
            a.state.version=2;a.state.refunds.offline[1].amount=901
            assert(storage:CompareAndSwap(a.token,a.state).ok)
            b.state.version=2;b.state.refunds.offline[1].amount=777
            local loser=storage:CompareAndSwap(b.token,b.state)
            assert(not loser.ok and loser.conflict and readState().refunds.offline[1].amount==901)
        ''')

    def test_unknown_head_codec_schema_and_bad_reference_do_not_write(self):
        self.lua.execute('''
            local head=migrateLarge();local good=globalRaw;local writes=globalUpdates
            for _,variant in ipairs({'codec','schema','scope','reference'}) do
                local copyHead=_HttpService:JSONDecode(good)
                if variant=='codec' then copyHead.storageCodec='FUTURE' end
                if variant=='schema' then copyHead.schemaVersion=3 end
                if variant=='scope' then copyHead.stateKey='another-market' end
                if variant=='reference' then copyHead.parts.refunds.prefix='foreign:key' end
                globalRaw=_HttpService:JSONEncode(copyHead);local before=globalRaw
                assert(not storage:LoadState(market:CreateState()).ok and globalRaw==before and globalUpdates==writes)
            end
        ''')

    def test_direct_writer_cannot_replace_an_unknown_flat_schema(self):
        self.lua.execute('''
            local future=market:CreateState();future.schemaVersion=3
            globalRaw=_HttpService:JSONEncode(future);local before=globalRaw
            local r=storage:CompareAndSwap(before,market:CreateState())
            assert(not r.ok and globalRaw==before and globalUpdates==0 and partWrites==0)
        ''')

    def test_native_empty_table_encoding_limitation_does_not_drop_empty_legacy_extensions(self):
        self.lua.execute('''
            local encode=_HttpService.JSONEncode
            _HttpService.JSONEncode=function(self,value)
                local function reject(v)
                    if type(v)=='table' then
                        assert(next(v)~=nil,'native empty table')
                        for _,child in pairs(v) do reject(child) end
                    end
                end
                reject(value);return encode(self,value)
            end
            local value=market:NormalizeState(market:CreateState());value.legacyEmpty={}
            local raw=storage:EncodePart(value)
            assert(type(_HttpService:JSONDecode(raw).legacyEmpty)=='table')
            assert(storage:CanStoreBidState(value))
        ''')

    def test_unchanged_parts_are_reused_exactly_and_backup_is_not_deleted(self):
        self.lua.execute('''
            local head=migrateLarge();local loaded=storage:LoadState(nil)
            loaded.state.version=loaded.state.version+1
            local beforeWrites=partWrites
            assert(storage:CompareAndSwap(loaded.token,loaded.state).ok)
            local nextHead=_HttpService:JSONDecode(globalRaw)
            assert(nextHead.parts.refunds.prefix==head.parts.refunds.prefix)
            assert(nextHead.parts.metadata.prefix~=head.parts.metadata.prefix)
            assert(partWrites-beforeWrites==nextHead.parts.metadata.count and partDeletes==head.parts.metadata.count)
            assert(storage:ReadParts({legacy=head.legacyBackup}).ok)
        ''')

    def test_reader_retries_a_changed_head_after_concurrent_fragment_retirement(self):
        self.lua.execute('''
            migrateLarge();local loaded=storage:LoadState(nil)
            loaded.state.version=loaded.state.version+1
            partReadHook=function() assert(storage:CompareAndSwap(loaded.token,loaded.state).ok) end
            local raced=storage:LoadState(nil)
            assert(raced.ok and raced.state.version==loaded.state.version)
        ''')

    def test_unknown_cas_outcome_keeps_fragments_and_replay_reads_committed_rights(self):
        self.lua.execute('''
            globalRaw=_HttpService:JSONEncode(largeLegacy());local loaded=storage:LoadState(nil)
            loaded.state.version=loaded.state.version+1;failHeadAfterCommit=true
            local r=storage:CompareAndSwap(loaded.token,loaded.state)
            assert(not r.ok and r.uncertain)
            assert(readState().refunds.offline[1].amount==900 and partDeletes==0)
        ''')

    def test_utf8_fragments_are_valid_strings_at_every_boundary(self):
        self.lua.execute('''
            local values={};local raw=string.rep('대원🙂환불',1500)
            local ref=storage:PackPart(raw,'refunds',values)
            local n=0
            for _,v in pairs(values) do assert(#v<=4000 and utf8.len(v)~=nil);n=n+1 end
            assert(n==ref.count and storage:ValidatePartReference(ref))
            assert(storage:WriteParts(values).ok)
            local read=storage:ReadParts({refunds=ref});assert(read.ok and read.texts.refunds==raw)
        ''')

    def test_hundreds_of_offline_refunds_do_not_block_bids(self):
        # 2026-10-21: released members are no longer listed, so only the bid path touches the shared market.
        self.lua.execute('''
            local state=market:NormalizeState(market:CreateState())
            for i=1,900 do
                local id='offline-profile-'..i
                state.refunds[id]={{entitlementId='refund:listing:old:'..i,listingId='old',amount=i,state='PENDING'}}
            end
            state.listings['listing:new']=releaseListing('listing:new','','LISTED')
            state.listings['listing:new'].sourceType='SYSTEM_DAILY'
            table.insert(state.listingOrder,'listing:new');setGlobalState(state)
            local fp=_HttpService:JSONEncode({'buyer','listing:new',100})
            local bid=app:ExecuteMarketCommand('BID',{listingId='listing:new',bidderProfileCode='buyer',
                bidderExpeditionName='Buyer',amount=100,expectedDebit=100,operationId='bid:many-offline',
                fingerprint=fp,expectedMarketVersion=state.version,expectedListingVersion=1})
            assert(bid.ok,bid.code)
            local persisted=readState()
            for i=1,900 do assert(persisted.refunds['offline-profile-'..i][1].amount==i) end
            assert(persisted.listings['listing:new'].currentBid==100)
        ''')


class MarketReviewBehaviorRegression(MarketReviewFixture):
    def test_all_61_listings_are_reachable_and_my_bids_filter_is_applied_before_paging(self):
        self.lua.execute('''
            local state=market:NormalizeState(market:CreateState())
            for i=1,61 do
                local id='listing:'..string.format('%03d',i)
                local row=releaseListing(id,'seller','LISTED');row.acceptUntilUtcMs=1000+604800000+i
                if i%2==0 then row.currentBid=100;row.currentBidderProfileCode='buyer';row.auctionEndsAtUtcMs=row.acceptUntilUtcMs end
                state.listings[id]=row;table.insert(state.listingOrder,id)
            end
            local seen={}
            for page=1,11 do
                local view=market:BuildMarketPage(state,'viewer',1000,page,6,'ALL')
                assert(view.pageCount==11 and view.totalCount==61 and #view.listings<=6)
                for _,row in ipairs(view.listings) do assert(not seen[row.listingId]);seen[row.listingId]=true end
            end
            local count=0;for _ in pairs(seen) do count=count+1 end;assert(count==61)
            local mine=market:BuildMarketPage(state,'buyer',1000,5,6,'MY_BIDS')
            assert(mine.pageCount==5 and mine.totalCount==30 and #mine.listings==6)
            for _,row in ipairs(mine.listings) do assert(row.myHighestBid) end
        ''')

    def test_unrelated_mail_change_does_not_reject_a_prepared_bid(self):
        self.lua.execute('''
            seedRelease('listing:one','seller','LISTED')
            local seeded=globalState();seeded.listings['listing:one'].sourceType='SYSTEM_DAILY';setGlobalState(seeded)
            local intent={operationId='bid:unrelated',profileCode='buyer',listingId='listing:one',amount=100,debit=100,
                expeditionName='Buyer',fingerprint=_HttpService:JSONEncode({'buyer','listing:one',100})}
            local ready=app:PrepareBid(intent);assert(ready.ok)
            intent.marketVersion,intent.listingVersion=ready.marketVersion,ready.listingVersion
            local state=globalState();state.mails['other']={{mailId='mail:other',createdAtUtcMs=1,dueDateUtcMs=100000,isRead=false}}
            setGlobalState(state)
            assert(app:ExecuteMarketCommand('READ_MAIL',{profileCode='other',mailId='mail:other'}).ok)
            local r=app:ExecuteMarketCommand('BID',app:BidArguments(intent))
            assert(r.ok and readState().listings['listing:one'].currentBid==100,r.code)
        ''')

    def test_same_listing_change_and_legacy_market_revision_still_fence_pending_bids(self):
        self.lua.execute('''
            seedRelease('listing:one','seller','LISTED')
            local args={listingId='listing:one',bidderProfileCode='buyer',bidderExpeditionName='Buyer',
                amount=100,expectedDebit=100,operationId='bid:changed',fingerprint=_HttpService:JSONEncode({'buyer','listing:one',100}),
                expectedMarketVersion=1,expectedListingVersion=1}
            local state=globalState();state.version=2;state.listings['listing:one'].version=2;setGlobalState(state)
            local r=app:ExecuteMarketCommand('BID',args);assert(not r.ok and r.bidRecorded and r.code=='BID_STATE_CHANGED')
            args.expectedListingVersion=nil
            state.listings['listing:one'].version=1;setGlobalState(state)
            local legacy=app:ExecuteMarketCommand('BID',args)
            assert(not legacy.ok and legacy.bidRecorded and legacy.code=='BID_STATE_CHANGED')
        ''')

    def test_expiry_backlog_never_hides_due_winner_without_creating_its_right(self):
        self.lua.execute('''
            for i=1,30 do seedRelease('listing:unpaid:'..i,'seller','LISTED') end
            seedRelease('listing:won','seller','BIDDING')
            local state=globalState()
            for _,row in pairs(state.listings) do if type(row)=='table' then row.acceptUntilUtcMs=2000 end end
            local row=state.listings['listing:won'];row.currentBid=100;row.currentBidderProfileCode='buyer'
            row.currentBidderExpeditionName='Buyer';row.auctionEndsAtUtcMs=1500
            setGlobalState(state);DateTime.UtcNow.Elapsed=3000
            local r=app:ExecuteMarketCommand('REFRESH',{profileCode='buyer'})
            assert(r.ok and #r.entitlements.acquisitions==1 and r.entitlements.acquisitions[1].listingId=='listing:won')
            local again=app:ExecuteMarketCommand('REFRESH',{profileCode='buyer'})
            assert(again.ok and #again.entitlements.acquisitions==1,'settlement retry cannot duplicate the winner')
        ''')

    def test_legacy_user_auction_keeps_fixed_deadline_and_unbid_rows_take_no_bid(self):
        # 2026-10-21: released members are no longer listed. A legacy auction already running settles at its
        # saved end; a legacy user listing nobody bid on refuses a first bid while it closes.
        self.lua.execute('''
            local state=market:NormalizeState(market:CreateState())
            local row=releaseListing('L','seller','BIDDING')
            row.currentBid=100;row.currentBidderProfileCode='A';row.currentBidderExpeditionName='A'
            row.acceptUntilUtcMs=1000+604800000;row.auctionEndsAtUtcMs=1000+86400000
            state.listings['L']=row;table.insert(state.listingOrder,'L')
            local nextPrice=100+market:BidIncrement(100)
            assert(market:ApplyBid(state,{listingId='L',bidderProfileCode='B',bidderExpeditionName='B',
                amount=nextPrice,expectedDebit=nextPrice},2000).ok)
            assert(row.auctionEndsAtUtcMs==1000+86400000,'later bids never reset the deadline')
            assert(#(state.refunds['A'] or {})==1,'outbid escrow is refunded')
            local unbid=releaseListing('U','seller','LISTED');state.listings['U']=unbid;table.insert(state.listingOrder,'U')
            local refused=market:ApplyBid(state,{listingId='U',bidderProfileCode='B',bidderExpeditionName='B',
                amount=100,expectedDebit=100},2000)
            assert(not refused.ok and refused.code=='LISTING_NOT_AVAILABLE' and unbid.currentBid==0)
            assert(not market:ApplyAction(state,'CANCEL_BID',{listingId='L'},2600).ok)
        ''')


class MarketRefundMailRegression(MarketReviewFixture):
    def setUp(self):
        super().setUp()
        self.base.install_release_ports()
        self.lua.execute('''
            resources={PayloadJson=_HttpService:JSONEncode({schemaVersion=4,dataVersion=1,gold=1000,
                appliedOps={schemaVersion=1},financialOps={schemaVersion=1}})}
            setmetatable(resources,{__index=_PlayerResourceComponent})
            function resources:GetData() return _HttpService:JSONDecode(self.PayloadJson) end
            function resources:RestorePayload(raw) self.PayloadJson=raw end
            function resources:AddGoldOnce(id,amount)
                local r=_PlayerResourceSupportLogic:SupportAddGoldOnce(self:GetData(),id,amount)
                if r.ok and r.mutated then self.PayloadJson=r.payloadJson end
                return r
            end
            function resources:AcknowledgeMarketRefunds(ids)
                local r=_PlayerResourceMarketDomainLogic:AcknowledgeMarketRefunds(self:GetData(),ids)
                if r.ok and r.mutated then self.PayloadJson=r.payloadJson end
                return r
            end
            characters.FindMarketAcquisitionReceipt=function()return nil end
            characters.FindMarketCharacterByAssetId=function()return nil end
            characters.AcknowledgeMarketAcquisitions=function()return false end
            _RecruitArrivalPresentationLogic={PushArrivals=function()end}
            refundId='refund:listing:11111111-1111-1111-1111-111111111111:22222222-2222-2222-2222-222222222222'
            local state=market:CreateState()
            state.refunds['owner-profile']={{entitlementId=refundId,listingId='old',amount=3000,state='PENDING'}}
            state.refunds['foreign-profile']={{entitlementId='refund:foreign',listingId='old',amount=7000,state='PENDING'}}
            setGlobalState(state)
            function refundQuery()
                return {entitlements=market:BuildEntitlements(globalState(),'owner-profile'),
                    mailbox=market:BuildMailboxView(globalState(),'owner-profile',1000)}
            end
        ''')

    def test_background_query_preserves_gold_and_presents_refund_attachment(self):
        self.lua.execute('''
            local q=refundQuery();local sync=app:SyncEntitlements(owner,q)
            assert(sync.ok and not sync.mutated and resources:GetData().gold==1000)
            local mail=app:WithAcquisitionMails(owner,q).mails[1]
            assert(mail.mailId==refundId and mail.claimable and mail.dueDateUtcMs==0)
            assert(_HttpService:JSONDecode(mail.attachmentJson).items.gold==3000)
            assert(globalState().refunds['owner-profile'][1].state=='PENDING')
        ''')

    def test_claim_accepts_released_long_refund_id_and_credits_only_once(self):
        self.lua.execute('''
            assert(#refundId>80)
            local result=app:ClaimMarketAcquisition(owner,refundId)
            assert(result.ok,result.code)
            assert(resources:GetData().gold==4000 and #(globalState().refunds['owner-profile'] or {})==0)
            local again=app:ClaimMarketAcquisition(owner,refundId)
            assert(again.ok and resources:GetData().gold==4000)
        ''')

    def test_foreign_entitlement_cannot_be_claimed(self):
        self.lua.execute('''
            assert(app:ClaimMarketAcquisition(owner,'refund:foreign').ok)
            assert(resources:GetData().gold==1000 and globalState().refunds['foreign-profile'][1].state=='PENDING')
        ''')

    def test_failed_local_save_keeps_mail_and_restores_gold_for_retry(self):
        self.lua.execute('''
            localSaveOk=false
            local r=app:SyncEntitlementsClaiming(owner,refundQuery(),{[refundId]=true})
            assert(not r.ok and resources:GetData().gold==1000)
            assert(globalState().refunds['owner-profile'][1].state=='PENDING')
            assert(#app:WithAcquisitionMails(owner,refundQuery()).mails==1)
            localSaveOk=true
            assert(app:SyncEntitlementsClaiming(owner,refundQuery(),{[refundId]=true}).ok)
            assert(resources:GetData().gold==4000)
        ''')

    def test_failed_shared_ack_reconnect_finishes_receipt_without_another_credit(self):
        self.lua.execute('''
            local ack=app.AcknowledgeEntitlements
            app.AcknowledgeEntitlements=function()return {ok=false,code='TIMEOUT'}end
            local r=app:SyncEntitlementsClaiming(owner,refundQuery(),{[refundId]=true})
            assert(r.ok and r.ackPending and resources:GetData().gold==4000)
            local saved=resources.PayloadJson;resources:RestorePayload(saved)
            assert(#app:WithAcquisitionMails(owner,refundQuery()).mails==0,'a paid receipt is never offered as new mail')
            app.AcknowledgeEntitlements=ack
            assert(app:SyncEntitlements(owner,refundQuery()).ok and resources:GetData().gold==4000)
            assert(#(globalState().refunds['owner-profile'] or {})==0)
        ''')

    def test_legacy_boolean_receipt_is_acknowledged_without_double_refund(self):
        self.lua.execute('''
            local data=resources:GetData();data.appliedOps[refundId]=true;data.gold=4000
            resources:RestorePayload(_HttpService:JSONEncode(data))
            assert(#app:WithAcquisitionMails(owner,refundQuery()).mails==0)
            assert(app:SyncEntitlements(owner,refundQuery()).ok and resources:GetData().gold==4000)
            assert(#(globalState().refunds['owner-profile'] or {})==0)
        ''')


if __name__ == '__main__':
    unittest.main()
