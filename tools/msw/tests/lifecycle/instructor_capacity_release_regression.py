"""Instructor limit, permanent instructor release, finished-job retention, and the bounded career list.

Reuses the retirement occupancy fixture: actual application/aggregate/domain/UoW methods run against
minimal payloads; native JSON/entity/catalog/clock/atomic storage are explicit local ports.
No Maker, RPC scheduling, or client UI runs here.
"""
import unittest
import retirement_auto_occupancy_regression as base

h, lua, g = base.h, base.lua, base.g
for name, methods in {
    "FacilityJobApplicationLogic": {"ReleaseInstructor"},
    "PendingJobComponent": {"ReleaseLifecycleInstructor"},
    "PendingJobSupportLogic": {"SupportReleaseLifecycleInstructor", "SupportPruneFinishedJobs"},
    "FacilityLogic": {"ReleaseInstructor", "PruneFinishedJobs"},
    "FacilityTrainingDomainLogic": {"ReleaseInstructor"},
    "FacilityTrainingPolicyLogic": {"ReleaseInstructor"},
    "FacilityJobDomainLogic": {"PruneFinishedJobs", "CountInstructors", "ClaimJob", "CancelJob"},
    "CharacterMetaApplicationLogic": {"SelectSnapshotRetiredCareers"},
    "FacilityRandomPolicyLogic": None,
}.items():
    h.load_class(name, methods)

lua.execute("""
function instructor(id, assigned)
    return {instructorId = id, sourceCharacterId = string.sub(id, 6), displayName = id, grade = "NORMAL",
        tendency = "str", tendencyCandidates = {"str"}, inheritedSkillId = "", inheritedSkillLevel = 0,
        assignedCharacterId = assigned or ""}
end
-- Seeds held instructors (and optional open retirements) as an already-saved PendingJobs/Characters pair.
function seed(count, assignTo, openRetirements)
    local data = pending:CreateWorkingCopy()
    for index = 1, count do
        local id = "INST_old-" .. tostring(index)
        data.lifecycle.instructors[id] = instructor(id, index == 1 and assignTo or "")
    end
    if assignTo ~= nil then data.lifecycle.assignments[assignTo] = "INST_old-1" end
    for index = 1, openRetirements or 0 do
        data.lifecycle.nextSequence = data.lifecycle.nextSequence + 1
        local jobId = "JOB_" .. tostring(data.lifecycle.nextSequence)
        data.lifecycle.jobs[jobId] = {jobId = jobId, kind = "RETIRE", characterId = "other-" .. index,
            state = "READY", startedAtUtcMs = 1, completeAtUtcMs = 1, claimOperationId = "", cancelOperationId = "",
            retirementRewardKind = "INSTRUCTOR", legacySkillId = "legacy-skill"}
    end
    pending:ReplaceData(data)
    local roster = characters:CreateWorkingCopy()
    for _, character in ipairs(roster.characters) do
        if character.characterId == assignTo then character.instructorId = "INST_old-1" end
    end
    -- Each open retirement holds a roster member, so the minimum-roster rule is not what refuses the start.
    for index = 1, openRetirements or 0 do
        table.insert(roster.characters, {characterId = "other-" .. index, retired = false})
    end
    characters:ReplaceData(roster)
    saved = payloads()
end
function finishedJob(sequence, kind, state, at)
    local job = {jobId = "JOB_" .. sequence, kind = kind, characterId = "c" .. sequence, state = state,
        startedAtUtcMs = 1, completeAtUtcMs = 1, claimOperationId = "", cancelOperationId = ""}
    if state == "CLAIMED" then job.claimedAtUtcMs = at elseif state == "CANCELLED" then job.cancelledAtUtcMs = at end
    return job
end
function countJobs(jobs)
    local count = 0
    for jobId, job in pairs(jobs) do if jobId ~= "schemaVersion" and type(job) == "table" then count = count + 1 end end
    return count
end
""")


