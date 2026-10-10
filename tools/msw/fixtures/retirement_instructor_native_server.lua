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
local before = component.PayloadJson
local detached = _FacilityLogic:CreateState()
local roster = {}
local retiring = _HttpService:JSONDecode(_HttpService:JSONEncode(source))
retiring.characterId = "VRF_RETIRING"
retiring.retired = false
retiring.runLockId = ""
retiring.instructorId = ""
retiring.promotion = 0
retiring.level = _CharacterLifecycleCatalogLogic:GetLevelCap(0)
retiring.pendingLevelUps = { count = 0 }
retiring.injury = { severity = "NONE", healCompleteAtUtcMs = 0 }
roster[retiring.characterId] = retiring
for i = 1, _FacilityJobDomainLogic:GetMinimumActiveRoster() do
    local survivor = _HttpService:JSONDecode(_HttpService:JSONEncode(retiring))
    survivor.characterId = "VRF_SURVIVOR_" .. tostring(i)
    roster[survivor.characterId] = survivor
end
local candidate = nil
for _, item in ipairs(_SkillInheritancePolicyLogic:BuildCandidates(retiring)) do
    if item.allowed then candidate = item; break end
end
assert(candidate ~= nil, "no valid inherited skill")
local started = _FacilityJobDomainLogic:StartJob(detached, roster, "RETIRE", retiring.characterId, 1000000, "vrf-start")
assert(started.ok, tostring(started.code))
started.job.legacySkillId = candidate.skillId
started.job.legacySkillLevel = candidate.legacyLevel
started.job.retirementRewardKind = "INSTRUCTOR"
local claimed = _FacilityJobDomainLogic:ClaimJob(detached, roster, started.job.jobId, 1000000, "vrf-claim")
assert(claimed.ok, tostring(claimed.code))
local teacher = detached.instructors["INST_VRF_RETIRING"]
assert(teacher ~= nil and teacher.inheritedSkillId == candidate.skillId)
assert(roster.VRF_RETIRING == nil and detached.retirementRewardTotals.instructorClaims == 1)
local points = detached.retirementContributions.totalPoints
local duplicate = _FacilityJobDomainLogic:ClaimJob(detached, roster, started.job.jobId, 1000000, "vrf-other-claim")
assert(duplicate.ok and duplicate.duplicate and detached.retirementContributions.totalPoints == points)
assert(component.PayloadJson == before)
log("[VRF] RETIREMENT_DETACHED_START_CLAIM ready=true instructor=true rosterRemoved=true duplicateNoReward=true livePayloadUnchanged=true storageWrites=0")
