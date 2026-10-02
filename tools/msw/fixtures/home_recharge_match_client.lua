-- Run after OPEN_PRODUCT_HOME transition completion; read-only UI bounds/state check.
assert(_UIScreenStateLogic.CurrentScreen=="PRODUCT_HOME")
local energy=_EntityService:GetEntityByPath("/ui/HeadquartersUI/ScreenRoot/Window/EnergyPurchaseButton")
local plus=_EntityService:GetEntityByPath("/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/HOME/LeagueRechargeButton")
local function size(e)
 local corners=e.UITransformComponent:GetWorldCorners()
 return Vector2(math.abs(corners[3].x-corners[1].x),math.abs(corners[3].y-corners[1].y))
end
local a,b=size(energy),size(plus)
local white=true
for _,e in ipairs({energy,plus}) do
 for _,c in ipairs({e.ButtonComponent.Colors.NormalColor,e.ButtonComponent.Colors.HighlightedColor,e.ButtonComponent.Colors.SelectedColor,e.ButtonComponent.Colors.DisabledColor}) do
  if c.r~=1 or c.g~=1 or c.b~=1 or c.a~=1 then white=false end
 end
end
local equal=math.abs(a.x-b.x)<0.01 and math.abs(a.y-b.y)<0.01
log("RECHARGE_MATCH ok="..tostring(equal and white).." energy="..tostring(a).." league="..tostring(b).." whiteAll="..tostring(white).." energyScale="..tostring(energy.UITransformComponent.UIScale).." leagueScale="..tostring(plus.UITransformComponent.UIScale).." disabled="..tostring(not plus.ButtonComponent.Enable))
assert(equal and white)
