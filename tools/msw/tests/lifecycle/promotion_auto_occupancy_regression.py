"""Promotion starts respect the ownership of unsettled automatic expeditions.

Runs authored Application/aggregate/domain/ledger/UoW methods with CSV-backed
catalogs. JSON, Entity, clock, client snapshot and atomic storage are local ports.
This does not execute Maker, the expedition simulator or native persistence.
"""
from pathlib import Path
import csv
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

h = create_harness()
crud = {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy"}
selections = {
    "ValidationResultLogic": None,
    "MasterDataValueLogic": {"CopyValue", "Count"},
    "FacilityJobApplicationLogic": {"StartLifecycleJob", "FinalizeUnitOfWork", "SnapshotResult", "Result"},
    "PendingJobComponent": crud | {"EnsureLifecycle", "StartLifecycleJob", "HasActiveJobForCharacter"},
    "PendingJobSupportLogic": {"SupportStartLifecycleJob", "SupportBuildCharacterMap"},
    "CharacterDataComponent": crud | {"FindCharacter"},
    "PlayerInventoryComponent": crud,
    "FacilityLogic": {"CreateState", "NormalizeState", "StartJob", "GetJobRuleForState"},
    "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
    "FacilityStatePolicyLogic": None,
    "FacilityJobDomainLogic": {"GetJobRule", "GetJobRuleForState", "StartJob",
        "StartJob_ValidateCharacter", "StartJob_ValidateKindRequirements"},
    "FacilityTrainingPolicyLogic": {"NormalizeCharacter"},
    "FacilityPromotionCatalogLogic": {"GetPromotionRule"},
    "CharacterDomainLogic": {"NormalizeCharacter", "BackfillCharacter", "BackfillCharacterCoreFields",
        "BackfillCharacterSkills", "MigrateRetiredSlotSkills", "BackfillSlotSkillMastery", "ReconcileSkillSlotUnlocks",
        "BackfillCharacterLifecycleFields", "BackfillCharacterPendingLevelUps", "GetUnlockedSkillSlotCount",
        "ConvertLegacyLevel"},
    "SkillSelectionPolicyLogic": {"MigratePendingLevelUpSkills"},
    "UniqueSkillEvolutionCatalogLogic": {"EnsureLoaded", "Get", "GetIds", "GetGenerationIds", "GetUnlockedLevel",
        "GetEquipped", "NormalizeSelection", 'GetSkillIds', 'GetGenerationIdsForStage', 'RollGeneralUniqueSkill', 'GetUnlockedSkills', 'ValidateOwnership', 'GrantPromotionSkill'},
    "SkillCompatibilityCatalogLogic": None,
    # Retired-slot migration reads released-owned definitions (a68c9f651), not only the current catalog.
    "MonsterSkillCatalogLogic": {"EnsureLoaded", "ValidateV2", "ParseSkillIdentity", "GetOwned", "Get", "GetIds"},
    "SkillDefinitionCatalogLogic": {"EnsureLoaded_StageUniqueSkillRow", "EnsureLoaded_ParseSkillRows",
        "EnsureLoaded_ParseAliasRows", "EnsureLoaded", "ValidateState"},
    "SkillCatalogCodecLogic": {"DecodeOptionalJsonCell"},
    "CombatSkillCatalogLogic": {"EnsureLoaded", "SelectUniqueSkillId"},
    "CharacterGenerationCatalogLogic": {"StableHash"},
    "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
        "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog", "GetMaxLevel"},
    "SkillGrowthRuleCatalogLogic": {"EnsureLoaded", "GetMasteryMaxLevel", "GetMaximumSlotCount", "GetUnlockedSlotCount",
        "GetMaximumPowerScoreLevel", "ParseSkillPowerScoreData"},
    "DeterministicRandomLogic": {"LegacyFacilityJobSeedV1"},
    "CharacterLifecycleCatalogLogic": {"EnsureLoaded", "GetMaxPromotion", "GetPromotionRule", "GetLevelCap", "CopyValue"},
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
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))

def dataset(name):
    entries = rows(name)
    return lua.table_from({"GetRowCount": lambda _: len(entries),
        "GetCell": lambda _, index, column: entries[index - 1].get(column, "")})

