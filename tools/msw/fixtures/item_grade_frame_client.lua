-- Read-only item presentation: real routes/list renderers and temporary native bag cells. No purchases/run start.
local probe={phase="WAREHOUSE",elapsed=0,timer=0,checks=0}
local stop=function(reason)
    if probe.timer>0 then _TimerService:ClearTimer(probe.timer) end
    log("ITEMFRAME_DONE reason="..reason.." checks="..tostring(probe.checks))
end
local inspect=function(root,label)
    local count=0
    for _,line in ipairs(root:GetChildComponentsByTypeName("MOD.Core.LineGUIRendererComponent",true)) do
        if line.Entity.Name=="GradeFrame" and line.Entity.EnabledInHierarchy then
            if line.Points.Count~=32 or not line.Loop then return false end
            count+=1
        end
    end
    if count<1 then return false end
    probe.checks+=1
    log("ITEMFRAME_SURFACE screen="..label.." visible="..tostring(count).." rounded=true")
    return true
end
_UIScreenStateLogic:Navigate("OPEN_WAREHOUSE","")
probe.timer=_TimerService:SetTimerRepeat(function()
    probe.elapsed+=0.25
    if probe.elapsed>45 then stop("TIMEOUT_"..probe.phase);return end
    if not _UITransitionStatusLogic:IsIdle() then return end
    if probe.phase=="WAREHOUSE" then
        if _UIScreenStateLogic.CurrentScreen~="MANAGEMENT" then return end
        local root=_EntityService:GetEntityByPath("/ui/ExpeditionMaintenanceUI/ScreenRoot")
        if not inspect(root,"WAREHOUSE") then return end
        local template=_EntityService:GetEntityByPath("/ui/ManualExplorationUI/ScreenRoot/Window/InventoryRoot/ItemTemplate")
        local cell=_SpawnService:SpawnByEntity(template,"ItemFrameVerifyBag",Vector3.zero,root)
        if not isvalid(cell) then stop("CLONE_FAILED");return end
        local icon=cell:GetChildByName("Icon",false)
        local frame=icon:GetChildByName("GradeFrame",false)
        local ok=true
        for _,grade in ipairs({"COMMON","RARE","EPIC","LEGENDARY","ULTIMATE"}) do
            _ItemGradePresentationLogic:ApplyStripe(icon,grade)
            local color=Color.FromHexCode(_ItemGradePresentationLogic:FrameColorHex(grade))
            local line=frame.LineGUIRendererComponent
            ok=ok and frame.Enable and line.Points.Count==32 and line.Loop
                and line.Points[1].Color.r==color.r and line.Points[1].Color.g==color.g and line.Points[1].Color.b==color.b
        end
        _ManualExplorationInventoryPresentationLogic:ApplyInventoryCell(nil,cell,{resourceId="high_mana_stone",quantity=2})
        local epic=Color.FromHexCode("#347ECC")
        ok=ok and frame.Enable and frame.LineGUIRendererComponent.Points[1].Color.b==epic.b
            and cell:GetChildByName("Quantity",false).TextGUIRendererComponent.Text=="2"
            and not cell:GetChildByName("ExplorationGradeStrip",false).Enable
        _ManualExplorationInventoryPresentationLogic:ApplyInventoryCell(nil,cell,nil)
        ok=ok and not frame.Enable and not icon.Enable and not cell.ButtonComponent.Enable
            and cell:GetChildByName("Quantity",false).TextGUIRendererComponent.Text==""
        cell:Destroy()
        if not ok then stop("NATIVE_BAG_OR_PALETTE_FAILED");return end
        probe.checks+=1
        log("ITEMFRAME_BAG nativeRenderer=true palette=5 emptyCleared=true noGameMutation=true")
        local equipment=0
        for id,entry in pairs(_PresentationAssetCatalogLogic.EquipmentVisuals) do
            if entry.equipmentLevel==nil or _ItemGradePresentationLogic:ResolveGrade(id,"EQUIPMENT",0)
                ~=_ItemGradePresentationLogic:LevelGrade(entry.equipmentLevel) then stop("PUBLIC_EQUIPMENT_LEVEL");return end
            equipment+=1
        end
        probe.checks+=1
        log("ITEMFRAME_EQUIPMENT publicLevels="..tostring(equipment).." clientResolved=true")
        probe.phase="SHOP"
        _UIScreenStateLogic:Navigate("OPEN_SHOP","")
        return
    end
    if probe.phase=="SHOP" then
        if _UIScreenStateLogic.CurrentScreen~="SHOP" then return end
        if _ShopUILogic.Category~="CASH" then
            _ShopUILogic.CashTabButton.Entity:SendEvent(ButtonClickEvent())
            return
        end
        local root=_EntityService:GetEntityByPath("/ui/ShopUI/ScreenRoot")
        if not inspect(root,"SHOP") then return end
        _ShopUILogic.ProductButton1.Entity:SendEvent(ButtonClickEvent())
        local icon=_ShopUILogic.ConfirmIcon.Entity
        local frame=icon:GetChildByName("GradeFrame",false)
        local confirmed=_ShopUILogic.ConfirmPopup.Enable and frame.EnabledInHierarchy
            and frame.LineGUIRendererComponent.Points.Count==32 and frame.LineGUIRendererComponent.Loop
        _ShopUILogic.ConfirmNoButton.Entity:SendEvent(ButtonClickEvent())
        if not confirmed then stop("SHOP_CONFIRM_FRAME");return end
        probe.checks+=1
        log("ITEMFRAME_CONFIRM borderVisible=true purchaseSubmitted=false")
        stop("PASS")
    end
end,0.25)
