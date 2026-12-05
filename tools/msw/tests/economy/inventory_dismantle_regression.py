"""Actual dismantle guards, UoW rollback and replay after resource-receipt eviction.

Uses authored application/component/support/UoW methods. Catalog dictionaries are
hydrated from current CSV inputs; their loader validation is outside this test.
JSON, Entity, client snapshot and atomic persistence are explicit local ports.
The save failure occurs before writes; native uncertain commit and RPC scheduling
are not simulated. Intervening economy work uses the actual AddGoldOnce writer.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


def catalog_rows(name):
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(
            encoding="utf-8-sig", newline="") as source:
        return [row for row in csv.DictReader(source) if row.get("enabled") == "true"]


class InventoryDismantleRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("SkillEquipmentApplicationLogic", {"DismantleEquipment", "Result"})
        self.h.load_class("SkillProjectionDomainLogic", {"AttachMasteryRefundResult"})
        self.h.load_class("PlayerInventoryComponent", {
            "DismantleEquipment", "FindEquippedOwner", "GetData", "Hydrate",
            "CreateWorkingCopy", "RestorePayload", "ReplaceData"})
        self.h.load_class("PlayerInventorySupportLogic", {"FindEquippedOwner", "HasPendingEngravingChoice", "IsBasicGear"})
        self.h.load_class("InventoryOperationCatalogLogic", {
            "GetDismantleReward", "GetRuleInteger", "EnsureLoaded", "CopyValue"})
        self.h.load_class("ResourceLedgerCatalogLogic")
        # Dismantle pays through the ledger: equipment sales pay only the gold scalar.
        self.h.load_class("ResourceLedgerDomainLogic", {"Classify", "ResolveStore"})
        self.h.load_class("ResourceLedgerSupportLogic", {"Grant", "BuildOperationId", "FailWithMutated"})
        self.lua = self.h.lua
        inventory_rules = {row["ruleKey"]: {"value": int(row["value"])}
                           for row in catalog_rows("InventoryOperationRuleData.csv")}
        rewards = {}
        for row in catalog_rows("EquipmentDismantleRewardData.csv"):
            rewards.setdefault(int(row["equipmentLevel"]), {})[row["rewardId"]] = int(row["amount"])
        inventory_catalog = self.lua.globals()._InventoryOperationCatalogLogic
        inventory_catalog.RulesByKey = self.lua.table_from(inventory_rules, recursive=True)
        inventory_catalog.DismantleRewardsByLevel = self.lua.table_from(rewards, recursive=True)
        inventory_catalog.DismantleLevelMin = min(rewards)
        inventory_catalog.DismantleLevelMax = max(rewards)
        inventory_catalog.StackablesById, inventory_catalog.StackableOrder = self.lua.table(), self.lua.table()
        inventory_catalog.CatalogReady = True
        entries = {row["itemId"]: {"store": row["store"]} for row in catalog_rows("ResourceLedgerData.csv")}
        ledger = self.lua.globals()._ResourceLedgerCatalogLogic
        ledger.EntriesById = self.lua.table_from(entries, recursive=True)
        ledger.OrderedIds, ledger.IdsByStore, ledger.IsReady = self.lua.table_from(list(entries)), self.lua.table(), True
        policies = {row["policyKey"]: int(row["numberValue"]) for row in catalog_rows("PersistenceRuntimePolicyData.csv")
                    if row["valueType"] == "INTEGER"}
        self.lua.globals()._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
        self.lua.globals().resourceHistoryMax = policies["RESOURCE_OPERATION_HISTORY_MAX"]
        self.lua.execute('''
            app, inventory, resources = _SkillEquipmentApplicationLogic, _PlayerInventoryComponent, _PlayerResourceComponent
            characters = { marker = "unchanged" }
            coordinator = { _T = {}, WriteInProgress = false, MarkDomainDirty = function() end }
            manager = { LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
                BuildClientSnapshotJson = function() return "{}" end }
            owner = { GetComponent = function(self, name)
                if name == "script.PlayerInventoryComponent" then return inventory end
                if name == "script.PlayerResourceComponent" then return resources end
                if name == "script.CharacterDataComponent" then return characters end
                if name == "script.PlayerDBManagerComponent" then return manager end
                if name == "script.PlayerSaveCoordinatorComponent" then return coordinator end
            end }
            inventory.Entity, resources.Entity = owner, owner
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                attemptedKeys = copy(keys)
                if saveFails then return false end
                -- Use the real aggregate boundary; individual writers cannot
                -- decide eviction before the owner's complete pins are known.
                for _, key in ipairs(keys) do
                    if key == "Resources" then assert(resources:PrepareForPersistence({}, {}).ok) end
                end
                local pending = {}
                for _, key in ipairs(keys) do
                    local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor(key)
                    pending[key] = owner:GetComponent(descriptor.componentType).PayloadJson
                end
                for key, value in pairs(pending) do saved[key] = value end
                return true
            end
            function fixture()
                inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 7, capacity = 60,
                    items = {schemaVersion = 1, blade = {kind = "EQUIPMENT", slot = "WEAPON",
                        equipmentLevel = 4, boundCharacterId = "", decomposable = true, accountBound = false}},
                    equippedByCharacter = {schemaVersion = 1}, stackables = {schemaVersion = 1},
                    appliedOps = {schemaVersion = 1}}))
                resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 3, gold = 100,
                    wallet = {schemaVersion = 1, low_ore = 10, high_ore = 2, rare_resource = 0, expedition_token = 5},
                    appliedOps = {schemaVersion = 1}}))
                saveAttempts, saveFails, attemptedKeys = 0, false, {}
                expectedGold = 100 + 3000
                saved = {Inventory = inventory.PayloadJson, Resources = resources.PayloadJson}
            end
            function dismantle(action, version, item)
                return app:DismantleEquipment(owner, item or "blade", version or 7, action or "dismantle-one")
            end
            function reloadSaved()
                inventory:Hydrate(saved.Inventory)
                resources:Hydrate(saved.Resources)
            end
            function assertSinglePayout()
                local wallet = resources:GetData().wallet
                -- Level 4 sells for 3000 mesos; materials and tokens remain unchanged.
                assert(wallet.low_ore == 10 and wallet.high_ore == 2
                    and wallet.rare_resource == 0 and wallet.expedition_token == 5
                    and resources:GetData().gold == expectedGold,
                    "dismantle payout was not exactly once")
            end
        ''')

    def test_sale_price_table_and_gold_only_payout(self):
        expected = [1000, 1500, 2000, 3000, 4500, 7000, 10000, 30000, 50000, 100000]
        rows = catalog_rows("EquipmentDismantleRewardData.csv")
        self.assertEqual(len(rows), 10)
        self.assertEqual({row["rewardId"] for row in rows}, {"gold"})
        for level, amount in enumerate(expected, 1):
            self.lua.globals().saleLevel = level
            self.lua.globals().salePrice = amount
            self.lua.execute('''
                fixture()
                local data = inventory:CreateWorkingCopy()
                data.items.blade.equipmentLevel = saleLevel
                inventory:ReplaceData(data)
                local result = dismantle()
                assert(result.ok and inventory:GetData().items.blade == nil)
                expectedGold = 100 + salePrice
                assertSinglePayout()
            ''')

    def test_guards_reject_without_deletion_payout_or_save(self):
        for case, expected in (
                ("stale", "VERSION_CONFLICT"), ("slots", "ITEM_EQUIPPED"),
                ("bound", "ITEM_EQUIPPED"), ("locked", "ITEM_LOCKED"),
                ("choice", "ITEM_LOCKED"), ("account_bound", "ITEM_NOT_DISMANTLABLE")):
            with self.subTest(case=case):
                self.lua.globals().guardCase, self.lua.globals().expectedCode = case, expected
                self.lua.execute('''
                    fixture()
                    local data = inventory:CreateWorkingCopy()
                    if guardCase == "slots" then data.equippedByCharacter.hero = {weapon = "blade"} end
                    if guardCase == "bound" then data.items.blade.boundCharacterId = "hero" end
                    if guardCase == "locked" then data.items.blade.locked = true end
                    if guardCase == "choice" then data.pendingEngravingChoice = {itemInstanceId = "blade"} end
                    if guardCase == "account_bound" then data.items.blade.accountBound = true end
                    inventory:ReplaceData(data)
                    local beforeInventory, beforeResources = inventory.PayloadJson, resources.PayloadJson
                    local held = inventory:GetData()
                    local result = dismantle("guard", guardCase == "stale" and 6 or 7)
                    assert(not result.ok and result.code == expectedCode)
                    assert(inventory.PayloadJson == beforeInventory and resources.PayloadJson == beforeResources)
                    assert(held.items.blade ~= nil and inventory:GetData().items.blade ~= nil)
                    assert(saveAttempts == 0 and characters.marker == "unchanged")
                ''')

    def test_starting_and_recruit_gear_sell_like_drops_but_package_weapon_does_not(self):
        # 2026-10-09: basic gear keeps its stored accountBound flag yet sells; the paid package weapon stays bound.
        for item_id, expected in (("starter-guardian-weapon", "OK"), ("recruit-SCOUT_JOB_2-armor", "OK"),
                                  ("starter-package-weapon", "ITEM_NOT_DISMANTLABLE")):
            with self.subTest(item=item_id):
                self.lua.globals().basicId, self.lua.globals().expectedCode = item_id, expected
                self.lua.execute('''
                    fixture()
                    local data = inventory:CreateWorkingCopy()
                    data.items[basicId] = {kind = "EQUIPMENT", slot = "WEAPON", equipmentLevel = 4,
                        boundCharacterId = "", decomposable = false, accountBound = true}
                    data.items.blade = nil
                    inventory:ReplaceData(data)
                    local result = dismantle("basic", 7, basicId)
                    assert(result.code == expectedCode, tostring(result.code))
                    assert((inventory:GetData().items[basicId] == nil) == (expectedCode == "OK"))
                ''')

    def test_save_rejection_rolls_back_both_owners_and_retry_pays_once(self):
        self.lua.execute('''
            fixture()
            local beforeInventory, beforeResources = inventory.PayloadJson, resources.PayloadJson
            saveFails = true
            local result = dismantle()
            assert(not result.ok and result.code == "SAVE_FAILED" and result.version == 7)
            assert(#attemptedKeys == 2 and attemptedKeys[1] == "Inventory" and attemptedKeys[2] == "Resources")
            assert(inventory.PayloadJson == beforeInventory and resources.PayloadJson == beforeResources)
            assert(inventory.CachedData == nil and resources.CachedData == nil)
            assert(saved.Inventory == beforeInventory and saved.Resources == beforeResources)
            assert(inventory:GetData().items.blade ~= nil and inventory:GetData().dataVersion == 7)
            saveFails = false
            assert(dismantle().ok)
            assert(saveAttempts == 2 and inventory:GetData().items.blade == nil)
            assertSinglePayout()
            reloadSaved()
            assert(dismantle().ok and saveAttempts == 2)
            assertSinglePayout()
        ''')

    def test_gold_range_failure_restores_removed_item_and_retry_succeeds(self):
        self.lua.execute('''
            fixture()
            local data = resources:CreateWorkingCopy()
            data.gold = 9007199254740991
            resources:ReplaceData(data)
            local beforeInventory, beforeResources = inventory.PayloadJson, resources.PayloadJson
            local result = dismantle()
            assert(not result.ok and result.code == "GOLD_RANGE_INVALID")
            assert(inventory.PayloadJson == beforeInventory and resources.PayloadJson == beforeResources)
            assert(inventory:GetData().items.blade ~= nil and saveAttempts == 0)
            data = resources:CreateWorkingCopy()
            data.gold = 100
            resources:ReplaceData(data)
            assert(dismantle().ok and saveAttempts == 1)
            assertSinglePayout()
        ''')

    def test_reused_action_for_different_item_is_rejected(self):
        self.lua.execute('''
            fixture()
            local data = inventory:CreateWorkingCopy()
            data.items.second = copy(data.items.blade)
            inventory:ReplaceData(data)
            assert(dismantle().ok)
            local beforeInventory, beforeResources = inventory.PayloadJson, resources.PayloadJson
            local denied = dismantle("dismantle-one", 8, "second")
            assert(not denied.ok and denied.code == "OPERATION_ID_REUSED")
            assert(inventory.PayloadJson == beforeInventory and resources.PayloadJson == beforeResources)
            assert(inventory:GetData().items.second ~= nil and saveAttempts == 1)
        ''')

    def test_replay_after_resource_receipt_eviction_cannot_pay_again(self):
        for reload in (False, True):
            with self.subTest(reload_saved=reload):
                self.lua.globals().reloadBeforeReplay = reload
                self.lua.execute('''
                    fixture()
                    assert(dismantle().ok)
                    assertSinglePayout()
                    for index = 1, resourceHistoryMax do
                        assert(resources:AddGoldOnce("other-economy-" .. tostring(index), 1).ok)
                    end
                    expectedGold = expectedGold + resourceHistoryMax
                    assert(manager:SaveDomainsAtomicAndWait({"Resources"}, "INTERVENING_ECONOMY"))
                    for _, key in ipairs({"equipment-dismantle-reward:dismantle-one:gold",
                            "equipment-dismantle-reward:dismantle-one:wallet"}) do
                        assert(resources:GetData().appliedOps[key] == nil, "real writer did not evict receipt " .. key)
                    end
                    assert(inventory:GetData().dismantleReceipts["dismantle-one"] ~= nil)
                    if reloadBeforeReplay then reloadSaved() end
                    local beforeInventory, beforeResources = inventory.PayloadJson, resources.PayloadJson
                    local result = dismantle()
                    assert(result.ok, "committed duplicate should still return success")
                    assertSinglePayout()
                    assert(inventory.PayloadJson == beforeInventory and resources.PayloadJson == beforeResources)
                    assert(saveAttempts == 2, "duplicate caused another persistence write")
                ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
