-- Run after Navigate OPEN_PRODUCT_HOME completes and startup layout is frozen.
-- Read-only: compare actual native text metrics with scaled icon bounds.
assert(_UIScreenStateLogic.CurrentLayer=="MODAL" and _UIScreenStateLogic.CurrentScreen=="PRODUCT_HOME")
assert(_UIViewportLayoutLogic.LayoutFrozen and not _UILargeScreenLayoutLogic.FreezeInProgress)
local root="/ui/HeadquartersUI/ScreenRoot/Window/"
local minGap=math.huge
for _,p in ipairs({"ObjectivesButton","ContentRoot/HOME/ManagementButton","ContentRoot/HOME/ManualButton","ContentRoot/HOME/WarehouseButton","ContentRoot/HOME/ShopButton","ContentRoot/HOME/ScoutButton"}) do
 local e=_EntityService:GetEntityByPath(root..p) local tx=e.TextGUIRendererComponent local t=e.UITransformComponent local icon=e:GetChildByName("ThemeIcon").UITransformComponent
 local width=tx:GetPreferredWidth(tx:GetLocalizedText())-tx.Padding.left-tx.Padding.right
 local textLeft=(tx.Padding.left-tx.Padding.right)/2-width/2
 local iconRight=icon.anchoredPosition.x+icon.RectSize.x*icon.UIScale.x/2
 local iconLeft=icon.anchoredPosition.x-icon.RectSize.x*icon.UIScale.x/2
 local gap=(textLeft-iconRight)*t.UIScale.x
 local expected=e.Name=="ManagementButton" and 14 or 24
 assert(gap>=expected-1 and gap<=expected+1,"wrong icon/label gap "..p.." "..gap)
 assert(iconLeft>=-t.RectSize.x/2-1,"icon outside "..p)
 minGap=math.min(minGap,gap)
 log("HOME_SPACING_OK name="..e.Name.." gap="..gap.." expected="..expected.." copy="..tx:GetLocalizedText())
end
log("HOME_SPACING_DONE controls=6 minGap="..minGap.." overlap=false")

