-- client: first Navigate("OPEN_MANAGEMENT", "") and confirm TRANSITION_DONE + DATA_READY in logs.
assert(_UIScreenStateLogic.CurrentLayer == "MODAL" and _UIScreenStateLogic.CurrentScreen == "MANAGEMENT")
local view = _ExpeditionMaintenanceUILogic
local layout = _MaintenanceInstructorLayoutLogic
local detail = _MaintenanceDetailLayoutLogic
assert(view.Snapshot ~= nil and #(view.Snapshot.characters or {}) > 0, "management snapshot is not ready")
local previous = { snapshot = view.Snapshot, tab = view.CurrentTab, character = view.SelectedCharacterId,
    instructor = view.SelectedInstructorId, filter = layout.Filter, memberPage = layout.MemberPage,
    pending = view._T.instructorRequest, status = view.StatusText.Text,
    tendencyIndex = layout.TendencyIndex, tendencyInstructorId = layout.TendencyInstructorId,
    galleryFilter = detail.Filter, galleryPage = detail.Page }
local fixture = _HttpService:JSONDecode(_HttpService:JSONEncode(view.Snapshot))
local member = fixture.characters[1]
member.retired = false; member.runLocked = false; member.injury = { severity = "NONE" }
fixture.lifecycle.instructors = { schemaVersion = 1, VRF_INSTRUCTOR = {
    instructorId = "VRF_INSTRUCTOR", sourceCharacterId = member.characterId, displayName = "VRF instructor",
    grade = "NORMAL", tendency = "str", tendencyCandidates = { "str", "agi" },
    inheritedSkillId = member.uniqueSkillId or "", inheritedSkillLevel = 1, assignedCharacterId = "" } }
local ok, failure = pcall(function()
    view.Snapshot = fixture
    for i = 0, 2 do
        detail:Control("Gallery/Filter" .. tostring(i)):SendEvent(ButtonClickEvent())
        assert(detail:Control("Gallery/Empty").SpriteGUIRendererComponent.Color.a == 0)
    end
    log("[VRF] RETIREMENT_MANAGEMENT_BACKGROUND characterFilters=3 emptyPanelTransparent=true")
    layout.Filter = "ALL"
    layout.TendencyIndex = 1
    layout.TendencyInstructorId = ""
    view:SelectTab("INSTRUCTOR")
    view:SelectInstructor("VRF_INSTRUCTOR")
    view:SelectCharacter(member.characterId)
    wait(0.2) -- GridView cells refresh asynchronously; inspect the actual visible pool.
    local visible = 0
    for _, binding in pairs(layout.CellBindings or {}) do
        local card = binding.entity
        if isvalid(card) and card.EnabledInHierarchy and binding.id == "VRF_INSTRUCTOR" then
            visible = visible + 1
            assert(card:GetChildByName("Band"):GetChildByName("Name").TextGUIRendererComponent.Text == "VRF instructor")
            assert(card:GetChildByName("Avatar"):GetChildByName("Portrait").EnabledInHierarchy)
        end
    end
    assert(visible == 1, "one populated instructor card must be visible")
    assert(layout:Control("Detail/Tendency").EnabledInHierarchy)
    assert(layout:Control("Detail/ConfirmTendency").ButtonComponent.Enable)
    layout:CycleTendency()
    assert(layout.TendencyIndex == 2)
    view._T.instructorRequest = { operation = "AssignLifecycleInstructor", requestId = "vrf-ui-no-rpc",
        instructorId = "VRF_INSTRUCTOR", characterId = member.characterId, selectedCharacterId = member.characterId,
        screen = "MANAGEMENT", remaining = 300, retryReady = false }
    layout:RefreshRequestPresentation(false)
    assert(not layout:Control("Detail/Assign").ButtonComponent.Enable)
    _ExpeditionMaintenanceLifecycleSupportLogic:SupportAdvanceInstructorRequest("default", 600)
    assert(layout:Control("Detail/Assign").ButtonComponent.Enable)
    assert(layout:Control("Detail/Assign").TextGUIRendererComponent.Text == _PresentationCopyCatalogLogic:Text("ui.skillchoice.retry_request"))
    log("[VRF] RETIREMENT_INSTRUCTOR_CLIENT layer=" .. _UIScreenStateLogic.CurrentLayer
        .. " screen=" .. _UIScreenStateLogic.CurrentScreen .. " visibleCards=1 portrait=true tendencyVisible=true selectedCandidate=2 busy=true recheck=true mutationRPCs=0")
    view._T.instructorRequest = nil
    for i = 0, 2 do
        layout:Control("Filter" .. tostring(i)):SendEvent(ButtonClickEvent())
        assert(layout:Control("Empty").SpriteGUIRendererComponent.Color.a == 0)
        assert(#layout.Entries == (i == 2 and 0 or 1))
    end
    assert(layout:Control("Empty").EnabledInHierarchy)
    log("[VRF] RETIREMENT_INSTRUCTOR_FILTERS all=1 free=1 assigned=0 emptyPanelTransparent=true")
end)
view._T.instructorRequest = previous.pending
view.Snapshot = previous.snapshot
layout.Filter = previous.filter
layout.MemberPage = previous.memberPage
layout.TendencyIndex = previous.tendencyIndex
layout.TendencyInstructorId = previous.tendencyInstructorId
detail.Filter = previous.galleryFilter
detail.Page = previous.galleryPage
view:SelectTab(previous.tab)
view.SelectedCharacterId = previous.character
view.SelectedInstructorId = previous.instructor
view.StatusText.Text = previous.status
view:Render()
if not ok then
    log_error("[VRF] RETIREMENT_INSTRUCTOR_CLIENT_FAIL " .. tostring(failure))
else
    log("[VRF] RETIREMENT_INSTRUCTOR_CLIENT_RESTORED")
end
