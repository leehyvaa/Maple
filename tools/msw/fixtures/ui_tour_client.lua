-- Repeat this bounded batch after Navigate("OPEN_UI_TOUR", "") until TOUR_VERIFY_DONE.
local view = _UITourUILogic
if _UIScreenStateLogic.CurrentScreen ~= "UI_TOUR" or not _UITransitionStatusLogic:IsIdle() or not view.IsOpen then
    log_error("TOUR_VERIFY_BLOCKED owner=" .. tostring(_UIScreenStateLogic.CurrentScreen))
    return
end
local progress = view._T.TourVerification
if progress == nil or progress.pages ~= view.Pages then
    progress = {pages=view.Pages, start=view.Index, expected=view.Index, failures=0, visited=0, checkedRoot=""}
    view._T.TourVerification = progress
elseif progress.expected ~= view.Index then
    log_error("TOUR_VERIFY_INTERRUPTED expected=" .. tostring(progress.expected) .. " actual=" .. tostring(view.Index))
    return
end
local failures, visited = progress.failures, progress.visited
local start = progress.start
local function active(path)
    local entity = view.Entities[path]
    return isvalid(entity) and entity.EnabledInHierarchy
end
local previewTransform = view:Control("PreviewHost").UITransformComponent
local previewScale = previewTransform.UIScale
if math.abs(previewScale.x-0.78)>0.001 or math.abs(previewScale.y-0.78)>0.001 then failures=failures+1 end
log("TOUR_VERIFY_SCALE x=" .. tostring(previewScale.x) .. " y=" .. tostring(previewScale.y))
for n = 1, math.min(4, #view.Pages-visited) do
    local page = view.Pages[view.Index]
    local target = view.Entities[page.focus]
    if not isvalid(target) or not target.EnabledInHierarchy then
        failures = failures + 1
        log_error("TOUR_VERIFY_MISSING index=" .. tostring(view.Index) .. " path=" .. page.group .. "/" .. page.focus)
    end
    if view:Control("PreviewHost").CanvasGroupComponent.Interactable then failures = failures + 1 end
    -- Each fresh clone is audited once; page changes only toggle its existing branches.
    local rootId = isvalid(view.Roots[1]) and tostring(view.Roots[1].Id) or ""
    if rootId ~= "" and progress.checkedRoot ~= rootId then
        for _, root in ipairs(view.Roots) do
            for _, kind in ipairs(view.ScriptTypes or {}) do
                if root:GetComponent(kind) ~= nil or #(root:GetChildComponentsByTypeName(kind,true) or {})>0 then
                    failures=failures+1;log_error("TOUR_VERIFY_SCRIPT index=" .. tostring(view.Index) .. " kind=" .. kind)
                end
            end
        end
        for _, node in ipairs(view.GroupData ~= nil and view.GroupData.nodes or {}) do
            local clone = view.Entities[node.path]
            if isvalid(clone) then
                for _, kind in ipairs(node.remove or {}) do
                    if clone:GetComponent(kind) ~= nil then failures=failures+1;log_error("TOUR_VERIFY_INPUT index=" .. tostring(view.Index) .. " kind=" .. kind) end
                end
            end
        end
        progress.checkedRoot = rootId
    end
    if page.group == "ExpeditionMaintenanceUI" and page.focus == "ScreenRoot/Window/Gallery" then
        local template = view.Entities["ScreenRoot/Window/Gallery/RosterGrid/Template"]
        local sample = isvalid(template) and template.Parent:GetChildByName("TourSample_Template_1") or nil
        local content = isvalid(sample) and sample:GetChildByName("MotionContent") or nil
        local name = isvalid(content) and content:GetChildByName("Band"):GetChildByName("Name") or nil
        local level = isvalid(content) and content:GetChildByName("Level") or nil
        local valid = isvalid(name) and isvalid(level) and name.EnabledInHierarchy and level.EnabledInHierarchy
            and name.TextGUIRendererComponent.Text ~= "" and level.TextGUIRendererComponent.Text ~= ""
        if not valid then failures=failures+1 end
        log("TOUR_VERIFY_SAMPLE populated=" .. tostring(valid))
    end
    if page.group == "ExpeditionMaintenanceUI" then
        local base = "ScreenRoot/Window/Gallery/"
        local instructor = page.focus == base .. "Instructors"
        local empty = page.focus == base .. "Empty"
        if instructor or empty then
            local valid = not active(base .. "RosterGrid") and not active(base .. "Quick")
            if instructor then
                for _, name in ipairs({"Filter0", "Filter1", "Filter2", "Sort"}) do
                    valid = valid and not active(base .. name)
                end
            end
            if not valid then failures = failures + 1 end
            log("TOUR_VERIFY_GALLERY focus=" .. page.focus .. " isolated=" .. tostring(valid))
        end
    end
    if page.group == "FacilityManagementUI" and
        (page.focus == "ScreenRoot/Window/ScoutFocusPanel" or page.focus == "ScreenRoot/Window/ScoutRevealOverlay") then
        local valid = not active("ScreenRoot/Window/Clinic") and active("ScreenRoot/Window/ScoutFocusPanel")
        if not valid then failures = failures + 1 end
        log("TOUR_VERIFY_SCOUT focus=" .. page.focus .. " isolated=" .. tostring(valid))
    end
    if page.group == "HeadquartersUI" and page.focus == "ScreenRoot/Window/ContentRoot/HOME" then
        local league = view.Entities["ScreenRoot/Window/ContentRoot/HOME/LeaguePanel"]
        local name = isvalid(league) and league:GetChildByName("TourSample_RowNameTemplate_1") or nil
        local nextName = isvalid(league) and league:GetChildByName("TourSample_RowNameTemplate_2") or nil
        local points = isvalid(league) and league:GetChildByName("TourSample_RowPointsTemplate_1") or nil
        local expectedName = nil
        for _, node in ipairs(view.GroupData.nodes or {}) do
            if node.path == "ScreenRoot/Window/ContentRoot/HOME/LeaguePanel/RowNameTemplate" then
                expectedName = node.sampleRows
            end
        end
        local valid = isvalid(name) and isvalid(nextName) and isvalid(points)
            and expectedName ~= nil and expectedName.spacing > 0
            and math.abs(name.UITransformComponent.anchoredPosition.x-128)<0.01
            and math.abs(points.UITransformComponent.anchoredPosition.x-565)<0.01
            and math.abs(name.UITransformComponent.anchoredPosition.y-expectedName.position.y)<0.01
            and math.abs(name.UITransformComponent.anchoredPosition.y-nextName.UITransformComponent.anchoredPosition.y-expectedName.spacing)<0.01
        if not valid then failures=failures+1 end
        log("TOUR_VERIFY_LEAGUE columns=" .. tostring(valid))
    end
    visited = visited + 1
    view:Control("Toolbar/Next"):SendEvent(ButtonClickEvent())
    wait(0.05)
end
progress.failures, progress.visited, progress.expected = failures, visited, view.Index
if visited < #view.Pages then
    log("TOUR_VERIFY_BATCH visited=" .. tostring(visited) .. " total=" .. tostring(#view.Pages) .. " failures=" .. tostring(failures))
    return
end
if view.Index ~= start then failures = failures + 1 end
view:Control("Toolbar/Previous"):SendEvent(ButtonClickEvent())
wait(0.1)
if view.Index ~= ((start-2) % #view.Pages)+1 then failures = failures + 1 end
view:Control("Toolbar/Next"):SendEvent(ButtonClickEvent())
wait(0.1)
log("TOUR_VERIFY_DONE visited=" .. tostring(visited) .. " failures=" .. tostring(failures) .. " nextPrevious=true readonly=true")
view._T.TourVerification = nil
