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

    def test_authored_cost_and_canonical_stone_for_each_exchange_grade(self):
        for grade in self.grades:
            for alias in (False, True):
                with self.subTest(grade=grade, alias=alias):
                    self.lua.globals().testGrade = grade
                    target = self.rules[grade]["exchangeSkillId"]
                    self.lua.globals().testTarget = self.aliases[target] if alias else target
                    self.lua.execute('''
                        fixture(testGrade)
                        local heldInventory, heldCharacter = inventory:GetData(), characters:GetData()
                        local result = exchange(string.lower(testGrade), testTarget)
                        assert(result.ok and result.code == "OK" and result.version == 8)
                        assertSingleExchange()
                        assert(heldInventory.stackables[rule.fragmentId] == rule.exchangeCost,
                            "command mutated a held read-cache table")
                        assert(heldCharacter.dataVersion == 4)
                        assert(saveAttempts == 1 and saveReason == "SKILL_FRAGMENT_EXCHANGE")
                        assert(saved.Inventory == inventory.PayloadJson and saved.Characters == characters.PayloadJson)
                    ''')

    def test_rejections_do_not_charge_grant_or_save(self):
        cases = (
            ("stale", "VERSION_CONFLICT"), ("low", "SKILL_FRAGMENT_LOW"),
            ("unknown_grade", "FRAGMENT_EXCHANGE_INVALID"), ("unknown_skill", "FRAGMENT_EXCHANGE_INVALID"),
            ("wrong_grade", "FRAGMENT_EXCHANGE_INVALID"), ("unlisted_target", "FRAGMENT_EXCHANGE_INVALID"),
            ("ultimate", "FRAGMENT_EXCHANGE_INVALID"), ("missing_character", "CHARACTER_NOT_FOUND"),
            ("busy", "PERSISTENCE_NOT_READY"), ("loading", "PERSISTENCE_NOT_READY"),
            ("inventory_not_loaded", "LOAD_NOT_READY"))
        for case, expected in cases:
            with self.subTest(case=case):
                self.lua.globals().testCase, self.lua.globals().expectedCode = case, expected
                self.lua.execute('''
                    fixture()
                    local grade, target, version, character = "RARE", skillId, 7, "hero"
                    if testCase == "low" then
                        local data = inventory:CreateWorkingCopy()
                        data.stackables[rule.fragmentId] = rule.exchangeCost - 1
                        inventory:ReplaceData(data)
                    elseif testCase == "stale" then version = 6
                    elseif testCase == "unknown_grade" then grade = "MISSING"
                    elseif testCase == "unknown_skill" then target = "skill_missing"
                    elseif testCase == "wrong_grade" then grade = "COMMON"
                    elseif testCase == "unlisted_target" then target = "skill_watch_magic"
                    elseif testCase == "ultimate" then grade = "ULTIMATE"
                    elseif testCase == "missing_character" then character = "missing"
                    elseif testCase == "busy" then coordinator.WriteInProgress = true
                    elseif testCase == "loading" then manager.LoadSucceeded = false
                    elseif testCase == "inventory_not_loaded" then inventory:Hydrate("") end
                    local before = payloads()
                    local held = inventory:GetData()
                    local heldJson = held ~= nil and _HttpService:JSONEncode(held) or ""
                    local result = exchange(grade, target, version, "fragment-rejected", character)
                    assert(not result.ok and result.code == expectedCode, result.code)
                    assertPayloads(before)
                    assert(saveAttempts == 0)
                    assert(held == nil or _HttpService:JSONEncode(held) == heldJson)
                ''')

    def test_prewrite_save_rejection_restores_both_owners_then_retry_commits_once(self):
        for grade in self.grades:
            with self.subTest(grade=grade):
                self.lua.globals().testGrade = grade
                self.lua.execute('''
                    fixture(testGrade)
                    local before = payloads()
                    saveFails = true
                    local result = exchange()
                    assert(not result.ok and result.code == "SAVE_FAILED" and result.version == 7)
                    assertPayloads(before)
                    for key, value in pairs(before) do assert(saved[key] == value) end
                    assert(inventory.CachedData == nil and characters.CachedData == nil)
                    assert(inventory:GetData().appliedOps["fragment-one"] == nil)
                    saveFails = false
                    assert(exchange().ok)
                    assertSingleExchange()
                    assert(saveAttempts == 2)
                    reloadSaved()
                    before = payloads()
                    assert(exchange().ok)
                    assertPayloads(before)
                    assert(saveAttempts == 2)
                ''')

    def test_completed_replay_with_exhausted_fragments_is_unchanged_after_reload(self):
        for reload in (False, True):
            with self.subTest(reload=reload):
                self.lua.globals().doReload = reload
                self.lua.execute('''
                    fixture()
                    assert(exchange().ok)
                    assertSingleExchange()
                    if doReload then reloadSaved() end
                    local before = payloads()
                    assert(exchange().ok)
                    assertPayloads(before)
                    assertSingleExchange()
                    assert(saveAttempts == 1)
                ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)

