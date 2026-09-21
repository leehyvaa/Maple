"""Facility upgrade retries must preserve paid state across independently trimmed ledgers.
Actual SCOUT start/cancel and instructor assign/unassign mutate the respective ledgers.
Native JSON/entity/catalog/clock/snapshot/atomic storage are explicit local ports.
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
    "FacilityJobApplicationLogic": {"StartLifecycleJob", "AssignInstructor", "UnassignInstructor", "UpgradeLifecycleFacility", "CancelLifecycleJob",
        "FinalizeUnitOfWork", "SnapshotResult", "Result"},
    "PendingJobComponent": crud | {"EnsureLifecycle", "StartLifecycleJob",
        "AssignLifecycleInstructor", "UnassignLifecycleInstructor", "UpgradeLifecycleFacility", "CancelLifecycleJob"},
    "PendingJobSupportLogic": {"SupportStartLifecycleJob", "SupportBuildCharacterMap",
        "SupportCommitCharacterMap", "SupportAssignLifecycleInstructor", "SupportUnassignLifecycleInstructor",
        "SupportUpgradeLifecycleFacility", "SupportCancelLifecycleJob"},
    "CharacterDataComponent": crud,
    "PlayerInventoryComponent": crud,
    "FacilityLogic": {"CreateState", "NormalizeState", "StartJob", "GetJobRuleForState",
        "AssignInstructor", "UnassignInstructor", "UpgradeFacility", "GetFacilityUpgradeCost", "GetFacilityUpgradePointCost", "CancelJob"},
    "FacilityStateDomainLogic": {"CreateState", "NormalizeState", "UpgradeFacility", "GetFacilityUpgradeCost", "GetFacilityUpgradePointCost"},
    "FacilityStatePolicyLogic": None,
    "FacilityJobDomainLogic": {"GetJobRule", "GetJobRuleForState", "CountActiveScoutJobs",
        "StartJob", "CancelJob", "StartJob_ValidateCharacter", "StartJob_ResolveScoutSlot", "StartJob_ValidateKindRequirements"},
    "FacilityTrainingDomainLogic": {"AssignInstructor", "UnassignInstructor"},
    "FacilityTrainingPolicyLogic": {"NormalizeCharacter", "AssignInstructor", "UnassignInstructor"},
    "FacilityScoutPolicyLogic": {"GetScoutConfig"},
    "CharacterDomainLogic": {"NormalizeCharacter", "BackfillCharacter", "BackfillCharacterCoreFields",
        "BackfillCharacterSkills", "BackfillSlotSkillMastery", "ReconcileSkillSlotUnlocks",
        "BackfillCharacterLifecycleFields", "BackfillCharacterPendingLevelUps", "GetUnlockedSkillSlotCount"},
    "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
        "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog"},
    "SkillGrowthRuleCatalogLogic": {"EnsureLoaded", "GetMasteryMaxLevel", "GetMaximumSlotCount", "GetUnlockedSlotCount",
        "GetMaximumPowerScoreLevel", "ParseSkillPowerScoreData"},
    "DeterministicRandomLogic": {"LegacyFacilityJobSeedV1"},
    "ResourceLedgerCatalogLogic": None,
    "ResourceLedgerDomainLogic": {"WithGold", "MergeInto", "Classify", "ResolveStore"},
    "CharacterLifecycleCatalogLogic": {"EnsureLoaded", "GetProbabilityScale"},
    "ResourceLedgerSupportLogic": {"Grant", "Spend", "CanAfford", "BuildOperationId", "FailWithMutated"},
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
# Instructor assignment normalizes unique levels using the authored power ceiling.
# Use the real parser and complete CSV instead of substituting that normalization.
power = skill.ParseSkillPowerScoreData(skill, dataset("SkillPowerScoreData.csv"), skill.SystemRules)
assert power and power.powerScores is not None
skill.PowerScores = power.powerScores
skill.IsReady = True
starter = rows("StarterRosterData.csv")[0]
g.starter = lua.table_from(starter)


rule = rows("CharacterLifecycleRuleData.csv")[0]
g._CharacterLifecycleCatalogLogic.LifecycleRule = lua.table_from({"probabilityScale": int(rule["probabilityScale"])})
# This path reads only probabilityScale; other catalog branches are unused readiness ports.
for field in ("InjuryOutcomes", "Promotions", "RetirementGrowthRule", "RetirementRewardRules"):
    g._CharacterLifecycleCatalogLogic[field] = lua.table()
g._CharacterLifecycleCatalogLogic.IsReady = True
lua.execute("""
app, pending, resources, inventory, characters = _FacilityJobApplicationLogic, _PendingJobComponent,
    _PlayerResourceComponent, _PlayerInventoryComponent, _CharacterDataComponent
