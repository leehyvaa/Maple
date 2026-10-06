-- Help film layout probe (client). For each help screen: Navigate, wait for the screen to settle, open the
-- help film exactly as the "?" button does (Toggle), then log every shown callout's hole, label box and
-- arrow, and any label that covers a hole or another label. Lines: HELPFILM SCREEN / CALLOUT / OVERLAP /
-- CLOSE (two labels nearer than the 40px spacing) / DONE. Closes each film with reason SCREEN so no
-- first-entry state changes. Maker scripts run Lua very slowly (a 50k-step loop takes ~17s), so one Toggle
-- takes several seconds here while the real button path lays the film out within a frame.
local routes = {
  { "SCOUT", "OPEN_SCOUT" }, { "LIFECYCLE", "OPEN_LIFECYCLE" }, { "TRANSFER_MARKET", "OPEN_TRANSFER_MARKET" },
  { "DUNGEON_EXPEDITION", "OPEN_DUNGEON_EXPEDITION" }, { "MANAGEMENT", "OPEN_MANAGEMENT" },
  { "OBJECTIVES", "OPEN_OBJECTIVES" }, { "AUTO_EXPLORATION", "OPEN_AUTO" },
}
local only = nil -- set to a screen key to probe one screen
local o = _HelpOverlayLogic
local function rect(e)
  local t = e.UITransformComponent
  local p, s = t.anchoredPosition, t.RectSize
  return { minX = p.x - s.x / 2, maxX = p.x + s.x / 2, minY = p.y - s.y / 2, maxY = p.y + s.y / 2 }
end
local function fmt(r) return string.format("(%.0f,%.0f)-(%.0f,%.0f)", r.minX, r.minY, r.maxX, r.maxY) end
for _, route in ipairs(routes) do
  local key, action = route[1], route[2]
  if only == nil or only == key then
    _UIScreenStateLogic:Navigate(action, "")
    local waited = 0
    while waited < 8 and (_UIScreenStateLogic.CurrentScreen ~= key or not _UITransitionStatusLogic:IsIdle()) do
      wait(0.2); waited = waited + 0.2
    end
    wait(1.0)
    if o:IsOpen() then o:Close("SCREEN") end
    o:Toggle()
    wait(0.3)
    log("HELPFILM SCREEN key=" .. key .. " current=" .. tostring(_UIScreenStateLogic.CurrentScreen) .. " open=" .. tostring(o:IsOpen())
      .. " openKey=" .. tostring(o.OpenKey) .. " shown=" .. tostring(#o.Shown))
    local boxes, holes = {}, {}
    for index = 1, 8 do
      local slot = o.OverlayRoot:GetChildByName("Callout" .. index)
      if isvalid(slot) and slot.Enable then
        local label = slot:GetChildByName("Label")
        local top, bottom = slot:GetChildByName("Top"), slot:GetChildByName("Bottom")
        local left, right = slot:GetChildByName("Left"), slot:GetChildByName("Right")
        local hole = { minX = rect(left).maxX, maxX = rect(right).minX, minY = rect(bottom).maxY, maxY = rect(top).minY }
        local box = rect(label)
        local arrow = slot:GetChildByName("Arrow")
        table.insert(boxes, box); table.insert(holes, hole)
        log("HELPFILM CALLOUT key=" .. key .. " #" .. index .. " " .. label:GetChildByName("Title").TextGUIRendererComponent.Text
          .. " hole=" .. fmt(hole) .. " label=" .. fmt(box) .. " arrow=" .. tostring(arrow.Enable)
          .. " rot=" .. string.format("%.0f", arrow.UITransformComponent.ZRotation))
      end
    end
    for i, box in ipairs(boxes) do
      for j, hole in ipairs(holes) do
        if o:OverlapArea(box, hole) > 0 then log("HELPFILM OVERLAP key=" .. key .. " label#" .. i .. " hole#" .. j) end
      end
      for j = i + 1, #boxes do
        if o:OverlapArea(box, boxes[j]) > 0 then log("HELPFILM OVERLAP key=" .. key .. " label#" .. i .. " label#" .. j)
        elseif o:OverlapArea(o:Inflate(box, 39), boxes[j]) > 0 then log("HELPFILM CLOSE key=" .. key .. " label#" .. i .. " label#" .. j) end
      end
    end
    o:Close("SCREEN")
  end
end
_UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME", "")
log("HELPFILM DONE")
