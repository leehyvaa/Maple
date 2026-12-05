"""A newly created lifecycle job must pay its own frozen cost.
Natural receipt-eviction cases execute actual instructor mutations. One separate
compatibility case explicitly supplies an old-format saved receipt. Native ports
are the same JSON/entity/catalog/clock/snapshot/atomic-storage map as the probe.
"""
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
    "MasterDataValueLogic": {"CopyValue", "Count"},
    "FacilityJobApplicationLogic": {"StartLifecycleJob", "AssignInstructor", "UnassignInstructor",
        "FinalizeUnitOfWork", "SnapshotResult", "Result"},
    "PendingJobComponent": crud | {"EnsureLifecycle", "StartLifecycleJob",
        "AssignLifecycleInstructor", "UnassignLifecycleInstructor"},
    "PendingJobSupportLogic": {"SupportStartLifecycleJob", "SupportBuildCharacterMap",
        "SupportCommitCharacterMap", "SupportAssignLifecycleInstructor", "SupportUnassignLifecycleInstructor"},
    "CharacterDataComponent": crud,
    "PlayerInventoryComponent": crud,
    "FacilityLogic": {"CreateState", "NormalizeState", "StartJob", "GetJobRuleForState",
        "AssignInstructor", "UnassignInstructor"},
    "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
    "FacilityStatePolicyLogic": None,
    "FacilityJobDomainLogic": {"GetJobRule", "GetJobRuleForState", "CountActiveScoutJobs",
        "StartJob", "StartJob_ValidateCharacter", "StartJob_ResolveScoutSlot", "StartJob_ValidateKindRequirements"},
    "FacilityTrainingDomainLogic": {"AssignInstructor", "UnassignInstructor"},
    "FacilityTrainingPolicyLogic": {"NormalizeCharacter", "AssignInstructor", "UnassignInstructor"},
    "FacilityScoutPolicyLogic": {"GetScoutConfig"},
    "CharacterDomainLogic": {"NormalizeCharacter", "BackfillCharacter", "ResolveDefaultUniqueSkillId", "BackfillCharacterCoreFields",
        "BackfillCharacterSkills", "MigrateRetiredSlotSkills", "BackfillSlotSkillMastery", "ReconcileSkillSlotUnlocks",
        "BackfillCharacterLifecycleFields", "BackfillCharacterPendingLevelUps", "GetUnlockedSkillSlotCount",
        "ConvertLegacyLevel"},
    "SkillSelectionPolicyLogic": {"MigratePendingLevelUpSkills"},
    "UniqueSkillEvolutionCatalogLogic": {"EnsureLoaded", "GetOwned", "Get", "GetIds", "GetGenerationIds", "GetUnlockedLevel", "GetEquipped", "NormalizeSelection", 'GetSkillIds', 'GetGenerationIdsForStage', 'RollGeneralUniqueSkill', 'GetUnlockedSkills', 'ValidateOwnership', 'GrantPromotionSkill'},
    "SkillCompatibilityCatalogLogic": None,
    "MasterDataValueLogic": {"CopyValue", "Count"},
    "MonsterSkillCatalogLogic": {"EnsureLoaded", "ParseSkillIdentity", "GetOwned", "Get", "GetIds", "ValidateV2"},
    "SkillDefinitionCatalogLogic": {"EnsureLoaded_StageUniqueSkillRow", "EnsureLoaded_ParseSkillRows",
        "EnsureLoaded_ParseAliasRows", "EnsureLoaded", "ValidateState"},
    "SkillCatalogCodecLogic": {"DecodeOptionalJsonCell"},
    "CombatSkillCatalogLogic": {"EnsureLoaded", "SelectUniqueSkillId"},
    "CharacterGenerationCatalogLogic": {"StableHash"},
    "CharacterLifecycleCatalogLogic": {"EnsureLoaded", "GetLifecycleRule"},
    "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
        "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog"},
    "SkillGrowthRuleCatalogLogic": {"EnsureLoaded", "GetMasteryMaxLevel", "GetMaximumSlotCount", "GetUnlockedSlotCount",
        "GetMaximumPowerScoreLevel", "ParseSkillPowerScoreData"},
    "DeterministicRandomLogic": {"LegacyFacilityJobSeedV1", "Djb2HashFromSeedV1", "Djb2HashV1", "LegacyCharacterHashV1"},
    "ResourceLedgerCatalogLogic": None,
    "ResourceLedgerDomainLogic": {"WithGold", "MergeInto", "Classify", "ResolveStore"},
    "ResourceLedgerSupportLogic": {"Spend", "CanAfford", "BuildOperationId", "FailWithMutated"},
}
for name, methods in selections.items():
    h.load_class(name, methods)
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
# Receipt eviction uses actual instructor mutations and their character normalization.
power = skill.ParseSkillPowerScoreData(skill, dataset("SkillPowerScoreData.csv"), skill.SystemRules)
assert power and power.powerScores is not None
skill.PowerScores = power.powerScores
skill.IsReady = True
life = g._CharacterLifecycleCatalogLogic
life.IsReady = True
life.LifecycleRule = lua.table_from({
    "promotionPotentialCap": int(rows("CharacterLifecycleRuleData.csv")[0]["promotionPotentialCap"])})