coordinator = {WriteInProgress = false, MarkDomainDirty = function() end}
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
_UniqueSkillEvolutionCatalogLogic = {Get = function() return {stage = 1, stageSkillId = "legacy-skill"} end, NormalizeSelection = function() return false end}
function _CharacterDomainLogic:MigrateRetiredSlotSkills() return false end
function _FacilityTrainingPolicyLogic:NormalizeCharacter(character) return character end
function fixture()
    DateTime.UtcNow.Elapsed = 100000
    local state = _FacilityStatePolicyLogic:CreateState()
    state.retirementContributions.totalPoints = 350
    state.instructors.INSTRUCTOR_1 = {instructorId = "INSTRUCTOR_1", assignedCharacterId = "",
        tendency = "BALANCED", tendencyResolved = true}
    pending:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1,
        jobs = {schemaVersion = 1}, lifecycle = state}))
    resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, gold = 0,
        wallet = {schemaVersion = 1, scout_ticket = 1, expedition_token = 100000,
            low_ore = 100000, high_ore = 100000, rare_resource = 100000}, appliedOps = {schemaVersion = 1}}))
    inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, items = {}}))
    characters:Hydrate(_HttpService:JSONEncode({schemaVersion = 2, dataVersion = 1, characters = {
        {characterId = starter.characterId, templateId = starter.templateId, uniqueSkillId = starter.uniqueSkillId,
            potential = 0, promotion = 0, instructorId = "", retired = false}
    }}))
    saved, attempts, saveFails = payloads(), 0, false
end
function upgrade(facility, action)
    return app:UpgradeLifecycleFacility(owner, facility or "scout", action or "upgrade-one")
end
function paidUpgrade(facility, action)
    local from = pending:GetData().lifecycle.facilities[facility]
    local costs = _FacilityLogic:GetFacilityUpgradeCost(facility, from)
    local wallet = copy(resources:GetData().wallet)
    local result = upgrade(facility, action)
    assert(result.ok, result.code)
    assert(pending:GetData().lifecycle.facilities[facility] == from + 1)
    for key, value in pairs(costs) do
        assert(resources:GetData().wallet[key] == wallet[key] - value, "upgrade cost omitted: " .. key)
    end
    for key, value in pairs(payloads()) do assert(saved[key] == value, key .. " not saved") end
    return result
end
function startCancelCycles(count)
    for index = 1, count do
        local started = app:StartLifecycleJob(owner, "SCOUT", "1", string.format("cycle-start-%03d", index))
        assert(started.ok, started.code)
        local jobId = "JOB_" .. tostring(pending:GetData().lifecycle.nextSequence)
        local cancelled = app:CancelLifecycleJob(owner, jobId, string.format("cycle-cancel-%03d", index))
        assert(cancelled.ok, cancelled.code)
        assert(resources:GetData().wallet.scout_ticket == 1)
    end
end
function instructorCycles(count)
    local bytes = resources.PayloadJson
    for index = 1, count do
        local action = string.format("instructor-change-%03d", index)
        local result
        if index % 2 == 1 then result = app:AssignInstructor(owner, "INSTRUCTOR_1", starter.characterId, action)
        else result = app:UnassignInstructor(owner, starter.characterId, action) end
        assert(result.ok, result.code)
        assert(resources.PayloadJson == bytes)
    end
