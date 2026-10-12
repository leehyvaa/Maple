-- Maker client probe (progressive dungeon unlock, 2026-10-11). Read-only: opens the dispatch screen the way the
-- home button does, then inspects the rendered LOWER rows. It never starts a run, spends energy or saves.
-- Expected normal logs (fresh or pre-feature account):
--   DE-UI TRANSITION_DONE action=OPEN_DUNGEON_EXPEDITION ...
--   [VRF] DE-DISPATCH LOCK_RENDER grade=LOWER unlocked=1 locked=4
--   UNLOCKFIX_ROW index=1 dungeon=DUN_LOW_FOREST locked=false enabled=true padlock=false
--   UNLOCKFIX_ROW index=2 dungeon=DUN_LOW_SNOW locked=true enabled=false padlock=true label=잠김 (per locale)
--   UNLOCKFIX_SELECT_LOCKED rejected=true
--   UNLOCKFIX_DONE reason=PASS
local view = _ExpeditionDispatchUILogic
local probe = { timer = 0, deadline = 30 }
view._T.dungeonUnlockProbe = probe
local finish = function(reason)
    if probe.timer > 0 then _TimerService:ClearTimer(probe.timer) end
    log("UNLOCKFIX_DONE reason=" .. reason)
end
_UIScreenStateLogic:Navigate("OPEN_DUNGEON_EXPEDITION", "")
probe.timer = _TimerService:SetTimerRepeat(function()
    if view._T.dungeonUnlockProbe ~= probe then finish("SUPERSEDED"); return end
    probe.deadline -= 0.25
    if probe.deadline <= 0 then finish("TIMEOUT"); return end
    if _UIScreenStateLogic.CurrentScreen ~= "DUNGEON_EXPEDITION" or not _UITransitionStatusLogic:IsIdle() then return end
    if view.Snapshot == nil or view.CurrentStep ~= "DUNGEON" or view.VisibleDungeons == nil then return end
    local unlocks = view.Snapshot.dungeonUnlocks
    if type(unlocks) ~= "table" then finish("SNAPSHOT_WITHOUT_UNLOCKS"); return end
    log("UNLOCKFIX_SNAPSHOT unlockedCount=" .. tostring(unlocks.unlockedCount)
        .. " locked=" .. tostring(#(unlocks.lockedDungeonIds or {})) .. " grade=" .. tostring(view.SelectedGrade))
    local buttons = { view.Dungeon1Button, view.Dungeon2Button, view.Dungeon3Button, view.Dungeon4Button, view.Dungeon5Button }
    local firstLocked = 0
    for index, button in ipairs(buttons) do
        local row = view.VisibleDungeons[index]
        if row ~= nil then
            local locked = view:IsDungeonLocked(row)
            local icon = button.Entity:GetChildByName("LockIcon")
            local label = button.Entity:GetChildByName("LockLabel")
            log("UNLOCKFIX_ROW index=" .. index .. " dungeon=" .. tostring(row.dungeonId) .. " locked=" .. tostring(locked)
                .. " enabled=" .. tostring(button.Enable) .. " padlock=" .. tostring(isvalid(icon) and icon.Enable)
                .. " label=" .. tostring(isvalid(label) and label.TextGUIRendererComponent.Text or ""))
            if locked and (button.Enable or not (isvalid(icon) and icon.Enable)) then finish("LOCKED_ROW_RENDER_" .. index); return end
            if not locked and isvalid(icon) and icon.Enable then finish("OPEN_ROW_PADLOCK_" .. index); return end
            if locked and firstLocked == 0 then firstLocked = index end
        end
    end
    if firstLocked > 0 then
        -- SupportWireDispatchFlowButtons calls SelectDungeon(index) for each row; a disabled button cannot fire it,
        -- so this direct call proves the click gate as well.
        local before = view.SelectedDungeon
        view:SelectDungeon(firstLocked)
        local rejected = view.SelectedDungeon == before
        log("UNLOCKFIX_SELECT_LOCKED rejected=" .. tostring(rejected))
        if not rejected then finish("LOCKED_ROW_SELECTED"); return end
    end
    finish("PASS")
end, 0.25)
