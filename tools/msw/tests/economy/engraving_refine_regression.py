"""Actual refine replay, receipt eviction and pre-write save rejection regressions.

Runs authored application, inventory, character, resource, catalog and UoW methods.
CSV hydration, JSON, Entity, client snapshot and atomic storage are local ports.
math.random is a counted deterministic input; the tier selection remains authored.
Native uncertain commits, RPC scheduling and Maker execution are not simulated.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness
from inventory_dismantle_regression import catalog_rows


class EngravingRefineRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("SkillEquipmentApplicationLogic", {"ApplyEngravingRefine", "Result", "IsEngravingTargetInRun"})
        self.h.load_class("SkillProjectionDomainLogic", {"AttachMasteryRefundResult"})
        self.h.load_class("PlayerInventoryComponent", {
            "ApplyEngravingRefine", "FindItem", "FindEngravable", "FindSoulStoneOwner", "GetData", "Hydrate",
            "CreateWorkingCopy", "RestorePayload", "ReplaceData"})
        self.h.load_class("PlayerInventorySupportLogic", {
            "BuildApplyEngravingRefine", "EnsureItemEngravingSockets", "HasPendingEngravingChoice"})
        self.h.load_class("CharacterDataComponent", {
            "BumpEquipmentVersion", "FindCharacter", "GetData", "Hydrate", "CreateWorkingCopy",
            "RestorePayload", "ReplaceData"})
        self.h.load_class("SkillEconomyCatalogLogic", {
            "EnsureLoaded", "GetEngravingRule", "ResolveValue",
            "RollEngravingTier", "GetRefineGoldCost", "GetProtectedRefineGoldCost"})
        self.h.load_class("SkillCatalogCodecLogic", {"CopyValue"})
        self.h.load_class("SkillGrowthRuleCatalogLogic", {"EnsureLoaded"})
        self.lua = self.h.lua
        economy = self.lua.globals()._SkillEconomyCatalogLogic
        economy.EngravingRules = self.lua.table_from({
            row["tier"]: {key: int(value) for key, value in row.items()
                          if key not in ("tier", "enabled")}
            for row in catalog_rows("EngravingRuleData.csv")}, recursive=True)
        economy.IsReady = True
        growth = self.lua.globals()._SkillGrowthRuleCatalogLogic
        growth.SystemRules = self.lua.table_from({
            row["ruleId"]: float(row["numberValue"])
            for row in catalog_rows("SkillSystemRuleData.csv") if row["numberValue"]})
        growth.IsReady = True
        policies = {row["policyKey"]: int(row["numberValue"])
                    for row in catalog_rows("PersistenceRuntimePolicyData.csv")
                    if row["valueType"] == "INTEGER"}
        self.lua.globals()._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
        self.lua.globals().resourceHistoryMax = policies["RESOURCE_OPERATION_HISTORY_MAX"]
        self.lua.execute('''
            app, inventory, resources, characters = _SkillEquipmentApplicationLogic,
                _PlayerInventoryComponent, _PlayerResourceComponent, _CharacterDataComponent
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
            inventory.Entity, resources.Entity, characters.Entity = owner, owner, owner
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                attemptedKeys = copy(keys)
                if saveFails then return false end
                -- Count/byte trimming runs at the aggregate persistence boundary,
                -- where the complete owner's run/job pin set is available.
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
            function payloads()
                return {Inventory = inventory.PayloadJson, Resources = resources.PayloadJson,
                    Characters = characters.PayloadJson}
            end
            function assertPayloads(expected)
                for key, value in pairs(payloads()) do
                    assert(value == expected[key], key .. " payload changed")
                end
            end
            function reloadSaved()
                inventory:Hydrate(saved.Inventory)
                resources:Hydrate(saved.Resources)
                characters:Hydrate(saved.Characters)
            end
            function fixture(gold)
                inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 7, capacity = 60,
                    items = {schemaVersion = 1, blade = {kind = "EQUIPMENT", slot = "WEAPON",
                        boundCharacterId = "hero", engravingSockets = {
                            {socketIndex = 1, optionType = "STAT_STR", tier = "T7", value = 3, occupied = true},
                            {socketIndex = 2, optionType = "", tier = "", value = 0, occupied = false},
                            {socketIndex = 3, optionType = "", tier = "", value = 0, occupied = false}}}},
                    equippedByCharacter = {schemaVersion = 1, hero = {weapon = "blade"}},
                    stackables = {schemaVersion = 1, engraving_refine_stone = 3},
                    appliedOps = {schemaVersion = 1}}))
                resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 3,
                    gold = gold or 50000, wallet = {schemaVersion = 1}, appliedOps = {schemaVersion = 1}}))
                characters:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 4,
                    characters = {{characterId = "hero", equipmentVersion = 2}}}))
                saveAttempts, saveFails, attemptedKeys = 0, false, {}
                manager.LoadSucceeded, coordinator.WriteInProgress = true, false
                saved, rolls, randomValue = payloads(), 0, 1
                math.random = function(low, high)
                    assert(low == 1 and high == 10000)
                    rolls = rolls + 1
                    return randomValue
                end
                cost = _SkillEconomyCatalogLogic:GetProtectedRefineGoldCost()
                basicCost = _SkillEconomyCatalogLogic:GetRefineGoldCost(false)
                assert(basicCost == 10000 and cost == 50000 and resourceHistoryMax == 64,
                    "update fixture for changed policy")
            end
            function refine(protect, version, socket, item)
                return app:ApplyEngravingRefine(owner, item or "blade", socket or 1,
                    protect ~= false, version or 7, "refine-one")
            end
            function assertRefined(protect)
                local data = inventory:GetData()
                local socket = data.items.blade.engravingSockets[1]
                assert(data.stackables.engraving_refine_stone == 2 and data.dataVersion == 8)
                assert(socket.optionType == "STAT_STR" and socket.tier == (protect and "T7" or "T1"))
                assert(socket.value == (protect and 3 or 1))
                assert(characters:GetData().characters[1].equipmentVersion == 3)
            end
        ''')

    def test_stone_worn_by_a_member_in_a_run_cannot_be_refined(self):
        # 2026-10-23: a dungeon equipment swap rebuilds the member's snapshot from the account, so a stone worn
        # by a run-locked member stays as it entered; nothing is spent or saved.
        self.lua.execute('''
            fixture()
            local data = inventory:GetData()
            data.growthDataVersion = 4
            data.soulStones = {schemaVersion = 1, ["soul-1"] = {soulStoneId = "soul-1", kind = "SOUL_STONE",
                color = "RED", engravingSockets = data.items.blade.engravingSockets}}
            data.equippedSoulStonesByCharacter = {schemaVersion = 1, hero = {red = "soul-1", blue = "", green = ""}}
            inventory:Hydrate(_HttpService:JSONEncode(data))
            local chars = characters:GetData()
            chars.characters[1].runLockId = "run-1"
            characters:Hydrate(_HttpService:JSONEncode(chars))
            local before = payloads()
            local result = refine(true, 7, 1, "soul-1")
            assert(result.code == "CHARACTER_RUN_LOCKED", result.code)
            assert(saveAttempts == 0 and rolls == 0)
            assertPayloads(before)
            chars.characters[1].runLockId = ""
            characters:Hydrate(_HttpService:JSONEncode(chars))
            assert(refine(true, 7, 1, "soul-1").code ~= "CHARACTER_RUN_LOCKED")
        ''')

    def test_missing_protection_price_rolls_back_without_spending_or_saving(self):
        self.lua.execute('''
            fixture()
            local before = payloads()
            _SkillGrowthRuleCatalogLogic.SystemRules.ENGRAVING_PROTECTED_REFINE_GOLD_COST = nil
            local result = refine(true)
            assert(not result.ok and result.code == 'LOAD_NOT_READY')
            assertPayloads(before)
            assert(saveAttempts == 0)
        ''')

    def test_missing_basic_price_rolls_back_without_spending_or_saving(self):
        self.lua.execute('''
            fixture()
            local before = payloads()
            _SkillGrowthRuleCatalogLogic.SystemRules.ENGRAVING_REFINE_GOLD_COST = nil
            local result = refine(false)
            assert(not result.ok and result.code == 'LOAD_NOT_READY')
            assertPayloads(before)
            assert(saveAttempts == 0)
        ''')

    def test_both_modes_require_the_full_price_and_accept_exact_balance(self):
        for protected in (False, True):
            with self.subTest(protected=protected):
                self.lua.globals().protected = protected
                self.lua.execute('''
                    fixture()
                    local price = protected and cost or basicCost
                    fixture(price - 1)
                    local before = payloads()
                    local rejected = refine(protected)
                    assert(not rejected.ok and rejected.code == "GOLD_LOW")
                    assertPayloads(before)
                    assert(saveAttempts == 0)
                    fixture(price)
                    assert(refine(protected).ok)
                    assertRefined(protected)
                    assert(resources:GetData().gold == 0)
                    assert(saveAttempts == 1 and #attemptedKeys == 3)
                ''')

    def test_success_and_immediate_duplicate_preserve_single_charge(self):
        for protected in (False, True):
            with self.subTest(protected=protected):
                self.lua.globals().protected = protected
                self.lua.execute('''
                    fixture()
                    assert(refine(protected).ok)
                    assertRefined(protected)
                    assert(resources:GetData().gold == 50000 - (protected and cost or basicCost))
                    local before = payloads()
                    assert(refine(protected).ok)
                    assertPayloads(before)
                    assert(saveAttempts == 1 and rolls == 1)
                    assert(#attemptedKeys == 3)
                ''')

    def test_save_rejection_restores_all_owners_and_retry_charges_once(self):
        for protected in (False, True):
            with self.subTest(protected=protected):
                self.lua.globals().protected = protected
                self.lua.execute('''
                    fixture()
                    local before = payloads()
                    saveFails = true
                    local rejected = refine(protected)
                    assert(not rejected.ok and rejected.code == "SAVE_FAILED" and rejected.version == 7)
                    assertPayloads(before)
                    for key, value in pairs(before) do assert(saved[key] == value) end
                    assert(inventory.CachedData == nil and characters.CachedData == nil)
                    saveFails = false
                    assert(refine(protected).ok)
                    assertRefined(protected)
                    assert(resources:GetData().gold == 50000 - (protected and cost or basicCost))
                    reloadSaved()
                    before = payloads()
                    assert(refine(protected).ok)
                    assertPayloads(before)
                    assert(saveAttempts == 2 and rolls == 2)
                ''')

    def test_rejections_leave_payloads_unchanged(self):
        for case, code in (
                ("stale", "VERSION_CONFLICT"), ("locked", "ITEM_LOCKED"),
                ("choice", "ITEM_LOCKED"), ("empty", "SOCKET_EMPTY_CANNOT_REFINE"),
                ("stone", "REFINE_STONE_LOW"), ("socket", "SOCKET_INDEX_INVALID"),
                ("item", "ITEM_NOT_FOUND"), ("gold", "GOLD_LOW"),
                ("busy", "PERSISTENCE_NOT_READY")):
            with self.subTest(case=case):
                self.lua.globals().case, self.lua.globals().code = case, code
                self.lua.execute('''
                    fixture(case == "gold" and 49999 or 50000)
                    local data = inventory:CreateWorkingCopy()
                    if case == "locked" then data.items.blade.locked = true end
                    if case == "choice" then data.pendingEngravingChoice = {itemInstanceId = "blade"} end
                    if case == "stone" then data.stackables.engraving_refine_stone = 0 end
                    inventory:ReplaceData(data)
                    if case == "busy" then coordinator.WriteInProgress = true end
                    local before = payloads()
                    local rejected = refine(true, case == "stale" and 6 or 7,
                        case == "socket" and 4 or (case == "empty" and 2 or 1),
                        case == "item" and "missing" or "blade")
                    assert(not rejected.ok and rejected.code == code)
                    assertPayloads(before)
                    assert(saveAttempts == 0)
                ''')

    def test_evicted_cost_receipt_replay_is_free_and_successful(self):
        for reload in (False, True):
            for low_balance in (False, True):
                with self.subTest(reload=reload, low_balance=low_balance):
                    self.lua.globals().reload, self.lua.globals().lowBalance = reload, low_balance
                    self.lua.execute('''
                        fixture(lowBalance and 60000 or 100000)
                        assert(refine().ok)
                        assertRefined(true)
                        for index = 1, resourceHistoryMax do
                            assert(resources:AddGoldOnce("intervening-" .. tostring(index), 1).ok)
                        end
                        assert(manager:SaveDomainsAtomicAndWait({"Resources"}, "INTERVENING_ECONOMY"))
                        assert(resources:GetData().appliedOps["refine-protect:refine-one"] == nil)
                        assert(inventory:GetData().appliedOps["refine-one"] == true)
                        if reload then reloadSaved() end
                        local before = payloads()
                        local duplicate = refine()
                        assert(duplicate.ok, "completed refine replay was rejected: " .. duplicate.code)
                        assertPayloads(before)
                        assertRefined(true)
                        assert(saveAttempts == 2 and rolls == 1, "duplicate saved or rerolled")
                    ''')

    def test_completed_unprotected_action_cannot_later_buy_protection(self):
        self.lua.execute('''
            fixture()
            assert(refine(false).ok)
            assertRefined(false)
            local before = payloads()
            assert(refine(true).ok)
            assertPayloads(before)
            assertRefined(false)
            assert(saveAttempts == 1 and rolls == 1)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
