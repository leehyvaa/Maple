"""Actual admin authorization/audit rendering; isolated UI/native ports, no live writes."""
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
from mlua_test_harness import create_harness
from operator_ui_fixture import bind_handlers
import operator_workspace_regression as workspace_fixture
import operator_audit_snapshot_failure_regression as audit_server_fixture


class OperatorAdminAuditStatusTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('OperationsAdminUILogic', {'AuthorizationUnavailable','SelectTab','OnUpdate','OnEndPlay','ApplyAdminSnapshot'})
        self.h.load_class('OperatorWorkspaceViewSupportLogic', {'CopyDisplayTable'})
        bind_handlers(self.h,'OperationsAdminUILogic')
        self.h.lua.execute(r'''
v=_OperationsAdminUILogic
v.ScreenRoot={Enable=false};v.StatusText={Text=''};v.AccountDetail={Text='',Entity={Enable=true}}
v.PolicyRules={OPS_UI_ACCOUNT_TIMEOUT_SECONDS=10};v.GetBridge=function()return {}end
v.Copy=function(_,key)return key end
v.FormatDate=function(_,stamp)return tostring(stamp)end
v.ConfigureForm=function()end;v.NewEntry=function()end
v.SelectRow=function(self,index)self.SelectedIndex=index end
v.GridRecyclerEntity={RecycleScrollView={SetTotalCount=function(_,n)gridCount=n end}}
v.AccountTab={Entity={Enable=false,TextGUIRendererComponent={}}}
for _,name in ipairs({'AccountTab','EventTab','MessageTab','FlagTab','MailTab','AuditTab','SupportInboxButton','OpenCommandButton','ApplyButton','DeleteButton','ConfirmButton','CancelButton'})do
 v[name]={Entity={Enable=false,TextGUIRendererComponent={},DisconnectEvent=function()end}}
end
for _,name in ipairs({'AccountTabSelected','EventTabSelected','MessageTabSelected','FlagTabSelected','MailTabSelected','AuditTabSelected'})do v[name]={Enable=false} end
controls={};v.Control=function(_,path)controls[path]=controls[path] or {Enable=false,DisconnectEvent=function()end};return controls[path]end
actor='operator';_UserService.LocalPlayer={PlayerComponent={UserId=actor}}
_FeatureClientLogic={AdminAuthorized=true}
_PresentationCopyCatalogLogic={Text=function(_,key)return key end}
local copyDisplay=_OperatorWorkspaceViewSupportLogic.CopyDisplayTable
_OperatorWorkspaceViewSupportLogic={CopyDisplayTable=copyDisplay,SetOwnRole=function(_,role)currentRole=role end,
 SetOwnRoleState=function(_,state)roleState=state end,SetText=function(_,path,text)controls[path]=text end}
entered,requests,evictions,navigated=0,0,0,0
_OperatorWorkspaceUILogic={PageId='ACCOUNTS',Enter=function()entered=entered+1 end,
 RevokeReadAccess=function()evictions=evictions+1 end}
_OperatorPlayerManagementUILogic={HideTable=function()end}
_GameRequestBridgeFeatureLogic={RequestGetOperatorCommands=function()requests=requests+1 end}
_UIScreenStateLogic={Navigate=function()navigated=navigated+1 end}
_UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,_,_,raw)return _HttpService:JSONDecode(raw)end,
 DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw)end}
function candidates(inspect)return inspect==false and {{keyword='help'}} or {{keyword='accountinspect'},{keyword='help'}} end
function admin_snapshot(state,rows)
 return {auditState=state,auditErrorCode=state=='UNAVAILABLE' and 'AUDIT_UNAVAILABLE' or nil,
  audit=rows,events={},flags={},messages={},campaigns={},ownRole={verified=true,roles={'OPERATIONS'}}}
end
function deliver(admin,inspect,ok,code,id)
 v.AuthorizationRequestId='current-auth';v.AuthorizationRequestAge=2
 v:OnAuthorizationResult({Topic='REQUEST_RESULT',Action='GetOperatorCommands',PayloadJson=_HttpService:JSONEncode({
  clientActionId=id or 'current-auth',ok=ok~=false,code=code or 'OK',
  payloadJson=admin and _HttpService:JSONEncode({admin=admin,candidates=candidates(inspect)}) or ''})})
end
goodAudit={{atUtcMs=123456,action='READ',target='protected',ok=true,code='OK'}}
''')

    def test_verified_capabilities_open_menu_when_first_audit_load_fails_without_empty_success(self):
        self.h.lua.execute(r'''
deliver(admin_snapshot('UNAVAILABLE'))
assert(v.ScreenRoot.Enable and v.CanInspectAccount and entered==1)
assert(not v._T.authUnavailable and v.AuthorizationRetryDelay==0 and v.AuthorizationRetryCount==0)
assert(v.AdminSnapshot.audit==nil and v.AdminSnapshot.auditState=='UNAVAILABLE')
assert(v.StatusText.Text=='audit_history_unavailable')
v:SelectTab('AUDIT')
assert(#v.GridRows==0 and gridCount==0 and v.StatusText.Text=='audit_history_unavailable')
v:OnUpdate(60);assert(requests==0,'audit-only failure added auth polling')
''')

    def test_prior_successful_history_keeps_original_rows_and_time_under_same_verified_scope(self):
        self.h.lua.execute(r'''
deliver(admin_snapshot('FRESH',goodAudit));v:SelectTab('AUDIT')
assert(#v.GridRows==1 and v.GridRows[1].detail:find('123456',1,true))
v.SnapshotRefresh=true;deliver(admin_snapshot('UNAVAILABLE'))
assert(v.AdminSnapshot.audit==nil,'failed server history must stay omitted')
v:SelectTab('AUDIT')
assert(#v.GridRows==1 and v.GridRows[1].detail:find('123456',1,true))
assert(v.StatusText.Text=='audit_history_retained' and v.CanInspectAccount)
assert(v.AuthorizationRetryDelay==0 and not v._T.authUnavailable)
''')

    def test_actor_and_permission_scope_changes_do_not_retain_protected_history(self):
        self.h.lua.execute(r'''
deliver(admin_snapshot('FRESH',goodAudit))
_UserService.LocalPlayer.PlayerComponent.UserId='another-operator'
deliver(admin_snapshot('UNAVAILABLE'));v:SelectTab('AUDIT')
assert(#v.GridRows==0 and v.StatusText.Text=='audit_history_unavailable')
deliver(admin_snapshot('FRESH',goodAudit))
deliver(admin_snapshot('UNAVAILABLE'),false);v:SelectTab('AUDIT')
assert(#v.GridRows==0 and not v.CanInspectAccount and evictions==1)
assert(v.StatusText.Text=='audit_history_unavailable')
''')

    def test_authority_unavailable_and_confirmed_denial_are_not_upgraded_by_audit_metadata(self):
        self.h.lua.execute(r'''
deliver(admin_snapshot('UNAVAILABLE'),true,false,'OPERATOR_AUTH_UNAVAILABLE')
assert(not v.CanInspectAccount and v._T.authUnavailable)
deliver(admin_snapshot('FRESH',goodAudit));v:SelectTab('AUDIT')
deliver(nil,true,false,'OPERATOR_AUTH_UNAVAILABLE')
assert(v._T.authUnavailable and evictions==0 and #v.GridRows==1)
deliver(nil,true,false,'OPERATOR_FORBIDDEN')
assert(navigated==1 and evictions==1 and not _FeatureClientLogic.AdminAuthorized)
assert(v.AdminSnapshot.audit==nil and #v.GridRows==0 and v._T.adminAuditRows==nil)
''')

    def test_legacy_success_and_empty_history_keep_existing_behavior(self):
        self.h.lua.execute(r'''
local old=admin_snapshot(nil,goodAudit);deliver(old);v:SelectTab('AUDIT')
assert(#v.GridRows==1 and v.GridRows[1].detail:find('123456',1,true))
deliver(admin_snapshot('FRESH',{}));v:SelectTab('AUDIT')
assert(#v.GridRows==0 and v.StatusText.Text=='empty_AUDIT')
deliver(admin_snapshot(nil,{}));v:SelectTab('AUDIT')
assert(#v.GridRows==0 and v.StatusText.Text=='empty_AUDIT')
''')

    def test_late_authorization_response_cannot_replace_history_or_authorize(self):
        self.h.lua.execute(r'''
deliver(admin_snapshot('FRESH',goodAudit));local previous=v.AdminSnapshot
deliver(admin_snapshot('UNAVAILABLE'),false,true,'OK','abandoned-auth')
assert(v.AdminSnapshot==previous and v.CanInspectAccount and v.AuthorizationRequestId=='current-auth')
''')

    def test_end_play_discards_retained_history(self):
        self.h.lua.execute(r'''
deliver(admin_snapshot('FRESH',goodAudit));v:SelectTab('AUDIT')
v:OnEndPlay()
assert(v.AdminSnapshot.audit==nil and v._T.adminAuditRows==nil and v._T.adminAuditScope=='')
assert(#v.GridRows==0 and gridCount==0)
''')

    def test_modern_audit_read_stays_independent_and_first_failure_is_not_empty_success(self):
        fixture=workspace_fixture.OperatorWorkspaceTests();fixture.setUp()
        fixture.h.lua.execute(r'''
install(1,'normal');workspace:NavigatePage('AUDIT')
auditCalls=0
_GameRequestBridgeFeatureLogic.RequestListOperatorAudit=function()auditCalls=auditCalls+1 end
workspace:RequestAudit('');assert(auditCalls==1 and not controls['PageHost/GridPage/Empty'].Enable)
ui.AuditRequestId='';workspace:ApplyAudit(nil,false,'AUDIT_UNAVAILABLE')
assert(#workspace.Rows==0 and not controls['PageHost/GridPage/Empty'].Enable)
assert(controls['PageHost/GridPage/Coverage'].TextGUIRendererComponent.Text==_PresentationCopyCatalogLogic:Text('ui.p2.admin2.audit_history_unavailable'))
local rows={{operationId='old-audit',atUtcMs=123456}}
workspace:ApplyAudit({rows=rows,nextCursor='',enumerationComplete=true},true,'OK')
workspace:ApplyAudit(nil,false,'AUDIT_UNAVAILABLE')
assert(workspace.Rows==rows and workspace.Rows[1].atUtcMs==123456)
workspace:OnUpdate(90);assert(auditCalls==1,'audit added periodic polling')
workspace:ApplyAudit({rows={},nextCursor='',enumerationComplete=true},true,'OK')
assert(#workspace.Rows==0 and controls['PageHost/GridPage/Empty'].Enable,'confirmed empty audit must remain normal empty')
''')

    def test_actual_audit_menu_and_version2_wire_reach_client_without_blocking_verified_reads(self):
        original=audit_server_fixture.create_harness
        try:
            audit_server_fixture.create_harness=lambda:self.h
            server=audit_server_fixture.OperatorAuditSnapshotFailureTests();server.setUp()
        finally:
            audit_server_fixture.create_harness=original
        self.h.lua.globals()._OperatorCommandLogic.BuildCandidateRows=None
        self.h.load_class('OperatorCommandLogic', {'BuildCandidateRows'})
        self.h.load_class('GameRequestBridgeOperatorLogic', {'GetCommands'})
        self.h.load_class('GameRequestBridgeSupportLogic', {'JsonNumber','JsonString','JsonBoolean','JsonStringArray'})
        self.h.lua.execute(r'''
Environment.IsMakerPlay=function()return true end
_OperatorCatalogLogic={EnsureLoaded=function()return true end,Commands={
 accountinspect={enabled=true,isPublishedBuildAllowed=true,requiredCapability='ACCOUNT_READ',aliases={}},
 forbidden={enabled=true,isPublishedBuildAllowed=true,requiredCapability='ACCOUNT_RESET',aliases={}}}}
_OperatorAuthorizationLogic.ProjectOwnRoles=function()return {verified=true,roles={'READ'}}end
_GameRequestBridgeSupportLogic.AuthorizeRead=function()return 'OK'end
local bridge={SendTrackedResult=function(_,action,ok,code,message,payload,version,id,user)
 assert(action=='GetOperatorCommands' and version==2 and user=='operator')
 actualWire=_HttpService:JSONDecode(payload)
 v:OnAuthorizationResult({Topic='REQUEST_RESULT',Action=action,PayloadJson=_HttpService:JSONEncode({
  ok=ok,code=code,version=version,clientActionId=id,payloadJson=payload})})
end}
function actual_authorize()
 v.AuthorizationRequestId='wire-auth'
 _GameRequestBridgeOperatorLogic:GetCommands(bridge,'operator','','wire-auth')
end
failures['day:0']=true;actual_authorize()
assert(actualWire.admin.audit==nil and actualWire.admin.auditState=='UNAVAILABLE' and actualWire.admin.auditErrorCode=='AUDIT_UNAVAILABLE')
assert(v.CanInspectAccount and v.ScreenRoot.Enable and not v._T.authUnavailable and v.AuthorizationRetryDelay==0)
assert(#actualWire.candidates==1 and actualWire.candidates[1].keyword=='accountinspect')
v:SelectTab('AUDIT');assert(#v.GridRows==0 and v.StatusText.Text=='audit_history_unavailable')
failures={};actual_authorize();v:SelectTab('AUDIT')
assert(#v.GridRows==3 and v.GridRows[1].detail:find('86401000',1,true))
failures['day:0']=true;v.SnapshotRefresh=true;actual_authorize();v:SelectTab('AUDIT')
assert(v.AdminSnapshot.audit==nil and #v.GridRows==3 and v.StatusText.Text=='audit_history_retained')
assert(v.GridRows[1].detail:find('86401000',1,true) and not v._T.authUnavailable and writes==0)
-- Current authority can disappear while historical audit reads yield: no protected wire publication is allowed.
local get=_SharedStorageLogic.Get;local allowed=true
_SharedStorageLogic.Get=function(...)local result=get(...);allowed=false;return result end
_OperatorAuthorizationLogic.ResolveCapability=function()return {ok=allowed,code=allowed and 'OK' or 'FORBIDDEN',entry=allowed and entry or nil}end
actual_authorize()
assert(actualWire.admin==nil and not _FeatureClientLogic.AdminAuthorized and #v.GridRows==0 and writes==0)
''')

    def test_audit_history_copy_uses_no_json_roundtrip_or_mutable_row_alias(self):
        self.h.lua.execute(r'''
local encode=_HttpService.JSONEncode
_HttpService.JSONEncode=function(self,value)
 if type(value)=='table' and type(value[1])=='table' and value[1].atUtcMs~=nil then error('native-wrapper audit copy rejected') end
 return encode(self,value)
end
local current=admin_snapshot('FRESH',goodAudit)
v:ApplyAdminSnapshot(current,candidates())
current.audit[1].atUtcMs=9999
assert(v._T.adminAuditRows[1].atUtcMs==123456 and v._T.adminAuditRows[1].ok==true)
v:ApplyAdminSnapshot(admin_snapshot('UNAVAILABLE'),candidates());v:SelectTab('AUDIT')
assert(v.GridRows[1].detail:find('123456',1,true) and v.StatusText.Text=='audit_history_retained')
''')


if __name__=='__main__':unittest.main()
