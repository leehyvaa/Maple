-- Maker client fixture: presentation copies and synthetic replies only; no mutation RPC.
-- Start after Navigate OPEN_MANAGEMENT, TRANSITION_DONE and DATA_READY.
-- Before each execution set _ExpeditionMaintenanceUILogic._T.retirementNativePhase.
-- Order: OPEN, FAILURE, REOPEN, COMPLETE, RETURN_FOCUS, PICKER, RESTORE.
-- Read normal logs after every execution. Before the next phase require the expected
-- TRANSITION_DONE owner: RETIREMENT after OPEN/REOPEN, MANAGEMENT after FAILURE/COMPLETE,
-- MEMBER_DETAIL after RETURN_FOCUS, MANAGEMENT after PICKER, PRODUCT_HOME after RESTORE.
-- Keep the retirement launch gate enabled. Do not click a real mutation button.
local phase = _ExpeditionMaintenanceUILogic._T.retirementNativePhase or "OPEN"
_ExpeditionMaintenanceUILogic._T.retirementNativePhase = nil
if phase == "OPEN" then
    local view = _ExpeditionMaintenanceUILogic
    assert(_UIScreenStateLogic.CurrentScreen == "MANAGEMENT" and view.Snapshot ~= nil)
    assert(_LaunchFeatureGateLogic:IsBlocked("RETIREMENT") and not _LaunchFeatureGateLogic.MakerBypass)
    local source = view.Snapshot.characters[1]
    local character = _HttpService:JSONDecode(_HttpService:JSONEncode(source))
    character.characterId = "VRF_RETIREMENT_UI"
    local chosen = nil
    for _, candidate in ipairs(_SkillInheritancePolicyLogic:BuildCandidates(character)) do
        if candidate.allowed then chosen = candidate; break end
    end
    assert(chosen ~= nil)
    local payload = { character = character, skillRules = view.Snapshot.skillRules,
        retirementJob = {kind="RETIRE", characterId=character.characterId, jobId="VRF_RETIREMENT_JOB", state="READY", legacySkillId=chosen.skillId} }
    view._T.retirementNavigationProbe = {payload=payload, skillId=chosen.skillId, characterId=character.characterId}
    log("[VRF] RETIREMENT_NATIVE_GATE blocked=true mutationRPCs=0")
    _UIScreenStateLogic:Navigate("OPEN_RETIREMENT", _HttpService:JSONEncode(payload))