end
""")

import unittest

class FacilityUpgradeRetryRegression(unittest.TestCase):
    def setUp(self):
        lua.execute("fixture()")

    def tearDown(self):
        errors = list(g.security_error_logs.values())
        self.assertTrue(all(e == "DE-PERSIST MUTATION_ACK_FAILED domain=PendingJobs" for e in errors), errors)
        g.security_error_logs = lua.table()

    def test_retained_upgrade_after_resource_receipt_eviction(self):
        for target in ("scout", "clinic"):
            with self.subTest(target=target):
                lua.execute(f"""
                    fixture()
                    paidUpgrade("scout", "upgrade-one")
                    local firstKey = resources:GetData().appliedOpOrder[2]
                    startCancelCycles(32)
                    assert(resources:GetData().appliedOps[firstKey] == nil, "resource receipt not naturally evicted")
                    assert(pending:GetData().lifecycle.appliedOps["upgrade-one"] == true)
                    local before = resources.PayloadJson
                    local level = pending:GetData().lifecycle.facilities["{target}"]
                    assert(upgrade("{target}", "upgrade-one").ok)
                    assert(pending:GetData().lifecycle.facilities["{target}"] == level)
                    assert(resources.PayloadJson == before, "completed upgrade charged again")
                """)

    def test_new_upgrade_after_lifecycle_receipt_eviction_pays(self):
        lua.execute("""
            paidUpgrade("scout", "upgrade-one")
            local firstKey = resources:GetData().appliedOpOrder[2]
            instructorCycles(65)
            assert(pending:GetData().lifecycle.appliedOps["upgrade-one"] == nil)
            assert(resources:GetData().appliedOps[firstKey] == true)
            paidUpgrade("scout", "upgrade-one")
        """)

    def test_completed_max_level_retry_keeps_existing_result_without_charge(self):
        lua.execute("""
            local maximum = _CharacterProgressionRepositoryLogic:GetLifecycleFacilityCount()
            for level = 1, maximum - 1 do paidUpgrade("scout", "level-up-" .. tostring(level)) end
            local before = payloads()
            local result = upgrade("scout", "level-up-" .. tostring(maximum))
            assert(not result.ok and result.code == "FACILITY_MAX", tostring(result.code))
            assertUnchanged(before)
        """)

    def test_fresh_actions_and_facilities_pay_their_catalog_costs(self):
        lua.execute("""
            paidUpgrade("scout", "upgrade-first")
            paidUpgrade("scout", "upgrade-second")
            paidUpgrade("clinic", "upgrade-third")
        """)

    def test_save_failure_restores_then_retry_pays_once(self):
        lua.execute("""
            local before = payloads()
            saveFails = true
            local result = upgrade("scout", "failed-upgrade")
            assert(not result.ok and result.code == "SAVE_FAILED")
            assertUnchanged(before)
            for key, value in pairs(saved) do assert(value == before[key]) end
            saveFails = false
            paidUpgrade("scout", "failed-upgrade")
            local wallet = resources.PayloadJson
            local points = pending:GetData().lifecycle.retirementContributions.totalPoints
            assert(upgrade("scout", "failed-upgrade").ok)
            assert(resources.PayloadJson == wallet)
            assert(pending:GetData().lifecycle.retirementContributions.totalPoints == points)
            assert(pending:GetData().lifecycle.facilities.scout == 2)
        """)

    def test_insufficient_balance_preserves_level_and_receipts(self):
        lua.execute("""
            local data = resources:CreateWorkingCopy()
            data.wallet.expedition_token = 0
            resources:ReplaceData(data)
            saved = payloads()
            local result = upgrade("scout", "poor-upgrade")
            assert(not result.ok and result.code == "RESOURCE_LOW_expedition_token")
            assertUnchanged(saved)
            assert(attempts == 0)
        """)

    def test_invalid_facility_preserves_state(self):
        lua.execute("""
            local before = payloads()
            assert(not upgrade("academy", "invalid-upgrade").ok)
            assertUnchanged(before)
            assert(attempts == 0)
        """)

    def test_facility_points_start_at_level_five_and_roll_back_together(self):
        lua.execute("""
            local function setLevel(facility, level, points, token)
                local data = pending:CreateWorkingCopy()
                data.lifecycle.facilities[facility] = level
                data.lifecycle.retirementContributions.totalPoints = points
                pending:ReplaceData(data)
                local resourcesData = resources:CreateWorkingCopy()
                resourcesData.wallet.expedition_token = token
                resources:ReplaceData(resourcesData)
                saved = payloads()
            end
            for _, facility in ipairs({"scout", "clinic"}) do
                setLevel(facility, 4, 30, 100000)
                local before = pending:GetData().lifecycle.retirementContributions.totalPoints
                paidUpgrade(facility, facility .. "-free-points")
                assert(pending:GetData().lifecycle.retirementContributions.totalPoints == before)
                setLevel(facility, 5, 29, 100000)
                local short = upgrade(facility, facility .. "-short")
                assert(not short.ok and short.code == "FACILITY_POINTS_LOW", tostring(short.code))
                assert(pending:GetData().lifecycle.facilities[facility] == 5)
                assert(pending:GetData().lifecycle.retirementContributions.totalPoints == 29)
                setLevel(facility, 5, 30, 0)
                local poor = upgrade(facility, facility .. "-poor-wallet")
                assert(not poor.ok and string.sub(poor.code, 1, 13) == "RESOURCE_LOW_")
                assert(pending:GetData().lifecycle.facilities[facility] == 5)
                assert(pending:GetData().lifecycle.retirementContributions.totalPoints == 30)
                setLevel(facility, 5, 30, 100000)
                paidUpgrade(facility, facility .. "-paid-points")
                assert(pending:GetData().lifecycle.facilities[facility] == 6)
                assert(pending:GetData().lifecycle.retirementContributions.totalPoints == 0)
            end
            assert(_FacilityLogic:GetFacilityUpgradePointCost("scout", 5) == 30)
            assert(_FacilityLogic:GetFacilityUpgradePointCost("clinic", 6) == 45)
            assert(_FacilityLogic:GetFacilityUpgradePointCost("scout", 9) == 120)
            assert(_FacilityLogic:GetFacilityUpgradePointCost("scout", 10) == nil)
            assert(_CharacterProgressionRepositoryLogic:GetLifecycleFacility(1).facilityPointCost == 0)
        """)

if __name__ == "__main__":
    unittest.main(verbosity=2)
