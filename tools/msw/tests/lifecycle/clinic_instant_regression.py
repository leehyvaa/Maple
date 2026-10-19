"""Actual clinic application/domain/UoW: free registration, gold debit, failure and replay.
Native entity/JSON/storage and gameplay fact delivery are test ports, not Maker claims.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lifecycle_retention_test_support import install_lifecycle_retention
import unittest
from injury_facility_completion_regression import InjuryFacilityCompletionRegression


class ClinicInstantRegression(InjuryFacilityCompletionRegression):
    def setUp(self):
        super().setUp()
        for name, methods in {
            "FacilityJobApplicationLogic": {"ClaimLifecycleJob", "InstantCompleteClinicJob", "ClaimLifecycleJobMode"},
            "FacilityJobDomainLogic": {"GetMinimumActiveRoster", "PrepareClinicInstantCompletion", "CountActiveMembers", "ClaimJob_HandleRetire"},
            "PendingJobComponent": {"ClaimLifecycleJob"},
            "PendingJobSupportLogic": {"SupportClaimLifecycleJob", "SupportCommitCharacterMap"},
            "CharacterMetaDomainLogic": {"PrepareRetirementSnapshot"},
            "SquadDataComponent": {"Hydrate", "GetData", "CreateWorkingCopy", "ReplaceData", "RestorePayload"},
            "PlayerGameplayFactOutboxComponent": {"Hydrate", "GetData", "CreateWorkingCopy", "ReplaceData", "RestorePayload"},
        }.items():
            self.h.load_class(name, methods)
        install_lifecycle_retention(self.h)
        self.lua.execute("""
            local originalGet = owner.GetComponent
            squads, outbox = _SquadDataComponent, _PlayerGameplayFactOutboxComponent
            owner.GetComponent = function(self, name)
                if name == 'script.SquadDataComponent' then return squads end
                if name == 'script.PlayerGameplayFactOutboxComponent' then return outbox end
                return originalGet(self, name)
            end
            owner.PlayerComponent = {ProfileCode = 'fixture'}
            _PersistenceDomainRegistryLogic.SquadsKey = 'Squads'
            _PersistenceDomainRegistryLogic.GameplayFactOutboxKey = 'GameplayFactOutbox'
            squads.Entity, outbox.Entity = owner, owner
            squads:Hydrate(_HttpService:JSONEncode({schemaVersion=1, dataVersion=1, squads={}}))
            outbox:Hydrate(_HttpService:JSONEncode({schemaVersion=1, dataVersion=1, facts={}}))
            _GameplayFactOutboxLogic = {StageLifecycle=function() return not stageFails end, Drain=function() end}
            function readyClinic(gold)
                DateTime.UtcNow.Elapsed = 100000
                fixture('HEAVY', '')
                local data = resources:CreateWorkingCopy(); data.gold=gold; resources:ReplaceData(data)
                assert(start().ok)
                stageFails = false
                return payloads()
            end
            function instant() return app:InstantCompleteClinicJob(owner,'JOB_1','instant-request') end
        """)

    def test_prices_cover_all_level_and_promotion_steps(self):
        self.lua.execute("""
            local domain = _FacilityJobDomainLogic
            local maxLevel = _CharacterProgressionRepositoryLogic:GetMaxLevel()
            local maxPromotion = _CharacterLifecycleCatalogLogic:GetMaxPromotion()
            assert(domain:GetClinicInstantGoldCost({level=1,promotion=0}) == 1000)
            assert(domain:GetClinicInstantGoldCost({level=maxLevel,promotion=maxPromotion}) == 50000)
            for promotion=0,maxPromotion do
              local previous = 0
              for level=1,maxLevel do
                local price = domain:GetClinicInstantGoldCost({level=level,promotion=promotion})
                assert(price >= previous and price >= 1000 and price <= 50000)
                assert(price == domain:GetClinicInstantGoldCost({level=level,promotion=0}),
                    'continuous level price changed merely because of promotion')
                previous = price
            end end
        """)

    def test_clinic_level_discounts_instant_price(self):
        self.lua.execute("""
            local domain = _FacilityJobDomainLogic
            local maxLevel = _CharacterProgressionRepositoryLogic:GetMaxLevel()
            local maxPromotion = _CharacterLifecycleCatalogLogic:GetMaxPromotion()
            local top = {level=maxLevel,promotion=maxPromotion}
            assert(domain:GetClinicInstantGoldCostForLevel(top, 1) == 50000)
            assert(domain:GetClinicInstantGoldCostForLevel(top, 10) == 27500, tostring(domain:GetClinicInstantGoldCostForLevel(top, 10)))
            assert(domain:GetClinicInstantGoldCostForLevel({level=1,promotion=0}, 10) == 600)
            local previous = math.huge
            for clinic = 1, 10 do
                local price = domain:GetClinicInstantGoldCostForLevel(top, clinic)
                assert(price < previous and price % 100 == 0, tostring(price))
                previous = price
            end
        """)

    def test_instant_charge_completion_and_retry_are_atomic(self):
        self.lua.execute("""
            readyClinic(1200)
            local result=instant(); assert(result.ok, result.code)
            assert(resources:GetData().gold==200)
            assert(characters:GetData().characters[1].injury.severity=='NONE')
            assert(healJob().state=='CLAIMED')
            local before=payloads()
            assert(instant().ok)
            assert(app:InstantCompleteClinicJob(owner,'JOB_1','another-request').ok)
            assertUnchanged(before)
        """)

    def test_insufficient_gold_save_and_fact_failure_leave_treatment_intact(self):
        self.lua.execute("""
            local before=readyClinic(999)
            assert(instant().code=='GOLD_LOW'); assertUnchanged(before)
            before=readyClinic(1000)
            saveFails=true
            assert(instant().code=='SAVE_FAILED'); assertUnchanged(before)
            saveFails=false; stageFails=true
            assert(instant().code=='FACT_STAGE_FAILED'); assertUnchanged(before)
            stageFails=false
            assert(instant().ok); assert(resources:GetData().gold==0)
        """)

    def test_deadline_cancelled_job_and_legacy_light_are_not_charged(self):
        self.lua.execute("""
            readyClinic(0)
            DateTime.UtcNow.Elapsed=healJob().completeAtUtcMs
            assert(instant().ok); assert(resources:GetData().gold==0)
            readyClinic(1000)
            local data=pending:CreateWorkingCopy();data.lifecycle.jobs.JOB_1.state='CANCELLED';pending:ReplaceData(data)
            local before=payloads()
            assert(not instant().ok); assertUnchanged(before)
            readyClinic(1000)
            data=characters:CreateWorkingCopy();data.characters[1].injury.severity='NONE';characters:ReplaceData(data)
            data=pending:CreateWorkingCopy();data.lifecycle.jobs.JOB_1.kind='HEAL_LIGHT';data.lifecycle.jobs.JOB_1.instantGoldCost=nil;pending:ReplaceData(data)
            assert(instant().ok);assert(resources:GetData().gold==1000)
        """)

    def test_retirement_at_three_and_reserved_fourth_are_rejected(self):
        self.lua.execute("""
            local domain=_FacilityJobDomainLogic
            local roster={a={characterId='a'},b={characterId='b'},c={characterId='c'}}
            local state=_FacilityStatePolicyLogic:CreateState()
            local result=domain:StartJob(state,roster,'RETIRE','a',1000,'retire-a')
            assert(not result.ok and result.code=='CHARACTER_MIN_ROSTER')
            result=domain:ClaimJob_HandleRetire(state,roster,roster.a,{jobId='old'},1000)
            assert(not result.ok and roster.a~=nil)
            roster.d={characterId='d'}
            -- A reserved retirement must satisfy the current instructor-only
            -- contract; an obsolete job is correctly canceled before counting.
            local legacySkillId=_UniqueSkillEvolutionCatalogLogic:GetIds()[1]
            assert(_UniqueSkillEvolutionCatalogLogic:Get(legacySkillId,1)~=nil)
            state.jobs.old={kind='RETIRE',state='READY',characterId='d',seed=1,
                retirementRewardKind='INSTRUCTOR',legacySkillId=legacySkillId}
            result=domain:StartJob(state,roster,'RETIRE','a',1000,'retire-a')
            assert(not result.ok and result.code=='CHARACTER_MIN_ROSTER')
            assert(state.jobs.old.state=='READY')
        """)

    def test_release_never_reduces_owned_roster_below_three(self):
        self.lua.execute("""
            fixture('NONE','')
            local data=characters:CreateWorkingCopy()
            data.characters={{characterId='a'},{characterId='b'},{characterId='c'}}
            characters:ReplaceData(data)
            local before=characters.PayloadJson
            local result=characters:RemoveForMarket('a',data.dataVersion,'release-a',pending)
            assert(not result.ok and result.code=='CHARACTER_MIN_ROSTER')
            assert(characters.PayloadJson==before)
            table.insert(data.characters,{characterId='d'})
            characters:ReplaceData(data)
            result=characters:RemoveForMarket('d',data.dataVersion,'release-d',pending)
            assert(result.ok and #characters:GetData().characters==3)
            result=characters:RemoveForMarket('a',characters:GetData().dataVersion,'release-a',pending)
            assert(not result.ok and result.code=='CHARACTER_MIN_ROSTER')
        """)


    def test_full_beds_keep_failed_claim_reserved_until_successful_retry(self):
        self.lua.execute("""
            fixture('HEAVY','');stageFails=false
            DateTime.UtcNow.Elapsed=100000
            local beds=_ClinicSlotPolicyLogic:GetOpenSlotCount()
            local data=characters:CreateWorkingCopy()
            local source=data.characters[1]
            for i=1,beds+1 do
                data.characters[i]=copy(source);data.characters[i].characterId='patient-'..i
            end
            characters:ReplaceData(data)
            for i=1,beds do
                local result=app:StartLifecycleJob(owner,'HEAL_HEAVY','patient-'..i,'bed-start-'..i)
                assert(result.ok,result.code)
            end
            local before=payloads();local attempts=saveAttempts
            local function overflow()
                return app:StartLifecycleJob(owner,'HEAL_HEAVY','patient-'..(beds+1),'overflow-start')
            end
            assert(overflow().code=='CLINIC_FULL');assertUnchanged(before)
            assert(saveAttempts==attempts and _ClinicSlotPolicyLogic:FirstFree(pending:GetData().lifecycle)==0)
            assert(app:ClaimLifecycleJob(owner,'JOB_1','bed-claim').code=='JOB_NOT_READY')
            assertUnchanged(before)
            assert(pending:HasActiveJobForCharacter('patient-1'))
            DateTime.UtcNow.Elapsed=healJob().completeAtUtcMs
            saveFails=true
            assert(app:ClaimLifecycleJob(owner,'JOB_1','bed-claim').code=='SAVE_FAILED')
            assertUnchanged(before)
            assert(_ClinicSlotPolicyLogic:FirstFree(pending:GetData().lifecycle)==0)
            assert(pending:HasActiveJobForCharacter('patient-1'))
            saveFails=false
            local resourceBefore=resources.PayloadJson
            assert(app:ClaimLifecycleJob(owner,'JOB_1','bed-claim').ok)
            assert(healJob().state=='CLAIMED' and resources.PayloadJson==resourceBefore)
            local members=characters:GetData().characters
            assert(#members==beds+1)
            for _,member in ipairs(members) do
                assert(member.injury.severity==(member.characterId=='patient-1' and 'NONE' or 'HEAVY'))
            end
            assert(saved.PendingJobs==pending.PayloadJson and saved.Characters==characters.PayloadJson)
            assert(not pending:HasActiveJobForCharacter('patient-1'))
            assert(_ClinicSlotPolicyLogic:FirstFree(pending:GetData().lifecycle)==1)
            local after=payloads();attempts=saveAttempts
            assert(app:ClaimLifecycleJob(owner,'JOB_1','bed-claim').ok);assertUnchanged(after)
            assert(saveAttempts==attempts)
            assert(overflow().ok)
            local admitted=pending:GetData().lifecycle.jobs['JOB_'..(beds+1)]
            assert(admitted.characterId=='patient-'..(beds+1) and admitted.clinicSlotIndex==1)
            assert(_ClinicSlotPolicyLogic:FirstFree(pending:GetData().lifecycle)==0)
            after=payloads();attempts=saveAttempts
            assert(overflow().ok);assertUnchanged(after);assert(saveAttempts==attempts)
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
