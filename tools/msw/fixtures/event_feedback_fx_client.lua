-- Run only after Navigate("OPEN_MANUAL", "") has completed (DE-UI TRANSITION_DONE action=OPEN_MANUAL).
-- Presentation-only fixture: synthetic resolved results are handed to the real result view, so the
-- good/bad cue plays exactly as after a choice. No event command, reward claim, inventory mutation or
-- account save is issued, and the event window is never dismissed through the reward path.
-- Expected normal-log lines, about 2 s apart:
--   [VRF] DE-EVENT FEEDBACK kinds=HOLY event=evt_life_spring
--   [VRF] DE-EVENT FEEDBACK_DONE kinds=HOLY reason=DONE|REPLACED ...
--   [VRF] DE-EVENT FEEDBACK kinds=GOLD event=evt_abandoned_cart
--   [VRF] DE-EVENT FEEDBACK kinds=SKULL,DAMAGE event=evt_life_spring
--   [VRF] DE-VIGNETTE FLASH peak=0.85 tier=... hudVisible=true
--   [VRF] DE-VIGNETTE FLASH_DONE tier=...
--   [VRF] DE-EVENT FEEDBACK kinds= event=evt_abandoned_cart      (pass: nothing plays)
--   DE-TEST EVENT_FEEDBACK_PASS cases=4
assert(_UIScreenStateLogic.CurrentScreen == "MANUAL_DUNGEON", "Navigate OPEN_MANUAL first")
local view = _ManualExplorationUILogic
local feedback = _EventOutcomeFeedbackPresenterLogic
local eventWasOpen = view.EventRoot.Enable
local cases = {
    {id = "evt_life_spring", expect = "HOLY", summary = nil,
     resolution = {success = true, summaryCode = "EVENT_SUCCESS", fullRecovery = true,
         appliedOps = {"PARTY_FULL_RECOVERY", "WEIGHTED_REWARD"}}},
    {id = "evt_abandoned_cart", expect = "GOLD", summary = {rows = {{kind = "EQUIPMENT", quantity = 1}}},
     resolution = {success = true, summaryCode = "EVENT_SUCCESS", appliedOps = {"ROLL_EQUIPMENT_DROP"}}},
    {id = "evt_life_spring", expect = "SKULL,DAMAGE", summary = nil,
     resolution = {success = false, summaryCode = "EVENT_FAILURE",
         appliedOps = {"PARTY_MAX_HP_DAMAGE_RATE", "TIMED_COMBAT_STATUS", "WEIGHTED_REWARD"}}},
    {id = "evt_abandoned_cart", expect = "", summary = nil,
     resolution = {success = true, passed = true, summaryCode = "EVENT_PASSED", appliedOps = {}}},
}
local function finish()
    -- Leave no synthetic pending reward behind and restore the window the fixture found.
    local c = view:BuildFacadeContext()
    c.SetPendingEventRewardSummary(nil)
    c.SetIsShowingEventResult(false)
    view.EventRoot.Enable = eventWasOpen
    log("DE-TEST EVENT_FEEDBACK_PASS cases=" .. tostring(#cases) .. " active=" .. tostring(feedback.Active ~= nil))
end
local function run(index)
    local case = cases[index]
    if case == nil then
        finish()
        return
    end
    local nodeId = "FIXTURE_FEEDBACK_" .. tostring(index)
    view:StartEventPresentation({eventId = case.id, nodeId = nodeId, displayName = "Feedback verification",
        hasMultipleChoices = true, choiceLabel = "Continue", choice2Label = "Pass"})
    view:ShowEventResultPresentation({eventId = case.id, nodeId = nodeId, choice = "CONTINUE",
        resolution = case.resolution}, case.summary)
    local active = feedback.Active
    local kinds = active ~= nil and active.kinds or ""
    assert(kinds == case.expect, "case " .. tostring(index) .. " expected " .. case.expect .. " got " .. kinds)
    log("DE-TEST EVENT_FEEDBACK_CASE index=" .. tostring(index) .. " kinds=" .. kinds
        .. " eventRoot=" .. tostring(view.EventRoot.EnabledInHierarchy)
        .. " fxRoot=" .. tostring(isvalid(feedback.FxRoot) and feedback.FxRoot.EnabledInHierarchy))
    _TimerService:SetTimerOnce(function() run(index + 1) end, 2.2)
end
run(1)
