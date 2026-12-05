"""Promotion claims at a tier level cap grant exactly one level (a regular PENDING offer) and never bank
discarded EXP. Until 2026-10-17 the claim kept the level; the user asked for Lv10 -> Lv11 with the normal
level-up popups.

Reuses the promotion-start fixture ports; adds actual XP/mastery, claim, fact
routing and six-domain UoW methods. CSV hydration, JSON/Entity/clock,
fact storage/Drain and atomic storage are explicit local ports.
Jobs are produced by the real domain start (cost debit was tested separately).
No Maker, native persistence, real-time wait or full growth-choice flow runs.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lifecycle_retention_test_support import LIFECYCLE_RETENTION_METHODS
import unittest
import promotion_auto_occupancy_regression as base

ROOT, h, lua, g, rows, dataset = base.ROOT, base.h, base.lua, base.g, base.rows, base.dataset
csv_inputs = base.csv_inputs

def extend(name, methods):
    existing = h.classes.pop(name, None)
    loaded = h.load_class(name, methods)
    if existing is not None:
        for method in methods:
            assert loaded[method] is not None, (name, method)
            existing[method] = loaded[method]
        h.classes[name] = existing
        g["_" + name] = existing

selections = {
    "FacilityJobApplicationLogic": {"ClaimLifecycleJob", "ClaimLifecycleJobMode"},
    "PendingJobComponent": {"ClaimLifecycleJob"},
    "PendingJobSupportLogic": {"SupportClaimLifecycleJob", "SupportCommitCharacterMap"},
    "SquadDataComponent": base.crud,
    "CharacterMetaDomainLogic": {"PrepareRetirementSnapshot"},
    "GameplayFactOutboxLogic": {"StageLifecycle"},
    "FacilityLogic": {"ClaimJob"},
    "FacilityJobDomainLogic": {"RefreshJob", "ClaimJob", "ClaimJob_HandlePromote"},
    "FacilityTrainingPolicyLogic": {"GetPotentialGain", "RollPotentialGain"},
    "CharacterDomainLogic": {"ResolveDefaultUniqueSkillId", "MigrateRetiredSlotSkills"},
    "SkillSelectionPolicyLogic": {"ResolveLevelUpSkillId", "ResolveInheritedSkillId", "MigratePendingLevelUpSkills"},
    "UniqueSkillEvolutionCatalogLogic": {"EnsureLoaded", "Get", "GetIds", "GetGenerationIds", "GetUnlockedLevel", "GetEquipped", "NormalizeSelection", 'GetSkillIds', 'GetGenerationIdsForStage', 'RollGeneralUniqueSkill', 'GetUnlockedSkills', 'ValidateOwnership', 'GrantPromotionSkill'},
    "SkillCompatibilityCatalogLogic": {"EnsureLoaded", "ReadLegacyPool", "RejectAliasGraph",
        "IsKnownLegacyUnique", "IsKnownLegacySlot", "GetLegacyUniqueCandidates",
        "GetLegacySlotCandidates", "ResolveLegacyUnique"},
    "MasterDataValueLogic": {"CopyValue"},
    "MonsterSkillCatalogLogic": {"EnsureLoaded", "ParseSkillIdentity", "Get", "GetOwned", "GetIds"},
    "CharacterGenerationCatalogLogic": {"IsValidRuid", "ParseGenerationRulesFromData", "ValidateGenerationRulePolicy",
        "LoadGenerationRules", "LoadReservedNameRules", "LoadScoutBandCatalog", "LoadNamePoolCatalog",
        "LoadAvatarCategoryPolicies", "LoadAvatarPartPools", "LoadAvatarPoolCatalog", "EnsureLoaded",
        "GetRuleInteger", "GetRosterBaseCapacity", "GetRosterMaxExtraSlots", "StableHash"},
    "CharacterAvatarPartCatalogSupportLogic": {"IsValidOutfitSet", "ParseRows", "BuildIndexes", "ValidatePools", "Load"},
    "CombatSkillCatalogLogic": {"EnsureLoaded", "SelectUniqueSkillId"},
    "SkillDefinitionCatalogLogic": {"EnsureLoaded_StageUniqueSkillRow", "EnsureLoaded_ParseSkillRows",
        "EnsureLoaded_ParseAliasRows", "EnsureLoaded", "ValidateState", "CanonicalSkillId", "ResolveRetiredSlotSkill"},
    "CharacterProgressionRepositoryLogic": {"GetLevelGrowth", "ResolvePotentialGain", "RollPotentialGain"},
    "CharacterLifecycleCatalogLogic": {"GetLifecycleRule", "GetPromotionRule", "GetLevelCap", "CopyValue"},
    "SkillGrowthRuleCatalogLogic": {"GetMaximumPowerScoreLevel", "GetSystemNumber", "GetMasteryLevel"},
    "SkillCatalogCodecLogic": {"DecodeOptionalJsonCell", "CopyValue"},
    "DeterministicRandomLogic": {"GetLegacyCharacterGenerationVersion",
        "GetLegacyCharacterGenerationPolicyFingerprintV1", "Djb2HashFromSeedV1", "Djb2HashV1", "LegacyCharacterHashV1", "LegacyCharacterRollV1"},
    "FacilityScoutPolicyLogic": {"RollPersonalityTag"},
    "SettlementRewardPolicyLogic": {"ApplyExperienceToCharacter", "RequiredExpForLevel"},
    "FixedPointMathLogic": {"BasisPointsFull"},
    "SkillMasteryProgressPolicyLogic": {"GetRunSlotExp", "GrantRunMasteryExp", "CollectTrainableSlots",
        "ApplySlotMastery", "AdvanceMastery"},
}
for name, methods in selections.items():
    extend(name, methods)
for name, methods in LIFECYCLE_RETENTION_METHODS.items():
    extend(name, methods)

def numbers(row):
    return {key: int(value) for key, value in row.items() if value.lstrip("-").isdigit()}

repo, life, skill = g._CharacterProgressionRepositoryLogic, g._CharacterLifecycleCatalogLogic, g._SkillGrowthRuleCatalogLogic
repo.LevelGrowth = lua.table_from({int(r["level"]): numbers(r) for r in rows("LevelGrowthData.csv")}, recursive=True)
repo.PotentialGrowth = lua.table_from([numbers(r) for r in rows("PotentialGrowthData.csv")], recursive=True)
life.LifecycleRule = lua.table_from(numbers(rows("CharacterLifecycleRuleData.csv")[0]))
life.Promotions = lua.table_from({int(r["promotion"]): numbers(r) for r in rows("PromotionProgressionData.csv")
    if r["enabled"] == "true"}, recursive=True)
skill.PowerScores = lua.table_from({r["sourceKind"] + ":" + r["sourceKey"]: int(r["powerScore"])
    for r in rows("SkillPowerScoreData.csv") if r["enabled"] == "true"})
skill.MasteryLevels = lua.table_from({int(r["masteryLevel"]): numbers(r) for r in rows("SkillMasteryRuleData.csv")
    if r["enabled"] == "true"}, recursive=True)
catalog_data = {
    "UniqueSkillEvolutionData": dataset("UniqueSkillEvolutionData.csv"),
    "MonsterSkillData": dataset("MonsterSkillData.csv"),
    "MonsterFullData": dataset("MonsterFullData.csv"),
    "SkillCatalogData": dataset("SkillCatalogData.csv"),
    "SkillAliasData": dataset("SkillAliasData.csv"),
    "SkillCompatibilityData": dataset("SkillCompatibilityData.csv"),
    "SkillLegacyPoolData": dataset("SkillLegacyPoolData.csv"),
    "PromotionProgressionData": dataset("PromotionProgressionData.csv"),
    "CharacterNamePoolData": dataset("CharacterNamePoolData.csv"),
    "AvatarPartPoolData": dataset("AvatarPartPoolData.csv"),
    "AvatarPartCategoryData": dataset("AvatarPartCategoryData.csv"),
    "CharacterGenerationRuleData": dataset("CharacterGenerationRuleData.csv"),
    "ScoutGenerationBandData": dataset("ScoutGenerationBandData.csv"),
    "CharacterReservedNameData": dataset("CharacterReservedNameData.csv"),
}
g._DataService = lua.table_from({"GetTable": lambda _, name: catalog_data.get(name)})
generation = g._CharacterGenerationCatalogLogic
assert generation.EnsureLoaded(generation)
unique = g._UniqueSkillEvolutionCatalogLogic
assert unique.EnsureLoaded(unique)
monster = g._MonsterSkillCatalogLogic
monster.IsServer = lambda _: True
assert monster.EnsureLoaded(monster)
assert g._SkillDefinitionCatalogLogic.EnsureLoaded(g._SkillDefinitionCatalogLogic)
assert g._CombatSkillCatalogLogic.EnsureLoaded(g._CombatSkillCatalogLogic)
g.slotSkillId = next(r["skillId"] for r in rows("SkillCatalogData.csv")
    if r["skillClass"] == "SLOT" and r["enabled"] == "true")

lua.execute("""
squads = _SquadDataComponent
outbox = {PayloadJson = "{}"}
function outbox:RestorePayload(raw) self.PayloadJson = raw end
quests = {PayloadJson = '{"schemaVersion":1,"applied":0}'}
achievements = {PayloadJson = '{"schemaVersion":1,"applied":0}'}
function quests:RestorePayload(raw) self.PayloadJson = raw end
function achievements:RestorePayload(raw) self.PayloadJson = raw end
components["script.SquadDataComponent"] = squads
components["script.PlayerGameplayFactOutboxComponent"] = outbox
components["script.PlayerQuestProgressComponent"] = quests
components["script.PlayerAchievementProgressComponent"] = achievements
squads.Entity, outbox.Entity, quests.Entity, achievements.Entity = owner, owner, owner, owner
owner.PlayerComponent = {ProfileCode = "fixture-owner"}
_PersistenceDomainRegistryLogic.SquadsKey = "Squads"
_PersistenceDomainRegistryLogic.GameplayFactOutboxKey = "GameplayFactOutbox"
_PersistenceDomainRegistryLogic.QuestProgressKey = "QuestProgress"
_PersistenceDomainRegistryLogic.AchievementProgressKey = "AchievementProgress"
-- The composition request-unit tracker reads the coordinator runtime table; this port has no units.
coordinator._T = coordinator._T or {}
_PersonalityPolicyLogic = {SelectTag = function() return "fixture-personality" end}
function _GameplayFactOutboxLogic:Stage(owner, factId, factType, amount, payload)
    if stageFails then return false end
    local data = _HttpService:JSONDecode(outbox.PayloadJson)
    data[factId] = {factType = factType, amount = amount}
    outbox:RestorePayload(_HttpService:JSONEncode(data))
    return true
