"""Retained retirement claims must not regrant after resource receipt eviction.
Actual start/claim/cancel, job reward, wallet ledger, regular squad/inventory cleanup and six-domain UoW execute.
Native services, career metadata reconciliation, empty special formations, fact storage and Drain are explicit ports.
No native DataStorage, full career archive, special formation or objective progression integration is claimed.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lifecycle_retention_test_support import install_lifecycle_retention
from pathlib import Path
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

h = create_harness()
crud = {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy"}
selections = {
    "MasterDataValueLogic": {"CopyValue", "Count", "IsInteger"},
    "UniqueSkillEvolutionCatalogLogic": None,
    "SkillSelectionPolicyLogic": {"MigratePendingLevelUpSkills"},
    "SkillInheritancePolicyLogic": {"BuildCandidates", "SelectCandidate"},
    "SkillDefinitionCatalogLogic": {"GetUniqueSkill", "CanonicalUniqueSkillId"},
    "FacilityJobApplicationLogic": {"StartLifecycleJob", "StartRetirement", "StartRetirementMode", "StartRetirementWithReward", "ClaimLifecycleJob", "ClaimLifecycleJobMode", "CancelLifecycleJob", "AssignInstructor", "UnassignInstructor",
        "FinalizeUnitOfWork", "SnapshotResult", "Result"},
    "PendingJobComponent": crud | {"EnsureLifecycle", "StartLifecycleJob",
        "AssignLifecycleInstructor", "UnassignLifecycleInstructor", "StartRetirementJob", "HasActiveJobForCharacter", "ClaimLifecycleJob", "CancelLifecycleJob"},
    "PendingJobSupportLogic": {"SupportStartLifecycleJob", "SupportBuildCharacterMap",
        "SupportCommitCharacterMap", "SupportAssignLifecycleInstructor", "SupportUnassignLifecycleInstructor", "SupportStartRetirementJob", "SupportClaimLifecycleJob", "SupportApplyRetirementCleanup", "SupportCancelLifecycleJob"},
    "CharacterDataComponent": crud | {"FindCharacter"},
    "PlayerInventoryComponent": crud | {"DetachCharacterForMarket", "SellOptimizedForCharacter"},
    "PlayerInventorySupportLogic": {"OptimizedItemsFor", "HasPendingEngravingChoice", "PriceOptimizedSale"},
    "SquadDataComponent": crud | {"RemoveCharacterFromAllSquads"},
    "CharacterMetaDomainLogic": {"PrepareRetirementSnapshot", "FindCharacter"},
    "CharacterMetaDomainSupportLogic": {"ClearRetiredLoyalty"},
    "GameplayFactOutboxLogic": {"StageLifecycle"},
    "FacilityLogic": {"CreateState", "NormalizeState", "StartJob", "GetJobRuleForState",
        "AssignInstructor", "UnassignInstructor", "IsRetirementRewardKind", "ClaimJob", "CancelJob", "BuildRetirementCandidate"},
    "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
    "FacilityStatePolicyLogic": None,
    "FacilityJobDomainLogic": {"GetMinimumActiveRoster", "GetJobRule", "GetJobRuleForState", "CountActiveScoutJobs",
        "StartJob", "StartJob_ValidateCharacter", "StartJob_ResolveScoutSlot", "StartJob_ValidateKindRequirements", "RefreshJob", "CancelJob", "ClaimJob", "ClaimJob_HandleRetire", "CountActiveMembers"},
    "FacilityTrainingDomainLogic": {"AssignInstructor", "UnassignInstructor", "IsRetirementRewardKind", "BuildRetirementCandidate"},
    "FacilityTrainingPolicyLogic": {"NormalizeCharacter", "AssignInstructor", "UnassignInstructor", "IsRetirementRewardKind", "BuildRetirementReward", "BuildRetirementCandidate"},
    "FacilityScoutPolicyLogic": {"GetScoutConfig"},
    "CharacterDomainLogic": {"NormalizeCharacter", "BackfillCharacter", "BackfillCharacterCoreFields",
        "BackfillCharacterSkills", "MigrateRetiredSlotSkills", "BackfillSlotSkillMastery", "ReconcileSkillSlotUnlocks",
        "BackfillCharacterLifecycleFields", "BackfillCharacterPendingLevelUps", "GetUnlockedSkillSlotCount",
        "ConvertLegacyLevel"},
    "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
        "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog", "GetMaxLevel"},
    "SkillGrowthRuleCatalogLogic": {"EnsureLoaded", "GetMasteryMaxLevel", "GetMaximumSlotCount", "GetUnlockedSlotCount",
        "GetMaximumPowerScoreLevel", "ParseSkillPowerScoreData"},
    "DeterministicRandomLogic": {"LegacyFacilityJobSeedV1"},
    "CharacterLifecycleCatalogLogic": {"EnsureLoaded", "GetLifecycleRule", "IsRetirementRewardKind", "NormalizeRetirementRewardKind", "GetRetirementGrowthRule", "GetRetirementRewardRule", "CopyValue", "ParseInteger", "LoadRetirementGrowthRule", "LoadRetirementRewardRules", "ParseEnabledRetirementRewardRow", "GetPromotionRule", "GetLevelCap"},
    "ResourceLedgerCatalogLogic": None,
    "ResourceLedgerDomainLogic": {"WithGold", "MergeInto", "Classify", "ResolveStore"},
    "ResourceLedgerSupportLogic": {"Spend", "Grant", "CanAfford", "BuildOperationId", "FailWithMutated"},
}
for name, methods in selections.items():
    h.load_class(name, methods)
install_lifecycle_retention(h)
lua, g = h.lua, h.lua.globals()
csv_inputs = []

def rows(name):
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs" / name
    csv_inputs.append(path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def dataset(name):
    entries = rows(name)
    return lua.table_from({"GetRowCount": lambda _: len(entries),
        "GetCell": lambda _, index, column: entries[index-1].get(column, "")})

repo = g._CharacterProgressionRepositoryLogic
assert repo.LoadLifecycleFacilityCatalog(repo, dataset("LifecycleFacilityData.csv"), dataset("LifecycleJobData.csv"))
repo.IsReady, repo.GrowthPolicies, repo.GrowthPolicyOrder = True, lua.table(), lua.table()
ledger = g._ResourceLedgerCatalogLogic
items = {r["itemId"]: {"store": r["store"]} for r in rows("ResourceLedgerData.csv") if r["enabled"] == "true"}
ledger.EntriesById = lua.table_from(items, recursive=True)
ledger.OrderedIds, ledger.IdsByStore, ledger.IsReady = lua.table_from(list(items)), lua.table(), True
policies = {r["policyKey"]: int(r["numberValue"]) for r in rows("PersistenceRuntimePolicyData.csv") if r["valueType"] == "INTEGER"}
g._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
skill = g._SkillGrowthRuleCatalogLogic
skill.SystemRules = lua.table_from({r["ruleId"]: float(r["numberValue"]) for r in rows("SkillSystemRuleData.csv")
    if r["enabled"] == "true" and r["numberValue"]})
skill.SlotUnlocks = lua.table_from([{"minPromotion": int(r["minPromotion"]), "slotCount": int(r["slotCount"])}
    for r in rows("SkillSlotUnlockData.csv") if r["enabled"] == "true"], recursive=True)
# The real retirement start normalizes unique levels before creating the claimable job.
power = skill.ParseSkillPowerScoreData(skill, dataset("SkillPowerScoreData.csv"), skill.SystemRules)
assert power and power.powerScores is not None
skill.PowerScores = power.powerScores
skill.IsReady = True
starter = {"characterId": "char-guardian", "templateId": "starter_guardian",
           "uniqueSkillId": "unique_v2_vitality"}
g.starter = lua.table_from(starter)
unique_data = dataset("UniqueSkillEvolutionData.csv")
catalog_data = {"UniqueSkillEvolutionData": unique_data,
    "PromotionProgressionData": dataset("PromotionProgressionData.csv")}
g._DataService = lua.table_from({"GetTable": lambda _, name: catalog_data.get(name)})
manifest_minimums = {r["dataSetName"]: int(r["minRows"]) for r in rows("DataSetManifestData.csv")}
g._DataSetManifestCatalogLogic = lua.table_from({"GetDeclaredMinimum": lambda _, name: manifest_minimums.get(name, 0)})
g._MonsterSkillCatalogLogic = lua.table_from({
    "Get": lambda _, skill_id: None, "GetOwned": lambda _, skill_id: None})
assert g._UniqueSkillEvolutionCatalogLogic.EnsureLoaded(g._UniqueSkillEvolutionCatalogLogic)


repo.MaxLevel = max(int(row["level"]) for row in rows("LevelGrowthData.csv"))
life = g._CharacterLifecycleCatalogLogic
growth = life.LoadRetirementGrowthRule(life, dataset("RetirementGrowthRuleData.csv"))
rewards = life.LoadRetirementRewardRules(life, dataset("RetirementRewardRuleData.csv"))
assert growth.ok and rewards.ok
life.RetirementGrowthRule = growth.retirementGrowthRule
life.RetirementRewardRules = rewards.retirementRewardRules
life.DefaultRetirementRewardKind = "INSTRUCTOR"
for field in ("InjuryOutcomes", "LifecycleRule"):
    life[field] = lua.table()
life.LifecycleRule = lua.table_from({
    "promotionPotentialCap": int(rows("CharacterLifecycleRuleData.csv")[0]["promotionPotentialCap"])})
# Retirement requires the current promotion tier's level cap on the continuous 1~50 scale.
life.Promotions = lua.table_from({int(r["promotion"]): {"promotion": int(r["promotion"]), "levelCap": int(r["levelCap"])}
    for r in rows("PromotionProgressionData.csv") if r["enabled"] == "true"}, recursive=True)
life.IsReady = True

lua.execute("""
app, pending, resources, inventory, characters, squads = _FacilityJobApplicationLogic, _PendingJobComponent,
    _PlayerResourceComponent, _PlayerInventoryComponent, _CharacterDataComponent, _SquadDataComponent
