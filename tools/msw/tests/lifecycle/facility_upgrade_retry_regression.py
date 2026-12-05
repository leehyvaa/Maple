"""Facility upgrade retries must preserve paid state across independently trimmed ledgers.
Actual SCOUT start/cancel and instructor assign/unassign mutate the respective ledgers.
Native JSON/entity/catalog/clock/snapshot/atomic storage are explicit local ports.
The save port runs authored owner-pin collection and applied-receipt trimming for Resources;
financial/byte-watermark preparation and native storage remain outside this fixture.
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
    "PlayerResourceComponent": {"CollectLedgerPinSet"},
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
        "AssignInstructor", "UnassignInstructor", "UpgradeFacility", "GetFacilityUpgradeCost", "GetFacilityUpgradePointCost",
        "GetFacilityUpgradeRequiredExpeditionLevel", "CancelJob"},
    "FacilityStateDomainLogic": {"CreateState", "NormalizeState", "UpgradeFacility", "GetFacilityUpgradeCost", "GetFacilityUpgradePointCost",
        "GetFacilityUpgradeRequiredExpeditionLevel", "ResolveFacilityUpgradeRow"},
    "FacilityStatePolicyLogic": None,
    "MonsterSkillCatalogLogic": {"Get"},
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
    "CharacterLifecycleCatalogLogic": {"EnsureLoaded", "GetProbabilityScale", "GetLifecycleRule"},
    "ResourceLedgerSupportLogic": {"Grant", "Spend", "CanAfford", "BuildOperationId", "FailWithMutated"},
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
g.policiesLimit = policies["CHARACTER_OPERATION_HISTORY_MAX"]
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
g._CharacterLifecycleCatalogLogic.LifecycleRule = lua.table_from({
    "probabilityScale": int(rule["probabilityScale"]),
    "promotionPotentialCap": int(rule["promotionPotentialCap"])})
# The current UoW write guard also reads the potential ceiling.
for field in ("InjuryOutcomes", "Promotions", "RetirementGrowthRule", "RetirementRewardRules"):
    g._CharacterLifecycleCatalogLogic[field] = lua.table()
g._CharacterLifecycleCatalogLogic.IsReady = True
lua.execute("""
app, pending, resources, inventory, characters = _FacilityJobApplicationLogic, _PendingJobComponent,
    _PlayerResourceComponent, _PlayerInventoryComponent, _CharacterDataComponent
coordinator = {_T = {}, WriteInProgress = false, MarkDomainDirty = function() end}
manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
    BuildClientSnapshotJson = function() return "{}" end}
core = {Level = 99, GetExpeditionProgression = function(self) return {level = self.Level} end}
components = {["script.PlayerCoreDataComponent"] = core, ["script.PendingJobComponent"] = pending, ["script.PlayerResourceComponent"] = resources,
    ["script.PlayerInventoryComponent"] = inventory, ["script.CharacterDataComponent"] = characters,
    ["script.PlayerDBManagerComponent"] = manager, ["script.PlayerSaveCoordinatorComponent"] = coordinator}
