"""Actual A directory + B UI, isolated native ports: no Maker or live storage."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import operator_refresh_cache_regression as client
import operator_projection_refresh_regression as projection


class OperatorRefreshIntegrationTests(unittest.TestCase):
    def setUp(self):
        fixture = client.OperatorRefreshCacheTests()
        fixture.setUp()
        self.h = fixture.h
        original = projection.create_harness
        try:
            projection.create_harness = lambda: self.h
            server = projection.ProjectionRefreshTests()
            server.setUp()
        finally:
            projection.create_harness = original
        self.h.lua.execute(r'''
_DiagnosticLogLogic.InstallPolicy=function()end
Environment.IsMakerPlay=function()return true end
_UIScreenStateLogic.CurrentScreen='OPERATIONS_ADMIN'
workspace.AdminContext.ActorKey=function()return 'operator' end
ui.Context.AcceptReadOwner=function(owner)return workspace:AcceptReadOwner(owner) end
ui.Context.ReadComplete=function(payload,ok)return workspace:ReadComplete(payload,ok) end
_GameRequestBridgeFeatureLogic.RequestListOperatorPlayers=function(_,bridge,raw,id)
 listCalls=listCalls+1;listRequest=_HttpService:JSONDecode(raw);listId=id
 serverReply=directory:List('operator',listRequest)
end
function deliver_actual()
 reply('ListOperatorPlayers',listId,serverReply,serverReply.ok,serverReply.code)
end
function first_page()
 install(31,true);workspace.SortField='profileCode';workspace.SortDirection='asc'
 workspace:RequestAccounts('');deliver_actual()
 for i=1,20 do if serverReply.refreshState~='LOADING' then break end tick(3);workspace:RequestAccounts('');deliver_actual() end
 assert(#workspace.Rows==25 and workspace.Rows[1].profileCode=='PROF0001',_HttpService:JSONEncode({request=listRequest,response=serverReply,rows=workspace.Rows}))
end
function second_page()
 for i=1,5 do workspace:NextPage() end
 deliver_actual()
 assert(#workspace.Rows==6 and workspace.Rows[1].profileCode=='PROF0026')
end
''')

    def test_failed_force_keeps_page_but_explicit_stale_page_navigation_works(self):
        self.h.lua.execute(r'''
first_page();local stamp=workspace._T.viewMeta.dataUpdatedAtUtcMs;local snapshot=workspace.SnapshotId
tick(30);summaryCode=1000004;workspace:Refresh();deliver_actual()
assert(#workspace.Rows==25 and workspace.Rows[1].profileCode=='PROF0001')
local reads,enums,sums=accountReads,enumerations,summaryEnumerations
second_page()
assert(not serverReply.ok and serverReply.cacheHit and serverReply.refreshState=='STALE')
assert(workspace._T.viewMeta.refreshState=='STALE' and workspace._T.viewMeta.nativeCode==1000004)
assert(workspace.SnapshotId==snapshot and workspace._T.viewMeta.dataUpdatedAtUtcMs==stamp)
assert(#ui.LastRows==6 and ui.LastRows[1].profileCode=='PROF0026')
assert(accountReads==reads and enumerations==enums and summaryEnumerations==sums and writes==0)
local rows=workspace.Rows;workspace:Refresh();deliver_actual()
assert(workspace.Rows==rows and workspace.Rows[1].profileCode=='PROF0026')
''')

    def test_local_previous_forward_restore_request_cursor_snapshot_and_observation(self):
        self.h.lua.execute(r'''
first_page();second_page();local secondCursor=workspace._T.viewRequestCursor;local snapshot=workspace.SnapshotId
workspace:PreviousPage()
assert(workspace.Rows[1].profileCode=='PROF0001' and workspace.RowOffset==20)
assert(workspace._T.viewRequestCursor=='' and workspace.SnapshotId==snapshot)
workspace:RequestAccounts('');assert(listRequest.cursor=='');deliver_actual()
assert(workspace.Rows[1].profileCode=='PROF0001' and workspace.RowOffset==20)
local count=listCalls;workspace:NextPage()
assert(listCalls==count and workspace.Rows[1].profileCode=='PROF0026')
assert(workspace._T.viewRequestCursor==secondCursor and workspace.SnapshotId==snapshot)
workspace:RequestAccounts('');assert(listRequest.cursor==secondCursor);deliver_actual()
assert(workspace.Rows[1].profileCode=='PROF0026' and writes==0)
''')

    def test_query_return_obsolete_page_recovers_first_page_once_preserving_old_display(self):
        self.h.lua.execute(r'''
first_page();second_page();local oldSnapshot=workspace.SnapshotId
workspace.SortDirection='desc';workspace:RequestAccounts('');deliver_actual()
workspace.SortDirection='asc';workspace:RequestAccounts('')
assert(serverReply.code=='SNAPSHOT_EXPIRED' and #workspace.Rows==6)
local oldRows=workspace.Rows;local calls=listCalls;deliver_actual()
assert(listCalls==calls+1 and listRequest.cursor=='' and listRequest.refreshMode=='REUSE')
assert(workspace.Rows==oldRows and workspace.SnapshotId==oldSnapshot)
deliver_actual();assert(#workspace.Rows==25 and workspace.Rows[1].profileCode=='PROF0001')
assert(workspace._T.viewRequestCursor=='' and writes==0)
''')

    def test_expiry_retry_is_bounded_and_abandoned_reply_cannot_recover(self):
        self.h.lua.execute(r'''
first_page();workspace._T.viewRequestCursor='PAGE:expired:26';workspace:RequestAccounts('')
local calls=listCalls;deliver_actual();assert(listCalls==calls+1)
serverReply={ok=false,code='SNAPSHOT_EXPIRED'};deliver_actual();assert(listCalls==calls+1)
assert(workspace._T.viewRequestCursor=='' and workspace.Rows[1].profileCode=='PROF0001')
workspace._T.viewRequestCursor='PAGE:expired-again:26';workspace:RequestAccounts('')
calls=listCalls;workspace:NavigatePage('TOOLS');deliver_actual()
assert(listCalls==calls and #workspace.Rows==0 and writes==0)
''')

    def test_direct_denial_evicts_all_public_cache_selection_detail_and_approval(self):
        self.h.lua.execute(r'''
first_page();ui.SelectedProfile='PROF0001';ui.SnapshotId='protected-detail'
ui.SnapshotProfileCode='PROF0001';workspace.ProfileCode='PROF0001';workspace.SelectedKey='protected'
workspace._T.previewId='approval';ui._T.previewId='player-approval'
workspace:Refresh();authCode='OPERATOR_FORBIDDEN'
-- Deliver a direct denied list envelope rather than a separate authorization snapshot.
serverReply={ok=false,code='OPERATOR_FORBIDDEN'};deliver_actual()
assert(#workspace.Rows==0 and #ui.LastRows==0 and next(workspace._T.readCache)==nil)
assert(workspace.ProfileCode=='' and workspace.SelectedKey=='' and ui.SelectedProfile=='')
assert(ui.SnapshotId=='' and ui.SnapshotProfileCode=='' and workspace._T.previewId=='' and ui._T.previewId=='')
assert(writes==0)
''')

    def test_unavailable_auth_keeps_display_and_cold_partial_has_no_success_time(self):
        self.h.lua.execute(r'''
first_page();local rows=workspace.Rows;local stamp=workspace._T.viewMeta.dataUpdatedAtUtcMs
authCode='OPERATOR_AUTH_UNAVAILABLE';workspace:Refresh();deliver_actual()
assert(workspace.Rows==rows and #ui.LastRows==25 and workspace._T.viewMeta.dataUpdatedAtUtcMs==stamp)
assert(workspace._T.viewMeta.refreshState=='UNAVAILABLE')
authCode='OK';directory:OnEndPlay();workspace:ClearReadCache();ui:ClearRequests();db={};stores={};storedSummaries={}
install(3,false);accountFailures.PROF0002=1000004
workspace:RequestAccounts('');deliver_actual()
for i=1,10 do if serverReply.refreshState~='LOADING' then break end tick(3);workspace:RequestAccounts('');deliver_actual() end
assert(serverReply.refreshState=='PARTIAL' and serverReply.hasData and serverReply.generation==0 and not serverReply.dataUpdatedAtUtcMs)
assert(#workspace.Rows==2 and workspace._T.viewMeta.dataUpdatedAtUtcMs==0 and workspace._T.viewMeta.refreshState=='PARTIAL')
assert(not controls['PageHost/GridPage/Empty'].Enable and writes==0)
''')

    def test_warm_loading_keeps_successful_snapshot_navigable_without_raw_reread(self):
        self.h.lua.execute(r'''
first_page();local stamp=workspace._T.viewMeta.dataUpdatedAtUtcMs;local snapshot=workspace.SnapshotId
tick(30);workspace:RequestAccountsMode('','AUTO');deliver_actual()
assert(serverReply.refreshState=='LOADING' and serverReply.hasData and not serverReply.provisional)
local reads,enums,sums=accountReads,enumerations,summaryEnumerations
second_page()
assert(workspace._T.viewMeta.refreshState=='LOADING' and workspace._T.viewMeta.dataUpdatedAtUtcMs==stamp)
assert(workspace.SnapshotId==snapshot and #ui.LastRows==6)
assert(accountReads==reads and enumerations==enums and summaryEnumerations==sums and writes==0)
''')

    def test_actual_detail_failed_refresh_preserves_page_but_cached_next_page_is_navigable(self):
        self.h.lua.execute(r'''
install(1,true);detail.PolicyRules.OPS_PAGE_SIZE=25
_OperatorAccountReadAdapterLogic.SectionRows=function(_,read,section,cursor,size)
 if section~='equipment' then return {ok=true,code='OK',rows={read.summary},nextCursor='',enumerationComplete=true} end
 local rows={};local start=tonumber(cursor) or 1
 for i=start,math.min(31,start+size-1)do table.insert(rows,{id='EQ'..i,name='Equipment '..i,observedAtUtcMs=read.observedAtUtcMs})end
 local last=start+#rows-1
 return {ok=true,code='OK',rows=rows,nextCursor=last<31 and tostring(last+1) or '',enumerationComplete=last>=31}
end
_GameRequestBridgeFeatureLogic.RequestGetOperatorPlayerDetail=function(_,bridge,raw,id)
 detailCalls=detailCalls+1;detailRequest=_HttpService:JSONDecode(raw);detailId=id
 detailReply=detail:Get('operator',detailRequest)
end
function deliver_actual_detail()reply('GetOperatorPlayerDetail',detailId,detailReply,detailReply.ok,detailReply.code)end
workspace:OpenAccount('PROF0001');deliver_actual_detail()
workspace:SelectSection(4);deliver_actual_detail()
assert(workspace.PageId=='ACCOUNT_EQUIPMENT' and #workspace.Rows==25)
local snapshot=workspace.SnapshotId;local stamp=workspace._T.viewMeta.dataUpdatedAtUtcMs;local generation=workspace._T.viewMeta.generation
tick(30);accountFailures.PROF0001=1000004;workspace:Refresh();deliver_actual_detail()
assert(detailReply.refreshState=='STALE' and workspace.Rows[1].id=='EQ1')
local reads=accountReads
for i=1,5 do workspace:NextPage() end
deliver_actual_detail()
assert(not detailReply.ok and detailReply.hasData and detailReply.cacheHit)
assert(#workspace.Rows==6 and workspace.Rows[1].id=='EQ26')
assert(workspace.SnapshotId==snapshot and workspace._T.viewMeta.dataUpdatedAtUtcMs==stamp and workspace._T.viewMeta.generation==generation)
assert(workspace._T.viewMeta.refreshState=='STALE' and workspace._T.viewMeta.nativeCode==1000004)
assert(accountReads==reads and writes==0)
local rows=workspace.Rows;workspace:Refresh();deliver_actual_detail();assert(workspace.Rows==rows)
workspace:PreviousPage();assert(workspace.Rows[1].id=='EQ1' and workspace._T.viewRequestCursor=='')
workspace:NextPage();assert(workspace.Rows[1].id=='EQ26' and workspace._T.viewRequestCursor=='26')
''')


if __name__ == '__main__':
    unittest.main()
