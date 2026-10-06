-- Help overlay target audit (client). For every help-overlay screen: Navigate, wait for the screen to
-- settle, then log each callout target's visibility and rect plus the window's visible named children
-- (depth 2, with text) so stale targets and current layout can be compared against HelpOverlayData.
-- Lines: HELPAUDIT SCREEN / CALLOUT / CHILD / DONE. Does not click, buy or depart.
local routes = {
  { "SCOUT", "OPEN_SCOUT", "/ui/FacilityManagementUI/ScreenRoot/Window" },
  { "LIFECYCLE", "OPEN_LIFECYCLE", "/ui/FacilityManagementUI/ScreenRoot/Window" },
  { "TRANSFER_MARKET", "OPEN_TRANSFER_MARKET", "/ui/TransferMarketUI/ScreenRoot/Window" },
  { "DUNGEON_EXPEDITION", "OPEN_DUNGEON_EXPEDITION", "/ui/ExpeditionDispatchUI/ScreenRoot/Window" },
  { "MANAGEMENT", "OPEN_MANAGEMENT", "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window" },
  { "OBJECTIVES", "OPEN_OBJECTIVES", "/ui/QuestAchievementUI/ScreenRoot/SafeArea/Window" },
  { "AUTO_EXPLORATION", "OPEN_AUTO", "/ui/AutoExplorationUI/ScreenRoot/Window" },
}
local only = nil -- set to a screen key (e.g. "SCOUT") to audit one screen
local catalog = _UIPresentationFeatureCatalogLogic:BuildHelpOverlayCatalog()
local function rectOf(entity)
  local corners = entity.UITransformComponent:GetWorldCorners()
  if corners == nil or #corners < 4 then return "?" end
  local a, b = corners[1], corners[3]
  return string.format("(%.0f,%.0f)-(%.0f,%.0f)", a.x * 100, a.y * 100, b.x * 100, b.y * 100)
end
local function textOf(entity)
  local t = entity.TextGUIRendererComponent
  if t == nil or t.Text == nil or t.Text == "" then return "" end
  return " text=" .. string.gsub(string.sub(t.Text, 1, 60), "\n", "/")
end
for _, route in ipairs(routes) do
  local key, action, windowPath = route[1], route[2], route[3]
  if only == nil or only == key then
    _UIScreenStateLogic:Navigate(action, "")
    local waited = 0
    while waited < 8 and (_UIScreenStateLogic.CurrentScreen ~= key or not _UITransitionStatusLogic:IsIdle()) do
      wait(0.2); waited = waited + 0.2
    end
    wait(1.0)
    log("HELPAUDIT SCREEN key=" .. key .. " current=" .. tostring(_UIScreenStateLogic.CurrentScreen)
      .. " idle=" .. tostring(_UITransitionStatusLogic:IsIdle()))
    local screen = catalog ~= nil and catalog[key] or nil
    for index, callout in ipairs(screen ~= nil and screen.callouts or {}) do
      for path in string.gmatch(callout.targetPath, "[^|]+") do
        local entity = _EntityService:GetEntityByPath(path)
        local state = not isvalid(entity) and "MISSING"
          or ((entity.EnabledInHierarchy and entity.VisibleInHierarchy) and ("VISIBLE " .. rectOf(entity)) or "HIDDEN")
        log("HELPAUDIT CALLOUT key=" .. key .. " #" .. index .. " " .. callout.titleKey .. " " .. path .. " " .. state)
      end
    end
    local window = _EntityService:GetEntityByPath(windowPath)
    if isvalid(window) then
      for _, child in ipairs(window.Children) do
        if child.EnabledInHierarchy then
          log("HELPAUDIT CHILD key=" .. key .. " " .. child.Name .. " " .. rectOf(child) .. textOf(child))
          for _, grand in ipairs(child.Children) do
            if grand.EnabledInHierarchy and (textOf(grand) ~= "" or grand.ButtonComponent ~= nil) then
              log("HELPAUDIT CHILD key=" .. key .. "   " .. child.Name .. "/" .. grand.Name .. " " .. rectOf(grand) .. textOf(grand))
            end
          end
        end
      end
    end
  end
end
_UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME", "")
log("HELPAUDIT DONE")
