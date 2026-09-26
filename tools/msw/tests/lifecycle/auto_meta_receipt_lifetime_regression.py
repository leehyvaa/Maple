"""ACKed automatic expedition receipts cannot exhaust the Characters budget.

Actual meta producer, auto finalization, ACK, aggregate payloads, UoW and codec/
byte report execute in Lua 5.4. Completed-run inputs, JSON/Entity/clock, identity
normalization, fact storage and atomic acknowledgements are local ports. The
large-history case supplies a valid-size stored-history fixture; it does not
simulate thousands of full expeditions or native persistence.
"""
import json
import unittest
import promotion_personality_retry_regression as base

ROOT, h, lua, g = base.ROOT, base.h, base.lua, base.g
selections = {
    "ExplorationSettlementApplicationLogic": {"ApplyAutoCharacterMeta", "ClaimAutoFinalizeResponse", "AutoEnvelope"},
    "CharacterMetaDomainLogic": {"BuildAutoFacts", "ProcessExpedition"},
    "CharacterMetaDomainSupportLogic": {"ProcessExpeditionMembers", "BuildProcessExpedition",
        "NormalizeCharacterCareerAndLoyalty", "NormalizeCharacterLoyalty", "ClearRetiredLoyalty"},
    "CharacterMetaDomainPolicyLogic": {"MarkRunProcessed"},
    "FacilityJobApplicationLogic": {"AcknowledgeAutoExploration"},
    "PendingJobComponent": {"AcknowledgeAutoExploration", "AutoJobKey", "GetAutoJobFromData",
        "HasAppliedOperation", "MarkAppliedOperation", "NormalizeAutoExplorationState",
        "ProjectAutoJobForClient", "RefreshAutoExploration", "GetCheckpointReadContext",
        "InvalidateCheckpointSession"},
    "PendingJobSupportLogic": {"SupportNormalizeAppliedOperations", "SupportNormalizePersistedSquadIds"},
    "MasterDataValueLogic": {"CopyJsonSafe", "IsInteger"},
    "PersistenceCodecAliasCatalogLogic": {"EnsureLoaded", "GetDeclaredRowCount", "FailLoad",
        "BuildLookupMaps", "GetAliasKeyByProperty", "GetFingerprint"},
    "PlayerSaveCoordinatorComponent": {"BuildByteReport"},
}
# Load the proposed pure helper when it exists; the same test also runs before
# the fix, when the producer never calls a pruning helper.
meta_source = (ROOT / "RootDesk/MyDesk/Character/Domain/CharacterMetaDomainLogic.mlua").read_text(encoding="utf-8")
if "method boolean PruneSettledAutoRunIds(" in meta_source:
    selections["CharacterMetaDomainLogic"].add("PruneSettledAutoRunIds")
for name, methods in selections.items():
    base.base.extend(name, methods)

# Stored-byte limits use the complete current codec, including account packing.
# A partial method list would miss helper calls and bypass the production writer flags.
for name in ("PersistenceRecordShapeCodecLogic", "PersistenceTextKeyCodecLogic", "PersistencePayloadCodecLogic"):
    h.load_class(name)


def dataset(name):
    rows = base.base.rows(name + ".csv")
    return lua.table_from({"GetRowCount": lambda _: len(rows),
        "GetCell": lambda _, index, key: rows[index - 1].get(key, "")})


g._DataService = lua.table_from({"GetTable": lambda _, name: dataset(name)})
row = next(r for r in base.base.rows("PersistenceDomainData.csv") if r["domainKey"] == "Characters")
descriptor = {key: int(value) if key in {"schemaVersion", "warnBytes", "maxBytes"} else value
    for key, value in row.items()}
g.characterDescriptor = lua.table_from(descriptor)