repo = g._CharacterProgressionRepositoryLogic
assert repo.LoadLifecycleFacilityCatalog(repo, dataset("LifecycleFacilityData.csv"), dataset("LifecycleJobData.csv"))
repo.IsReady, repo.GrowthPolicies, repo.GrowthPolicyOrder = True, lua.table(), lua.table()
repo.MaxLevel = max(int(row["level"]) for row in rows("LevelGrowthData.csv"))
ledger = g._ResourceLedgerCatalogLogic
items = {r["itemId"]: {"store": r["store"]} for r in rows("ResourceLedgerData.csv") if r["enabled"] == "true"}
ledger.EntriesById = lua.table_from(items, recursive=True)
ledger.OrderedIds = lua.table_from(list(items))
ledger.IdsByStore = lua.table_from({store: [key for key, entry in items.items() if entry["store"] == store]
    for store in {entry["store"] for entry in items.values()}}, recursive=True)
ledger.IsReady = True
policies = {r["policyKey"]: int(r["numberValue"]) for r in rows("PersistenceRuntimePolicyData.csv")
    if r["valueType"] == "INTEGER"}
g._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
skill = g._SkillGrowthRuleCatalogLogic
skill.SystemRules = lua.table_from({r["ruleId"]: float(r["numberValue"]) for r in rows("SkillSystemRuleData.csv")
    if r["enabled"] == "true" and r["numberValue"]})
skill.SlotUnlocks = lua.table_from([{"minPromotion": int(r["minPromotion"]), "slotCount": int(r["slotCount"])}
    for r in rows("SkillSlotUnlockData.csv") if r["enabled"] == "true"], recursive=True)
# Promotion eligibility invokes the real unique-level normalization before charging.
power = skill.ParseSkillPowerScoreData(skill, dataset("SkillPowerScoreData.csv"), skill.SystemRules)
assert power and power.powerScores is not None
skill.PowerScores = power.powerScores
skill.IsReady = True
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
g.starter = lua.table_from(rows("StarterRosterData.csv")[0])
life = g._CharacterLifecycleCatalogLogic
for field in ("InjuryOutcomes", "LifecycleRule", "Promotions", "RetirementGrowthRule", "RetirementRewardRules"):
    life[field] = lua.table()
promotion_rows = [row for row in rows("PromotionProgressionData.csv") if row["enabled"] == "true"]
life.MaxPromotion = max(int(row["promotion"]) for row in promotion_rows)
# Each promotion tier unlocks its own level cap on the continuous 1~50 scale.
life.Promotions = lua.table_from({int(row["promotion"]): {"promotion": int(row["promotion"]),
    "levelCap": int(row["levelCap"])} for row in promotion_rows}, recursive=True)
life.IsReady = True

lua.execute("""
app, pending, resources, inventory, characters = _FacilityJobApplicationLogic, _PendingJobComponent,
    _PlayerResourceComponent, _PlayerInventoryComponent, _CharacterDataComponent
-- _T is the engine per-instance table every component has; the UoW request-unit port writes to it.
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
function fixture(autoState, autoMember)
    DateTime.UtcNow.Elapsed = 100000
    local data = {schemaVersion = 1, dataVersion = 1, jobs = {schemaVersion = 1},
        lifecycle = _FacilityStatePolicyLogic:CreateState()}
    if autoState ~= "" then
        data.jobs["AUTO:squad-01"] = {jobId = "auto-existing", jobType = "AUTO_EXPLORATION",
            state = autoState, snapshot = {squadId = "squad-01", memberIds = {autoMember or starter.characterId}},
            result = {status = autoState == "SETTLEMENT" and "COMPLETE" or "PENDING"}}
    end
    pending:Hydrate(_HttpService:JSONEncode(data))
    local rule = _FacilityPromotionCatalogLogic:GetPromotionRule(0)
    assert(rule ~= nil and rule.goldCost > 0 and rule.durationMs > 0)
    openingGold, promotionCost, promotionDurationMs = rule.goldCost * 2, rule.goldCost, rule.durationMs
    resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, gold = openingGold,
        wallet = {schemaVersion = 1}, appliedOps = {schemaVersion = 1}}))
    inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, items = {}}))
    characters:Hydrate(_HttpService:JSONEncode({schemaVersion = 2, dataVersion = 1, characters = {
        {characterId = starter.characterId, templateId = starter.templateId,
            uniqueSkillId = _UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1], uniqueSkillLevel = 1,
            uniqueSkillsByStage = {stage1 = _UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1]},
            equippedUniqueSkillId = _UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1],
            level = _CharacterLifecycleCatalogLogic:GetLevelCap(0), levelVersion = 2, pendingLevelUps = {count = 0},
            potential = 80, promotion = 0, runLockId = "", instructorId = "", retired = false}
    }}))
    saved, attempts, saveFails = payloads(), 0, false
end
function promote(action)
    return app:StartLifecycleJob(owner, "PROMOTE", starter.characterId, action or "promote-one")
end
function expectStart()
    local characterBytes, inventoryBytes = characters.PayloadJson, inventory.PayloadJson
    assert(promote().ok)
    local job = pending:GetData().lifecycle.jobs.JOB_1
    assert(job.kind == "PROMOTE" and job.state == "RUNNING", "promotion must wait: " .. tostring(job.state))
    assert(job.completeAtUtcMs == DateTime.UtcNow.Elapsed + promotionDurationMs)
    assert(resources:GetData().gold == openingGold - promotionCost)
    assert(characters.PayloadJson == characterBytes and inventory.PayloadJson == inventoryBytes)
end
""")

