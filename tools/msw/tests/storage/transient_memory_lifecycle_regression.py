"""Exercise authored cache/query lifetimes; native storage and users are test ports.

These tests measure retained entries, not Maker/native heap usage.
"""
import sys
import unittest
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, lower_compound_assignments


class TransientMemoryLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['SharedStorageLogic', 'DialogFlowLogic', 'OperatorProfileCodeLogic',
                     'OperatorInspectionPolicyLogic', 'OperatorAccountFieldCatalogLogic',
                     'OperatorPlayerDetailLogic', 'OperatorAccountAuditStorageLogic',
                     'OperatorPlayerDirectoryLogic']:
            self.h.load_class(name)
        self.lua = self.h.lua
        # Native UserLeaveEvent now dispatches to each feature owner. Execute
        # those authored handlers as well as bootstrap's separate leave-save.
        for name in ['DialogFlowLogic', 'OperatorPlayerDetailLogic', 'OperatorPlayerDirectoryLogic']:
            paths = list((ROOT / 'RootDesk/MyDesk').rglob(name + '.mlua'))
            assert len(paths) == 1
            text = paths[0].read_text(encoding='utf-8-sig')
            body = re.search(r'\thandler HandleUserLeave\([^\n]+\)\n(.*?)^\tend', text, re.M | re.S).group(1)
            self.h.classes[name].HandleUserLeave = self.lua.eval(
                'function(self,event)\n' + lower_compound_assignments(body) + '\nend')
        self.lua.execute('''
            cache = _SharedStorageLogic
            dialog = _DialogFlowLogic
            detail = _OperatorPlayerDetailLogic
            audit = _OperatorAccountAuditStorageLogic
            directory = _OperatorPlayerDirectoryLogic
            _UtilLogic.ElapsedSeconds = 100
            _SharedStoragePolicyCatalogLogic = {EnsureLoaded=function() return true end,
                GetInteger=function() return 30720 end, WaitBeforeCasRetry=function() end}
            _OperatorAuthorizationLogic = {HasCapability=function() return true end,
                ResolveCapability=function() return {ok=true,code='OK',entry={capabilities={ALL=true}}} end}
            _OperatorFeatureGateSupportLogic = {IsEnabled=function() return true end}
            _UtcSchedulePolicyLogic = {NowUtcMs=function() return 100000 end}
            storageCalls, reads = 0, 0
            nativeCode, nativeValue = 0, 'good'
            native = {
                GetAndWait=function() storageCalls=storageCalls+1 return nativeCode,nativeValue end,
                SetAndWait=function() storageCalls=storageCalls+1 return nativeCode end,
                UpdateAndWait=function() storageCalls=storageCalls+1 return nativeCode,nativeValue end
            }
            _DataStorageService = {GetGlobalDataStorage=function() return native end,
                GetUserDataStorage=function() return native end}
            _DialogCatalogLogic = {EnsureLoaded=function() return true end,
                DialogFirstById={TEST={scriptId='s1',dialogId='TEST'},INTRO={scriptId='i1',dialogId='INTRO'}}}
            _OperationalFlagLogic={IsFeatureEnabled=function(_,name)return name=='DIALOG_ENABLED' end}
            dialog.BuildClientNode=function(_,node) return node end
            dialog.MarkIntroPresented=function() return true end
            _OperatorAccountReadAdapterLogic = {
                ReadDomains=function(_,profile)
                    reads=reads+1
                    return {ok=true,domains={},observedAtUtcMs=100000,profileCode=profile}
                end,
                BuildSummary=function(_,read)
                    return {ok=true,summary={profileCode=read.profileCode,expeditionName='Team',
                        resources={},counts={},progression={},facilities={},observedAtUtcMs=100000}}
                end,
                SectionRows=function() return {ok=true,rows={},returnedCount=0,enumerationComplete=true} end
            }
            function count(t) local n=0 for _ in pairs(t) do n=n+1 end return n end
            function verifyCache()
                local bytes=0
                for key,value in pairs(cache.LastKnownGood) do bytes=bytes+#key+#value end
                assert(bytes==cache.LastKnownGoodBytes)
                assert(count(cache.LastKnownGood)==#cache.LastKnownGoodOrder)
                assert(bytes<=cache.LastKnownGoodByteLimit)
                assert(#cache.LastKnownGoodOrder<=cache.LastKnownGoodEntryLimit)
            end
            function directoryRequest(cursor)
                return {searchField='profileCode',searchValue='profile1',cursor=cursor or ''}
            end
        ''')

    def test_cache_count_and_bytes_stay_bounded_with_churn_and_replacements(self):
        self.lua.execute('''
            cache.LastKnownGoodEntryLimit=4 cache.LastKnownGoodByteLimit=80
            for i=1,1000 do cache:RememberLastKnownGood('s',tostring(i),string.rep('v',10)) verifyCache() end
            assert(cache.LastKnownGood['s|1']==nil)
            cache:RememberLastKnownGood('s','1000','new') verifyCache()
            cache:RememberLastKnownGood('s','1000',string.rep('x',100)) verifyCache()
            assert(cache.LastKnownGood['s|1000']==nil)
            cache:OnEndPlay() verifyCache() assert(count(cache.LastKnownGood)==0)
            assert(storageCalls==0)
        ''')

    def test_get_set_cas_keep_stale_fallback_and_failure_semantics(self):
        self.lua.execute('''
            assert(cache:Get('s','a').ok)
            assert(cache:Set('s','b','written').ok)
            assert(cache:CompareAndSwap('s','c','','swapped').ok)
            verifyCache()
            nativeCode=1000005
            local retained=cache:Get('s','a')
            assert(retained.ok and retained.stale and retained.value=='good' and retained.resourceExhausted)
            cache.LastKnownGoodEntryLimit=1
            cache:RememberLastKnownGood('s','new','last') verifyCache()
            local evicted=cache:Get('s','a')
            assert(not evicted.ok and evicted.code=='STORAGE_READ_FAILED' and evicted.resourceExhausted)
            assert(not cache:Set('s','b','failed').ok)
            assert(cache.LastKnownGood['s|b']==nil)
        ''')

    def test_empty_and_oversized_values_do_not_leave_unbounded_keys(self):
        self.lua.execute('''
            cache.LastKnownGoodEntryLimit=3 cache.LastKnownGoodByteLimit=32
            for i=1,100 do cache:RememberLastKnownGood('s',tostring(i),'') end
            verifyCache() assert(count(cache.LastKnownGood)==3)
            cache:RememberLastKnownGood('s','oversized',string.rep('x',33))
            verifyCache() assert(cache.LastKnownGood['s|oversized']==nil)
        ''')

    def test_dialog_cancel_and_shutdown_remove_all_conversation_entries(self):
        self.lua.execute('''
            for i=1,100 do assert(dialog:StartForUser('u'..i,'TEST').ok) end
            for i=1,100 do dialog:Cancel('u'..i) end
            assert(count(dialog.SessionsByUserId)==0)
            dialog:StartForUser('u','TEST') dialog:OnEndPlay()
            assert(count(dialog.SessionsByUserId)==0)
            assert(storageCalls==0)
        ''')

    def test_late_intro_save_cannot_recreate_cancelled_conversation(self):
        self.lua.execute('''
            dialog.MarkIntroPresented=function(_,user)
                assert(dialog.SessionsByUserId[user].ready==false)
                dialog:Cancel(user) return true
            end
            local result=dialog:StartForUser('u','INTRO')
            assert(not result.ok and dialog.SessionsByUserId.u==nil)
            dialog.MarkIntroPresented=function() return false end
            assert(not dialog:StartForUser('u','INTRO').ok and dialog.SessionsByUserId.u==nil)
        ''')

    def test_detail_reuses_live_snapshot_then_reclaims_expiry_without_read(self):
        self.lua.execute('''
            local first=detail:Get('u',{targetProfileCode='p'})
            assert(first.ok)
            assert(detail:Get('u',{targetProfileCode='p',snapshotId=first.snapshotId}).ok and reads==1)
            _UtilLogic.ElapsedSeconds=221
            local expired=detail:Get('u',{targetProfileCode='p',snapshotId=first.snapshotId})
            assert(expired.code=='SNAPSHOT_EXPIRED' and reads==1)
            -- Since 1cc6a43c an expired REUSE only refuses; the periodic sweep owns reclamation
            -- of both the per-user bucket and the shared per-profile read, without a storage read.
            detail:OnUpdate(10)
            assert(detail.Snapshots.u==nil and (detail._T.reads or {}).p==nil and reads==1)
            detail:Get('u',{targetProfileCode='p'})
            _UtilLogic.ElapsedSeconds=342 detail:OnUpdate(10)
            assert(detail.Snapshots.u==nil and reads==2)
        ''')

    def test_detail_discarded_during_read_is_not_republished(self):
        self.lua.execute('''
            _OperatorAccountReadAdapterLogic.ReadDomains=function()
                detail:ReleaseUser('u') return {ok=true,domains={}}
            end
            assert(detail:Get('u',{targetProfileCode='p'}).code=='SNAPSHOT_EXPIRED')
            assert(detail.Snapshots.u==nil)
        ''')

    def test_audit_completion_releases_pages_but_returns_rows(self):
        self.lua.execute('''
            local encoded=_HttpService:JSONEncode({kind='DE_OPERATOR_AUDIT',operationId='op',phase='INTENT'})
            native.GetPagesAndWait=function()
                return 0,{IsLastPage=true,GetCurrentPageDatas=function() return {{Value=encoded}} end}
            end
            local result=audit:List('profile1',{})
            assert(result.ok and result.enumerationComplete and #result.rows==1 and result.knownCount==1)
            assert(audit.Queries.profile1==nil)
        ''')

    def test_audit_expiry_and_late_native_response_release_query(self):
        self.lua.execute('''
            native.GetPagesAndWait=function()
                return 0,{IsLastPage=false,GetCurrentPageDatas=function() return {} end,
                    LoadNextPageAndWait=function() return 0 end,MoveToNextPageAndWait=function() end}
            end
            local first=audit:List('profile1',{})
            assert(first.ok and not first.enumerationComplete)
            _UtilLogic.ElapsedSeconds=701 audit:OnUpdate(10)
            assert(audit.Queries.profile1==nil)
            assert(audit:List('profile1',{cursor=first.nextCursor}).code=='SNAPSHOT_EXPIRED')
            native.GetPagesAndWait=function()
                audit:ReleaseProfile('profile1')
                return 0,{IsLastPage=true,GetCurrentPageDatas=function() return {} end}
            end
            assert(audit:List('profile1',{}).code=='SNAPSHOT_EXPIRED' and audit.Queries.profile1==nil)
        ''')

    def test_directory_snapshot_expires_without_dropping_summary_writes(self):
        self.lua.execute('''
            local result=directory:List('u',directoryRequest())
            assert(result.ok and directory.Queries.u~=nil)
            local query=directory.Queries.u
            _UtilLogic.ElapsedSeconds=103
            -- Since 1cc6a43c a profileCode search is an exact lookup (ListExact): one row, no
            -- pages. A repeat REUSE serves the cached observation; a page cursor is refused.
            local again=directory:List('u',directoryRequest())
            assert(again.ok and again.cacheHit and again.querySnapshotId==query.snapshotId and reads==1)
            local paged=directory:List('u',directoryRequest('PAGE:'..query.snapshotId..':1'))
            assert(paged.code=='SNAPSHOT_EXPIRED' and reads==1)
            directory.PendingSummaries.p={profileCode='p'}
            _UtilLogic.ElapsedSeconds=704 directory:SweepQueries(10)
            assert(directory.Queries.u==nil and directory.NextScanAt.u==nil)
            assert((directory._T.deliveryTickets or {}).u==nil)
            assert(directory.PendingSummaries.p~=nil and reads==1)
        ''')

    def test_directory_does_not_republish_after_leave_during_read(self):
        self.lua.execute('''
            _OperatorAccountReadAdapterLogic.ReadDomains=function()
                directory:ReleaseUser('u') return {ok=true}
            end
            local result=directory:List('u',directoryRequest())
            assert(result.code=='SNAPSHOT_EXPIRED' and directory.Queries.u==nil)
        ''')

    def test_user_leave_cleans_all_queries_and_still_flushes(self):
        self.lua.execute('''
            dialog.SessionsByUserId.u={}
            detail.Snapshots.u={} directory.Queries.u={} directory.NextScanAt.u=110
            audit.Queries.profile1={}
            local flushed=false
            local player={PlayerComponent={ProfileCode='profile1'},GetComponent=function()
                return {FlushOnLeave=function() flushed=true end}
            end}
            _UserService={GetUserEntityByUserId=function() return player end}
            _PlayerRequestBridgeBootstrapSupportLogic={Release=function() end}
            local event={UserId='u'}
            dialog:HandleUserLeave(event)
            detail:HandleUserLeave(event)
            directory:HandleUserLeave(event)
            _PlayerBootstrapLogic:OnUserLeave(event)
            assert(flushed)
            assert(dialog.SessionsByUserId.u==nil and detail.Snapshots.u==nil)
            assert(directory.Queries.u==nil and directory.NextScanAt.u==nil and audit.Queries.profile1==nil)
            detail.Snapshots.u={} directory.Queries.u={} audit.Queries.profile1={}
            detail:OnEndPlay() directory:OnEndPlay() audit:OnEndPlay()
            assert(count(detail.Snapshots)==0 and count(directory.Queries)==0 and count(audit.Queries)==0)
        ''')


if __name__ == '__main__':
    unittest.main()