outbox = {PayloadJson = "{}"}
function outbox:RestorePayload(raw) self.PayloadJson = raw end
quests = {PayloadJson = '{"schemaVersion":1,"applied":0}'}
achievements = {PayloadJson = '{"schemaVersion":1,"applied":0}'}
function quests:RestorePayload(raw) self.PayloadJson = raw end
function achievements:RestorePayload(raw) self.PayloadJson = raw end
coordinator = {_T = {}, WriteInProgress = false, MarkDomainDirty = function() end}
manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
    BuildClientSnapshotJson = function() return "{}" end}
components = {["script.PendingJobComponent"] = pending, ["script.PlayerResourceComponent"] = resources,
    ["script.PlayerInventoryComponent"] = inventory, ["script.CharacterDataComponent"] = characters,
    ["script.SquadDataComponent"] = squads, ["script.PlayerGameplayFactOutboxComponent"] = outbox,
    ["script.PlayerQuestProgressComponent"] = quests, ["script.PlayerAchievementProgressComponent"] = achievements,
    ["script.PlayerDBManagerComponent"] = manager, ["script.PlayerSaveCoordinatorComponent"] = coordinator}
owner = {PlayerComponent = {ProfileCode = "fixture-owner"}, GetComponent = function(self, name) return components[name] end}
realRetirementCandidate = _FacilityLogic.BuildRetirementCandidate
function _FacilityLogic:BuildRetirementCandidate(character, skillId)
    if skillId == nil or skillId == "" then return {ok = false, code = "LEGACY_SKILL_REQUIRED"} end
    if skillId == "ULTIMATE" then return {ok = false, code = "LEGACY_TOP_GRADE_FORBIDDEN"} end
    return {ok = true, skillId = skillId, legacyLevel = 2, source = "UNIQUE", originInstructorId = ""}
