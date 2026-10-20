"""Reset UI keeps a submitted plan stable and unlocks every matched reply path."""
import sys
import csv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from mlua_test_harness import create_harness
from operator_ui_fixture import bind_handlers

h = create_harness()
for name in ('UIRequestWaitLogic','OperatorReadWaitLogic','OperatorCommandWaitLogic'):
    h.load_class(name)
h.load_class('OperatorAccountResetUILogic')
h.load_class('OperatorProfileCodeLogic')
bind_handlers(h, 'OperatorAccountResetUILogic')
h.lua.execute(r'''
local ui=_OperatorAccountResetUILogic
_UserService.LocalPlayer={GetComponent=function()return {}end}
_PresentationCopyCatalogLogic={Text=function(_,key)return key end}
Color=setmetatable({white={r=1,g=1,b=1,a=1}}, {__call=function(_,r,g,b,a)return {r=r,g=g,b=b,a=a}end})
local controls={}
local function control(path)
 if not controls[path] then controls[path]={Enable=true,ButtonComponent={Enable=true},
  SpriteGUIRendererComponent={},TextGUIRendererComponent={Text=''},TextGUIRendererInputComponent={Enable=true,Text=''}}end
 return controls[path]
end
_OperatorWorkspaceViewSupportLogic={Control=function(_,path)return control(path)end,
 Input=function(_,path)return control(path).TextGUIRendererInputComponent.Text end,
 SetText=function(_,path,value)control(path).TextGUIRendererComponent.Text=value end,
 SetInput=function(_,path,value)control(path).TextGUIRendererInputComponent.Text=value end,
 Bridge=function()return {}end,Reason=function(_,code)return code end}
ui.C=function(_,key)return key end
ui.Visible=true;ui.PreviewId='preview';ui.CommitRequest='commit'
ui:Render()
assert(not control(ui.Root..'CommitButton').ButtonComponent.Enable)
assert(not control(ui.Root..'ScopeALL').ButtonComponent.Enable)
assert(not control(ui.Root..'Target').TextGUIRendererInputComponent.Enable)
ui:OnAction('ScopeALL');assert(next(ui.Selected)==nil,'in-flight scope was changed')
local reply={ok=false,code='OPERATOR_FORBIDDEN',clientActionId='commit',payloadJson=''}
_UIPresentationEventBusLogic={DecodePresentationEnvelope=function()return reply end}
ui:OnResetResult({Topic='REQUEST_RESULT',Action='CommitOperatorAccountReset',PayloadJson='ignored'})
assert(ui.CommitRequest=='' and control(ui.Root..'ReviewButton').ButtonComponent.Enable)
assert(control(ui.Root..'Target').TextGUIRendererInputComponent.Enable)
-- A stale preview can return early after the request id is consumed; it must still unlock controls.
ui.PreviewRequest='preview-request';ui._T.pendingSignature='old';ui:Render()
reply={ok=true,code='OK',clientActionId='preview-request',payloadJson='{}'}
_UIPresentationEventBusLogic.DecodeObject=function()return {previewId='new-preview'}end
ui:OnResetResult({Topic='REQUEST_RESULT',Action='PreviewOperatorAccountReset',PayloadJson='ignored'})
assert(ui.PreviewRequest=='' and control(ui.Root..'ReviewButton').ButtonComponent.Enable)
-- Read/resume and cancel requests cannot overlap with another reset request.
local resumes,cancels=0,0
_GameRequestBridgeFeatureLogic={RequestResumeOperatorOperation=function()resumes=resumes+1 end,
 RequestCancelOperatorOperation=function()cancels=cancels+1 end}
ui.OperationId='operation';ui:RequestStatus();ui:RequestStatus();ui:RequestCancel()
assert(resumes==1 and cancels==0)
assert(not control(ui.Root..'StatusButton').ButtonComponent.Enable)
_UIRequestWaitLogic:Advance(2);_UIRequestWaitLogic:Advance(8)
assert(ui.StatusRequest=='' and control(ui.Root..'StatusButton').ButtonComponent.Enable)
assert(ui:HasPendingMutation(),'a display timeout cleared reset resume uncertainty')
ui:RequestStatus();assert(resumes==1,'display cleanup replayed the reset operation')
''')
h.load_class('UIInteractionFeedbackLogic')
bind_handlers(h, 'UIInteractionFeedbackLogic')
h.lua.execute(r'''
local shakes, errors = 0, 0
_UIScreenStateLogic = {CurrentScreen='OPERATIONS_ADMIN',CurrentLayer='MODAL'}
_AudioCueLogic = {Play=function(_,cue) if cue=='UI_ERROR' then errors=errors+1 end end}
_EntityService = {GetEntityByPath=function()return {}end}
_UIScreenRegistryLogic = {ResolvePresentationRootPath=function()return '/ui/test'end}
_UITransitionStatusLogic = {IsIdle=function()return true end}
_ScreenShakePresenterLogic = {PlayLocalGated=function()shakes=shakes+1 end}
local response
_UIPresentationEventBusLogic.DecodePresentationEnvelope=function()return response end
local function reply(action, code, ok)
 response={ok=ok,code=code}
 _UIInteractionFeedbackLogic:OnRequestOutcomeFeedback({Topic='REQUEST_RESULT',Action=action,PayloadJson='{}'})
end
reply('SupportInquiryLIST','FEATURE_DISABLED',false)
reply('SupportInquiryREAD','OPERATOR_FORBIDDEN',false)
reply('ListOperatorAudit','OPERATOR_FORBIDDEN',false)
reply('ResumeOperatorOperation','BACKUP_DEFERRED',false)
reply('CommitOperatorAccountReset','OPERATOR_AUTH_UNAVAILABLE',false)
assert(shakes==0 and errors==0,'reads and unknown authorization must stay inline')
reply('CommitOperatorAccountReset','RESET_CONFIRM_MISMATCH',false)
assert(shakes==1 and errors==1,'a rejected user action still shakes once')
reply('CommitOperatorAccountReset','COMPLETED',true)
assert(shakes==1)
''')
print('PASS reset request guards and operations-only rejection feedback')

