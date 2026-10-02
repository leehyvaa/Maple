"""Local review of actual skill-fragment exchange guards, rollback, and replay.

Application, inventory/character payload ownership, catalog lookup and UoW method
bodies are loaded from the working tree. CSV hydration, JSON, Entity and client
snapshot are local ports. Atomic persistence records current participant payloads
or rejects before writing; native uncertain ACK, RPC scheduling and Maker are
outside this test. No gameplay method is replaced with a success stub.
"""
import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness
from inventory_dismantle_regression import catalog_rows


class SkillFragmentExchangeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("SkillEquipmentApplicationLogic", {
            "ExchangeSkillFragments", "FindCharacterInData", "Result"})
        self.h.load_class("PlayerInventoryComponent", {
            "ExchangeSkillFragments", "GetData", "Hydrate", "CreateWorkingCopy",
            "RestorePayload", "ReplaceData"})
        self.h.load_class("CharacterDataComponent", {
            "GetData", "Hydrate", "CreateWorkingCopy", "RestorePayload", "ReplaceData"})
        self.h.load_class("SkillEconomyCatalogLogic", {"EnsureLoaded", "GetGradeEconomyRule"})
        self.h.load_class("SkillDefinitionCatalogLogic", {"EnsureLoaded", "CanonicalSkillId", "GetSkill"})
        self.h.load_class("SkillCatalogCodecLogic", {"CopyValue"})
        self.h.load_class("UniqueSkillEvolutionCatalogLogic")
        self.lua = self.h.lua
        # Slot lookup now validates the evolution catalog too. Run that authored
        # loader against every CSV row; only native table access is a host port.
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            evolution_rows = list(csv.DictReader(stream))
        evolution_table = self.lua.table_from({
            "GetRowCount": lambda _: len(evolution_rows),
            "GetCell": lambda _, index, key: evolution_rows[index - 1][key],
        })
        self.lua.globals()._DataService = self.lua.table_from({
            "GetTable": lambda _, name: evolution_table if name == "UniqueSkillEvolutionData" else None,
        })
        self.rules = {row["grade"]: {
            "fragmentId": row["fragmentId"], "exchangeCost": int(row["exchangeCost"]),
            "exchangeSkillId": row["exchangeSkillId"]}
            for row in catalog_rows("SkillGradeEconomyData.csv")}
        self.grades = [grade for grade, row in self.rules.items() if row["exchangeCost"] > 0]
        definitions = [row for row in catalog_rows("SkillCatalogData.csv") if row["skillClass"] == "SLOT"]
        self.aliases = {row["skillId"]: row["legacyAlias"] for row in definitions}
        economy = self.lua.globals()._SkillEconomyCatalogLogic
        economy.GradeEconomy = self.lua.table_from(self.rules, recursive=True)
        economy.IsReady = True
        catalog = self.lua.globals()._SkillDefinitionCatalogLogic
        catalog.Skills = self.lua.table_from({
            row["skillId"]: {"id": row["skillId"], "grade": row["grade"]}
            for row in definitions}, recursive=True)
        catalog.SlotAliasToSkillId = self.lua.table_from({
            row["legacyAlias"]: row["skillId"] for row in definitions if row["legacyAlias"]})
        catalog.IsReady = True
        self.lua.execute('''
            app, inventory, characters = _SkillEquipmentApplicationLogic,
                _PlayerInventoryComponent, _CharacterDataComponent
            coordinator = {WriteInProgress = false, MarkDomainDirty = function() end}
            manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
                BuildClientSnapshotJson = function() return "{}" end}
            owner = {GetComponent = function(self, name)
                if name == "script.PlayerInventoryComponent" then return inventory end
                if name == "script.CharacterDataComponent" then return characters end
                if name == "script.PlayerDBManagerComponent" then return manager end
                if name == "script.PlayerSaveCoordinatorComponent" then return coordinator end
            end}
            inventory.Entity, characters.Entity = owner, owner
            function payloads()
                return {Inventory = inventory.PayloadJson, Characters = characters.PayloadJson}
            end
            function assertPayloads(expected)
                for key, value in pairs(payloads()) do
                    assert(value == expected[key], key .. " payload changed")
                end
            end
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                saveAttempts = saveAttempts + 1
                attemptedKeys, saveReason = copy(keys), reason
                if saveFails then return false end
                local pending = {}
                for _, key in ipairs(keys) do
                    local descriptor = _PersistenceDomainRegistryLogic:GetDescriptor(key)
                    pending[key] = owner:GetComponent(descriptor.componentType).PayloadJson
                end
                for key, value in pairs(pending) do saved[key] = value end
                return true
            end
            function fixture(grade)
                selectedGrade = grade or "RARE"
                rule = _SkillEconomyCatalogLogic:GetGradeEconomyRule(selectedGrade)
                skillId = rule.exchangeSkillId
                inventory:Hydrate(_HttpService:JSONEncode({
                    schemaVersion = 1, dataVersion = 7, capacity = 60,
                    items = {schemaVersion = 1}, equippedByCharacter = {schemaVersion = 1},
                    stackables = {schemaVersion = 1, [rule.fragmentId] = rule.exchangeCost,
                        ["skill_stone." .. skillId] = 2},
                    appliedOps = {schemaVersion = 1}}))
                characters:Hydrate(_HttpService:JSONEncode({
                    schemaVersion = 2, dataVersion = 4,
                    characters = {{characterId = "hero", retired = false, runLockId = "",
                        skillSlots = {slot1 = "skill_guard"}, skillFragments = 0}}}))
                saveAttempts, saveFails, attemptedKeys, saveReason = 0, false, {}, ""
                manager.LoadComplete, manager.LoadSucceeded, coordinator.WriteInProgress = true, true, false
                saved = payloads()
            end
            function exchange(grade, target, version, action, characterId)
                return app:ExchangeSkillFragments(owner, characterId or "hero",
                    grade or selectedGrade, target or skillId, version or 7, action or "fragment-one")
            end
            function assertSingleExchange()
                local data = inventory:GetData()
                assert(data.stackables[rule.fragmentId] == 0, "fragment charge differs from authored cost")
                assert(data.stackables["skill_stone." .. skillId] == 3, "stone grant is not exactly one")
                assert(data.appliedOps["fragment-one"] == true and data.dataVersion == 8)
                assert(characters:GetData().characters[1].skillSlots.slot1 == "skill_guard",
                    "exchange equipped a skill instead of granting an account stone")
            end
            function reloadSaved()
                inventory:Hydrate(saved.Inventory)
                characters:Hydrate(saved.Characters)
            end
        ''')

    def test_retired_exchange_rejects_every_grade_without_saving(self):
        for grade in self.rules:
            with self.subTest(grade=grade):
                self.lua.globals().testGrade = grade
                self.lua.execute('''
                    fixture(testGrade)
                    local before = payloads()
                    for _, action in ipairs({"fragment-one", "fragment-retry"}) do
                        local result = exchange(testGrade, "skill_minor_heal", 7, action)
                        assert(not result.ok and result.code == "SKILL_FRAGMENT_RETIRED", result.code)
                        assertPayloads(before)
                        assert(saveAttempts == 0)
                    end
                ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)

