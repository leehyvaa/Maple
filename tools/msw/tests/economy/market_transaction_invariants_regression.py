"""Market invariants over production application/domain/UoW/retention/codec bodies.

Native storage, clock and peripheral roster/inventory ports are synthetic.
No Maker or live account access.
"""
import csv
from pathlib import Path
import unittest

import market_followup_fixes_regression as previous


class MarketTransactionInvariantsRegression(unittest.TestCase):
    def setUp(self):
        base = previous.MarketFollowupFixesRegression()
        base.setUp()
        self.h, self.lua = base.h, base.lua
        self.h.load_class('PlayerResourceComponent', {
            'PrepareForPersistence', 'PreparePersistenceDraft', 'CollectLedgerPinSet', 'CreateWorkingCopy',
            'ApplySupportPayload', 'BeginMarketBid', 'ResolveMarketBid',
            'AcknowledgeMarketBid', 'PrepareMarketBidDebit'})
        self.h.load_class('PlayerSaveCoordinatorComponent', {'BuildByteReport'})
        self.h.load_class('PersistencePayloadCodecLogic')
        self.h.load_class('PersistenceTextKeyCodecLogic')
        self.h.load_class('OperatorAccountResetScopeLogic')
        self.h.load_class('OperatorAccountResetLogic', {'PrepareMarketReset', 'ApplyAccount', 'Execute'})
        with (Path(__file__).resolve().parents[4] / 'RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            descriptors = {row['domainKey']: {
                'key': row['domainKey'], 'domainKey': row['domainKey'], 'componentType': row['componentType'],
                'codecId': row['codecId'], 'schemaVersion': int(row['schemaVersion']),
                'warnBytes': int(row['warnBytes']), 'maxBytes': int(row['maxBytes'])
            } for row in csv.DictReader(stream) if row['enabled'] == 'true'}
        self.lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor = (
            lambda _, key: self.lua.table_from(descriptors[key]) if key in descriptors else None)
        self.lua.execute('''
            setmetatable(resources,{__index=_PlayerResourceComponent})
            _DimensionCrystalSplitLogic={Settle=function()return false end}
            local sequence=0
            _UtilLogic.NewGuid=function()
                sequence=sequence+1
                return string.format('44444444-4444-4444-4444-%012d',sequence)
            end
            function bindOwner(who)
                local components={}
                for _,key in ipairs({'PendingJobComponent','PlayerDBManagerComponent','PlayerSaveCoordinatorComponent',
                    'CharacterDataComponent','SquadDataComponent','PlayerInventoryComponent','PlayerResourceComponent',
                    'PlayerGeneralMailComponent'}) do components['script.'..key]=who:GetComponent('script.'..key) end
                who.components=components
                who.GetComponent=function(self,key)return self.components[key]end
                local db=who:GetComponent('script.PlayerDBManagerComponent')
                db.Entity=who;db._T=db._T or {}
                local nativeCoordinator=who:GetComponent('script.PlayerSaveCoordinatorComponent')
                nativeCoordinator._T=nativeCoordinator._T or {}
                nativeCoordinator.QueueBusinessContinuation=nativeCoordinator.QueueBusinessContinuation or function()end
                nativeCoordinator.ScheduleWriteRecovery=nativeCoordinator.ScheduleWriteRecovery or function()end
                local wallet=who:GetComponent('script.PlayerResourceComponent')
                wallet.Entity=who;wallet._T=wallet._T or {}
                db.owner=who;db.saves=0;db.maxResourceBytes=0;db.failReason=''
                function db:SaveDomainsAtomicAndWait(keys,reason)
                    if reason==self.failReason then self.failReason='';return false end
                    local values={}
                    for _,key in ipairs(keys) do
                        local desc=_PersistenceDomainRegistryLogic:GetDescriptor(key)
                        local comp=self.owner:GetComponent(desc.componentType)
                        if key=='Resources' then
                            comp:PrepareForPersistence(nil,self.owner:GetComponent('script.PendingJobComponent'):GetData())
                            self.maxResourceBytes=math.max(self.maxResourceBytes,#comp.PayloadJson)
                        end
                        if key=='Resources' or key=='PendingJobs' then
                            local encoded=_PersistencePayloadCodecLogic:EncodePayload(comp.PayloadJson,desc)
                            assert(encoded.ok,encoded.code);values[key]=encoded.storedJson
                        else values[key]=comp.PayloadJson end
                    end
                    local report=_PlayerSaveCoordinatorComponent:BuildByteReport(values,keys)
                    if report.overLimitKey~='' then return false end
                    local profile=self.owner.PlayerComponent.ProfileCode
                    userArchive[profile]=userArchive[profile] or {}
                    for key,value in pairs(values) do userArchive[profile][key]=value end
                    self.saves=self.saves+1
                    return true
                end
            end
            bindOwner(owner)
            function reloadWallet(who)
                local comp=who:GetComponent('script.PlayerResourceComponent')
                local raw=userArchive[who.PlayerComponent.ProfileCode].Resources
                local decoded=_PersistencePayloadCodecLogic:DecodePayload(raw,_PersistenceDomainRegistryLogic:GetDescriptor('Resources'))
                assert(decoded.ok);comp:RestorePayload(decoded.logicalJson)
            end
            function intentFor(index,profile,listing,amount)
                local clientId='market-bid-1-'..string.format('22222222-2222-2222-2222-%012d',index)
                return clientId,{operationId='bid:'..string.format('33333333-3333-3333-3333-%012d',index),
                    profileCode=profile,listingId=listing,amount=amount,debit=amount,clientActionId=clientId,
                    expeditionName='Test Expedition',marketVersion=1,listingVersion=1,
                    fingerprint=_HttpService:JSONEncode({profile,listing,amount})}
            end
            function seedWalletHistory(count)
                local data=resources:GetData();data.gold=100000000;data.futureField={kept='legacy'}
                resources:RestorePayload(_HttpService:JSONEncode(data))
                for i=1,count do
                    local clientId,intent=intentFor(i,owner.PlayerComponent.ProfileCode,'listing:historic-'..i,1000)
                    assert(resources:BeginMarketBid(clientId,intent).ok)
                    assert(resources:ResolveMarketBid('market-bid:'..clientId,intent.fingerprint,true,'OK').ok)
                    assert(resources:AcknowledgeMarketBid('market-bid:'..clientId,intent.fingerprint).ok)
                end
            end
            function beginPersistedBid()
                seedRelease('listing:reset-test','seller','LISTED')
                local clientId,intent=intentFor(900,'owner-profile','listing:reset-test',500)
                local prepared=app:PrepareBid(intent);assert(prepared.ok,prepared.code)
                intent.marketVersion,intent.listingVersion=prepared.marketVersion,prepared.listingVersion
                assert(resources:BeginMarketBid(clientId,intent).ok)
                assert(manager:SaveDomainsAtomicAndWait({'Resources'},'MARKET_BID_DEBIT'))
                return 'market-bid:'..clientId,intent
            end
        ''')

    def test_repeated_real_bids_keep_wallet_bounded_and_replay_does_not_charge_again(self):
        self.lua.execute('''
            setGlobalState(market:CreateState());seedRelease('listing:active','seller','LISTED')
            seedWalletHistory(48)
            for i=100,175 do
                local listing=readState().listings['listing:active']
                local amount=market:BuildPublicListing(listing,'owner-profile',1000).minimumBid
                local clientId=intentFor(i,'owner-profile','listing:active',amount)
                local before=resources:GetData().gold
                local r=app:PlaceBid(owner,'listing:active',amount,clientId);assert(r.ok,r.code)
                local after=resources:GetData().gold
                assert(before-after==amount-listing.currentBid)
                assert(app:PlaceBid(owner,'listing:active',amount,clientId).ok and resources:GetData().gold==after)
                reloadWallet(owner)
                assert(resources:GetData().gold==after and resources:GetData().futureField.kept=='legacy')
                assert(#_PlayerResourceMarketDomainLogic:PendingBids(resources:GetData())==0)
            end
            assert(manager.maxResourceBytes<=30720 and #resources.PayloadJson<24576)
        ''')

    def test_byte_trim_protects_pending_unknown_paid_and_owner_pins(self):
        self.lua.execute('''
            seedWalletHistory(48)
            local data=resources:GetData()
            data.appliedOps['run-energy']=true
            data.appliedOps['refund:pinned']={amount=50,marketAckPending=true}
            data.appliedOps['trusted-entitlement:paid']=true
            data.financialOps['unknown']={status='FUTURE_STATE'}
            data.financialOps['unacked']={status='COMMITTED',marketAckPending=true}
            data.financialOps['alliance-shop:legacy']={status='GRANTED'}
            _PlayerResourceSupportLogic:SupportNormalizeAppliedLedger(data,{['run-energy']=true})
            _PlayerResourceSupportLogic:SupportNormalizeFinancialLedger(data)
            local r=_PlayerResourceSupportLogic:SupportEnforceByteWatermark(data,24576,{['run-energy']=true})
            assert(r.changed and #r.payloadJson<24576)
            assert(data.appliedOps['run-energy'] and data.appliedOps['refund:pinned'].marketAckPending)
            assert(data.appliedOps['trusted-entitlement:paid'] and data.financialOps.unknown)
            assert(data.financialOps.unacked and data.financialOps['alliance-shop:legacy'])
            local cold=_HttpService:JSONDecode(r.payloadJson)
            assert(cold.futureField.kept=='legacy' and cold.gold==data.gold)
        ''')

    def test_new_bid_with_no_resolution_headroom_is_refused_before_debit_save(self):
        self.lua.execute('''
            setGlobalState(market:CreateState());seedRelease('listing:active','seller','LISTED')
            local data=resources:GetData();data.futureField=string.rep('x',24600)
            resources:RestorePayload(_HttpService:JSONEncode(data))
            local before=resources.PayloadJson;local saves=manager.saves
            local r=app:PlaceBid(owner,'listing:active',500,'no-headroom')
            assert(not r.ok and r.code=='MARKET_STORAGE_CAPACITY')
            assert(resources.PayloadJson==before and manager.saves==saves)
            assert(readState().listings['listing:active'].currentBid==0)
        ''')

    def test_refund_forecast_and_commit_share_retention_for_large_legacy_wallet(self):
        self.lua.execute('''
            seedWalletHistory(48)
            local data=resources:GetData()
            local encoded=_HttpService:JSONEncode(data)
            data.padding=string.rep('x',math.max(0,30650-#encoded-13))
            resources:RestorePayload(_HttpService:JSONEncode(data))
            assert(#resources.PayloadJson<30720 and #resources.PayloadJson>30400)
            local before=resources:GetData().gold
            local result=app:ClaimMarketAcquisition(owner,refundId)
            assert(result.ok,result.code)
            assert(resources:GetData().gold==before+3000 and resources:GetData().padding==data.padding)
            reloadWallet(owner)
            assert(resources:GetData().gold==before+3000)
            assert(app:ClaimMarketAcquisition(owner,refundId).ok and resources:GetData().gold==before+3000)
        ''')

    def test_release_is_published_by_other_user_without_seller_reconnect(self):
        self.lua.execute('''
            local execute=app.ExecuteMarketCommand
            app.ExecuteMarketCommand=function(self,action,args)
                if action=='ACTIVATE_RELEASE' then return {ok=false,code='MARKET_STORAGE_UPDATE_1000005'} end
                return execute(self,action,args)
            end
            local r=app:ReleaseCharacter(owner,'C1',1,'release-publication')
            assert(not r.ok and r.code=='MARKET_RELEASE_ACTIVATION_PENDING')
            local id=pending:GetMarketReleaseOutbox()[1].listingId
            local gold=resources:GetData().gold
            assert(characters:FindCharacter('C1')==nil and userArchive['owner-profile'].PendingJobs)
            app.ExecuteMarketCommand=execute
            DateTime.UtcNow.Elapsed=1000+8*86400000
            local q=app:ExecuteMarketCommand('REFRESH',{profileCode='other-user'})
            assert(q.ok and #q.market.listings==1)
            local listing=readState().listings[id]
            assert(listing.state=='LISTED' and listing.acceptUntilUtcMs==DateTime.UtcNow.Elapsed+604800000)
            assert(q.market.listings[1].listingId==id and #pending:GetMarketReleaseOutbox()==1)
            local deadline=listing.acceptUntilUtcMs
            assert(app:ReconcileReleaseOutbox(owner).ok and #pending:GetMarketReleaseOutbox()==0)
            assert(readState().listings[id].acceptUntilUtcMs==deadline and resources:GetData().gold==gold)
        ''')

    def test_uncommitted_or_unknown_outbox_cannot_publish_or_delete_foreign_member(self):
        self.lua.execute('''
            seedRelease('listing:foreign','seller','RELEASE_PENDING')
            enqueue('listing:foreign','uncommitted-memory')
            for _,raw in ipairs({'', '{invalid', '{"schemaVersion":99}',
                '{"schemaVersion":1,"marketReleaseOutbox":{"schemaVersion":99}}',
                '{"schemaVersion":1,"marketReleaseOutbox":{"listing:foreign":{"listingId":"wrong","state":"ACTIVATE_PENDING"}}}'}) do
                userArchive.seller={PendingJobs=raw}
                app._T.releaseRecoveryChecked={}
                local q=app:ExecuteMarketCommand('REFRESH',{profileCode='stranger'})
                assert(q.ok and #q.market.listings==0)
                assert(readState().listings['listing:foreign'].state=='RELEASE_PENDING')
                assert(userArchive.seller.PendingJobs==raw)
            end
        ''')

    def test_packed_release_evidence_uses_existing_codec_without_rewriting_account(self):
        self.lua.execute('''
            seedRelease('listing:packed','seller','RELEASE_PENDING')
            local raw=_HttpService:JSONEncode({schemaVersion=1,dataVersion=7,
                futureField=string.rep('existing account data ',1000),
                marketReleaseOutbox={schemaVersion=1,['listing:packed']={listingId='listing:packed',state='ACTIVATE_PENDING'}}})
            local encoded=_PersistencePayloadCodecLogic:EncodePayload(raw,_PersistenceDomainRegistryLogic:GetDescriptor('PendingJobs'))
            assert(encoded.ok and encoded.storedJson:find('PENDING_JOBS_PACKED_8191_1',1,true))
            userArchive.seller={PendingJobs=encoded.storedJson}
            local r=app:ExecuteMarketCommand('REFRESH',{profileCode='buyer'})
            assert(r.ok and readState().listings['listing:packed'].state=='LISTED')
            assert(userArchive.seller.PendingJobs==encoded.storedJson)
        ''')

    def test_publication_is_idempotent_and_does_not_extend_first_bid_deadline(self):
        self.lua.execute('''
            local state=market:CreateState()
            state.listings.L=releaseListing('L','seller','RELEASE_PENDING');table.insert(state.listingOrder,'L')
            local first=market:ApplyAction(state,'ACTIVATE_RELEASE',{listingId='L'},100000)
            assert(first.ok and first.mutated and first.listing.acceptUntilUtcMs==100000+604800000)
            local version=state.version
            local again=market:ApplyAction(state,'ACTIVATE_RELEASE',{listingId='L'},200000)
            assert(again.ok and not again.mutated and state.version==version)
            assert(market:ApplyBid(state,{listingId='L',bidderProfileCode='A',bidderExpeditionName='A',amount=100,expectedDebit=100},300000).ok)
            local deadline=state.listings.L.auctionEndsAtUtcMs
            local amount=100+market:BidIncrement(100)
            assert(market:ApplyBid(state,{listingId='L',bidderProfileCode='B',bidderExpeditionName='B',amount=amount,expectedDebit=amount},400000).ok)
            market:ApplyAction(state,'ACTIVATE_RELEASE',{listingId='L'},500000)
            assert(deadline==300000+86400000 and state.listings.L.auctionEndsAtUtcMs==deadline)
        ''')

    def test_release_proof_reads_are_bounded_and_fair(self):
        self.lua.execute('''
            local s=market:CreateState()
            for i=1,11 do s.listings['L'..i]=releaseListing('L'..i,'seller-'..i,'RELEASE_PENDING');table.insert(s.listingOrder,'L'..i) end
            setGlobalState(s)
            local reads=0;local read=storage.LoadReleaseOutbox
            storage.LoadReleaseOutbox=function(self,profile)reads=reads+1;return read(self,profile)end
            assert(app:ExecuteMarketCommand('REFRESH',{profileCode='buyer'}).ok and reads==8)
            assert(app:ExecuteMarketCommand('REFRESH',{profileCode='buyer'}).ok and reads==11)
            assert(app:ExecuteMarketCommand('REFRESH',{profileCode='buyer'}).ok and reads==11)
            DateTime.UtcNow.Elapsed=31001
            assert(app:ExecuteMarketCommand('REFRESH',{profileCode='buyer'}).ok and reads==19)
        ''')

    def test_partial_staging_failures_reclaim_confirmed_keys_without_touching_head(self):
        self.lua.execute('''
            migrateLarge();local head=globalRaw;local original={}
            for key,value in pairs(globalArchive)do original[key]=value end
            globalStorage.BatchSetAndWait=function(_,values)
                local saved={}
                for key,value in pairs(values)do
                    globalArchive[key]=value;table.insert(saved,key)
                    if #saved==10 then break end
                end
                return 1000006,saved
            end
            local updates=globalUpdates
            for i=1,5 do
                local loaded=storage:LoadState(nil);loaded.state.version=loaded.state.version+1
                loaded.state.legacyExtension.text=loaded.state.legacyExtension.text..i
                assert(storage:CompareAndSwap(loaded.token,loaded.state).code=='MARKET_PART_SAVE_FAILED')
            end
            assert(globalRaw==head and globalUpdates==updates and storage:LoadState(nil).ok)
            for key,value in pairs(globalArchive)do assert(original[key]==value,'unpublished key leaked')end
            for key,value in pairs(original)do assert(globalArchive[key]==value,'committed or backup fragment removed')end
        ''')

    def test_unacknowledged_stage_outcome_does_not_guess_which_writes_completed(self):
        self.lua.execute('''
            migrateLarge();local loaded=storage:LoadState(nil);local head=globalRaw;local deletes=partDeletes
            loaded.state.version=loaded.state.version+1
            globalStorage.BatchSetAndWait=function(_,values)
                for key,value in pairs(values)do globalArchive[key]=value end
                return 1000004,{}
            end
            assert(storage:CompareAndSwap(loaded.token,loaded.state).code=='MARKET_PART_SAVE_FAILED')
            assert(globalRaw==head and partDeletes==deletes and storage:LoadState(nil).ok)
        ''')

    def test_market_reset_reconciles_pending_bid_before_scoped_transform_and_purge(self):
        self.lua.execute('''
            local key,intent=beginPersistedBid()
            local scopes={'MARKET','CURRENCY'}
            assert(_OperatorAccountResetLogic:PrepareMarketReset(owner,scopes).ok)
            local shared=readState();assert(shared.listings[intent.listingId].currentBid==500)
            local fresh={gold=0,wallet={schemaVersion=1},energy={current=0},progressionPity={schemaVersion=1}}
            local reset=_OperatorAccountResetScopeLogic:ApplyResources(resources:GetData(),fresh,scopes)
            resources:RestorePayload(_HttpService:JSONEncode(reset))
            _OperatorAccountResetScopeLogic:PurgeMarket(shared,'owner-profile',scopes,1000);setGlobalState(shared)
            assert(app:ReconcileBids(owner).ok)
            assert(readState().listings[intent.listingId].currentBid==0 and resources:GetData().gold==0)
            assert(resources:GetData().financialOps[key].status=='COMMITTED')
        ''')

    def test_reset_guard_refuses_unresolved_work_before_touching_account(self):
        self.lua.execute('''
            beginPersistedBid();local before=resources.PayloadJson
            local r=_OperatorAccountResetLogic:ApplyAccount(owner,{plan={scopes={'MARKET','CURRENCY'}}},{})
            assert(not r.ok and r.code=='MARKET_RESET_RECONCILE_PENDING' and resources.PayloadJson==before)
            globalReadCode=1000005
            local retry=_OperatorAccountResetLogic:PrepareMarketReset(owner,{'MARKET'})
            assert(not retry.ok and resources.PayloadJson==before)
            assert(_OperatorAccountResetLogic:PrepareMarketReset(owner,{'PROFILE'}).ok)
        ''')

    def test_reset_recovers_unknown_accepted_bid_then_preserves_refund_on_market_only_reset(self):
        self.lua.execute('''
            local key,intent=beginPersistedBid()
            failHeadAfterCommit=true
            assert(not app:ReconcileBids(owner).ok)
            assert(resources:GetData().financialOps[key].status=='DEBITED')
            assert(_OperatorAccountResetLogic:PrepareMarketReset(owner,{'MARKET'}).ok)
            local shared=readState()
            _OperatorAccountResetScopeLogic:PurgeMarket(shared,'owner-profile',{'MARKET'},1000);setGlobalState(shared)
            assert(app:ReconcileBids(owner).ok)
            local total=resources:GetData().gold
            for _,row in ipairs(readState().refunds['owner-profile'] or {}) do total=total+row.amount end
            assert(total==4000,'original pending refund plus pre-reset balance/escrow is conserved')
            assert(readState().listings[intent.listingId].currentBid==0)
        ''')

    def test_reset_execute_checks_recovery_before_backup_or_account_mutation(self):
        self.lua.execute('''
            beginPersistedBid()
            local reset=_OperatorAccountResetLogic
            reset.PreparationPort={requireStoredActor=function()return {ok=true}end}
            _OperatorOperationReceiptLogic={Key=function()return 'receipt' end,Read=function()return {ok=true,missing=true}end}
            _OperatorOperationStorageLogic={JobKey=function()return 'job' end}
            owner.components['script.PlayerCoreDataComponent']={GetData=function()return {resetEpoch=1}end}
            reset.Park=function(_,job,raw,state,code)return {ok=false,code=code}end
            reset.Backup=function()error('backup must follow reconciliation')end
            reset.ApplyAccount=function()error('account must not reset before reconciliation')end
            globalReadCode=1000005
            local r=reset:Execute(owner,{id='reset',state='EXECUTION_RESERVED',plan={resetEpoch=1,scopes={'MARKET'}}},'raw')
            assert(not r.ok and r.code=='MARKET_RESET_RECONCILE_PENDING')
        ''')

    def test_two_bidders_conserve_money_through_outbids_lost_replies_claims_and_close(self):
        self.lua.execute('''
            setGlobalState(market:CreateState());seedRelease('listing:competition','seller','LISTED')
            local first=resources:GetData();first.gold=100000000
            resources:RestorePayload(_HttpService:JSONEncode(first))
            local secondResource=setmetatable({PayloadJson=resources.PayloadJson,
                GetData=resources.GetData,RestorePayload=resources.RestorePayload},
                {__index=_PlayerResourceComponent})
            local secondDb={LoadComplete=true,LoadSucceeded=true,RequestReady=true,MarkDomainsDirty=function()end}
            local other={PlayerComponent={ProfileCode='bidder-B',UserId='user-B',Nickname='Buyer B'}}
            other.GetComponent=function(_,name)
                if name=='script.PlayerResourceComponent' then return secondResource end
                if name=='script.PlayerDBManagerComponent' then return secondDb end
                if name=='script.PlayerSaveCoordinatorComponent' then return {WriteInProgress=false} end
                return owner:GetComponent(name)
            end
            bindOwner(other)
            local function total()
                local s=readState()
                local held=s.listings['listing:competition'].currentBid
                for _,profile in ipairs({'owner-profile','bidder-B'}) do
                    for _,refund in ipairs(s.refunds[profile] or {}) do
                        if refund.state=='PENDING' then held=held+refund.amount end
                    end
                end
                return resources:GetData().gold+secondResource:GetData().gold+held
            end
            for i=1,40 do
                local bidder=i%2==1 and owner or other
                local db=bidder:GetComponent('script.PlayerDBManagerComponent')
                local amount=market:BuildPublicListing(readState().listings['listing:competition'],
                    bidder.PlayerComponent.ProfileCode,DateTime.UtcNow.Elapsed).minimumBid
                if i%7==0 then failHeadAfterCommit=true end
                if i%11==0 then db.failReason='MARKET_BID_RESOLVE' end
                local id=intentFor(1000+i,bidder.PlayerComponent.ProfileCode,'listing:competition',amount)
                local result=app:PlaceBid(bidder,'listing:competition',amount,id)
                if not result.ok then assert(app:ReconcileBids(bidder).ok,result.code) end
                assert(readState().listings['listing:competition'].currentBid==amount)
                assert(total()==200000000,'cash + escrow + unpaid refunds must be conserved after recovery')
                if i%5==0 then
                    local rights=readState().refunds[bidder.PlayerComponent.ProfileCode] or {}
                    if #rights>0 then
                        local claim=app:ClaimMarketAcquisition(bidder,rights[1].entitlementId)
                        assert(claim.ok,claim.code)
                        assert(app:ClaimMarketAcquisition(bidder,rights[1].entitlementId).ok)
                        assert(total()==200000000)
                    end
                end
                reloadWallet(bidder)
                assert(total()==200000000)
            end
            DateTime.UtcNow.Elapsed=readState().listings['listing:competition'].auctionEndsAtUtcMs
            assert(app:ExecuteMarketCommand('REFRESH',{profileCode='bidder-B'}).ok)
            assert(app:ExecuteMarketCommand('REFRESH',{profileCode='bidder-B'}).ok)
            local s=readState()
            assert(s.listings['listing:competition'].state=='AWARDED' and #s.acquisitions['bidder-B']==1)
            assert(total()==200000000,'winning payment plus cash/refunds is conserved at close')
        ''')

    def test_market_reset_authority_is_checked_before_bid_recovery(self):
        self.lua.execute('''
            beginPersistedBid()
            local before=resources.PayloadJson
            local reset=_OperatorAccountResetLogic
            reset.PreparationPort={requireStoredActor=function()return {ok=false,code='OPERATOR_FORBIDDEN'}end}
            _OperatorOperationReceiptLogic={Key=function()return 'receipt' end,Read=function()return {ok=true,missing=true}end}
            _OperatorOperationStorageLogic={JobKey=function()return 'job' end}
            owner.components['script.PlayerCoreDataComponent']={GetData=function()return {resetEpoch=1}end}
            local r=reset:Execute(owner,{id='reset',state='EXECUTION_RESERVED',plan={resetEpoch=1,scopes={'MARKET'}}},'raw')
            assert(not r.ok and r.code=='OPERATOR_FORBIDDEN')
            assert(resources.PayloadJson==before and readState().listings['listing:reset-test'].currentBid==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
