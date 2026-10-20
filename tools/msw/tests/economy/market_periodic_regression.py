"""Actual market REFRESH/CAS + periodic/badge paths with isolated native ports.

Two server instances are represented by distinct application/worker objects and
an interleaved shared CAS port. This is not published multi-instance evidence.
"""
import csv
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue
import market_outbox_credit_regression as market_fixture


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
            enabled=true; waits=0; alerts={}; pushes={}; timers={}; clears=0
            _ResiliencePolicyLogic={IsEnabled=function(_,id)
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

    def test_daily_and_release_publication_share_one_ownerless_refresh(self):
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
            storage.LoadReleaseOutbox=function(_,profile)
                assert(profile=='seller');return {ok=true,ids={['listing:release']=true}}end
            local result=periodic:Tick();assert(result.ok,result.code)
            local state=globalState()
            assert(state.listings['listing:release'].state=='LISTED' and state.dailyDayId==1)
            assert(state.listings['daily:1:1']~=nil and state.listings['daily:1:2']~=nil)
            assert(globalReads==1 and globalUpdates==1)
            assert(periodic:Tick().ok and globalUpdates==1)
        ''')

    def test_release_proof_read_failure_is_reported_even_if_independent_refresh_succeeds(self):
        self.lua.execute('''
            seedRelease('listing:release','seller','RELEASE_PENDING')
            storage.LoadReleaseOutbox=function()return {ok=false,code='MARKET_RELEASE_PROOF_LOAD_FAILED',nativeCode=1000006}end
            local result=periodic:Tick()
            assert(result.ok and result.periodicFailure.nativeCode==1000006)
            assert(alerts[#alerts].outcome=='TRANSIENT_FAILURE' and alerts[#alerts].code=='1000006')
            assert(globalState().listings['listing:release'].state=='RELEASE_PENDING' and globalUpdates==0)
        ''')

    def test_old_refresh_writer_mixed_with_periodic_produces_same_single_right(self):
        old = subprocess.check_output(['git', 'show',
            'a23a64a6:RootDesk/MyDesk/Market/Application/TransferMarketApplicationLogic.mlua'], cwd=ROOT).decode('utf-8-sig')
        body = next(body for name, _, body in method_bodies(old) if name == 'ExecuteMarketCommand')
        self.lua.globals().oldRefresh = self.lua.eval('function(self,action,args)\n' +
            lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            seedAuction();DateTime.UtcNow.Elapsed=2000
            assert(oldRefresh(app,'REFRESH',{profileCode='winner'}).ok)
            assert(periodic:Tick().ok)
            assert(oldRefresh(app,'REFRESH',{profileCode='loser'}).ok)
            assert(#globalState().acquisitions.winner==1 and #globalState().refunds.loser==1)
            assert(globalUpdates==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
