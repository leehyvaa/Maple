-- Maker-only visual regression. Uses registered navigation and menu button callbacks;
-- practice previews never start a live expedition or grant rewards.
local failures = 0
local function check(ok, name)
    if not ok then failures = failures + 1 log_error("RECOVERY_FAIL " .. name) end
end
local function owned(screen)
    for i = 1, 150 do
        if _UIScreenStateLogic.CurrentScreen == screen and _UITransitionStatusLogic:IsIdle() then return true end
        wait(0.1)
    end
    check(false, "owner:" .. screen)
    return false
end
local base = "/ui/ManualExplorationUI/ScreenRoot/ActivityRoot/MiniGamePopup/"
local function part(path) return _EntityService:GetEntityByPath(base .. path) end
local function order(back, front)
    check(_UILogic:GetSiblingIndex(part(back).UITransformComponent)
        < _UILogic:GetSiblingIndex(part(front).UITransformComponent), "order:" .. back .. "<" .. front)
end
for _, kind in ipairs({"ARROW_DODGE", "SPIKE_PATH", "MINING", "LOCKPICK"}) do
    _UIScreenStateLogic:Navigate("OPEN_MINIGAME_TEST", "")
    if not owned("MINIGAME_TEST") then return end
    _MiniGameTestUILogic:SelectKind(kind)
    _MiniGameTestUILogic:RequestPreview()
    for i = 1, 100 do
        if _MiniGameTestUILogic.Preview ~= nil and _MiniGameTestUILogic.Preview.kind == kind then break end
        wait(0.1)
    end
    if _MiniGameTestUILogic.Preview == nil or _MiniGameTestUILogic.Preview.kind ~= kind then check(false, "preview:" .. kind) return end
    local description = _MiniGameTestUILogic:Part("Description").TextGUIRendererComponent.Text
    check(string.find(description, "ui.minigame", 1, true) == nil, "description:" .. kind)
    local preview = _MiniGameTestUILogic:Part("Preview").TextGUIRendererComponent.Text
    check(string.find(preview, "ui.minigame", 1, true) == nil, "preview-copy:" .. kind)
    _UIScreenStateLogic:Navigate("START_MINIGAME_TEST", "")
    if not owned("MINIGAME_TEST_RUN") then return end
    check(part("InputHint").EnabledInHierarchy, "input-hint:" .. kind)
    order("HeaderPlate", "GameTitle")
    if kind == "ARROW_DODGE" then
        check(part("ArrowPanel/Player/Cloak").EnabledInHierarchy, "arrow-player")
        check(part("ArrowPanel/Player/Cloak").PolygonGUIRendererComponent.Color.a > 0, "arrow-player-alpha")
        for i = 1, 6 do
            check(isvalid(part("ArrowPanel/Telegraph" .. tostring(i) .. "/Lane")), "warning-lane:" .. tostring(i))
            check(isvalid(part("ArrowPanel/Arrow" .. tostring(i) .. "/Head")), "arrow-head:" .. tostring(i))
        end
        order("ArrowPanel/Arena", "ArrowPanel/Player")
    elseif kind == "SPIKE_PATH" then
        check(isvalid(part("SpikePanel/DragCursor/Core")), "drag-cursor")
        check(part("SpikePanel/DragCursor/Core").PolygonGUIRendererComponent.Color.a > 0, "drag-cursor-alpha")
        order("SpikePanel/Board", "SpikePanel/DragCursor")
    elseif kind == "MINING" then
        for i = 1, 3 do check(part("MiningPanel/OreArt/Crystal" .. tostring(i)).EnabledInHierarchy, "ore-crystal:" .. tostring(i)) end
        check(part("MiningPanel/Gauge/Needle/Head").EnabledInHierarchy, "mining-needle")
    else
        check(part("LockPanel/Track/Needle/Tip").EnabledInHierarchy, "lock-needle")
        check(part("LockPanel/LegendPerfect").EnabledInHierarchy, "lock-legend")
    end
    log("RECOVERY_GAME kind=" .. kind .. " failures=" .. tostring(failures)
        .. " input=" .. part("InputHint").TextGUIRendererComponent:GetLocalizedText())
