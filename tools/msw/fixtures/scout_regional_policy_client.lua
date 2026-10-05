-- Run only after Navigate(OPEN_SCOUT) and its TRANSITION_DONE log. Synthetic view data; no request or mutation.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL" and _UIScreenStateLogic.CurrentScreen == "SCOUT", "wrong screen owner")
local view = _FacilityManagementUILogic
assert(view.Snapshot ~= nil and view.Snapshot.facilityRules ~= nil, "scout query not ready")
local original, originalFailure = view.Snapshot, view._T.scoutFailure
local success, failure = pcall(function()
    local snapshot = _HttpService:JSONDecode(_HttpService:JSONEncode(original))
    view.Snapshot, view._T.scoutFailure = snapshot, nil
    snapshot.lifecycle.jobs = {}
    snapshot.facilityRules.profile.slots = 3
    snapshot.facilityRules.paidRandomPolicy = {state="READY",paidAllowed=false}
    snapshot.wallet.scout_ticket_free, snapshot.wallet.scout_ticket, snapshot.wallet.promotion_speed_ticket = 1,4,2
    snapshot.wallet.promotion_speed_ticket_free = 0
    view:RenderScoutSlots()
    assert(view.ScoutSlotActionEntities[1].ButtonComponent.Enable, "restricted free start disabled")
    snapshot.wallet.scout_ticket_free = 0
    view:RenderScoutSlots()
    assert(view.ScoutSlotActionEntities[1].ButtonComponent.Enable, "policy explanation action missing")
    snapshot.lifecycle.jobs.PAID = {jobId="PAID",kind="SCOUT",state="READY",scoutSlotIndex=1,completeAtUtcMs=0,costSnapshot={scout_ticket=1}}
    snapshot.lifecycle.jobs.FREE = {jobId="FREE",kind="SCOUT",state="RUNNING",scoutSlotIndex=2,completeAtUtcMs=DateTime.UtcNow.Elapsed+60000,costSnapshot={scout_ticket_free=1}}
    view:RenderScoutSlots()
    assert(view.ScoutSlotActionEntities[1].ButtonComponent.Enable, "blocked paid job cannot refund")
    _FacilityManagementLifecycleSupportLogic:SupportRefreshScoutCountdowns("default")
    assert(view.ScoutSlotActionEntities[1].TextGUIRendererComponent.Text == _PresentationCopyCatalogLogic:Text("ui.scout.cancel_refund"),
        "refund label=" .. tostring(view.ScoutSlotActionEntities[1].TextGUIRendererComponent.Text)
        .. " expected=" .. tostring(_PresentationCopyCatalogLogic:Text("ui.scout.cancel_refund")))
    assert(view.ScoutSlotInstantEntities[2].ButtonComponent.Enable, "acceleration policy explanation missing")
    snapshot.wallet.promotion_speed_ticket_free = 1
    view:RenderScoutSlots()
    _FacilityManagementLifecycleSupportLogic:SupportRefreshScoutCountdowns("default")
    assert(view.ScoutSlotInstantEntities[2].ButtonComponent.Enable, "free accelerator disabled")
    snapshot.wallet.promotion_speed_ticket_free = 0
    local text = view.ScoutMessageTextEntity.TextGUIRendererComponent
    local width = view.ScoutMessageTextEntity.UITransformComponent.RectSize.x
    local height = view.ScoutMessageTextEntity.UITransformComponent.RectSize.y
    local preferred = text:GetPreferredHeight(text.Text, width)
    assert(preferred <= height+1, "policy message height overflow: " .. tostring(preferred) .. "/" .. tostring(height))
    snapshot.facilityRules.paidRandomPolicy = {state="READY",paidAllowed=true}
    snapshot.lifecycle.jobs.PAID = nil
    view:RenderScoutSlots()
    assert(view.ScoutSlotActionEntities[1].ButtonComponent.Enable, "allowed paid start disabled")
    assert(view.ScoutSlotInstantEntities[2].ButtonComponent.Enable, "allowed acceleration disabled")
    snapshot.facilityRules.paidRandomPolicy = {state="UNAVAILABLE",paidAllowed=false}
    view:RenderScoutSlots()
    _FacilityManagementLifecycleSupportLogic:SupportRefreshScoutCountdowns("default")
    assert(view.ScoutSlotActionEntities[1].ButtonComponent.Enable, "unknown policy explanation missing")
    assert(view.ScoutSlotInstantEntities[2].ButtonComponent.Enable, "unknown acceleration explanation missing")
    log("SCOUT_POLICY_UI_PASS freeStart=true noPaidFallback=true refundAction=true instantGuard=true unknownGuard=true messageFits=true")
end)
view.Snapshot, view._T.scoutFailure = original, originalFailure
view:RenderScoutSlots()
assert(success,tostring(failure))
