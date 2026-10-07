"""Transient operator reads retain UI; only confirmed denial navigates away."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
from mlua_test_harness import create_harness
from operator_ui_fixture import bind_handlers
h=create_harness()
h.load_class('OperationsAdminUILogic', {'AuthorizationUnavailable','OnUpdate','RefreshSnapshot','GetPolicy','ClearAdminAudit'})
h.load_class('OperatorWorkspaceViewSupportLogic', {'RenderOwnRole','SetOwnRole','SetOwnRoleState'})
bind_handlers(h,'OperationsAdminUILogic')
h.lua.execute(r'''
v=_OperationsAdminUILogic
v.ScreenRoot={Enable=true}; v.StatusText={Text=''}
v.PolicyRules={OPS_UI_ACCOUNT_TIMEOUT_SECONDS=10}
v.AccountRequestId=''; v.GetBridge=function()return {}end
v.Copy=function(_,key)return key end
_FeatureClientLogic={AdminAuthorized=true}
entered, requests, navigated, controls = 0,0,{},{}
_PresentationCopyCatalogLogic={Text=function(_,key)return key end}
_OperatorWorkspaceViewSupportLogic.SetText=function(_,path,value)controls[path]=value end
local cacheEvictions=0
_OperatorWorkspaceUILogic={PageId='OPS_CONNECTION',Enter=function()entered=entered+1 end,
 RevokeReadAccess=function()cacheEvictions=cacheEvictions+1 end}
_GameRequestBridgeFeatureLogic={RequestGetOperatorCommands=function()requests=requests+1 end}
_UIScreenStateLogic={Navigate=function(_,action)table.insert(navigated,action)end}
_UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,_,_,raw)return _HttpService:JSONDecode(raw)end}
function result(code)
 v.AuthorizationRequestId='auth-request'
 v:OnAuthorizationResult({Topic='REQUEST_RESULT',Action='GetOperatorCommands',PayloadJson=_HttpService:JSONEncode({clientActionId='auth-request',ok=false,code=code})})
end
v.PendingCommand='keep-draft'
v.CanInspectAccount=true
result('OPERATOR_AUTH_UNAVAILABLE')
assert(#navigated==0 and v.ScreenRoot.Enable and v.PendingCommand=='keep-draft')
assert(cacheEvictions==0,'unavailable authority is not cache revocation')
assert(v.CanInspectAccount,'transient failure must retain previously confirmed client navigation')
assert(_OperatorWorkspaceViewSupportLogic.OwnRoleState=='unavailable')
assert(_FeatureClientLogic.AdminAuthorized and entered==0)
v:OnUpdate(10)
assert(requests==1 and v.AuthorizationRetryCount==1)
v:OnUpdate(11)
assert(#navigated==0 and v.AuthorizationRequestId=='' and v.AuthorizationRetryDelay==10)
for i=1,4 do v:OnUpdate(10) v:OnUpdate(11) end
assert(requests==3, 'authorization retries must be bounded')
local restored=''
_OperatorWorkspaceUILogic.PageId='EVENTS'
_OperatorWorkspaceUILogic.Show=function(_,page)restored=page end
result('OPERATOR_AUTH_UNAVAILABLE')
assert(restored=='EVENTS','failed snapshot refresh left catalog content hidden')
result('FORBIDDEN')
assert(#navigated==1 and navigated[1]=='OPEN_PRODUCT_HOME' and not _FeatureClientLogic.AdminAuthorized)
assert(cacheEvictions==1,'confirmed revocation must evict protected client data')
_OperatorWorkspaceViewSupportLogic:SetOwnRole({verified=true,roles={'SECURITY_ADMIN','OPERATIONS'}})
assert(string.find(controls['CategoryBar/OwnRole'],'SECURITY_ADMIN',1,true))
_OperatorWorkspaceViewSupportLogic:SetOwnRoleState('unavailable')
assert(not string.find(controls['CategoryBar/OwnRole'],'SECURITY_ADMIN',1,true))
print('PASS operator role projection, transient/timeout retention, bounded retry and confirmed revocation')
''')
