"""Lifecycle cancellation must not commit a different job without its refund.

Authored application, PendingJobs, Facility CancelJob, ledger routing/wallet and
UoW execute. Native JSON/entity/CSV/storage/snapshot are explicit local ports.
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


class LifecycleCancelRefundRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        crud = {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy"}
        for name, methods in {
            "MasterDataValueLogic": {"CopyValue", "Count"},
            "FacilityJobApplicationLogic": {"CancelLifecycleJob", "FinalizeUnitOfWork", "SnapshotResult", "Result"},
            "PendingJobComponent": crud | {"EnsureLifecycle", "CancelLifecycleJob"},
            "PendingJobSupportLogic": {"SupportCancelLifecycleJob"},
            "PlayerInventoryComponent": crud,
            "FacilityLogic": {"CreateState", "NormalizeState", "CancelJob"},
            "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
            "FacilityStatePolicyLogic": None,
            "FacilityJobDomainLogic": {"CancelJob"},
            "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
                "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog"},
            "ResourceLedgerCatalogLogic": None,
            "ResourceLedgerDomainLogic": {"WithGold", "MergeInto", "Classify", "ResolveStore"},
            "ResourceLedgerSupportLogic": {"Grant", "BuildOperationId", "FailWithMutated"},
        }.items():
            self.h.load_class(name, methods)
        install_lifecycle_retention(self.h)
        self.lua = self.h.lua
        g = self.lua.globals()

        def rows(name):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(encoding="utf-8-sig", newline="") as source:
                return list(csv.DictReader(source))

        def dataset(name):
            data = rows(name)
            return self.lua.table_from({"GetRowCount": lambda _: len(data),
                "GetCell": lambda _, index, column: data[index - 1].get(column, "")})

        repo = g._CharacterProgressionRepositoryLogic
        assert repo.LoadLifecycleFacilityCatalog(repo, dataset("LifecycleFacilityData.csv"), dataset("LifecycleJobData.csv"))
        repo.IsReady = True
        repo.GrowthPolicies, repo.GrowthPolicyOrder = self.lua.table(), self.lua.table()
        ledger = g._ResourceLedgerCatalogLogic
        entries = {r["itemId"]: {"store": r["store"]} for r in rows("ResourceLedgerData.csv") if r["enabled"] == "true"}
        ledger.EntriesById = self.lua.table_from(entries, recursive=True)
        ledger.OrderedIds, ledger.IdsByStore, ledger.IsReady = self.lua.table_from(list(entries)), self.lua.table(), True
        policies = {r["policyKey"]: int(r["numberValue"]) for r in rows("PersistenceRuntimePolicyData.csv") if r["valueType"] == "INTEGER"}
        g._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
        self.lua.execute("""
            app, pending, resources, inventory = _FacilityJobApplicationLogic,
                _PendingJobComponent, _PlayerResourceComponent, _PlayerInventoryComponent
            -- _T is the engine per-instance table every component has; the UoW request-unit port writes to it.
            coordinator = {_T = {}, WriteInProgress = false, MarkDomainDirty = function() end}
            manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
                BuildClientSnapshotJson = function() return "{}" end}
            components = {["script.PendingJobComponent"] = pending, ["script.PlayerResourceComponent"] = resources,
                ["script.PlayerInventoryComponent"] = inventory, ["script.PlayerDBManagerComponent"] = manager,
                ["script.PlayerSaveCoordinatorComponent"] = coordinator}
            owner = {GetComponent = function(self, name) return components[name] end}
            for _, component in pairs(components) do component.Entity = owner end
            function payloads()
                return {PendingJobs = pending.PayloadJson, Resources = resources.PayloadJson, Inventory = inventory.PayloadJson}
            end
            function assertUnchanged(before)
                for key, value in pairs(payloads()) do assert(value == before[key], key .. " changed") end
            end
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                attempts = attempts + 1
                assert(reason == "LIFECYCLE_CANCEL")
                local selected = {}
                for _, key in ipairs(keys) do selected[key] = true end
                for key, value in pairs(payloads()) do
                    if value ~= saved[key] then assert(selected[key], key .. " missing from cancel commit") end
                end
                if saveFails then return false end
                for _, key in ipairs(keys) do saved[key] = payloads()[key] end
                return true
            end
            function fixture()
                local rule = _CharacterProgressionRepositoryLogic:GetLifecycleJob("SCOUT")
                local state = _FacilityStatePolicyLogic:CreateState()
                state.facilities.scout, state.nextSequence = 4, 2
                local config = _CharacterProgressionRepositoryLogic:GetLifecycleFacility(4)
                assert(config.slots == 2)
                for index = 1, 2 do
                    local id = "JOB_" .. tostring(index)
                    state.jobs[id] = {jobId = id, kind = "SCOUT", characterId = "", state = "RUNNING",
                        seed = index, scoutSlotIndex = index, startedAtUtcMs = 100000,
                        completeAtUtcMs = 100000 + config.durationMs, costSnapshot = copy(rule.costs),
                        goldCostSnapshot = rule.goldCost, refundRate = rule.refundRate}
                end
                pending:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1,
                    jobs = {schemaVersion = 1}, lifecycle = state}))
                resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, gold = 0,
                    wallet = {schemaVersion = 1, scout_ticket = 0}, appliedOps = {schemaVersion = 1}}))
                inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, items = {}}))
                attempts, saveFails, saved = 0, false, payloads()
            end
            function cancel(id, operation)
                return app:CancelLifecycleJob(owner, id, operation)
            end
        """)

    def tearDown(self):
        errors = list(self.lua.globals().security_error_logs.values())
        self.assertTrue(all(e == "DE-PERSIST MUTATION_ACK_FAILED domain=PendingJobs" for e in errors), errors)

    def test_started_promotions_reject_cancel_without_refund_or_save(self):
        for state in ("RUNNING", "READY"):
            for promotion in range(4):
                for refund_rate in (0, 0.9):
                    with self.subTest(state=state, promotion=promotion, refund_rate=refund_rate):
                        g = self.lua.globals()
                        g.promotionState, g.promotionRank, g.promotionRefundRate = state, promotion, refund_rate
                        self.lua.execute("""
                            fixture()
                            local data = pending:CreateWorkingCopy()
                            local job = data.lifecycle.jobs.JOB_1
                            local rule = _CharacterProgressionRepositoryLogic:GetLifecycleJob("PROMOTE_" .. tostring(promotionRank))
                            assert(rule.refundRate == 0)
                            job.kind, job.characterId, job.state = "PROMOTE", "hero", promotionState
                            job.costSnapshot, job.goldCostSnapshot = copy(rule.costs), rule.goldCost
                            job.refundRate = promotionRefundRate
                            -- A matching request id must not bypass the promotion prohibition.
                            job.cancelOperationId = "cancel-promotion"
                            pending:ReplaceData(data)
                            saved = payloads()
                            local before = payloads()
                            local result = cancel("JOB_1", "cancel-promotion")
                            assert(not result.ok and result.code == "JOB_NOT_CANCELLABLE")
                            assert(result.mutated ~= true)
                            assertUnchanged(before)
                            assert(pending:GetData().lifecycle.jobs.JOB_1.state == promotionState)
                            assert(attempts == 0 and resources:GetData().gold == 0)
                            assert(cancel("JOB_2", "cancel-other").ok, "scout cancellation blocked")
                            assert(resources:GetData().wallet.scout_ticket == 1)
                        """)

    def test_historical_cancelled_promotion_acknowledges_without_repaying(self):
        self.lua.execute("""
            fixture()
            local data = pending:CreateWorkingCopy()
            local job = data.lifecycle.jobs.JOB_1
            job.kind, job.characterId, job.state = "PROMOTE", "hero", "CANCELLED"
            job.cancelOperationId = "past-cancel"
            job.refundRate = 0.9
            job.refundSnapshot = {schemaVersion = 1, MAT_FOREST_ESSENCE_UP = 6}
            job.goldRefundSnapshot = 108000
            pending:ReplaceData(data)
            saved = payloads()
            local before = payloads()
            assert(cancel("JOB_1", "past-cancel").ok)
            assert(cancel("JOB_1", "another-cancel").ok)
            assertUnchanged(before)
            assert(attempts == 0 and resources:GetData().gold == 0)
        """)

    def test_two_cancelled_jobs_each_receive_refund(self):
        self.lua.execute("""
            fixture()
            assert(cancel("JOB_1", "shared-cancel").ok)
            assert(resources:GetData().wallet.scout_ticket == 1)
            local afterFirst = payloads()
            local second = cancel("JOB_2", "shared-cancel")
            if second.ok then
                assert(pending:GetData().lifecycle.jobs.JOB_2.state == "CANCELLED")
                assert(resources:GetData().wallet.scout_ticket == 2, "second job cancelled without its refund")
            else
                assertUnchanged(afterFirst)
            end
        """)

    def test_cancelled_job_does_not_repay_for_another_request(self):
        self.lua.execute("""
            fixture()
            assert(cancel("JOB_1", "first-cancel").ok)
            local after = payloads()
            assert(cancel("JOB_1", "first-cancel").ok)
            assert(cancel("JOB_1", "another-cancel").ok)
            assertUnchanged(after)
            assert(attempts == 1 and resources:GetData().wallet.scout_ticket == 1)
        """)

    def test_save_failure_restores_then_refunds_once(self):
        self.lua.execute("""
            fixture()
            local before = payloads()
            saveFails = true
            local failed = cancel("JOB_1", "first-cancel")
            assert(not failed.ok and failed.code == "SAVE_FAILED")
            assertUnchanged(before)
            for key, value in pairs(before) do assert(saved[key] == value) end
            saveFails = false
            assert(cancel("JOB_1", "first-cancel").ok)
            assert(resources:GetData().wallet.scout_ticket == 1)
            assert(attempts == 2)
            local after = payloads()
            assert(cancel("JOB_1", "first-cancel").ok)
            assertUnchanged(after)
            assert(attempts == 2)
        """)

    def test_legacy_cancelled_job_receipt_and_new_job_remain_separate(self):
        self.lua.execute("""
            fixture()
            local data = pending:CreateWorkingCopy()
            local a = data.lifecycle.jobs.JOB_1
            a.state, a.cancelOperationId = "CANCELLED", "legacy-cancel"
            a.refundSnapshot, a.goldRefundSnapshot = {schemaVersion = 1, scout_ticket = 1}, 0
            pending:ReplaceData(data)
            local balance = resources:CreateWorkingCopy()
            balance.wallet.scout_ticket = 1
            balance.appliedOps["lifecycle-refund:legacy-cancel:wallet"] = true
            resources:ReplaceData(balance)
            saved = payloads()
            local before = payloads()
            assert(cancel("JOB_1", "legacy-cancel").ok)
            assertUnchanged(before)
            local second = cancel("JOB_2", "legacy-cancel")
            if second.ok then
                assert(resources:GetData().wallet.scout_ticket == 2, "legacy receipt swallowed new job refund")
            else
                assertUnchanged(before)
            end
        """)

    def test_legacy_client_id_cannot_collide_with_new_job_key(self):
        self.lua.execute("""
            fixture()
            local data = pending:CreateWorkingCopy()
            local b = data.lifecycle.jobs.JOB_2
            data.lifecycle.jobs.JOB_2 = nil
            b.jobId = "JOB_1000"
            data.lifecycle.jobs.JOB_1000 = b
            data.lifecycle.nextSequence = 1000
            local a = data.lifecycle.jobs.JOB_1
            a.state, a.cancelOperationId = "CANCELLED", "JOB_1000"
            a.refundSnapshot, a.goldRefundSnapshot = {schemaVersion = 1, scout_ticket = 1}, 0
            pending:ReplaceData(data)
            local balance = resources:CreateWorkingCopy()
            balance.wallet.scout_ticket = 1
            balance.appliedOps["lifecycle-refund:JOB_1000:wallet"] = true
            resources:ReplaceData(balance)
            saved = payloads()
            assert(_CoreSchemaLogic:IsOperationId("JOB_1000"))
            assert(cancel("JOB_1000", "fresh-cancel").ok)
            assert(resources:GetData().wallet.scout_ticket == 2, "old client key collided with server job key")
        """)



if __name__ == "__main__":
    unittest.main(verbosity=2)
