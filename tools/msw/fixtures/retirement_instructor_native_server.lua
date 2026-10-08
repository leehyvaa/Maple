-- server_main: detached copies only. No application command, save or DataStorage call.
local source = nil
local component = nil
for _, player in ipairs(_UserService.UserEntities.Values) do
    local data = player:GetComponent("script.CharacterDataComponent")
    if data ~= nil and data:GetData() ~= nil and #(data:GetData().characters or {}) > 0 then
        component = data
        source = data:GetData().characters[1]
        break
    end
end
assert(source ~= nil, "fixture needs one loaded roster to copy its released shape")
local originalPayload = component.PayloadJson
local character = _HttpService:JSONDecode(_HttpService:JSONEncode(source))
character.characterId = "VRF_INSTRUCTOR_LEARNER"
character.instructorId = ""
character.runLockId = ""
character.retired = false
local characters = { VRF_INSTRUCTOR_LEARNER = character }
local state = _FacilityLogic:CreateState()
state.instructors.VRF_OLD = { instructorId = "VRF_OLD", sourceCharacterId = "VRF_RETIRED",
    grade = "NORMAL", tendency = "str", tendencyCandidates = { "str", "agi" },
    inheritedSkillId = source.uniqueSkillId, inheritedSkillLevel = 1, legacyNote = "preserve" }
local assigned = _FacilityTrainingPolicyLogic:AssignInstructor(state, characters,
    "VRF_OLD", character.characterId, "vrf-instructor-assign")
assert(assigned.ok, tostring(assigned.code))
assert(character.instructorId == "VRF_OLD" and state.assignments[character.characterId] == "VRF_OLD")
assert(state.instructors.VRF_OLD.assignedCharacterId == character.characterId)
local confirmed = _FacilityTrainingPolicyLogic:ResolveInstructorTendency(state, "VRF_OLD", "agi", "vrf-instructor-tendency")
assert(confirmed.ok and state.instructors.VRF_OLD.tendencyResolved and state.instructors.VRF_OLD.tendency == "agi")
assert(_FacilityTrainingPolicyLogic:ResolveInstructorTendency(state, "VRF_OLD", "agi", "vrf-instructor-tendency").duplicate)
assert(not _FacilityTrainingPolicyLogic:ResolveInstructorTendency(state, "VRF_OLD", "str", "vrf-instructor-other").ok)
assert(_FacilityTrainingPolicyLogic:UnassignInstructor(state, characters, character.characterId, "vrf-instructor-unassign").ok)
assert(character.instructorId == "" and state.instructors.VRF_OLD.assignedCharacterId == "")
assert(state.instructors.VRF_OLD.legacyNote == "preserve")
assert(component.PayloadJson == originalPayload, "live roster must remain untouched")
log("[VRF] RETIREMENT_INSTRUCTOR_SERVER legacyAssign=true tendency=true duplicate=true unassign=true livePayloadUnchanged=true storageWrites=0")
