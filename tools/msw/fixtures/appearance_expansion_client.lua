-- Run in Maker client with a loaded account. Pages and previews only; no purchases or token spending.
-- Set CharacterDetailUILogic._T.appearanceExpansionCharacterId first if a specific member is needed.
local view = _CharacterDetailUILogic
local characterId = view._T.appearanceExpansionCharacterId or "SCOUT_JOB_1"
local layout = _MaintenanceAppearanceLayoutLogic
local support = _CharacterAppearanceSelectionSupportLogic
local probe = {category=1, phase="OPEN", timer=0, deadline=80, checked=0, previews=0}
view._T.appearanceExpansionProbe = probe
local finish = function(reason)
    if probe.timer > 0 then _TimerService:ClearTimer(probe.timer) end
    log("APX_DONE reason="..reason.." categories="..tostring(probe.checked).." previews="..tostring(probe.previews))
end
_UIScreenStateLogic:Navigate("OPEN_APPEARANCE", characterId)
probe.timer = _TimerService:SetTimerRepeat(function()
    if view._T.appearanceExpansionProbe ~= probe then finish("SUPERSEDED"); return end
    probe.deadline -= 0.25
    if probe.deadline <= 0 then finish("TIMEOUT_"..probe.phase); return end
    if _UIScreenStateLogic.CurrentScreen ~= "APPEARANCE" or view.TargetCharacterId ~= ""
        or view:CurrentCharacter() == nil then return end
    if probe.phase == "OPEN" then
        if not support.PreviewReady then return end
        probe.original = view:CurrentCharacter().appearance
        probe.tokens = view.Snapshot.appearanceTokens
        probe.phase = "REQUEST"
    end
    if probe.phase == "REQUEST" then
        layout:SelectCategory(probe.category)
        probe.key = layout:PageCategoryKey()
        probe.phase = "PAGE"
        return
    end
    if probe.phase == "PAGE" then
        local page = layout.PageData
        if layout.PageRequestId ~= "" or page == nil or page.category ~= probe.key then return end
        if #page.options < 1 then finish("EMPTY_PAGE_"..probe.key); return end
        probe.checked += 1
        log("APX_PAGE key="..probe.key.." count="..tostring(#page.options).." total="..tostring(page.totalCount)
            .." label="..layout:Control("AppearanceLayout/Category").TextGUIRendererComponent.Text)
        if (probe.category >= 11 or probe.category <= 2) and #page.options > 1 then
            local position = probe.category <= 2 and 1 or 2
            local option = page.options[position]
            probe.expected = option.ruid
            layout:SelectOption(position)
            probe.phase = "PREVIEW"
            return
        end
        probe.phase = "NEXT"
    end
    if probe.phase == "PREVIEW" then
        if not support.PreviewReady or layout.PageRequestId ~= "" then return end
        local field = ({[1]="CustomHairEquip",[2]="CustomFaceEquip",[11]="CustomBodyEquip",[12]="CustomFaceAccessoryEquip",[13]="CustomEyeAccessoryEquip",
            [14]="CustomEarAccessoryEquip",[15]="CustomEarEquip",[16]="CustomHairEquip",[17]="CustomFaceEquip"})[probe.category]
        local costume = view.AvatarPreview.Entity.CostumeManagerComponent
        if costume[field] ~= probe.expected then finish("RUID_MISMATCH_"..probe.key); return end
        probe.previews += 1
        log("APX_PREVIEW key="..probe.key.." matched=true ruid="..probe.expected)
        probe.phase = "NEXT"
    end
    if probe.phase == "NEXT" then
        if probe.category < 17 then
            probe.category += 1; probe.phase = "REQUEST"
        else
            layout:Control("AppearanceLayout/Reset"):SendEvent(ButtonClickEvent())
            probe.phase = "RESET"
        end
        return
    end
    if probe.phase == "RESET" then
        if not support.PreviewReady then return end
        local costume = view.AvatarPreview.Entity.CostumeManagerComponent
        for _,slot in ipairs({{"CustomBodyEquip","bodyRuid"},{"CustomEarEquip","earRuid"},
            {"CustomEarAccessoryEquip","earAccessoryRuid"},{"CustomEyeAccessoryEquip","eyeAccessoryRuid"},
            {"CustomFaceAccessoryEquip","faceAccessoryRuid"},{"CustomHairEquip","hairRuid"},{"CustomFaceEquip","faceRuid"}}) do
            if costume[slot[1]] ~= (probe.original[slot[2]] or "") then finish("RESET_MISMATCH_"..slot[1]); return end
        end
        if view.Snapshot.appearanceTokens ~= probe.tokens then finish("TOKEN_CHANGED"); return end
        log("APX_RESET matched=true tokensUnchanged=true")
        finish("PASS")
    end
end, 0.25)