with (Path(__file__).resolve().parents[4] / 'RootDesk/MyDesk/Data/Catalogs/LocaleOperationsData.csv').open(encoding='utf-8-sig', newline='') as source:
    h.lua.globals().resetCopies = h.lua.table_from({row['Key']: row['ko'] for row in csv.DictReader(source)})
h.lua.execute(r'''
local ui=_OperatorAccountResetUILogic
ui.C=function(_,key)return resetCopies['ui.p2.admin2.reset.'..key] or key end
local transient=ui:Reason('BACKUP_TRANSPORT_UNAVAILABLE',{})
assert(transient==resetCopies['ui.p2.admin2.reset.reason_backup_transport_unavailable'], 'transient reset Reason is not localized')
assert(transient~=ui:Reason('BACKUP_TRANSPORT_DISABLED',{}), 'temporary read failure is described as disabled')
assert(transient:find('잠시 후',1,true), 'transient reset Reason has no retry guidance')
_OperationsPolicyCatalogLogic={GetRules=function()return {OPS_REASON_MIN=4,OPS_REASON_MAX=180}end}
_UIPresentationEventBusLogic.DecodePresentationEnvelope=function(_,_,_,raw)return _HttpService:JSONDecode(raw)end
_OperatorCommandWaitLogic:Discard(ui.RequestWaitScope);_UIRequestWaitLogic:OnEndPlay()
ui:ResetSession();ui.Visible=true;ui.RequestTimeoutSeconds=60
ui.Selected={TUTORIAL=true}
_OperatorWorkspaceViewSupportLogic:SetInput(ui.Root..'Target','TARGET1')
local sends=0
_GameRequestBridgeFeatureLogic.RequestPreviewOperatorAccountReset=function(_,bridge,raw,id)
 sends=sends+1
 local request=_HttpService:JSONDecode(raw)
 assert(request.targetProfileCode=='TARGET1' and request.scopes[1]=='TUTORIAL')
end
local function text(name)return _OperatorWorkspaceViewSupportLogic:Control(ui.Root..name).TextGUIRendererComponent.Text end
local function field(name,value)_OperatorWorkspaceViewSupportLogic:SetInput(ui.Root..name,value)end
local function rejected(expected)
 ui:Review()
 assert(text('ErrorText')==expected, text('ErrorText'))
 assert(sends==0 and not ui:HasPendingRequest(),'invalid field sent/locked request')
end
field('Target','');rejected(ui:C('need_target'))
for _,target in ipairs({'TARGET 1','TARGET/1',string.rep('A',65)})do
 field('Target',target);rejected(ui:C('reason_profile_code_invalid'))
end
field('Target','TARGET1');ui.Selected={};rejected(ui:C('need_scope'))
ui.Selected={TUTORIAL=true};field('Reason','');rejected(ui:C('need_reason'))
assert(string.find(ui:C('reason_profile_code_invalid'),'64',1,true),'profile guidance omits allowed length')
for _,reason in ipairs({'1','11','  <11>  ','\n\t'})do
 _OperatorWorkspaceViewSupportLogic:SetInput(ui.Root..'Reason',reason)
 ui:Review()
 assert(sends==0 and ui.PreviewRequest=='' and not ui:HasPendingRequest(),'invalid reason locked/sent request')
 assert(text('ErrorText')==(ui:Field('Reason')=='' and ui:C('need_reason') or string.format(ui:C('reason_too_short'),'2','4')))
end
field('Reason','1')
assert(ui:Reason('ARGUMENT_INVALID',{})==string.format(ui:C('reason_too_short'),'2','4'),'older server error lost field guidance')
assert(ui:Reason('RESET_REASON_TOO_SHORT',{})==ui:ShortReasonMessage())
_OperationsPolicyCatalogLogic.GetRules=function()return {OPS_REASON_MIN=7,OPS_REASON_MAX=180}end
assert(ui:ShortReasonMessage()==string.format(ui:C('reason_too_short'),'3','7'),'reason guidance hardcodes policy')
_OperationsPolicyCatalogLogic.GetRules=function()return {OPS_REASON_MIN=4,OPS_REASON_MAX=180}end
_OperatorWorkspaceViewSupportLogic:SetInput(ui.Root..'Reason','테스트 계정 정리')
assert(ui:Reason('ARGUMENT_INVALID',{})==ui:C('request_invalid'),'valid fields falsely blamed for server error')
local bodyWrites=0
local setText=_OperatorWorkspaceViewSupportLogic.SetText
_OperatorWorkspaceViewSupportLogic.SetText=function(self,path,value)
 if path==ui.Root..'Body' then bodyWrites=bodyWrites+1 end
 setText(self,path,value)
end
ui:Review();assert(sends==1 and ui:HasPendingRequest())
assert(text('Body')==string.format(ui:C('reviewing'),'2'))
assert(text('ReviewButton')==string.format(ui:C('review_countdown'),'2'))
ui:OnUpdate(0.25);assert(bodyWrites==1,'countdown repaints every frame')
ui:OnUpdate(0.75);assert(text('ReviewButton')==string.format(ui:C('review_countdown'),'1'))
local oldId=ui.PreviewRequest
_UIRequestWaitLogic:Advance(2);assert(ui:HasPendingRequest() and _UIRequestWaitLogic.Entries[oldId].owner.nonblocking)
_UIRequestWaitLogic:Advance(8);assert(not ui:HasPendingRequest() and ui.PreviewId=='')
assert(text('Body')~='' and text('ReviewButton')==ui:C('review'))
assert(_OperatorWorkspaceViewSupportLogic:Control(ui.Root..'Target').TextGUIRendererInputComponent.Enable)
-- A late timed-out approval is never accepted; a new review owns a different id.
ui:OnResetResult({Topic='REQUEST_RESULT',Action='PreviewOperatorAccountReset',PayloadJson=_HttpService:JSONEncode({ok=true,code='OK',clientActionId=oldId,payloadJson='{}'})})
assert(ui.PreviewId=='')
ui:Review();assert(sends==2 and ui.PreviewRequest~=oldId)
assert(text('ReviewButton')==string.format(ui:C('review_countdown'),'2'),'fresh review did not own its display countdown')
local currentId=ui.PreviewRequest
ui:OnResetResult({Topic='REQUEST_RESULT',Action='PreviewOperatorAccountReset',PayloadJson=_HttpService:JSONEncode({ok=false,code='RESET_PREVIEW_FAILED',clientActionId=currentId,payloadJson=''})})
assert(not ui:HasPendingRequest() and ui.PreviewId=='')
assert(text('Body')==ui:C('preview_failed') and text('ReviewButton')==ui:C('review'))
ui:OnUpdate(10);assert(text('Body')==ui:C('preview_failed'),'countdown overwrote failure')
ui:Review();assert(sends==3)
currentId=ui.PreviewRequest
local showPreview=ui.ShowPreview
ui.ShowPreview=function()_OperatorWorkspaceViewSupportLogic:SetText(ui.Root..'Body','approved-impact')end
_UIPresentationEventBusLogic.DecodeObject=function()return {previewId='new-preview',targetProfileCode='TARGET1'}end
ui:OnResetResult({Topic='REQUEST_RESULT',Action='PreviewOperatorAccountReset',PayloadJson=_HttpService:JSONEncode({ok=true,code='OK',clientActionId=currentId,payloadJson='{}'})})
assert(ui.PreviewId=='new-preview' and not ui:HasPendingRequest())
ui:OnUpdate(61);assert(text('Body')=='approved-impact' and text('ReviewButton')==ui:C('review'),'countdown overwrote early success')
ui.ShowPreview=showPreview
_GameRequestBridgeFeatureLogic.RequestPreviewOperatorAccountReset=function()error('dispatch unavailable')end
ui:Review();assert(not ui:HasPendingRequest() and ui.PreviewId=='','dispatch exception left pending controls')
assert(text('Body')==ui:C('preview_failed') and text('ReviewButton')==ui:C('review'))
''')
print('PASS field-specific validation, policy-based countdown, early/late replies and dispatch failure')

