"""Retirement starts must respect PendingJobs auto snapshot ownership.
Actual application/aggregate/domain/UoW methods execute against minimal payloads.
Native JSON/entity/catalog/clock/snapshot/atomic storage are explicit local ports.
No retirement reward claim or engine bootstrap is simulated.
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
    "MasterDataValueLogic": {"CopyValue", "Count"},
    "FacilityJobApplicationLogic": {"StartLifecycleJob", "StartRetirementMode", "AssignInstructor", "UnassignInstructor",
        "FinalizeUnitOfWork", "SnapshotResult", "Result"},
    "PendingJobComponent": crud | {"EnsureLifecycle", "StartLifecycleJob",
        "AssignLifecycleInstructor", "UnassignLifecycleInstructor", "StartRetirementJob", "HasActiveJobForCharacter"},
    "PendingJobSupportLogic": {"SupportStartLifecycleJob", "SupportBuildCharacterMap",
        "SupportCommitCharacterMap", "SupportAssignLifecycleInstructor", "SupportUnassignLifecycleInstructor", "SupportStartRetirementJob"},
    "CharacterDataComponent": crud | {"FindCharacter"},
    "PlayerInventoryComponent": crud,
    "FacilityLogic": {"CreateState", "NormalizeState", "StartJob", "GetJobRuleForState",
        "AssignInstructor", "UnassignInstructor", "IsRetirementRewardKind"},
    "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
    "FacilityStatePolicyLogic": None,
    "FacilityJobDomainLogic": {"GetMinimumActiveRoster", "GetJobRule", "GetJobRuleForState", "CountActiveScoutJobs",
        "StartJob", "StartJob_ValidateCharacter", "StartJob_ResolveScoutSlot", "StartJob_ValidateKindRequirements", "CountActiveMembers"},
    "FacilityTrainingDomainLogic": {"AssignInstructor", "UnassignInstructor", "IsRetirementRewardKind"},
    "FacilityTrainingPolicyLogic": {"NormalizeCharacter", "AssignInstructor", "UnassignInstructor", "IsRetirementRewardKind"},
    "FacilityScoutPolicyLogic": {"GetScoutConfig"},
    "CharacterDomainLogic": {"NormalizeCharacter", "BackfillCharacter", "BackfillCharacterCoreFields",
        "BackfillCharacterSkills", "BackfillSlotSkillMastery", "ReconcileSkillSlotUnlocks",
        "BackfillCharacterLifecycleFields", "BackfillCharacterPendingLevelUps", "GetUnlockedSkillSlotCount",
        "ConvertLegacyLevel"},
    "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
        "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog", "GetMaxLevel"},
    "SkillGrowthRuleCatalogLogic": {"EnsureLoaded", "GetMasteryMaxLevel", "GetMaximumSlotCount", "GetUnlockedSlotCount",
        "GetMaximumPowerScoreLevel", "ParseSkillPowerScoreData"},
    "DeterministicRandomLogic": {"LegacyFacilityJobSeedV1"},
    "CharacterLifecycleCatalogLogic": {"EnsureLoaded", "GetLifecycleRule", "IsRetirementRewardKind", "GetPromotionRule", "GetLevelCap",
        "CopyValue"},
    "ResourceLedgerCatalogLogic": None,
    "ResourceLedgerDomainLogic": {"WithGold", "MergeInto", "Classify", "ResolveStore"},
    "ResourceLedgerSupportLogic": {"Spend", "CanAfford", "BuildOperationId", "FailWithMutated"},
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
# Retirement eligibility uses the authored unique-level ceiling during normalization.
power = skill.ParseSkillPowerScoreData(skill, dataset("SkillPowerScoreData.csv"), skill.SystemRules)
assert power and power.powerScores is not None
skill.PowerScores = power.powerScores
skill.IsReady = True
starter = rows("StarterRosterData.csv")[0]
g.starter = lua.table_from(starter)


repo.MaxLevel = max(int(row["level"]) for row in rows("LevelGrowthData.csv"))
life = g._CharacterLifecycleCatalogLogic
life.RetirementRewardRules = lua.table_from({row["rewardKind"]: row for row in rows("RetirementRewardRuleData.csv")
    if row["enabled"] == "true"}, recursive=True)
for field in ("InjuryOutcomes", "LifecycleRule", "RetirementGrowthRule"):
    life[field] = lua.table()
life.LifecycleRule = lua.table_from({
    "promotionPotentialCap": int(rows("CharacterLifecycleRuleData.csv")[0]["promotionPotentialCap"])})
# Retirement requires the current promotion tier's level cap on the continuous 1~50 scale.
life.Promotions = lua.table_from({int(r["promotion"]): {"promotion": int(r["promotion"]), "levelCap": int(r["levelCap"])}
    for r in rows("PromotionProgressionData.csv") if r["enabled"] == "true"}, recursive=True)
life.IsReady = True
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
    resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, gold = 0,
        wallet = {schemaVersion = 1}, appliedOps = {schemaVersion = 1}}))
    inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, items = {}}))
    characters:Hydrate(_HttpService:JSONEncode({schemaVersion = 2, dataVersion = 1, characters = {
        {characterId = starter.characterId, templateId = starter.templateId, uniqueSkillId = starter.uniqueSkillId,
            level = _CharacterLifecycleCatalogLogic:GetLevelCap(0), levelVersion = 2, pendingLevelUps = {count = 0},
            potential = 0, promotion = 0, runLockId = "", instructorId = "", retired = false},
        {characterId="reserve-1",retired=false}, {characterId="reserve-2",retired=false}, {characterId="reserve-3",retired=false}
    }}))
    saved, attempts, saveFails = payloads(), 0, false
end
_UniqueSkillEvolutionCatalogLogic = {Get = function() return {stage = 1, stageSkillId = "legacy-skill"} end, NormalizeSelection = function() return false end}
-- This occupancy fixture owns no monster skills. State normalization still uses
-- the catalog read port before the retirement candidate port below executes.
_MonsterSkillCatalogLogic = {Get = function() return nil end}
function _CharacterDomainLogic:MigrateRetiredSlotSkills() return false end
function _FacilityTrainingPolicyLogic:NormalizeCharacter(character) return character end
function _FacilityLogic:BuildRetirementCandidate(character, skillId)
    if skillId == nil or skillId == "" then return {ok = false, code = "LEGACY_SKILL_REQUIRED"} end
    if skillId == "ULTIMATE" then return {ok = false, code = "LEGACY_TOP_GRADE_FORBIDDEN"} end
    return {ok = true, skillId = skillId, legacyLevel = 2, source = "UNIQUE", originInstructorId = ""}
end
function retire(action)
    return app:StartRetirementMode(owner, starter.characterId, "legacy-skill", "INSTRUCTOR", action or "retire-original")
end
function genericRetire()
    return app:StartLifecycleJob(owner, "RETIRE", starter.characterId, "retire-generic")
end
""")

