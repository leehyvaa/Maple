"""Actual market REFRESH/CAS + periodic/badge paths with isolated native ports.

Two server instances are represented by distinct application/worker objects and
an interleaved shared CAS port. This is not published multi-instance evidence.
"""
import csv
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue
import market_outbox_credit_regression as market_fixture

LIVE_BASE = 'a23a64a6a1805e506e95f4705924e4008c46e1fd'
APP_PATH = 'RootDesk/MyDesk/Market/Application/TransferMarketApplicationLogic.mlua'
BADGE_PATH = 'RootDesk/MyDesk/Shared/Presentation/NotificationBadgeProjectionLogic.mlua'


class MarketPeriodicRegression(unittest.TestCase):
    def setUp(self):
        base = market_fixture.MarketOutboxCreditRegression()
        base.setUp()
        self.h, self.lua = base.h, base.lua
        self.h.load_class('TransferMarketPeriodicLogic')
        self.h.load_class('ServerApplicationCompositionLogic', {'InstallMarketSnapshotPorts'})
        self.h.load_class('NotificationBadgeProjectionLogic')
        self.h.load_class('NotificationBadgeLogic', {'ApplyMarketCount'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/MarketRuleData.csv').open(encoding='utf-8-sig', newline='') as stream:
            rules = {row['ruleKey']: int(row['value']) for row in csv.DictReader(stream) if row['enabled'] == 'true'}
        self.lua.globals().periodicCatalogRules = self.lua.table_from(rules)
        self.lua.execute('''
            for key,value in pairs(periodicCatalogRules)do if marketRules[key]==nil then marketRules[key]=value end end
            _SystemTextCatalogLogic={Get=function(_,key)return key end,Format=function(_,key,values)return key end}
            periodic=_TransferMarketPeriodicLogic; projection=_NotificationBadgeProjectionLogic
            enabled=true; slow=false; waits=0; alerts={}; pushes={}; timers={}; clears=0
            _ResiliencePolicyLogic={IsEnabled=function(_,id)
                if id=='RESILIENCE_MARKET_SLOW_POLL_ENABLED'then return slow end
                assert(id=='RESILIENCE_MARKET_PERIODIC_ENABLED');return enabled end}
            _ResilienceReportLogic={ObserveMarketSettlement=function(_,outcome,code,detail)
                table.insert(alerts,{outcome=outcome,code=code,detail=detail})end}
            _SharedStoragePolicyCatalogLogic.WaitBeforeCasRetry=function()waits=waits+1 end
            _UtilLogic.RandomDouble=function()return 0.25 end
            _TimerService={SetTimerRepeat=function(_,fn,period,delay)
                table.insert(timers,{fn=fn,period=period,delay=delay,alive=true});return #timers end,
                ClearTimer=function(_,id)timers[id].alive=false;clears=clears+1 end}
            function badgeOwner(profile)
                local db={RequestReady=true,_T={}}
                local resource={data={appliedOps={}},GetData=function(self)return self.data end}
                local character={receipts={},assets={},
                    FindMarketAcquisitionReceipt=function(self,id)return self.receipts[id]end,
                    FindMarketCharacterByAssetId=function(self,id)return self.assets[id]end}
                return {PlayerComponent={ProfileCode=profile,UserId=profile},db=db,resource=resource,character=character,
                    GetComponent=function(self,name)
                        if name=='script.PlayerDBManagerComponent' then return self.db end
                        if name=='script.PlayerResourceComponent' then return self.resource end
                        if name=='script.CharacterDataComponent' then return self.character end
                    end}
            end
            winner,loser=badgeOwner('winner'),badgeOwner('loser')
            _UserService.UserEntities.Values={winner,loser}
            projection.PublishUpdate=function(_,source,json,revision,user)
                assert(source=='MARKET');table.insert(pushes,{user=user,count=tonumber(json),revision=revision})end
            _ServerApplicationCompositionLogic:InstallMarketSnapshotPorts()
            periodic:OnBeginPlay()
            function seedAuction()
                seedRelease('listing:periodic','seller','BIDDING')
                local state=globalState();local listing=state.listings['listing:periodic']
                listing.currentBid=100;listing.currentBidderProfileCode='loser'
                listing.currentBidderExpeditionName='Loser';listing.auctionEndsAtUtcMs=2000
                local bid=market:ApplyBid(state,{listingId='listing:periodic',bidderProfileCode='winner',
                    bidderExpeditionName='Winner',amount=200,expectedDebit=200},1000)
                assert(bid.ok,bid.code);state.version=state.version+1;setGlobalState(state)
            end
        ''')

    def test_one_randomized_worker_disabled_empty_and_teardown_have_no_market_io(self):
        self.lua.execute('''
            assert(#timers==1 and timers[1].period==90 and timers[1].delay==22.5)
            periodic:OnBeginPlay();assert(#timers==2 and clears==1 and not timers[1].alive)
            _UserService.UserEntities.Values={}
            assert(periodic:Tick().code=='MARKET_PERIODIC_NO_USERS')
            _UserService.UserEntities.Values={winner};enabled=false
            assert(periodic:Tick().code=='MARKET_PERIODIC_DISABLED')
            assert(globalReads==0 and globalUpdates==0 and #alerts==0)
            periodic:OnEndPlay();assert(periodic.TimerId==0 and not timers[2].alive)
        ''')

    def test_live_cadence_switch_keeps_one_worker_and_never_exceeds_the_read_interval(self):
        self.lua.execute('''
            setGlobalState(market:CreateState())
            local worker=timers[periodic.TimerId]
            assert(periodic:GetIntervalSeconds()==90)
            _UtilLogic.ElapsedSeconds=22.5;worker.fn()
            assert(globalReads==1 and globalUpdates==0)
            slow=true;assert(periodic:GetIntervalSeconds()==180)
            _UtilLogic.ElapsedSeconds=112.5;worker.fn()
            assert(globalReads==1 and #timers==1,'slow switch must not create another worker or early read')
            _UtilLogic.ElapsedSeconds=202.5;worker.fn()
            assert(globalReads==2 and globalUpdates==0)
            slow=false;assert(periodic:GetIntervalSeconds()==90)
            _UtilLogic.ElapsedSeconds=292.49;worker.fn();assert(globalReads==2)
            _UtilLogic.ElapsedSeconds=292.5;worker.fn();assert(globalReads==3)
            worker.fn();assert(globalReads==3 and #timers==1)
            periodic:OnEndPlay();worker.fn()
            assert(globalReads==3 and globalUpdates==0,'departed worker must never refresh market')
        ''')

    def test_replaced_or_cancel_failed_native_worker_cannot_submit_another_refresh(self):
        self.lua.execute('''
            setGlobalState(market:CreateState())
            local prior=timers[periodic.TimerId]
            _TimerService.ClearTimer=function()error('synthetic clear failure')end
            periodic:OnBeginPlay()
            local current=timers[periodic.TimerId]
            _UtilLogic.ElapsedSeconds=90;prior.fn();assert(globalReads==0)
            current.fn();assert(globalReads==1)
            periodic:OnEndPlay();current.fn();prior.fn()
            assert(globalReads==1 and globalUpdates==0)
        ''')

    def test_unopened_market_settles_and_pushes_winner_and_refund_without_extra_read(self):
        self.lua.execute('''
            seedAuction();DateTime.UtcNow.Elapsed=2000
            local first=periodic:Tick();assert(first.ok and first.mutated)
            local state=globalState()
            assert(state.listings['listing:periodic'].state=='AWARDED')
            assert(#state.acquisitions.winner==1 and #state.refunds.loser==1)
            assert(globalReads==1 and globalUpdates==1 and waits==0)
            assert(#pushes==2 and winner.db._T.notificationMarketCount==1 and loser.db._T.notificationMarketCount==1)
            local beforeReads,beforeWrites=globalReads,globalUpdates
            _ObjectiveProgressLogic={BuildSnapshot=function()return {}end}
            for i=1,100 do
                local counts=_HttpService:JSONDecode(projection:BuildCountsJson(winner))
                assert(counts.MARKET_ACTIVITY==1)
                projection:PushMarketSnapshot()
            end
            assert(globalReads==beforeReads and globalUpdates==beforeWrites and #pushes==2)
            local again=periodic:Tick();assert(again.ok and not again.mutated)
            assert(globalReads==2 and globalUpdates==1 and #pushes==2)
            assert(alerts[#alerts].outcome=='NO_CHANGE')
        ''')

    def test_two_interleaved_servers_cas_conflict_skips_and_entitlements_remain_once(self):
        self.lua.execute('''
            seedAuction();DateTime.UtcNow.Elapsed=2000
            local firstApp=app
            local secondApp=setmetatable({_T={},ReleaseRecoveryReadLimit=8,ReleaseRecoveryRetryMs=30000},{__index=app})
            local secondWorker=setmetatable({_T={},Running=false,TimerId=0},{__index=periodic})
            local read=storage.LoadState;local interleave=true
            storage.LoadState=function(self,initial)
                local first=read(self,initial)
                if interleave then
                    interleave=false;_TransferMarketApplicationLogic=secondApp
                    assert(secondWorker:Tick().ok)
                    _TransferMarketApplicationLogic=firstApp
                end
                return first
            end
            local result=periodic:Tick()
            assert(not result.ok and result.conflict and result.periodicSkipped and waits==0)
            assert(globalUpdates==2 and globalReads==2)
            assert(#globalState().acquisitions.winner==1 and #globalState().refunds.loser==1)
            assert(periodic:Tick().ok and globalUpdates==2)
            assert(#globalState().acquisitions.winner==1 and #globalState().refunds.loser==1)
        ''')

    def test_transient_failure_recovers_next_cycle_and_script_error_releases_worker(self):
        self.lua.execute('''
            seedAuction();DateTime.UtcNow.Elapsed=2000;globalReadCode=1000004
            assert(not periodic:Tick().ok and not periodic.Running)
            assert(globalUpdates==0 and alerts[1].outcome=='TRANSIENT_FAILURE' and alerts[1].code=='1000004')
            globalReadCode=0;assert(periodic:Tick().ok)
            assert(#globalState().acquisitions.winner==1 and alerts[#alerts].outcome=='SUCCESS')
            local execute=app.ExecuteMarketCommand
            app.ExecuteMarketCommand=function()error('synthetic')end
            assert(periodic:Tick().code=='MARKET_PERIODIC_EXCEPTION' and not periodic.Running)
            app.ExecuteMarketCommand=execute
            assert(periodic:Tick().ok)
        ''')

    def test_cached_badges_track_local_receipts_and_ignore_stale_snapshot_without_db(self):
        self.lua.execute('''
            seedAuction();DateTime.UtcNow.Elapsed=2000;assert(periodic:Tick().ok)
            local state=globalState();local before=globalReads
            winner.character.receipts[state.acquisitions.winner[1].entitlementId]=true
            loser.resource.data.appliedOps[state.refunds.loser[1].entitlementId]=true
            projection:PushMarketSnapshot()
            assert(winner.db._T.notificationMarketCount==0 and loser.db._T.notificationMarketCount==0 and #pushes==4)
            local stale=market:CreateState();stale.version=1
            app:AcceptMarketSnapshot(stale)
            assert(app._T.marketSnapshot.version==state.version and globalReads==before)
            local badge=_NotificationBadgeLogic;badge.Ready=true;badge.MarketRevision=-1
            badge.SetSourceCount=function(_,source,key,count)assert(key=='MARKET_ACTIVITY');lastBadge=count end
            badge:ApplyMarketCount(5,1);badge:ApplyMarketCount(4,0);assert(lastBadge==1)
        ''')

    def test_fresh_queries_stay_authoritative_and_successful_cas_updates_cache_immediately(self):
        self.lua.execute('''
            seedAuction();DateTime.UtcNow.Elapsed=1500
            local first=app:ExecuteMarketCommand('REFRESH',{profileCode='winner'})
            assert(first.ok);local reads=globalReads
            local state=globalState();state.version=state.version+1
            state.mails.winner={{mailId='external',createdAtUtcMs=1000,dueDateUtcMs=10000,isRead=false}}
            setGlobalState(state)
            local read=app:ExecuteMarketCommand('REFRESH',{profileCode='winner'})
            assert(read.ok and globalReads==reads+1 and #read.mailbox.mails==1)
            reads=globalReads
            local changed=app:ExecuteMarketCommand('READ_MAIL',{profileCode='winner',mailId='external'})
            assert(changed.ok and globalReads==reads+1)
            assert(app._T.marketSnapshot.mails.winner[1].isRead==true)
        ''')

    def test_failure_normalization_preserves_raw_code_and_only_native_transients_wait(self):
        self.lua.execute('''
            for _,code in ipairs({1000001,1000004,1000006})do
                local r=periodic:ClassifyFailure({code='MARKET_PART_LOAD_FAILED',nativeCode=code})
                assert(r.outcome=='TRANSIENT_FAILURE' and r.code==tostring(code) and r.detail=='MARKET_PART_LOAD_FAILED')
            end
            for _,code in ipairs({'MARKET_STORAGE_LOAD_1000005','MARKET_STORAGE_INVALID',
                'MARKET_PART_MISSING','MARKET_STORAGE_CAPACITY','MARKET_CATALOG_INVALID'})do
                assert(periodic:ClassifyFailure({code=code}).outcome=='IMMEDIATE_FAILURE')
            end
        ''')

    def test_lost_cas_ack_keeps_snapshot_until_fresh_confirmation_and_never_reawards(self):
        self.lua.execute('''
            seedAuction();DateTime.UtcNow.Elapsed=2000
            local update=globalStorage.UpdateAndWait;local lose=true
            globalStorage.UpdateAndWait=function(...)
                local code,raw=update(...)
                if code==0 and lose then lose=false;return 1000004,'' end
                return code,raw
            end
            local first=periodic:Tick()
            assert(not first.ok and first.uncertain and app._T.marketSnapshot==nil and #pushes==0)
            assert(#globalState().acquisitions.winner==1)
            assert(periodic:Tick().ok and globalUpdates==1)
            assert(#globalState().acquisitions.winner==1 and #globalState().refunds.loser==1 and #pushes==2)
        ''')

    def test_daily_listings_and_legacy_release_closure_share_one_ownerless_refresh(self):
        # 2026-10-21: released members are no longer listed; the periodic REFRESH closes a legacy
        # reservation in the same single write that creates the daily system listings.
        source = (ROOT / 'RootDesk/MyDesk/Market/TransferMarketLogic.mlua').read_text(encoding='utf-8-sig')
        body = next(body for name, _, body in method_bodies(source) if name == 'EnsureDailyListings')
        self.lua.globals().authoredDaily = self.lua.eval('function(self,stateIn,nowUtcMs)\n' +
            lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            market.EnsureDailyListings=authoredDaily
            market.BuildDailyCharacter=function(_,day,slot)return {characterId='daily:'..day..':'..slot,displayName='Daily'}end
            market.AuctionStartPrice=function()return 100 end
            marketRules.DAILY_LISTING_COUNT=2;marketRules.DAY_MS=1000
            _UtcSchedulePolicyLogic.GetGameDayIndex=function(_,now)return math.floor(now/1000)end
            _UtcSchedulePolicyLogic.GetCycleStartInInputEpoch=function(_,cycle,now)return math.floor(now/1000)*1000 end
            seedRelease('listing:release','seller','RELEASE_PENDING')
            local result=periodic:Tick();assert(result.ok,result.code)
            local state=globalState()
            local legacy=state.listings['listing:release']
            assert((legacy==nil or (legacy.state=='DELETED' and legacy.character==nil)) and state.dailyDayId==1)
            assert(state.listings['daily:1:1']~=nil and state.listings['daily:1:2']~=nil)
            assert(globalReads==1 and globalUpdates==1)
            -- The closed row is archived by the normal retirement pass on the next write at most once.
            assert(periodic:Tick().ok and globalUpdates<=2)
            local writes=globalUpdates
            assert(periodic:Tick().ok and globalUpdates==writes)
            for key,rows in pairs(globalState().acquisitions or {}) do
                assert(key=='schemaVersion' or #rows==0,'closing a legacy reservation grants no member')
            end
        ''')

    def test_old_refresh_writer_mixed_with_periodic_produces_same_single_right(self):
        old = subprocess.check_output(['git', 'show',
            'a23a64a6:RootDesk/MyDesk/Market/Application/TransferMarketApplicationLogic.mlua'], cwd=ROOT).decode('utf-8-sig')
        methods = {name: body for name, _, body in method_bodies(old)}
        self.lua.globals().oldRefresh = self.lua.eval('function(self,action,args)\n' +
            lower_continue(lower_compound_assignments(methods['ExecuteMarketCommand'])) + '\nend')
        # During a mixed deploy the old server keeps its own release lookup (removed here on 2026-10-21).
        self.lua.globals().oldFindCommitted = self.lua.eval('function(self,state)\n' +
            lower_continue(lower_compound_assignments(methods['FindCommittedReleases'])) + '\nend')
        self.lua.execute('''
            oldApp=setmetatable({_T={},ReleaseRecoveryRetryMs=30000,ReleaseRecoveryReadLimit=8,
                FindCommittedReleases=oldFindCommitted},{__index=app})
            seedAuction();DateTime.UtcNow.Elapsed=2000
            assert(oldRefresh(oldApp,'REFRESH',{profileCode='winner'}).ok)
            assert(periodic:Tick().ok)
            assert(oldRefresh(oldApp,'REFRESH',{profileCode='loser'}).ok)
            assert(#globalState().acquisitions.winner==1 and #globalState().refunds.loser==1)
            assert(globalUpdates==1)
        ''')

    def install_credit_comparison(self):
        """Use released badge/application bodies, with the same current V1 RAM port.

        The shared market domain is byte-identical to a23. Account components,
        timers, clock and daily NPC generation remain the fixture's explicit ports.
        This is a path/cost comparison, not an old full server or SDK billing run.
        """
        self.h.load_class('PlayerResourceMarketDomainLogic')
        old_app = subprocess.check_output(
            ['git', 'show', f'{LIVE_BASE}:{APP_PATH}'], cwd=ROOT).decode('utf-8-sig')
        old_badge = subprocess.check_output(
            ['git', 'show', f'{LIVE_BASE}:{BADGE_PATH}'], cwd=ROOT).decode('utf-8-sig')
        old_methods = {n: (p, b) for n, p, b in method_bodies(old_app)}
        # Execute the released application bodies too: the candidate now adds
        # confirmed market continuations, so sharing its helper bodies would no
        # longer be a valid released workload. Native storage remains the same port.
        for name in ('ReconcileBids', 'ReconcileReleaseOutbox', 'QueryMailbox',
                     'SyncEntitlements', 'SyncEntitlementsClaiming',
                     'SyncEntitlementBatch', 'ProjectAfterEntitlements',
                     'WithAcquisitionMails', 'MailboxResult', 'Result'):
            self.assertIn(name, old_methods)
        # 2026-10-21 removed only user-release domain paths; this workload seeds no user listing, so the
        # settlement/projection bodies it runs must still match the released domain exactly.
        domain_path = 'RootDesk/MyDesk/Market/TransferMarketLogic.mlua'
        old_domain = {n: b for n, _, b in method_bodies(subprocess.check_output(
            ['git', 'show', f'{LIVE_BASE}:{domain_path}'], cwd=ROOT).decode('utf-8-sig').replace('\r\n', '\n'))}
        new_domain = {n: b for n, _, b in method_bodies((ROOT / domain_path).read_text(encoding='utf-8-sig'))}
        for name in ('ProcessDueListings', 'FinalizeListing', 'AddAcquisition', 'AddRefund', 'AddTransferMail',
                     'BuildEntitlements', 'BuildMailboxView', 'BuildMarketPage', 'BuildPublicListing',
                     'NormalizeState', 'CreateState'):
            self.assertEqual(old_domain.get(name), new_domain.get(name), name)
        # The released properties were removed with user listings on 2026-10-21; the old bodies still read them.
        self.lua.execute('releasedApp=setmetatable({_T={},ReleaseRecoveryReadLimit=8,ReleaseRecoveryRetryMs=30000},'
                         '{__index=app}); releasedBadge={}')
        for name, (parameters, body) in old_methods.items():
            arguments = ','.join(part.strip().split()[-1] for part in parameters.split(',') if part.strip())
            self.lua.globals().releasedApp[name] = self.lua.eval(
                'function(self' + (',' + arguments if arguments else '') + ')\n' +
                lower_continue(lower_compound_assignments(body)) + '\nend')
        for name, parameters, body in method_bodies(old_badge):
            if name in ('BuildCountsJson', 'ReadCachedMailState'):
                arguments = ','.join(part.strip().split()[-1] for part in parameters.split(','))
                self.lua.globals().releasedBadge[name] = self.lua.eval(
                    f'function(self,{arguments})\n' +
                    lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            currentApp=app
            _ObjectiveProgressLogic={BuildSnapshot=function()return {}end}
            for key,value in pairs(periodicCatalogRules)do marketRules[key]=value end
            creditGuid=0
            _UtilLogic.NewGuid=function()
                creditGuid=creditGuid+1;return string.format('credit-fixture-%08d',creditGuid)
            end
            function creditOwner()
                local subject=badgeOwner('winner')
                subject.db.LoadComplete=true;subject.db.LoadSucceeded=true
                subject.pending=pending;subject.coordinator=coordinator
                subject.coordinator._T={}
                subject.inventory={PayloadJson='{"items":{}}',RestorePayload=function(self,raw)self.PayloadJson=raw end}
                subject.resource.PayloadJson='{"appliedOps":{}}'
                subject.resource.RestorePayload=function(self,raw)self.PayloadJson=raw end
                subject.character.PayloadJson='{"marketAcquisitionReceipts":{}}'
                subject.character.RestorePayload=function(self,raw)self.PayloadJson=raw end
                subject.character.GetData=function()return {marketAcquisitionReceipts={}}end
                local original=subject.GetComponent
                subject.GetComponent=function(self,name)
                    if name=='script.PendingJobComponent' then return self.pending end
                    if name=='script.PlayerSaveCoordinatorComponent' then return self.coordinator end
                    if name=='script.PlayerInventoryComponent' then return self.inventory end
                    return original(self,name)
                end
                return subject
            end
            nativeCreditTrace={}
            local read,update=globalStorage.GetAndWait,globalStorage.UpdateAndWait
            globalStorage.GetAndWait=function(self,key)
                local code,raw=read(self,key)
                assert(key==storage.StateKey and code==0 and type(raw)=='string')
                table.insert(nativeCreditTrace,{group='Get',bytes=#raw,credit=math.max(1,math.ceil(#raw/4000))})
                return code,raw
            end
            globalStorage.UpdateAndWait=function(self,key,expected,replacement)
                assert(key==storage.StateKey and type(replacement)=='string')
                local code,raw=update(self,key,expected,replacement)
                assert(code==0,'the normal workload has no conflict or failure')
                table.insert(nativeCreditTrace,{group='Set',bytes=#replacement,
                    credit=math.max(1,math.ceil(#replacement/4000))})
                return code,raw
            end
            -- Count before throwing: product pcall must not hide an unobserved path.
            unexpectedNativeCalls=0
            local rejectUnexpected=function()
                unexpectedNativeCalls=unexpectedNativeCalls+1;error('unexpected native storage path')
            end
            globalStorage.BatchSetAndWait=rejectUnexpected
            _DataStorageService.GetUserDataStorage=rejectUnexpected
            setmetatable(globalStorage,{__index=function()return rejectUnexpected end})
            setmetatable(_DataStorageService,{__index=function()return rejectUnexpected end})
            local globalHandle=_DataStorageService.GetGlobalDataStorage
            _DataStorageService.GetGlobalDataStorage=function(self,name)
                if name~=storage.StorageName then return rejectUnexpected()end
                return globalHandle(self,name)
            end
            function runCreditWindow(variant,users,badgePeriod,padded,due)
                _TransferMarketApplicationLogic=variant=='a23' and releasedApp or currentApp
                releasedApp._T={};currentApp._T={}
                _ServerApplicationCompositionLogic:InstallMarketSnapshotPorts()
                local subject=creditOwner()
                _UserService.UserEntities.Values=users==0 and {} or {subject}
                globalReads,globalUpdates,archiveWrites,localSaveCalls=0,0,0,0
                unexpectedNativeCalls=0
                nativeCreditTrace={};pushes={};alerts={}
                globalRaw=_HttpService:JSONEncode(market:CreateState())
                DateTime.UtcNow.Elapsed=1000;_UtilLogic.ElapsedSeconds=0;periodic.LastAttemptAt=-1;creditGuid=0
                if due then
                    seedAuction()
                    local state=globalState()
                    state.listings['listing:periodic'].auctionEndsAtUtcMs=301000
                    setGlobalState(state)
                end
                if padded then
                    local state=globalState()
                    state.mails.offline={{mailId='synthetic-payload-tier',title='Fixture',
                        message=string.rep('가',padded==3 and 2800 or 1400),sender='Fixture',createdAtUtcMs=1000,
                        dueDateUtcMs=3600001,isRead=false}}
                    setGlobalState(state)
                end
                local initialRaw=globalRaw
                local schedule=timers[periodic.TimerId]
                assert(schedule.period==90 and schedule.delay==22.5 and schedule.alive)
                local nextTick=schedule.delay
                local nextBadge=(users>0 and badgePeriod>0) and 0 or math.huge
                local workerCalls,badgeCalls,lastBadge=0,0,-1
                -- Virtual 20-minute half-open window; no sleeps/native timer claim.
                while true do
                    local workerAt=variant=='a23' and math.huge or nextTick
                    local at=math.min(workerAt,nextBadge)
                    if at>=1200 then break end
                    DateTime.UtcNow.Elapsed=math.floor(1000+at*1000)
                    _UtilLogic.ElapsedSeconds=at
                    if workerAt<=nextBadge then
                        schedule.fn();workerCalls=workerCalls+1
                        nextTick=nextTick+schedule.period
                    else
                        local badge=variant=='a23' and releasedBadge or projection
                        local counts=_HttpService:JSONDecode(badge:BuildCountsJson(subject))
                        lastBadge=counts.MARKET_ACTIVITY;badgeCalls=badgeCalls+1
                        nextBadge=nextBadge+badgePeriod
                    end
                end
                local result={variant=variant,users=users,badgePeriod=badgePeriod,
                    padded=padded,due=due,durationSeconds=1200,workerCalls=workerCalls,
                    badgeCalls=badgeCalls,lastBadge=lastBadge,initialBytes=#initialRaw,finalBytes=#globalRaw,
                    Get={calls=0,bytes=0,credits=0},Set={calls=0,bytes=0,credits=0}}
                for _,entry in ipairs(nativeCreditTrace)do
                    local group=result[entry.group]
                    group.calls=group.calls+1;group.bytes=group.bytes+entry.bytes
                    group.credits=group.credits+entry.credit
                end
                assert(globalReads==result.Get.calls and globalUpdates==result.Set.calls)
                assert(archiveWrites==0 and localSaveCalls==0 and waits==0)
                assert(unexpectedNativeCalls==0,'unobserved native storage attempts')
                local dueWorkerCalls=math.ceil(workerCalls/(periodic:GetIntervalSeconds()/schedule.period))
                assert(#alerts==((variant=='candidate' and users>0) and dueWorkerCalls or 0))
                for _,alert in ipairs(alerts)do
                    assert(alert.code=='OK' and (alert.outcome=='SUCCESS' or alert.outcome=='NO_CHANGE'))
                end
                if variant=='candidate' and users>0 then assert(currentApp._T.marketSnapshot~=nil)end
                local state=globalState()
                assert(state.storageCodec==nil,'V1 only; no V2/page billing claim')
                if due then
                    local listing=state.listings['listing:periodic']
                    result.listingState=listing.state
                    local rights=state.acquisitions.winner or {}
                    result.acquisitions=#rights;result.refunds=#state.refunds.loser
                    result.refundAmount=state.refunds.loser[1].amount
                    result.winningBid=listing.currentBid
                    if #rights>0 then
                        assert(rights[1].listingId=='listing:periodic' and rights[1].state=='PENDING')
                    end
                else
                    assert(globalRaw==initialRaw,'stable input must stay byte-identical')
                end
                _TransferMarketApplicationLogic=currentApp
                return _HttpService:JSONEncode(result)
            end
        ''')

    def compare_credit_window(self, users, badge_period, padded=False, due=False):
        rows = [json.loads(self.lua.globals().runCreditWindow(
            variant, users, badge_period, padded, due)) for variant in ('a23', 'candidate')]
        old, current = rows
        self.assertEqual(old['initialBytes'], current['initialBytes'])
        self.assertEqual(old['badgeCalls'], current['badgeCalls'])
        self.assertEqual(old['badgeCalls'], 40 if users and badge_period else 0)
        self.assertEqual(old['workerCalls'], 0)
        self.assertEqual(current['workerCalls'], 14)
        # Fully loaded old QueryMailbox performs RECONCILE_RELEASES plus REFRESH.
        self.assertEqual(old['Get']['calls'], old['badgeCalls'] * 2)
        self.assertEqual(current['Get']['calls'], 14 if users else 0)
        self.assertEqual(old['Set']['calls'], int(bool(due and users and badge_period)))
        self.assertEqual(current['Set']['calls'], int(bool(due and users)))
        for row in rows:
            tier = 2 if padded else 1
            self.assertGreater(row['initialBytes'], 4000 if padded else 0)
            self.assertLessEqual(row['finalBytes'], 8000 if padded else 4000)
            for group in ('Get', 'Set'):
                self.assertEqual(row[group]['credits'], row[group]['calls'] * tier)
                if row[group]['calls']:
                    self.assertGreater(row[group]['bytes'], 0)
            if due:
                self.assertEqual(row['refunds'], 1)
                self.assertEqual(row['refundAmount'], 100)
                self.assertEqual(row['winningBid'], 200)
                settled = row['Set']['calls'] == 1
                self.assertEqual(row['listingState'], 'AWARDED' if settled else 'BIDDING')
                self.assertEqual(row['acquisitions'], int(settled))
        if users and badge_period:
            self.assertEqual(old['lastBadge'], current['lastBadge'])
            self.assertEqual(old['lastBadge'], int(due))
        report = os.environ.get('DE_MARKET_CREDIT_REPORT')
        if report:
            with Path(report).open('a', encoding='utf-8') as stream:
                for row in rows:
                    stream.write(json.dumps({'liveBase': LIVE_BASE, **row}, ensure_ascii=False) + '\n')
        return rows

    def test_credit_quiet_twenty_minutes_adds_periodic_reads(self):
        self.install_credit_comparison()
        for padded in (False, True):
            with self.subTest(padded=padded):
                old, current = self.compare_credit_window(1, 0, padded)
                self.assertEqual(old['Get']['credits'], 0)
                self.assertGreater(current['Get']['credits'], 0, 'normal delta is not zero')

    def test_live_size_one_user_instance_budget_separates_fixed_reads_from_badge_savings(self):
        self.install_credit_comparison()
        for slow in (False, True):
            self.lua.globals().slow = slow
            for badge_period in (0, 30):
                with self.subTest(slow=slow, badge_period=badge_period):
                    old, current = [json.loads(self.lua.globals().runCreditWindow(
                        variant, 1, badge_period, 3, False)) for variant in ('a23', 'candidate')]
                    for row in (old, current):
                        self.assertGreater(row['initialBytes'], 8000)
                        self.assertLessEqual(row['initialBytes'], 12000)
                        self.assertEqual(row['Get']['credits'], row['Get']['calls'] * 3)
                        self.assertEqual(row['Set']['calls'], 0)
                    expected_calls = 7 if slow else 14
                    self.assertEqual(current['Get']['calls'], expected_calls)
                    self.assertEqual(current['Get']['credits'], 21 if slow else 42)
                    self.assertEqual(old['Get']['credits'], 240 if badge_period else 0)
                    if badge_period:
                        self.assertLess(current['Get']['credits'], old['Get']['credits'])
                    else:
                        self.assertGreater(current['Get']['credits'], old['Get']['credits'],
                                           'idle lower-cost guarantee would be false')
                    # Steady-state budget, distinct from the first randomized 20-minute window.
                    self.assertEqual(60 * 3 / (180 if slow else 90), 1 if slow else 2)
        self.lua.globals().slow = False

    def test_credit_active_twenty_minutes_compares_same_badge_workload(self):
        self.install_credit_comparison()
        for padded in (False, True):
            with self.subTest(padded=padded):
                self.compare_credit_window(1, 30, padded)

    def test_credit_zero_users_twenty_minutes_skips_all_storage(self):
        self.install_credit_comparison()
        for padded in (False, True):
            with self.subTest(padded=padded):
                old, current = self.compare_credit_window(0, 0, padded)
                self.assertEqual(old['Get'], current['Get'])
                self.assertEqual(old['Set'], current['Set'])
        # A reporting pcall swallowing the port's error must still fail accounting.
        self.lua.execute('''
            _ResilienceReportLogic.ObserveMarketSettlement=function()
                globalStorage:BatchSetAndWait({synthetic='unobserved'})
            end
        ''')
        with self.assertRaisesRegex(Exception, 'unobserved native storage attempts'):
            self.lua.globals().runCreditWindow('candidate', 1, 0, False, False)

    def test_credit_due_auction_cost_preserves_single_unclaimed_right(self):
        self.install_credit_comparison()
        for users, badge_period in ((1, 0), (1, 30), (0, 0)):
            for padded in (False, True):
                with self.subTest(users=users, badge_period=badge_period, padded=padded):
                    self.compare_credit_window(users, badge_period, padded, due=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
