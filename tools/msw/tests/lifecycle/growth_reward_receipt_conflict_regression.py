"""A retained inventory receipt cannot consume a different unresolved growth offer.

Actual application, character receipt policy, single-item inventory grant, and
UoW execute. Growth candidate generation and native/catalog/storage/snapshot
are explicit host ports. Existing saved keys/receipts are never migrated away.
"""
from pathlib import Path
import csv
import json
import sys
import unittest

from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue, property_initializers


class GrowthRewardReceiptConflictRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        g = self.lua.globals()

        def load(name, relative, selected=None):
            obj = self.lua.table()
            g["_" + name] = obj
            source = (ROOT / relative).read_text(encoding="utf-8-sig")
            for field, expression in property_initializers(source):
                obj[field] = self.lua.eval(expression)
            for method, params, body in method_bodies(source):
                if selected is None or method in selected:
                    names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]
                    lowered = lower_continue(lower_compound_assignments(body))
                    obj[method] = self.lua.eval("function(self" +
                        (", " + ", ".join(names) if names else "") + ")\n" + lowered + "\nend")

        load("GrowthApplicationLogic", "RootDesk/MyDesk/Facility/Application/GrowthApplicationLogic.mlua",
             {"ResolveSkillChoice", "RejectSkillChoice", "ResolveLevelUpMode", "FindCharacterInData", "Result",
                 "LoadCharacterDraft", "GrantPendingChoiceReward", "CommitChoice", "SetCustomPolicy"})
        load("PlayerInventoryComponent", "RootDesk/MyDesk/Inventory/PlayerInventoryComponent.mlua", {"AddStackableOnce"})
        # AddStackableOnce drops dungeon-only identities through the authored catalog predicate.
        load("InventoryOperationCatalogLogic", "RootDesk/MyDesk/Inventory/Catalog/InventoryOperationCatalogLogic.mlua",
             {"IsDungeonOnlyItem", "IsDungeonOnlyFlower"})
        load("CharacterPersistencePolicyLogic", "RootDesk/MyDesk/Character/Policy/CharacterPersistencePolicyLogic.mlua")
        load("PersistenceUnitOfWorkLogic", "RootDesk/MyDesk/Shared/Persistence/PersistenceUnitOfWorkLogic.mlua",
             {"Begin", "Rollback", "ChangedEntries", "Commit", "CanBufferExploration"})
        load("PersistenceResiliencePortLogic", "RootDesk/MyDesk/Shared/Persistence/PersistenceResiliencePortLogic.mlua")
        load("ReleasedOwnedWritePolicyLogic", "RootDesk/MyDesk/Shared/Persistence/ReleasedOwnedWritePolicyLogic.mlua")
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/SkillSystemRuleData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            g.mastery_max = next(int(row["numberValue"]) for row in csv.DictReader(stream)
                                 if row["ruleId"] == "MASTERY_MAX_LEVEL")

        def unpack(value):
            if lua_type(value) != "table":
                return value
            keys = list(value.keys())
            if keys and all(isinstance(k, (int, float)) for k in keys):
                return [unpack(value[i]) for i in range(1, len(keys) + 1)]
            return {str(key): unpack(item) for key, item in value.items()}

        g._HttpService = self.lua.table_from({
            "JSONEncode": lambda _, value: json.dumps(unpack(value), sort_keys=True),
            "JSONDecode": lambda _, raw: self.lua.table_from(json.loads(raw), recursive=True),
        })
        self.lua.execute("""
            log, log_error = function() end, function() end
            _UtilLogic = {NewGuid = function() return 'host-growth-uow' end}
            _PersistenceHooksLogic = {SaveCoordinatorState = function()
                return {present = true, writeInProgress = false} end}
            _PersistenceDomainRegistryLogic = {CharactersKey = 'Characters', InventoryKey = 'Inventory',
                GetDescriptor = function(self, key) return {componentType = 'script.' .. key} end}
            _PersistenceRuntimePolicyCatalogLogic = {GetInteger = function() return 4 end}
            _SkillGrowthRuleCatalogLogic={GetMasteryMaxLevel=function()return mastery_max end}
            _PersistenceResiliencePortLogic:RegisterResilienceRecoveryPort({
                ownedWrite=function(key,before,after)
                    return _ReleasedOwnedWritePolicyLogic:ValidateRawChange(key,before,after)
                end})
            _ResourceLedgerCatalogLogic = {AcceptsIntoStore = function(self, store, id)
                return store == 'STACKABLE' and id == 'mastery_stone' end}
            _PlayerInventorySupportLogic = {CanonicalEngravingScrollId = function(self, id) return id end,
                IsRetiredUnusedMaterial = function() return false end}
            _SkillProjectionDomainLogic = {LegacyFragmentStoneRate = function() return 0 end,
                AttachMasteryRefundResult = function(self, raw) return raw end}
            _SkillMasteryProgressPolicyLogic = {GetStoneItemId = function() return 'mastery_stone' end}
            _SkillLoadoutPolicyLogic = {BuildCharacterContext = function() return {weaponDamageType = ''} end}
            _GrowthChoiceLogic = {
                ResolveSkillChoice = function(self, character, offerId, selected, slot)
                    local offer = character.pendingLevelUps.offersById[offerId]
                    if offer.state == 'RESOLVED' then return {ok = true, code = 'OK', duplicate = true} end
                    character.skillSlots[slot] = selected
                    character.skillSlotMetadata[slot].masteryLevel = 1
                    offer.state = 'RESOLVED'
                    character.pendingLevelUps.count = character.pendingLevelUps.count - 1
                    return {ok = true, code = 'OK', duplicate = false, masteryRefundStones = reward}
                end,
                RejectSkillChoice = function(self, character, offerId)
                    local offer = character.pendingLevelUps.offersById[offerId]
                    if offer.state == 'RESOLVED' then return {ok = true, code = 'OK', duplicate = true} end
                    offer.state = 'RESOLVED'
                    character.pendingLevelUps.count = character.pendingLevelUps.count - 1
                    return {ok = true, code = 'OK', duplicate = false, fragmentId = 'mastery_stone', fragmentAmount = reward}
                end
            }
            characters, inventory = {}, _PlayerInventoryComponent
            for _, component in ipairs({characters, inventory}) do
                component.CreateWorkingCopy = function(self) return _HttpService:JSONDecode(self.PayloadJson) end
                component.GetData = component.CreateWorkingCopy
                component.RestorePayload = function(self, raw) self.PayloadJson = raw end
                component.ReplaceData = function(self, data) self:RestorePayload(_HttpService:JSONEncode(data)) end
            end
            manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
                BuildClientSnapshotJson = function() return characters.PayloadJson end,
                SaveDomainsAtomicAndWait = function(self, keys)
                    saves = saves + 1
                    local found = {}
                    for _, key in ipairs(keys) do found[key] = true end
                    assert(found.Characters)
                    savedKeys = found
                    return not saveFails
                end}
            components = {['script.Characters'] = characters, ['script.CharacterDataComponent'] = characters,
                ['script.Inventory'] = inventory, ['script.PlayerInventoryComponent'] = inventory,
                ['script.PlayerDBManagerComponent'] = manager}
            owner = {GetComponent = function(self, key) return components[key] end}
            _GrowthApplicationLogic.AttachEquipmentContext = function() return nil end
            saves, saveFails, reward = 0, false, 10
            function request(kind, action)
                if kind == 'SELECT' then
                    return _GrowthApplicationLogic:ResolveSkillChoice(owner, 'C1', 'new-offer', 'new-skill', 'slot1', false, action)
                end
                return _GrowthApplicationLogic:RejectSkillChoice(owner, 'C1', 'new-offer', 'new-skill', action)
            end
        """)
        self.character_original = json.dumps({"schemaVersion": 1, "dataVersion": 7,
            "appliedOps": {"schemaVersion": 1, "newer-action": True},
            "appliedOpOrder": ["__ORDER_SENTINEL__", "newer-action"],
            "characters": [{"characterId": "C1", "skillSlots": {"slot1": "old-skill"},
                "skillSlotMetadata": {"slot1": {"masteryLevel": 5, "masteryExp": 20}},
                "pendingLevelUps": {"count": 1, "offersById": {
                    "schemaVersion": 1, "new-offer": {"state": "SKILL_CHOICE", "level": 9},
                    "old-offer": {"state": "RESOLVED", "level": 8}}}}]}, sort_keys=True)
        g.characters.PayloadJson = self.character_original

    def inventory_fixture(self, kind, retained=True):
        receipt = "reused:masteryRefund" if kind == "SELECT" else "reject-fragment:reused"
        data = {"schemaVersion": 1, "dataVersion": 12, "stackables": {"mastery_stone": 23},
            "appliedOps": {"schemaVersion": 1, "older-other-grant": True}, "lastActionId": "other-grant"}
        if retained:
            data["appliedOps"][receipt] = True
        self.inventory_original = json.dumps(data, sort_keys=True)
        self.lua.globals().inventory.PayloadJson = self.inventory_original

    def assert_original(self):
        g = self.lua.globals()
        self.assertEqual(self.character_original, g.characters.PayloadJson)
        self.assertEqual(self.inventory_original, g.inventory.PayloadJson)

    def test_retained_receipt_cannot_resolve_another_offer_without_reward(self):
        for kind in ("SELECT", "REJECT"):
            with self.subTest(kind=kind):
                self.inventory_fixture(kind)
                self.lua.globals().characters.PayloadJson = self.character_original
                result = self.lua.globals().request(kind, "reused")
                self.assertFalse(result.ok)
                self.assertEqual("OPERATION_ID_REUSED", result.code)
                self.assert_original()
                self.assertEqual(0, self.lua.globals().saves)

    def test_fresh_request_grants_and_resolves_once_then_survives_reload(self):
        for kind in ("SELECT", "REJECT"):
            with self.subTest(kind=kind):
                self.inventory_fixture(kind, retained=False)
                g = self.lua.globals()
                g.characters.PayloadJson, g.saves = self.character_original, 0
                self.assertTrue(g.request(kind, "reused").ok)
                saved_characters, saved_inventory = g.characters.PayloadJson, g.inventory.PayloadJson
                self.assertEqual(33, json.loads(saved_inventory)["stackables"]["mastery_stone"])
                self.assertTrue(g.savedKeys.Characters and g.savedKeys.Inventory)
                # Working-copy JSON decode of these strings models the next host load.
                self.assertTrue(g.request(kind, "reused").ok)
                self.assertTrue(g.request(kind, "another-action").ok)
                self.assertEqual(saved_characters, g.characters.PayloadJson)
                self.assertEqual(saved_inventory, g.inventory.PayloadJson)
                self.assertEqual(1, g.saves)

    def test_save_failure_restores_offer_mastery_and_receipts_before_retry(self):
        for kind in ("SELECT", "REJECT"):
            with self.subTest(kind=kind):
                self.inventory_fixture(kind, retained=False)
                g = self.lua.globals()
                g.characters.PayloadJson, g.saveFails, g.saves = self.character_original, True, 0
                failed = g.request(kind, "reused")
                self.assertFalse(failed.ok)
                self.assertEqual("SAVE_FAILED", failed.code)
                self.assertEqual(7, failed.version)
                self.assert_original()
                g.saveFails = False
                self.assertTrue(g.request(kind, "reused").ok)
                self.assertEqual(33, json.loads(g.inventory.PayloadJson)["stackables"]["mastery_stone"])
                self.assertEqual(2, g.saves)

    def test_unavailable_character_domain_or_payload_fails_without_mutation(self):
        self.inventory_fixture("SELECT")
        self.lua.execute("""
            function loadRequest(kind)
                if kind == 'POLICY' then
                    return _GrowthApplicationLogic:SetCustomPolicy(owner, 'C1', 'str', 'agi', 'int', 7, 'policy-action')
                end
                if kind == 'LEVEL' then
                    return _GrowthApplicationLogic:ResolveLevelUpMode(owner, 'C1', 'new-offer', 'BALANCED', false, '')
                end
                return request(kind, 'new-action')
            end
        """)
        g = self.lua.globals()
        for missing in ("COMPONENT", "PAYLOAD"):
            for kind in ("SELECT", "REJECT", "LEVEL", "POLICY"):
                with self.subTest(missing=missing, kind=kind):
                    if missing == "COMPONENT":
                        g.components["script.CharacterDataComponent"] = None
                    else:
                        g.components["script.CharacterDataComponent"] = g.characters
                        g.characters.CreateWorkingCopy = self.lua.eval("function() return nil end")
                    result = g.loadRequest(kind)
                    self.assertFalse(result.ok)
                    self.assertEqual("DOMAIN_MISSING" if missing == "COMPONENT" else "LOAD_NOT_READY", result.code)
                    self.assertEqual("", result.payloadJson)
                    self.assert_original()
                    self.assertEqual(0, g.saves)

    def test_unavailable_reward_payload_leaves_both_pending_choices_retryable(self):
        for kind in ("SELECT", "REJECT"):
            with self.subTest(kind=kind):
                self.inventory_fixture(kind, retained=False)
                g = self.lua.globals()
                original_get = g.inventory.GetData
                g.inventory.GetData = self.lua.eval("function() return nil end")
                denied = g.request(kind, "reused")
                self.assertFalse(denied.ok)
                self.assertEqual("LOAD_NOT_READY", denied.code)
                self.assert_original()
                self.assertEqual(0, g.saves)
                g.inventory.GetData = original_get
                self.assertTrue(g.request(kind, "reused").ok)
                self.assertEqual(33, json.loads(g.inventory.PayloadJson)["stackables"]["mastery_stone"])
                g.characters.PayloadJson, g.saves = self.character_original, 0


if __name__ == "__main__":
    unittest.main(verbosity=2)
