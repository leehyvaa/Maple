"""Retained retirement claims must not regrant after resource receipt eviction.
Actual start/claim/cancel, job reward, wallet ledger, regular squad/inventory cleanup and six-domain UoW execute.
Native services, career metadata reconciliation, empty special formations, fact storage and Drain are explicit ports.
No native DataStorage, full career archive, special formation or objective progression integration is claimed.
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
    "UniqueSkillEvolutionCatalogLogic": None,
    "SkillSelectionPolicyLogic": {"MigratePendingLevelUpSkills"},
    "FacilityJobApplicationLogic": {"StartLifecycleJob", "StartRetirementMode", "ClaimLifecycleJob", "ClaimLifecycleJobMode", "CancelLifecycleJob", "AssignInstructor", "UnassignInstructor",
        "FinalizeUnitOfWork", "SnapshotResult", "Result"},
    "PendingJobComponent": crud | {"EnsureLifecycle", "StartLifecycleJob",
        "AssignLifecycleInstructor", "UnassignLifecycleInstructor", "StartRetirementJob", "HasActiveJobForCharacter", "ClaimLifecycleJob", "CancelLifecycleJob"},
    "PendingJobSupportLogic": {"SupportStartLifecycleJob", "SupportBuildCharacterMap",
        "SupportCommitCharacterMap", "SupportAssignLifecycleInstructor", "SupportUnassignLifecycleInstructor", "SupportStartRetirementJob", "SupportClaimLifecycleJob", "SupportApplyRetirementCleanup", "SupportCancelLifecycleJob"},
    "CharacterDataComponent": crud | {"FindCharacter"},
    "PlayerInventoryComponent": crud | {"DetachCharacterForMarket"},
    "SquadDataComponent": crud | {"RemoveCharacterFromAllSquads"},
    "CharacterMetaDomainLogic": {"PrepareRetirementSnapshot", "FindCharacter"},
    "CharacterMetaDomainSupportLogic": {"ClearRetiredLoyalty"},
    "GameplayFactOutboxLogic": {"StageLifecycle"},
    "FacilityLogic": {"CreateState", "NormalizeState", "StartJob", "GetJobRuleForState",
        "AssignInstructor", "UnassignInstructor", "IsRetirementRewardKind", "ClaimJob", "CancelJob"},
    "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
    "FacilityStatePolicyLogic": None,
    "FacilityJobDomainLogic": {"GetJobRule", "GetJobRuleForState", "CountActiveScoutJobs",
        "StartJob", "StartJob_ValidateCharacter", "StartJob_ResolveScoutSlot", "StartJob_ValidateKindRequirements", "RefreshJob", "CancelJob", "ClaimJob", "ClaimJob_HandleRetire", "CountActiveMembers"},
    "FacilityTrainingDomainLogic": {"AssignInstructor", "UnassignInstructor", "IsRetirementRewardKind"},
    "FacilityTrainingPolicyLogic": {"NormalizeCharacter", "AssignInstructor", "UnassignInstructor", "IsRetirementRewardKind", "BuildRetirementReward"},
    "FacilityScoutPolicyLogic": {"GetScoutConfig"},
    "CharacterDomainLogic": {"NormalizeCharacter", "BackfillCharacter", "BackfillCharacterCoreFields",
        "BackfillCharacterSkills", "MigrateRetiredSlotSkills", "BackfillSlotSkillMastery", "ReconcileSkillSlotUnlocks",
        "BackfillCharacterLifecycleFields", "BackfillCharacterPendingLevelUps", "GetUnlockedSkillSlotCount"},
    "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
        "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog", "GetMaxLevel"},
    "SkillGrowthRuleCatalogLogic": {"EnsureLoaded", "GetMasteryMaxLevel", "GetMaximumSlotCount", "GetUnlockedSlotCount",
        "GetMaximumPowerScoreLevel", "ParseSkillPowerScoreData"},
    "DeterministicRandomLogic": {"LegacyFacilityJobSeedV1"},
    "CharacterLifecycleCatalogLogic": {"EnsureLoaded", "IsRetirementRewardKind", "NormalizeRetirementRewardKind", "GetRetirementGrowthRule", "GetRetirementRewardRule", "CopyValue", "ParseInteger", "LoadRetirementGrowthRule", "LoadRetirementRewardRules", "ParseEnabledRetirementRewardRow"},
    "ResourceLedgerCatalogLogic": None,
    "ResourceLedgerDomainLogic": {"WithGold", "MergeInto", "Classify", "ResolveStore"},
    "ResourceLedgerSupportLogic": {"Spend", "Grant", "CanAfford", "BuildOperationId", "FailWithMutated"},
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
# The real retirement start normalizes unique levels before creating the claimable job.
power = skill.ParseSkillPowerScoreData(skill, dataset("SkillPowerScoreData.csv"), skill.SystemRules)
assert power and power.powerScores is not None
skill.PowerScores = power.powerScores
skill.IsReady = True
starter = rows("StarterRosterData.csv")[0]
starter["uniqueSkillId"] = "unique_v2_vitality"
g.starter = lua.table_from(starter)
unique_data = dataset("UniqueSkillEvolutionData.csv")
g._DataService = lua.table_from({"GetTable": lambda _, name: unique_data})
g._MonsterSkillCatalogLogic = lua.table_from({"Get": lambda _, skill_id: None})
assert g._UniqueSkillEvolutionCatalogLogic.EnsureLoaded(g._UniqueSkillEvolutionCatalogLogic)


repo.MaxLevel = max(int(row["level"]) for row in rows("LevelGrowthData.csv"))
life = g._CharacterLifecycleCatalogLogic
growth = life.LoadRetirementGrowthRule(life, dataset("RetirementGrowthRuleData.csv"))
rewards = life.LoadRetirementRewardRules(life, dataset("RetirementRewardRuleData.csv"))
assert growth.ok and rewards.ok
life.RetirementGrowthRule = growth.retirementGrowthRule
life.RetirementRewardRules = rewards.retirementRewardRules
life.DefaultRetirementRewardKind = "INSTRUCTOR"
for field in ("InjuryOutcomes", "LifecycleRule", "Promotions"):
    life[field] = lua.table()
life.IsReady = True

lua.execute("""
app, pending, resources, inventory, characters, squads = _FacilityJobApplicationLogic, _PendingJobComponent,
    _PlayerResourceComponent, _PlayerInventoryComponent, _CharacterDataComponent, _SquadDataComponent