end
_UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME", "")
if not owned("PRODUCT_HOME") then return end
for _, path in ipairs({"AdminButton", "MiniGameTestButton", "SkillShowcaseButton", "ObjectivesButton", "ContentRoot/HOME/LeagueStartButton"}) do
    local e = _EntityService:GetEntityByPath("/ui/HeadquartersUI/ScreenRoot/Window/" .. path .. "/ThemeIcon")
    check(isvalid(e) and e.EnabledInHierarchy and e.SpriteGUIRendererComponent.ImageRUID.DataId ~= "", "home-icon:" .. path)
end
log("RECOVERY_VISUAL_DONE failures=" .. tostring(failures))

-- Shop and dispatch: preview only, never purchase or confirm/save the selected squad.
_UIScreenStateLogic:Navigate("OPEN_SHOP", "")
if not owned("SHOP") then return end
_ShopUILogic:SetCategory("SUPPLY")
for i = 1, 100 do if #_ShopUILogic.VisibleProducts > 0 then break end wait(0.1) end
local visibleFrames = 0
for i = 1, 6 do
    local frame = _EntityService:GetEntityByPath("/ui/ShopUI/ScreenRoot/Window/ProductCard" .. tostring(i) .. "/IconFrame/GradeFrame")
    if frame.EnabledInHierarchy then
        local bands, active = 0, 0
        for j = 1, 12 do
            local band = frame:GetChildByName("Shade" .. tostring(j))
            if isvalid(band) then bands = bands + 1 if band.EnabledInHierarchy then active = active + 1 end end
        end
        check(bands == 12 and active > 1, "shop-band:" .. tostring(i))
        visibleFrames = visibleFrames + 1
        log("RECOVERY_SHOP card=" .. tostring(i) .. " bands=" .. tostring(bands) .. " active=" .. tostring(active))
    end
end
check(visibleFrames > 0, "shop-visible-products")
_ShopUILogic:OpenPurchaseConfirm(1)
wait(0.1)
local confirm = _EntityService:GetEntityByPath("/ui/ShopUI/ScreenRoot/ConfirmPopup/Panel/IconFrame/GradeFrame")
check(confirm.EnabledInHierarchy and #confirm.Children:ToTable() == 12, "shop-confirm-bands")
_ShopUILogic:CloseConfirmPopup()
_UIScreenStateLogic:Navigate("OPEN_DUNGEON_EXPEDITION", "")
if not owned("DUNGEON_EXPEDITION") then return end
local view = _ExpeditionDispatchUILogic
for i = 1, 100 do if view.RequestPhase == "IDLE" then break end wait(0.1) end
if view.CurrentStep == "DUNGEON" then view:ConfirmCurrentStep() end
for i = 1, 100 do if view.CurrentStep == "MEMBERS" and view.RequestPhase == "IDLE" then break end wait(0.1) end
check(view.CurrentStep == "MEMBERS", "dispatch-members")
local chart = _EntityService:GetEntityByPath("/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/SquadAnalysis")
for i = 1, 6 do
    local row = chart:GetChildByName("Stat" .. tostring(i))
    local value = row:GetChildByName("Value")
    local fill = row:GetChildByName("Bar"):GetChildByName("Fill")
    check(value.EnabledInHierarchy and tonumber(value.TextGUIRendererComponent.Text) ~= nil, "stat-value:" .. tostring(i))
    check(fill.UITransformComponent.AnchorsMax.x >= 0 and fill.UITransformComponent.AnchorsMax.x <= 1, "stat-ratio:" .. tostring(i))
    log("RECOVERY_STAT row=" .. tostring(i) .. " value=" .. value.TextGUIRendererComponent.Text
        .. " ratio=" .. tostring(fill.UITransformComponent.AnchorsMax.x))
end
_UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME", "")
if not owned("PRODUCT_HOME") then return end
log("RECOVERY_ALL_DONE failures=" .. tostring(failures))
