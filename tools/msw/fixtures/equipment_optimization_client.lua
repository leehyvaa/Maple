-- Maker client. Navigate and real button callbacks; confirmation is cancelled without sending a mutation.
_UIScreenStateLogic:Navigate("OPEN_MANAGEMENT", "")
wait(1)
local elapsed = 0
while elapsed < 20 and (_UIScreenStateLogic.CurrentScreen ~= "MANAGEMENT"
    or not _UITransitionStatusLogic:IsIdle() or _ExpeditionMaintenanceUILogic.Snapshot == nil) do
    wait(0.25)
    elapsed = elapsed + 0.25
end
assert(_UIScreenStateLogic.CurrentScreen == "MANAGEMENT" and _UITransitionStatusLogic:IsIdle())
local view = _WarehouseItemDialogLogic
view:OpenEquipment("ACCESSORY")
local snapshot = _ExpeditionMaintenanceUILogic.Snapshot
local confirmed = false
for index, row in ipairs(view.Rows or {}) do
    local item = snapshot.inventory.items[row.itemId]
    local owner = _ExpeditionMaintenanceRosterPolicyLogic:EquippedOwnerCharacterId(snapshot, row.itemId)
    if (owner == "" or owner == view.TargetCharacterId) and not item.locked and (item.optimizedCharacterId or "") == "" then
        view.Page = math.floor((index - 1) / 12) + 1
        view:ShowPicker()
        view:Select(index)
        view:ConfirmOptimization()
        assert(view.Stage == "CONFIRM" and view.PendingKind == "OPTIMIZE")
        local text = view:Control("Confirm/Window/Message").TextGUIRendererComponent.Text
        assert(string.find(text, "10%", 1, true) ~= nil)
        assert(string.find(text, "ui.equipment.optimization", 1, true) == nil)
        log("OPTIMIZATION_CONFIRM_PASS text=" .. text)
        view:Back()
        assert(view.Stage == "PICKER" and view.PendingKind == "" and (item.optimizedCharacterId or "") == "")
        confirmed = true
        break
    end
end
assert(confirmed, "No eligible accessory available for confirmation verification")
local cell = view:Control("Picker/Window/EquipmentGrid/Template"):Clone("OptimizationVerification")
local row = { visible = true, itemId = "probe", equipmentLevel = 1, optimized = true, isEquipped = false }
_ExpeditionMaintenancePresenterLogic:ApplyEquipmentGridEntity(cell, row)
wait(0.1)
local content = cell:GetChildByName("MotionContent")
local mark = content:GetChildByName("OptimizationBadge")
assert(mark.Enable and mark:GetChildByName("Gold").PolygonGUIRendererComponent:IsDrawable())
assert(not content:GetChildByName("EquippedBadge").Enable)
local shown = mark.Enable
row.optimized = false
_ExpeditionMaintenancePresenterLogic:ApplyEquipmentGridEntity(cell, row)
wait(0.1)
local hidden = not mark.Enable
cell:Destroy()
assert(hidden)
view:Close()
log("OPTIMIZATION_CLIENT_PASS confirmationCancelled=true badgeShown=" .. tostring(shown)
    .. " badgeReset=" .. tostring(hidden) .. " screen=" .. _UIScreenStateLogic.CurrentScreen)