end
function _GameplayFactOutboxLogic:Drain(owner) drainCalls = drainCalls + 1 end
-- Settlement attempt counting has its own regression (daily_attempt_objectives); this fixture only needs success.
function _GameplayFactOutboxLogic:StageExplorationAttempt() return not stageFails end
function _GameplayFactOutboxLogic:PrepareDrain(unit)
    local captured = {}
    for _, entry in ipairs(unit.entries or {}) do captured[entry.domainKey] = entry.target end
    assert(captured.GameplayFactOutbox == outbox and captured.QuestProgress == quests
        and captured.AchievementProgress == achievements, "fact participants missing from lifecycle UoW")
    local q = _HttpService:JSONDecode(quests.PayloadJson); q.applied = (q.applied or 0) + 1
    local a = _HttpService:JSONDecode(achievements.PayloadJson); a.applied = (a.applied or 0) + 1
    quests:RestorePayload(_HttpService:JSONEncode(q)); achievements:RestorePayload(_HttpService:JSONEncode(a))
    prepareDrainCalls = prepareDrainCalls + 1
    return {ok = true, applied = 1}
end
function payloads()
    return {PendingJobs = pending.PayloadJson, Resources = resources.PayloadJson,
        Inventory = inventory.PayloadJson, Characters = characters.PayloadJson,
        Squads = squads.PayloadJson, GameplayFactOutbox = outbox.PayloadJson,
        QuestProgress = quests.PayloadJson, AchievementProgress = achievements.PayloadJson}
