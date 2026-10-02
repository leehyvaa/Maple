-- Maker client regression: Navigate through read-only screens, then check logical safe-area bounds.
-- Uses current anchors, pivots, positions and accumulated UI scale; no screenshots or gameplay commands.
local routes={
 {"OPEN_MANAGEMENT","MANAGEMENT"},{"OPEN_WAREHOUSE","MANAGEMENT"},{"OPEN_SHOP","SHOP"},{"OPEN_SETTINGS","SETTINGS"},
 {"OPEN_MAILBOX","MAILBOX"},{"OPEN_OBJECTIVES","OBJECTIVES"},{"OPEN_SUPPORT","SUPPORT"},{"OPEN_TRANSFER_MARKET","TRANSFER_MARKET"},
 {"OPEN_SCOUT","SCOUT"},{"OPEN_LIFECYCLE","LIFECYCLE"},{"OPEN_DUNGEON_EXPEDITION","DUNGEON_EXPEDITION"},
 {"OPEN_CHAMPIONS","PRODUCT_HOME"},{"OPEN_LEAGUE_ENTRY","LEAGUE_ENTRY"},{"OPEN_EXPEDITION_PROFILE","EXPEDITION_PROFILE"},
 {"OPEN_SCOUT","SCOUT"},{"OPEN_LIFECYCLE","LIFECYCLE"},{"OPEN_PRODUCT_HOME","PRODUCT_HOME"}
}
local function box(e)
 local t=e.UITransformComponent
 local x1,y1=-t.Pivot.x*t.RectSize.x,-t.Pivot.y*t.RectSize.y
 local x2,y2=x1+t.RectSize.x,y1+t.RectSize.y
 local node=e
 while isvalid(node.Parent) and node.Parent.Path~="/ui" do
  local nt=node.UITransformComponent local pt=node.Parent.UITransformComponent
  local ax=nt.AnchorsMin.x+(nt.AnchorsMax.x-nt.AnchorsMin.x)*nt.Pivot.x
  local ay=nt.AnchorsMin.y+(nt.AnchorsMax.y-nt.AnchorsMin.y)*nt.Pivot.y
  local ox=(ax-pt.Pivot.x)*pt.RectSize.x+nt.anchoredPosition.x
  local oy=(ay-pt.Pivot.y)*pt.RectSize.y+nt.anchoredPosition.y
  x1=x1*nt.UIScale.x+ox x2=x2*nt.UIScale.x+ox
  y1=y1*nt.UIScale.y+oy y2=y2*nt.UIScale.y+oy
  node=node.Parent
 end
 return {left=x1,bottom=y1,right=x2,top=y2}
end
local checked=0 local outside=0
for _,route in ipairs(routes) do
 _UIScreenStateLogic:Navigate(route[1],route[1]=="OPEN_DUNGEON_EXPEDITION" and "{}" or "")
 wait(0.1)
 local begin=_UtilLogic.ElapsedSeconds
 while not _UITransitionStatusLogic:IsIdle() and _UtilLogic.ElapsedSeconds-begin<12 do wait(0.1) end
 wait(2)
 assert(_UIScreenStateLogic.CurrentScreen==route[2],"route owner "..route[1])
 local path=_UIScreenRegistryLogic:ResolvePresentationRootPath(_UIScreenStateLogic.CurrentLayer,_UIScreenStateLogic.CurrentScreen)
 local root=_EntityService:GetEntityByPath(path) local group=_EntityService:GetEntityByPath(string.match(path,"^(/ui/[^/]+)")) local rb=box(group) local count=0
 for _,b in ipairs(root:GetChildComponentsByTypeName("MOD.Core.ButtonComponent",true)) do
  local e=b.Entity
  if e.EnabledInHierarchy and (e.Name=="CloseButton" or e.Name=="BackButton" or e.Name=="DismissBackButton" or e.Name=="SettingsButton") then
   local bounds=box(e) local inside=bounds.left>=rb.left-1 and bounds.right<=rb.right+1 and bounds.bottom>=rb.bottom-1 and bounds.top<=rb.top+1
   checked=checked+1 count=count+1
   if not inside then outside=outside+1 end
   local t=e.UITransformComponent
   log("UI_ANCHOR_CHECK action="..route[1].." path="..e.Path.." inside="..tostring(inside).." anchor="..tostring(t.AlignmentOption).." min="..tostring(t.AnchorsMin).." max="..tostring(t.AnchorsMax).." pos="..tostring(t.anchoredPosition))
  end
 end
 log("UI_ANCHOR_SCREEN action="..route[1].." controls="..count)
end
log("UI_ANCHOR_DONE routes="..#routes.." checked="..checked.." outside="..outside)

assert(outside==0,"navigation control outside logical safe canvas")