class InstructorCapacityReleaseRegression(unittest.TestCase):
    def tearDown(self):
        errors = list(g.security_error_logs.values())
        self.assertTrue(all(e == "DE-PERSIST MUTATION_ACK_FAILED domain=PendingJobs" for e in errors), errors)
        g.security_error_logs = lua.table()

    def test_capacity_counts_held_and_started_retirements(self):
        lua.execute("""
            assert(_CharacterLifecycleCatalogLogic:GetInstructorCapacity() == 20)
            for _, shape in ipairs({{20, 0}, {19, 1}}) do
                fixture("")
                seed(shape[1], nil, shape[2])
                local before = payloads()
                local result = retire("full-" .. shape[1])
                assert(not result.ok and result.code == "INSTRUCTOR_CAPACITY_FULL", tostring(result.code))
                assertUnchanged(before)
                assert(attempts == 0)
            end
            -- One free seat still starts, and a retry of that accepted start stays a duplicate at the limit.
            fixture("")
            seed(19, nil, 0)
            assert(retire("last-seat").ok)
            local count = attempts
            local before = payloads()
            assert(retire("last-seat").ok)
            assertUnchanged(before)
            assert(attempts == count)
        """)

    def test_release_removes_instructor_and_clears_assignment_once(self):
        lua.execute("""
            fixture("")
            seed(2, "reserve-1", 0)
            local result = app:ReleaseInstructor(owner, "INST_old-1", "release-1")
            assert(result.ok, tostring(result.code))
            local lifecycle = pending:GetData().lifecycle
            assert(lifecycle.instructors["INST_old-1"] == nil and lifecycle.instructors["INST_old-2"] ~= nil)
            assert(lifecycle.assignments["reserve-1"] == nil)
            assert(characters:FindCharacter("reserve-1").instructorId == "")
            assert(attempts == 1)
            for key, value in pairs(saved) do assert(value == payloads()[key], key .. " not committed") end
            local before, count = payloads(), attempts
            assert(app:ReleaseInstructor(owner, "INST_old-1", "release-1").ok)
            assertUnchanged(before)
            assert(attempts == count)
            local missing = app:ReleaseInstructor(owner, "INST_old-1", "release-2")
            assert(not missing.ok and missing.code == "INSTRUCTOR_NOT_FOUND")
            assertUnchanged(before)
            assert(attempts == count)
        """)

    def test_releasing_last_instructor_of_unmarked_legacy_maps_stays_encodable(self):
        lua.execute("""
            local state = _FacilityStatePolicyLogic:CreateState()
            state.instructors = {INST_c1 = instructor("INST_c1", "c1")}
            state.assignments = {c1 = "INST_c1"}
            local roster = {c1 = {characterId = "c1", instructorId = "INST_c1"}}
            local result = _FacilityTrainingPolicyLogic:ReleaseInstructor(state, roster, "INST_c1", "release-legacy")
            assert(result.ok and not result.duplicate, tostring(result.code))
            assert(result.state.instructors.INST_c1 == nil and result.state.assignments.c1 == nil)
            assert(roster.c1.instructorId == "")
            releasedState = result.state
        """)
        # Native JSONEncode rejects an empty nested table (LuaTableToJsonType.UnknownType).
        state = g.releasedState
        for key in ("instructors", "assignments"):
            self.assertTrue(list(state[key].items()), key + " became an empty table")
            self.assertEqual(state[key].schemaVersion, 1)

    def test_release_frees_a_seat_and_failed_save_keeps_instructor(self):
        lua.execute("""
            fixture("")
            seed(20, nil, 0)
            local before = payloads()
            saveFails = true
            local failed = app:ReleaseInstructor(owner, "INST_old-3", "release-fail")
            assert(not failed.ok and failed.code == "SAVE_FAILED", tostring(failed.code))
            assertUnchanged(before)
            assert(pending:GetData().lifecycle.instructors["INST_old-3"] ~= nil)
            saveFails = false
            assert(app:ReleaseInstructor(owner, "INST_old-3", "release-fail").ok)
            assert(retire("after-release").ok)
        """)

    def test_prune_keeps_recent_open_and_pinned_jobs(self):
        lua.execute("""
            local state = _FacilityStatePolicyLogic:CreateState()
            for sequence = 1, 30 do
                state.jobs["JOB_" .. sequence] = finishedJob(sequence, sequence % 2 == 0 and "SCOUT" or "HEAL_LIGHT",
                    sequence % 3 == 0 and "CANCELLED" or "CLAIMED", 1000 + sequence)
            end
            state.jobs.JOB_2 = finishedJob(2, "RETIRE", "CLAIMED", 1002)
            state.jobs.JOB_31 = finishedJob(31, "SCOUT", "RUNNING", 0)
            state.jobs.JOB_32 = finishedJob(32, "RETIRE", "READY", 0)
            state.jobs.JOB_33 = finishedJob(33, "HEAL_LIGHT", "CLAIMED", 1)
            local removed = _FacilityJobDomainLogic:PruneFinishedJobs(state, "JOB_33", {JOB_2 = true}, false)
            assert(removed == 10, tostring(removed))
            assert(state.jobs.JOB_31 ~= nil and state.jobs.JOB_32 ~= nil, "open job removed")
            assert(state.jobs.JOB_33 ~= nil, "just-finished job removed")
            assert(state.jobs.JOB_2 ~= nil, "pinned retirement removed")
            for sequence = 12, 30 do assert(state.jobs["JOB_" .. sequence] ~= nil, "recent job removed " .. sequence) end
            for _, sequence in ipairs({1, 3, 4, 5, 6, 7, 8, 9, 10, 11}) do
                assert(state.jobs["JOB_" .. sequence] == nil, "old job kept " .. sequence)
            end
            assert(_FacilityJobDomainLogic:PruneFinishedJobs(state, "JOB_33", {JOB_2 = true}, false) == 0)
            -- A pruned job cannot be claimed or cancelled again.
            local claim = _FacilityJobDomainLogic:ClaimJob(state, {}, "JOB_5", 5000, "claim-again")
            assert(not claim.ok and claim.code == "JOB_NOT_FOUND")
            local cancel = _FacilityJobDomainLogic:CancelJob(state, "JOB_6", "cancel-again")
            assert(not cancel.ok and cancel.code == "JOB_NOT_FOUND")
        """)

    def test_unreadable_meta_pins_every_retirement(self):
        lua.execute("""
            local state = _FacilityStatePolicyLogic:CreateState()
            for sequence = 1, 25 do state.jobs["JOB_" .. sequence] = finishedJob(sequence, "RETIRE", "CLAIMED", sequence) end
            _PendingJobSupportLogic:SupportPruneFinishedJobs(state, "JOB_25", nil)
            assert(countJobs(state.jobs) == 25)
            _PendingJobSupportLogic:SupportPruneFinishedJobs(state, "JOB_25",
                {characterMeta = {retirementSnapshots = {schemaVersion = 1, JOB_1 = {characterId = "c1"}}}})
            assert(countJobs(state.jobs) == 21 and state.jobs.JOB_1 ~= nil and state.jobs.JOB_2 == nil)
        """)

    def test_snapshot_careers_keep_first_record_and_held_instructor_sources(self):
        lua.execute("""
            local records = {}
            for index = 1, 40 do records[index] = {characterId = "c" .. index} end
            local pendingData = {lifecycle = {instructors = {schemaVersion = 1,
                INST_c7 = {sourceCharacterId = "c7"}, INST_c33 = {sourceCharacterId = "c33"}}}}
            local selected = _CharacterMetaApplicationLogic:SelectSnapshotRetiredCareers(records, pendingData)
            local ids = {}
            for _, record in ipairs(selected) do ids[record.characterId] = true end
            assert(#selected == 3 and ids.c1 and ids.c7 and ids.c33)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
