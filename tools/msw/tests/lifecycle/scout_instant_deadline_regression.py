"""Scout deadline, full-roster retry and two-item grant admission.

Authored application, wallet, claim/refresh, payload components and UoW execute
in Lua 5.4. The two-item case uses authored inventory capacity/binding/receipt
methods; recruit generation and item construction remain deterministic ports.
Other cases retain the downstream weapon-grant port; probabilities and catalog
validation are not under test. Entity, clock, CSV hydration,
response projection and atomic storage are local ports, not Maker/native services.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lifecycle_retention_test_support import install_lifecycle_retention
from pathlib import Path
import csv
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class ScoutInstantDeadlineRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        crud = {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy"}
        for name, methods in {
            "MasterDataValueLogic": {"CopyValue", "CopyJsonSafe", "Count"},
            "CharacterMetaApplicationLogic": {"FindOwner", "ValidateRequest", "CommitUnitOfWork", "HandleInstantScout"},
            "CharacterMetaDomainLogic": {"CountActiveCharacters", "ValidateRosterCapacityData"},
            "PendingJobComponent": crud | {"EnsureLifecycle", "ClaimLifecycleJob"},
            "PendingJobSupportLogic": {"SupportClaimLifecycleJob", "SupportBuildCharacterMap", "SupportCommitCharacterMap"},
            "CharacterDataComponent": crud | {"ValidateRosterCapacity"},
            "PlayerInventoryComponent": crud,
            "SquadDataComponent": crud,
            "PlayerGameplayFactOutboxComponent": crud | {"Store", "BuildDefaultPayload", "NormalizeData"},
            "GameplayFactOutboxLogic": {"Stage", "StageLifecycle", "Drain", "PrepareDrain"},
            "UtcSchedulePolicyLogic": {"NowUtcMs"},
            "FacilityLogic": {"CreateState", "NormalizeState", "ClaimJob"},
            "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
            "FacilityStatePolicyLogic": None,
            "FacilityJobDomainLogic": {"RefreshJob", "ClaimJob", "ClaimJob_HandleScout"},
            "FacilityTrainingPolicyLogic": {"NormalizeCharacter"},
            "CharacterDomainLogic": {"NormalizeCharacter"},
            "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
                "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog"},
            "CharacterGenerationCatalogLogic": {"EnsureLoaded", "GetRuleInteger", "GetRosterBaseCapacity", "GetRosterMaxExtraSlots"},
            "CharacterLifecycleCatalogLogic": {"EnsureLoaded", "GetLifecycleRule"},
            "SkillGrowthRuleCatalogLogic": {"EnsureLoaded", "GetMasteryMaxLevel", "GetMaximumPowerScoreLevel"},
            "ResourceLedgerCatalogLogic": None,
        }.items():
            self.h.load_class(name, methods)
        install_lifecycle_retention(self.h)
        self.lua = self.h.lua
        g = self.lua.globals()

        def rows(name):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(encoding="utf-8-sig", newline="") as source:
                return list(csv.DictReader(source))

        def dataset(name):
            entries = rows(name)
            return self.lua.table_from({
                "GetRowCount": lambda _: len(entries),
                "GetCell": lambda _, index, column: entries[index - 1].get(column, ""),
            })

        repo = g._CharacterProgressionRepositoryLogic
        assert repo.LoadLifecycleFacilityCatalog(repo, dataset("LifecycleFacilityData.csv"), dataset("LifecycleJobData.csv"))
        repo.IsReady = True
        repo.GrowthPolicies, repo.GrowthPolicyOrder = self.lua.table(), self.lua.table()
        generation = g._CharacterGenerationCatalogLogic
        generation.Rules = self.lua.table_from({r["ruleId"]: int(r["numberValue"]) for r in rows("CharacterGenerationRuleData.csv")})
        generation.IsReady = True
        ledger = g._ResourceLedgerCatalogLogic
        entries = {r["itemId"]: {"store": r["store"]} for r in rows("ResourceLedgerData.csv") if r["enabled"] == "true"}
        ledger.EntriesById = self.lua.table_from(entries, recursive=True)
        ledger.OrderedIds, ledger.IdsByStore, ledger.IsReady = self.lua.table_from(list(entries)), self.lua.table(), True
        policies = {r["policyKey"]: int(r["numberValue"]) for r in rows("PersistenceRuntimePolicyData.csv") if r["valueType"] == "INTEGER"}
        g._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
        lifecycle = g._CharacterLifecycleCatalogLogic
        lifecycle.IsReady = True
        lifecycle.LifecycleRule = self.lua.table_from({
            "promotionPotentialCap": int(rows("CharacterLifecycleRuleData.csv")[0]["promotionPotentialCap"])})
        for field in ("InjuryOutcomes", "Promotions", "RetirementGrowthRule", "RetirementRewardRules"):
            lifecycle[field] = self.lua.table()
        growth = g._SkillGrowthRuleCatalogLogic
        growth.IsReady = True
        growth.SystemRules = self.lua.table_from({r["ruleId"]: float(r["numberValue"])
            for r in rows("SkillSystemRuleData.csv") if r["numberValue"]})
        growth.PowerScores = self.lua.table_from({
            r["sourceKind"] + ":" + r["sourceKey"]: int(r["powerScore"])
            for r in rows("SkillPowerScoreData.csv") if r["enabled"] == "true"})
        self.lua.execute("""
			app, pending, resources = _CharacterMetaApplicationLogic, _PendingJobComponent, _PlayerResourceComponent
			characters, squads, inventory = _CharacterDataComponent, _SquadDataComponent, _PlayerInventoryComponent
			outbox = _PlayerGameplayFactOutboxComponent
			quests = {PayloadJson = '{"schemaVersion":1,"applied":0}'}
			achievements = {PayloadJson = '{"schemaVersion":1,"applied":0}'}
			function quests:RestorePayload(raw) self.PayloadJson = raw end
			function achievements:RestorePayload(raw) self.PayloadJson = raw end
			_PersistenceDomainRegistryLogic.SquadsKey = "Squads"
			_PersistenceDomainRegistryLogic.GameplayFactOutboxKey = "GameplayFactOutbox"
			_PersistenceDomainRegistryLogic.QuestProgressKey = "QuestProgress"
			_PersistenceDomainRegistryLogic.AchievementProgressKey = "AchievementProgress"
            coordinator = {_T = {}, WriteInProgress = false, MarkDomainDirty = function() end}
            manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end}
			components = {["script.PendingJobComponent"] = pending, ["script.PlayerResourceComponent"] = resources,
				["script.CharacterDataComponent"] = characters, ["script.SquadDataComponent"] = squads,
				["script.PlayerInventoryComponent"] = inventory, ["script.PlayerGameplayFactOutboxComponent"] = outbox,
				["script.PlayerQuestProgressComponent"] = quests, ["script.PlayerAchievementProgressComponent"] = achievements,
				["script.PlayerDBManagerComponent"] = manager, ["script.PlayerSaveCoordinatorComponent"] = coordinator,
                ["script.PlayerIdentityComponent"] = {MatchesCurrentPlayer = function() return true end}}
            owner = {PlayerComponent = {UserId = "test-user"}, GetComponent = function(self, name) return components[name] end}
            for _, component in pairs(components) do component.Entity = owner end
            _UserService = {UserEntities = {Values = {owner}}}
            _CharacterRelationshipCatalogLogic = {EnsureLoaded = function() return true end}
            function app:BuildResponse(operation, ok, code, entity, reveal)
                return {ok = ok, code = code, reveal = reveal}
            end
            -- Downstream fixture ports do not decide eligibility, time, debit or claim state.
            _FacilityScoutPolicyLogic = {BuildScoutCharacter = function(self, state, map, seed, jobId)
                generated = generated + 1
                return {characterId = "SCOUT_" .. jobId, displayName = "Recruit", templateId = "fixture",
                    appearance = {schemaVersion = 1}, stats = {str = 1, int = 1}, potential = 1, ability = 1,
                    growthPolicy = {kind = "BALANCED"}, personalityTag = "fixture", roleTag = "fixture",
                    uniqueSkillId = "fixture", uniqueSkillGrade = "NORMAL", uniqueSkillLevel = 1}
            end}
			function inventory:GrantRecruitWeapon(recruit)
                if weaponFails then return {ok = false, code = "INVENTORY_FULL"} end
                local data = self:CreateWorkingCopy()
                data.items[#data.items + 1] = {itemId = "weapon:" .. recruit.characterId}
                data.dataVersion = data.dataVersion + 1
                self:ReplaceData(data)
                return {ok = true, mutated = true}
			end
			function _GameplayFactOutboxLogic:PrepareDrain(unit)
				local captured = {}
				for _, entry in ipairs(unit.entries or {}) do captured[entry.domainKey] = entry.target end
				assert(captured.GameplayFactOutbox == outbox and captured.QuestProgress == quests
					and captured.AchievementProgress == achievements, "fact participants missing from scout UoW")
				local q = _HttpService:JSONDecode(quests.PayloadJson); q.applied = (q.applied or 0) + 1
				local a = _HttpService:JSONDecode(achievements.PayloadJson); a.applied = (a.applied or 0) + 1
				quests:RestorePayload(_HttpService:JSONEncode(q)); achievements:RestorePayload(_HttpService:JSONEncode(a))
				local data = outbox:CreateWorkingCopy()
				local applied = 0
				for factId, fact in pairs(data.pending) do
					if factId ~= "schemaVersion" then
						data.receipts[factId] = DateTime.UtcNow.Elapsed
						data.pending[factId] = nil
						applied = applied + 1
					end
				end
				data.pending.schemaVersion = data.pending.schemaVersion or 1
				outbox:Store(data)
				prepareDrainCalls = prepareDrainCalls + 1
				return {ok = true, applied = applied}
			end
			function payloads()
				return {PendingJobs = pending.PayloadJson, Resources = resources.PayloadJson,
					Characters = characters.PayloadJson, Squads = squads.PayloadJson,
					Inventory = inventory.PayloadJson, GameplayFactOutbox = outbox.PayloadJson,
					QuestProgress = quests.PayloadJson, AchievementProgress = achievements.PayloadJson}
            end
            function assertUnchanged(before)
                for key, value in pairs(payloads()) do assert(value == before[key], key .. " changed") end
            end
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                assert(reason == "SCOUT_INSTANT_COMPLETE_AND_CLAIM" or reason == "LIFECYCLE_CLAIM")
                local selected = {}
                for _, key in ipairs(keys) do selected[key] = true end
                assert(selected.PendingJobs and selected.Characters and selected.Inventory and selected.GameplayFactOutbox)
                if resources.PayloadJson ~= initial.Resources then assert(selected.Resources, "ticket omitted from save") end
                if saveFails then return false end
                for _, key in ipairs(keys) do
                    local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor(key)
                    saved[key] = owner:GetComponent(descriptor.componentType).PayloadJson
                end
                return true
            end
            function fixture(offset, state, tickets)
                DateTime.UtcNow.Elapsed = 100000
                local lifecycle = _FacilityStatePolicyLogic:CreateState()
                lifecycle.jobs.JOB_1 = {jobId = "JOB_1", kind = "SCOUT", characterId = "",
                    state = state or "RUNNING", seed = 1, startedAtUtcMs = 1, completeAtUtcMs = 100000 + offset}
                pending:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 7,
                    jobs = {schemaVersion = 1}, lifecycle = lifecycle}))
                resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 2,
                    gold = 0, wallet = {schemaVersion = 1, promotion_speed_ticket = tickets or 3},
                    appliedOps = {schemaVersion = 1}}))
                characters:Hydrate(_HttpService:JSONEncode({schemaVersion = 2, dataVersion = 3, characters = {}}))
                squads:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 4, squads = {}}))
				inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 5, items = {}}))
				outbox:Hydrate(outbox:BuildDefaultPayload())
				quests:RestorePayload('{"schemaVersion":1,"applied":0}')
				achievements:RestorePayload('{"schemaVersion":1,"applied":0}')
				saveAttempts, saveFails, weaponFails, generated, prepareDrainCalls = 0, false, false, 0, 0
                initial, saved = payloads(), payloads()
            end
            function instant(actionId)
                return app:HandleInstantScout("test-user", "JOB_1", actionId or "instant-one")
            end
            function assertClaimed(tickets)
                local job = pending:GetData().lifecycle.jobs.JOB_1
                assert(job.state == "CLAIMED")
                assert(resources:GetData().wallet.promotion_speed_ticket == tickets, "elapsed scout consumed ticket")
                assert(#characters:GetData().characters == 1 and #inventory:GetData().items == 1)
				assert(outbox:GetData().pending["lifecycle:JOB_1"] == nil)
				assert(outbox:GetData().receipts["lifecycle:JOB_1"] ~= nil)
                for key, value in pairs(payloads()) do assert(saved[key] == value, key .. " not saved") end
            end
        """)

    def tearDown(self):
        self.assertEqual([], list(self.lua.globals().security_error_logs.values()))

    def test_scout_id_collision_preserves_owned_character_and_held_job_in_both_claim_paths(self):
        self.h.load_class('FacilityJobApplicationLogic', {'ClaimLifecycleJob'})
        self.h.load_class('CharacterMetaDomainLogic', {'PrepareRetirementSnapshot'})
        for mode in ('natural', 'instant'):
            with self.subTest(mode=mode):
                self.lua.globals().claimMode = mode
                self.lua.execute('''
                    fixture(claimMode=='natural' and 0 or 1,'RUNNING',3)
                    owner.PlayerComponent.ProfileCode='collision-fixture'
                    manager.BuildClientSnapshotJson=function() return '{}' end
                    local roster=characters:CreateWorkingCopy()
                    roster.characters={{characterId='SCOUT_JOB_1',levelVersion=2,level=12,promotion=1,
                        displayName='Owned',loyalty=37,ownedUnknown=41,
                        career={schemaVersion=1,expeditionCount=17},skillSlots={slot1='owned-skill'},
                        runLockId='',retired=false}}
                    roster.appliedOps={schemaVersion=1,['retained-reward']=true}
                    characters:ReplaceData(roster)
                    local work=pending:CreateWorkingCopy()
                    work.lifecycle.jobs.JOB_1.scoutSlotIndex=1
                    work.lifecycle.jobs.JOB_1.costSnapshot={schemaVersion=1,scout_ticket=1}
                    work.lifecycle.jobs.JOB_1.ownedUnknown=55
                    pending:ReplaceData(work)
                    initial,saved=payloads(),payloads()
                    local result
                    if claimMode=='instant' then result=instant('collision-claim')
                    else result=_FacilityJobApplicationLogic:ClaimLifecycleJob(owner,'JOB_1','collision-claim') end
                    assert(not result.ok and result.code=='SCOUT_CHARACTER_ID_CONFLICT',
                        'scout claim overwrote an owned ID: '..tostring(result.code))
                    assertUnchanged(initial)
                    assert(saveAttempts==0 and prepareDrainCalls==0 and #inventory:GetData().items==0)
                    local held=pending:GetData().lifecycle.jobs.JOB_1
                    assert(held.state=='RUNNING' and held.ownedUnknown==55 and held.costSnapshot.scout_ticket==1)
                    local owned=characters:GetData().characters[1]
                    assert(owned.characterId=='SCOUT_JOB_1' and owned.displayName=='Owned'
                        and owned.level==12 and owned.loyalty==37 and owned.career.expeditionCount==17
                        and owned.skillSlots.slot1=='owned-skill' and owned.ownedUnknown==41)
                    assert(characters:GetData().appliedOps['retained-reward']==true)
                    -- A persisted completed job is still an acknowledgement, with no generation or save.
                    work=pending:CreateWorkingCopy()
                    work.lifecycle.jobs.JOB_1.state='CLAIMED'
                    work.lifecycle.jobs.JOB_1.characterId='SCOUT_JOB_1'
                    pending:ReplaceData(work)
                    initial,saved=payloads(),payloads()
                    local rolls=generated
                    if claimMode=='instant' then result=instant('completed-collision-claim')
                    else result=_FacilityJobApplicationLogic:ClaimLifecycleJob(owner,'JOB_1','completed-collision-claim') end
                    assert(result.ok,result.code)
                    assertUnchanged(initial)
                    assert(generated==rolls and saveAttempts==0 and prepareDrainCalls==0)
                ''')

    def test_elapsed_running_claims_without_ticket(self):
        for offset in (-1, 0):
            for tickets in (0, 3):
                with self.subTest(offset=offset, tickets=tickets):
                    self.lua.execute(f"""
                        fixture({offset}, "RUNNING", {tickets})
                        local result = instant()
                        assert(result.ok, "elapsed scout refused free claim: " .. tostring(result.code))
                        assertClaimed({tickets})
                        assert(pending:GetData().lifecycle.jobs.JOB_1.completeAtUtcMs == 100000 + {offset})
                        assert(resources.PayloadJson == initial.Resources)
                        assert(saveAttempts == 1)
                    """)

    def test_future_and_ready_claims_then_retries(self):
        for offset, state, tickets, expected in ((1, "RUNNING", 3, 2), (3600000, "RUNNING", 3, 2), (-1, "READY", 0, 0)):
            with self.subTest(offset=offset, state=state):
                self.lua.execute(f"""
                    fixture({offset}, "{state}", {tickets})
                    assert(instant().ok)
                    assertClaimed({expected})
                    local after = payloads()
                    DateTime.UtcNow.Elapsed = 9000000
                    assert(instant().ok and instant("another-action").ok)
                    assertUnchanged(after)
                    assert(saveAttempts == 1 and generated == 1)
                """)

    def test_save_failure_restores_and_retry_charges_once(self):
        self.lua.execute("""
            fixture(1, "RUNNING", 3)
            saveFails = true
            local result = instant()
            assert(not result.ok and result.code == "SAVE_FAILED")
            assertUnchanged(initial)
            for key, value in pairs(initial) do assert(saved[key] == value) end
            saveFails = false
            assert(instant().ok)
            assertClaimed(2)
            local after = payloads()
            assert(instant().ok)
            assertUnchanged(after)
            assert(saveAttempts == 2)
        """)

    def test_precommit_failures_preserve_ticket_and_job(self):
        for failure in ("weapon", "capacity", "balance"):
            with self.subTest(failure=failure):
                self.lua.execute(f"""
                    fixture(1, "RUNNING", "{failure}" == "balance" and 0 or 3)
                    if "{failure}" == "weapon" then weaponFails = true end
                    if "{failure}" == "capacity" then
                        local data = characters:CreateWorkingCopy()
                        data.characterMeta = {{rosterBaseCapacity = 0}}
                        characters:ReplaceData(data)
                        initial, saved = payloads(), payloads()
                    end
                    local result = instant()
                    local expected = {{weapon = "INVENTORY_FULL", capacity = "ROSTER_CAPACITY_FULL",
                        balance = "RESOURCE_LOW_promotion_speed_ticket"}}
                    assert(not result.ok, "{failure} unexpectedly succeeded")
                    assert(result.code == expected["{failure}"], tostring(result.code))
                    assertUnchanged(initial)
                    assert(saveAttempts == 0)
                """)


    def test_full_roster_preserves_claim_then_free_slot_completes_once(self):
        self.h.load_class("FacilityJobApplicationLogic", {"ClaimLifecycleJob"})
        self.h.load_class("CharacterMetaDomainLogic", {"PrepareRetirementSnapshot"})
        for mode in ("natural", "instant"):
            with self.subTest(mode=mode):
                self.lua.globals().claimMode = mode
                self.lua.execute("""
                    fixture(claimMode == 'natural' and 0 or 1, 'RUNNING', 3)
                    owner.PlayerComponent.ProfileCode = 'fixture'
                    manager.BuildClientSnapshotJson = function() return '{}' end
                    local capacity = _CharacterGenerationCatalogLogic:GetRosterBaseCapacity()
                    local data = characters:CreateWorkingCopy()
                    for i=1,capacity do
                        data.characters[i] = {characterId='owned-'..i, retired=false}
                    end
                    characters:ReplaceData(data)
                    data = pending:CreateWorkingCopy()
                    data.lifecycle.nextSequence = 1
                    data.lifecycle.jobs.JOB_1.scoutSlotIndex = 1
                    data.lifecycle.jobs.JOB_1.costSnapshot = {scout_ticket=1}
                    pending:ReplaceData(data)
                    data = resources:CreateWorkingCopy()
                    data.wallet.scout_ticket = 2
                    data.appliedOps['lifecycle-job-cost:JOB_1'] = true
                    resources:ReplaceData(data)
                    initial,saved = payloads(),payloads()
                    local function claim()
                        if claimMode == 'instant' then return instant('capacity-retry') end
                        return _FacilityJobApplicationLogic:ClaimLifecycleJob(owner,'JOB_1','capacity-retry')
                    end
                    local result = claim()
                    assert(not result.ok and result.code=='ROSTER_CAPACITY_FULL', result.code)
                    assertUnchanged(initial)
                    assert(generated==0 and saveAttempts==0 and prepareDrainCalls==0)
                    assert(pending:GetData().lifecycle.jobs.JOB_1.scoutSlotIndex==1)
                    -- Input after a successful release; its separate market transaction is not simulated.
                    data = characters:CreateWorkingCopy()
                    table.remove(data.characters,capacity)
                    characters:ReplaceData(data)
                    initial,saved = payloads(),payloads()
                    result = claim(); assert(result.ok,result.code)
                    assert(#characters:GetData().characters==capacity)
                    local members={}
                    for _,member in ipairs(characters:GetData().characters) do members[member.characterId]=true end
                    for i=1,capacity-1 do assert(members['owned-'..i]) end
                    assert(members.SCOUT_JOB_1 and not members['owned-'..capacity])
                    assert(pending:GetData().lifecycle.jobs.JOB_1.state=='CLAIMED')
                    assert(pending:GetData().lifecycle.jobs.JOB_1.costSnapshot.scout_ticket==1)
                    assert(resources:GetData().wallet.scout_ticket==2)
                    assert(resources:GetData().wallet.promotion_speed_ticket==(claimMode=='instant' and 2 or 3))
                    assert(generated==1 and saveAttempts==1 and prepareDrainCalls==1)
                    for key,value in pairs(payloads()) do assert(saved[key]==value,key..' not saved') end
                    local after=payloads()
                    assert(claim().ok); assertUnchanged(after)
                    assert(generated==1 and saveAttempts==1 and prepareDrainCalls==1)
                """)

    def test_two_item_admission_failure_restores_instant_then_retry_grants_once(self):
        # Replace only this fixture's grant stub with the authored component/support.
        self.lua.globals()._PlayerInventoryComponent.GrantRecruitWeapon = None
        self.h.load_class("PlayerInventoryComponent", {"GrantRecruitWeapon"})
        self.h.load_class("PlayerInventorySupportLogic", {"BuildRecruitWeaponGrant"})
        self.h.load_class("InventoryCreationEquipmentPolicyLogic", {"ResolveCreationEquipment"})
        self.lua.execute("""
            -- Template construction remains a downstream port; capacity, bindings and receipts do not.
            _EquipmentCatalogLogic = {BuildInventoryItem=function(_,id,template)
                return {itemInstanceId=id,templateId=template,kind='EQUIPMENT',equipmentLevel=1,
                    slot=template=='ar_recruit_mail' and 'ARMOR' or 'WEAPON',
                    bonuses={weaponType=template=='recruit_ranged' and 'RANGED' or 'MELEE'}}
            end}
            fixture(1,'RUNNING',3)
            local data=inventory:CreateWorkingCopy()
            data.capacity=60;data.items={schemaVersion=1}
            data.equippedByCharacter={schemaVersion=1};data.appliedOps={schemaVersion=1}
            data.stackables={schemaVersion=1,mastery_stone=7}
            for i=1,59 do data.items['held-'..i]={kind='EQUIPMENT',slot='ARMOR'} end
            inventory:ReplaceData(data);initial,saved=payloads(),payloads()
            local result=instant('gear-capacity-retry')
            assert(not result.ok and result.code=='INVENTORY_FULL',result.code)
            assertUnchanged(initial);assert(generated==1 and saveAttempts==0 and prepareDrainCalls==0)
            assert(pending:GetData().lifecycle.jobs.JOB_1.state=='RUNNING')
            -- Input after freeing one warehouse item: exactly two slots are now available.
            data=inventory:CreateWorkingCopy();data.items['held-59']=nil;inventory:ReplaceData(data)
            initial,saved=payloads(),payloads()
            assert(instant('gear-capacity-retry').ok)
            data=inventory:GetData()
            local id='SCOUT_JOB_1'
            assert(data.items['recruit-'..id..'-weapon'].boundCharacterId==id)
            assert(data.items['recruit-'..id..'-armor'].boundCharacterId==id)
            assert(data.equippedByCharacter[id].weapon=='recruit-'..id..'-weapon')
            assert(data.equippedByCharacter[id].armor=='recruit-'..id..'-armor')
            assert(data.appliedOps['recruit-weapon:'..id]==true and data.stackables.mastery_stone==7)
            local count=0;for key in pairs(data.items) do if key~='schemaVersion' then count=count+1 end end
            assert(count==60 and #characters:GetData().characters==1)
            assert(resources:GetData().wallet.promotion_speed_ticket==2)
            assert(pending:GetData().lifecycle.jobs.JOB_1.state=='CLAIMED')
            assert(saveAttempts==1 and prepareDrainCalls==1)
            for key,value in pairs(payloads()) do assert(saved[key]==value,key..' not saved') end
            local after=payloads();local rolls=generated
            assert(instant('gear-capacity-retry').ok);assertUnchanged(after)
            assert(generated==rolls and saveAttempts==1 and prepareDrainCalls==1)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
