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
        local fill = gauge:GetChildByName("Fill", false)
        local size = gauge.UITransformComponent.RectSize
        local ratio = math.max(0, math.min(1, row.value / math.max(1, row.targetValue)))
        local width = gauge.UITransformComponent.RectSize.x
        local edge = -width / 2 + fill.UITransformComponent.anchoredPosition.x + fill.UITransformComponent.RectSize.x
        local ok = gauge.MaskComponent == nil and fill.UITransformComponent.RectSize.y == size.y - 4
            and fill.SpriteGUIRendererComponent.Enable == false and gauge.SpriteGUIRendererComponent.Enable == false
            and fill.PixelGUIRendererComponent.Width == 1 and fill.PixelGUIRendererComponent.Height == 1
            and fill.PixelGUIRendererComponent:GetPixel(1, 1).a == 1
            and gauge.PixelGUIRendererComponent:GetPixel(1, 1).a == 1
            and fill.Enable == (ratio > 0)
            and math.abs(edge - (-width / 2 + 2 + (width - 4) * ratio)) < 0.01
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
    local fill = gauge:GetChildByName("Fill", false)
    local width = gauge.UITransformComponent.RectSize.x
    local size = fill.UITransformComponent.RectSize
    local edge = -width / 2 + fill.UITransformComponent.anchoredPosition.x + size.x
    local ratio = math.max(0, math.min(1, value / 100))
    local ok = math.abs(edge - (-width / 2 + 2 + (width - 4) * ratio)) < 0.01
        and fill.Enable == (ratio > 0) and size.y == 12
        and fill.SpriteGUIRendererComponent.Enable == false and gauge.SpriteGUIRendererComponent.Enable == false
        and fill.PixelGUIRendererComponent.Width == 1 and fill.PixelGUIRendererComponent.Height == 1
        and fill.PixelGUIRendererComponent:GetPixel(1, 1).a == 1
        and gauge.PixelGUIRendererComponent:GetPixel(1, 1).a == 1
    if not ok then failures = failures + 1 end
    log("OBJECTIVE_GAUGE_SAMPLE value=" .. tostring(value) .. " ok=" .. tostring(ok)
        .. " fillWidth=" .. tostring(size.x))
end
log("OBJECTIVE_GAUGE_ALL_DONE kind=" .. view.Kind .. " rows=" .. tostring(checked)
    .. " failures=" .. tostring(failures) .. " opaque=" .. tostring(failures == 0))
wait(3)
for _, sample in ipairs(samples) do if isvalid(sample) then _EntityService:Destroy(sample) end end