end
function overflowFixture(rank, amountKind, oldResolved)
    fixture("")
    squads:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, squads = {}}))
    outbox:RestorePayload("{}")
    quests:RestorePayload('{"schemaVersion":1,"applied":0}')
    achievements:RestorePayload('{"schemaVersion":1,"applied":0}')
    local data = characters:CreateWorkingCopy()
    local character = _CharacterDomainLogic:NormalizeCharacter(data.characters[1])
    character.promotion, character.uniqueSkillLevel = rank, rank + 1
    -- Build a coherent previously-earned legacy history before running the real overflow producer.
    character.uniqueSkillsByStage = nil
    character.uniqueSkillId = "unique_v2_vitality"
    character.equippedUniqueSkillId = ""
    _UniqueSkillEvolutionCatalogLogic:NormalizeSelection(character)
    character.skillSlots.slot1 = slotSkillId
    character.skillSlotMetadata = {schemaVersion = 1, slot1 = {
        skillId = slotSkillId, masteryLevel = 1, masteryExp = 0}}
    -- Promotion is only available at the current tier cap (Lv10/20/30/40) of the continuous level.
    character.level = _CharacterLifecycleCatalogLogic:GetLevelCap(rank)
    assert(character.level >= 10)
    threshold = _SettlementRewardPolicyLogic:RequiredExpForLevel(character.level)
    assert(threshold > 0)
    local amounts = {ZERO = 0, PARTIAL = threshold - 1, EXACT = threshold, EXCESS = threshold + 1000}
    sourceExp = amounts[amountKind]
    assert(sourceExp ~= nil)
    if oldResolved then
        -- Retained historical Lv2 receipts: their growth resolution is outside this fixture.
        character.pendingLevelUps.offersById = {
            ["promotion-overflow:JOB_0:" .. character.characterId .. ":2"] = {
                level = 2, state = "RESOLVED"},
            ["settlement:run-old:experience:" .. character.characterId .. ":2"] = {
                level = 2, state = "RESOLVED"}}
        character.pendingLevelUps.count = 0
    end
    -- Settlement grants run mastery beside the XP converter; the converter itself must not.
    if sourceExp > 0 then
        _SkillMasteryProgressPolicyLogic:GrantRunMasteryExp(character, _FixedPointMathLogic:BasisPointsFull())
    end
    local masteryBefore = character.skillSlotMetadata.slot1.masteryExp
    local granted = _SettlementRewardPolicyLogic:ApplyExperienceToCharacter(character, sourceExp, "settlement:run-current:experience")
    assert(granted.gainedLevels == 0 and character.exp == 0)
    assert(character.skillSlotMetadata.slot1.masteryExp == masteryBefore, "XP converter granted mastery")
    assert(character.overflowExp == 0, "capped EXP was banked instead of discarded")
    if sourceExp > 0 then
        local mastery = character.skillSlotMetadata.slot1
        assert(mastery.masteryLevel > 1 or mastery.masteryExp > 0, "mastery producer was not exercised")
    end
    local pendingData = pending:CreateWorkingCopy()
    local result = _FacilityJobDomainLogic:StartJob(pendingData.lifecycle,
        {[character.characterId] = character}, "PROMOTE", character.characterId, DateTime.UtcNow.Elapsed, "start-promotion")
    assert(result.ok, tostring(result.code))
    claimJobId = result.job.jobId
    pendingData.lifecycle = result.state
    characters:ReplaceData(data)
    pending:ReplaceData(pendingData)
    DateTime.UtcNow.Elapsed = result.job.completeAtUtcMs
    beforeCharacter = characters:CreateWorkingCopy().characters[1]
    saved, attempts, saveFails, stageFails, drainCalls, prepareDrainCalls = payloads(), 0, false, false, 0, 0