outbox = {PayloadJson = "{}"}
function outbox:RestorePayload(raw) self.PayloadJson = raw end
coordinator = {WriteInProgress = false, MarkDomainDirty = function() end}
manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
    BuildClientSnapshotJson = function() return "{}" end}
components = {["script.PendingJobComponent"] = pending, ["script.PlayerResourceComponent"] = resources,
    ["script.PlayerInventoryComponent"] = inventory, ["script.CharacterDataComponent"] = characters,
    ["script.SquadDataComponent"] = squads, ["script.PlayerGameplayFactOutboxComponent"] = outbox,
    ["script.PlayerDBManagerComponent"] = manager, ["script.PlayerSaveCoordinatorComponent"] = coordinator}
owner = {PlayerComponent = {ProfileCode = "fixture-owner"}, GetComponent = function(self, name) return components[name] end}
for _, component in pairs(components) do component.Entity = owner end
_PersistenceDomainRegistryLogic.SquadsKey = "Squads"
_PersistenceDomainRegistryLogic.GameplayFactOutboxKey = "GameplayFactOutbox"
-- Metadata ports do not change job state, wallet or claim duplicate decisions.
function _CharacterMetaDomainLogic:NormalizeMeta(data)
    local changed = data.characterMeta == nil
    data.characterMeta = data.characterMeta or {retirementSnapshots = {}, retiredCareers = {}}
    return {meta = data.characterMeta, changed = changed}
end
function _CharacterMetaDomainLogic:ReconcileRetiredCareers(data, pendingData)
    return false -- Full archive normalization is outside this money/claim boundary.
end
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
function payloads()
    return {PendingJobs = pending.PayloadJson, Resources = resources.PayloadJson,
        Inventory = inventory.PayloadJson, Characters = characters.PayloadJson,
        Squads = squads.PayloadJson, GameplayFactOutbox = outbox.PayloadJson}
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
function fixture()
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
            level = _CharacterProgressionRepositoryLogic:GetMaxLevel(), pendingLevelUps = {count = 0},
            potential = 0, promotion = 0, ability = 0, runLockId = "", instructorId = "", retired = false},
        {characterId="reserve-1",retired=false}, {characterId="reserve-2",retired=false}, {characterId="reserve-3",retired=false}
    }}))
    outbox:RestorePayload("{}")
    saved, attempts, saveFails, stageFails, drainCalls = payloads(), 0, false, false, 0
    assert(app:StartRetirementMode(owner, starter.characterId, "", "CURRENCY", "start-retire").ok)
    assert(pending:GetData().lifecycle.jobs.JOB_1.state == "READY")
end
function claim(action) return app:ClaimLifecycleJob(owner, "JOB_1", action or "claim-original") end
function assertClaimedOnce()
    local job = pending:GetData().lifecycle.jobs.JOB_1
    assert(job.state == "CLAIMED")
    local reward = job.result.walletReward
    assert(reward.expedition_token > 0 and reward.low_ore > 0)
    for key, amount in pairs(reward) do
        if key ~= "schemaVersion" then assert(resources:GetData().wallet[key] == amount, "wallet repeated: " .. key) end
    end
    assert(characters:FindCharacter(starter.characterId) == nil)
    assert(squads:GetData().squads[1].memberIds[1] == "other-member")
    assert(inventory:GetData().equippedByCharacter[starter.characterId] == nil)
    assert(inventory:GetData().items.weapon.boundCharacterId == "")
    assert(pending:GetData().lifecycle.retirementRewardTotals.currencyClaims == 1)
end
function consumeResourceReceiptWindow()
    local receipt = "retirement-reward:JOB_1"
    assert(resources:GetData().appliedOps[receipt] == true)
    for index = 1, 32 do
        assert(app:StartLifecycleJob(owner, "SCOUT", "", "scout-start-" .. index).ok)
        local id = "JOB_" .. tostring(pending:GetData().lifecycle.nextSequence)
        assert(app:CancelLifecycleJob(owner, id, "scout-cancel-" .. index).ok)
    end
    assert(resources:GetData().appliedOps[receipt] == nil, "real FIFO did not evict reward receipt")
    assert(pending:GetData().lifecycle.jobs.JOB_1.state == "CLAIMED")
    assert(resources:GetData().wallet.scout_ticket == 3)
end
""")

import unittest

class RetirementClaimRetryRegression(unittest.TestCase):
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

if __name__ == "__main__":
    unittest.main(verbosity=2)