for field in ("InjuryOutcomes", "Promotions", "RetirementGrowthRule", "RetirementRewardRules"):
    life[field] = lua.table()
catalog_data = {
    "UniqueSkillEvolutionData": dataset("UniqueSkillEvolutionData.csv"),
    "MonsterSkillData": dataset("MonsterSkillData.csv"),
    "MonsterFullData": dataset("MonsterFullData.csv"),
    "SkillCatalogData": dataset("SkillCatalogData.csv"),
    "SkillAliasData": dataset("SkillAliasData.csv"),
    "SkillCompatibilityData": dataset("SkillCompatibilityData.csv"),
    "SkillLegacyPoolData": dataset("SkillLegacyPoolData.csv"),
    "PromotionProgressionData": dataset("PromotionProgressionData.csv"),
}
g._DataService = lua.table_from({"GetTable": lambda _, name: catalog_data.get(name)})
manifest_minimums = {r["dataSetName"]: int(r["minRows"]) for r in rows("DataSetManifestData.csv")}
g._DataSetManifestCatalogLogic = lua.table_from({"GetDeclaredMinimum": lambda _, name: manifest_minimums.get(name, 0)})
unique = g._UniqueSkillEvolutionCatalogLogic
assert unique.EnsureLoaded(unique)
monster = g._MonsterSkillCatalogLogic
monster.IsServer = lambda _: True
assert monster.EnsureLoaded(monster)
skill_definition = g._SkillDefinitionCatalogLogic
assert skill_definition.EnsureLoaded(skill_definition)
combat = g._CombatSkillCatalogLogic
assert combat.EnsureLoaded(combat)
starter = rows("StarterRosterData.csv")[0]
g.starter = lua.table_from(starter)

