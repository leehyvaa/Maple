"""Retained personality requests cannot consume a later promotion's choice.

Runs actual personality Application/policy, meta ledger/envelope, promotion
start/claim and payload/UoW methods in the existing Lua 5.4 fixture. Cosmetics
normalization, response projection, CSV hydration, Entity/identity, clock, JSON,
fact storage and atomic storage are explicit ports. Between promotions the
fixture supplies a saved Lv10 state; it does not simulate earning those levels.
No Maker, native persistence, RPC scheduling or full growth selection runs.
"""
import unittest
import promotion_overflow_claim_regression as base

ROOT, h, lua, g = base.ROOT, base.h, base.lua, base.g
for name, methods in {
    "CharacterMetaApplicationLogic": {"FindOwner", "ValidateRequest", "CommitUnitOfWork", "HandleResolvePersonality"},
    "CharacterMetaDomainLogic": {"NormalizeMeta", "EnsureCharacterMetaEnvelope", "NormalizeCareerArchive",
        "DeduplicateGeneratedNames", "FindCharacter", "MarkMetaOperation"},
    "FacilityLogic": {"ResolvePersonalityChoice"},
    "FacilityTrainingDomainLogic": {"ResolvePersonalityChoice"},
    "FacilityTrainingPolicyLogic": {"ResolvePersonalityChoice"},
}.items():
    base.extend(name, methods)

relationship = {r["ruleId"]: int(r["numberValue"]) for r in base.rows("CharacterRelationshipRuleData.csv")
    if r["numberValue"].lstrip("-").isdigit()}
generation = {r["ruleId"]: int(r["numberValue"]) for r in base.rows("CharacterGenerationRuleData.csv")
    if r["numberValue"].lstrip("-").isdigit()}
g._CharacterRelationshipCatalogLogic = lua.table_from({
    "EnsureLoaded": lambda _: True, "GetInteger": lambda _, key: relationship[key]})
g._CharacterGenerationCatalogLogic = lua.table_from({
    "GetRosterBaseCapacity": lambda _: generation["ROSTER_BASE_CAPACITY"],
    "GetRosterMaxExtraSlots": lambda _: generation["ROSTER_MAX_EXTRA_SLOTS"]})

lua.execute('''
personalityApp = _CharacterMetaApplicationLogic
owner.PlayerComponent.UserId = "test-user"
_UserService = {UserEntities = {Values = {owner}}}
components["script.PlayerIdentityComponent"] = {MatchesCurrentPlayer = function() return true end}
-- Appearance/name migration is outside the selection transaction under test.
function _CharacterMetaDomainLogic:NormalizeCharacter(character, profile) return false end
-- Production BuildResponse may separately refresh other data. This port exposes
-- only the selection result; save counts below cover the choice transaction.
function personalityApp:BuildResponse(operation, ok, code, entity, reveal)
    return {operation = operation, ok = ok, code = code}
end
function choose(action, apply)
    return personalityApp:HandleResolvePersonality("test-user", starter.characterId, apply, action)
end
function choiceCharacter() return characters:CreateWorkingCopy().characters[1] end
function personalityFixture()
    overflowFixture(0, "ZERO")
    assert(claim().ok)
    local data = characters:CreateWorkingCopy()
    data.characters[1].personalityTag = "fixture-original"
    data.characters[1].baseName = "Fixture"
    data.characters[1].displayName = "Fixture"
    _CharacterMetaDomainLogic:EnsureCharacterMetaEnvelope(data,
        _CharacterGenerationCatalogLogic:GetRosterBaseCapacity(),
        _CharacterGenerationCatalogLogic:GetRosterMaxExtraSlots())
    characters:ReplaceData(data)
    saved, attempts = payloads(), 0
end
function nextPromotion()
    local data = characters:CreateWorkingCopy()
    local character = data.characters[1]
    -- Explicit already-earned Lv10 fixture, preserving the real prior meta receipt.
    character.level, character.exp = _CharacterProgressionRepositoryLogic:GetMaxLevel(), 0
    character.pendingLevelUps = {count = 0, offersById = {schemaVersion = 1}}
    local pendingData = pending:CreateWorkingCopy()
    local result = _FacilityJobDomainLogic:StartJob(pendingData.lifecycle,
        {[character.characterId] = character}, "PROMOTE", character.characterId,
        DateTime.UtcNow.Elapsed, "start-second-promotion")
    assert(result.ok and result.job ~= nil, tostring(result.code))
    claimJobId = result.job.jobId
    pendingData.lifecycle = result.state
    characters:ReplaceData(data)
    pending:ReplaceData(pendingData)
    DateTime.UtcNow.Elapsed = result.job.completeAtUtcMs
    saved = payloads()
    assert(claim("claim-second-promotion").ok)
    assert(choiceCharacter().promotion == 2)
    assert(choiceCharacter().pendingPersonalityChoice.state == "PENDING")
    assert(characters:GetData().characterMeta.appliedOps["choice-first"] == true)
end
''')


