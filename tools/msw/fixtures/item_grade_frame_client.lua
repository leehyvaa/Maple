-- Read-only item presentation: real routes/list renderers and temporary native bag cells. No purchases/run start.
local probe={phase="WAREHOUSE",elapsed=0,timer=0,checks=0}
local nativeOnly=false -- Set true only for isolated rendering checks when unrelated catalog loading is blocked.
local stop=function(reason)
    if probe.timer>0 then _TimerService:ClearTimer(probe.timer) end
    log("ITEMFRAME_DONE reason="..reason.." checks="..tostring(probe.checks).." nativeOnly="..tostring(nativeOnly))
end
local inspect=function(root,label)
    local count=0
    for _,raster in ipairs(root:GetChildComponentsByTypeName("MOD.Core.PixelGUIRendererComponent",true)) do
        if raster.Entity.Name=="GradeFrame" and raster.Entity.EnabledInHierarchy then
            local frame=raster.Entity
            local cx=math.ceil(raster.Width/2)
            if raster:GetPixel(cx,raster.Height).a~=0 or math.abs(raster:GetPixel(cx,1).a-0.96)>0.005 then return false end
            local owner=frame.Parent.Name=="MotionContent" and frame.Parent.Parent or frame.Parent
            local rect,slot=frame.UITransformComponent.RectSize,owner.UITransformComponent.RectSize
            if rect.x~=slot.x-4 or rect.y~=math.floor(slot.y*0.1533168+0.5) then return false end
            local y=frame.UITransformComponent.anchoredPosition.y
            if math.abs(y-rect.y/2-(-slot.y/2+5))>0.001 or y+rect.y/2>=0 then return false end
            if raster.Width~=math.ceil(rect.x) or raster.Height~=math.ceil(rect.y) then return false end
            local previousAlpha,previousRed=1,0
            for y=1,raster.Height do
                local pixel=raster:GetPixel(cx,y)
                if pixel.a>previousAlpha+0.001 or pixel.r<previousRed-0.001 then return false end
                for x=7,raster.Width-6 do
                    if math.abs(raster:GetPixel(x,y).a-pixel.a)>0.001 then return false end
                end
                previousAlpha,previousRed=pixel.a,pixel.r
            end
            if raster:GetPixel(1,1).a~=0 or raster:GetPixel(raster.Width,1).a~=0 then return false end
            local arc=raster:GetPixel(4,1).a
            if arc<=0 or arc>=0.96 then return false end
            if raster.Height==17 and raster:GetPixel(cx,10).a>=0.55 then return false end
            count+=1
        end
    end
    if count<1 then return false end
    probe.checks+=1
    log("ITEMFRAME_SURFACE screen="..label.." visible="..tostring(count).." gridOnly=true bottomOnly=true roundedBottom=true bottomInset=5 fainterMiddle=true sameFadeEnd=true")
    return true
