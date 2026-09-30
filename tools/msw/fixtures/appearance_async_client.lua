-- Maker client: real Navigate/button callbacks and read-only preview RPCs; no purchase or token spend.
local view = _CharacterDetailUILogic
local support = _CharacterAppearanceSelectionSupportLogic
local layout = _MaintenanceAppearanceLayoutLogic
local probe = {phase="OPEN", timer=0, deadline=45, elapsed=0}
view._T.appearanceAsyncProbe = probe
local finish = function(reason)
    if probe.timer > 0 then _TimerService:ClearTimer(probe.timer) end
    log("APFIX_DONE reason="..reason)
end
local button = function(key)
    layout:Control("AppearanceLayout/"..key):SendEvent(ButtonClickEvent())
end
_UIScreenStateLogic:Navigate("OPEN_APPEARANCE", view._T.appearanceAsyncCharacterId or "SCOUT_JOB_1")
probe.timer = _TimerService:SetTimerRepeat(function()
    if view._T.appearanceAsyncProbe ~= probe then finish("SUPERSEDED"); return end
    probe.deadline -= 0.25
    if probe.deadline <= 0 then finish("TIMEOUT_"..probe.phase); return end
    if _UIScreenStateLogic.CurrentScreen ~= "APPEARANCE" or not _UITransitionStatusLogic:IsIdle()
        or view.TargetCharacterId ~= "" or view:CurrentCharacter() == nil then return end
    if probe.phase == "OPEN" then
        if not support.PreviewReady then return end
        probe.tokens = view.Snapshot.appearanceTokens
        probe.originalHair = view:CurrentCharacter().appearance.hairIndex
        local resourceVersion=view.Snapshot.resourceDataVersion
        if type(resourceVersion)~='number' then finish('RESOURCE_VERSION_MISSING');return end
        local wallet={appearance_token=probe.tokens,dimension_crystal=view.Snapshot.dimensionCrystals}
        support:ApplyWalletProjection(view:GetAppearanceContext(),wallet,resourceVersion)
        support:ApplyWalletProjection(view:GetAppearanceContext(),wallet,resourceVersion-1)
        if view.Snapshot.resourceDataVersion~=resourceVersion then finish('WALLET_VERSION_REGRESSED');return end
        log('APFIX_WALLET versionGuard=true version='..tostring(resourceVersion))
        if support:CanApply(view:GetAppearanceContext()) then finish("SAVED_COMPARE_CAN_APPLY"); return end
        button("Shop")
        if support.PendingApply ~= nil or view.AppearanceConfirmPopup.Enable then finish("UNREADY_PURCHASE"); return end
        log("APFIX_UNREADY guarded=true saveEnabled="..tostring(layout:Control("AppearanceLayout/Save").ButtonComponent.Enable)
            .." shopEnabled="..tostring(layout:Control("AppearanceLayout/Shop").ButtonComponent.Enable))
        view:RequestAppearanceSnapshot()
        view:OnUpdate(8)
        if not view.SnapshotRetryReady or view.SnapshotRequestId ~= "" or view._T.appearanceLoading ~= true then finish("SNAPSHOT_TIMEOUT_NOT_LOCKED"); return end
        if not layout:Control("AppearanceLayout/After").ButtonComponent.Enable
            or layout:Control("AppearanceLayout/Save").ButtonComponent.Enable
            or layout:Control("AppearanceLayout/Presets/Save").ButtonComponent.Enable then finish("SNAPSHOT_RETRY_CONTROL"); return end
        log("APFIX_SNAPSHOT_TIMEOUT locked=true retryEnabled=true text="..view.StatusText.Text)
        probe.phase="SNAPSHOT_DELAY";probe.elapsed=0
        return
    end
    if probe.phase == "SNAPSHOT_DELAY" then
        probe.elapsed += 0.25
        if probe.elapsed < 1 then return end
        if view._T.appearanceLoading ~= true then finish("OLD_SNAPSHOT_ACCEPTED"); return end
        button("After");probe.phase="SNAPSHOT_RECOVERY"
        return
    end
    if probe.phase == "SNAPSHOT_RECOVERY" then
        if view._T.appearanceLoading == true or view.SnapshotRequestId ~= "" or not support.PreviewReady then return end
        log("APFIX_SNAPSHOT recovered=true retryCleared="..tostring(not view.SnapshotRetryReady))
        button("After")
        support:OnUpdate(8)
        if support.PreviewReady or view.AppearancePreviewActionId ~= "" then finish("TIMEOUT_NOT_INVALIDATED"); return end
        log("APFIX_TIMEOUT recovered=true text="..view.StatusText.Text)
        probe.phase="DELAY";probe.elapsed=0
        return
    end
    if probe.phase == "DELAY" then
        probe.elapsed += 0.25
        if probe.elapsed < 1 then return end
        if support.PreviewReady then finish("LATE_RESPONSE_READY"); return end
        button("After");probe.phase="RECOVERY"
        return
    end
    if probe.phase == "RECOVERY" then
        if not support:CanApply(view:GetAppearanceContext()) then return end
        log("APFIX_PREVIEW recovered=true selectionMatches="..tostring(support.ReadySelectionCode==support:AppearanceSelectionCode(view:GetAppearanceContext())))
        layout:SelectCategory(1);probe.phase="HAIR_PAGE"
        return
    end
    if probe.phase == "HAIR_PAGE" then
        local page=layout.PageData
        if layout.PageRequestId ~= "" or page == nil or page.category ~= "HAIR" or #page.options < 3 then return end
        local first=page.options[2].index~=probe.originalHair and 2 or 1
        local last=page.options[3].index~=probe.originalHair and 3 or 1
        probe.expectedRuid=page.options[last].ruid
        button("Cards/Card"..tostring(first));button("Cards/Card"..tostring(last))
        if support.PreviewReady then finish("RAPID_SELECTION_READY"); return end
        if not support:HasUnsavedSelection(view:GetAppearanceContext()) then finish('LOADING_DRAFT_NOT_DIRTY');return end
        log('APFIX_DRAFT_LOADING dirty=true')
        probe.phase="LATEST"
        return
    end
    if probe.phase == "LATEST" then
        if not support:CanApply(view:GetAppearanceContext()) then return end
        if support.ReadySelectionCode ~= support:AppearanceSelectionCode(view:GetAppearanceContext())
            or view.AvatarPreview.Entity.CostumeManagerComponent.CustomHairEquip ~= probe.expectedRuid then finish("LATEST_MISMATCH"); return end
        log("APFIX_LATEST matched=true hair="..tostring(view.HairIndex))
        local readyCode=support.ReadySelectionCode
        local localeEvent=UIPresentationEvent()
        localeEvent.Topic="LOCALIZATION";localeEvent.Action="LOCALE_CHANGED";localeEvent.PayloadJson="{}"
        _UserService.LocalPlayer:SendEvent(localeEvent)
        if not support.PreviewReady or support.ReadySelectionCode~=readyCode
            or view.AvatarPreview.Entity.CostumeManagerComponent.CustomHairEquip~=probe.expectedRuid then finish("LOCALE_RESET_DRAFT");return end
        log("APFIX_LOCALE draftPreserved=true")
        button("Current")
        if support:CanApply(view:GetAppearanceContext()) then finish("COMPARE_PAID_ENABLED"); return end
        if not support:HasUnsavedSelection(view:GetAppearanceContext()) then finish('COMPARISON_HID_DIRTY_DRAFT');return end
        log('APFIX_DRAFT_COMPARE dirty=true')
        button("Reset");probe.phase="RESET"
        return
    end
    if probe.phase == "RESET" then
        if not support.PreviewReady then return end
        if view.Snapshot.appearanceTokens ~= probe.tokens or support.PendingApply ~= nil then finish("WALLET_CHANGED"); return end
        if support:HasUnsavedSelection(view:GetAppearanceContext()) then finish('RESET_DRAFT_DIRTY');return end
        log("APFIX_RESET tokensUnchanged=true noPaidRequest=true")
        finish("PASS")
    end
end, 0.25)