lua.execute("""
local originalDescriptor = _PersistenceDomainRegistryLogic.GetDescriptor
function _PersistenceDomainRegistryLogic:GetDescriptor(key)
    if key == "Characters" then return characterDescriptor end
    return originalDescriptor(self, key)
end
function _CharacterMetaDomainLogic:NormalizeCharacter(character, profile)
    return _CharacterMetaDomainSupportLogic:NormalizeCharacterCareerAndLoyalty(character)
end
function encodedCharacters(raw)
    local encoded = _PersistencePayloadCodecLogic:EncodePayload(raw or characters.PayloadJson, characterDescriptor)
    assert(encoded.ok, tostring(encoded.code))
    return encoded
end
local originalSave = manager.SaveDomainsAtomicAndWait
function manager:SaveDomainsAtomicAndWait(keys, reason)
    if enforceBudget then
        local encoded = encodedCharacters()
        local report = _PlayerSaveCoordinatorComponent:BuildByteReport(
            {Characters = encoded.storedJson}, {"Characters"})
        if report.overLimitKey ~= "" then
            budgetRejects = budgetRejects + 1
            return false
        end
    end
    return originalSave(self, keys, reason)
end
function receiptFixture()
    fixture("")
    outbox:RestorePayload("{}")
    stageFails, drainCalls, enforceBudget, budgetRejects = false, 0, false, 0
    local data = characters:CreateWorkingCopy()
    data.characters[1].baseName, data.characters[1].displayName = "Fixture", "Fixture"
    _CharacterMetaDomainLogic:EnsureCharacterMetaEnvelope(data, 10, 10)
    _CharacterMetaDomainLogic:NormalizeMeta(data, owner.PlayerComponent.ProfileCode)
    characters:ReplaceData(data)
    saved, attempts, saveFails = payloads(), 0, false
end
-- Retention storage is outside this ACK/repair boundary; keep cleanup inert in this fixture.
_AutoSnapshotRetentionLogic = _AutoSnapshotRetentionLogic or {}
_AutoSnapshotRetentionLogic.Cleanup = function() return {changed = false} end
function legacySettlementFixture(resultStatus)
    receiptFixture()
    local data = pending:CreateWorkingCopy()
    local result = nil
    if resultStatus ~= "NIL" then
        result = {status = resultStatus, code = resultStatus == "BLOCKED" and "INVENTORY_FULL" or "OK"}
    end
    data.jobs[pending:AutoJobKey("B")] = {
        jobId = "legacy-blocked", jobType = "AUTO_EXPLORATION", state = "SETTLEMENT", version = 4,
        snapshot = {schemaVersion = 1, squadId = "B"}, result = result,
        transitionTrace = {{state = "CLAIMABLE", atUtcMs = 1}, {state = "SIMULATING", atUtcMs = 2},
            {state = "SETTLEMENT", atUtcMs = 3}}
    }
    pending:ReplaceData(data)
    saved, attempts = payloads(), 0
end
function completeAuto(id, squad)
    local unit = _PersistenceUnitOfWorkLogic:Begin(owner, {
        {target = characters, domainKey = "Characters"}, {target = pending, domainKey = "PendingJobs"},
        {target = outbox, domainKey = "GameplayFactOutbox"}
    })
    assert(unit.ok)
    local data = pending:CreateWorkingCopy()
    -- Already-completed input from the simulation/settlement stage. No rewards
    -- are generated by this fixture; the actual finalizer compacts and saves it.
    local job = {jobId = id, state = "SETTLEMENT", completeAtUtcMs = 1234,
        snapshot = {schemaVersion = 1, squadId = squad},
        result = {status = "COMPLETE", replay = {memberIds = {starter.characterId},
            playerPartyId = "P01", parties = {P01 = {monsterKills = 2}}},
            settlement = {cargo = {retainedBp = 9000}}}}
    data.jobs[pending:AutoJobKey(squad)] = job
    pending:ReplaceData(data)
    local app = _ExplorationSettlementApplicationLogic
    app:ApplyAutoCharacterMeta(owner, characters, pending, data, job)
    return app:ClaimAutoFinalizeResponse(owner, unit, {pending = pending}, data,
        {ok = true, code = "OK", mutated = true, job = job}, {mutated = false}, id)
end
function ackAuto(id, squad, action)
    return _FacilityJobApplicationLogic:AcknowledgeAutoExploration(owner, squad, id, action or ("ack:" .. id))
end
function receipts() return characters:CreateWorkingCopy().characterMeta.lastSettledAutoRunIds end
function receiptCount()
    local count = 0
    for key, _ in pairs(receipts()) do if key ~= "schemaVersion" then count = count + 1 end end
    return count
end
function careerCount() return characters:CreateWorkingCopy().characters[1].career.expeditionCount end
""")