lua.execute("""
app, pending, resources, inventory, characters = _FacilityJobApplicationLogic, _PendingJobComponent,
    _PlayerResourceComponent, _PlayerInventoryComponent, _CharacterDataComponent
coordinator = {_T = {}, WriteInProgress = false, MarkDomainDirty = function() end}
manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
    BuildClientSnapshotJson = function() return "{}" end}
components = {["script.PendingJobComponent"] = pending, ["script.PlayerResourceComponent"] = resources,
    ["script.PlayerInventoryComponent"] = inventory, ["script.CharacterDataComponent"] = characters,
    ["script.PlayerDBManagerComponent"] = manager, ["script.PlayerSaveCoordinatorComponent"] = coordinator}
owner = {GetComponent = function(self, name) return components[name] end}
for _, component in pairs(components) do component.Entity = owner end
function payloads()
    return {PendingJobs = pending.PayloadJson, Resources = resources.PayloadJson,
        Inventory = inventory.PayloadJson, Characters = characters.PayloadJson}
end
function manager:SaveDomainsAtomicAndWait(keys, reason)
    local selected = {}
    for _, key in ipairs(keys) do selected[key] = true end
    for key, value in pairs(payloads()) do
        if value ~= saved[key] then assert(selected[key], key .. " omitted from commit") end
    end
    for _, key in ipairs(keys) do saved[key] = payloads()[key] end
    commits = commits + 1
    return true
end
function observe(label)
    local state = pending:GetData().lifecycle
    local data = resources:GetData()
    local jobs = {}
    for id, job in pairs(state.jobs) do if id ~= "schemaVersion" then
        jobs[id] = {state = job.state, slot = job.scoutSlotIndex, cost = job.costSnapshot}
    end end
    return {label = label, sequence = state.nextSequence, jobs = jobs, tickets = data.wallet.scout_ticket,
        startReceipt = state.appliedOps["start-original"] == true,
        costReceipt = data.appliedOps["lifecycle-cost:start-original:wallet"] == true,
        commits = commits}
end
function runCase(mutationCount, actionId, tickets)
    DateTime.UtcNow.Elapsed = 100000
    local state = _FacilityStatePolicyLogic:CreateState()
    state.facilities.scout = 4
    assert(_CharacterProgressionRepositoryLogic:GetLifecycleFacility(4).slots == 2)
    state.instructors.INSTRUCTOR_1 = {instructorId = "INSTRUCTOR_1", assignedCharacterId = "",
        tendency = "BALANCED", tendencyResolved = true}
    pending:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1,
        jobs = {schemaVersion = 1}, lifecycle = state}))
    resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, gold = 0,
        wallet = {schemaVersion = 1, scout_ticket = tickets}, appliedOps = {schemaVersion = 1}}))
    inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, items = {}}))
    characters:Hydrate(_HttpService:JSONEncode({schemaVersion = 2, dataVersion = 1, characters = {
        {characterId = starter.characterId, templateId = starter.templateId,
            uniqueSkillId = _UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1], uniqueSkillLevel = 1,
            uniqueSkillsByStage = {stage1 = _UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1]},
            equippedUniqueSkillId = _UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1],
            potential = 0, promotion = 0, instructorId = "", retired = false}
    }}))
    saved, commits = payloads(), 0
    local first = app:StartLifecycleJob(owner, "SCOUT", "1", "start-original")
    assert(first.ok, first.code)
    assert(resources:GetData().wallet.scout_ticket == tickets - 1)
    local initial = observe("after-first")
    local resourceBytes = resources.PayloadJson
    local evictedAt = 0
    for index = 1, mutationCount do
        local id = string.format("instructor-%03d", index)
        local result
        if index % 2 == 1 then
            result = app:AssignInstructor(owner, "INSTRUCTOR_1", starter.characterId, id)
        else
            result = app:UnassignInstructor(owner, starter.characterId, id)
        end
        assert(result.ok, tostring(index) .. ":" .. tostring(result.code))
        assert(resources.PayloadJson == resourceBytes, "instructor mutation changed Resources")
        if evictedAt == 0 and pending:GetData().lifecycle.appliedOps["start-original"] == nil then evictedAt = index end
    end
    local before = observe("before-retry")
    local replay = app:StartLifecycleJob(owner, "SCOUT", "2", actionId)
    local after = observe("after-retry")
    for key, value in pairs(payloads()) do assert(saved[key] == value, key .. " differs from saved port") end
    return {mutationCount = mutationCount, actionId = actionId, initialTickets = tickets,
        firstEvictedAt = evictedAt, beforeMutations = initial, beforeRetry = before, afterRetry = after,
        result = {ok = replay.ok, code = replay.code, mutated = replay.mutated, saveOk = replay.saveOk}}
end
""")

import unittest