h.load_class('GameRequestBridgeOperatorLogic', {'PreviewAccountReset'})
h.lua.execute(r'''
local last
_GameRequestBridgeSupportLogic={AuthorizeMutation=function()return 'OK'end,
 DecodeRequestJson=function(_,raw)return _HttpService:JSONDecode(raw)end}
local bridge={EncodeJsonSafe=function(_,value)return _HttpService:JSONEncode(value)end,
 SendTrackedResult=function(_,action,ok,code,_,payload,_,id,user)
  last={action=action,ok=ok,code=code,id=id,user=user,payload=payload}
 end}
_OperatorAccountResetLogic={Preview=function()error('read-only preview port failure')end}
_GameRequestBridgeOperatorLogic:PreviewAccountReset(bridge,'operator','{}','preview-failure')
assert(last and not last.ok and last.code=='RESET_PREVIEW_FAILED' and last.id=='preview-failure')
_OperatorAccountResetLogic.Preview=function()return {ok=false,code='RESET_REASON_TOO_SHORT'}end
_GameRequestBridgeOperatorLogic:PreviewAccountReset(bridge,'operator','{}','preview-short')
assert(last.code=='RESET_REASON_TOO_SHORT' and last.id=='preview-short')
_OperatorAccountResetLogic.Preview=function()return {ok=true,code='OK',previewId='approved'}end
_GameRequestBridgeOperatorLogic:PreviewAccountReset(bridge,'operator','{}','preview-success')
assert(last.ok and last.id=='preview-success' and _HttpService:JSONDecode(last.payload).previewId=='approved')
''')
print('PASS reset preview exceptions and normal results keep request correlation')
