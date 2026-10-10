-- Maker client: Navigate OPEN_WAREHOUSE and require TRANSITION_DONE + first-page fill logs.
-- Uses detached 160-row display DTOs, restores both lists, and sends no mutation RPC.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL" and _UIScreenStateLogic.CurrentScreen == "MANAGEMENT", "wrong verification screen")
local p = _ExpeditionMaintenanceGridPresenterLogic
local warehouse = _WarehousePresentationLogic
local function check(equipment)
    local grid = equipment and p.EquipmentGridView or p.GrowthItemGridView
    local original = _MasterDataValueLogic:CopyValue(equipment and p.EquipmentGridSlots or p.GrowthDto)
    local source = equipment and original or original.slots
    assert(#source > 0, "no source DTO")
    local template = grid.ItemEntity
    local category = equipment and p.EquipmentGridCategory or p.StorageCategory
    local selected = equipment and p.OnEquipmentSelected or p.OnGrowthSelected
    local active = equipment and p.EquipmentActiveQuery or p.IsStorageActive
    local function prepare()
        if equipment then p:PrepareEquipmentReveal() else p:PrepareStorageReveal() end
    end
    local function configure(data)
        if equipment then p:SupportConfigureEquipmentGrid(data, category, selected, active)
        else p:SupportConfigureGrowthGrid(template, data, selected, active, category) end
    end
    local rows = {}
    for index = 1, 160 do
        local row = _MasterDataValueLogic:CopyValue(source[(index - 1) % #source + 1])
        if equipment then row.itemId = "review-ui-only-" .. tostring(index) end
        row.selected = false
        rows[index] = row
    end
    local data = equipment and rows or _MasterDataValueLogic:CopyValue(original)
    if not equipment then data.slots = rows; data.selectedSlotIndex = 0 end
    local owner = equipment and "EQUIPMENT" or "STORAGE"
    local success, failure = pcall(function()
        prepare()
        assert(grid.UseScroll == false, "pointer scroll not locked")
        warehouse:ConfigureWarehouseGrid(grid, grid.Entity.UITransformComponent.RectSize.x)
        assert(grid.UseScroll == false, "geometry overwrote scroll lock")
        configure(data)
        grid:SetScrollPositionByItemIndex(100)
        for attempt = 1, 200 do
            local visibleNow = equipment and p.EquipmentVisibleByIndex or p.GrowthVisibleByIndex
            if grid.Entity.CanvasGroupComponent.GroupAlpha == 1 and grid.UseScroll and isvalid(visibleNow[1]) then break end
            wait(0.1)
        end
        local position = grid:GetScrollNormalizedPosition(UITransformAxis.Vertical)
        local canvas = grid.Entity.CanvasGroupComponent
        assert(canvas.GroupAlpha == 1 and grid.UseScroll, "list remained hidden or locked")
        local visible = equipment and p.EquipmentVisibleByIndex or p.GrowthVisibleByIndex
        assert(isvalid(visible[1]), "first cell missing")
        log("[VRF] REVIEW_SCROLL_RECOVERED owner=" .. owner .. " alpha=" .. tostring(canvas.GroupAlpha)
            .. " scroll=" .. tostring(grid.UseScroll) .. " position=" .. tostring(position))
        grid:SetScrollPositionByItemIndex(100)
        wait(1.0)
        visible = equipment and p.EquipmentVisibleByIndex or p.GrowthVisibleByIndex
        local first = 9999
        for index, entity in pairs(visible or {}) do if isvalid(entity) then first = math.min(first, index) end end
        assert(first > 1 and first < 9999, "normal scrolling did not resume")
        assert(canvas.GroupAlpha == 1, "scroll hid a visible list")
        log("[VRF] REVIEW_SCROLL_NORMAL owner=" .. owner .. " firstBound=" .. tostring(first))
        local empty = equipment and {} or _MasterDataValueLogic:CopyValue(original)
        if not equipment then empty.slots = {}; empty.selectedSlotIndex = 0 end
        prepare(); configure(empty)
        wait(0.1)
        assert(grid.TotalCount == 0 and canvas.GroupAlpha == 1 and grid.UseScroll, "empty list stayed locked")
        log("[VRF] REVIEW_SCROLL_EMPTY owner=" .. owner .. " visible=true unlocked=true")
    end)
    prepare(); configure(original)
    wait(1.5)
    assert(grid.TotalCount == #source and grid.Entity.CanvasGroupComponent.GroupAlpha == 1 and grid.UseScroll, "original rows not restored")
    log("[VRF] REVIEW_SCROLL_RESTORED owner=" .. owner .. " total=" .. tostring(grid.TotalCount)
        .. " probeOk=" .. tostring(success) .. " failure=" .. tostring(failure or ""))
    if not success then log_error("[VRF] REVIEW_SCROLL_FAILED " .. tostring(failure)) end
    return success
end
local equipmentOk = check(true)
warehouse:SelectCategory("CONSUMABLE")
wait(2)
local storageOk = check(false)
warehouse:SelectCategory("WEAPON")
wait(1.5)
if equipmentOk and storageOk then log("[VRF] REVIEW_SCROLL_FIX_PASS lists=2 recovery=true normalScroll=true empty=true restored=true") end