class PromotionAutoOccupancyRegression(unittest.TestCase):
    def tearDown(self):
        errors = list(g.security_error_logs.values())
        self.assertTrue(all(e == "DE-PERSIST MUTATION_ACK_FAILED domain=PendingJobs" for e in errors), errors)
        g.security_error_logs = lua.table()

    def test_unsettled_auto_member_rejected_before_cost_or_job(self):
        for state in ("RUNNING", "READY", "DISPATCHED", "CLAIMABLE", "SIMULATING"):
            with self.subTest(state=state):
                lua.execute(f"""
                    fixture("{state}")
                    assert(pending:HasActiveJobForCharacter(starter.characterId))
                    assert(characters:FindCharacter(starter.characterId).runLockId == "")
                    local before = payloads()
                    local result = promote()
                    assert(not result.ok and result.code == "CHARACTER_BUSY",
                        "occupied auto member promotion accepted: " .. tostring(result.code))
                    assertUnchanged(before)
                    assert(attempts == 0)
                """)

    def test_free_other_member_and_settled_auto_allow_start_and_retained_retry(self):
        for state, member in (("", ""), ("CLAIMABLE", "other-member"), ("SETTLEMENT", "")):
            with self.subTest(state=state, member=member):
                lua.execute(f"""
                    fixture("{state}", "{member}" ~= "" and "{member}" or nil)
                    expectStart()
                    local before, count = payloads(), attempts
                    assert(pending:HasActiveJobForCharacter(starter.characterId))
                    assert(promote().ok)
                    assertUnchanged(before)
                    assert(attempts == count)
                """)

    def test_save_failure_restores_cost_and_job_then_retry_charges_once(self):
        lua.execute("""
            fixture("")
            local before = payloads()
            saveFails = true
            local result = promote()
            assert(not result.ok and result.code == "SAVE_FAILED")
            assertUnchanged(before)
            for key, value in pairs(saved) do assert(value == before[key]) end
            saveFails = false
            expectStart()
            assert(pending:GetData().lifecycle.nextSequence == 1)
            assert(attempts == 2)
        """)

    def test_existing_growth_and_manual_lock_guards_preserved(self):
        cases = [
            ('character.runLockId = "manual-run"', "RUN_LOCKED"),
            ('character.pendingLevelUps = {count = 1, offersById = {offer1 = {state = "PENDING"}}}',
                "CHARACTER_LEVELUP_PENDING"),
            ('character.level = _CharacterLifecycleCatalogLogic:GetLevelCap(character.promotion) - 1', "LEVEL_REQUIRED"),
            ('character.promotion = _CharacterLifecycleCatalogLogic:GetMaxPromotion()', "JOB_KIND_INVALID"),
        ]
        for mutation, code in cases:
            with self.subTest(code=code):
                lua.execute(f"""
                    fixture("")
                    local data = characters:CreateWorkingCopy()
                    local character = data.characters[1]
                    {mutation}
                    characters:ReplaceData(data)
                    saved = payloads()
                    local result = promote()
                    assert(not result.ok and result.code == "{code}", tostring(result.code))
                    assertUnchanged(saved)
                    assert(attempts == 0)
                """)

    def test_insufficient_gold_restores_tentative_job(self):
        lua.execute("""
            fixture("")
            local data = resources:CreateWorkingCopy()
            data.gold = promotionCost - 1
            resources:ReplaceData(data)
            local before = payloads()
            local result = promote()
            assert(not result.ok)
            assertUnchanged(before)
            assert(attempts == 0)
        """)

if __name__ == "__main__":
    unittest.main(verbosity=2)
