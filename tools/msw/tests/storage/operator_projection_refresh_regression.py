"""Authored server refresh paths; all native storage/clock/HTTP ports are isolated in memory."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ProjectionRefreshTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['OperatorPlayerDirectoryLogic', 'OperatorPlayerDetailLogic',
                     'OperatorPlayerSummaryStorageLogic', 'LiveOpsTransportStorageLogic']:
            self.h.load_class(name)
        self.h.lua.execute(r'''
            directory=_OperatorPlayerDirectoryLogic; detail=_OperatorPlayerDetailLogic
            summaries=_OperatorPlayerSummaryStorageLogic; transport=_LiveOpsTransportStorageLogic
            clock=100; utc=100000; authCode='OK'; authReads=0; accountReads=0; enumerations=0
            summaryEnumerations=0; configReads=0; writes=0; accountFailures={}; summaryCode=0
            db={}; storedSummaries={}; stores={}; summaryPages=1; summaryPageError=0
            _UtilLogic.ElapsedSeconds=clock
            _UtcSchedulePolicyLogic={NowUtcMs=function() return utc end}
            _OperatorAuthorizationLogic={
                ResolveCapability=function() authReads=authReads+1
                    return {ok=authCode=='OK',code=authCode,entry={capabilities={ALL=true}}} end,
                HasCapability=function()return authCode=='OK'end }
            _OperatorFeatureGateSupportLogic={IsEnabled=function()return true end}
            _OperatorInspectionPolicyLogic={IsProfileCode=function(_,p)return type(p)=='string' and #p>=4 end}
            _OperatorAccountFieldCatalogLogic={MaxFilters=function()return 5 end,PageSizeLimit=function()return 10 end,
                MaxPageSize=function()return 100 end,SummaryStorageName=function()return 'DE_OPERATOR_ACCOUNT_SUMMARY_V1'end}
            _DiagnosticLogLogic={BeginStorageObservation=function()return {} end,FinishStorageObservation=function()end,
                TrackStorageReadPages=function()end,FindStorageReadObservation=function()return {} end,
                BeginStoragePageObservation=function()end}
            local policy={OPS_DETAIL_CLEANUP_SECONDS=10,OPS_CURSOR_TTL_SECONDS=600,OPS_DETAIL_CACHE_SECONDS=120,
                OPS_DIRECTORY_SCAN_BUDGET=8,OPS_DIRECTORY_MATCH_MAX=4000,OPS_PAGE_SIZE=10,TRANSPORT_CONFIG_CACHE_SECONDS=300}
            directory.PolicyRules=policy;detail.PolicyRules=policy;transport.PolicyRules=policy
            function tick(seconds)clock=clock+seconds;utc=utc+seconds*1000;_UtilLogic.ElapsedSeconds=clock end
            function makeSummary(profile,n)
                return {kind='DE_OPERATOR_ACCOUNT_SUMMARY',schemaVersion=1,profileCode=profile,resetEpoch=0,
                    expeditionName='Name'..n,observedAtUtcMs=utc,progression={level=n,xp=0},resources={gold=n,wallet={}},
                    facilities={},counts={},errors={},availability={}}
            end
            function install(n,summary)
                for i=1,n do local p=string.format('PROF%04d',i);db[p]=makeSummary(p,i);table.insert(stores,{UserId=p})
                    if summary then storedSummaries[p]=db[p] end end
            end
            function pages(entries,divide)
                local page={index=1,IsLastPage=divide<=1}
                page.GetCurrentPageDatas=function(self)
                    if divide<=1 then return entries end
                    local out={};for i=(self.index-1)*8+1,math.min(#entries,self.index*8)do table.insert(out,entries[i])end
                    return out
                end
                page.LoadNextPageAndWait=function()return summaryPageError end
                page.MoveToNextPageAndWait=function(self)self.index=self.index+1;self.IsLastPage=self.index>=divide end
                return page
            end
            _SharedStorageLogic={MissingCode=function()return 1000002 end,ReadAccountDirectoryPages=function()
                enumerations=enumerations+1;return {code=0,pages=pages(stores,1)}end}
            _OperatorAccountReadAdapterLogic={ReadDomains=function(_,p)
                accountReads=accountReads+1
                if readHook then readHook(p) end
                if accountFailures[p] then return {ok=false,code='ACCOUNT_READ_FAILED',nativeCode=accountFailures[p]}end
                if not db[p]then return {ok=false,code='TARGET_NOT_VERIFIED'}end
                return {ok=true,code='OK',complete=true,summary=db[p],observedAtUtcMs=utc,domains={}}
            end,BuildSummary=function(_,read)return {ok=true,summary=read.summary}end,
            SectionRows=function(_,read,section,cursor,size)
                return {ok=true,code='OK',rows={read.summary},returnedCount=1,totalKnownCount=1,nextCursor='',enumerationComplete=true}
            end}
            configCode=0;config={enabled=true,worldId='world',allowMaker=true,url='https://archive.example',token=string.rep('secret',8)}
            Environment={WorldId='world',IsPublishedPlay=function()return false end}
            HttpContentType={ApplicationJson=1}
            _DataStorageService={GetGlobalDataStorage=function(_,name)
                assert(name=='DE_OPERATOR_ACCOUNT_SUMMARY_V1' or name=='DE_LIVEOPS_TRANSPORT_PRIVATE_V1')
                return {GetPagesAndWait=function(_,tag)
                    assert(tag=='summary');summaryEnumerations=summaryEnumerations+1
                    if summaryCode~=0 then return summaryCode,nil end
                    local entries={};for p,s in pairs(storedSummaries)do table.insert(entries,{KeyInfo={Key='summary:'..p},Value=_HttpService:JSONEncode(s)})end
                    table.sort(entries,function(a,b)return a.KeyInfo.Key<b.KeyInfo.Key end)
                    return 0,pages(entries,summaryPages)
                end,GetAndWait=function(_,key)
                    assert(key=='config');configReads=configReads+1
                    local code=configCode
                    local raw=type(config)=='table' and _HttpService:JSONEncode(config) or config
                    if configReadHook then configReadHook() end
                    return code,raw
                end,SetAndWait=function()writes=writes+1;error('Unexpected write')end}
            end}
            function list(mode,extra,user)
                local req={refreshMode=mode or 'REUSE',pageSize=100}
                for k,v in pairs(extra or {})do req[k]=v end
                return directory:List(user or 'operator',req)
            end
            function complete(mode)
                local r=list(mode)
                for i=1,100 do
                    if r.refreshState~='LOADING' then return r end
                    tick(3);r=list('REUSE')
                end
                error('refresh did not finish')
            end
        ''')

    def run_lua(self, code):
        self.h.lua.execute(code)

    def test_cold_missing_summaries_bounded_and_queries_reuse_raw_reads(self):
        self.run_lua(r'''
            install(19,false);local r=list();assert(r.provisional and accountReads==8)
            local before=accountReads;list('REUSE',{sortField='expeditionLevel',sortDirection='desc'},'second')
            assert(accountReads==before and enumerations==1)
            r=complete();assert(r.ok and r.hasData and #r.rows==19 and r.exactResult)
            before=accountReads;local enums=enumerations;local summaryCalls=summaryEnumerations;local updated=r.dataUpdatedAtUtcMs
            tick(60);r=list('REUSE',{sortField='expeditionLevel',sortDirection='desc'})
            assert(r.rows[1].profileCode=='PROF0019' and r.dataUpdatedAtUtcMs==updated and r.cacheHit)
            r=list('REUSE',{searchField='expeditionName',searchValue='Name1',searchOperator='contains'})
            assert(accountReads==before and enumerations==enums and summaryEnumerations==summaryCalls and authReads>0)
        ''')

    def test_warm_auto_polls_summaries_without_all_account_domains(self):
        self.run_lua(r'''
            install(3,true);local r=complete();assert(r.ok and accountReads==0 and enumerations==1)
            local updated=r.dataUpdatedAtUtcMs;tick(29);r=list('AUTO');assert(r.dataUpdatedAtUtcMs==updated)
            tick(1);storedSummaries.PROF0002=makeSummary('PROF0002',77)
            r=complete('AUTO');assert(r.ok and r.dataUpdatedAtUtcMs>updated and accountReads==0 and enumerations==1)
            assert(r.rows[2].gold==77 and r.rows[2].observedAtUtcMs==utc)
        ''')

    def test_transient_and_partial_failure_keep_rows_timestamp_and_page_identity(self):
        self.run_lua(r'''
            install(3,true);local r=complete();local t=r.dataUpdatedAtUtcMs;local snap=r.querySnapshotId
            tick(30);summaryCode=1000004;r=list('AUTO')
            assert(not r.ok and r.hasData and #r.rows==3 and r.dataUpdatedAtUtcMs==t and r.querySnapshotId==snap)
            assert(r.nativeCode==1000004 and r.refreshState=='STALE')
            tick(5);summaryCode=0;storedSummaries.PROF0002='invalid'
            r=complete('AUTO');assert(not r.ok and #r.rows==3 and r.dataUpdatedAtUtcMs==t and r.querySnapshotId==snap)
        ''')

    def test_first_failure_is_unavailable_and_legacy_retry_eventually_recovers(self):
        self.run_lua(r'''
            summaryCode=1000005;local r=list();assert(not r.ok and not r.hasData and r.refreshState=='UNAVAILABLE')
            assert(r.dataUpdatedAtUtcMs==nil and accountReads==0 and r.retryAfterSeconds==30)
            summaryCode=0;tick(30);install(3,false);accountFailures.PROF0002=1000004;r=complete('AUTO')
            assert(not r.ok and r.hasData and #r.rows==2 and r.dataUpdatedAtUtcMs==nil and not r.exactResult)
            accountFailures={};tick(30);r=complete('AUTO');assert(r.ok and #r.rows==3 and r.dataUpdatedAtUtcMs~=nil)
        ''')

    def test_resource_exhaustion_stops_account_burst_and_query_switch_does_not_restart(self):
        self.run_lua(r'''
            install(100,false);accountFailures.PROF0001=1000005
            local r=list();assert(not r.ok and r.nativeCode==1000005 and accountReads==1)
            for i=1,20 do list('FORCE',{searchValue='switch'..i},'actor'..i)end
            assert(accountReads==1 and enumerations==1)
            tick(30);accountFailures={};r=complete('AUTO');assert(r.ok and #r.rows==100)
        ''')

    def test_immutable_page_then_refresh_replaces_generation(self):
        self.run_lua(r'''
            install(3,true);complete();local r=list('REUSE',{pageSize=1})
            local cursor=r.nextCursor;local g=r.generation;local t=r.dataUpdatedAtUtcMs
            storedSummaries.PROF0002=makeSummary('PROF0002',99);tick(30)
            local refreshed=list('AUTO',{},'second')
            for i=1,10 do if refreshed.refreshState~='LOADING' then break end tick(3);refreshed=list('REUSE',{},'second')end
            local newer=list('REUSE',{pageSize=1},'second')
            local old=list('REUSE',{pageSize=1,cursor=cursor})
            assert(old.ok and old.generation==g and old.dataUpdatedAtUtcMs==t and old.rows[1].gold==2)
            assert(newer.generation>g)
            assert(list('REUSE',{pageSize=1,cursor=cursor},'second').code=='SNAPSHOT_EXPIRED')
        ''')

    def test_explicit_cached_page_navigation_retains_snapshot_during_failed_refresh(self):
        self.run_lua(r'''
            install(3,true);complete()
            local first=list('REUSE',{pageSize=1})
            local pageTwoCursor=first.nextCursor
            local original=list('REUSE',{pageSize=1,cursor=pageTwoCursor})
            assert(original.ok and original.rows[1].profileCode=='PROF0002')
            local reads,enums,summaryCalls=accountReads,enumerations,summaryEnumerations
            tick(30);summaryCode=1000004
            local failed=list('FORCE',{pageSize=1,cursor=''})
            assert(not failed.ok and failed.refreshState=='STALE' and failed.hasData)
            assert(failed.querySnapshotId==original.querySnapshotId and failed.rows[1].profileCode=='PROF0001')
            -- Failed refresh's first-page replacement must not repaint the user's current second page.
            -- An explicit REUSE PAGE request can navigate within the same immutable old snapshot.
            local cached=list('REUSE',{pageSize=1,cursor=pageTwoCursor})
            assert(not cached.ok and cached.code==failed.code and cached.refreshState=='STALE' and cached.hasData)
            assert(cached.querySnapshotId==original.querySnapshotId and cached.generation==original.generation)
            assert(cached.dataUpdatedAtUtcMs==original.dataUpdatedAtUtcMs and cached.cacheHit)
            assert(#cached.rows==1 and cached.rows[1].profileCode=='PROF0002' and cached.rows[1].gold==original.rows[1].gold)
            assert(cached.rows[1].observedAtUtcMs==original.rows[1].observedAtUtcMs and cached.nextCursor==original.nextCursor)
            assert(cached.lastAttemptAtUtcMs==failed.lastAttemptAtUtcMs and cached.nativeCode==1000004)
            assert(accountReads==reads and enumerations==enums and summaryEnumerations==summaryCalls+1)
            local third=list('REUSE',{pageSize=1,cursor=cached.nextCursor})
            assert(not third.ok and third.rows[1].profileCode=='PROF0003' and third.nextCursor=='')
            assert(third.querySnapshotId==original.querySnapshotId and third.dataUpdatedAtUtcMs==original.dataUpdatedAtUtcMs)
            local foreign=list('REUSE',{pageSize=1,cursor=pageTwoCursor},'second')
            assert(foreign.code=='SNAPSHOT_EXPIRED' and foreign.rows==nil)
            local different=list('REUSE',{pageSize=1,cursor=pageTwoCursor,sortDirection='desc'})
            assert(different.code=='SNAPSHOT_EXPIRED' and different.rows==nil)
        ''')

    def test_access_unavailable_no_disclosure_and_revocation_clears_actor_bucket(self):
        self.run_lua(r'''
            install(2,true);complete();local query=directory.Queries.operator
            authCode='OPERATOR_AUTH_UNAVAILABLE';local r=list();assert(r.rows==nil and directory.Queries.operator==query)
            authCode='FORBIDDEN';r=list();assert(r.rows==nil and directory.Queries.operator==nil)
            authCode='OK';readHook=function()authCode='FORBIDDEN'end
            r=detail:Get('operator',{targetProfileCode='PROF0001',section='summary'})
            assert(r.rows==nil and detail.Snapshots.operator==nil)
        ''')

    def test_detail_force_actual_read_and_failure_retains_last_good(self):
        self.run_lua(r'''
            install(1,false);local req={targetProfileCode='PROF0001',section='summary'}
            local r=detail:Get('operator',req);local t=r.dataUpdatedAtUtcMs;local snap=r.snapshotId
            req.snapshotId=snap;req.section='equipment';r=detail:Get('operator',req);assert(r.ok and accountReads==1 and r.dataUpdatedAtUtcMs==t)
            req.refreshMode='FORCE';r=detail:Get('operator',req)
            assert(not r.ok and r.code=='RATE_LIMITED' and r.cacheHit and r.dataUpdatedAtUtcMs==t and accountReads==1)
            tick(3);req.refreshMode='FORCE';r=detail:Get('operator',req)
            assert(r.ok and accountReads==2 and not r.cacheHit and r.snapshotId~=snap and r.dataUpdatedAtUtcMs>t)
            snap=r.snapshotId;t=r.dataUpdatedAtUtcMs;req.snapshotId=snap;tick(3);accountFailures.PROF0001=1000004
            r=detail:Get('operator',req);assert(not r.ok and r.hasData and r.snapshotId==snap and r.dataUpdatedAtUtcMs==t and #r.rows==1)
            assert(r.nativeCode==1000004 and r.refreshState=='STALE')
            local count=accountReads;r=detail:Get('operator',req);assert(accountReads==count and r.retryAfterSeconds>0)
        ''')

    def test_immediate_repeated_detail_force_is_explicitly_deferred_not_fresh_success(self):
        self.run_lua(r'''
            install(1,false)
            local req={targetProfileCode='PROF0001',section='equipment',refreshMode='FORCE'}
            local first=detail:Get('operator',req)
            assert(first.ok and first.refreshState=='FRESH' and not first.cacheHit and accountReads==1)
            req.snapshotId=first.snapshotId
            for i=1,3 do
                local repeated=detail:Get('operator',req)
                assert(not repeated.ok and repeated.code=='RATE_LIMITED' and repeated.failureCode=='RATE_LIMITED')
                assert(repeated.refreshState=='LOADING' and repeated.hasData and repeated.cacheHit and repeated.retryAfterSeconds>0)
                assert(repeated.snapshotId==first.snapshotId and repeated.generation==first.generation)
                assert(repeated.dataUpdatedAtUtcMs==first.dataUpdatedAtUtcMs and repeated.lastAttemptAtUtcMs==first.lastAttemptAtUtcMs)
                assert(repeated.rows[1].profileCode==first.rows[1].profileCode and accountReads==1)
            end
            tick(2);local nextRead=detail:Get('operator',req)
            assert(nextRead.ok and not nextRead.cacheHit and nextRead.generation>first.generation and accountReads==2)
            authCode='FORBIDDEN';local denied=detail:Get('operator',req)
            assert(denied.code=='OPERATOR_FORBIDDEN' and denied.rows==nil)
        ''')

    def test_immediate_repeated_exact_force_and_cross_target_global_gate_are_explicitly_deferred(self):
        self.run_lua(r'''
            install(2,false)
            local first=list('FORCE',{searchField='profileCode',searchValue='PROF0001'})
            assert(first.ok and accountReads==1 and enumerations==0 and summaryEnumerations==0)
            for i=1,3 do
                local repeated=list('FORCE',{searchField='profileCode',searchValue='PROF0001'})
                assert(not repeated.ok and repeated.code=='RATE_LIMITED' and repeated.failureCode=='RATE_LIMITED')
                assert(repeated.refreshState=='LOADING' and repeated.hasData and repeated.cacheHit and repeated.retryAfterSeconds>0)
                assert(repeated.querySnapshotId==first.querySnapshotId and repeated.generation==first.generation)
                assert(repeated.dataUpdatedAtUtcMs==first.dataUpdatedAtUtcMs and repeated.lastAttemptAtUtcMs==first.lastAttemptAtUtcMs)
                assert(repeated.rows[1].profileCode=='PROF0001' and accountReads==1)
            end
            local second=list('FORCE',{searchField='profileCode',searchValue='PROF0002'})
            assert(not second.ok and second.refreshState=='LOADING' and second.failureCode=='RATE_LIMITED' and second.retryAfterSeconds>0)
            assert(not second.hasData and #second.rows==0 and accountReads==1)
            tick(2);second=list('FORCE',{searchField='profileCode',searchValue='PROF0002'})
            assert(second.ok and second.rows[1].profileCode=='PROF0002' and accountReads==2)
        ''')

    def test_deferred_detail_force_does_not_adopt_another_actors_newer_shared_generation(self):
        self.run_lua(r'''
            install(1,false)
            local req={targetProfileCode='PROF0001',section='equipment',refreshMode='FORCE'}
            local original=detail:Get('operator',req)
            tick(2);db.PROF0001=makeSummary('PROF0001',99)
            local other=detail:Get('second',req)
            assert(other.ok and other.generation>original.generation and other.rows[1].resources.gold==99)
            req.snapshotId=original.snapshotId
            local deferred=detail:Get('operator',req)
            assert(not deferred.ok and deferred.refreshState=='LOADING' and deferred.failureCode=='RATE_LIMITED')
            assert(deferred.snapshotId==original.snapshotId and deferred.generation==original.generation)
            assert(deferred.dataUpdatedAtUtcMs==original.dataUpdatedAtUtcMs and deferred.rows[1].resources.gold==1)
            assert(accountReads==2)
        ''')

    def test_directory_force_before_refresh_deadline_defers_without_replacing_cached_page(self):
        self.run_lua(r'''
            install(3,true);complete()
            local first=list('REUSE',{pageSize=1})
            local summariesBefore=summaryEnumerations
            for _,mode in ipairs({'FORCE','AUTO','FORCE'})do
                local deferred=list(mode,{pageSize=1,cursor=''})
                assert(not deferred.ok and deferred.code=='RATE_LIMITED' and deferred.failureCode=='RATE_LIMITED')
                assert(deferred.refreshState=='LOADING' and deferred.hasData and deferred.cacheHit and deferred.retryAfterSeconds==30)
                assert(deferred.querySnapshotId==first.querySnapshotId and deferred.generation==first.generation)
                assert(deferred.dataUpdatedAtUtcMs==first.dataUpdatedAtUtcMs and deferred.lastAttemptAtUtcMs==first.lastAttemptAtUtcMs)
                assert(deferred.rows[1].profileCode==first.rows[1].profileCode and deferred.nextCursor==first.nextCursor)
                assert(summaryEnumerations==summariesBefore and accountReads==0)
            end
            -- REUSE PAGE remains navigation of the existing snapshot, not a deferred refresh request.
            local second=list('REUSE',{pageSize=1,cursor=first.nextCursor})
            assert(second.ok and second.refreshState=='FRESH' and second.rows[1].profileCode=='PROF0002')
            tick(30);local refreshed=list('FORCE',{pageSize=1,cursor=''})
            assert(refreshed.ok and not refreshed.cacheHit and refreshed.generation>first.generation)
            assert(refreshed.dataUpdatedAtUtcMs>first.dataUpdatedAtUtcMs and summaryEnumerations==summariesBefore+1)
        ''')

    def test_exact_read_blocks_overlapping_scan_and_rejects_late_actor_delivery(self):
        self.run_lua(r'''
            install(10,false);local nested=nil
            readHook=function()
                readHook=nil;nested=list('REUSE')
                assert(accountReads==1 and nested.refreshState=='LOADING')
            end
            local r=list('FORCE',{searchField='profileCode',searchValue='PROF0010'})
            assert(r.code=='SNAPSHOT_EXPIRED' and r.rows==nil and accountReads==1)
            tick(3);r=complete();assert(r.ok and #r.rows==10)
        ''')

    def test_detail_auto_shared_read_single_inflight_and_late_selection(self):
        self.run_lua(r'''
            install(2,false);local req={targetProfileCode='PROF0001',section='summary'}
            local r=detail:Get('operator',req);tick(30);req.refreshMode='AUTO';req.snapshotId=r.snapshotId
            local reentered=nil
            readHook=function()
                readHook=nil;reentered=detail:Get('second',{targetProfileCode='PROF0001',section='summary',refreshMode='AUTO'})
            end
            r=detail:Get('operator',req);assert(r.ok and accountReads==2 and reentered.refreshState=='LOADING')
            local second=detail:Get('second',{targetProfileCode='PROF0001',section='summary',refreshMode='AUTO'})
            assert(second.ok and accountReads==2)
            tick(3);readHook=function()detail:ReleaseUser('operator')end;req.refreshMode='FORCE'
            r=detail:Get('operator',req);assert(r.code=='SNAPSHOT_EXPIRED' and r.rows==nil)
        ''')

    def test_detail_section_failure_keeps_display_observation_and_does_not_claim_empty_success(self):
        self.run_lua(r'''
            install(1,false)
            local original=_OperatorAccountReadAdapterLogic.SectionRows
            _OperatorAccountReadAdapterLogic.SectionRows=function(self,read,section,cursor,size)
                if read.summary.unavailable then return {ok=false,code='ACCOUNT_READ_FAILED'}end
                return original(self,read,section,cursor,size)
            end
            local req={targetProfileCode='PROF0001',section='equipment'}
            local r=detail:Get('operator',req);local t=r.dataUpdatedAtUtcMs;local snap=r.snapshotId
            tick(3);db.PROF0001=makeSummary('PROF0001',2);db.PROF0001.unavailable=true
            req.refreshMode='FORCE';req.snapshotId=snap;r=detail:Get('operator',req)
            assert(not r.ok and r.hasData and r.dataUpdatedAtUtcMs==t and r.snapshotId==snap and r.rows[1].resources.gold==1)
            local first=detail:Get('second',{targetProfileCode='PROF0001',section='equipment'})
            assert(not first.ok and not first.hasData and first.dataUpdatedAtUtcMs==nil and first.refreshState=='UNAVAILABLE')
            req.refreshMode='REUSE';r=detail:Get('operator',req)
            assert(r.ok and r.rows[1].resources.gold==1 and r.snapshotId==snap)
        ''')

    def test_projection_cap_and_resource_failure_after_success_keep_partial_rows(self):
        self.run_lua(r'''
            install(9,false);accountFailures.PROF0003=1000005
            local r=list();assert(not r.ok and #r.rows==2 and r.hasData and accountReads==3 and not r.exactResult)
            tick(30);accountFailures={};r=complete('AUTO');assert(r.ok and #r.rows==9)
            directory:OnEndPlay();directory.PolicyRules.OPS_DIRECTORY_MATCH_MAX=3;tick(3)
            accountReads=0;r=complete();assert(not r.ok and #r.rows==3 and accountReads==3 and r.coverage.truncated)
            assert(not r.coverage.enumerationComplete and not r.exactResult)
            tick(3);local exact=list('REUSE',{searchField='profileCode',searchValue='PROF0009'})
            assert(exact.ok and #exact.rows==1 and exact.rows[1].profileCode=='PROF0009' and accountReads==4)
            local enumerated=enumerations;tick(60);exact=list('REUSE',{searchField='profileCode',searchValue='PROF0009'})
            assert(exact.ok and accountReads==4 and enumerations==enumerated and exact.cacheHit)
        ''')

    def test_transport_failed_refresh_keeps_bytes_but_fails_closed_and_recovers(self):
        self.run_lua(r'''
            local cfg=transport:Configuration();assert(cfg.enabled and configReads==1)
            tick(299);assert(transport:Configuration().enabled and configReads==1)
            tick(1);configCode=1000005;cfg=transport:Configuration()
            assert(cfg.status=='UNAVAILABLE' and not cfg.enabled and transport._T.config.token==config.token)
            configCode=0;tick(29);assert(not transport:Configuration().enabled and configReads==2)
            tick(1);assert(transport:Configuration().enabled and configReads==3 and writes==0)
        ''')

    def test_transport_invalidation_during_native_read_cannot_republish_obsolete_config(self):
        self.run_lua(r'''
            local first=transport:Configuration();local original=transport._T.config
            tick(300)
            configReadHook=function()
                configReadHook=nil
                transport:InvalidateConfiguration()
                config={enabled=true,worldId='world',allowMaker=true,url='https://new.example',token=string.rep('new',16)}
                local during=transport:Configuration()
                assert(during.status=='UNAVAILABLE' and during.enabled~=true and configReads==2)
            end
            local obsolete=transport:Configuration()
            assert(obsolete.status=='UNAVAILABLE' and obsolete.enabled~=true)
            assert(transport._T.config==original and transport._T.configStatus=='UNAVAILABLE')
            assert(transport._T.nextConfig==0 and not transport._T.configBusy)
            local fresh=transport:Configuration()
            assert(fresh.enabled and fresh.url=='https://new.example' and configReads==3)
            tick(299);assert(transport:Configuration().url=='https://new.example' and configReads==3)
        ''')

    def test_exact_profile_cold_cache_miss_never_enumerates_global_directory(self):
        self.run_lua(r'''
            install(100,false)
            local readProfiles={}
            readHook=function(profile)table.insert(readProfiles,profile)end
            local r=list('REUSE',{searchField='profileCode',searchValue='PROF0099'})
            assert(r.ok and r.hasData and #r.rows==1 and r.rows[1].profileCode=='PROF0099')
            assert(accountReads==1 and #readProfiles==1 and readProfiles[1]=='PROF0099')
            assert(enumerations==0 and summaryEnumerations==0 and directory:Projection().worker==nil)
            tick(30);r=list('REUSE',{searchField='profileCode',searchValue='PROF0099'})
            assert(r.ok and r.cacheHit and accountReads==1 and enumerations==0 and summaryEnumerations==0)
        ''')

    def test_transport_lifecycle_cleanup_during_read_cannot_clobber_a_new_generation(self):
        self.run_lua(r'''
            configReadHook=function()
                configReadHook=nil
                transport:OnEndPlay()
                config={enabled=true,worldId='world',allowMaker=true,url='https://after.example',token=string.rep('after',8)}
                local newer=transport:Configuration()
                assert(newer.enabled and newer.url=='https://after.example')
            end
            local obsolete=transport:Configuration()
            assert(obsolete.status=='UNAVAILABLE' and obsolete.enabled~=true)
            assert(transport._T.configStatus=='VALID' and transport._T.config.url=='https://after.example')
            assert(not transport._T.configBusy and configReads==2)
            assert(transport:Configuration().url=='https://after.example' and configReads==2)
        ''')

    def test_unresolved_accounts_after_partial_cold_scan_never_become_fresh_or_exact(self):
        self.run_lua(r'''
            install(20,false)
            for i=2,20 do accountFailures[string.format('PROF%04d',i)]=1000004 end
            local r=complete();assert(not r.ok and r.hasData and #r.rows==1 and not r.exactResult)
            assert(r.refreshState~='FRESH' and r.dataUpdatedAtUtcMs==nil and r.totalMatchedCount==nil)
            -- Only some unresolved profiles fit the next retry budget; unattempted accounts stay failures.
            accountFailures={}
            tick(30);r=complete('AUTO')
            assert(not r.ok and not r.exactResult and r.refreshState~='FRESH')
            assert(r.dataUpdatedAtUtcMs==nil and r.totalMatchedCount==nil and next(directory:Projection().missing)~=nil)
            for i=1,10 do
                tick(30);r=complete('AUTO')
                if next(directory:Projection().missing)==nil then break end
                assert(not r.ok and not r.exactResult and r.refreshState~='FRESH' and r.dataUpdatedAtUtcMs==nil)
            end
            assert(r.ok and r.refreshState=='FRESH' and r.exactResult and #r.rows==20)
        ''')

    def test_transport_missing_disabled_invalid_and_reset_guard_codes(self):
        self.h.load_class('OperatorAccountResetLogic', {'BackupMode'})
        self.run_lua(r'''
            configCode=1000002;assert(transport:Configuration().status=='DISABLED')
            assert(_OperatorAccountResetLogic:BackupMode()=='DISABLED')
            transport:InvalidateConfiguration();configCode=0;config={enabled=false}
            assert(transport:Configuration().status=='DISABLED')
            transport:InvalidateConfiguration();config='broken';assert(transport:Configuration().status=='UNAVAILABLE')
            assert(_OperatorAccountResetLogic:BackupMode()=='UNAVAILABLE')
            config={enabled=true,worldId='world',allowMaker=true,url='https://archive.example',token=string.rep('x',32)}
            tick(5);assert(transport:Configuration().enabled and writes==0)
        ''')

    def test_transport_exact_ack_and_no_post_with_unavailable_configuration(self):
        self.run_lua(r'''
            local posts=0;local ack='wrong'
            _MasterDataValueLogic={CopyJsonSafe=function(_,d)return d end}
            _HttpService.PostAndWait=function()posts=posts+1;return _HttpService:JSONEncode({ok=true,ackId=ack})end
            assert(not transport:Send({eventId='event1'}));ack='event1';assert(transport:Send({eventId='event1'}))
            transport:InvalidateConfiguration();configCode=1000004
            local r=transport:Request('ingest',{eventId='event1'})
            assert(not r.ok and r.code=='TRANSPORT_CONFIG_UNAVAILABLE' and posts==2 and r.token==nil and r.url==nil)
        ''')


if __name__ == '__main__':
    unittest.main()