import unittest

class RetirementAutoOccupancyRegression(unittest.TestCase):
    def tearDown(self):
        errors = list(g.security_error_logs.values())
        self.assertTrue(all(e == "DE-PERSIST MUTATION_ACK_FAILED domain=PendingJobs" for e in errors), errors)
        g.security_error_logs = lua.table()

    def test_claimable_auto_member_rejects_retirement_starts(self):
        for reward in ("CURRENCY", "FACILITY", "RECORD", "GENERIC"):
            with self.subTest(reward=reward):
                lua.execute(f"""
                    fixture("CLAIMABLE")
                    assert(pending:HasActiveJobForCharacter(starter.characterId))
                    local before = payloads()
                    local result = "{reward}" == "GENERIC" and genericRetire() or retire("{reward}")
                    local expected = "{reward}" == "GENERIC" and "RETIREMENT_RULE_CHANGED" or "CHARACTER_BUSY"
                    assert(not result.ok and result.code == expected,
                        "auto member retirement accepted: " .. tostring(result.code))
                    assertUnchanged(before)
                    assert(attempts == 0)
                """)

    def test_unoccupied_other_member_and_completed_auto_allow_start_and_retry(self):
        for state, member in (("", ""), ("CLAIMABLE", "different-member"), ("SETTLEMENT", "")):
            with self.subTest(state=state, member=member):
                lua.execute(f"""
                    fixture("{state}", "{member}" ~= "" and "{member}" or nil)
                    assert(retire().ok)
                    local job = pending:GetData().lifecycle.jobs.JOB_1
                    assert(job.kind == "RETIRE" and job.state == "READY")
                    assert(job.retirementRewardKind == "INSTRUCTOR" and job.legacySkillId == "legacy-skill")
                    assert(pending:HasActiveJobForCharacter(starter.characterId))
                    local before, count = payloads(), attempts
                    assert(retire().ok)
                    assertUnchanged(before)
                    assert(attempts == count)
                    assert(characters:FindCharacter(starter.characterId).retired == false)
                """)

    def test_failed_save_restores_before_retry(self):
        lua.execute("""
            fixture("")
            local before = payloads()
            saveFails = true
            local result = retire()
            assert(not result.ok and result.code == "SAVE_FAILED")
            assertUnchanged(before)
            for key, value in pairs(saved) do assert(value == before[key]) end
            saveFails = false
            assert(retire().ok)
            assert(pending:GetData().lifecycle.nextSequence == 1)
            assert(pending:GetData().lifecycle.jobs.JOB_1.state == "READY")
            assert(resources.PayloadJson == before.Resources and characters.PayloadJson == before.Characters)
        """)

    def test_manual_run_lock_still_rejects(self):
        lua.execute("""
            fixture("")
            local data = characters:CreateWorkingCopy()
            data.characters[1].runLockId = "manual-run"
            characters:ReplaceData(data)
            saved = payloads()
            local result = retire()
            assert(not result.ok and result.code == "RUN_LOCKED")
            assertUnchanged(saved)
            assert(attempts == 0)
        """)

    def test_below_maximum_level_still_rejects(self):
        lua.execute("""
            fixture("")
            local data = characters:CreateWorkingCopy()
            data.characters[1].level = _CharacterLifecycleCatalogLogic:GetLevelCap(data.characters[1].promotion) - 1
            characters:ReplaceData(data)
            saved = payloads()
            local result = retire()
            assert(not result.ok and result.code == "RETIRE_LEVEL_REQUIRED")
            assertUnchanged(saved)
            assert(attempts == 0)
        """)

if __name__ == "__main__":
    unittest.main(verbosity=2)

