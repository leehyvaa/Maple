"""Reset UI keeps a submitted plan stable and unlocks every matched reply path."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
from mlua_test_harness import create_harness
from operator_player_read_contract_regression import bind_handlers

h = create_harness()
h.load_class('OperatorAccountResetUILogic')
bind_handlers(h, 'OperatorAccountResetUILogic')
h.lua.execute(r'''
local ui=_OperatorAccountResetUILogic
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
ui.RequestTimeoutSeconds=1;ui:OnUpdate(2)
assert(ui.StatusRequest=='' and control(ui.Root..'StatusButton').ButtonComponent.Enable)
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
