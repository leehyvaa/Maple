-- Execute after OPEN_OBJECTIVES has completed. Samples change only temporary UI entities.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL" and _UIScreenStateLogic.CurrentScreen == "OBJECTIVES")
local view = _QuestAchievementUILogic
local failures, checked = 0, 0
local seen = {}
for id, row in pairs(view.CellRows or {}) do
    local binding = view.Bindings[id]
    local cell = binding ~= nil and binding.entity.Parent or nil
    local gauge = isvalid(cell) and cell:GetChildByName("Gauge", false) or nil
    if isvalid(gauge) and not seen[gauge.Id] then
        seen[gauge.Id] = true
        local track, fill = gauge:GetChildByName("Track", false), gauge:GetChildByName("Fill", false)
        local size = track.UITransformComponent.RectSize
        local pos = track.UITransformComponent.anchoredPosition
        local ratio = math.max(0, math.min(1, row.value / math.max(1, row.targetValue)))
        local width = gauge.UITransformComponent.RectSize.x
        local edge = pos.x - size.x / 2 + size.x * fill.SpriteGUIRendererComponent.FillAmount
        local ok = gauge.MaskComponent ~= nil and fill.UITransformComponent.RectSize.x == size.x
            and fill.SpriteGUIRendererComponent.Type == ImageType.Filled
            and fill.SpriteGUIRendererComponent.FillMethod == FillMethodType.Horizontal
            and fill.Enable == (ratio > 0)
            and math.abs(edge - (-width / 2 + width * ratio)) < 0.01
            and fill.SpriteGUIRendererComponent.ImageRUID.DataId == "9c90236aa2d2448e9ebb0836e75025ed"
        checked = checked + 1
        if not ok then failures = failures + 1 end
        log("OBJECTIVE_GAUGE_ROW id=" .. row.objectiveId .. " kind=" .. row.kind
            .. " value=" .. tostring(row.value) .. "/" .. tostring(row.targetValue)
            .. " ok=" .. tostring(ok) .. " width=" .. tostring(width) .. " edge=" .. tostring(edge))
    end
end
local prefix = "/ui/QuestAchievementUI/ScreenRoot/SafeArea/Window"
local parent = _EntityService:GetEntityByPath(prefix)
local template = _EntityService:GetEntityByPath(prefix .. "/ObjectiveList/ItemTemplate/Gauge")
local samples = {}
for index, value in ipairs({0, 1, 25, 50, 75, 100, 150, -5}) do
    local gauge = _SpawnService:SpawnByEntity(template, "GaugeSample" .. tostring(index), Vector3.zero, parent)
    table.insert(samples, gauge)
    gauge.UITransformComponent.anchoredPosition = Vector2(174, 190 - (index - 1) * 40)
    gauge.Enable = true
    view:UpdateProgressBar(gauge, value, 100)
    local track, fill = gauge:GetChildByName("Track", false), gauge:GetChildByName("Fill", false)
    local width = gauge.UITransformComponent.RectSize.x
    local size = track.UITransformComponent.RectSize
    local edge = track.UITransformComponent.anchoredPosition.x - size.x / 2
        + size.x * fill.SpriteGUIRendererComponent.FillAmount
    local ratio = math.max(0, math.min(1, value / 100))
    local ok = math.abs(edge - (-width / 2 + width * ratio)) < 0.01
        and fill.Enable == (ratio > 0) and fill.UITransformComponent.RectSize.x == size.x
    if not ok then failures = failures + 1 end
    log("OBJECTIVE_GAUGE_SAMPLE value=" .. tostring(value) .. " ok=" .. tostring(ok)
        .. " bitmapWidth=" .. tostring(size.x) .. " fill=" .. tostring(fill.SpriteGUIRendererComponent.FillAmount))
end
local loaded = _ResourceService:LoadSpriteAndWait("9c90236aa2d2448e9ebb0836e75025ed")
if loaded == nil then failures = failures + 1 end
log("OBJECTIVE_GAUGE_ALL_DONE kind=" .. view.Kind .. " rows=" .. tostring(checked)
    .. " failures=" .. tostring(failures) .. " loaded=" .. tostring(loaded ~= nil))
wait(3)
for _, sample in ipairs(samples) do if isvalid(sample) then _EntityService:Destroy(sample) end end
