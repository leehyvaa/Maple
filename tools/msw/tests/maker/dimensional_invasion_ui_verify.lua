-- Maker client: run after the entry route completed. No server command or storage writes.
assert(_UIScreenStateLogic.CurrentScreen=='MANUAL_DUNGEON','MANUAL_OWNER_REQUIRED')
local view=_ManualExplorationUILogic
local policy=_ManualExplorationMapViewPolicyLogic
local manual=view.Manual
assert(manual~=nil and manual.runId=='invasion-ui-detached','DETACHED_DTO_REQUIRED')
assert(not policy:BuildBossNodeHealth(manual,manual.parties.P,'C','BOSS').visible,'MAIN_PORTRAIT_HIDDEN')
local actions=policy:BuildContextActions(manual,'BOSS_GATE')
local command=policy:ResolveContextCommand(manual,1)
assert(actions.firstEnabled and actions.firstVisible and command.command=='USE_CENTRAL_GATE','CENTRAL_ACTION')
local rest=policy:BuildHeader(view.Run,manual,'')
assert(rest.portRemaining==359 and not rest.portOpen,'REST_PORTS_NOT_OPENED_EARLY')
local popup=_NoticePopupLogic
assert(popup.IsShowing and popup.CurrentNotice.reason=='MANUAL_DIMENSIONAL_INVASION','INVASION_NOTICE_VISIBLE')
local renderer=popup.MessageEntity.TextComponent or popup.MessageEntity.TextGUIRendererComponent
local message=_PresentationCopyCatalogLogic:Text('ui.manual.168')
assert(renderer.Text==message and string.find(message,'ui.manual.',1,true)==nil,'LOCALIZED_NOTICE')
local measured=renderer:GetPreferredHeight(message,popup.MessageWidth-popup.MessagePaddingX*2)
local boxHeight=popup.MessageEntity.UITransformComponent.RectSize.y
assert(measured<=boxHeight-popup.MessagePaddingY*2+1,'NOTICE_TEXT_CLIPPED')
local shown=popup.CurrentNotice
_ManualExplorationMapGraphPresenterLogic:SupportPresentInvasionActivePopup(
    _ManualExplorationMapGraphPresenterLogic:GetContext('default'))
assert(popup.CurrentNotice==shown,'DUPLICATE_INVASION_NOTICE')
local errorText=_ManualExplorationActivitySupportLogic:BuildFormatRequestError('INVASION_ESCAPE_BLOCKED')
assert(string.find(errorText,'INVASION_ESCAPE_BLOCKED',1,true)==nil,'RAW_ERROR_CODE')
log('[VRF] DE-INVASION UI_RUNTIME_PASS owner=MANUAL_DUNGEON centralAction=true bossHidden=true restRemaining=359 noticeHeight='..tostring(measured)..' boxHeight='..tostring(boxHeight)..' localizedError=true')
-- This is the exact handler wired to the notice's OK ButtonClickEvent.
popup:HandleConfirm()
local previous=view._T.invasionUiPrevious
view.Run=previous.run
view.Manual=previous.manual
view.SessionActive=previous.sessionActive
view.RequestPhase=previous.requestPhase
view.SelectedDungeonId=previous.selectedDungeonId
view._T.invasionUiPrevious=nil
_UIScreenStateLogic:Navigate('OPEN_PRODUCT_HOME','')