class AutoMetaReceiptLifetimeRegression(unittest.TestCase):
    def test_ack_requires_completed_settlement(self):
        for status in ("BLOCKED", "NIL", "PENDING"):
            with self.subTest(status=status):
                g.resultStatus = status
                lua.execute("""
                    legacySettlementFixture(resultStatus)
                    local before, count = payloads(), attempts
                    local result = ackAuto("legacy-blocked", "B", "hq-end:" .. resultStatus)
                    assert(not result.ok and result.code == "AUTO_JOB_NOT_SETTLED")
                    assertUnchanged(before)
                    assert(attempts == count)
                    assert(pending:CreateWorkingCopy().jobs["AUTO:B"] ~= nil)
                """)

    def test_rejected_legacy_blocked_ack_can_still_repair_to_claimable(self):
        lua.execute("""
            legacySettlementFixture("BLOCKED")
            local rejected = ackAuto("legacy-blocked", "B", "hq-end-blocked")
            assert(not rejected.ok and rejected.code == "AUTO_JOB_NOT_SETTLED")
            local repaired = pending:RefreshAutoExploration("B", "legacy-blocked", DateTime.UtcNow.Elapsed)
            assert(repaired.ok and repaired.mutated)
            assert(repaired.job.state == "CLAIMABLE" and repaired.job.result.status == "PENDING")
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] ~= nil)
        """)

    def test_completed_settlement_ack_still_deletes_the_job(self):
        lua.execute("""
            receiptFixture()
            assert(completeAuto("complete-ack", "B").ok)
            assert(ackAuto("complete-ack", "B", "ack-complete").ok)
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] == nil)
        """)

    def test_completed_ack_save_failure_restores_job_then_retry_succeeds(self):
        lua.execute("""
            receiptFixture()
            assert(completeAuto("complete-ack-retry", "B").ok)
            local before = payloads()
            saveFails = true
            local failed = ackAuto("complete-ack-retry", "B", "ack-complete-retry")
            assert(not failed.ok and failed.code == "SAVE_FAILED")
            assertUnchanged(before)
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] ~= nil)
            saveFails = false
            assert(ackAuto("complete-ack-retry", "B", "ack-complete-retry").ok)
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] == nil)
        """)

    def test_repeated_completion_and_ack_keeps_only_the_last_receipt(self):
        lua.execute("""
            receiptFixture()
            for index = 1, 100 do
                local id = string.format("auto:00000000-0000-0000-0000-%012d", index)
                assert(completeAuto(id, "B").ok)
                assert(ackAuto(id, "B").ok)
                local count = attempts
                assert(ackAuto(id, "B").ok)
                assert(attempts == count, "duplicate ACK saved again")
            end
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] == nil)
            assert(careerCount() == 100 and characters:CreateWorkingCopy().characters[1].loyalty == 100)
            assert(receiptCount() == 1, "ACKed receipts keep accumulating")
        """)

    def test_live_job_and_legacy_slot_markers_survive_other_completions(self):
        lua.execute("""
            receiptFixture()
            assert(completeAuto("kept-A", "A").ok)
            local data = characters:CreateWorkingCopy()
            data.characterMeta.lastSettledAutoRunIds["AUTO:A"] = "kept-A"
            characters:ReplaceData(data)
            saved = payloads()
            assert(completeAuto("old-B", "B").ok)
            assert(ackAuto("old-B", "B").ok)
            assert(completeAuto("new-B", "B").ok)
            local marks = receipts()
            assert(marks["kept-A"] == "kept-A" and marks["AUTO:A"] == "kept-A")
            assert(marks["new-B"] == "new-B" and marks["old-B"] == nil)
            assert(careerCount() == 3)
            local current = pending:CreateWorkingCopy()
            assert(not _ExplorationSettlementApplicationLogic:ApplyAutoCharacterMeta(
                owner, characters, pending, current, current.jobs["AUTO:A"]))
            assert(careerCount() == 3)
        """)

    def test_failed_cleanup_commit_restores_old_receipt_then_retry_succeeds(self):
        lua.execute("""
            receiptFixture()
            assert(completeAuto("old", "B").ok)
            assert(ackAuto("old", "B").ok)
            local before = payloads()
            saveFails = true
            local result = completeAuto("new", "B")
            assert(not result.ok and result.code == "SAVE_FAILED")
            assertUnchanged(before)
            assert(receipts().old == "old" and receipts().new == nil and careerCount() == 1)
            saveFails = false
            assert(completeAuto("new", "B").ok)
            assert(receipts().old == nil and receipts().new == "new" and careerCount() == 2)
            assert(saved.Characters == characters.PayloadJson)
        """)

    def test_valid_near_limit_history_can_commit_the_next_expedition(self):
        lua.execute("receiptFixture()")
        opening = json.loads(g.characters.PayloadJson)

        def history(count):
            data = json.loads(json.dumps(opening))
            data["characterMeta"]["lastSettledAutoRunIds"] = {"schemaVersion": 1, **{
                f"auto:00000000-0000-0000-0000-{i:012d}": f"auto:00000000-0000-0000-0000-{i:012d}"
                for i in range(1, count + 1)}}
            data["characters"][0]["career"]["expeditionCount"] = count
            data["characters"][0]["loyalty"] = min(count, 100)
            return json.dumps(data, ensure_ascii=False, separators=(",", ":"))

        low, high = 1, 4000
        while low < high:
            middle = (low + high + 1) // 2
            size = g.encodedCharacters(history(middle))["storedBytes"]
            if size <= descriptor["maxBytes"]:
                low = middle
            else:
                high = middle - 1
        # This is a bulk historical fixture below the current real stored-byte
        # cap, not a claim that a native service accepted an oversized value.
        g.nearLimitRaw, g.historicalCount = history(low), low
        lua.execute("""
            characters:RestorePayload(nearLimitRaw)
            assert(encodedCharacters().storedBytes <= characterDescriptor.maxBytes)
            saved = payloads()
            enforceBudget = true
            local result = completeAuto("auto:99999999-9999-9999-9999-999999999999", "B")
            assert(result.ok, "old receipts blocked next settlement: " .. tostring(result.code))
            assert(budgetRejects == 0 and receiptCount() == 1)
            assert(careerCount() == historicalCount + 1)
            assert(encodedCharacters().storedBytes < characterDescriptor.warnBytes)
            assert(saved.Characters == characters.PayloadJson)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
