"""Promotion acceleration compatibility at the authoritative completion deadline.

The behavioral cases exercise the lower-level PendingJobs path through a test-local UoW
wrapper that mirrors the Application transaction boundary. A separate test calls the
authored Application directly and verifies the enabled instant-complete contract (one
Time Accelerator, one shared save). The shared item and cost are read from LifecycleJobData;
one use now finishes any remaining duration. JSON, entity, clock, CSV hydration, snapshot and
atomic storage are local ports. This is not a Maker/native storage or RPC timing test.
"""
from pathlib import Path
import csv
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class PromotionAcceleratorDeadlineRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name, methods in {
            "MasterDataValueLogic": {"CopyValue", "Count"},
            "FacilityJobApplicationLogic": {"AcceleratePromotionJob", "FinalizeUnitOfWork", "SnapshotResult", "Result"},
            "PendingJobComponent": {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy",
                                   "EnsureLifecycle", "AcceleratePromotionJob"},
            "PendingJobSupportLogic": {"SupportAcceleratePromotionJob"},
            "FacilityLogic": {"CreateState", "NormalizeState", "GetPromotionAccelerationRule"},
            "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
            "FacilityStatePolicyLogic": None,
            "FacilityTrainingDomainLogic": {"GetPromotionAccelerationRule"},
            "FacilityPromotionCatalogLogic": {"GetPromotionAccelerationRule"},
            "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
                "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog"},
            "ResourceLedgerCatalogLogic": None,
        }.items():
            self.h.load_class(name, methods)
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

        self.reduction = next(int(row["durationMs"]) for row in rows("LifecycleJobData.csv")
                              if row["ruleId"] == "PROMOTION_ACCELERATOR")
        g.REDUCTION = self.reduction
        repo = g._CharacterProgressionRepositoryLogic
        assert repo.LoadLifecycleFacilityCatalog(repo, dataset("LifecycleFacilityData.csv"), dataset("LifecycleJobData.csv"))
        repo.IsReady = True
        repo.GrowthPolicies, repo.GrowthPolicyOrder = self.lua.table(), self.lua.table()
        ledger = g._ResourceLedgerCatalogLogic
        entries = {row["itemId"]: {"store": row["store"]} for row in rows("ResourceLedgerData.csv") if row["enabled"] == "true"}
        ledger.EntriesById = self.lua.table_from(entries, recursive=True)
        ledger.OrderedIds, ledger.IdsByStore, ledger.IsReady = self.lua.table_from(list(entries)), self.lua.table(), True
        policies = {row["policyKey"]: int(row["numberValue"]) for row in rows("PersistenceRuntimePolicyData.csv")
                    if row["valueType"] == "INTEGER"}
        g._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
        self.lua.execute("""
            app, pending, resources = _FacilityJobApplicationLogic, _PendingJobComponent, _PlayerResourceComponent
            coordinator = {_T = {}, WriteInProgress = false, MarkDomainDirty = function() end}
            manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
                BuildClientSnapshotJson = function() return "{}" end}
            owner = {GetComponent = function(self, name)
                if name == "script.PendingJobComponent" then return pending end
                if name == "script.PlayerResourceComponent" then return resources end
                if name == "script.PlayerDBManagerComponent" then return manager end
                if name == "script.PlayerSaveCoordinatorComponent" then return coordinator end
            end}
            pending.Entity, resources.Entity = owner, owner
            function payloads()
                return {PendingJobs = pending.PayloadJson, Resources = resources.PayloadJson}
            end
            function assertUnchanged(before)
                for key, value in pairs(payloads()) do assert(value == before[key], key .. " changed") end
            end
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                assert(reason == "PROMOTION_ACCELERATE")
                assert(#keys == 2, "ticket and deadline must share the save")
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
                lifecycle.jobs.JOB_1 = {jobId = "JOB_1", kind = "PROMOTE", characterId = "hero",
                    state = state or "RUNNING", seed = 1, startedAtUtcMs = 1, completeAtUtcMs = 100000 + offset}
                lifecycle.jobs.JOB_2 = {jobId = "JOB_2", kind = "PROMOTE", characterId = "other",
                    state = "RUNNING", seed = 2, startedAtUtcMs = 1, completeAtUtcMs = 86400100}
                pending:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 7,
                    jobs = {schemaVersion = 1}, lifecycle = lifecycle}))
                resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 2,
                    gold = 0, wallet = {schemaVersion = 1, promotion_speed_ticket = tickets or 3},
                    appliedOps = {schemaVersion = 1}}))
                saveAttempts, saveFails, saved = 0, false, payloads()
            end
            function accelerate(jobId, actionId)
                local unitOfWork = _PersistenceUnitOfWorkLogic:Begin(owner, {
                    { target = pending, domainKey = _PersistenceDomainRegistryLogic.PendingJobsKey },
                    { target = resources, domainKey = _PersistenceDomainRegistryLogic.ResourcesKey }
                })
                if not unitOfWork.ok then
                    return app:SnapshotResult(owner, { ok = false, code = unitOfWork.code, mutated = false })
                end
                local result = pending:AcceleratePromotionJob(
                    jobId or "JOB_1", actionId or "speed-one", resources)
                app:FinalizeUnitOfWork(unitOfWork, result,
                    { reason = "PROMOTION_ACCELERATE", failureDomain = "PendingJobs" })
                return app:SnapshotResult(owner, result)
            end
            function assertOneCharge(expectedDeadline)
                local job = pending:GetData().lifecycle.jobs.JOB_1
                assert(resources:GetData().wallet.promotion_speed_ticket == 2)
                assert(job.completeAtUtcMs == expectedDeadline)
                assert(job.promotionAcceleratorUses == 1)
                assert(pending:GetData().lifecycle.appliedOps["promotion-speed:speed-one"] == "JOB_1")
                assert(resources:GetData().appliedOps["promotion-speed-cost:speed-one"] == true)
                for key, value in pairs(payloads()) do assert(saved[key] == value, key .. " not saved") end
            end
        """)

    def test_current_application_spends_one_ticket_in_one_shared_save(self):
        self.lua.execute("""
            fixture(86400000)
            local result = app:AcceleratePromotionJob(owner, "JOB_1", "speed-one")
            assert(result.ok, "application accelerate failed: " .. tostring(result.code))
            assertOneCharge(100000)
            assert(saveAttempts == 1)
            local before = payloads()
            assert(app:AcceleratePromotionJob(owner, "JOB_1", "speed-one").ok)
            assertUnchanged(before)
            assert(saveAttempts == 1)
        """)

    def test_acceleration_allows_both_sources_and_free_first_rollback(self):
        self.lua.execute('''
            fixture(43200000)
            _PaidRandomPolicyLogic.GetView=function() return {paidAllowed=false} end
            local before=payloads()
            assert(accelerate().ok)
            assert(resources:GetData().wallet.promotion_speed_ticket==2)
            fixture(43200000)
            local d=resources:CreateWorkingCopy();d.wallet.promotion_speed_ticket_free=1
            resources:ReplaceData(d);before=payloads()
            saveFails=true
            assert(accelerate().code=='SAVE_FAILED');assertUnchanged(before)
            saveFails=false
            assert(accelerate().ok)
            assert(resources:GetData().wallet.promotion_speed_ticket_free==0)
            assert(resources:GetData().wallet.promotion_speed_ticket==3)
            assert(pending:GetData().lifecycle.jobs.JOB_1.promotionAcceleratorCostSnapshot.promotion_speed_ticket_free==1)
            before=payloads();assert(accelerate().ok);assertUnchanged(before)
        ''')

    def test_ticket_covers_longest_promotion(self):
        self.assertGreaterEqual(self.reduction, 43200000)

    def test_elapsed_or_exact_deadline_rejects_without_ticket_or_save(self):
        for offset in (-1, 0):
            with self.subTest(offset=offset):
                self.lua.globals().offset = offset
                self.lua.execute("""
                    fixture(offset)
                    local before = payloads()
                    local result = accelerate()
                    assert(not result.ok and result.code == "JOB_NOT_ACCELERATABLE",
                        "elapsed promotion consumed accelerator: " .. tostring(result.code))
                    assertUnchanged(before)
                    assert(saveAttempts == 0)
                """)

    def test_future_deadlines_and_successful_retry(self):
        for offset in (1, self.reduction, self.reduction + 1):
            with self.subTest(offset=offset):
                self.lua.globals().offset = offset
                self.lua.execute("""
                    fixture(offset)
                    assert(accelerate().ok)
                    local expectedDeadline = 100000
                    assertOneCharge(expectedDeadline)
                    local job = pending:GetData().lifecycle.jobs.JOB_1
                    assert(job.state == (expectedDeadline <= 100000 and "READY" or "RUNNING"))
                    local before = payloads()
                    DateTime.UtcNow.Elapsed = expectedDeadline + 1
                    assert(accelerate().ok)
                    assertUnchanged(before)
                    assert(saveAttempts == 1)
                """)

    def test_receipt_rejects_reuse_for_another_job(self):
        self.lua.execute("""
            fixture(86400000)
            assert(accelerate().ok)
            local before = payloads()
            local result = accelerate("JOB_2", "speed-one")
            assert(not result.ok and result.code == "OPERATION_ID_REUSED")
            assertUnchanged(before)
            assert(saveAttempts == 1)
        """)

    def test_expired_facility_receipt_cannot_reuse_ticket_charge(self):
        # Empty unrelated monster catalog; this scenario only exercises promotion receipt eviction.
        self.lua.execute('_MonsterSkillCatalogLogic={Get=function() return nil end}')
        self.h.load_class("FacilityTrainingPolicyLogic", {"AssignInstructor"})
        self.h.load_class("FacilityJobDomainLogic", {"ClaimJob"})
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/LifecycleJobData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            promotion_durations = [int(row["durationMs"]) for row in csv.DictReader(source)
                                   if row["jobKind"] == "PROMOTE"]
        self.assertTrue(promotion_durations)
        self.assertLessEqual(max(promotion_durations), self.reduction)
        self.lua.execute("""
            _FacilityTrainingPolicyLogic.NormalizeCharacter = function(_, character) return character end
            _FacilityJobDomainLogic.ClaimJob_HandlePromote = function() return {ok=true} end
            local function expireFacilityReceipt()
                local data = pending:CreateWorkingCopy()
                local lifecycle = data.lifecycle
                lifecycle.instructors.INST = {instructorId="INST", assignedCharacterId="hero"}
                lifecycle.assignments.hero = "INST"
                local characters = {hero={characterId="hero", instructorId="INST", retired=false}}
                for n=1,63 do
                    local assigned = _FacilityTrainingPolicyLogic:AssignInstructor(
                        lifecycle, characters, "INST", "hero", "assign:" .. n)
                    assert(assigned.ok and not assigned.duplicate)
                end
                assert(lifecycle.appliedOps["promotion-speed:speed-one"] == "JOB_1")
                local assigned = _FacilityTrainingPolicyLogic:AssignInstructor(
                    lifecycle, characters, "INST", "hero", "assign:64")
                assert(assigned.ok and not assigned.duplicate)
                lifecycle = _FacilityStatePolicyLogic:NormalizeState(lifecycle)
                assert(lifecycle.appliedOps["promotion-speed:speed-one"] == nil)
                data.lifecycle = lifecycle
                pending:RestorePayload(_HttpService:JSONEncode(data))
                assert(resources:GetData().appliedOps["promotion-speed-cost:speed-one"] == true)
                assert(resources:GetData().wallet.promotion_speed_ticket == 2)
            end

            -- Even a synthetic 24h job is READY; an expired facility receipt cannot charge it again.
            fixture(86400000)
            assert(accelerate().ok)
            local immediate = payloads()
            assert(accelerate().ok)
            assertUnchanged(immediate)
            assert(saveAttempts == 1)
            expireFacilityReceipt()
            local before = payloads()
            local other = accelerate("JOB_2", "speed-one")
            assert(not other.ok and other.code == "OPERATION_ID_REUSED")
            assertUnchanged(before)
            local old = accelerate("JOB_1", "speed-one")
            assert(not old.ok and old.code == "JOB_NOT_ACCELERATABLE")
            assertUnchanged(before)
            assert(saveAttempts == 1)

            -- Current catalog promotions take at most REDUCTION, so an accelerator makes READY.
            fixture(REDUCTION)
            local current = pending:CreateWorkingCopy()
            current.lifecycle.jobs.JOB_2.completeAtUtcMs = 100000 + REDUCTION
            pending:RestorePayload(_HttpService:JSONEncode(current))
            assert(accelerate().ok)
            assert(pending:GetData().lifecycle.jobs.JOB_1.state == "READY")
            expireFacilityReceipt()
            before = payloads()
            other = accelerate("JOB_2", "speed-one")
            assert(not other.ok and other.code == "OPERATION_ID_REUSED")
            assertUnchanged(before)
            old = accelerate("JOB_1", "speed-one")
            assert(not old.ok and old.code == "JOB_NOT_ACCELERATABLE")
            assertUnchanged(before)
            local claimState = pending:CreateWorkingCopy().lifecycle
            local claim = _FacilityJobDomainLogic:ClaimJob(claimState,
                {hero={characterId="hero"}}, "JOB_1", 100000, "claim-after-speed")
            assert(claim.ok and claim.job.state == "CLAIMED")
            assert(saveAttempts == 1)
        """)

    def test_returned_save_failure_restores_both_payloads_then_retry_charges_once(self):
        self.lua.execute("""
            fixture(86400000)
            local before = payloads()
            saveFails = true
            local result = accelerate()
            assert(not result.ok and result.code == "SAVE_FAILED")
            assertUnchanged(before)
            for key, value in pairs(saved) do assert(value == before[key]) end
            saveFails = false
            assert(accelerate().ok)
            assertOneCharge(100000)
            before = payloads()
            assert(accelerate().ok)
            assertUnchanged(before)
            assert(saveAttempts == 2)
        """)

    def test_terminal_jobs_and_insufficient_wallet_preserve_payloads(self):
        for state, tickets in (("READY", 3), ("CLAIMED", 3), ("CANCELLED", 3), ("RUNNING", 0)):
            with self.subTest(state=state, tickets=tickets):
                self.lua.globals().state, self.lua.globals().tickets = state, tickets
                self.lua.execute("""
                    fixture(86400000, state, tickets)
                    local before = payloads()
                    local result = accelerate()
                    assert(not result.ok)
                    assert(result.code == (state == "RUNNING" and "RESOURCE_LOW_promotion_speed_ticket"
                        or "JOB_NOT_ACCELERATABLE"))
                    assertUnchanged(before)
                    assert(saveAttempts == 0)
                """)


class TimeAcceleratorMergeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PaidRandomConsumablePolicyLogic')
        self.h.load_class('InventoryOperationCatalogLogic', {'CanonicalTimeAcceleratorId', 'CanonicalEngravingScrollId'})
        self.h.load_class('PlayerResourceMigrationSupportLogic', {'SupportMergeTimeAcceleratorWallet'})
        self.h.load_class('ResourceLedgerDomainLogic', {'Classify', 'ResolveStore'})
        self.lua = self.h.lua

    def test_existing_stock_merges_once_without_changing_origin(self):
        self.lua.execute('''
            local wallet={promotion_speed_ticket=3,promotion_speed_ticket_free=4,
                scout_instant_ticket=5,scout_instant_ticket_free=6,scout_ticket=7}
            local m=_PlayerResourceMigrationSupportLogic
            local first=m:SupportMergeTimeAcceleratorWallet(wallet)
            assert(first.ok and first.changed and first.moved==11)
            assert(wallet.promotion_speed_ticket==8 and wallet.promotion_speed_ticket_free==10)
            assert(wallet.scout_instant_ticket==0 and wallet.scout_instant_ticket_free==0 and wallet.scout_ticket==7)
            local second=m:SupportMergeTimeAcceleratorWallet(wallet)
            assert(second.ok and not second.changed and wallet.promotion_speed_ticket==8)
            local paid=_PaidRandomConsumablePolicyLogic
            local cost=paid:SelectCost(wallet,'promotion_speed_ticket',1,false)
            assert(cost.ok and cost.costs.promotion_speed_ticket_free==1)
            assert(paid:SelectCost({promotion_speed_ticket=1},'promotion_speed_ticket',1,false).ok)
            assert(paid:StorageId('scout_instant_ticket_free')=='promotion_speed_ticket_free')
            assert(paid:IsFree('scout_instant_ticket_free') and paid:IsPaid('scout_instant_ticket'))
        ''')

    def test_invalid_legacy_balance_refuses_entire_merge(self):
        self.lua.execute('''
            local m=_PlayerResourceMigrationSupportLogic
            for _,bad in ipairs({-1,0.5,9007199254740992}) do
                local wallet={scout_instant_ticket=2,promotion_speed_ticket=3,
                    scout_instant_ticket_free=bad,promotion_speed_ticket_free=4}
                assert(not m:SupportMergeTimeAcceleratorWallet(wallet).ok)
                assert(wallet.scout_instant_ticket==2 and wallet.promotion_speed_ticket==3)
            end
            local wallet={scout_instant_ticket=1,promotion_speed_ticket=9007199254740991}
            assert(not m:SupportMergeTimeAcceleratorWallet(wallet).ok)
            assert(wallet.scout_instant_ticket==1 and wallet.promotion_speed_ticket==9007199254740991)
        ''')

    def test_legacy_attachments_and_grants_target_shared_balance(self):
        self.h.load_class('PlayerResourceSupportLogic', {'SupportAddWalletOnce'})
        self.lua.execute('''
            _ResourceLedgerCatalogLogic={GetStore=function() return 'WALLET' end}
            local plan=_ResourceLedgerDomainLogic:Classify({scout_instant_ticket=2,
                promotion_speed_ticket=3,scout_instant_ticket_free=4})
            assert(plan.ok and plan.wallet.promotion_speed_ticket==5 and plan.wallet.promotion_speed_ticket_free==4)
            assert(plan.wallet.scout_instant_ticket==nil)
            local s=_PlayerResourceSupportLogic
            function s:SupportIsWalletKey() return true end
            function s:SupportIndexAppliedOperation(data,key) data.appliedOps[key]=true end
            function s:SupportEncodePayload(data) return _HttpService:JSONEncode(data) end
            local data={dataVersion=1,wallet={promotion_speed_ticket=1},appliedOps={}}
            local granted=s:SupportAddWalletOnce(data,'legacy-mail',{scout_instant_ticket=2,scout_instant_ticket_free=1})
            assert(granted.ok and data.wallet.promotion_speed_ticket==3 and data.wallet.promotion_speed_ticket_free==1)
            assert(data.wallet.scout_instant_ticket==nil)
            assert(not s:SupportAddWalletOnce(data,'legacy-mail',{scout_instant_ticket=2}).mutated)
            assert(data.wallet.promotion_speed_ticket==3)
        ''')

    def test_shop_prices_item_identity_and_icon(self):
        def rows(name, key):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / name).open(encoding='utf-8-sig', newline='') as source:
                return {r[key]: r for r in csv.DictReader(source)}
        products = rows('ShopProductData.csv', 'productId')
        expected = {'CASH_PROMOTION_SPEED': 2, 'SUPPLY_PROMOTION_SPEED': 2000,
                    'SUPPLY_SCOUT_TICKET': 1000, 'CASH_APPEARANCE_TOKEN': 10,
                    'SUPPLY_APPEARANCE_TOKEN': 5000, 'CASH_ROSTER_SLOT': 5}
        for key, price in expected.items():
            self.assertEqual(int(products[key]['price']), price)
        self.assertNotIn('CASH_SCOUT_INSTANT', products)
        self.assertNotIn('SUPPLY_SCOUT_INSTANT', products)
        for key in ('CASH_PROMOTION_SPEED', 'SUPPLY_PROMOTION_SPEED'):
            self.assertEqual(products[key]['displayName'], '시간가속기')
            self.assertEqual(products[key]['quantity'], '1')
        self.assertEqual(products['CASH_PROMOTION_SPEED']['grantItemId'], 'promotion_speed_ticket')
        self.assertEqual(products['SUPPLY_PROMOTION_SPEED']['grantItemId'], 'promotion_speed_ticket_free')
        items = rows('GrowthItemCatalogData.csv', 'itemId')
        self.assertNotIn('scout_instant_ticket', items)
        for key in ('promotion_speed_ticket', 'promotion_speed_ticket_free'):
            self.assertEqual(items[key]['iconImageRuid'], '77f6bf5cb7824eca90e471183794947c')
        self.h.load_class('GrowthItemCatalogLogic', {'Resolve'})
        self.lua.execute('''
            local canonical={itemId='promotion_speed_ticket',iconRuid='77f6bf5cb7824eca90e471183794947c'}
            local snapshot={entries={promotion_speed_ticket=canonical},prefixes={},fallback={itemId='fallback'}}
            assert(_GrowthItemCatalogLogic:Resolve(snapshot,'scout_instant_ticket')==canonical,
                'old unclaimed mail must display the accelerator name and icon before claim')
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
