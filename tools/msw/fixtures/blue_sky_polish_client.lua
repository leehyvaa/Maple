local steps={
 {"OPEN_RULE_CODEX","RULE_CODEX","RuleCodexUI","ScreenRoot/SafeArea/Window"},
 {"OPEN_SUPPORT_INBOX","SUPPORT_INBOX","SupportInquiryUI","ScreenRoot/Window"},
 {"OPEN_SUPPORT","SUPPORT","SupportInquiryUI","ScreenRoot/Window"},
 {"OPEN_LIVEOPS","LIVEOPS","LiveOpsEventBoardUI","ScreenRoot/SafeArea/Window"},
 {"OPEN_EXPEDITION_PROFILE","EXPEDITION_PROFILE","ExpeditionProfileUI","ScreenRoot/Window"},
 {"OPEN_LEAGUE_ENTRY","LEAGUE_ENTRY","LeagueEntryUI","ScreenRoot/Window"},
 {"OPEN_MAGIC_ENGRAVING","MAGIC_ENGRAVING","MagicEngravingUI","ScreenRoot/Window"},
 {"OPEN_MINIGAME_TEST","MINIGAME_TEST","MiniGameTestUI","ScreenRoot/Window"}
}
local timer=nil
local index=0
local waiting=false
local ticks=0
local function bounds(e)
 local c=e.UITransformComponent:GetWorldCorners()
 return {c[1].x,c[1].y,c[3].x,c[3].y}
end
local function contains(a,b)
 return b[1]>=a[1]-0.1 and b[2]>=a[2]-0.1 and b[3]<=a[3]+0.1 and b[4]<=a[4]+0.1
end
local function inspect(step)
 local w=_EntityService:GetEntityByPath('/ui/'..step[3]..'/'..step[4])
 local header=w:GetChildByName('BlueSkyHeader') or w:GetChildByName('ThemeHeader')
 local result=true
 if isvalid(header) and header.Enable then
  local h=bounds(header)
  result=contains(bounds(w),h)
  local close=w:GetChildByName('CloseButton') or w:GetChildByName('Close')
  if isvalid(close) then
   local icon=close:GetChildByName('ThemeIcon') or close:GetChildByName('Icon') or close:GetChildByName('ThemeCloseIcon')
   result=result and contains(h,bounds(close))
   log('BLUE_POLISH_CLOSE screen='..step[2]..' frame='..tostring(close.SpriteGUIRendererComponent.ImageRUID)..' size='..tostring(close.UITransformComponent.RectSize)..' iconSize='..tostring(isvalid(icon) and icon.UITransformComponent.RectSize))
  end
 end
 if step[2]=='RULE_CODEX' then
  local list=w:GetChildByName('TopicList')
  local a=bounds(list)
  for _,button in ipairs(list:GetChildComponentsByTypeName('MOD.Core.ButtonComponent',true)) do
   if button.Entity.Enable then
    local c=bounds(button.Entity)
    local delta=math.abs((a[1]+a[3]-c[1]-c[3])/2)
    result=result and delta<1
    log('BLUE_POLISH_CENTER delta='..tostring(delta)..' scale='..tostring(button.Entity.UITransformComponent.UIScale)..' size='..tostring(button.Entity.UITransformComponent.RectSize)..' type='..tostring(button.Entity.SpriteGUIRendererComponent.Type))
   end
  end
 end
 if step[2]=='SUPPORT_INBOX' then
  local card=_EntityService:GetEntityByPath('/ui/SupportInquiryUI/ScreenRoot/Window/Inbox/DetailCard')
  for _,name in ipairs({'Reference','Purchase','Details'}) do
   result=result and contains(bounds(card),bounds(_EntityService:GetEntityByPath('/ui/SupportInquiryUI/ScreenRoot/Window/Inbox/'..name)))
  end
 end
 log('BLUE_POLISH_SCREEN action='..step[1]..' screen='..step[2]..' boundsPass='..tostring(result))
end
log('BLUE_POLISH_RUN_BEGIN')
timer=_TimerService:SetTimerRepeat(function()
 if not waiting then
  index=index+1
  if index>#steps then _TimerService:ClearTimer(timer) log('BLUE_POLISH_RUN_DONE screens='..tostring(#steps)) return end
  waiting=true ticks=0
  _UIScreenStateLogic:Navigate(steps[index][1],'')
  return
 end
 ticks=ticks+1
 if ticks>=4 and _UITransitionStatusLogic:IsIdle() and _UIScreenStateLogic.CurrentScreen==steps[index][2] then
  inspect(steps[index]) waiting=false
 elseif ticks>40 then
  log('BLUE_POLISH_ROUTE_TIMEOUT action='..steps[index][1]..' current='..tostring(_UIScreenStateLogic.CurrentScreen))
  _TimerService:ClearTimer(timer)
 end
end,0.5)