end
function _FacilityTrainingPolicyLogic:FindInstructorTendencies(character) return {"str"} end
function _FacilityTrainingPolicyLogic:GetInstructorGrade(ability) return "NORMAL" end
for _, component in pairs(components) do component.Entity = owner end
_PersistenceDomainRegistryLogic.SquadsKey = "Squads"
_PersistenceDomainRegistryLogic.GameplayFactOutboxKey = "GameplayFactOutbox"
_PersistenceDomainRegistryLogic.QuestProgressKey = "QuestProgress"
_PersistenceDomainRegistryLogic.AchievementProgressKey = "AchievementProgress"
-- Metadata ports do not change job state, wallet or claim duplicate decisions.
function _CharacterMetaDomainLogic:NormalizeMeta(data)
    local changed = data.characterMeta == nil
    data.characterMeta = data.characterMeta or {retirementSnapshots = {}, retiredCareers = {}}
    return {meta = data.characterMeta, changed = changed}
end
function _CharacterMetaDomainLogic:ReconcileRetiredCareers(data, pendingData, archiveStore)
    return false -- Full archive normalization is outside this money/claim boundary.
end
-- The retired-career page archive is read before the claim's UoW; a read failure refuses the claim.
archiveOpens, archiveReadFails = 0, false
_RetiredCareerArchiveStorageLogic = {
    OpenStage = function(self, owner)
        archiveOpens = archiveOpens + 1
        if archiveReadFails then return {ok = false, code = "RETIRED_ARCHIVE_READ_1000004"} end
        return {ok = true, code = "OK", stage = {store = {entries = {}, order = {"__ORDER_SENTINEL__"}}}}
    end,
    PrepareCommit = function() error("unexpected archive page commit") end,
    ApplyCommitted = function() error("unexpected archive cache publish") end}
_SpecialFormationRulesLogic = {RemoveCharacter = function(self, data, characterId)
    assert(data.specialFormations == nil, "fixture intentionally has no special formations")
    return {ok = true, changed = false, clearedCount = 0}
end}
function _GameplayFactOutboxLogic:Stage(owner, factId, factType, amount, payload)
    if stageFails then return false end
    local data = _HttpService:JSONDecode(outbox.PayloadJson)
    data[factId] = {factType = factType, amount = amount}
    outbox:RestorePayload(_HttpService:JSONEncode(data))
    return true
end
function _GameplayFactOutboxLogic:Drain(owner) drainCalls = drainCalls + 1 end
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
function assertUnchanged(before)
    for key, value in pairs(payloads()) do assert(value == before[key], key .. " changed") end
end
function manager:SaveDomainsAtomicAndWait(keys, reason)
    attempts = attempts + 1
    local selected = {}
    for _, key in ipairs(keys) do selected[key] = true end
    for key, value in pairs(payloads()) do
        if value ~= saved[key] then assert(selected[key], key .. " omitted from commit") end
    end
    if saveFails then return false end
    for _, key in ipairs(keys) do saved[key] = payloads()[key] end
    return true
end
function fixture(skipStart)
    DateTime.UtcNow.Elapsed = 100000
    pending:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1,
        jobs = {schemaVersion = 1}, lifecycle = _FacilityStatePolicyLogic:CreateState()}))
    resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, gold = 0,
        wallet = {schemaVersion = 1, scout_ticket = 3, expedition_token = 0, low_ore = 0, high_ore = 0, rare_resource = 0},
        appliedOps = {schemaVersion = 1}}))
    inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1,
        items = {weapon = {boundCharacterId = starter.characterId}},
        equippedByCharacter = {[starter.characterId] = {weapon = "weapon"}}}))
    squads:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1,
        squads = {{squadId = "squad-01", memberIds = {starter.characterId, "other-member"}, version = 1}}}))
    characters:Hydrate(_HttpService:JSONEncode({schemaVersion = 2, dataVersion = 1, characters = {
        {characterId = starter.characterId, templateId = starter.templateId, uniqueSkillId = starter.uniqueSkillId,
            level = _CharacterLifecycleCatalogLogic:GetLevelCap(0), levelVersion = 2, pendingLevelUps = {count = 0},
            potential = 0, promotion = 0, ability = 0, runLockId = "", instructorId = "", retired = false},
        {characterId="reserve-1",retired=false}, {characterId="reserve-2",retired=false}, {characterId="reserve-3",retired=false}
    }}))
    outbox:RestorePayload("{}")
    quests:RestorePayload('{"schemaVersion":1,"applied":0}')
    achievements:RestorePayload('{"schemaVersion":1,"applied":0}')
    saved, attempts, saveFails, stageFails, drainCalls, prepareDrainCalls = payloads(), 0, false, false, 0, 0
    if not skipStart then
        assert(app:StartRetirementMode(owner, starter.characterId, "legacy-skill", "INSTRUCTOR", "start-retire").ok)
        local started = pending:GetData().lifecycle.jobs.JOB_1
        assert(started.state == "READY" and started.retirementRewardKind == "INSTRUCTOR")
        assert(started.legacySkillId == "legacy-skill" and started.legacySkillLevel == 2)
    end
