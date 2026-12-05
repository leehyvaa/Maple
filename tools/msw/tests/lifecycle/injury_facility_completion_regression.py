"""Facility treatment admission against actual PendingJobs ownership.

Runs authored facility application/support/domain, character normalization,
pending ownership, resource ledger, payload and UoW methods. Catalog hydration,
Entity, JSON and atomic storage are local ports. A pre-existing auto CLAIMABLE
input represents the source-reviewed failed immediate-settlement boundary;
this test does not simulate native archive failure, RPC scheduling or Maker.
"""
from pathlib import Path
import csv
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness
sys.path.insert(0, str(ROOT / "tools/msw/tests/economy"))
from inventory_dismantle_regression import catalog_rows


class InjuryFacilityCompletionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name, methods in {
            "FacilityJobApplicationLogic": {"StartLifecycleJob", "FinalizeUnitOfWork", "SnapshotResult", "Result", "ClaimLifecycleJob", "InstantCompleteClinicJob", "ClaimLifecycleJobMode"},
            "PendingJobComponent": {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy",
                                   "EnsureLifecycle", "HasActiveJobForCharacter", "StartLifecycleJob", "ClaimLifecycleJob"},
            "PendingJobSupportLogic": {"SupportStartLifecycleJob", "SupportBuildCharacterMap", "SupportClaimLifecycleJob", "SupportCommitCharacterMap"},
            "FacilityLogic": {"CreateState", "NormalizeState", "GetJobRuleForState", "StartJob", "ClaimJob", "CancelJob"},
            "FacilityJobDomainLogic": {"GetMinimumActiveRoster", "GetJobRule", "GetJobRuleForState", "StartJob", "StartJob_ValidateCharacter",
                "StartJob_ValidateKindRequirements", "RefreshJob", "ClaimJob", "CancelJob", "GetClinicInstantGoldCost", "GetClinicInstantGoldCostForLevel", "PrepareClinicInstantCompletion", "CountActiveMembers", "ClaimJob_HandleRetire"},
            "FacilityStatePolicyLogic": None,
            "ClinicSlotPolicyLogic": {"GetOpenSlotCount", "FirstFree", "BuildSlots"},
            "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
            "FacilityTrainingPolicyLogic": {"NormalizeCharacter", "ResolveClinicJobRule"},
            "CharacterDomainLogic": None,
            "CharacterDataComponent": {"GetMinimumActiveRoster", "Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy",
                                       "FindCharacter", "GetEligibility", "RemoveForMarket"},
            "PlayerInventoryComponent": {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy",
                                         "SpendStackablesOnce", "AddStackablesOnce"},
            "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
                "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog", "GetMaxLevel"},
            "CharacterLifecycleCatalogLogic": {"EnsureLoaded", "GetProbabilityScale", "GetLifecycleRule", "GetMaxPromotion", "GetLevelCap", "CopyValue"},
            "SkillGrowthRuleCatalogLogic": {"EnsureLoaded", "GetMasteryMaxLevel", "GetUnlockedSlotCount", "GetMaximumSlotCount",
                "GetMaximumPowerScoreLevel", "ParseSkillPowerScoreData"},
            "SkillSelectionPolicyLogic": {"MigratePendingLevelUpSkills"},
            "UniqueSkillEvolutionCatalogLogic": {"EnsureLoaded", "GetOwned", "Get", "GetIds", "GetGenerationIds", "GetUnlockedLevel", "GetEquipped", "NormalizeSelection", 'GetSkillIds', 'GetGenerationIdsForStage', 'RollGeneralUniqueSkill', 'GetUnlockedSkills', 'ValidateOwnership', 'GrantPromotionSkill'},
            "SkillCompatibilityCatalogLogic": None,
            "MonsterSkillCatalogLogic": {"EnsureLoaded", "ParseSkillIdentity", "GetOwned", "Get", "ValidateV2"},
            "CharacterGenerationCatalogLogic": {"EnsureLoaded", "GetRuleInteger", "GetRosterBaseCapacity", "GetRosterMaxExtraSlots", "StableHash"},
            "CombatSkillCatalogLogic": {"EnsureLoaded", "SelectUniqueSkillId"},
            "ResourceLedgerCatalogLogic": None,
            "ResourceLedgerDomainLogic": None,
            "ResourceLedgerSupportLogic": None,
            "DeterministicRandomLogic": {"LegacyFacilityJobSeedV1", "Djb2HashFromSeedV1", "Djb2HashV1", "LegacyCharacterHashV1"},
        }.items():
            self.h.load_class(name, methods)
        self.lua = self.h.lua
        g = self.lua.globals()

        def dataset(name):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(encoding="utf-8-sig", newline="") as source:
                rows = list(csv.DictReader(source))
            return self.lua.table_from({
                "GetRowCount": lambda _: len(rows),
                "GetCell": lambda _, i, column: rows[i - 1].get(column, ""),
            })

        repo = g._CharacterProgressionRepositoryLogic
        assert repo.LoadLifecycleFacilityCatalog(repo, dataset("LifecycleFacilityData.csv"),
                                                 dataset("LifecycleJobData.csv"))
        repo.IsReady = True
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/LevelGrowthData.csv").open(encoding="utf-8-sig") as f:
            repo.MaxLevel = max(int(r["level"]) for r in csv.DictReader(f))
        repo.GrowthPolicies, repo.GrowthPolicyOrder = self.lua.table(), self.lua.table()
        growth = g._SkillGrowthRuleCatalogLogic
        growth.SystemRules = self.lua.table_from({
            row["ruleId"]: float(row["numberValue"]) for row in catalog_rows("SkillSystemRuleData.csv")
            if row["numberValue"]})
        growth.SlotUnlocks = self.lua.table_from([
            {"minPromotion": int(row["minPromotion"]), "slotCount": int(row["slotCount"])}
            for row in catalog_rows("SkillSlotUnlockData.csv")], recursive=True)
        # Treatment admission normalizes the character against the authored skill ceiling.
        power = growth.ParseSkillPowerScoreData(growth, dataset("SkillPowerScoreData.csv"), growth.SystemRules)
        assert power and power.powerScores is not None
        growth.PowerScores = power.powerScores
        growth.IsReady = True
        generation = g._CharacterGenerationCatalogLogic
        generation.Rules = self.lua.table_from({
            row["ruleId"]: int(row["numberValue"])
            for row in catalog_rows("CharacterGenerationRuleData.csv")})
        generation.IsReady = True
        catalog_data = {
            "UniqueSkillEvolutionData": dataset("UniqueSkillEvolutionData.csv"),
            "PromotionProgressionData": dataset("PromotionProgressionData.csv"),
            "DataSetManifestData": dataset("DataSetManifestData.csv"),
            "MonsterSkillData": dataset("MonsterSkillData.csv"),
            "MonsterFullData": dataset("MonsterFullData.csv"),
            "SkillCompatibilityData": dataset("SkillCompatibilityData.csv"),
            "SkillLegacyPoolData": dataset("SkillLegacyPoolData.csv"),
        }
        g._DataService = self.lua.table_from({
            "GetTable": lambda _, name: catalog_data.get(name)})
        unique = g._UniqueSkillEvolutionCatalogLogic
        assert unique.EnsureLoaded(unique)
        compatibility = g._SkillCompatibilityCatalogLogic
        assert compatibility.EnsureLoaded(compatibility)
        monster = g._MonsterSkillCatalogLogic
        monster.IsServer = lambda _: True
        assert monster.EnsureLoaded(monster)
        # Legacy fixture ids now follow the authored migration path, whose selection pool is the
        # validated unique-evolution catalog above. No combat-effect catalog state is needed here.
        g._CombatSkillCatalogLogic.IsReady = True
        lifecycle = g._CharacterLifecycleCatalogLogic
        lifecycle.LifecycleRule = self.lua.table_from({
            k: int(v) for k, v in catalog_rows("CharacterLifecycleRuleData.csv")[0].items()
            if k not in ("ruleSetId", "enabled")})
        lifecycle.IsReady = True
        lifecycle.MaxPromotion = max(int(r["promotion"]) for r in catalog_rows("PromotionProgressionData.csv"))
        # These catalogs are not queried by treatment; satisfy hydrated readiness only.
        for field in ("InjuryOutcomes", "Promotions", "RetirementGrowthRule", "RetirementRewardRules"):
            lifecycle[field] = self.lua.table()
        ledger = g._ResourceLedgerCatalogLogic
        entries = {row["itemId"]: {"store": row["store"]}
                   for row in catalog_rows("ResourceLedgerData.csv") if row["enabled"] == "true"}
        ledger.EntriesById = self.lua.table_from(entries, recursive=True)
        ledger.OrderedIds, ledger.IdsByStore, ledger.IsReady = self.lua.table_from(list(entries)), self.lua.table(), True
        policies = {row["policyKey"]: int(row["numberValue"])
                    for row in catalog_rows("PersistenceRuntimePolicyData.csv") if row["valueType"] == "INTEGER"}
        g._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
        self.lua.execute("""
            _MasterDataValueLogic.Count = function(self, entries)
                local count = 0
                for _ in pairs(entries or {}) do count = count + 1 end
                return count
            end
            app, pending, characters = _FacilityJobApplicationLogic, _PendingJobComponent, _CharacterDataComponent
            resources, inventory = _PlayerResourceComponent, _PlayerInventoryComponent
            coordinator = {_T = {}, WriteInProgress = false, MarkDomainDirty = function() end}
            manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
                BuildClientSnapshotJson = function() return "{}" end}
            owner = {GetComponent = function(self, name)
                if name == "script.PendingJobComponent" then return pending end
                if name == "script.CharacterDataComponent" then return characters end
                if name == "script.PlayerResourceComponent" then return resources end
                if name == "script.PlayerInventoryComponent" then return inventory end
                if name == "script.PlayerDBManagerComponent" then return manager end
                if name == "script.PlayerSaveCoordinatorComponent" then return coordinator end
            end}
            pending.Entity, characters.Entity, resources.Entity, inventory.Entity = owner, owner, owner, owner
            function payloads()
                return {PendingJobs = pending.PayloadJson, Characters = characters.PayloadJson,
                        Resources = resources.PayloadJson, Inventory = inventory.PayloadJson}
            end
            function assertUnchanged(before)
                for k, value in pairs(payloads()) do assert(value == before[k], k .. " changed") end
            end
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                if saveFails then return false end
                for _, key in ipairs(keys) do
                    local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor(key)
                    saved[key] = owner:GetComponent(descriptor.componentType).PayloadJson
                end
                return true
            end
            function fixture(severity, autoState, autoMember)
                selectedSeverity = severity
                local data = {schemaVersion = 1, dataVersion = 7, jobs = {schemaVersion = 1},
                    lifecycle = _FacilityStatePolicyLogic:CreateState()}
                if autoState ~= "" then
                    data.jobs["AUTO:squad-1"] = {jobId = "auto-existing", jobType = "AUTO_EXPLORATION",
                        state = autoState, snapshot = {memberIds = {autoMember or "hero"}},
                        result = {status = autoState == "SETTLEMENT" and "COMPLETE" or "PENDING"}}
                end
                pending:Hydrate(_HttpService:JSONEncode(data))
                characters:Hydrate(_HttpService:JSONEncode({schemaVersion = 2, dataVersion = 4,
                    characters = {{characterId = "hero", runLockId = "", retired = false,
                        level = 1, promotion = 0, potential = 20, uniqueSkillId = "unique_v2_vitality_s1",
                        uniqueSkillLevel = 1, uniqueSkillsByStage = {stage1 = "unique_v2_vitality_s1"},
                        equippedUniqueSkillId = "unique_v2_vitality_s1",
                        injury = {severity = severity, healCompleteAtUtcMs = 0},
                        pendingLevelUps = {count = 0, offersById = {schemaVersion = 1}}}}}))
                resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 2,
                    gold = 0, wallet = {schemaVersion = 1, expedition_token = 1000, low_ore = 10, high_ore = 10},
                    appliedOps = {schemaVersion = 1}}))
                inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 3, capacity = 60,
                    items = {schemaVersion = 1}, stackables = {schemaVersion = 1},
                    appliedOps = {schemaVersion = 1}}))
                saveAttempts, saveFails, saved = 0, false, payloads()
            end
            function start(action)
                return app:StartLifecycleJob(owner, "HEAL_" .. selectedSeverity, "hero", action or "heal-start-one")
            end
            function healJob()
                return pending:GetData().lifecycle.jobs.JOB_1
            end
            function assertOneCharge()
                local rule = _CharacterProgressionRepositoryLogic:GetLifecycleJob("HEAL_" .. selectedSeverity)
                local wallet = resources:GetData().wallet
                assert(wallet.expedition_token == 1000)
                assert(resources:GetData().gold == 0)
                assert(rule.durationMs == 7200000 and rule.goldCost == 0)
                assert(wallet.low_ore == 10 - (rule.costs.low_ore or 0))
                assert(wallet.high_ore == 10 - (rule.costs.high_ore or 0))
                assert(healJob() ~= nil and healJob().characterId == "hero")
                assert(pending:GetData().lifecycle.nextSequence == 1)
            end
        """)

    def test_active_auto_member_cannot_start_treatment_or_spend(self):
        for severity in ("LIGHT", "HEAVY"):
            for state in ("CLAIMABLE", "SIMULATING", "RUNNING", "READY", "DISPATCHED"):
                with self.subTest(severity=severity, state=state):
                    self.lua.globals().severity, self.lua.globals().autoState = severity, state
                    self.lua.execute("""
                        fixture(severity, autoState)
                        assert(pending:HasActiveJobForCharacter("hero"))
                        local before = payloads()
                        local result = start()
                        assert(not result.ok and result.code == "CHARACTER_BUSY",
                            "active auto member accepted: " .. tostring(result.code))
                        assertUnchanged(before)
                        assert(saveAttempts == 0 and healJob() == nil)
                    """)

    def test_normal_treatment_is_free_and_start_id_stays_idempotent(self):
        for severity in ("HEAVY",):
            with self.subTest(severity=severity):
                self.lua.globals().severity = severity
                self.lua.execute("""
                    fixture(severity, "")
                    assert(start().ok)
                    assertOneCharge()
                    local before = payloads()
                    assert(start().ok)
                    assertUnchanged(before)
                    assert(saveAttempts == 1)
                    local result = start("different-heal-id")
                    assert(not result.ok and result.code == "CHARACTER_BUSY")
                    assertUnchanged(before)
                """)

    def test_other_members_and_terminal_auto_do_not_block_treatment(self):
        for state, member in (("CLAIMABLE", "other"), ("SETTLEMENT", "hero"), ("COMPLETED", "hero"), ("CANCELLED", "hero")):
            with self.subTest(state=state, member=member):
                self.lua.globals().autoState, self.lua.globals().autoMember = state, member
                self.lua.execute("""
                    fixture("HEAVY", autoState, autoMember)
                    assert(not pending:HasActiveJobForCharacter("hero"))
                    assert(start().ok)
                    assertOneCharge()
                    assert(saveAttempts == 1)
                """)

    def test_prewrite_rejection_keeps_job_and_costs_retryable(self):
        self.lua.execute("""
            fixture("HEAVY", "")
            local before = payloads()
            saveFails = true
            assert(start().code == "SAVE_FAILED")
            assertUnchanged(before)
            saveFails = false
            assert(start().ok)
            assertOneCharge()
            assert(saveAttempts == 2)
        """)

    def test_remaining_treatment_blocks_dispatch_after_external_remedy_state_change(self):
        self.lua.execute("""
            fixture("HEAVY", "")
            assert(start().ok)
            -- Input after separately reviewed UseInjuryRemedy: only Characters injury changes.
            local characterData = characters:CreateWorkingCopy()
            characterData.characters[1].injury = {severity = "NONE", healCompleteAtUtcMs = 0}
            characters:ReplaceData(characterData)
            assert(characters:GetEligibility("hero", pending).code == "CHARACTER_JOB_LOCKED")
            local data = pending:CreateWorkingCopy()
            data.lifecycle.jobs.JOB_1.state = "READY"
            pending:ReplaceData(data)
            assert(characters:GetEligibility("hero", pending).code == "CHARACTER_JOB_LOCKED")
        """)

    def test_cancelled_or_claimed_old_job_does_not_clear_later_injury(self):
        for terminal in ("CANCELLED", "CLAIMED"):
            with self.subTest(terminal=terminal):
                self.lua.globals().terminal = terminal
                self.lua.execute("""
                    fixture("HEAVY", "")
                    assert(start().ok)
                    local lifecycle = pending:EnsureLifecycle()
                    local member = characters:CreateWorkingCopy().characters[1]
                    local byId = {hero = member}
                    local job = lifecycle.jobs.JOB_1
                    if terminal == "CANCELLED" then
                        assert(_FacilityJobDomainLogic:CancelJob(lifecycle, "JOB_1", "cancel-one").ok)
                    else
                        assert(_FacilityJobDomainLogic:ClaimJob(lifecycle, byId, "JOB_1",
                            job.completeAtUtcMs, "claim-one").ok)
                    end
                    member.injury = {severity = "HEAVY", healCompleteAtUtcMs = 0}
                    local result = _FacilityJobDomainLogic:ClaimJob(lifecycle, byId, "JOB_1",
                        job.completeAtUtcMs + 1000, "late-claim-new-id")
                    if terminal == "CANCELLED" then assert(not result.ok and result.code == "JOB_NOT_READY")
                    else assert(result.ok and result.duplicate) end
                    assert(member.injury.severity == "HEAVY")
                """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
