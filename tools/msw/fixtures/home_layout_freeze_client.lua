-- Read-only UI regression: startup commitment and repeated management/shop returns.
local probe = {phase="HOME", index=0, timer=0, started=_UtilLogic.ElapsedSeconds, samples=0, baseline=nil}
local actions = {"OPEN_MANAGEMENT", "OPEN_PRODUCT_HOME", "OPEN_SHOP", "OPEN_PRODUCT_HOME",
    "OPEN_MANAGEMENT", "OPEN_PRODUCT_HOME", "OPEN_SHOP", "OPEN_PRODUCT_HOME"}
local expected = {OPEN_MANAGEMENT="MANAGEMENT", OPEN_PRODUCT_HOME="PRODUCT_HOME", OPEN_SHOP="SHOP"}
local function finish(reason)
    _TimerService:ClearTimer(probe.timer)
    log("HOMEFREEZE_DONE reason=" .. reason .. " routes=" .. tostring(probe.index) .. " samples=" .. tostring(probe.samples))
end
local function fingerprint()
    local base="/ui/HeadquartersUI/ScreenRoot/Window/"
    local values={}
    for _, path in ipairs({"ContentRoot/HOME/ManagementButton", "ContentRoot/HOME/ManualButton",
        "ContentRoot/HOME/WarehouseButton", "ContentRoot/HOME/ShopButton", "ContentRoot/HOME/ScoutButton", "ObjectivesButton",
        "SettingsButton", "StateText", "MiniGameTestButton"}) do
        local button=_EntityService:GetEntityByPath(base .. path)
        if not isvalid(button) then return "MISSING:" .. path end
        local t=button.UITransformComponent
        local label=button.TextGUIRendererComponent
        table.insert(values,string.format("%.6f:%.6f:%.6f:%.6f:%.6f:%.6f:%.6f:%s",
            t.RectSize.x,t.RectSize.y,t.UIScale.x,t.UIScale.y,t.anchoredPosition.x,t.anchoredPosition.y,label.FontSize,tostring(label.BestFit)))
        for _, corner in ipairs(t:GetWorldCorners()) do
            table.insert(values,string.format("%.4f:%.4f",corner.x,corner.y))
        end
        local icon=button:GetChildByName("ThemeIcon",false)
        if isvalid(icon) then
            local i=icon.UITransformComponent
            table.insert(values,string.format("%.6f:%.6f:%.6f:%.6f:%.6f:%.6f",i.RectSize.x,i.RectSize.y,
                i.UIScale.x,i.UIScale.y,i.anchoredPosition.x,i.anchoredPosition.y))
            for _, corner in ipairs(i:GetWorldCorners()) do
                table.insert(values,string.format("%.4f:%.4f",corner.x,corner.y))
            end
        end
    end
    return table.concat(values,"|")
end
_UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME", "")
probe.timer = _TimerService:SetTimerRepeat(function()
    if _UtilLogic.ElapsedSeconds-probe.started>45 then finish("TIMEOUT");return end
    if probe.baseline~=nil then
        probe.samples=probe.samples+1
        if fingerprint()~=probe.baseline then finish("GEOMETRY_CHANGED");return end
    end
    if not _UITransitionStatusLogic:IsIdle() then return end
    if probe.phase=="HOME" then
        if _UIScreenStateLogic.CurrentScreen~="PRODUCT_HOME" then return end
        if not _UIViewportLayoutLogic.LayoutFrozen then finish("NOT_FROZEN");return end
        probe.baseline=fingerprint()
        if string.find(probe.baseline,"MISSING:",1,true) then finish(probe.baseline);return end
        log("HOMEFREEZE_CAPTURE frozen=true controls=9 viewport=".._UIViewportLayoutLogic.ViewportKey)
        probe.phase="ROUTES"
    elseif probe.index>0 and _UIScreenStateLogic.CurrentScreen~=expected[actions[probe.index]] then
        finish("OWNER_MISMATCH");return
    end
    if probe.index>=#actions then finish("PASS");return end
    probe.index=probe.index+1
    _UIScreenStateLogic:Navigate(actions[probe.index], "")
end, 0.05)