end
function claim(action) return app:ClaimLifecycleJob(owner, "JOB_1", action or "claim-original") end
mailed = {}
mailbox = {PayloadJson = "{}"}
function mailbox:RestorePayload(raw) self.PayloadJson = raw end
function mailbox:DeliverEquipmentSaleProceeds(deliveryId, gold, name)
    table.insert(mailed, {deliveryId = deliveryId, gold = gold, name = name})
    return {ok = true, mailed = true}
end
components["script.PlayerGeneralMailComponent"] = mailbox
mailbox.Entity = owner
_PersistenceDomainRegistryLogic.GeneralMailKey = "GeneralMail"
function _CharacterDomainLogic:ResolveDisplayName(row) return row.displayName or row.characterId end
_EquipmentCatalogLogic = {Get = function() return {localeKey = "item.x"} end}
_EquipmentCatalogLogic.GetOwned=_EquipmentCatalogLogic.Get
_InventoryOperationCatalogLogic = {GetDismantleReward = function(_, level) return {rewards = {gold = 100 * level}} end}
function assertClaimedOnce()
    local lifecycle = pending:GetData().lifecycle
    local job = lifecycle.jobs.JOB_1
    assert(job.state == "CLAIMED")
    assert(job.result.walletReward == nil)
    assert(job.result.facilityPoints >= 10)
    assert(lifecycle.retirementContributions.totalPoints == job.result.facilityPoints)
    assert(lifecycle.retirementRewardTotals.instructorClaims == 1)
    local records = 0
    for key, _ in pairs(lifecycle.retirementRecords) do
        if key ~= "schemaVersion" then records = records + 1 end
    end
    assert(records == 0)
    local instructor = lifecycle.instructors["INST_" .. starter.characterId]
    assert(instructor.sourceCharacterId == starter.characterId)
    assert(instructor.inheritedSkillId == "legacy-skill" and instructor.inheritedSkillLevel == 2)
    assert(resources:GetData().wallet.expedition_token == 0)
    assert(resources:GetData().wallet.low_ore == 0)
    assert(resources:GetData().wallet.high_ore == 0)
    assert(resources:GetData().wallet.rare_resource == 0)
    assert(characters:FindCharacter(starter.characterId) == nil)
    assert(squads:GetData().squads[1].memberIds[1] == "other-member")
    assert(inventory:GetData().equippedByCharacter[starter.characterId] == nil)
    assert(inventory:GetData().items.weapon.boundCharacterId == "")
    local facts = _HttpService:JSONDecode(outbox.PayloadJson)
    assert(facts["lifecycle:JOB_1"].factType == "CHARACTER_RETIRE" and facts["lifecycle:JOB_1"].amount == 1)
end
function consumeResourceReceiptWindow()
    for index = 1, 32 do
        assert(app:StartLifecycleJob(owner, "SCOUT", "", "scout-start-" .. index).ok)
        local id = "JOB_" .. tostring(pending:GetData().lifecycle.nextSequence)
        assert(app:CancelLifecycleJob(owner, id, "scout-cancel-" .. index).ok)
    end
    assert(pending:GetData().lifecycle.jobs.JOB_1.state == "CLAIMED")
    assert(pending:GetData().lifecycle.retirementContributions.totalPoints
        == pending:GetData().lifecycle.jobs.JOB_1.result.facilityPoints)
    assert(resources:GetData().wallet.scout_ticket == 3)