end
function claim(action)
    return app:ClaimLifecycleJob(owner, claimJobId, action or "claim-original")
end
function assertPromoted()
    local character = characters:FindCharacter(starter.characterId)
    assert(character.promotion == beforeCharacter.promotion + 1)
	assert(_UniqueSkillEvolutionCatalogLogic:ValidateOwnership(character) == "OK")
	assert(#_UniqueSkillEvolutionCatalogLogic:GetUnlockedSkills(character) == character.promotion + 1)
	assert(character.equippedUniqueSkillId == beforeCharacter.equippedUniqueSkillId)
	for key, id in pairs(beforeCharacter.uniqueSkillsByStage) do
	    assert(character.uniqueSkillsByStage[key] == id, "promotion rewrote an earned general unique skill")
	end
    assert(character.overflowExp == 0)
    -- 2026-10-17: the promotion crosses into the new tier (Lv10 -> Lv11) with one regular PENDING offer keyed
    -- by the job; stats roll later through ResolveLevelUp, so they are unchanged here. EXP restarts from zero.
    assert(character.level == beforeCharacter.level + 1 and character.exp == 0,
        "promotion did not grant exactly one level: " .. tostring(character.level))
    assert(character.pendingLevelUps.count == 1)
    local pendingOffers = 0
    for id, offer in pairs(character.pendingLevelUps.offersById or {}) do
        if type(offer) == "table" and offer.state == "PENDING" then
            pendingOffers = pendingOffers + 1
            assert(id == "promotion:" .. claimJobId .. ":" .. character.characterId .. ":" .. tostring(character.level), id)
            assert(offer.level == character.level and offer.offerId == id)
        end
    end
    assert(pendingOffers == 1, "promotion level-up offer count: " .. tostring(pendingOffers))
    assert(pending:GetData().lifecycle.jobs[claimJobId].result.level == character.level)
    local beforeMastery, afterMastery = beforeCharacter.skillSlotMetadata.slot1, character.skillSlotMetadata.slot1
    assert(afterMastery.masteryLevel == beforeMastery.masteryLevel
        and afterMastery.masteryExp == beforeMastery.masteryExp, "overflow granted mastery twice")
    assert(character.skillSlots.slot1 == beforeCharacter.skillSlots.slot1)
    for stat, value in pairs(beforeCharacter.stats) do
        assert(character.stats[stat] == value, "promotion changed stat: " .. stat)
    end
    local claimedJob = pending:GetData().lifecycle.jobs[claimJobId]
    local potentialSeed = _CharacterGenerationCatalogLogic:StableHash("promotion-potential:" .. claimJobId
        .. ":" .. tostring(claimedJob.seed or 0) .. ":" .. character.characterId)
    local potentialGain = _FacilityTrainingPolicyLogic:RollPotentialGain(beforeCharacter.potential, potentialSeed)
    assert(potentialGain <= _FacilityTrainingPolicyLogic:GetPotentialGain(beforeCharacter.potential))
    assert(character.potential == math.min(lifeCap, beforeCharacter.potential + potentialGain))
    assert(character.uniqueSkillLevel == beforeCharacter.uniqueSkillLevel + 1)
    -- 2026-10-21: personality is fixed at creation; a promotion never offers or applies another one.
    assert(character.pendingPersonalityChoice == nil, "promotion created a personality choice")
    assert(character.personalityTag == beforeCharacter.personalityTag, "promotion changed personality")
    assert(pending:GetData().lifecycle.jobs[claimJobId].result.personalityCandidate == nil)
    assert(pending:GetData().lifecycle.jobs[claimJobId].state == "CLAIMED")
    assert(resources.PayloadJson == saved.Resources and inventory.PayloadJson == saved.Inventory
        and squads.PayloadJson == saved.Squads)
    local facts = _HttpService:JSONDecode(outbox.PayloadJson)
    assert(facts["lifecycle:" .. claimJobId].factType == "CHARACTER_PROMOTE")
end
lifeCap = _CharacterLifecycleCatalogLogic:GetLifecycleRule().promotionPotentialCap
""")

class PromotionOverflowClaimRegression(unittest.TestCase):
    def tearDown(self):
        errors = list(g.security_error_logs.values())
        self.assertTrue(all(e == "DE-PERSIST MUTATION_ACK_FAILED domain=PendingJobs" for e in errors), errors)
        g.security_error_logs = lua.table()

    def test_promotion_potential_gain_rolls_inside_each_band(self):
        # 2026-10-18: <=79 rolls 1~3, 80~89 rolls 0~1, 90+ never grows from promotion.
        seen = lua.eval("""function(potential)
            local values = {}
            for seed = 1, 400 do
                local gain = _FacilityTrainingPolicyLogic:RollPotentialGain(potential, seed * 7919)
                values[gain] = (values[gain] or 0) + 1
            end
            return values
        end""")
        for potential, expected in ((60, {1, 2, 3}), (79, {1, 2, 3}), (80, {0, 1}), (89, {0, 1}),
                                    (90, {0}), (95, {0}), (100, {0})):
            self.assertEqual(set(dict(seen(potential)).keys()), expected, potential)
        same = lua.eval("function() return _FacilityTrainingPolicyLogic:RollPotentialGain(72, 123456) end")
        self.assertEqual(same(), same())

    def test_capped_exp_is_discarded_and_claim_grants_one_level_at_each_promotion(self):
        for rank in range(int(life.GetMaxPromotion(life))):
            for amount in ("ZERO", "PARTIAL", "EXACT", "EXCESS"):
                with self.subTest(rank=rank, amount=amount):
                    lua.execute(f'overflowFixture({rank}, "{amount}"); assert(claim().ok); assertPromoted()')

    def test_exp_levels_continuously_until_the_tier_cap_then_stops(self):
        lua.execute("""
            local character = {characterId = "cap-char", level = 15, promotion = 1, exp = 0}
            local granted = _SettlementRewardPolicyLogic:ApplyExperienceToCharacter(character, 10000000, "cap-op")
            assert(granted.gainedLevels == 5 and character.level == 20, tostring(character.level))
            assert(character.exp == 0 and character.overflowExp == 0)
            assert(character.pendingLevelUps.count == 5)
            granted = _SettlementRewardPolicyLogic:ApplyExperienceToCharacter(character, 5000, "cap-op-2")
            assert(granted.gainedLevels == 0 and character.level == 20 and character.exp == 0)
            character.promotion = 2
            granted = _SettlementRewardPolicyLogic:ApplyExperienceToCharacter(character,
                _SettlementRewardPolicyLogic:RequiredExpForLevel(20), "cap-op-3")
            assert(granted.gainedLevels == 1 and character.level == 21 and character.exp == 0)
        """)

    def test_legacy_per_promotion_level_converts_once(self):
        lua.execute("""
            local legacy = {level = 3, promotion = 2, overflowExp = 700, career = {maxLevel = 10},
                pendingLevelUps = {count = 1, offersById = {schemaVersion = 1, a = {level = 3, state = "PENDING"}}}}
            assert(_CharacterDomainLogic:ConvertLegacyLevel(legacy))
            assert(legacy.level == 23 and legacy.overflowExp == 0 and legacy.career.maxLevel == 23)
            assert(legacy.pendingLevelUps.offersById.a.level == 23)
            assert(legacy.levelVersion == _CharacterDomainLogic.ContinuousLevelVersion)
            assert(not _CharacterDomainLogic:ConvertLegacyLevel(legacy) and legacy.level == 23)
        """)

    def test_same_or_fresh_claim_action_does_not_repeat_growth(self):
        for action in ("claim-original", "claim-fresh"):
            with self.subTest(action=action):
                lua.execute(f"""
                    overflowFixture(1, "EXACT")
                    assert(claim().ok); assertPromoted()
                    local before, count = payloads(), attempts
                    assert(claim("{action}").ok); assertPromoted()
                    assertUnchanged(before)
                    assert(attempts == count)
                """)

    def test_save_failure_restores_all_six_domains_before_retry(self):
        lua.execute("""
            overflowFixture(0, "EXACT")
            local before = payloads()
            saveFails = true
            local result = claim()
            assert(not result.ok and result.code == "SAVE_FAILED")
            assertUnchanged(before)
            for key, value in pairs(saved) do assert(value == before[key]) end
            assert(drainCalls == 0)
            saveFails = false
            assert(claim().ok); assertPromoted()
            assert(attempts == 2 and drainCalls == 0 and prepareDrainCalls == 2)
        """)

    def test_fact_stage_failure_restores_all_six_domains_before_retry(self):
        lua.execute("""
            overflowFixture(0, "PARTIAL")
            local before = payloads()
            stageFails = true
            local result = claim()
            assert(not result.ok and result.code == "FACT_STAGE_FAILED")
            assertUnchanged(before)
            assert(attempts == 0 and drainCalls == 0)
            stageFails = false
            assert(claim().ok); assertPromoted()
        """)

    def test_not_ready_claim_leaves_character_unchanged(self):
        lua.execute("""
            overflowFixture(1, "EXACT")
            DateTime.UtcNow.Elapsed = DateTime.UtcNow.Elapsed - 1
            local before = payloads()
            local result = claim()
            assert(not result.ok and result.code == "JOB_NOT_READY")
            assertUnchanged(before)
            assert(attempts == 0)
        """)

    def test_retained_resolved_lv2_offers_do_not_hide_new_promotion_offer(self):
        lua.execute("""
            overflowFixture(1, "EXACT", true)
            assert(claim().ok); assertPromoted()
            local offers = characters:FindCharacter(starter.characterId).pendingLevelUps.offersById
            for id, old in pairs(beforeCharacter.pendingLevelUps.offersById) do
                if type(old) == "table" then assert(offers[id].state == "RESOLVED") end
            end
        """)

if __name__ == "__main__":
    unittest.main(verbosity=2)