class PromotionPersonalityRetryRegression(unittest.TestCase):
    def test_retained_request_after_next_promotion_preserves_new_choice(self):
        for first in (False, True):
            for replay in (False, True):
                with self.subTest(first=first, replay=replay):
                    g.firstApply, g.replayApply = first, replay
                    lua.execute('''
                        personalityFixture()
                        assert(choose("choice-first", firstApply).ok)
                        nextPromotion()
                        -- Simulated reload from the local durable port, not native reconnect.
                        characters:RestorePayload(saved.Characters)
                        local before, count = payloads(), attempts
                        assert(choose("choice-first", replayApply).ok)
                        assert(choiceCharacter().pendingPersonalityChoice.state == "PENDING",
                            "retained request consumed next promotion choice")
                        assertUnchanged(before)
                        assert(attempts == count)
                        assert(choose("choice-second", replayApply).ok)
                        local character = choiceCharacter()
                        assert(character.pendingPersonalityChoice.state == "RESOLVED")
                        assert(character.pendingPersonalityChoice.operationId == "choice-second")
                        assert(character.pendingPersonalityChoice.appliedCandidate == replayApply)
                    ''')

    def test_immediate_duplicate_keeps_first_decision(self):
        for apply in (False, True):
            with self.subTest(apply=apply):
                g.apply = apply
                lua.execute('''
                    personalityFixture()
                    local candidate = choiceCharacter().pendingPersonalityChoice.candidateTag
                    assert(choose("choice-first", apply).ok)
                    assert(choiceCharacter().personalityTag == (apply and candidate or "fixture-original"))
                    local before, count = payloads(), attempts
                    assert(choose("choice-first", not apply).ok)
                    assert(choose("different-id-same-resolved-choice", not apply).ok)
                    assertUnchanged(before)
                    assert(attempts == count)
                ''')

    def test_failed_choice_restores_payload_and_receipt_before_retry(self):
        for apply in (False, True):
            with self.subTest(apply=apply):
                g.apply = apply
                lua.execute('''
                    personalityFixture()
                    local before = payloads()
                    saveFails = true
                    local result = choose("choice-first", apply)
                    assert(not result.ok and result.code == "SAVE_FAILED")
                    assertUnchanged(before)
                    assert(saved.Characters == before.Characters)
                    assert(characters:GetData().characterMeta.appliedOps["choice-first"] == nil)
                    saveFails = false
                    assert(choose("choice-first", apply).ok)
                    assert(choiceCharacter().pendingPersonalityChoice.state == "RESOLVED")
                    assert(characters:GetData().characterMeta.appliedOps["choice-first"] == true)
                    assert(attempts == 2)
                ''')

    def test_choice_preserves_previously_saved_growth_fields(self):
        for apply in (False, True):
            with self.subTest(apply=apply):
                g.apply = apply
                lua.execute('''
                    personalityFixture()
                    local data = characters:CreateWorkingCopy()
                    -- An independent committed growth state, not a fabricated execution result.
                    data.characters[1].stats.str = data.characters[1].stats.str + 2
                    data.characters[1].ability = data.characters[1].ability + 2
                    data.characters[1].pendingLevelUps = {count = 1, offersById = {
                        ["growth-after-promotion"] = {level = 2, state = "SKILL_CHOICE", result = {marker = 123}}}}
                    characters:ReplaceData(data)
                    saved = payloads()
                    local before = choiceCharacter()
                    assert(choose("choice-first", apply).ok)
                    local after = choiceCharacter()
                    assert(after.stats.str == before.stats.str and after.ability == before.ability)
                    assert(after.pendingLevelUps.count == 1)
                    assert(after.pendingLevelUps.offersById["growth-after-promotion"].result.marker == 123)
                    assert(after.pendingLevelUps.offersById["growth-after-promotion"].state == "SKILL_CHOICE")
                ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
