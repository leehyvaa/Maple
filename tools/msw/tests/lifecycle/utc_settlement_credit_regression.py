"""UTC settlement regressions for energy and lifecycle jobs over authored mLua.

The resource refresh/component, facility job domain, PendingJob lifecycle refresh and
PersistenceUnitOfWork bodies are production methods. Wall clock, persistence I/O and
catalog delivery are explicit host ports backed by the current CSV values. This is not
a real-time/offline-duration, Maker, or native DataStorage test.
"""

from __future__ import annotations

import csv
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
CATALOG = ROOT / "RootDesk" / "MyDesk" / "Data" / "Catalogs"
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


def read_csv(name):
    with (CATALOG / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


RESOURCE_RULES = {
    row["ruleId"]: int(row["numberValue"])
    for row in read_csv("PlayerResourceRuleData.csv")
    if row["enabled"] == "true"
}
JOB_ROWS = {row["ruleId"]: row for row in read_csv("LifecycleJobData.csv")}
FACILITY_ROWS = {int(row["level"]): row for row in read_csv("LifecycleFacilityData.csv")}


def job_rule(row):
    costs = {"schemaVersion": 1}
    for index in range(1, 6):
        item_id = row[f"cost{index}Id"]
        amount = row[f"cost{index}Amount"]
        if item_id:
            costs[item_id] = int(amount)
    return {
        "durationMs": int(row["durationMs"]),
        "refundRate": float(row["refundRate"]),
        "goldCost": int(row["goldCost"]),
        "costs": costs,
    }


def facility_rule(row):
    return {
        "slots": int(row["scoutSlots"]),
        "durationMs": int(row["scoutDurationMs"]),
        "clinicDurationBp": int(row["clinicDurationBp"]),
        "clinicCostBp": int(row["clinicCostBp"]),
        "clinicRoundMs": int(row["clinicRoundMs"]),
    }


class UtcSettlementCreditRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("PlayerResourceSupportLogic", {"SupportEncodePayload", "SupportRefreshEnergy"})
        self.h.load_class("PlayerResourceComponent", {
            "ApplySupportPayload", "RefreshEnergy", "RestorePayload", "ReplaceData", "CreateWorkingCopy",
        })
        self.h.load_class("FacilityStatePolicyLogic")
        self.h.load_class("FacilityStateDomainLogic", {"CreateState", "NormalizeState"})
        self.h.load_class("FacilityJobDomainLogic")
        self.h.load_class("FacilityLogic", {"CreateState", "NormalizeState"})
        self.h.load_class("PendingJobComponent", {
            "RestorePayload", "ReplaceData", "CreateWorkingCopy", "EnsureLifecycle", "GetLifecycle",
        })
        self.h.load_class("DeterministicRandomLogic", {"LegacyFacilityJobSeedV1"})
        self.h.load_class("CharacterLifecycleCatalogLogic", {
            "GetLevelCap", "GetPromotionRule", "CopyValue"})
        self.h.load_class("FacilityTrainingPolicyLogic", {"ResolveClinicJobRule"})

        jobs = {key: job_rule(row) for key, row in JOB_ROWS.items()}
        facilities = {level: facility_rule(row) for level, row in FACILITY_ROWS.items()}
        self.lua.globals().test_resource_rules = self.lua.table_from(RESOURCE_RULES)
        self.lua.globals().test_job_rules = self.lua.table_from(jobs, recursive=True)
        self.lua.globals().test_facility_rules = self.lua.table_from(facilities, recursive=True)
        self.lua.globals().test_promotion_rules = self.lua.table_from({
            int(row["promotion"]): {"levelCap": int(row["levelCap"])}
            for row in read_csv("PromotionProgressionData.csv") if row["enabled"] == "true"
        }, recursive=True)
        self.lua.execute(r'''
            resource = _PlayerResourceComponent
            support = _PlayerResourceSupportLogic
            facilityJobs = _FacilityJobDomainLogic
            facilityState = _FacilityStatePolicyLogic

            _ResourceEconomyCatalogLogic = {
                GetNumber=function(_, key) return test_resource_rules[key] end,
            }
            _CharacterProgressionRepositoryLogic = {
                EnsureLoaded=function() return true end,
                GetLifecycleJob=function(_, key) return copy(test_job_rules[key]) end,
                GetLifecycleFacility=function(_, level) return copy(test_facility_rules[level]) end,
                GetLifecycleFacilityCount=function() return 10 end,
                GetMaxLevel=function() return 10 end,
                GetGrowthPolicyCatalog=function() return {{policyId='BALANCED',scoutSelectable=true}} end,
            }
            local authoredLifecycle = _CharacterLifecycleCatalogLogic
            _CharacterLifecycleCatalogLogic = setmetatable({EnsureLoaded=function() return true end,
                Promotions=test_promotion_rules,MaxPromotion=4,
                GetProbabilityScale=function() return 10000 end,
                GetMaxPromotion=function() return 4 end,
                GetLifecycleRule=function() return {clinicInstantBaseGold=1000,clinicInstantMaxGold=50000,
                    clinicInstantStepGold=100,clinicInstantMinGold=600} end}, {__index=authoredLifecycle})
            _FacilityTrainingPolicyLogic.NormalizeCharacter=function(_, character) return character end
            _ClinicSlotPolicyLogic = {FirstFree=function() return 1 end}
            _PersistenceRuntimePolicyCatalogLogic.GetInteger = function() return 64 end
            -- Resource writes consult the owner's live save-coordinator state (blocked domains);
            -- an owner without a coordinator reports no blocked domain.
            resource.Entity = {GetComponent=function() return nil end}

            function energyPayload(current, maximum, interval, nextAt)
                return _HttpService:JSONEncode({schemaVersion=4,dataVersion=1,
                    energy={current=current,max=maximum,rechargeIntervalMs=interval,nextRechargeAtUtcMs=nextAt}})
            end
            function energyData()
                return _HttpService:JSONDecode(resource.PayloadJson)
            end
            function newFacilityState()
                return facilityState:CreateState()
            end
            function lightCharacter()
                return {characterId='C1',retired=false,runLockId='',level=1,promotion=0,
                    pendingLevelUps={count=0},injury={severity='LIGHT',healCompleteAtUtcMs=0}}
            end
        ''')

    def test_catalog_energy_cap_period_and_lifecycle_durations_are_unchanged(self):
        self.assertEqual(RESOURCE_RULES["ENERGY_MAX"], 100)
        self.assertEqual(RESOURCE_RULES["ENERGY_RECHARGE_INTERVAL_MS"], 360000)
        self.assertEqual(int(JOB_ROWS["SCOUT"]["durationMs"]), 21600000)
        self.assertEqual(int(JOB_ROWS["HEAL_LIGHT"]["durationMs"]), 7200000)
        self.assertEqual(int(FACILITY_ROWS[1]["clinicDurationBp"]), 10000)
        self.assertEqual(int(FACILITY_ROWS[1]["clinicRoundMs"]), 300000)

    def test_energy_utc_rollback_does_not_regenerate_or_move_deadline(self):
        interval = RESOURCE_RULES["ENERGY_RECHARGE_INTERVAL_MS"]
        self.lua.globals().interval = interval
        self.lua.execute(r'''
            resource:RestorePayload(energyPayload(40, test_resource_rules.ENERGY_MAX, interval, 1000000))
            local before=resource.PayloadJson
            local result=resource:RefreshEnergy(999999)
            assert(result.ok and not result.changed and resource.PayloadJson==before)
            local data=energyData()
            assert(data.energy.current==40 and data.energy.nextRechargeAtUtcMs==1000000)
        ''')

    def test_energy_exact_deadline_and_same_timestamp_are_idempotent(self):
        interval = RESOURCE_RULES["ENERGY_RECHARGE_INTERVAL_MS"]
        self.lua.globals().interval = interval
        self.lua.execute(r'''
            resource:RestorePayload(energyPayload(98, test_resource_rules.ENERGY_MAX, interval, 1000000))
            local first=resource:RefreshEnergy(1000000)
            assert(first.ok and first.changed)
            local afterFirst=resource.PayloadJson
            local data=energyData()
            assert(data.energy.current==99 and data.energy.nextRechargeAtUtcMs==1000000+interval)
            local second=resource:RefreshEnergy(1000000)
            assert(second.ok and not second.changed and resource.PayloadJson==afterFirst)
        ''')

    def test_energy_long_offline_catches_up_once_and_caps_at_catalog_max(self):
        interval = RESOURCE_RULES["ENERGY_RECHARGE_INTERVAL_MS"]
        maximum = RESOURCE_RULES["ENERGY_MAX"]
        self.lua.globals().interval, self.lua.globals().maximum = interval, maximum
        self.lua.execute(r'''
            resource:RestorePayload(energyPayload(7, maximum, interval, interval))
            local result=resource:RefreshEnergy(interval*500)
            assert(result.ok and result.changed)
            local data=energyData()
            assert(data.energy.current==maximum and data.energy.nextRechargeAtUtcMs==0)
            local bytes=resource.PayloadJson
            local repeatResult=resource:RefreshEnergy(interval*500)
            assert(repeatResult.ok and not repeatResult.changed and resource.PayloadJson==bytes)
        ''')

    def test_facility_start_preserves_csv_duration_and_rollback_clock_cannot_finish(self):
        expected = int(JOB_ROWS["HEAL_LIGHT"]["durationMs"])
        self.lua.globals().expected_duration = expected
        self.lua.execute(r'''
            local state=newFacilityState()
            local chars={C1=lightCharacter()}
            local start=facilityJobs:StartJob(state,chars,'HEAL_LIGHT','C1',5000000,'start-1')
            assert(start.ok and start.job.state=='RUNNING')
            assert(start.job.completeAtUtcMs-start.job.startedAtUtcMs==expected_duration)
            assert((start.job.costSnapshot.expedition_token or 0)==0 and (start.job.costSnapshot.low_ore or 0)==0)
            assert(facilityJobs:RefreshJob(state,start.job.jobId,4999999).job.state=='RUNNING')
            assert(facilityJobs:RefreshJob(state,start.job.jobId,5000000).job.state=='RUNNING')
        ''')

    def test_facility_exact_completion_deadline_and_repeated_refresh_are_idempotent(self):
        self.lua.execute(r'''
            local state=newFacilityState()
            local chars={C1=lightCharacter()}
            local start=facilityJobs:StartJob(state,chars,'HEAL_LIGHT','C1',7000000,'start-exact')
            local deadline=start.job.completeAtUtcMs
            assert(facilityJobs:RefreshJob(state,start.job.jobId,deadline-1).job.state=='RUNNING')
            assert(facilityJobs:RefreshJob(state,start.job.jobId,deadline).job.state=='READY')
            local before=_HttpService:JSONEncode(state)
            assert(facilityJobs:RefreshJob(state,start.job.jobId,deadline).job.state=='READY')
            assert(_HttpService:JSONEncode(state)==before)
        ''')

    def test_long_offline_facility_claim_and_duplicate_do_not_settle_twice(self):
        self.lua.execute(r'''
            local state=newFacilityState()
            local chars={C1=lightCharacter()}
            local start=facilityJobs:StartJob(state,chars,'HEAL_LIGHT','C1',9000000,'start-long')
            local late=start.job.completeAtUtcMs+86400000*30
            local claim=facilityJobs:ClaimJob(state,chars,start.job.jobId,late,'claim-long')
            assert(claim.ok and not claim.duplicate and claim.job.state=='CLAIMED')
            assert(chars.C1.injury.severity=='NONE' and chars.C1.injury.healCompleteAtUtcMs==0)
            local before=_HttpService:JSONEncode({state=state,chars=chars})
            local duplicate=facilityJobs:ClaimJob(state,chars,start.job.jobId,late,'claim-another-id')
            assert(duplicate.ok and duplicate.duplicate)
            assert(_HttpService:JSONEncode({state=state,chars=chars})==before)
        ''')

    def test_save_rejection_rolls_back_energy_and_facility_then_same_clock_retry_settles_once(self):
        interval = RESOURCE_RULES["ENERGY_RECHARGE_INTERVAL_MS"]
        maximum = RESOURCE_RULES["ENERGY_MAX"]
        self.lua.globals().interval, self.lua.globals().maximum = interval, maximum
        self.lua.execute(r'''
            local due=12000000
            resource:RestorePayload(energyPayload(maximum-1,maximum,interval,due))
            pending=setmetatable({PayloadJson='',CachedJson='',CachedData=nil},{__index=_PendingJobComponent})
            local lifecycle=newFacilityState()
            lifecycle.jobs.JOB_1={jobId='JOB_1',kind='HEAL_LIGHT',characterId='C1',state='RUNNING',
                costSnapshot={schemaVersion=1},goldCostSnapshot=0,refundRate=0.8,
                startedAtUtcMs=due-2700000,completeAtUtcMs=due,claimOperationId='',cancelOperationId='',seed=1,
                clinicSlotIndex=1,scoutSlotIndex=0}
            pending:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,jobs={schemaVersion=1},lifecycle=lifecycle}))

            manager={LoadComplete=true,LoadSucceeded=true,RequestReady=true,failSave=true,saveCalls=0,
                MarkDomainsDirty=function()end,_T={}}
            local saveCoordinator={WriteInProgress=false,_T={}}
            function manager:SaveDomainsAtomicAndWait(keys,reason)
                self.saveCalls=self.saveCalls+1
                return not self.failSave
            end
            owner={GetComponent=function(_,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerResourceComponent' then return resource end
                if name=='script.PendingJobComponent' then return pending end
                if name=='script.PlayerSaveCoordinatorComponent' then return saveCoordinator end
            end}
            resource.Entity=owner;pending.Entity=owner
            _PersistenceDomainRegistryLogic.ResourcesKey='Resources'
            _PersistenceDomainRegistryLogic.PendingJobsKey='PendingJobs'
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                if key=='Resources' then return {componentType='script.PlayerResourceComponent'} end
                if key=='PendingJobs' then return {componentType='script.PendingJobComponent'} end
            end

            local resourceBefore,pendingBefore=resource.PayloadJson,pending.PayloadJson
            local first=_PersistenceUnitOfWorkLogic:Begin(owner,{
                {target=resource,domainKey='Resources'},{target=pending,domainKey='PendingJobs'}})
            assert(first.ok)
            assert(resource:RefreshEnergy(due).changed)
            local refreshed=pending:GetLifecycle(due)
            assert(refreshed.ok and refreshed.mutated and refreshed.lifecycle.jobs.JOB_1.state=='READY')
            local rejected=_PersistenceUnitOfWorkLogic:Commit(first,{reason='UTC_SETTLEMENT_PROBE'})
            assert(not rejected.ok and rejected.code=='SAVE_FAILED' and manager.saveCalls==1)
            assert(resource.PayloadJson==resourceBefore and pending.PayloadJson==pendingBefore)

            manager.failSave=false
            local retry=_PersistenceUnitOfWorkLogic:Begin(owner,{
                {target=resource,domainKey='Resources'},{target=pending,domainKey='PendingJobs'}})
            assert(retry.ok)
            assert(resource:RefreshEnergy(due).changed)
            refreshed=pending:GetLifecycle(due)
            assert(refreshed.ok and refreshed.mutated and refreshed.lifecycle.jobs.JOB_1.state=='READY')
            local committed=_PersistenceUnitOfWorkLogic:Commit(retry,{reason='UTC_SETTLEMENT_PROBE'})
            assert(committed.ok and manager.saveCalls==2)
            local energy=energyData().energy
            assert(energy.current==maximum and energy.nextRechargeAtUtcMs==0)
            assert(pending:GetLifecycle(due).mutated==false)
            assert(resource:RefreshEnergy(due).changed==false)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