class LifecycleStartCostBindingRegression(unittest.TestCase):
    def tearDown(self):
        errors = list(g.security_error_logs.values())
        self.assertTrue(all(e == "DE-PERSIST MUTATION_ACK_FAILED domain=PendingJobs" for e in errors), errors)
        g.security_error_logs = lua.table()

    def observe_case(self, mutations, action="start-original", tickets=3):
        return json.loads(g._HttpService.JSONEncode(g._HttpService, g.runCase(mutations, action, tickets)))

    def test_new_job_after_natural_receipt_eviction_pays_its_cost(self):
        for mutations in (64, 65):
            with self.subTest(mutations=mutations):
                case = self.observe_case(mutations)
                self.assertTrue(case["result"]["ok"])
                self.assertEqual(2, case["afterRetry"]["sequence"])
                self.assertEqual(1, case["afterRetry"]["tickets"], "new job reused an old cost receipt")
                self.assertEqual("RUNNING", case["afterRetry"]["jobs"]["JOB_2"]["state"])

    def test_retained_duplicate_and_distinct_action(self):
        case = self.observe_case(0)
        self.assertTrue(case["result"]["ok"])
        self.assertEqual(1, case["afterRetry"]["sequence"])
        self.assertEqual(2, case["afterRetry"]["tickets"])
        self.assertEqual(1, case["afterRetry"]["commits"])
        case = self.observe_case(65, "start-new-action")
        self.assertTrue(case["result"]["ok"])
        self.assertEqual(2, case["afterRetry"]["sequence"])
        self.assertEqual(1, case["afterRetry"]["tickets"])

    def test_insufficient_balance_restores_tentative_job(self):
        case = self.observe_case(65, tickets=1)
        self.assertFalse(case["result"]["ok"])
        self.assertEqual("RESOURCE_LOW_scout_ticket", case["result"]["code"])
        self.assertEqual(1, case["afterRetry"]["sequence"])
        self.assertEqual(0, case["afterRetry"]["tickets"])
        self.assertEqual(case["beforeRetry"]["commits"], case["afterRetry"]["commits"])

    def test_failed_save_restores_receipts_job_and_balances_then_retry_pays_once(self):
        lua.execute("""
            originalSave = manager.SaveDomainsAtomicAndWait
            startCalls, failFinalStart = 0, true
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                if reason == "LIFECYCLE_START" then
                    startCalls = startCalls + 1
                    if startCalls == 2 and failFinalStart then
                        failureBefore = copy(saved)
                        return false
                    end
                end
                return originalSave(self, keys, reason)
            end
        """)
        try:
            case = self.observe_case(65)
            self.assertFalse(case["result"]["ok"])
            self.assertEqual("SAVE_FAILED", case["result"]["code"])
            self.assertEqual(1, case["afterRetry"]["sequence"])
            self.assertEqual(2, case["afterRetry"]["tickets"])
            lua.execute("""
                for key, value in pairs(payloads()) do assert(value == failureBefore[key], key .. " rollback failed") end
                failFinalStart = false
                local retry = app:StartLifecycleJob(owner, "SCOUT", "2", "start-original")
                assert(retry.ok, retry.code)
                assert(pending:GetData().lifecycle.jobs.JOB_2 ~= nil)
                assert(resources:GetData().wallet.scout_ticket == 1, "retry reused prior cost receipt")
                local completed, commitCount = payloads(), commits
                assert(app:StartLifecycleJob(owner, "SCOUT", "2", "start-original").ok)
                for key, value in pairs(payloads()) do assert(value == completed[key], key .. " duplicate changed") end
                assert(commits == commitCount)
            """)
        finally:
            lua.execute("manager.SaveDomainsAtomicAndWait = originalSave")

    def test_legacy_cost_receipt_keeps_duplicate_then_new_job_pays(self):
        self.observe_case(0)
        lua.execute("""
            -- Explicit compatible legacy save fixture: the old writer keyed the first debit by action.
            local data = resources:CreateWorkingCopy()
            data.appliedOps = {schemaVersion = 1, ["lifecycle-cost:start-original:wallet"] = true}
            data.appliedOpOrder = {"__ORDER_SENTINEL__", "lifecycle-cost:start-original:wallet"}
            resources:ReplaceData(data)
            saved = payloads()
            local before, commitCount = payloads(), commits
            assert(app:StartLifecycleJob(owner, "SCOUT", "2", "start-original").ok)
            for key, value in pairs(payloads()) do assert(value == before[key], key .. " legacy duplicate changed") end
            assert(commits == commitCount)
            for index = 1, 65 do
                local id = string.format("legacy-instructor-%03d", index)
                local changed
                if index % 2 == 1 then changed = app:AssignInstructor(owner, "INSTRUCTOR_1", starter.characterId, id)
                else changed = app:UnassignInstructor(owner, starter.characterId, id) end
                assert(changed.ok, changed.code)
            end
            assert(app:StartLifecycleJob(owner, "SCOUT", "2", "start-original").ok)
            assert(resources:GetData().wallet.scout_ticket == 1, "legacy receipt swallowed new job debit")
            assert(resources:GetData().appliedOps["lifecycle-cost:start-original:wallet"] == true)
            assert(pending:GetData().lifecycle.jobs.JOB_1 ~= nil and pending:GetData().lifecycle.jobs.JOB_2 ~= nil)
        """)

if __name__ == "__main__":
    unittest.main(verbosity=2)