owner = {GetComponent = function(self, name) return components[name] end}
for _, component in pairs(components) do if component ~= core then component.Entity = owner end end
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
    if selected.Resources then
        local data=resources:CreateWorkingCopy()
        local pins=resources:CollectLedgerPinSet(data,nil,pending:GetData())
        local trimmed=_PlayerResourceSupportLogic:SupportNormalizeAppliedLedger(data,pins)
        assert(trimmed.ok)
        if trimmed.changed then resources:ReplaceData(data) end
    end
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
    state.retirementContributions.totalPoints = 1000
    core.Level = 99
    state.instructors.INSTRUCTOR_1 = {instructorId = "INSTRUCTOR_1", assignedCharacterId = "",
        tendency = "BALANCED", tendencyResolved = true}
    pending:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1,
        jobs = {schemaVersion = 1}, lifecycle = state}))
    resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, gold = 100000000,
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
    local gold = resources:GetData().gold
    local result = upgrade(facility, action)
    assert(result.ok, result.code)
    assert(pending:GetData().lifecycle.facilities[facility] == from + 1)
    for key, value in pairs(costs) do
        -- Facility upgrades charge gold (scalar) plus wallet ores, never expedition tokens.
        assert(key ~= "expedition_token", "facility upgrade must not charge expedition tokens")
        if key == "gold" then
            assert(resources:GetData().gold == gold - value, "upgrade gold cost omitted")
        else
            assert(resources:GetData().wallet[key] == wallet[key] - value, "upgrade cost omitted: " .. key)
        end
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

    def test_new_lifecycle_receipts_publish_retention_order_with_the_transition(self):
        for operation in ("SCOUT", "scout", "clinic"):
            with self.subTest(operation=operation):
                lua.execute(f"""
                    fixture()
                    local action = 'new-receipt'
                    local result
                    if '{operation}' == 'SCOUT' then
                        result = app:StartLifecycleJob(owner, 'SCOUT', '1', action)
                    else
                        result = upgrade('{operation}', action)
                    end
                    assert(result.ok, result.code)
                    local state = pending:GetData().lifecycle
                    assert(state.appliedOps[action] == true)
                    assert(state.appliedOpOrder[#state.appliedOpOrder] == action,
                        'receipt transition omitted its retention order')
                    local before, count = payloads(), attempts
                    if '{operation}' == 'SCOUT' then
                        result = app:StartLifecycleJob(owner, 'SCOUT', '1', action)
                    else
                        result = upgrade('{operation}', action)
                    end
                    assert(result.ok)
                    assertUnchanged(before)
                    assert(attempts == count)
                    -- Retained history and receipt/order invariants survive a logical reconnect.
                    pending:Hydrate(pending.PayloadJson)
                    local restored = pending:GetData().lifecycle
                    assert(restored.appliedOps[action] == true)
                    assert(restored.appliedOpOrder[#restored.appliedOpOrder] == action)
                """)

    def test_stale_job_sequence_cannot_overwrite_retained_work_or_rewards(self):
        g.sameLogicalJobJson = lambda left, right: json.loads(left) == json.loads(right)
        lua.execute('''
            for _,counter in ipairs({'ABSENT',0,1,20}) do
                fixture()
                local data=pending:CreateWorkingCopy()
                if counter=='ABSENT' then data.lifecycle.nextSequence=nil else data.lifecycle.nextSequence=counter end
                data.lifecycle.jobs.JOB_1={jobId='JOB_1',kind='HEAL_HEAVY',characterId='old-hero',state='READY',
                    clinicSlotIndex=1,startedAtUtcMs=10,completeAtUtcMs=20,seed=7,
                    costSnapshot={schemaVersion=1,MAT_OLD=3},refundRate=0,claimOperationId='',cancelOperationId='',
                    unknownHeldReward={owned=41}}
                data.lifecycle.jobs.JOB_9={jobId='JOB_9',kind='HEAL_HEAVY',characterId='old-other',state='CLAIMED',
                    clinicSlotIndex=2,startedAtUtcMs=10,completeAtUtcMs=20,seed=9,
                    costSnapshot={schemaVersion=1},refundRate=0,claimOperationId='claim-old',cancelOperationId='',
                    result={claimedOwned=23}}
                data.lifecycle.appliedOps['old-paid-work']=true
                pending:ReplaceData(data)
                local held=_HttpService:JSONEncode(pending:GetData().lifecycle.jobs.JOB_1)
                local claimed=_HttpService:JSONEncode(pending:GetData().lifecycle.jobs.JOB_9)
                local result=app:StartLifecycleJob(owner,'SCOUT','1','new-after-old')
                assert(result.ok,result.code)
                local state=pending:GetData().lifecycle
                assert(state.jobs.JOB_1.kind=='HEAL_HEAVY' and state.jobs.JOB_1.unknownHeldReward.owned==41)
                assert(sameLogicalJobJson(_HttpService:JSONEncode(state.jobs.JOB_1),held), 'new allocation overwrote held work')
                assert(sameLogicalJobJson(_HttpService:JSONEncode(state.jobs.JOB_9),claimed), 'new allocation overwrote reward history')
                assert(state.appliedOps['old-paid-work']==true)
                local expected=counter==20 and 21 or 10
                assert(state.nextSequence==expected and state.jobs['JOB_'..expected].kind=='SCOUT')
                pending:Hydrate(pending.PayloadJson)
                assert(pending:GetData().lifecycle.nextSequence==expected)
            end
        ''')

    def test_exhausted_exact_job_sequence_refuses_start_before_any_charge(self):
        lua.execute('''
            local data=pending:CreateWorkingCopy()
            data.lifecycle.nextSequence=9007199254740991
            pending:ReplaceData(data)
            local before,count=payloads(),attempts
            local result=app:StartLifecycleJob(owner,'SCOUT','1','exhausted-counter')
            assert(not result.ok and result.code=='LIFECYCLE_SEQUENCE_EXHAUSTED')
            assertUnchanged(before)
            assert(attempts==count)
        ''')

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
            data.gold = 0
            resources:ReplaceData(data)
            saved = payloads()
            local result = upgrade("scout", "poor-upgrade")
            assert(not result.ok and result.code == "GOLD_LOW", tostring(result.code))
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

    def test_upgrade_quotes_share_facility_level_and_content_boundaries(self):
        lua.execute("""
            local domain = _FacilityStateDomainLogic
            local before = payloads()
            for _, facility in ipairs({"academy", "unknown", "", "SCOUT"}) do
                assert(domain:GetFacilityUpgradeCost(facility, 1) == nil,
                    "unsupported facility received a wallet quote: " .. facility)
                assert(domain:GetFacilityUpgradePointCost(facility, 1) == nil)
                assert(domain:GetFacilityUpgradeRequiredExpeditionLevel(facility, 1) == nil)
            end
            local maximum = _CharacterProgressionRepositoryLogic:GetLifecycleFacilityCount()
            for _, facility in ipairs({"scout", "clinic"}) do
                for _, level in ipairs({0, maximum, maximum + 1}) do
                    assert(domain:GetFacilityUpgradeCost(facility, level) == nil)
                    assert(domain:GetFacilityUpgradePointCost(facility, level) == nil)
                    assert(domain:GetFacilityUpgradeRequiredExpeditionLevel(facility, level) == nil)
                end
                for level = 1, maximum - 1 do
                    local row = _CharacterProgressionRepositoryLogic:GetLifecycleFacility(level)
                    local costs = domain:GetFacilityUpgradeCost(facility, level)
                    local scale = _CharacterLifecycleCatalogLogic:GetProbabilityScale()
                    local multiplier = facility == "clinic" and row.clinicUpgradeCostBp or scale
                    assert(costs.gold == row.upgradeGold)
                    assert(costs.low_ore == math.ceil(row.upgradeLowOre * multiplier / scale))
                    assert(costs.high_ore == math.ceil(row.upgradeHighOre * multiplier / scale))
                    assert(costs.rare_resource == math.ceil(row.upgradeRareResource * multiplier / scale))
                    assert(domain:GetFacilityUpgradePointCost(facility, level) == row.facilityPointCost)
                    assert(domain:GetFacilityUpgradeRequiredExpeditionLevel(facility, level)
                        == row.requiredExpeditionLevel)
                end
            end
            assertUnchanged(before)
            assert(attempts == 0, "quotes must not reach storage")
        """)

    def test_upgrade_quotes_refuse_unready_or_missing_catalog_rows(self):
        domain = g._FacilityStateDomainLogic
        original_ready, original_row = repo.EnsureLoaded, repo.GetLifecycleFacility
        try:
            for boundary in ("unready", "missing-row"):
                with self.subTest(boundary=boundary):
                    repo.EnsureLoaded = lua.eval("function() return " + ("false" if boundary == "unready" else "true") + " end")
                    repo.GetLifecycleFacility = lua.eval("function() return nil end")
                    for facility in ("scout", "clinic"):
                        self.assertIsNone(domain.GetFacilityUpgradeCost(domain, facility, 1))
                        self.assertIsNone(domain.GetFacilityUpgradePointCost(domain, facility, 1))
                        self.assertIsNone(domain.GetFacilityUpgradeRequiredExpeditionLevel(domain, facility, 1))
                    lua.execute("assert(attempts == 0); assertUnchanged(saved)")
        finally:
            repo.EnsureLoaded, repo.GetLifecycleFacility = original_ready, original_row

    def test_unready_instructor_roster_preserves_all_payloads_and_backfill(self):
        original_draft = g.characters.CreateWorkingCopy
        try:
            for operation in ("ASSIGN", "UNASSIGN", "START"):
                with self.subTest(operation=operation):
                    lua.execute("""
                        fixture()
                        local data=pending:CreateWorkingCopy()
                        data.lifecycle.schemaVersion=4
                        data.lifecycle.retirementRewardTotals=nil
                        pending:ReplaceData(data)
                        saved=payloads()
                    """)
                    g.characters.CreateWorkingCopy = lua.eval("function() return nil end")
                    g.instructorOperation = operation
                    lua.execute("""
                        local result
                        if instructorOperation=='ASSIGN' then
                            result=app:AssignInstructor(owner,'INSTRUCTOR_1',starter.characterId,'unready-change')
                        elseif instructorOperation=='START' then
                            result=app:StartLifecycleJob(owner,'SCOUT','1','unready-change')
                        else
                            result=app:UnassignInstructor(owner,starter.characterId,'unready-change')
                        end
                        assert(not result.ok and result.code=='LOAD_NOT_READY')
                        assertUnchanged(saved)
                        assert(attempts==0)
                    """)
        finally:
            g.characters.CreateWorkingCopy = original_draft

    def test_scout_rule_unavailability_rejects_before_charge_and_restores_legacy_backfill(self):
        original_ready, original_row, original_job = repo.EnsureLoaded, repo.GetLifecycleFacility, repo.GetLifecycleJob
        try:
            for boundary in ("unready", "missing-facility", "missing-job"):
                with self.subTest(boundary=boundary):
                    lua.execute("""
                        fixture()
                        local data=pending:CreateWorkingCopy()
                        data.lifecycle.schemaVersion=4
                        data.lifecycle.retirementRewardTotals=nil
                        pending:ReplaceData(data)
                        saved=payloads()
                    """)
                    repo.EnsureLoaded = lua.eval("function() return " + ("false" if boundary == "unready" else "true") + " end")
                    repo.GetLifecycleFacility = lua.eval("function() return nil end") if boundary == "missing-facility" else original_row
                    repo.GetLifecycleJob = lua.eval("function() return nil end") if boundary == "missing-job" else original_job
                    lua.execute("""
                        local rule=_FacilityJobDomainLogic:GetJobRuleForState('SCOUT',copy(pending:GetData().lifecycle),nil)
                        assert(rule==nil, 'unavailable scout rule produced a quote')
                        local result=app:StartLifecycleJob(owner,'SCOUT','1','unavailable-rule')
                        assert(not result.ok and result.code=='JOB_KIND_INVALID')
                        assertUnchanged(saved)
                        assert(attempts==0)
                    """)
        finally:
            repo.EnsureLoaded, repo.GetLifecycleFacility, repo.GetLifecycleJob = original_ready, original_row, original_job

    def test_instructor_assignment_and_release_share_atomic_restore_and_replay(self):
        lua.execute("""
            local function links(expected)
                local state=pending:GetData().lifecycle
                local character=characters:GetData().characters[1]
                assert(state.instructors.INSTRUCTOR_1.assignedCharacterId==(expected and starter.characterId or ''))
                assert(state.assignments[starter.characterId]==(expected and 'INSTRUCTOR_1' or nil))
                assert(character.instructorId==(expected and 'INSTRUCTOR_1' or ''))
            end
            local before=payloads()
            saveFails=true
            local failed=app:AssignInstructor(owner,'INSTRUCTOR_1',starter.characterId,'assign-original')
            assert(not failed.ok and failed.code=='SAVE_FAILED')
            assertUnchanged(before);links(false)
            saveFails=false
            assert(app:AssignInstructor(owner,'INSTRUCTOR_1',starter.characterId,'assign-original').ok)
            links(true)
            local assigned=payloads()
            local attemptsBefore=attempts
            assert(app:AssignInstructor(owner,'INSTRUCTOR_1',starter.characterId,'assign-original').ok)
            assertUnchanged(assigned);assert(attempts==attemptsBefore)
            saveFails=true
            failed=app:UnassignInstructor(owner,starter.characterId,'unassign-original')
            assert(not failed.ok and failed.code=='SAVE_FAILED')
            assertUnchanged(assigned);links(true)
            saveFails=false
            assert(app:UnassignInstructor(owner,starter.characterId,'unassign-original').ok)
            links(false)
            local released=payloads()
            attemptsBefore=attempts
            assert(app:UnassignInstructor(owner,starter.characterId,'unassign-original').ok)
            assertUnchanged(released);assert(attempts==attemptsBefore)
            assert(released.Resources==before.Resources and released.Inventory==before.Inventory)
        """)

    def test_facility_points_start_at_level_five_and_roll_back_together(self):
        lua.execute("""
            local function setLevel(facility, level, points, token)
                local data = pending:CreateWorkingCopy()
                data.lifecycle.facilities[facility] = level
                data.lifecycle.retirementContributions.totalPoints = points
                pending:ReplaceData(data)
                local resourcesData = resources:CreateWorkingCopy()
                resourcesData.gold = token * 1000
                resources:ReplaceData(resourcesData)
                saved = payloads()
            end
            for _, facility in ipairs({"scout", "clinic"}) do
                setLevel(facility, 4, 40, 100000)
                local before = pending:GetData().lifecycle.retirementContributions.totalPoints
                paidUpgrade(facility, facility .. "-free-points")
                assert(pending:GetData().lifecycle.retirementContributions.totalPoints == before)
                setLevel(facility, 5, 39, 100000)
                local short = upgrade(facility, facility .. "-short")
                assert(not short.ok and short.code == "FACILITY_POINTS_LOW", tostring(short.code))
                assert(pending:GetData().lifecycle.facilities[facility] == 5)
                assert(pending:GetData().lifecycle.retirementContributions.totalPoints == 39)
                setLevel(facility, 5, 40, 0)
                local poor = upgrade(facility, facility .. "-poor-wallet")
                assert(not poor.ok and poor.code == "GOLD_LOW", tostring(poor.code))
                assert(pending:GetData().lifecycle.facilities[facility] == 5)
                assert(pending:GetData().lifecycle.retirementContributions.totalPoints == 40)
                setLevel(facility, 5, 40, 100000)
                paidUpgrade(facility, facility .. "-paid-points")
                assert(pending:GetData().lifecycle.facilities[facility] == 6)
                assert(pending:GetData().lifecycle.retirementContributions.totalPoints == 0)
            end
            assert(_FacilityLogic:GetFacilityUpgradePointCost("scout", 5) == 40)
            assert(_FacilityLogic:GetFacilityUpgradePointCost("clinic", 6) == 65)
            assert(_FacilityLogic:GetFacilityUpgradePointCost("scout", 9) == 170)
            assert(_FacilityLogic:GetFacilityUpgradePointCost("scout", 10) == nil)
            assert(_CharacterProgressionRepositoryLogic:GetLifecycleFacility(1).facilityPointCost == 0)
        """)

    def test_expiring_oldest_receipt_cannot_bypass_expedition_level_gate(self):
        for facility in ("scout", "clinic"):
            for level in (5, 6):
                with self.subTest(facility=facility, level=level):
                    lua.execute(f"""
                        fixture()
                        local data = pending:CreateWorkingCopy()
                        data.lifecycle.facilities["{facility}"] = {level - 1}
                        pending:ReplaceData(data)
                        saved = payloads()
                        paidUpgrade("{facility}", "oldest-upgrade")
                        instructorCycles(64)
                        local raw = pending:GetData().lifecycle
                        local count = 0
                        for id in pairs(raw.appliedOps) do
                            if id ~= "schemaVersion" then count = count + 1 end
                        end
                        assert(count == policiesLimit + 1)
                        assert(raw.appliedOps["oldest-upgrade"] == true)
                        local normalized = _FacilityLogic:NormalizeState(copy(raw))
                        assert(normalized.appliedOps["oldest-upgrade"] == nil)
                        local required = _FacilityLogic:GetFacilityUpgradeRequiredExpeditionLevel("{facility}", {level})
                        core.Level = required - 1
                        local before, beforeAttempts = payloads(), attempts
                        local rejected = upgrade("{facility}", "oldest-upgrade")
                        assert(not rejected.ok and rejected.code == "EXPEDITION_LEVEL_LOW", tostring(rejected.code))
                        assertUnchanged(before)
                        assert(attempts == beforeAttempts, "rejected upgrade reached storage")
                        core.Level = required
                        paidUpgrade("{facility}", "oldest-upgrade")
                        local after = payloads()
                        core.Level = 1
                        assert(upgrade("{facility}", "oldest-upgrade").ok)
                        assertUnchanged(after)
                    """)

    def test_expiring_receipt_upgrade_save_failure_restores_raw_state(self):
        lua.execute("""
            fixture()
            local data = pending:CreateWorkingCopy()
            data.lifecycle.facilities.scout = 4
            pending:ReplaceData(data)
            saved = payloads()
            paidUpgrade("scout", "oldest-upgrade")
            instructorCycles(64)
            core.Level = 10
            local before = payloads()
            saveFails = true
            local failed = upgrade("scout", "oldest-upgrade")
            assert(not failed.ok and failed.code == "SAVE_FAILED", tostring(failed.code))
            assertUnchanged(before)
            assert(pending:GetData().lifecycle.appliedOps["oldest-upgrade"] == true)
            for key, value in pairs(saved) do assert(value == before[key]) end
            saveFails = false
            paidUpgrade("scout", "oldest-upgrade")
        """)

    def test_expedition_level_gates_upgrades_past_level_five(self):
        lua.execute("""
            local function setLevel(facility, level)
                local data = pending:CreateWorkingCopy()
                data.lifecycle.facilities[facility] = level
                pending:ReplaceData(data)
                saved = payloads()
            end
            assert(_FacilityLogic:GetFacilityUpgradeRequiredExpeditionLevel("scout", 4) == 0)
            assert(_FacilityLogic:GetFacilityUpgradeRequiredExpeditionLevel("clinic", 5) == 10)
            assert(_FacilityLogic:GetFacilityUpgradeRequiredExpeditionLevel("scout", 6) == 20)
            assert(_FacilityLogic:GetFacilityUpgradeRequiredExpeditionLevel("clinic", 7) == 30)
            assert(_FacilityLogic:GetFacilityUpgradeRequiredExpeditionLevel("scout", 8) == 40)
            assert(_FacilityLogic:GetFacilityUpgradeRequiredExpeditionLevel("scout", 9) == 50)
            for _, facility in ipairs({"scout", "clinic"}) do
                core.Level = 1
                setLevel(facility, 4)
                paidUpgrade(facility, facility .. "-ungated")
                core.Level = 9
                local before = payloads()
                local low = upgrade(facility, facility .. "-low")
                assert(not low.ok and low.code == "EXPEDITION_LEVEL_LOW", tostring(low.code))
                assertUnchanged(before)
                core.Level = 10
                paidUpgrade(facility, facility .. "-gate-ok")
                core.Level = 1
                assert(upgrade(facility, facility .. "-gate-ok").ok, "applied upgrade replay must pass the gate")
                assert(pending:GetData().lifecycle.facilities[facility] == 6)
                core.Level = 19
                local mid = upgrade(facility, facility .. "-mid-low")
                assert(not mid.ok and mid.code == "EXPEDITION_LEVEL_LOW", tostring(mid.code))
                core.Level = 20
                paidUpgrade(facility, facility .. "-mid-ok")
                core.Level = 49
                setLevel(facility, 9)
                local top = upgrade(facility, facility .. "-top-low")
                assert(not top.ok and top.code == "EXPEDITION_LEVEL_LOW", tostring(top.code))
                core.Level = 50
                paidUpgrade(facility, facility .. "-top-ok")
                assert(pending:GetData().lifecycle.facilities[facility] == 10)
            end
        """)

if __name__ == "__main__":
    unittest.main(verbosity=2)