end
_UIScreenStateLogic:Navigate("OPEN_WAREHOUSE","")
probe.timer=_TimerService:SetTimerRepeat(function()
    probe.elapsed+=0.25
    if probe.elapsed>45 then stop("TIMEOUT_"..probe.phase);return end
    if not _UITransitionStatusLogic:IsIdle() then return end
    if probe.phase=="WAREHOUSE" then
        if _UIScreenStateLogic.CurrentScreen~="MANAGEMENT" then return end
        if _UIProgressiveFillLogic:IsOpen("WAREHOUSE_EQUIPMENT") or _UIProgressiveFillLogic:IsOpen("WAREHOUSE_STORAGE") then return end
        local root=_EntityService:GetEntityByPath("/ui/ExpeditionMaintenanceUI/ScreenRoot")
        if not nativeOnly and not inspect(root,"WAREHOUSE") then return end
        local template=_EntityService:GetEntityByPath("/ui/ManualExplorationUI/ScreenRoot/Window/InventoryRoot/ItemTemplate")
        local cell=_SpawnService:SpawnByEntity(template,"ItemFrameVerifyBag",Vector3.zero,root)
        if not isvalid(cell) then stop("CLONE_FAILED");return end
        local icon=cell:GetChildByName("Icon",false)
        local frame=cell:GetChildByName("GradeFrame",false)
        if not isvalid(frame) or frame.PixelGUIRendererComponent==nil then cell:Destroy();stop("BAG_TEMPLATE_STALE");return end
        cell.Enable=true
        local ok=true
        for _,grade in ipairs({"COMMON","RARE","EPIC","LEGENDARY","ULTIMATE"}) do
            _ItemGradePresentationLogic:ApplyStripe(icon,grade)
            local color=Color.FromHexCode(_ItemGradePresentationLogic:FrameColorHex(grade))
            local raster=frame.PixelGUIRendererComponent
            local pixel=raster:GetPixel(math.ceil(raster.Width/2),1)
            ok=ok and frame.Enable and math.abs(pixel.a-0.96)<0.005
                and pixel.r==color.r and pixel.g==color.g and pixel.b==color.b
        end
        icon.UITransformComponent.RectSize=Vector2(22,32)
        _ItemGradePresentationLogic:ApplyStripe(icon,"EPIC")
        ok=ok and frame.Parent==cell and not isvalid(icon:GetChildByName("GradeFrame",false))
            and frame.UITransformComponent.RectSize.x==108 and frame.UITransformComponent.RectSize.y==17
            and frame.UITransformComponent.anchoredPosition.y==-42.5
        cell.UITransformComponent.RectSize=Vector2(160,96)
        _ItemGradePresentationLogic:ApplyStripe(cell,"EPIC")
        ok=ok and frame.UITransformComponent.RectSize.x==156 and frame.UITransformComponent.RectSize.y==15
            and frame.UITransformComponent.anchoredPosition.y==-35.5
        cell.UITransformComponent.RectSize=Vector2(112,112)
        icon.UITransformComponent.RectSize=Vector2(84,84)
        _ManualExplorationInventoryPresentationLogic:ApplyInventoryCell(nil,cell,{resourceId="high_mana_stone",quantity=2})
        local epic=Color.FromHexCode("#347ECC")
        local raster=frame.PixelGUIRendererComponent
        ok=ok and frame.Enable and raster:GetPixel(math.ceil(raster.Width/2),1).b==epic.b
            and cell:GetChildByName("Quantity",false).TextGUIRendererComponent.Text=="2"
            and not cell:GetChildByName("ExplorationGradeStrip",false).Enable
        if nativeOnly then ok=ok and inspect(cell,"NATIVE_BAG") end
        _ManualExplorationInventoryPresentationLogic:ApplyInventoryCell(nil,cell,nil)
        ok=ok and not frame.Enable and not icon.Enable and not cell.ButtonComponent.Enable
            and cell:GetChildByName("Quantity",false).TextGUIRendererComponent.Text==""
        cell:Destroy()
        if not ok then stop("NATIVE_BAG_OR_PALETTE_FAILED");return end
        probe.checks+=1
        log("ITEMFRAME_BAG nativeRenderer=true palette=5 emptyCleared=true iconIndependent=true slotResize=true noGameMutation=true")
        local detail=_EntityService:GetEntityByPath("/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab/CurrentPanel/ItemIcon")
        local growth=_EntityService:GetEntityByPath("/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab/GrowthItemTooltip/IconBox")
        if _ItemGradePresentationLogic:GetGradeFrame(detail)~=nil or _ItemGradePresentationLogic:GetGradeFrame(growth)~=nil then stop("DETAIL_BORDER");return end
        log("ITEMFRAME_DETAILS gridOnly=true equipmentExcluded=true growthExcluded=true")
        local equipment=0
        for id,entry in pairs(_PresentationAssetCatalogLogic.EquipmentVisuals) do
            if entry.equipmentLevel==nil or _ItemGradePresentationLogic:ResolveGrade(id,"EQUIPMENT",0)
                ~=_ItemGradePresentationLogic:LevelGrade(entry.equipmentLevel) then stop("PUBLIC_EQUIPMENT_LEVEL");return end
            equipment+=1
        end
        probe.checks+=1
        log("ITEMFRAME_EQUIPMENT publicLevels="..tostring(equipment).." clientResolved=true")
        probe.phase="STORAGE"
        _WarehousePresentationLogic:SelectCategory("CONSUMABLE")
        return
    end
    if probe.phase=="STORAGE" then
        if _UIProgressiveFillLogic:IsOpen("WAREHOUSE_STORAGE") then return end
        local root=_EntityService:GetEntityByPath("/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab")
        if nativeOnly then
            _ExpeditionMaintenancePresenterLogic:ApplyGrowthItemDetailCard(_ExpeditionMaintenanceUILogic:BuildGrowthItemDetailPresenterView(),
                {name="UI verification",detail="",kind="MASTERY",count=1,usable=false,disabledReason="CHARACTER_REQUIRED",iconRuid=""})
        elseif not inspect(root,"CONSUMABLE") then return end
        local detail=root:GetChildByName("GrowthItemTooltip",false)
        local list=root:GetChildByName("StorageGridPanel",false)
        local d,l=detail.UITransformComponent,list.UITransformComponent
        local action=detail:GetChildByName("UseActionButton",false)
        if d.RectSize.y~=l.RectSize.y or d.anchoredPosition.y~=l.anchoredPosition.y
            or action.SpriteGUIRendererComponent.Type~=ImageType.Sliced
            or action.UITransformComponent.RectSize.y<156
            or math.abs(action.UITransformComponent.anchoredPosition.y-action.UITransformComponent.RectSize.y*action.UITransformComponent.UIScale.y/2-(-d.RectSize.y/2+16))>0.01 then
            stop("DETAIL_ALIGNMENT_OR_BUTTON_SLICE");return
        end
        log("ITEMFRAME_DETAIL_LAYOUT aligned=true y="..tostring(d.anchoredPosition.y).." height="..tostring(d.RectSize.y).." buttonSliced=true safeNativeHeight=true bottomPadding=16")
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
        if not nativeOnly and (_ShopUILogic:ProductAtSlot(1)==nil or not _ShopUILogic.ProductButton1.Entity.EnabledInHierarchy) then return end
        if _UIProgressiveFillLogic:IsOpen("SHOP") then return end
        local root=_EntityService:GetEntityByPath("/ui/ShopUI/ScreenRoot")
        for _,renderer in ipairs(root:GetChildComponentsByTypeName("MOD.Core.PixelGUIRendererComponent",true)) do
            if renderer.Entity.Name=="GradeFrame" then stop("SHOP_PRODUCT_BORDER");return end
        end
        for index=1,6 do
            local card=root:GetChildByName("Window",false):GetChildByName("ProductCard"..tostring(index),false)
            if isvalid(card:GetChildByName("GradeFrame",true)) then stop("SHOP_PRODUCT_BORDER");return end
        end
        probe.checks+=1
        log("ITEMFRAME_SHOP borderAbsent=true cards=6 entireShopExcluded=true")
        if nativeOnly then stop("PASS");return end
        _ShopUILogic.ProductButton1.Entity:SendEvent(ButtonClickEvent())
        local icon=_ShopUILogic.ConfirmIcon.Entity
        local frame=_ItemGradePresentationLogic:GetGradeFrame(icon)
        local confirmed=_ShopUILogic.ConfirmPopup.Enable and frame==nil
        _ShopUILogic.ConfirmNoButton.Entity:SendEvent(ButtonClickEvent())
        if not confirmed then stop("SHOP_CONFIRM_FRAME");return end
        probe.checks+=1
        log("ITEMFRAME_CONFIRM borderAbsent=true purchaseSubmitted=false")
        stop("PASS")
    end
end,0.25)