end
""")

import unittest

class RetirementClaimRetryRegression(unittest.TestCase):
    def test_retirement_sells_exclusive_gear_once_and_mails_the_total(self):
        # 2026-10-10: worn gear goes back to the warehouse; every item optimized for the member (worn or
        # stored) is sold at the regular price and the total arrives as one mail keyed by the job.
        lua.execute("""
            fixture()
            mailed = {}
            local draft = inventory:CreateWorkingCopy()
            draft.items.weapon.optimizedCharacterId = starter.characterId
            draft.items.weapon.equipmentLevel = 3
            draft.items.stored = {kind = "EQUIPMENT", slot = "ARMOR", optimizedCharacterId = starter.characterId,
                equipmentLevel = 2, boundCharacterId = ""}
            draft.items.other = {kind = "EQUIPMENT", slot = "ARMOR", optimizedCharacterId = "reserve-1", equipmentLevel = 9}
            inventory:Hydrate(_HttpService:JSONEncode(draft))
            saved.Inventory = inventory.PayloadJson
            local first = claim()
            assert(first.ok, tostring(first.code))
            local items = inventory:GetData().items
            assert(items.weapon == nil and items.stored == nil and items.other ~= nil, 'only gear optimized for this member is sold')
            assert(#mailed == 1 and mailed[1].gold == 500 and mailed[1].deliveryId == "retirement-sale:JOB_1", tostring(mailed[1] and mailed[1].gold))
            assert(resources:GetData().gold == 0, 'the sale is mailed, not credited')
            assert(saved.Inventory == inventory.PayloadJson, 'the sale is saved with the retirement')
            local again = claim("claim-retry")
            assert(again.ok and #mailed == 1, 'a repeated claim sells and mails nothing more')
        """)

    def test_duplicate_claim_never_sells_gear_kept_by_an_older_retirement(self):
        # 2026-10-10: a job claimed before the sale existed left the member's optimized gear in the warehouse.
        # Re-claiming it (stale client, retry) must not sell that gear now; only the first claim sells.
        lua.execute("""
            fixture()
            mailed = {}
            assert(claim().ok)
            local draft = inventory:CreateWorkingCopy()
            draft.items.kept = {kind = "EQUIPMENT", slot = "ARMOR", optimizedCharacterId = starter.characterId,
                equipmentLevel = 2, boundCharacterId = ""}
            inventory:RestorePayload(_HttpService:JSONEncode(draft))
            mailed = {}
            local again = claim("claim-after-update")
            assert(again.ok, tostring(again.code))
            assert(inventory:GetData().items.kept ~= nil and #mailed == 0, 'duplicate claim sold pre-update gear')
        """)

    def test_locked_and_paid_gear_stay_in_the_warehouse(self):
        # Ordinary sale refuses locked items and the paid package weapon; the departure sale skips them too.
        lua.execute("""
            fixture()
            mailed = {}
            local draft = inventory:CreateWorkingCopy()
            draft.items.weapon.optimizedCharacterId = starter.characterId
            draft.items.weapon.equipmentLevel = 3
            draft.items.locked = {kind = "EQUIPMENT", slot = "ARMOR", optimizedCharacterId = starter.characterId,
                equipmentLevel = 2, boundCharacterId = "", locked = true}
            draft.items["starter-package-weapon"] = {kind = "EQUIPMENT", slot = "WEAPON",
                optimizedCharacterId = starter.characterId, equipmentLevel = 2, boundCharacterId = ""}
            inventory:Hydrate(_HttpService:JSONEncode(draft))
            saved.Inventory = inventory.PayloadJson
            assert(claim().ok)
            local items = inventory:GetData().items
            assert(items.weapon == nil, 'ordinary exclusive gear is sold')
            assert(items.locked ~= nil and items["starter-package-weapon"] ~= nil, 'locked or paid gear was sold')
            assert(#mailed == 1, 'one sale mail for the sold gear')
        """)

    def test_unreadable_career_archive_refuses_the_claim_before_any_mutation(self):
        # 2026-10-15: retired careers live in separate archive pages. A claim that cannot read them must
        # not retire the member (and must not later write pages it never saw); a retry after recovery works.
        lua.execute("""
            fixture()
            local before, count = payloads(), attempts
            archiveReadFails = true
            local refused = claim()
            assert(not refused.ok and refused.code == "RETIRED_ARCHIVE_UNAVAILABLE", tostring(refused.code))
            assertUnchanged(before)
            assert(attempts == count, 'no save attempt')
            assert(pending:GetData().lifecycle.jobs.JOB_1.state == "READY")
            assert(characters:FindCharacter(starter.characterId) ~= nil)
            archiveReadFails = false
            local retried = claim()
            assert(retried.ok, tostring(retried.code))
            assertClaimedOnce()
        """)

    def test_legacy_unassigned_instructor_survives_assignment_save_reload_and_retry(self):
        lua.execute("""
            fixture(true)
            local draft = pending:CreateWorkingCopy()
            draft.lifecycle.instructors.OLD = {instructorId='OLD',sourceCharacterId='old-member',grade='NORMAL',
                tendency='str',inheritedSkillId='legacy-skill',inheritedSkillLevel=2,legacyNote='preserve'}
            pending:ReplaceData(draft); saved = payloads()
            assert(app:AssignInstructor(owner,'OLD',starter.characterId,'legacy-assign').ok)
            local state = pending:GetData().lifecycle
            assert(state.assignments[starter.characterId]=='OLD')
            assert(state.instructors.OLD.assignedCharacterId==starter.characterId)
            assert(characters:FindCharacter(starter.characterId).instructorId=='OLD')
            local persisted = payloads()
            pending:Hydrate(persisted.PendingJobs);characters:Hydrate(persisted.Characters)
            local before, count = payloads(), attempts
            assert(app:AssignInstructor(owner,'OLD',starter.characterId,'legacy-assign').ok)
            assertUnchanged(before);assert(attempts==count)
            assert(app:UnassignInstructor(owner,starter.characterId,'legacy-unassign').ok)
            state = pending:GetData().lifecycle
            assert(state.instructors.OLD.assignedCharacterId=='')
            assert(state.instructors.OLD.legacyNote=='preserve' and state.instructors.OLD.inheritedSkillLevel==2)
            assert(state.assignments[starter.characterId]==nil)
            assert(characters:FindCharacter(starter.characterId).instructorId=='')
        """)

    def test_legacy_instructor_assignment_failure_restores_optional_fields_before_retry(self):
        lua.execute("""
            fixture(true)
            local draft = pending:CreateWorkingCopy()
            draft.lifecycle.instructors.OLD = {instructorId='OLD',sourceCharacterId='old-member',grade='NORMAL',
                tendency='str',inheritedSkillId='legacy-skill',inheritedSkillLevel=2}
            pending:ReplaceData(draft);saved=payloads()
            local before=payloads();saveFails=true
            local failed=app:AssignInstructor(owner,'OLD',starter.characterId,'legacy-retry')
            assert(not failed.ok and failed.code=='SAVE_FAILED',tostring(failed.code))
            assertUnchanged(before)
            assert(pending:GetData().lifecycle.instructors.OLD.assignedCharacterId==nil)
            saveFails=false
            assert(app:AssignInstructor(owner,'OLD',starter.characterId,'legacy-retry').ok)
        """)

    def test_facility_catalog_group_publishes_only_after_both_inputs_validate(self):
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LifecycleFacilityData.csv').open(
                encoding='utf-8-sig', newline='') as source:
            authored_facilities = list(csv.DictReader(source))
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LifecycleJobData.csv').open(
                encoding='utf-8-sig', newline='') as source:
            authored_jobs = list(csv.DictReader(source))

        def data(entries):
            return lua.table_from({'GetRowCount': lambda _: len(entries),
                'GetCell': lambda _, i, column: entries[i-1].get(column, '')})

        def snapshot():
            return json.loads(lua.eval('''function() return _HttpService:JSONEncode({
                facilities=_CharacterProgressionRepositoryLogic.LifecycleFacilities,
                jobs=_CharacterProgressionRepositoryLogic.LifecycleJobs,
                ready=_CharacterProgressionRepositoryLogic.IsReady}) end''')())

        for failure in ('early-facility', 'late-facility', 'early-job', 'late-job'):
            with self.subTest(failure=failure):
                self.assertTrue(repo.LoadLifecycleFacilityCatalog(repo, data(authored_facilities), data(authored_jobs)))
                before = snapshot()
                facilities = [dict(row) for row in authored_facilities]
                jobs = [dict(row) for row in authored_jobs]
                facilities[0]['upgradeGold'] = str(int(facilities[0]['upgradeGold']) + 777)
                if failure.endswith('facility'):
                    facilities[0 if failure.startswith('early') else -1]['scoutSlots'] = ''
                else:
                    jobs[0 if failure.startswith('early') else -1]['ruleId'] = ''
                try:
                    self.assertFalse(repo.LoadLifecycleFacilityCatalog(repo, data(facilities), data(jobs)))
                    self.assertEqual(before, snapshot(), 'failed catalog load replaced previous publication')
                finally:
                    self.assertTrue(repo.LoadLifecycleFacilityCatalog(repo, data(authored_facilities), data(authored_jobs)))
        changed = [dict(row) for row in authored_facilities]
        changed[0]['upgradeGold'] = str(int(changed[0]['upgradeGold']) + 777)
        try:
            self.assertTrue(repo.LoadLifecycleFacilityCatalog(repo, data(changed), data(authored_jobs)))
            self.assertEqual(int(changed[0]['upgradeGold']), repo.LifecycleFacilities[1].upgradeGold)
        finally:
            self.assertTrue(repo.LoadLifecycleFacilityCatalog(repo, data(authored_facilities), data(authored_jobs)))

    def test_lifecycle_numeric_boundary_rejects_nonfinite_cells_before_catalog_publication(self):
        h.load_class('CharacterLifecycleCatalogLogic', {'LoadLifecycleRuleCatalog', 'LoadPromotionCatalog'})
        for source_name, method, field in (
            ('RetirementGrowthRuleData.csv', 'LoadRetirementGrowthRule', 'growthScoreMinimum'),
            ('RetirementGrowthRuleData.csv', 'LoadRetirementGrowthRule', 'levelScoreMultiplier'),
            ('CharacterLifecycleRuleData.csv', 'LoadLifecycleRuleCatalog', 'historyMaxEntries'),
            ('PromotionProgressionData.csv', 'LoadPromotionCatalog', 'levelCap'),
        ):
            with self.subTest(catalog=source_name, field=field):
                with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / source_name).open(
                        encoding='utf-8-sig', newline='') as source:
                    entries = list(csv.DictReader(source))
                live_before = life.RetirementGrowthRule.growthScoreMinimum
                parser = life[method]
                original = lua.table_from({'GetRowCount': lambda _: len(entries),
                    'GetCell': lambda _, i, column: entries[i-1].get(column, '')})
                self.assertTrue(parser(life, original).ok)
                entries[0][field] = '1e309'
                malformed = lua.table_from({'GetRowCount': lambda _: len(entries),
                    'GetCell': lambda _, i, column: entries[i-1].get(column, '')})
                self.assertFalse(parser(life, malformed).ok, 'nonfinite catalog cell accepted')
                self.assertEqual(live_before, life.RetirementGrowthRule.growthScoreMinimum)

    def test_unknown_retained_job_kind_is_not_claimed_without_a_reward_handler(self):
        lua.execute('''
            fixture()
            local data=pending:CreateWorkingCopy()
            data.lifecycle.jobs.JOB_1.kind='FUTURE_ARCHIVE'
            data.lifecycle.jobs.JOB_1.unknownHeldReward={owned=41}
            pending:ReplaceData(data)
            saved=payloads()
            local before,count=payloads(),attempts
            local result=claim('future-claim')
            assert(not result.ok and result.code=='JOB_KIND_INVALID', 'unhandled job was silently claimed')
            assertUnchanged(before)
            assert(attempts==count)
            assert(pending:GetData().lifecycle.jobs.JOB_1.state=='READY')
            assert(pending:GetData().lifecycle.jobs.JOB_1.unknownHeldReward.owned==41)
            assert(characters:FindCharacter(starter.characterId)~=nil)
        ''')

    def test_real_owned_unique_candidate_start(self):
        # Keep the historical claim-retry ports intact; this case calls the real candidate policy.
        lua.execute("""
            savedStarter, savedCandidate = starter, _FacilityLogic.BuildRetirementCandidate
            savedAllowed, savedSlots = _SkillInheritanceCatalogLogic.AllowedLevels,
                _SkillInheritanceCatalogLogic.SlotRules
            savedDefinitionReady, savedUniqueSkills, savedUniqueAliases =
                _SkillDefinitionCatalogLogic.IsReady, _SkillDefinitionCatalogLogic.UniqueSkills,
                _SkillDefinitionCatalogLogic.UniqueAliasToSkillId
            _SkillDefinitionCatalogLogic.IsReady = true
            _SkillDefinitionCatalogLogic.UniqueSkills = {}
            _SkillDefinitionCatalogLogic.UniqueAliasToSkillId = {}
            _FacilityLogic.BuildRetirementCandidate = realRetirementCandidate
            starter = {characterId = "retirement-focus", templateId = "starter_guardian",
                uniqueSkillId = "unique_v2_vitality_s1"}
        """)
        try:
            lua.execute("""
                assert(_UniqueSkillEvolutionCatalogLogic:Get(starter.uniqueSkillId, 1) ~= nil)
                assert(_UniqueSkillEvolutionCatalogLogic:Get("unique_v2_vitality_s2", 1) ~= nil)
                fixture(true)
                local roster = characters:CreateWorkingCopy()
                roster.characters[1].uniqueSkillsByStage = {stage1 = starter.uniqueSkillId}
                roster.characters[1].uniqueSkillLevel = 1
                roster.characters[1].equippedUniqueSkillId = starter.uniqueSkillId
                roster.characters[1].potential = 70
                roster.characters[1].stats = {str = 1, agi = 1, int = 1, vit = 1, sense = 1, luck = 1}
                roster.characters[1].ability = 6
                roster.dataVersion = roster.dataVersion + 1
                characters:ReplaceData(roster)
                saved = payloads()
                local owned = characters:FindCharacter(starter.characterId)
                assert(owned.uniqueSkillsByStage.stage1 == starter.uniqueSkillId)
                local candidates = _SkillInheritancePolicyLogic:BuildCandidates(owned)
                assert(#candidates == 1 and candidates[1].skillId == starter.uniqueSkillId)
                local candidate = _FacilityLogic:BuildRetirementCandidate(owned, starter.uniqueSkillId)
                assert(candidate.ok and candidate.skillId == starter.uniqueSkillId
                    and candidate.source == "UNIQUE" and candidate.legacyLevel == 1)
                local before = payloads()
                local absent = app:StartRetirementMode(owner, starter.characterId,
                    "unique_v2_vitality_s2", "INSTRUCTOR", "focus-missing")
                assert(not absent.ok and absent.code == "LEGACY_SKILL_NOT_OWNED")
                assertUnchanged(before)
                _SkillInheritanceCatalogLogic.AllowedLevels = nil
                _SkillInheritanceCatalogLogic.SlotRules = nil
                local unavailable = app:StartRetirementMode(owner, starter.characterId,
                    starter.uniqueSkillId, "INSTRUCTOR", "focus-unavailable")
                assert(not unavailable.ok and unavailable.code == "CATALOG_NOT_READY")
                assertUnchanged(before)
                _SkillInheritanceCatalogLogic.AllowedLevels = savedAllowed
                _SkillInheritanceCatalogLogic.SlotRules = savedSlots
                local occupied = pending:CreateWorkingCopy()
                occupied.jobs["AUTO:focus"] = {jobId = "auto-focus", jobType = "AUTO_EXPLORATION",
                    state = "CLAIMABLE", snapshot = {squadId = "focus",
                    memberIds = {starter.characterId}}, result = {status = "PENDING"}}
                pending:ReplaceData(occupied)
                before = payloads()
                local busy = app:StartRetirementMode(owner, starter.characterId,
                    starter.uniqueSkillId, "INSTRUCTOR", "focus-busy")
                assert(not busy.ok and busy.code == "CHARACTER_BUSY")
                assertUnchanged(before)
                assert(attempts == 0)
                occupied = pending:CreateWorkingCopy()
                occupied.jobs["AUTO:focus"] = nil
                pending:ReplaceData(occupied)
                saved = payloads()
                local accepted = app:StartRetirementMode(owner, starter.characterId,
                    starter.uniqueSkillId, "INSTRUCTOR", "focus-valid")
                assert(accepted.ok and attempts == 1)
                local job = pending:GetData().lifecycle.jobs.JOB_1
                assert(job.state == "READY" and job.legacySkillId == starter.uniqueSkillId
                    and job.legacySkillLevel == 1 and job.legacySource == "UNIQUE")
                assert(characters:FindCharacter(starter.characterId).retired == false)
                assert(app:StartRetirementMode(owner, starter.characterId,
                    starter.uniqueSkillId, "INSTRUCTOR", "focus-valid").ok)
                assert(attempts == 1)
            """)
        finally:
            lua.execute("""
                starter, _FacilityLogic.BuildRetirementCandidate = savedStarter, savedCandidate
                _SkillInheritanceCatalogLogic.AllowedLevels = savedAllowed
                _SkillInheritanceCatalogLogic.SlotRules = savedSlots
                _SkillDefinitionCatalogLogic.IsReady = savedDefinitionReady
                _SkillDefinitionCatalogLogic.UniqueSkills = savedUniqueSkills
                _SkillDefinitionCatalogLogic.UniqueAliasToSkillId = savedUniqueAliases
            """)

    def tearDown(self):
        errors = list(g.security_error_logs.values())
        self.assertTrue(all(e == "DE-PERSIST MUTATION_ACK_FAILED domain=PendingJobs" for e in errors), errors)
        g.security_error_logs = lua.table()

    def test_retained_job_after_real_receipt_eviction_does_not_repay(self):
        for action in ("claim-original", "claim-fresh"):
            with self.subTest(action=action):
                lua.execute(f"""
                    fixture()
                    assert(claim().ok)
                    assertClaimedOnce()
                    consumeResourceReceiptWindow()
                    local before, count = payloads(), attempts
                    assert(claim("{action}").ok)
                    assertClaimedOnce()
                    assertUnchanged(before)
                    assert(attempts == count)
                """)

    def test_immediate_duplicate_keeps_reward_roster_and_links(self):
        lua.execute("""
            fixture()
            assert(claim().ok)
            assertClaimedOnce()
            local before, count = payloads(), attempts
            assert(claim().ok and claim("another-action").ok)
            assertUnchanged(before)
            assert(attempts == count)
        """)

    def test_duplicate_claim_does_not_reencode_pending_state_even_with_equivalent_json_bytes(self):
        lua.execute("""
            fixture()
            assert(claim().ok)
            duplicateBefore, duplicateAttempts = payloads(), attempts
            originalJsonEncoder = _HttpService.JSONEncode
            -- A valid codec can emit equivalent JSON with different whitespace/key order.
            _HttpService.JSONEncode = function(self, value) return originalJsonEncoder(self, value) .. ' ' end
        """)
        try:
            lua.execute("""
                assert(claim('claim-fresh').ok)
                assertClaimedOnce()
                assertUnchanged(duplicateBefore)
                assert(attempts == duplicateAttempts, 'duplicate claim requested another save')
            """)
        finally:
            lua.execute("_HttpService.JSONEncode = originalJsonEncoder; originalJsonEncoder = nil")

    def test_first_claim_save_failure_restores_six_domains_then_retries_once(self):
        lua.execute("""
            fixture()
            local before = payloads()
            saveFails = true
            local result = claim()
            assert(not result.ok and result.code == "SAVE_FAILED")
            assertUnchanged(before)
            for key, value in pairs(saved) do assert(value == before[key]) end
            assert(pending:GetData().lifecycle.jobs.JOB_1.state == "READY")
            saveFails = false
            assert(claim().ok)
            assertClaimedOnce()
            assert(prepareDrainCalls == 2 and drainCalls == 0)
            local committed = payloads()
            assert(claim().ok)
            assertUnchanged(committed)
        """)

    def test_fact_stage_failure_restores_six_domains_then_retries_once(self):
        lua.execute("""
            fixture()
            local before, count = payloads(), attempts
            stageFails = true
            local result = claim()
            assert(not result.ok and result.code == "FACT_STAGE_FAILED")
            assertUnchanged(before)
            assert(attempts == count)
            stageFails = false
            assert(claim().ok)
            assertClaimedOnce()
        """)

    def test_duplicate_still_cleans_legacy_links_without_reward(self):
        lua.execute("""
            fixture()
            assert(claim().ok)
            consumeResourceReceiptWindow()
            -- Explicit legacy inconsistent links fixture, not a normal producer.
            local squad = squads:CreateWorkingCopy()
            squad.squads[1].memberIds = {starter.characterId, "other-member"}
            squads:RestorePayload(_HttpService:JSONEncode(squad))
            local inv = inventory:CreateWorkingCopy()
            inv.items.weapon.boundCharacterId = starter.characterId
            inv.equippedByCharacter[starter.characterId] = {weapon = "weapon"}
            inventory:RestorePayload(_HttpService:JSONEncode(inv))
            saved = payloads()
            assert(claim().ok)
            assertClaimedOnce()
        """)

    def test_empty_skill_and_old_reward_do_not_start(self):
        lua.execute("""
            fixture()
            local before = payloads()
            local missing = app:StartRetirementMode(owner, starter.characterId, "", "INSTRUCTOR", "start-empty")
            assert(not missing.ok and missing.code == "LEGACY_SKILL_REQUIRED")
            local forbidden = app:StartRetirementMode(owner, starter.characterId, "ULTIMATE", "INSTRUCTOR", "start-grade5")
            assert(not forbidden.ok and forbidden.code == "LEGACY_TOP_GRADE_FORBIDDEN")
            for _, kind in ipairs({"CURRENCY", "FACILITY", "RECORD"}) do
                local rejected = app:StartRetirementWithReward(owner, starter.characterId, "legacy-skill", kind, "start-" .. kind)
                assert(not rejected.ok and rejected.code == "RETIREMENT_RULE_CHANGED", tostring(rejected.code))
            end
            local accepted = app:StartRetirementWithReward(owner, starter.characterId, "legacy-skill", "INSTRUCTOR", "start-retire")
            assert(accepted.ok)
            assert(pending:GetData().lifecycle.nextSequence == 1)
            assertUnchanged(before)
        """)

    def test_missing_reward_rule_claims_nothing(self):
        lua.execute("""
            fixture()
            local before = payloads()
            local savedRules = _CharacterLifecycleCatalogLogic.RetirementRewardRules
            _CharacterLifecycleCatalogLogic.RetirementRewardRules = {}
            local result = claim("claim-missing-rule")
            _CharacterLifecycleCatalogLogic.RetirementRewardRules = savedRules
            assert(not result.ok and result.code == "RETIREMENT_REWARD_RULE_MISSING")
            assertUnchanged(before)
            security_error_logs = {}
            assert(pending:GetData().lifecycle.jobs.JOB_1.state == "READY")
            assert(pending:GetData().lifecycle.instructors["INST_" .. starter.characterId] == nil)
        """)

    def test_legacy_retirement_jobs_migrate_without_destroying_history(self):
        lua.execute("""
            local function migrate(kind, skill, stateName)
                local state = _FacilityStatePolicyLogic:CreateState()
                state.schemaVersion = 4
                state.retirementContributions.totalPoints = 17.9
                state.retirementRewardTotals.facilityClaims = 2
                state.retirementRewardTotals.currencyClaims = 3
                state.retirementRewardTotals.recordClaims = 4
                state.jobs.OLD = {jobId = "OLD", kind = "RETIRE", state = stateName,
                    retirementRewardKind = kind, legacySkillId = skill, seed = 1}
                return _FacilityStatePolicyLogic:NormalizeState(state)
            end
            for _, kind in ipairs({"CURRENCY", "FACILITY", "RECORD"}) do
                local cancelled = migrate(kind, "", "READY")
                assert(cancelled.schemaVersion == 5)
                assert(cancelled.jobs.OLD.state == "CANCELLED")
                assert(cancelled.retirementContributions.totalPoints == 17)
                assert(cancelled.retirementRewardTotals.facilityClaims == 2)
                assert(cancelled.retirementRewardTotals.currencyClaims == 3)
                assert(cancelled.retirementRewardTotals.recordClaims == 4)
            end
            local kept = migrate("INSTRUCTOR", "legacy-skill", "READY")
            assert(kept.jobs.OLD.state == "READY")
            local claimed = migrate("CURRENCY", "", "CLAIMED")
            assert(claimed.jobs.OLD.state == "CLAIMED")
        """)

if __name__ == "__main__":
    unittest.main(verbosity=2)
