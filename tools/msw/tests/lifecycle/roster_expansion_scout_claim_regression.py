"""Roster-slot purchase unlocks the same account's pending scout claim.

Actual CommerceApplication/CommerceEntitlement/ShopPurchaseSupport, character
capacity readers, FacilityJobApplication/PendingJob claim and UoW bodies execute
in the host harness. CSV prices and roster limits come from the checkout.
ScoutInstantDeadlineRegression.setUp supplies shared deterministic ports only;
its tests are not inherited. Entity/clock/CSV cache hydration, recruit generation,
weapon construction, quest/achievement draining and atomic storage remain ports.
Shop and facility response presentation are ports. No Bridge/FIFO, full catalog
validation, native payment, durable storage/reconnect or Maker coverage is claimed.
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import scout_instant_deadline_regression as scout_ports


class RosterExpansionScoutClaimRegression(unittest.TestCase):
    def setUp(self):
        scout_ports.ScoutInstantDeadlineRegression.setUp(self)
        for name, methods in {
            "CommerceEntitlementDomainLogic": {"PurchaseShopProductState", "BuildShopSnapshot"},
            "CommerceShopPurchaseSupportLogic": None,
            "EntitlementStateDomainLogic": {"EnsureData"},
            "FacilityJobApplicationLogic": {"ClaimLifecycleJob"},
            "CharacterMetaDomainLogic": {"PrepareRetirementSnapshot"},
        }.items():
            self.h.load_class(name, methods)
        install_lifecycle_retention(self.h)
        # CommerceApplication, MonetizationCatalog, resource receipts, crystal
        # split and UoW are already authored methods loaded by create_harness.
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ShopProductData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            row = next(r for r in csv.DictReader(source) if r["productId"] == "CASH_ROSTER_SLOT")
        product = dict(row)
        for key in ("sortOrder", "price", "quantity", "maxOrderQuantity"):
            product[key] = int(row[key])
        product["enabled"] = row["enabled"] == "true"
        self.assertTrue(product["enabled"])
        self.assertEqual(("dimension_crystal", "ROSTER_SLOT", 5, 1, 15),
                         tuple(product[k] for k in ("currencyKey", "grantKind", "price", "quantity", "maxOrderQuantity")))
        self.lua.globals().rosterProduct = self.lua.table_from(product)
        self.lua.execute("""
            local catalog = _MonetizationCatalogLogic
            catalog.CatalogReady = true
            catalog.ShopProducts = {rosterProduct}
            catalog.ShopProductById = {[rosterProduct.productId] = rosterProduct}
            catalog.WalletDefaults = {dimension_crystal = 0}
            _StarterPackageDomainLogic = {WeaponChoices = function() return {} end}
            _SystemTextCatalogLogic = {Format = function(_, key, args)
                return key .. ':' .. tostring(args.quantity or '') end}
            function _CommerceApplicationLogic:BuildClientShopSnapshot(snapshot)
                return snapshot -- Output-only presentation port.
            end
            owner.PlayerComponent.ProfileCode = 'roster-fixture'
            manager.BuildClientSnapshotJson = function() return '{}' end
            components['script.PlayerCoreDataComponent'] = {GetData = function() return {} end}

            function rosterFixture(balance, extraSlots)
                fixture(0, 'READY', 3)
                local data = characters:CreateWorkingCopy()
                local base = _CharacterGenerationCatalogLogic:GetRosterBaseCapacity()
                assert(base == 15 and _CharacterGenerationCatalogLogic:GetRosterMaxExtraSlots() == 15)
                for i = 1, base do data.characters[i] = {characterId = 'owned-' .. i, retired = false} end
                if extraSlots ~= nil then data.characterMeta = {schemaVersion = 1,
                    rosterBaseCapacity = base, rosterExtraSlots = extraSlots} end
                characters:ReplaceData(data)
                data = resources:CreateWorkingCopy()
                data.wallet.dimension_crystal = balance
                -- Initialize convenience on a working copy with the actual normalizer,
                -- so rejected orders can be compared byte-for-byte to the prepared input.
                assert(_EntitlementStateDomainLogic:EnsureData(data, DateTime.UtcNow.Elapsed).ok)
                resources:ReplaceData(data)
                data = pending:CreateWorkingCopy()
                data.lifecycle.nextSequence = 1
                data.lifecycle.jobs.JOB_1.scoutSlotIndex = 1
                data.lifecycle.jobs.JOB_1.costSnapshot = {scout_ticket = 1}
                pending:ReplaceData(data)
                failedReason, commits = '', 0
                initial, saved = payloads(), payloads()
            end
            function newPurchaseId(suffix)
                return 'shop-v' .. tostring(resources:GetData().dataVersion) .. ':' .. suffix
            end
            function buy(quantity, actionId)
                local envelope = _CommerceApplicationLogic:PurchaseShopProduct(owner,
                    rosterProduct.productId, quantity, actionId)
                return envelope, _HttpService:JSONDecode(envelope.payloadJson).result
            end
            function claimRecruit()
                return _FacilityJobApplicationLogic:ClaimLifecycleJob(owner, 'JOB_1', 'claim-capacity')
            end
            function capacity()
                return characters:ValidateRosterCapacity(0).capacity
            end
            function assertSaved()
                for key, value in pairs(payloads()) do assert(saved[key] == value, key .. ' not saved') end
            end
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                local selected = {}
                for _, key in ipairs(keys) do selected[key] = true end
                local current = payloads()
                for key, value in pairs(current) do
                    if value ~= saved[key] then assert(selected[key], key .. ' omitted from atomic save') end
                end
                if reason == 'SHOP_PURCHASE' then
                    assert(selected.Resources and selected.Characters, 'purchase participants missing')
                else
                    assert(reason == 'LIFECYCLE_CLAIM', reason)
                    assert(selected.PendingJobs and selected.Characters and selected.Inventory
                        and selected.GameplayFactOutbox and selected.QuestProgress and selected.AchievementProgress)
                end
                if failedReason == reason then return false end
                for _, key in ipairs(keys) do saved[key] = current[key] end
                commits = commits + 1
                return true
            end
        """)

    def tearDown(self):
        scout_ports.ScoutInstantDeadlineRegression.tearDown(self)

    def test_purchase_opens_full_roster_claim_then_both_receipts_replay(self):
        self.lua.execute("""
            rosterFixture(5)
            assert(capacity() == 15)
            local blocked = claimRecruit()
            assert(not blocked.ok and blocked.code == 'ROSTER_CAPACITY_FULL', blocked.code)
            assertUnchanged(initial)
            assert(generated == 0 and saveAttempts == 0)
            local actionId = newPurchaseId('one-slot')
            local bought, result = buy(1, actionId)
            assert(bought.ok and result.characterMutated and result.totalPrice == 5)
            assert(capacity() == 16 and characters:GetData().characterMeta.rosterExtraSlots == 1)
            assert(resources:GetData().wallet.dimension_crystal == 0)
            assert(resources:GetData().appliedOps['shop-purchase:' .. actionId] == 'CASH_ROSTER_SLOT:1')
            assert(#characters:GetData().characters == 15 and pending:GetData().lifecycle.jobs.JOB_1.state == 'READY')
            assertSaved()
            local claimed = claimRecruit(); assert(claimed.ok, claimed.code)
            assert(#characters:GetData().characters == 16 and capacity() == 16)
            local members = {}
            for _, member in ipairs(characters:GetData().characters) do members[member.characterId] = true end
            for i = 1, 15 do assert(members['owned-' .. i]) end
            assert(members.SCOUT_JOB_1 and pending:GetData().lifecycle.jobs.JOB_1.state == 'CLAIMED')
            assert(#inventory:GetData().items == 1 and generated == 1 and prepareDrainCalls == 1)
            assert(commits == 2 and saveAttempts == 2); assertSaved()
            local after = payloads()
            local retry, replay = buy(1, actionId)
            assert(retry.ok and replay.duplicate and not replay.mutated)
            assert(claimRecruit().ok); assertUnchanged(after)
            assert(commits == 2 and saveAttempts == 2 and generated == 1 and prepareDrainCalls == 1)
        """)

    def test_last_slot_and_batch_maximum_do_not_overcharge(self):
        for extra, quantity, balance in ((14, 1, 5), (0, 15, 75)):
            with self.subTest(extra=extra, quantity=quantity):
                self.lua.execute(f"""
                    rosterFixture({balance}, {extra})
                    local actionId = newPurchaseId('cap')
                    local bought, result = buy({quantity}, actionId)
                    assert(bought.ok and result.totalPrice == {balance}, bought.code)
                    assert(capacity() == 30 and characters:GetData().characterMeta.rosterExtraSlots == 15)
                    assert(resources:GetData().wallet.dimension_crystal == 0)
                    assert(commits == 1); assertSaved()
                    local after = payloads()
                    local rejected = buy(1, newPurchaseId('beyond-cap'))
                    assert(not rejected.ok and rejected.code == 'ROSTER_CAPACITY_MAX', rejected.code)
                    assertUnchanged(after); assert(commits == 1 and saveAttempts == 1)
                    local retry, replay = buy({quantity}, actionId)
                    assert(retry.ok and replay.duplicate); assertUnchanged(after)
                """)

    def test_insufficient_balance_and_excess_batch_leave_claim_blocked(self):
        for balance, extra, quantity, code in (
                (4, 0, 1, "RESOURCE_LOW_dimension_crystal"),
                (1000, 0, 16, "SHOP_QUANTITY_INVALID"),
                (1000, 14, 2, "SHOP_QUANTITY_INVALID")):
            with self.subTest(code=code, extra=extra):
                self.lua.execute(f"""
                    rosterFixture({balance}, {extra})
                    local rejected = buy({quantity}, newPurchaseId('rejected'))
                    assert(not rejected.ok and rejected.code == '{code}', rejected.code)
                    assertUnchanged(initial); assert(commits == 0 and saveAttempts == 0)
                    assert(pending:GetData().lifecycle.jobs.JOB_1.state == 'READY')
                    assert(characters:GetData().characterMeta.rosterExtraSlots == {extra})
                """)
        self.lua.execute("""
            rosterFixture(4)
            assert(not buy(1, newPurchaseId('short')).ok)
            local blocked = claimRecruit()
            assert(not blocked.ok and blocked.code == 'ROSTER_CAPACITY_FULL')
            assertUnchanged(initial); assert(generated == 0 and saveAttempts == 0)
        """)

    def test_purchase_save_failure_rolls_back_then_same_request_grants_once(self):
        self.lua.execute("""
            rosterFixture(10)
            local actionId = newPurchaseId('save-retry')
            failedReason = 'SHOP_PURCHASE'
            local rejected = buy(1, actionId)
            assert(not rejected.ok and rejected.code == 'SAVE_FAILED', rejected.code)
            assertUnchanged(initial); assert(capacity() == 15 and commits == 0 and saveAttempts == 1)
            assert(resources:GetData().appliedOps['shop-purchase:' .. actionId] == nil)
            assert(claimRecruit().code == 'ROSTER_CAPACITY_FULL')
            assertUnchanged(initial)
            failedReason = ''
            assert(buy(1, actionId).ok)
            assert(capacity() == 16 and resources:GetData().wallet.dimension_crystal == 5)
            assert(commits == 1 and saveAttempts == 2); assertSaved()
            local after = payloads()
            local retry, result = buy(1, actionId)
            assert(retry.ok and result.duplicate); assertUnchanged(after)
            assert(commits == 1 and saveAttempts == 2)
        """)

    def test_claim_save_failure_preserves_purchased_slot_and_claimable_job(self):
        self.lua.execute("""
            rosterFixture(5)
            local actionId = newPurchaseId('claim-retry')
            assert(buy(1, actionId).ok)
            local afterPurchase = payloads()
            failedReason = 'LIFECYCLE_CLAIM'
            local rejected = claimRecruit()
            assert(not rejected.ok and rejected.code == 'SAVE_FAILED', rejected.code)
            assertUnchanged(afterPurchase); assertSaved()
            assert(capacity() == 16 and #characters:GetData().characters == 15)
            assert(resources:GetData().wallet.dimension_crystal == 0)
            assert(pending:GetData().lifecycle.jobs.JOB_1.state == 'READY' and #inventory:GetData().items == 0)
            assert(commits == 1 and saveAttempts == 2)
            assert(#security_error_logs == 1 and security_error_logs[1] ==
                'DE-PERSIST MUTATION_ACK_FAILED domain=PendingJobs', 'unexpected failure logs')
            security_error_logs = {} -- The single asserted injected-save error is expected.
            failedReason = ''
            assert(claimRecruit().ok)
            assert(#characters:GetData().characters == 16 and #inventory:GetData().items == 1)
            assert(commits == 2 and saveAttempts == 3); assertSaved()
            local after = payloads()
            assert(claimRecruit().ok); assertUnchanged(after)
            local retry, result = buy(1, actionId)
            assert(retry.ok and result.duplicate); assertUnchanged(after)
            assert(commits == 2 and saveAttempts == 3)
        """)

    def test_completed_purchase_rejects_changed_quantity_without_mutation(self):
        self.lua.execute("""
            rosterFixture(100)
            local actionId = newPurchaseId('fingerprint')
            assert(buy(1, actionId).ok)
            local after = payloads()
            local rejected = buy(2, actionId)
            assert(not rejected.ok and rejected.code == 'OPERATION_ID_REUSED', rejected.code)
            assertUnchanged(after); assert(capacity() == 16 and commits == 1 and saveAttempts == 1)
        """)


if __name__ == "__main__":
    unittest.main()
