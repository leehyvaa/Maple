-- Run after OPEN_PRODUCT_HOME transition completion. Verify the actual circular glyph scale, then refresh layout.
assert(_UIScreenStateLogic.CurrentScreen=="PRODUCT_HOME")
local energy=_EntityService:GetEntityByPath("/ui/HeadquartersUI/ScreenRoot/Window/EnergyPurchaseButton")
local plus=_EntityService:GetEntityByPath("/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/HOME/LeagueRechargeButton")
local function round(e)
 local t=e.UITransformComponent
 local sx,sy=1,1
 local current=e
 while isvalid(current) do
  if current.UITransformComponent ~= nil then local s=current.UITransformComponent.UIScale;sx=sx*s.x;sy=sy*s.y end
  current=current.Parent
 end
 local image=e.SpriteGUIRendererComponent
 local ratio=sx*image.LocalScale.x/(sy*image.LocalScale.y)
 return math.abs(t.RectSize.x-t.RectSize.y)<0.01 and math.abs(ratio-1)<0.0001,ratio
end
local function check(stage)
 local er,ea=round(energy);local lr,la=round(plus)
 local ok=er and lr and plus.UITransformComponent.RectSize.x==40 and plus.UITransformComponent.RectSize.y==40
  and plus.SpriteGUIRendererComponent.ImageRUID.DataId==energy.SpriteGUIRendererComponent.ImageRUID.DataId
 log("RECHARGE_ROUND stage="..stage.." ok="..tostring(ok).." energyAspect="..tostring(ea).." leagueAspect="..tostring(la).." rect="..tostring(plus.UITransformComponent.RectSize).." scale="..tostring(plus.UITransformComponent.UIScale))
 assert(ok)
end
check("LOAD")
_UISafeContentLayoutLogic:PrepareCurrent("PRODUCT_HOME")
wait(0.2)
check("LAYOUT_REFRESH")
