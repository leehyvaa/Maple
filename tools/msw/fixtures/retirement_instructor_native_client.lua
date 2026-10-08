-- client: first Navigate("OPEN_MANAGEMENT", "") and confirm TRANSITION_DONE + DATA_READY in logs.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL" and _UIScreenStateLogic.CurrentScreen == "MANAGEMENT")
local view = _ExpeditionMaintenanceUILogic
local layout = _MaintenanceInstructorLayoutLogic
assert(view.Snapshot ~= nil and #(view.Snapshot.characters or {}) > 0, "management snapshot is not ready")
local previous = { snapshot = view.Snapshot, tab = view.CurrentTab, character = view.SelectedCharacterId,
    instructor = view.SelectedInstructorId, filter = layout.Filter, memberPage = layout.MemberPage,
    pending = view._T.instructorRequest, status = view.StatusText.Text }
local fixture = _HttpService:JSONDecode(_HttpService:JSONEncode(view.Snapshot))
local member = fixture.characters[1]
member.retired = false; member.runLocked = false; member.injury = { severity = "NONE" }
fixture.lifecycle.instructors = { schemaVersion = 1, VRF_INSTRUCTOR = {
    instructorId = "VRF_INSTRUCTOR", sourceCharacterId = member.characterId, displayName = "VRF instructor",
    grade = "NORMAL", tendency = "str", tendencyCandidates = { "str", "agi" },
    inheritedSkillId = member.uniqueSkillId or "", inheritedSkillLevel = 1, assignedCharacterId = "" } }
local ok, failure = pcall(function()
    view.Snapshot = fixture
    layout.Filter = "ALL"
    view:SelectTab("INSTRUCTOR")
    view:SelectInstructor("VRF_INSTRUCTOR")
    view:SelectCharacter(member.characterId)
    assert(layout:Control("Detail/Tendency").EnabledInHierarchy)
    assert(layout:Control("Detail/ConfirmTendency").ButtonComponent.Enable)
    layout:CycleTendency()
    assert(layout.TendencyIndex == 2)
    view._T.instructorRequest = { operation = "AssignLifecycleInstructor", requestId = "vrf-ui-no-rpc",
        instructorId = "VRF_INSTRUCTOR", characterId = member.characterId, selectedCharacterId = member.characterId,
        screen = "MANAGEMENT", remaining = 1, retryReady = false }
    layout:RefreshRequestPresentation(false)
    assert(not layout:Control("Detail/Assign").ButtonComponent.Enable)
    _ExpeditionMaintenanceLifecycleSupportLogic:SupportAdvanceInstructorRequest("default", 2)
    assert(layout:Control("Detail/Assign").ButtonComponent.Enable)
    assert(layout:Control("Detail/Assign").TextGUIRendererComponent.Text == _PresentationCopyCatalogLogic:Text("ui.skillchoice.retry_request"))
    log("[VRF] RETIREMENT_INSTRUCTOR_CLIENT layer=" .. _UIScreenStateLogic.CurrentLayer
        .. " screen=" .. _UIScreenStateLogic.CurrentScreen .. " tendencyVisible=true selectedCandidate=2 busy=true recheck=true mutationRPCs=0")
end)
view._T.instructorRequest = previous.pending
view.Snapshot = previous.snapshot
layout.Filter = previous.filter
layout.MemberPage = previous.memberPage
view:SelectTab(previous.tab)
view.SelectedCharacterId = previous.character
view.SelectedInstructorId = previous.instructor
view.StatusText.Text = previous.status
view:Render()
assert(ok, tostring(failure))
