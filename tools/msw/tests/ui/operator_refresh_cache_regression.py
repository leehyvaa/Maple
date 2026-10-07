"""Actual operator UI methods with isolated transport/time/UI ports; no Maker/live DB writes."""
import sys
import unittest
import csv
import unicodedata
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

    def test_display_seconds_are_separate_from_date_editor_and_localized_labels_fit_budget(self):
        self.h.lua.execute('admin.FormatDate=nil;admin.ParseDate=nil')
        self.h.load_class('OperationsAdminUILogic', {'FormatDate', 'ParseDate'})
        self.h.lua.execute(r'''
DateTime=setmetatable({}, {__call=function(_,value,format,day)
 if day then return {Elapsed=0} end
 if type(value)=='string' then
  assert(format=='yyyy-MM-dd HH:mm');return {Elapsed=32401000}
 end
 return {Elapsed=value,ToFormattedString=function(_,pattern)
  assert(value==32401000)
  if pattern=='yyyy-MM-dd HH:mm' then return '2026-10-08 12:34' end
  assert(pattern=='yyyy-MM-dd HH:mm:ss');return '2026-10-08 12:34:56'
 end}
end})
assert(admin:FormatDate(1000)=='2026-10-08 12:34')
assert(admin:ParseDate('2026-10-08 12:34')==1000)
assert(workspace:FormatReadTime(1000)=='2026-10-08 12:34:56')
workspace.PageId='ACCOUNTS';workspace.Rows={{profileCode='P',observedAtUtcMs=1000}}
workspace._T.viewMeta={hasData=true,dataUpdatedAtUtcMs=1000,refreshState='FRESH',cacheHit=true}
workspace:RenderDataFreshness()
assert(controls.DataFreshness.TextGUIRendererComponent.Text:find('12:34:56 KST',1,true))
''')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LocaleOperationsData.csv').open(encoding='utf-8-sig', newline='') as source:
            rows = {r['Key']: r for r in csv.DictReader(source)}
        prefix = 'ui.p2.admin2.workspace.'
        stamp = '2026-10-08 12:34:56 KST'
        for locale in ('ko', 'en', 'zh-cn', 'zh-tw', 'ja', 'es'):
            for state in ('loading', 'fresh', 'stale', 'partial', 'unavailable'):
                status = rows[prefix + 'data_state_' + state][locale]
                if state == 'fresh':
                    status = rows[prefix + 'data_cached'][locale]
                label = (rows[prefix + 'data_updated'][locale] % (stamp, status) + '\n'
                         + rows[prefix + 'data_summary_observed'][locale] % stamp)
                self.assertEqual(len(label.splitlines()), 2)
                # Conservative authored budget at BestFit MinSize18; native Maple glyph metrics remain Maker evidence.
                for line in label.splitlines():
                    width = sum(18 if unicodedata.east_asian_width(c) in ('W', 'F') else 9 for c in line)
                    self.assertLessEqual(width, 464, (locale, state, line, width))
            transient = rows['ui.p2.admin2.reset.reason_backup_transport_unavailable'][locale]
            disabled = rows['ui.p2.admin2.reset.reason_backup_transport_disabled'][locale]
            self.assertTrue(transient and transient != disabled)

    def test_cached_navigation_rejects_foreign_generation_snapshot_and_failed_empty_detail_page(self):
        self.h.lua.execute(r'''
load_good();workspace._T.viewMeta.generation=1
ui._T.listRefreshMode='REUSE';ui._T.listOwner=workspace:ReadOwner('PAGE:S1:26')
local p=list_payload(goodRows,1000);p.refreshState='STALE';p.cacheHit=true
assert(workspace:AcceptCachedListPage(p))
p.generation=2;assert(not workspace:AcceptCachedListPage(p))
p.generation=1;p.querySnapshotId='foreign';assert(not workspace:AcceptCachedListPage(p))
p.querySnapshotId='S1';ui._T.listRefreshMode='FORCE';assert(not workspace:AcceptCachedListPage(p))
ui._T.listRefreshMode='AUTO';assert(not workspace:AcceptCachedListPage(p))
workspace.ProfileCode='PROFILE01';workspace.PageId='ACCOUNT_EQUIPMENT';workspace.Section='equipment'
workspace.SnapshotId='D1';ui._T.detailRefreshMode='REUSE';ui._T.detailOwner=workspace:ReadOwner('26')
local d=detail_payload('equipment',1000);d.refreshState='STALE';d.cacheHit=true;d.rows={{id='EQ26'}}
assert(workspace:AcceptCachedDetailPage(d))
d.rows={};assert(not workspace:AcceptCachedDetailPage(d))
d.rows={{id='EQ26'}};d.generation=2;assert(not workspace:AcceptCachedDetailPage(d))
d.generation=1;d.snapshotId='foreign';assert(not workspace:AcceptCachedDetailPage(d))
d.snapshotId='D1';d.section='mail';assert(not workspace:AcceptCachedDetailPage(d))
d.section='equipment';ui._T.detailRefreshMode='FORCE';assert(not workspace:AcceptCachedDetailPage(d))
''')

    def test_display_copy_works_when_combined_wrapper_json_is_rejected_and_has_no_decode_dependency(self):
        self.h.lua.execute(r'''
load_good()
local key=workspace._T.viewReadKey
workspace.Rows[1].nested=setmetatable({enabled=false,count=0,items={}}, {__index=function()return nil end})
workspace.PageStack={workspace:CaptureGridPage()};workspace.ForwardPages={workspace:CaptureGridPage()}
local encode=_HttpService.JSONEncode;local rejected=0
_HttpService.JSONEncode=function(self,value)
 if type(value)=='table' and value.rows~=nil and value.meta~=nil then
  rejected=rejected+1;error('LEA3001 combined wrapper UnknownType (modeled native boundary)')
 end
 return encode(self,value)
end
_HttpService.JSONDecode=function()error('display copying must not decode JSON')end
workspace:SaveReadView()
local cached=workspace._T.readCache[key]
assert(cached.rows[1].nested.enabled==false and cached.rows[1].nested.count==0 and next(cached.rows[1].nested.items)==nil)
assert(getmetatable(cached.rows[1].nested)==nil,'proxy metatable escaped the plain display boundary')
workspace.Rows[1].nested.count=99;workspace._T.viewMeta.dataUpdatedAtUtcMs=9999
workspace.PageStack[1].rows[1].nested.count=88
assert(cached.rows[1].nested.count==0 and cached.meta.dataUpdatedAtUtcMs==1000)
assert(cached.stack[1].rows[1].nested.count==0)
workspace._T.viewReadKey='';workspace._T.viewMeta=nil
workspace:PrepareReadView(key)
assert(workspace.Rows[1].nested.count==0 and workspace._T.viewMeta.dataUpdatedAtUtcMs==1000)
workspace.Rows[1].nested.count=77;workspace._T.viewMeta.dataUpdatedAtUtcMs=7777
assert(cached.rows[1].nested.count==0 and cached.meta.dataUpdatedAtUtcMs==1000)
workspace:RestoreGridPage(workspace.PageStack[1])
assert(rejected==0 and workspace.Rows[1].nested.count==0)
''')

    def test_local_history_capture_and_restore_never_alias_rows_metadata_or_siblings(self):
        self.h.lua.execute(r'''
load_good();workspace.Rows[1].nested={flags={visible=false},count=0,items={}}
local shared=workspace.Rows[1].nested;workspace.Rows[2].nested=shared
local page=workspace:CaptureGridPage()
workspace.Rows[1].nested.count=99;workspace._T.viewMeta.dataUpdatedAtUtcMs=9999
assert(page.rows[1].nested.count==0 and page.meta.dataUpdatedAtUtcMs==1000)
assert(page.rows[1].nested~=page.rows[2].nested,'shared input branches escaped as mutable copy aliases')
workspace:RestoreGridPage(page)
workspace.Rows[1].nested.count=77;workspace._T.viewMeta.dataUpdatedAtUtcMs=7777
assert(page.rows[1].nested.count==0 and page.meta.dataUpdatedAtUtcMs==1000)
assert(workspace.Rows[2].nested.count==0)
assert(workspace._T.viewRequestCursor==page.requestCursor and workspace.SnapshotId==page.snapshotId)
''')

    def test_plain_copy_rejects_unsupported_cycles_limits_and_failed_save_never_publishes(self):
        self.h.lua.execute(r'''
load_good();local copy=_OperatorWorkspaceViewSupportLogic.CopyDisplayTable
local support=_OperatorWorkspaceViewSupportLogic
local source={zero=0,disabled=false,empty={},array={{at=1000},{at=2000}},[0]='zero-key'}
local encoded=_HttpService.JSONEncode;local decoded=_HttpService.JSONDecode
_HttpService.JSONEncode=function()error('no JSON encode during DTO copy')end
_HttpService.JSONDecode=function()error('no JSON decode during DTO copy')end
local cloned=support:CopyDisplayTable(source)
assert(cloned.zero==0 and cloned.disabled==false and next(cloned.empty)==nil and cloned[0]=='zero-key')
assert(cloned.array[2].at==2000 and cloned.array~=source.array)
local cyclic={};cyclic.self=cyclic
local deep={};local tail=deep;for i=1,18 do tail.child={};tail=tail.child end
local large={};for i=1,50001 do large[i]=i end
for _,bad in ipairs({{callback=function()end},cyclic,deep,large,{value=math.huge},{value=0/0},{[{}]='bad-key'}})do
 local ok,message=pcall(function()support:CopyDisplayTable(bad)end)
 assert(not ok and tostring(message):find('DISPLAY_COPY',1,true),'unsupported DTO silently dropped or shared')
end
-- A cache copy must be complete before its row/history/order becomes visible.
local key=workspace._T.viewReadKey;local old=workspace._T.readCache[key];local count=#workspace._T.readCacheOrder
workspace.Rows[1].callback=function()end
local ok=pcall(function()workspace:SaveReadView()end)
assert(not ok and workspace._T.readCache[key]==old and #workspace._T.readCacheOrder==count)
workspace._T.viewReadKey='new-key'
ok=pcall(function()workspace:SaveReadView()end)
assert(not ok and workspace._T.readCache['new-key']==nil and #workspace._T.readCacheOrder==count)
_HttpService.JSONEncode=encoded;_HttpService.JSONDecode=decoded
''')

    def test_request_owner_and_retry_payload_copies_detach_from_mutable_request_inputs(self):
        self.h.lua.execute(r'''
local owner=workspace:ReadOwner('PAGE:S1:26')
local filters={{field='gold',value='1',operator='gte'}}
ui:RequestDirectoryForView('name','','PAGE:S1:26',filters,'profileCode','asc',workspace.VisitId,'REUSE',owner)
local owned=ui._T.listOwner;local saved=ui._T.listRequestPayload
owner.cursor='foreign';owner.queryKey='other';filters[1].value='99'
assert(owned.cursor=='PAGE:S1:26' and owned.queryKey==workspace:CurrentReadKey())
assert(saved.filters[1].value=='1' and listRequest.filters[1].value=='1')
ui:ClearRequests()
workspace.ProfileCode='PROFILE01';workspace.PageId='ACCOUNT_EQUIPMENT';workspace.Section='equipment'
local detailOwner=workspace:ReadOwner('')
ui:RequestDetailForView('PROFILE01','equipment','',workspace.VisitId,workspace.PageId,'REUSE',detailOwner)
detailOwner.profileCode='foreign';detailOwner.cursor='foreign'
assert(ui._T.detailOwner.profileCode=='PROFILE01' and ui._T.detailOwner.cursor=='')
''')

    def test_end_play_evicts_plain_display_copies_and_read_correlations(self):
        self.h.lua.execute(r'''
load_good();assert(next(workspace._T.readCache)~=nil)
workspace:RequestAccounts('');assert(ui.ListRequestId~='')
_OperatorWorkspaceViewSupportLogic:Control('PageHost/AssetPage/Grid').GridViewComponent={OnRefresh=function()end,OnClear=function()end}
workspace:OnEndPlay();ui:OnEndPlay()
assert(next(workspace._T.readCache)==nil and #workspace._T.readCacheOrder==0 and #workspace.Rows==0)
assert(workspace._T.viewMeta==nil and ui.ListRequestId=='' and ui.DetailRequestId=='' and #ui.LastRows==0)
''')


if __name__ == '__main__':
    unittest.main()
