-- Run only after Navigate("OPEN_UI_TOUR", "") completes with MODAL/UI_TOUR ownership.
local view = _UITourUILogic
if _UIScreenStateLogic.CurrentScreen ~= "UI_TOUR" or not _UITransitionStatusLogic:IsIdle() or not view.IsOpen then
    log_error("TOUR_VERIFY_BLOCKED owner=" .. tostring(_UIScreenStateLogic.CurrentScreen))
    return
end
local failures, visited = 0, 0
local start = view.Index
local previewTransform = view:Control("PreviewHost").UITransformComponent
local previewScale = previewTransform.UIScale
if math.abs(previewScale.x-0.78)>0.001 or math.abs(previewScale.y-0.78)>0.001 then failures=failures+1 end
log("TOUR_VERIFY_SCALE x=" .. tostring(previewScale.x) .. " y=" .. tostring(previewScale.y))
for n = 1, #view.Pages do
    local page = view.Pages[view.Index]
    local target = view.Entities[page.focus]
    if not isvalid(target) or not target.EnabledInHierarchy then
        failures = failures + 1
        log_error("TOUR_VERIFY_MISSING index=" .. tostring(view.Index) .. " path=" .. page.group .. "/" .. page.focus)
    end
    if view:Control("PreviewHost").CanvasGroupComponent.Interactable then failures = failures + 1 end
    for _, root in ipairs(view.Roots) do
        for _, kind in ipairs(view.ScriptTypes or {}) do
            if root:GetComponent(kind) ~= nil or #(root:GetChildComponentsByTypeName(kind,true))>0 then
                failures=failures+1;log_error("TOUR_VERIFY_SCRIPT index=" .. tostring(view.Index) .. " kind=" .. kind)
            end
        end
    end
    if page.group == "ExpeditionMaintenanceUI" and page.focus == "ScreenRoot/Window/Gallery" then
        local template = view.Entities["ScreenRoot/Window/Gallery/RosterGrid/Template"]
        local sample = template.Parent:GetChildByName("TourSample_Template_1")
        local name = isvalid(sample) and sample:GetChildByName("Band"):GetChildByName("Name") or nil
        local level = isvalid(sample) and sample:GetChildByName("Level") or nil
        local valid = isvalid(name) and isvalid(level) and name.TextGUIRendererComponent.Text ~= "" and level.TextGUIRendererComponent.Text ~= ""
        if not valid then failures=failures+1 end
        log("TOUR_VERIFY_SAMPLE populated=" .. tostring(valid))
    end
    for _, node in ipairs(view.GroupData.nodes) do
        local clone = view.Entities[node.path]
        if isvalid(clone) then
            for _, kind in ipairs(node.remove or {}) do
                if clone:GetComponent(kind) ~= nil then failures = failures + 1; log_error("TOUR_VERIFY_INPUT index=" .. tostring(view.Index) .. " kind=" .. kind) end
            end
        end
    end
    visited = visited + 1
    view:Control("Toolbar/Next"):SendEvent(ButtonClickEvent())
    wait(0.05)
end
if view.Index ~= start then failures = failures + 1 end
view:Control("Toolbar/Previous"):SendEvent(ButtonClickEvent())
wait(0.1)
if view.Index ~= ((start-2) % #view.Pages)+1 then failures = failures + 1 end
view:Control("Toolbar/Next"):SendEvent(ButtonClickEvent())
wait(0.1)
log("TOUR_VERIFY_DONE visited=" .. tostring(visited) .. " failures=" .. tostring(failures) .. " nextPrevious=true readonly=true")