elseif phase == "FAILURE" then
    assert(_UIScreenStateLogic.CurrentLayer == "MODAL" and _UIScreenStateLogic.CurrentScreen == "RETIREMENT")
    local ui = _SkillChoiceUILogic
    local probe = _ExpeditionMaintenanceUILogic._T.retirementNavigationProbe
    assert(ui.RetirementJobId == "VRF_RETIREMENT_JOB" and ui.SelectedSkillId == probe.skillId)
    for index = 1, math.min(10, #ui.RetirementCandidates) do
        assert(not ui:RetirementEntity("Candidate" .. tostring(index)).ButtonComponent.Enable)
    end
    local requestId = ui:BeginOwnedRequest("ClaimLifecycleJob", "vrf-ui-no-send-")
    ui.PendingRemaining = 300
    assert(requestId ~= "" and not ui:RetirementEntity("Confirm").ButtonComponent.Enable)
    ui:AdvanceRequestTimeout(600)
    assert(ui.PendingRequestId == requestId and ui.PendingRetryReady and ui:RetirementEntity("Confirm").ButtonComponent.Enable)
    assert(ui:RetirementEntity("Confirm").TextGUIRendererComponent.Text == _PresentationCopyCatalogLogic:Text("ui.skillchoice.retry_request"))
    _UIPresentationEventBusLogic:Publish("REQUEST_RESULT", "ClaimLifecycleJob", _HttpService:JSONEncode({
        ok=false, code="SAVE_FAILED", clientActionId=requestId, payloadJson="" }))
    wait(0.2)
    assert(ui.PendingRequestId == "" and ui.RetirementJobId == "VRF_RETIREMENT_JOB")
    assert(ui.ScreenRoot.Enable and ui:RetirementEntity("Confirm").ButtonComponent.Enable)
    assert(ui.RetirementMessage == _PresentationCopyCatalogLogic:Text("ui.character.067"))
    log("[VRF] RETIREMENT_RESUME_FAILURE_PASS retainedJob=true frozenSkill=true originalRequestRecheck=true saveFailureStaysOpen=true mutationRPCs=0")
    ui:Close()
elseif phase == "REOPEN" then
    local probe = _ExpeditionMaintenanceUILogic._T.retirementNavigationProbe
    assert(probe ~= nil)
    _UIScreenStateLogic:Navigate("OPEN_RETIREMENT", _HttpService:JSONEncode(probe.payload))
elseif phase == "COMPLETE" then
    assert(_UIScreenStateLogic.CurrentLayer=="MODAL" and _UIScreenStateLogic.CurrentScreen=="RETIREMENT")
    local ui = _SkillChoiceUILogic
    local probe = _ExpeditionMaintenanceUILogic._T.retirementNavigationProbe
    assert(ui.RetirementJobId=="VRF_RETIREMENT_JOB")
    local requestId = ui:BeginOwnedRequest("ClaimLifecycleJob","vrf-ui-complete-")
    assert(ui:OwnsRequestResult("ClaimLifecycleJob", requestId))
    local instructorId = "INST_" .. probe.characterId
    local result = {lifecycle={instructors={[instructorId]={instructorId=instructorId,sourceCharacterId=probe.characterId}}}}
    _UIPresentationEventBusLogic:Publish("REQUEST_RESULT","ClaimLifecycleJob",_HttpService:JSONEncode({
        ok=true,code="OK",clientActionId=requestId,payloadJson=_HttpService:JSONEncode(result)}))
    log("[VRF] RETIREMENT_COMPLETION_EVENT_SENT mutationRPCs=0")
elseif phase == "RETURN_FOCUS" then
    assert(_UIScreenStateLogic.CurrentLayer=="MODAL" and _UIScreenStateLogic.CurrentScreen=="MANAGEMENT")
    local view=_ExpeditionMaintenanceUILogic
    local probe=view._T.retirementNavigationProbe
    assert(view.CurrentTab=="INSTRUCTOR" and not _SkillChoiceUILogic.ScreenRoot.Enable)
    assert(view._T.maintenancePendingPayload==nil and not view._T.maintenanceLoading)
    local original=view.Snapshot
    local originalJson=_HttpService:JSONEncode(original)
    local fixture=_HttpService:JSONDecode(originalJson)
    local instructorId="INST_" .. probe.characterId
    fixture.lifecycle.instructors[instructorId]={instructorId=instructorId,sourceCharacterId=probe.characterId,
     displayName="VRF return",grade="NORMAL",tendency="str",tendencyResolved=true,
     inheritedSkillId=probe.skillId,inheritedSkillLevel=1,assignedCharacterId="",
     renderAppearance=probe.payload.character.renderAppearance or probe.payload.character.appearance}
    local ok,failure=pcall(function()
     view:PrepareInstructorReturn(instructorId)
     view:ApplyLoadedSnapshot(_HttpService:JSONEncode(fixture))
     assert(view.SelectedInstructorId==instructorId and view._T.retirementInstructorId=="")
     assert(_MaintenanceInstructorLayoutLogic.Filter=="ALL")
     assert(_MaintenanceInstructorLayoutLogic:Control("Detail/Name").TextGUIRendererComponent.Text=="VRF return")
     log("[VRF] RETIREMENT_RETURN_FOCUS_PASS tab=INSTRUCTOR ownedCompletion=true snapshotSelectsNewInstructor=true mutationRPCs=0")
    end)
    view:ApplyLoadedSnapshot(originalJson)
    view._T.retirementNavigationProbe=nil
    if not ok then log_error("[VRF] RETIREMENT_RETURN_FOCUS_FAIL " .. tostring(failure))
    else
     log("[VRF] RETIREMENT_NAVIGATION_RESTORED")
     _UIScreenStateLogic:Navigate("OPEN_MEMBER_DETAIL",_HttpService:JSONEncode({characterId=original.characters[1].characterId,tab="RECORD"}))
    end
elseif phase == "PICKER" then
    assert(_UIScreenStateLogic.CurrentLayer=="MODAL" and _UIScreenStateLogic.CurrentScreen=="MEMBER_DETAIL")
    local view=_ExpeditionMaintenanceUILogic
    local layout=_MaintenanceInstructorLayoutLogic
    local detail=_MaintenanceDetailLayoutLogic
    local ctx=layout:GetContext("maintenance")
    local support=_ExpeditionMaintenanceLifecycleSupportLogic
    local temp=view._T
    assert(temp.instructorRequest==nil)
    local popup=detail:Control("MemberChrome/InstructorPicker")
    local old={snapshot=view.Snapshot,character=view.SelectedCharacterId,instructor=view.SelectedInstructorId,
     status=view.StatusText.Text,popup=popup.Enable,ids=_MasterDataValueLogic:CopyValue(temp.maintenanceRequestIds or {}),
     contexts=_MasterDataValueLogic:CopyValue(temp.maintenanceMutationContexts or {})}
    local fixture=_HttpService:JSONDecode(_HttpService:JSONEncode(old.snapshot))
    local learner=nil
    for _,character in ipairs(fixture.characters) do
     if character.characterId==old.character then learner=character;break end
    end
    assert(learner~=nil)
    learner.instructorId=""
    local instructorId="VRF_PICKER"
    fixture.lifecycle.instructors[instructorId]={instructorId=instructorId,sourceCharacterId=learner.characterId,
     displayName="VRF picker",grade="NORMAL",tendency="str",tendencyResolved=true,
     inheritedSkillId=learner.uniqueSkillId or "",inheritedSkillLevel=1,assignedCharacterId=""}
    local function begin(operation)
     local requestId="vrf-picker-" .. operation
     temp.instructorRequest={operation=operation,requestId=requestId,instructorId=instructorId,
      characterId=learner.characterId,selectedCharacterId=learner.characterId,screen="MEMBER_DETAIL",
      remaining=300,retryReady=false}
     ctx.TrackMutation(operation,requestId)
     layout:RefreshRequestPresentation(false)
     return requestId
    end
    local ok,failure=pcall(function()
     view.Snapshot=fixture
     view.SelectedInstructorId=instructorId
     detail:Control("MemberChrome/Footer/Instructor"):SendEvent(ButtonClickEvent())
     assert(popup.EnabledInHierarchy and popup:GetChildByName("Assign").ButtonComponent.Enable)
     local requestId=begin("AssignLifecycleInstructor")
     assert(popup.EnabledInHierarchy and not popup:GetChildByName("Assign").ButtonComponent.Enable)
     fixture.lifecycle.instructors[instructorId].assignedCharacterId=learner.characterId
     learner.instructorId=instructorId
     fixture.lifecycle.assignments[learner.characterId]=instructorId
     support:SupportHandleInstructorResult("default","AssignLifecycleInstructor",
      {ok=true,code="OK",clientActionId=requestId,payloadJson=_HttpService:JSONEncode(fixture)})
     assert(not popup.Enable and view.Snapshot.lifecycle.instructors[instructorId].assignedCharacterId==learner.characterId)
     detail:Control("MemberChrome/Footer/Instructor"):SendEvent(ButtonClickEvent())
     assert(popup.EnabledInHierarchy and popup:GetChildByName("Unassign").ButtonComponent.Enable)
     requestId=begin("UnassignLifecycleInstructor")
     assert(popup.EnabledInHierarchy and not popup:GetChildByName("Unassign").ButtonComponent.Enable)
     fixture.lifecycle.instructors[instructorId].assignedCharacterId=""
     fixture.lifecycle.assignments[learner.characterId]=nil
     learner.instructorId=""
     support:SupportHandleInstructorResult("default","UnassignLifecycleInstructor",
      {ok=true,code="OK",clientActionId=requestId,payloadJson=_HttpService:JSONEncode(fixture)})
     assert(not popup.Enable and view.Snapshot.lifecycle.instructors[instructorId].assignedCharacterId=="")
     log("[VRF] RETIREMENT_PICKER_PASS entryVisible=true assignPending=true assignConfirmedCloses=true unassignPending=true unassignConfirmedCloses=true mutationRPCs=0")
    end)
    temp.instructorRequest=nil
    temp.maintenanceRequestIds=old.ids
    temp.maintenanceMutationContexts=old.contexts
    view.Snapshot=old.snapshot
    view.SelectedCharacterId=old.character
    view.SelectedInstructorId=old.instructor
    view:RefreshDynamicSelections()
    popup.Enable=old.popup
    view.StatusText.Text=old.status
    view:Render()
    if not ok then log_error("[VRF] RETIREMENT_PICKER_FAIL " .. tostring(failure))
    else
     log("[VRF] RETIREMENT_PICKER_RESTORED")
     _UIScreenStateLogic:Navigate("OPEN_WAREHOUSE","")
    end
elseif phase == "RESTORE" then
    local view=_ExpeditionMaintenanceUILogic
    local grid=_ExpeditionMaintenanceGridPresenterLogic
    assert(view._T.instructorRequest==nil and view._T.retirementNavigationProbe==nil)
    assert(_SkillChoiceUILogic.PendingRequestId=="")
    assert(_LaunchFeatureGateLogic:IsBlocked("RETIREMENT") and not _LaunchFeatureGateLogic.MakerBypass)
    for id,_ in pairs(view.Snapshot.lifecycle.instructors or {}) do assert(not string.find(tostring(id),"VRF",1,true)) end
    for _,row in ipairs(grid.EquipmentGridSlots or {}) do assert(not string.find(row.itemId or "","review-ui-only-",1,true)) end
    log("[VRF] RETIREMENT_FINAL_RESTORED pendingCleared=true snapshotRestored=true warehouseRestored=true launchGateBlocked=true")
    _UIScreenStateLogic:Navigate("OPEN_PRODUCT_HOME","")
else
    error("Unknown retirement native fixture phase: " .. tostring(phase))
end
