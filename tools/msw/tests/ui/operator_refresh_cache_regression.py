"""Actual operator UI methods with isolated transport/time/UI ports; no Maker/live DB writes."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/ui'))
import operator_workspace_regression as existing


class OperatorRefreshCacheTests(unittest.TestCase):
    def setUp(self):
        fixture = existing.OperatorWorkspaceTests()
        fixture.setUp()
        self.h = fixture.h
        self.h.lua.execute(r'''
install(1, 'normal')
_UIScreenStateLogic.CurrentScreen='OPERATIONS_ADMIN'
ui:ClearRequests()
actorKey='operator-1'
workspace.AdminContext.ActorKey=function()return actorKey end
workspace.AdminContext.ReadVisible=function()return admin.ScreenRoot.Enable end
ui.Context.ScreenEnabled=function()return admin.ScreenRoot.Enable and _UIScreenStateLogic.CurrentScreen=='OPERATIONS_ADMIN' end
ui.Context.AcceptReadOwner=function(owner)return workspace:AcceptReadOwner(owner) end
ui.Context.ReadComplete=function(payload,ok)return workspace:ReadComplete(payload,ok) end
listCalls,detailCalls=0,0
_GameRequestBridgeFeatureLogic.RequestListOperatorPlayers=function(_,bridge,raw,id)
 listCalls=listCalls+1; listRequest=_HttpService:JSONDecode(raw); listId=id
end
_GameRequestBridgeFeatureLogic.RequestGetOperatorPlayerDetail=function(_,bridge,raw,id)
 detailCalls=detailCalls+1; detailRequest=_HttpService:JSONDecode(raw); detailId=id
end
function reply(action,id,payload,ok,code)
 local e={Topic='REQUEST_RESULT',Action=action,PayloadJson=_HttpService:JSONEncode({
  ok=ok~=false,code=code or 'OK',clientActionId=id,payloadJson=payload and _HttpService:JSONEncode(payload) or ''})}
 if action=='ListOperatorPlayers' then ui:OnPlayerList(e) else ui:OnPlayerDetail(e) end
end
function list_payload(rows,stamp,snapshot)
 return {rows=rows,querySnapshotId=snapshot or 'S1',nextCursor='PAGE:S1:26',generation=1,
 refreshState='FRESH',hasData=true,dataUpdatedAtUtcMs=stamp,lastAttemptAtUtcMs=stamp,
 retryAfterSeconds=0,cacheHit=false,coverage={state='SCAN_COMPLETE',readFailures=0,enumerationComplete=true},exactResult=true}
end
goodRows={{profileCode='PROFILE01',expeditionName='One',observedAtUtcMs=800},
 {profileCode='PROFILE02',expeditionName='Two',observedAtUtcMs=700},
 {profileCode='PROFILE03',expeditionName='Three',observedAtUtcMs=900}}
function load_good()
 workspace:RequestAccounts('')
 reply('ListOperatorPlayers',listId,list_payload(goodRows,1000),true)
 assert(#workspace.Rows==3 and workspace._T.viewMeta.dataUpdatedAtUtcMs==1000)
end
function detail_payload(section,stamp,snapshot)
 return {targetProfileCode='PROFILE01',section=section,snapshotId=snapshot or 'D1',rows={},
  refreshState='FRESH',hasData=true,dataUpdatedAtUtcMs=stamp,observedAtUtcMs=stamp-100,
  generation=1,lastAttemptAtUtcMs=stamp,cacheHit=false,enumerationComplete=true}
end
''')

    def test_partial_and_all_failure_preserve_rows_time_cursor_and_header(self):
        self.h.lua.execute(r'''
load_good(); local rows=workspace.Rows; local cursor=workspace.Cursor
local header=controls.DataFreshness.TextGUIRendererComponent.Text
assert(header:find('1000') and header:find('700'), 'summary publication and oldest account observation must differ')
workspace:Refresh(); assert(listRequest.refreshMode=='FORCE')
local partial=list_payload({goodRows[1],goodRows[2]},2000,'S2')
partial.refreshState='PARTIAL';partial.coverage.readFailures=1
reply('ListOperatorPlayers',listId,partial,false,'ACCOUNT_READ_FAILED')
assert(workspace.Rows==rows and #workspace.Rows==3 and workspace.Cursor==cursor)
assert(#ui.LastRows==3, 'failed/partial transport metadata cannot overwrite the legacy public cache either')
assert(workspace._T.viewMeta.dataUpdatedAtUtcMs==1000 and workspace._T.viewMeta.generation==1)
assert(workspace._T.viewMeta.lastAttemptAtUtcMs==2000 and workspace._T.viewMeta.refreshState=='PARTIAL')
workspace:Refresh();reply('ListOperatorPlayers',listId,nil,false,'ACCOUNT_READ_FAILED')
assert(workspace.Rows==rows and workspace._T.viewMeta.dataUpdatedAtUtcMs==1000 and workspace.Cursor==cursor)
assert(workspace._T.viewMeta.refreshState=='STALE')
local retained=controls.DataFreshness.TextGUIRendererComponent.Text
_OperatorWorkspaceViewSupportLogic:SetText('StatusText','unrelated operation')
assert(controls.DataFreshness.TextGUIRendererComponent.Text==retained)
''')

    def test_first_partial_is_incomplete_and_complete_empty_is_a_real_result(self):
        self.h.lua.execute(r'''
workspace:RequestAccounts('')
local partial=list_payload({goodRows[1]},999)
partial.hasData=false;partial.refreshState='PARTIAL';partial.coverage.readFailures=2
reply('ListOperatorPlayers',listId,partial,false,'ACCOUNT_READ_FAILED')
assert(#workspace.Rows==1 and workspace._T.viewMeta.hasData==false)
assert(workspace._T.viewMeta.dataUpdatedAtUtcMs==0 and workspace._T.viewMeta.refreshState=='PARTIAL')
workspace:Refresh();local empty=list_payload({},2000,'S2');empty.nextCursor=''
reply('ListOperatorPlayers',listId,empty,true)
assert(#workspace.Rows==0 and workspace._T.viewMeta.hasData and workspace._T.viewMeta.dataUpdatedAtUtcMs==2000)
assert(controls['PageHost/GridPage/Empty'].Enable)
''')

    def test_first_load_failure_is_not_a_successful_empty_result(self):
        self.h.lua.execute(r'''
workspace:RequestAccounts('')
reply('ListOperatorPlayers',listId,nil,false,'ACCOUNT_READ_FAILED')
assert(#workspace.Rows==0 and not workspace._T.viewMeta.hasData)
assert(not controls['PageHost/GridPage/Empty'].Enable and workspace._T.viewMeta.refreshState=='UNAVAILABLE')
''')

    def test_modal_reset_retains_physical_inflight_and_manual_force_is_queued_once(self):
        self.h.lua.execute(r'''
workspace:RequestAccounts('');local first=listId
workspace:Refresh();workspace:Refresh();assert(listCalls==1)
reply('ListOperatorPlayers',first,list_payload(goodRows,1000),true)
workspace:OnUpdate(0);assert(listCalls==2 and listRequest.refreshMode=='FORCE')
local pending=listId
ui:ResetSession();workspace:Invalidate()
workspace:Enter();assert(ui.ListRequestId==pending and listCalls==2)
reply('ListOperatorPlayers',pending,list_payload(goodRows,3000),true)
assert(#workspace.Rows==3 and workspace._T.viewMeta.dataUpdatedAtUtcMs==1000)
workspace:OnUpdate(0);assert(listCalls==3 and listRequest.refreshMode=='REUSE')
''')

    def test_old_metadata_free_partial_never_overwrites_success_or_invents_time(self):
        self.h.lua.execute(r'''
load_good();local rows=workspace.Rows
workspace:Refresh()
reply('ListOperatorPlayers',listId,{rows={},querySnapshotId='old',coverage={state='SCAN_COMPLETE',readFailures=3}},true)
assert(workspace.Rows==rows and workspace._T.viewMeta.refreshState=='PARTIAL')
assert(workspace._T.viewMeta.dataUpdatedAtUtcMs==1000)
workspace:NavigatePage('TOOLS');workspace.SearchText='old-contract'
workspace:NavigatePage('ACCOUNTS');workspace:RequestAccounts('')
reply('ListOperatorPlayers',listId,{rows={goodRows[1]},querySnapshotId='old2',coverage={readFailures=0}},true)
assert(#workspace.Rows==1 and workspace._T.viewMeta.dataUpdatedAtUtcMs==0)
''')

    def test_navigation_restores_exact_view_and_session_actor_eviction_is_bounded(self):
        self.h.lua.execute(r'''
load_good();workspace.RowOffset=1
workspace:NavigatePage('TOOLS');assert(#workspace.Rows==0)
workspace:NavigatePage('ACCOUNTS');workspace:RequestAccounts('')
assert(#workspace.Rows==3 and workspace.RowOffset==1 and workspace._T.viewMeta.dataUpdatedAtUtcMs==1000)
assert(listRequest.refreshMode=='REUSE')
reply('ListOperatorPlayers',listId,list_payload(goodRows,1000),true)
assert(workspace.RowOffset==1)
for i=1,15 do
 workspace.SearchText='query-'..i;workspace:RequestAccounts('')
 reply('ListOperatorPlayers',listId,list_payload({goodRows[1]},1000+i,'S'..i),true)
end
assert(#workspace._T.readCacheOrder==workspace.ReadCacheLimit)
actorKey='operator-2';workspace:RequestAccounts('')
assert(#workspace.Rows==0 and next(workspace._T.readCache)==nil)
workspace:ClearReadCache();assert(next(workspace._T.readCache)==nil and #workspace.Rows==0)
''')

    def test_auto_cadence_hidden_nonread_pages_and_inflight_do_not_poll(self):
        self.h.lua.execute(r'''
load_good();local calls=listCalls
workspace:OnUpdate(29);assert(listCalls==calls)
workspace:OnUpdate(1);assert(listCalls==calls+1 and listRequest.refreshMode=='AUTO')
workspace:OnUpdate(90);assert(listCalls==calls+1,'no overlapping/catch-up reads')
reply('ListOperatorPlayers',listId,list_payload(goodRows,1000),true)
_UIScreenStateLogic.CurrentScreen='PRODUCT_HOME';workspace:OnUpdate(90);assert(listCalls==calls+1)
_UIScreenStateLogic.CurrentScreen='OPERATIONS_ADMIN'
admin.ScreenRoot.Enable=false;workspace:OnUpdate(90);assert(listCalls==calls+1)
admin.ScreenRoot.Enable=true
for _,page in ipairs({'TOOLS','NOTICE_EDIT','COMPENSATION_REVIEW','AUDIT','CASE_LIST','BULK_JOBS','ACCOUNT_EXPORT'}) do
 workspace.PageId=page;workspace:OnUpdate(90)
end
assert(listCalls==calls+1 and detailCalls==0)
''')

    def test_pending_old_query_and_visit_are_rejected_before_cache_fields_change(self):
        self.h.lua.execute(r'''
workspace:RequestAccounts('');local abandoned=listId
workspace.SearchText='different';workspace:RequestAccounts('')
assert(listCalls==1 and workspace._T.desiredRead~=nil)
reply('ListOperatorPlayers',abandoned,list_payload(goodRows,9000),true)
assert(#workspace.Rows==0 and #ui.LastRows==0 and workspace._T.viewMeta==nil)
workspace:OnUpdate(0);assert(listCalls==2 and listRequest.refreshMode=='REUSE')
local old=listId;workspace:NavigatePage('TOOLS');workspace:NavigatePage('ACCOUNTS');workspace:RequestAccounts('')
reply('ListOperatorPlayers',old,list_payload(goodRows,9999),true)
assert(#workspace.Rows==0)
workspace:OnUpdate(0);assert(listCalls==3)
''')

    def test_force_detail_uses_new_read_ordinary_sections_reuse_and_failures_retain(self):
        self.h.lua.execute(r'''
workspace:OpenAccount('PROFILE01');assert(detailRequest.refreshMode=='REUSE')
reply('GetOperatorPlayerDetail',detailId,detail_payload('summary',1000),true)
workspace:SelectSection(2)
assert(detailRequest.refreshMode=='REUSE' and detailRequest.snapshotId=='D1')
local p=detail_payload('characters',1000);p.rows={{id='char1',name='member'}}
reply('GetOperatorPlayerDetail',detailId,p,true)
local rows=workspace.Rows;local snapshot=workspace.SnapshotId
workspace:Refresh()
assert(detailRequest.refreshMode=='FORCE' and detailRequest.cursor=='' and detailRequest.snapshotId=='')
assert(workspace.Rows==rows)
reply('GetOperatorPlayerDetail',detailId,{targetProfileCode='PROFILE01',section='characters',
 refreshState='STALE',hasData=true,dataUpdatedAtUtcMs=1000,lastAttemptAtUtcMs=2000,
 snapshotId='D1',rows={},retryAfterSeconds=40},false,'ACCOUNT_READ_FAILED')
assert(workspace.Rows==rows and workspace.SnapshotId==snapshot and workspace._T.viewMeta.dataUpdatedAtUtcMs==1000)
local calls=detailCalls;workspace:OnUpdate(30);assert(detailCalls==calls)
workspace:OnUpdate(10);assert(detailCalls==calls+1 and detailRequest.refreshMode=='AUTO')
''')

    def test_detail_snapshot_expiry_keeps_display_and_retries_only_once(self):
        self.h.lua.execute(r'''
workspace:OpenAccount('PROFILE01');local p=detail_payload('summary',1000)
p.rows={{profileCode='PROFILE01',expeditionName='One'}}
reply('GetOperatorPlayerDetail',detailId,p,true);local rows=workspace.Rows
workspace:RequestSection('summary','')
reply('GetOperatorPlayerDetail',detailId,nil,false,'SNAPSHOT_EXPIRED')
assert(workspace.Rows==rows and detailCalls==3 and detailRequest.refreshMode=='REUSE')
reply('GetOperatorPlayerDetail',detailId,nil,false,'SNAPSHOT_EXPIRED')
assert(detailCalls==3 and workspace.Rows==rows and workspace._T.viewMeta.refreshState=='STALE')
''')

    def test_revocation_clears_protected_data_unavailable_keeps_it_and_no_diagnostic_cache(self):
        self.h.lua.execute(r'''
load_good();workspace:Refresh()
reply('ListOperatorPlayers',listId,nil,false,'OPERATOR_AUTH_UNAVAILABLE')
assert(#workspace.Rows==3 and next(workspace._T.readCache)~=nil)
workspace:Refresh();reply('ListOperatorPlayers',listId,nil,false,'OPERATOR_FORBIDDEN')
assert(#workspace.Rows==0 and next(workspace._T.readCache)==nil and workspace._T.previewId=='')
workspace.PageId='ACCOUNT_OVERVIEW';workspace.Section='diagnostic'
assert(workspace:CurrentReadKey()=='')
''')


if __name__ == '__main__':
    unittest.main()
