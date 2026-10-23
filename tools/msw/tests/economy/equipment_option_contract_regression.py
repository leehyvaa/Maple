"""Host checks for the equipment option contract."""
import sys
import csv
import json
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization


class EquipmentOptionContract(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("ExplorationResourceDeltaDomainLogic")
        self.h.load_class("InventoryOperationCatalogLogic")
        self.h.load_class("ValidationResultLogic")
        self.h.load_class("EquipmentOptionContractLogic")
        self.h.load_class("CombatElementKeyLogic")
        self.h.load_class("MasterDataValueLogic")
        # These isolated inventory fixtures do not run the complete skill-system
        # startup. Use its actual level-score accessors with the authored score
        # table, rather than replacing the new dependency with a fixed answer.
        # Full parser/coverage rejection is covered by test_public_power_separation.
        self.h.load_class("SkillGrowthRuleCatalogLogic", only={
            "GetEquipmentSlotLevelScore", "GetPowerScore"})
        root = Path(__file__).resolve().parents[4]
        with (root / "RootDesk/MyDesk/Data/Catalogs/SkillPowerScoreData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            scores = {row["sourceKind"].upper() + ":" + row["sourceKey"].upper(): int(row["powerScore"])
                      for row in csv.DictReader(stream) if row["enabled"] == "true"}
        self.h.lua.globals()._SkillGrowthRuleCatalogLogic.PowerScores = self.h.lua.table_from(scores)
        self.h.lua.execute("_SkillGrowthRuleCatalogLogic.EnsureLoaded = function() return true end")

    def _install_presentation_copy(self, labels_global):
        """Serve current ko copy through the authored normalizer and legacy formatter.

        Presenters now format through PresentationCopyCatalogLogic:FormatLegacy and the
        Locale CSVs carry real multi-line cells with CSV transport quotes, so a raw
        lookup table no longer matches what players see. Missing keys still fail loudly.
        """
        install_native_localization(self.h)
        self.h.lua.execute("""
            local real = _PresentationCopyCatalogLogic
            _PresentationCopyCatalogLogic = {
                Text=function(self, key)
                    local text = """ + labels_global + """[key]
                    assert(text, key)
                    return real.NormalizeText(self, text)
                end,
                NormalizeText=real.NormalizeText, FormatText=real.FormatText, FormatLegacy=real.FormatLegacy,
                CurrentLocaleId=function() return "ko" end
            }
        """)

    def test_current_stat_flat_passes_and_unknown_op_fails(self):
        result = self.h.lua.eval("""function()
            local logic=_EquipmentOptionContractLogic
            local good=logic:ValidateOption("eq_test", 1, {op="STAT_FLAT", stat="str", value=2})
            local typo=logic:ValidateOption("eq_test", 2, {op="STAT_FLATT", stat="str", value=2})
            local missing=logic:ValidateOption("eq_test", 3, {op="STAT_FLAT", value=2})
            local exploration=logic:ValidateOption("eq_test", 4, {op="ENVIRONMENT_DAMAGE_RATE", theme="volcano", value=-0.1})
            local nan=logic:ValidateOption("eq_test", 5, {op="STAT_FLAT", stat="str", value=0/0})
            return {good, typo, missing, exploration, nan}
        end""")()
        values = list(result.values())
        self.assertEqual(values, [True, False, False, True, False])

    def test_global_status_duration_reduction_requires_only_a_finite_value(self):
        check = self.h.lua.eval('''function(option)
            return _EquipmentOptionContractLogic:ValidateOption("ar_recruit_mail", 1, option)
        end''')
        self.assertTrue(check(self.h.lua.table_from({"op": "STATUS_DURATION_REDUCTION_RATE", "value": 0.03})))
        self.assertFalse(check(self.h.lua.table_from({"op": "STATUS_DURATION_REDUCTION_RATE"})))
        self.assertFalse(check(self.h.lua.table_from({"op": "STATUS_DURATION_REDUCTION_RATE", "value": "0.03"})))

    def test_environment_reduction_allows_all_themes_but_rejects_unknown_theme(self):
        check = self.h.lua.eval('''function(option)
            return _EquipmentOptionContractLogic:ValidateOption("ar_world_aegis", 1, option)
        end''')
        self.assertTrue(check(self.h.lua.table_from({"op": "ENVIRONMENT_DAMAGE_RATE", "value": -0.15})))
        self.assertFalse(check(self.h.lua.table_from({"op": "ENVIRONMENT_DAMAGE_RATE", "theme": "TYPO", "value": -0.15})))

    def test_all_enabled_catalog_options_match_the_runtime_contract(self):
        root = Path(__file__).resolve().parents[4]
        check = self.h.lua.eval('''function(id, index, option)
            return _EquipmentOptionContractLogic:ValidateOption(id, index, option)
        end''')
        count = 0
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["enabled"] != "true":
                    continue
                for index, option in enumerate(json.loads(row["optionsJson"] or "[]"), 1):
                    with self.subTest(template=row["templateId"], option=option):
                        self.assertTrue(check(row["templateId"], index, self.h.lua.table_from(option, recursive=True)))
                    count += 1
        self.assertGreater(count, 0)

    def test_armor_keeps_stat_flat_and_does_not_rewrite_a_stored_bonus(self):
        self.h.load_class("EquipmentCatalogLogic", only={"ApplyOption", "BuildInventoryItem", "ElementKey"})
        self.h.load_class("PersistencePayloadCacheLogic", only={"Resolve"})
        self.h.load_class("PlayerInventoryComponent", only={
            "BuildEquipmentExplorationModifiers", "GetData", "ReplaceData", "RestorePayload"})
        self.h.load_class("SettlementRewardPolicyLogic", only={"SelectDroppedEquipmentTemplate", "SelectDroppedEquipmentTemplateFor", "StableRewardRoll", "RollEquipmentLevel"})
        self.h.lua.execute("""
            _CombatRuntimeCatalogLogic={EnsureLoaded=function() return true end, GetInteger=function(self, key)
                local values={MILLI_PER_WORLD_UNIT=1000, EQUIPMENT_RANGED_THRESHOLD_MILLI=1800,
                    EQUIPMENT_PREFERRED_RANGE_MILLI_PER_WORLD=700, MILLISECONDS_PER_SECOND=1000,
                    BASIC_ATTACK_DEFAULT_INTERVAL_MS=800, BASIS_POINTS=10000}
                return values[key] or 1
            end}
            _CombatSpatialCatalogLogic={ GetDeploymentRules=function() return authoredCombatDeployment end,
                GetWeaponRuleForTemplate=function() return nil end,
                GetInteger=function() return 100 end
            }
            _SkillCatalogCodecLogic={CopyValue=function(self, value) return value end}
            _EquipmentCatalogLogic.Get=function(self, templateId)
                if templateId=="eq_fixture_new" or templateId=="eq_fixture_retired" then
                    return {id=templateId, slot="ARMOR", damage_type="physical", attack=10, range=1.2,
                        range_bonus_cells=0, critical_rate=0, element="", element_ratio=0,
                        level=1, power_score=1, drop_enabled=templateId=="eq_fixture_new",
                        options={{op="STAT_FLAT", stat="str", value=4},
                            {op="ENVIRONMENT_DAMAGE_RATE", theme="VOLCANO", value=-0.1}}}
                end
            end
        """)
        result = self.h.lua.eval("""function()
            local built=_EquipmentCatalogLogic:BuildInventoryItem("item-1", "eq_fixture_new", false)
            local again=_EquipmentCatalogLogic:BuildInventoryItem("item-1", "eq_fixture_new", false)
            local stored={bonuses={str=99, attack=10}}
            _EquipmentOptionContractLogic:ValidateOption("eq_fixture_retired", 1, stored.bonuses)
            local modifiers=_PlayerInventoryComponent:BuildEquipmentExplorationModifiers(built.bonuses.masterOptions)
            _EquipmentCatalogLogic.EnsureLoaded=function() return true end
            _EquipmentCatalogLogic.BySlot={WEAPON={"eq_fixture_new", "eq_fixture_retired"}}
            _EquipmentCatalogLogic.Templates={
                eq_fixture_new={drop_enabled=true, slot="WEAPON", level=1},
                eq_fixture_retired={drop_enabled=false, slot="WEAPON", level=1},
            }
            _ResourceEconomyCatalogLogic={GetSettlementGrade=function()
                return {equipmentSlotWeights={{slot="WEAPON", weight=1}}}
            end}
            _SettlementRewardPolicyLogic.StableRewardRoll=function() return 0 end
            _SettlementRewardPolicyLogic.RollEquipmentLevelFor=function() return 1 end
            _SettlementRewardPolicyLogic.ReportRewardFault=function() end
            local dropped=_SettlementRewardPolicyLogic:SelectDroppedEquipmentTemplate({seed=1}, "LOWER", "salt")
            local saved=_EquipmentCatalogLogic:BuildInventoryItem("item-1", "eq_fixture_new", false)
            saved.bonuses.str = 99
            _PlayerInventoryComponent:ReplaceData({schemaVersion=2, dataVersion=1, capacity=1,
                items={schemaVersion=1, ["item-1"]=saved}, equippedByCharacter={schemaVersion=1},
                stackables={schemaVersion=1}, growthDataVersion=1, appliedOps={schemaVersion=1}, lastActionId=""})
            local kept=_PlayerInventoryComponent:GetData().items["item-1"].bonuses.str
            return {built.bonuses.str, again.bonuses.str, built.bonuses.attack, stored.bonuses.str,
                modifiers.ENVIRONMENT_DAMAGE_RATE.total, dropped, kept}
        end""")()
        self.assertEqual(list(result.values()), [4, 4, 0, 99, -0.1, "eq_fixture_new", 99])

    def test_every_enabled_template_survives_inventory_json_round_trip(self):
        root = Path(__file__).resolve().parents[4]
        templates = {}
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["enabled"] != "true":
                    continue
                entry = {
                    "id": row["templateId"],
                    "slot": row["slot"],
                    "level": int(row["level"]),
                    "power_score": int(row["powerScore"]),
                    "options": json.loads(row["optionsJson"] or "[]"),
                    "range_bonus_cells": int(row["rangeBonusCells"] or 0),
                }
                for target, column in (
                        ("damage_type", "damageType"), ("element", "element")):
                    if row[column]:
                        entry[target] = row[column]
                for target, column in (
                        ("element_ratio", "elementRatio"), ("attack", "attack"),
                        ("base_attack_interval_sec", "attackIntervalSec"), ("range", "range"),
                        ("reach_milli_override", "reachMilliOverride"),
                        ("critical_rate", "criticalRate"),
                        ("physical_reduction", "physicalReduction"),
                        ("magic_reduction", "magicReduction")):
                    if row[column] != "":
                        entry[target] = float(row[column])
                if row["elementResistJson"]:
                    entry["element_resist"] = json.loads(row["elementResistJson"])
                templates[row["templateId"]] = entry
        self.assertGreater(len(templates), 1)
        self.h.load_class("CombatFormulaLogic", only={"NormalizeElementKey"})
        self.h.load_class("PersistencePayloadCacheLogic", only={"Resolve"})
        self.h.load_class("EquipmentCatalogLogic", only={
            "Get", "BuildInventoryItem", "ApplyOption", "ElementKey"})
        self.h.load_class("PlayerInventoryComponent", only={
            "GetData", "ReplaceData", "RestorePayload"})
        self.h.lua.globals().authoredTemplates = self.h.lua.table_from(templates, recursive=True)
        checked = self.h.lua.eval("""function()
            local catalog = _EquipmentCatalogLogic
            catalog.Templates = authoredTemplates
            catalog.EnsureLoaded = function() return true end
            _SkillCatalogCodecLogic = {CopyValue=function(_, value) return value end}
            _CombatRuntimeCatalogLogic = {EnsureLoaded=function() return true end, GetInteger=function(_, key)
                local values = {MILLI_PER_WORLD_UNIT=1000, EQUIPMENT_RANGED_THRESHOLD_MILLI=3000,
                    EQUIPMENT_PREFERRED_RANGE_MILLI_PER_WORLD=850, MILLISECONDS_PER_SECOND=1000,
                    BASIC_ATTACK_DEFAULT_INTERVAL_MS=1000, BASIS_POINTS=10000, PERCENTAGE_POINT_BP=100}
                return values[key]
            end}
            _CombatSpatialCatalogLogic = { GetDeploymentRules=function() return authoredCombatDeployment end,GetWeaponRuleForTemplate=function() return nil end,
                GetInteger=function() return 100 end}
            local function same(left, right)
                if type(left) ~= type(right) then return false end
                if type(left) ~= "table" then return left == right end
                for key, value in pairs(left) do
                    if not same(value, right[key]) then return false end
                end
                for key, _ in pairs(right) do
                    if left[key] == nil then return false end
                end
                return true
            end
            local data = {schemaVersion=2, dataVersion=1, capacity=200,
                items={schemaVersion=1}, equippedByCharacter={schemaVersion=1},
                stackables={schemaVersion=1}, growthDataVersion=1,
                appliedOps={schemaVersion=1}, lastActionId=""}
            local expected = {}
            local count = 0
            for templateId, _ in pairs(authoredTemplates) do
                local instanceId = "item-" .. templateId
                local built = catalog:BuildInventoryItem(instanceId, templateId, false)
                if built == nil or built.templateId ~= templateId or built.itemInstanceId ~= instanceId then
                    return {count, templateId}
                end
                data.items[instanceId] = built
                expected[instanceId] = _HttpService:JSONDecode(_HttpService:JSONEncode(built))
                count = count + 1
            end
            _PlayerInventoryComponent:ReplaceData(data)
            local loaded = _PlayerInventoryComponent:GetData()
            for instanceId, item in pairs(expected) do
                local stored = loaded.items[instanceId]
                if stored == nil or stored.templateId ~= item.templateId
                    or stored.itemInstanceId ~= item.itemInstanceId
                    or not same(stored.bonuses, item.bonuses) then
                    return {count, instanceId}
                end
            end
            return {count, ""}
        end""")()
        values = list(checked.values())
        self.assertEqual(values[1], "")
        self.assertEqual(values[0], len(templates))

    def test_one_template_per_slot_stays_equipped_after_reload(self):
        root = Path(__file__).resolve().parents[4]
        chosen = {}
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["enabled"] == "true" and row["slot"] not in chosen:
                    entry = {
                        "id": row["templateId"],
                        "slot": row["slot"],
                        "level": int(row["level"]),
                        "power_score": int(row["powerScore"]),
                        "options": json.loads(row["optionsJson"] or "[]"),
                        "range_bonus_cells": int(row["rangeBonusCells"] or 0),
                    }
                    for target, column in (("damage_type", "damageType"), ("element", "element")):
                        if row[column]:
                            entry[target] = row[column]
                    for target, column in (
                            ("element_ratio", "elementRatio"), ("attack", "attack"),
                            ("base_attack_interval_sec", "attackIntervalSec"), ("range", "range"),
                            ("reach_milli_override", "reachMilliOverride"),
                            ("critical_rate", "criticalRate"),
                            ("physical_reduction", "physicalReduction"),
                            ("magic_reduction", "magicReduction")):
                        if row[column] != "":
                            entry[target] = float(row[column])
                    if row["elementResistJson"]:
                        entry["element_resist"] = json.loads(row["elementResistJson"])
                    chosen[row["slot"]] = entry
        self.assertEqual(set(chosen), {"WEAPON", "ARMOR", "ACCESSORY"})
        self.h.load_class("CombatFormulaLogic", only={"NormalizeElementKey"})
        self.h.load_class("PersistencePayloadCacheLogic", only={"Resolve"})
        self.h.load_class("EquipmentCatalogLogic", only={
            "Get", "BuildInventoryItem", "ApplyOption", "ElementKey"})
        self.h.load_class("PlayerInventorySupportLogic", only={
            "EquipmentSlotField", "FindEquippedOwner", "BuildSimulateEquip", "BuildApplyEquip"})
        self.h.load_class("PlayerInventoryComponent", only={
            "GetData", "CreateWorkingCopy", "ReplaceData", "RestorePayload",
            "ApplyEquip", "IsValidEquippedItem"})
        self.h.lua.globals().slotTemplates = self.h.lua.table_from(chosen, recursive=True)
        checked = self.h.lua.eval("""function()
            local catalog = _EquipmentCatalogLogic
            catalog.Templates = {}
            for _, template in pairs(slotTemplates) do
                catalog.Templates[template.id] = template
            end
            catalog.EnsureLoaded = function() return true end
            _SkillCatalogCodecLogic = {CopyValue=function(_, value) return value end}
            _CombatRuntimeCatalogLogic = {EnsureLoaded=function() return true end, GetInteger=function(_, key)
                local values = {MILLI_PER_WORLD_UNIT=1000, EQUIPMENT_RANGED_THRESHOLD_MILLI=3000,
                    EQUIPMENT_PREFERRED_RANGE_MILLI_PER_WORLD=850, MILLISECONDS_PER_SECOND=1000,
                    BASIC_ATTACK_DEFAULT_INTERVAL_MS=1000, BASIS_POINTS=10000, PERCENTAGE_POINT_BP=100}
                return values[key]
            end}
            _CombatSpatialCatalogLogic = { GetDeploymentRules=function() return authoredCombatDeployment end,GetWeaponRuleForTemplate=function() return nil end,
                GetInteger=function() return 100 end}
            local function same(left, right)
                if type(left) ~= type(right) then return false end
                if type(left) ~= "table" then return left == right end
                for key, value in pairs(left) do
                    if not same(value, right[key]) then return false end
                end
                for key, _ in pairs(right) do
                    if left[key] == nil then return false end
                end
                return true
            end
            local inventory = _PlayerInventoryComponent
            local data = {schemaVersion=2, dataVersion=1, capacity=200,
                items={schemaVersion=1}, equippedByCharacter={schemaVersion=1},
                stackables={schemaVersion=1}, growthDataVersion=1,
                appliedOps={schemaVersion=1}, lastActionId=""}
            local expected = {}
            for slot, template in pairs(slotTemplates) do
                local instanceId = "equip-" .. template.id
                local built = catalog:BuildInventoryItem(instanceId, template.id, false)
                data.items[instanceId] = built
                expected[slot] = {instanceId=instanceId, templateId=template.id,
                    bonuses=_HttpService:JSONDecode(_HttpService:JSONEncode(built.bonuses))}
            end
            inventory:ReplaceData(data)
            local characters = {FindCharacter=function(_, id)
                if id == "hero" then return {level=99, retired=false, runLockId=""} end
            end, BumpEquipmentVersion=function() end}
            for _, sample in pairs(expected) do
                local version = inventory:GetData().dataVersion
                local applied = inventory:ApplyEquip("hero", sample.instanceId, version,
                    "equip-" .. sample.instanceId, characters)
                if not applied.ok then return {applied.code or "EQUIP_FAILED", sample.templateId} end
            end
            local loaded = inventory:GetData()
            local slots = loaded.equippedByCharacter.hero
            for slot, sample in pairs(expected) do
                local field = _PlayerInventorySupportLogic:EquipmentSlotField(slot)
                local item = loaded.items[sample.instanceId]
                if slots[field] ~= sample.instanceId or item.templateId ~= sample.templateId
                    or item.boundCharacterId ~= "hero" or not same(item.bonuses, sample.bonuses) then
                    return {field, sample.templateId}
                end
            end
            return {"", 3}
        end""")()
        values = list(checked.values())
        self.assertEqual(values[0], "")
        self.assertEqual(values[1], 3)

    def test_equipped_slot_representatives_change_combat_bonuses_by_authored_amounts(self):
        root = Path(__file__).resolve().parents[4]
        chosen = {}
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["enabled"] == "true" and row["slot"] not in chosen:
                    entry = {
                        "id": row["templateId"],
                        "slot": row["slot"],
                        "level": int(row["level"]),
                        "power_score": int(row["powerScore"]),
                        "options": json.loads(row["optionsJson"] or "[]"),
                        "range_bonus_cells": int(row["rangeBonusCells"] or 0),
                    }
                    for target, column in (("damage_type", "damageType"), ("element", "element")):
                        if row[column]:
                            entry[target] = row[column]
                    for target, column in (
                            ("element_ratio", "elementRatio"), ("attack", "attack"),
                            ("base_attack_interval_sec", "attackIntervalSec"), ("range", "range"),
                            ("reach_milli_override", "reachMilliOverride"),
                            ("critical_rate", "criticalRate"),
                            ("physical_reduction", "physicalReduction"),
                            ("magic_reduction", "magicReduction")):
                        if row[column] != "":
                            entry[target] = float(row[column])
                    if row["elementResistJson"]:
                        entry["element_resist"] = json.loads(row["elementResistJson"])
                    chosen[row["slot"]] = entry
        self.assertEqual(set(chosen), {"WEAPON", "ARMOR", "ACCESSORY"})
        self.h.load_class("CombatFormulaLogic", only={"NormalizeElementKey"})
        self.h.load_class("PersistencePayloadCacheLogic", only={"Resolve"})
        self.h.load_class("EquipmentCatalogLogic", only={
            "Get", "BuildInventoryItem", "ApplyOption", "ElementKey", "ProjectCurrentItem"})
        self.h.load_class("PlayerInventorySupportLogic", only={
            "EquipmentSlotField", "FindEquippedOwner", "BuildSimulateEquip", "BuildApplyEquip",
            "BuildEquippedCombatBonuses", "EnsureItemEngravingSockets"})
        self.h.load_class("PlayerInventoryComponent", only={
            "GetData", "CreateWorkingCopy", "ReplaceData", "RestorePayload",
            "ApplyEquip", "IsValidEquippedItem",
            "GetEquippedCombatBonuses", "GetEquippedStatBonuses"})
        self.h.lua.globals().slotTemplates = self.h.lua.table_from(chosen, recursive=True)
        measured = self.h.lua.eval("""function()
            local catalog = _EquipmentCatalogLogic
            catalog.Templates = {}
            for _, template in pairs(slotTemplates) do catalog.Templates[template.id] = template end
            catalog.EnsureLoaded = function() return true end
            _SkillCatalogCodecLogic = {CopyValue=function(_, value) return value end}
            _CombatRuntimeCatalogLogic = {EnsureLoaded=function() return true end, GetInteger=function(_, key)
                local values = {MILLI_PER_WORLD_UNIT=1000, EQUIPMENT_RANGED_THRESHOLD_MILLI=3000,
                    EQUIPMENT_PREFERRED_RANGE_MILLI_PER_WORLD=850, MILLISECONDS_PER_SECOND=1000,
                    BASIC_ATTACK_DEFAULT_INTERVAL_MS=1000, BASIS_POINTS=10000, PERCENTAGE_POINT_BP=100}
                return values[key]
            end}
            _CombatSpatialCatalogLogic = { GetDeploymentRules=function() return authoredCombatDeployment end,GetWeaponRuleForTemplate=function() return nil end,
                GetInteger=function() return 100 end}
            local inventory = _PlayerInventoryComponent
            local data = {schemaVersion=2, dataVersion=1, capacity=200,
                items={schemaVersion=1}, equippedByCharacter={schemaVersion=1},
                stackables={schemaVersion=1}, growthDataVersion=1,
                appliedOps={schemaVersion=1}, lastActionId=""}
            local ids = {}
            for slot, template in pairs(slotTemplates) do
                local instanceId = "combat-" .. template.id
                data.items[instanceId] = catalog:BuildInventoryItem(instanceId, template.id, false)
                ids[slot] = instanceId
            end
            inventory:ReplaceData(data)
            local function combatOf()
                local combat = inventory:GetEquippedCombatBonuses("hero")
                local stats = inventory:GetEquippedStatBonuses("hero")
                return {attack=combat.attack, magic=combat.magic, defense=combat.defense,
                    criticalBp=combat.criticalBp, physicalReductionBp=combat.physicalReductionBp,
                    magicReductionBp=combat.magicReductionBp, statusReductionBp=combat.statusReductionBp,
                    str=stats.str, agi=stats.agi, intStat=stats.int, vit=stats.vit, sense=stats.sense, luck=stats.luck}
            end
            local before = combatOf()
            local characters = {FindCharacter=function(_, id)
                if id == "hero" then return {level=99, retired=false, runLockId=""} end
            end, BumpEquipmentVersion=function() end}
            for _, instanceId in pairs(ids) do
                local version = inventory:GetData().dataVersion
                local applied = inventory:ApplyEquip("hero", instanceId, version, "combat-" .. instanceId, characters)
                if not applied.ok then return {ok=false, code=applied.code} end
            end
            local after = combatOf()
            local expected = {attack=0, magic=0, defense=0, criticalBp=0, physicalReductionBp=0,
                magicReductionBp=0, statusReductionBp=0, str=0, agi=0, intStat=0, vit=0, sense=0, luck=0}
            for _, instanceId in pairs(ids) do
                local bonuses = inventory:GetData().items[instanceId].bonuses
                expected.attack = expected.attack + (bonuses.attack or 0)
                expected.magic = expected.magic + (bonuses.magic or 0)
                expected.defense = expected.defense + (bonuses.defense or 0)
                expected.criticalBp = expected.criticalBp + (bonuses.criticalBp or 0)
                expected.physicalReductionBp = expected.physicalReductionBp + (bonuses.physicalReductionBp or 0)
                expected.magicReductionBp = expected.magicReductionBp + (bonuses.magicReductionBp or 0)
                expected.statusReductionBp = expected.statusReductionBp + (bonuses.statusReductionBp or 0)
                expected.str = expected.str + (bonuses.str or 0)
                expected.agi = expected.agi + (bonuses.agi or 0)
                expected.intStat = expected.intStat + (bonuses.int or 0)
                expected.vit = expected.vit + (bonuses.vit or 0)
                expected.sense = expected.sense + (bonuses.sense or 0)
                expected.luck = expected.luck + (bonuses.luck or 0)
            end
            local mismatch = ""
            for key, authored in pairs(expected) do
                if after[key] - before[key] ~= authored then mismatch = key end
            end
            return {ok=mismatch == "", code=mismatch, ids=ids, before=before, after=after, expected=expected}
        end""")()
        self.assertTrue(measured["ok"], measured["code"])
        for key in ("attack", "magic", "defense", "criticalBp", "physicalReductionBp",
                    "magicReductionBp", "statusReductionBp", "str", "agi", "intStat", "vit", "sense", "luck"):
            before, after, authored = (measured["before"][key], measured["after"][key], measured["expected"][key])
            self.assertEqual(after - before, authored, key)

    def test_world_aegis_environment_rate_reduces_theme_action_damage(self):
        root = Path(__file__).resolve().parents[4]
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            row = next(item for item in csv.DictReader(stream) if item["templateId"] == "ar_world_aegis")
        template = {
            "id": row["templateId"],
            "slot": row["slot"],
            "level": int(row["level"]),
            "power_score": int(row["powerScore"]),
            "options": json.loads(row["optionsJson"]),
            "range_bonus_cells": int(row["rangeBonusCells"] or 0),
            "physical_reduction": float(row["physicalReduction"]),
            "magic_reduction": float(row["magicReduction"]),
            "element_resist": json.loads(row["elementResistJson"]),
        }
        authored = next(option["value"] for option in template["options"]
                        if option["op"] == "ENVIRONMENT_DAMAGE_RATE")
        self.assertEqual(authored, -0.15)
        self.h.load_class("FixedPointMathLogic", only={"BasisPointsFull", "BasisPointsPerPercent"})
        self.h.load_class("ExplorationPartyHpDomainLogic")
        self.h.load_class("DungeonExplorationRulesSupportLogic", only={
            "BuildApplyThemeAction", "BuildPartyExplorationModifier", "ExplorationEffectMatches"})
        self.h.load_class("PlayerInventoryComponent", only={"BuildEquipmentExplorationModifiers"})
        self.h.load_class("EquipmentCatalogLogic", only={"Get", "BuildInventoryItem", "ApplyOption", "ElementKey"})
        self.h.load_class("CombatFormulaLogic", only={"NormalizeElementKey"})
        self.h.lua.globals().aegis = self.h.lua.table_from(template, recursive=True)
        measured = self.h.lua.eval("""function()
            local catalog = _EquipmentCatalogLogic
            catalog.Templates = {ar_world_aegis=aegis}
            catalog.EnsureLoaded = function() return true end
            _SkillCatalogCodecLogic = {CopyValue=function(_, value) return value end}
            _CombatRuntimeCatalogLogic = {EnsureLoaded=function() return true end, GetInteger=function(_, key)
                local values = {MILLI_PER_WORLD_UNIT=1000, EQUIPMENT_RANGED_THRESHOLD_MILLI=3000,
                    EQUIPMENT_PREFERRED_RANGE_MILLI_PER_WORLD=850, MILLISECONDS_PER_SECOND=1000,
                    BASIC_ATTACK_DEFAULT_INTERVAL_MS=1000, BASIS_POINTS=10000, PERCENTAGE_POINT_BP=100}
                return values[key]
            end}
            _CombatSpatialCatalogLogic = { GetDeploymentRules=function() return authoredCombatDeployment end,GetWeaponRuleForTemplate=function() return nil end,
                GetInteger=function() return 100 end}
            _ExplorationRuleCatalogLogic = {
                GetThemeRules=function() return {actionMaxHpDamageBp=10000, ambushBonusBp=0,
                    guardedAmbushBonusBp=0, traceBonusTurns=0, gimmickDifficultyBp=10000,
                    failedGimmickRewardQualityBp=0} end,
                GetAction=function() return {consumesAction=true, themeEffect=""} end,
                NormalizeTheme=function(_, theme) return string.upper(theme or "") end
            }
            local built = catalog:BuildInventoryItem("aegis-1", "ar_world_aegis", false)
            local modifiers = _PlayerInventoryComponent:BuildEquipmentExplorationModifiers(built.bonuses.masterOptions)
            local function party(withGear)
                return {snapshots={{characterId="hero",
                    explorationModifiers=withGear and modifiers or {}}},
                    memberHpBp={schemaVersion=2, hero=10000}}
            end
            local plain = _DungeonExplorationRulesSupportLogic:BuildApplyThemeAction(party(false), "FOREST", "SEARCH")
            local geared = _DungeonExplorationRulesSupportLogic:BuildApplyThemeAction(party(true), "FOREST", "SEARCH")
            return {plain.ok, plain.code or "", plain.appliedHpDeltaBp or 0,
                geared.ok, geared.code or "", geared.appliedHpDeltaBp or 0,
                modifiers.ENVIRONMENT_DAMAGE_RATE.total}
        end""")()
        values = list(measured.values())
        self.assertTrue(values[0], values[1])
        self.assertTrue(values[3], values[4])
        self.assertEqual(values[2], -10000)
        self.assertEqual(values[5], -8500)
        self.assertEqual(values[6], authored)
        self.assertEqual(values[5] - values[2], 1500)

    def test_drop_disabled_owned_gear_stays_equippable_and_out_of_new_drops(self):
        root = Path(__file__).resolve().parents[4]
        owned = None
        droppable = None
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            catalog = list(csv.DictReader(stream))
        for row in catalog:
            if row["enabled"] != "true" or row["dropEnabled"] != "false":
                continue
            owned = row
            break
        self.assertIsNotNone(owned)
        for row in catalog:
            if (row["enabled"] == "true" and row["slot"] == owned["slot"]
                    and row["dropEnabled"] == "true"):
                droppable = row
                break
        self.h.load_class("CombatFormulaLogic", only={"NormalizeElementKey"})
        self.h.load_class("PersistencePayloadCacheLogic", only={"Resolve"})
        self.h.load_class("EquipmentCatalogLogic", only={
            "Get", "BuildInventoryItem", "ApplyOption", "ElementKey"})
        self.h.load_class("PlayerInventorySupportLogic", only={
            "EquipmentSlotField", "FindEquippedOwner", "BuildSimulateEquip", "BuildApplyEquip"})
        self.h.load_class("PlayerInventoryComponent", only={
            "GetData", "CreateWorkingCopy", "ReplaceData", "RestorePayload",
            "ApplyEquip", "IsValidEquippedItem"})
        self.h.load_class("SettlementRewardPolicyLogic", only={"SelectDroppedEquipmentTemplate", "SelectDroppedEquipmentTemplateFor"})
        weapon_ids = [row["templateId"] for row in catalog
                      if row["enabled"] == "true" and row["slot"] == owned["slot"]]
        templates = {}
        for row in catalog:
            if row["enabled"] == "true" and row["slot"] == owned["slot"]:
                templates[row["templateId"]] = {
                    "drop_enabled": row["dropEnabled"] == "true",
                    "slot": row["slot"],
                    "level": int(row["level"]),
                }
        if droppable is None:
            templates["eq_drop_probe"] = {"drop_enabled": True, "slot": owned["slot"], "level": 1}
            weapon_ids.append("eq_drop_probe")
        self.h.lua.globals().ownedTemplate = self.h.lua.table_from(
            self._equipment_entry(owned), recursive=True)
        self.h.lua.globals().dropTemplates = self.h.lua.table_from(templates, recursive=True)
        self.h.lua.globals().slotIds = self.h.lua.table_from(weapon_ids)
        result = self.h.lua.eval("""function()
            local catalog = _EquipmentCatalogLogic
            catalog.Templates = { [ownedTemplate.id] = ownedTemplate }
            catalog.EnsureLoaded = function() return true end
            _SkillCatalogCodecLogic = {CopyValue=function(_, value) return value end}
            _CombatRuntimeCatalogLogic = {EnsureLoaded=function() return true end, GetInteger=function(_, key)
                local values = {MILLI_PER_WORLD_UNIT=1000, EQUIPMENT_RANGED_THRESHOLD_MILLI=3000,
                    EQUIPMENT_PREFERRED_RANGE_MILLI_PER_WORLD=850, MILLISECONDS_PER_SECOND=1000,
                    BASIC_ATTACK_DEFAULT_INTERVAL_MS=1000, BASIS_POINTS=10000, PERCENTAGE_POINT_BP=100}
                return values[key]
            end}
            _CombatSpatialCatalogLogic = { GetDeploymentRules=function() return authoredCombatDeployment end,GetWeaponRuleForTemplate=function() return nil end,
                GetInteger=function() return 100 end}
            local built = catalog:BuildInventoryItem("owned-retired", ownedTemplate.id, false)
            local data = {schemaVersion=2, dataVersion=1, capacity=200,
                items={schemaVersion=1, ["owned-retired"]=built},
                equippedByCharacter={schemaVersion=1}, stackables={schemaVersion=1},
                growthDataVersion=3, appliedOps={schemaVersion=1}, lastActionId=""}
            local inventory = _PlayerInventoryComponent
            inventory:ReplaceData(data)
            local visible = inventory:GetData().items["owned-retired"]
            local characters = {FindCharacter=function(_, id)
                if id == "hero" then return {level=99, retired=false, runLockId=""} end
            end, BumpEquipmentVersion=function() end}
            local applied = inventory:ApplyEquip("hero", "owned-retired", 1, "equip-owned", characters)
            local reloaded = inventory:GetData()
            catalog.BySlot = {}
            catalog.BySlot[ownedTemplate.slot] = slotIds
            catalog.Templates = dropTemplates
            local policy = _SettlementRewardPolicyLogic
            policy.ReportRewardFault = function() end
            policy.StableRewardRoll = function() return 0 end
            policy.RollEquipmentLevelFor = function() return 99 end
            _ResourceEconomyCatalogLogic = {GetSettlementGrade=function()
                return {equipmentSlotWeights={{slot=ownedTemplate.slot, weight=1}}}
            end}
            local dropped = policy:SelectDroppedEquipmentTemplate({seed=1}, "LOWER", "eq05")
            local droppedEntry = dropTemplates[dropped]
            return {visible ~= nil and visible.templateId or "", applied.ok, applied.code or "",
                reloaded.equippedByCharacter.hero ~= nil, dropped,
                droppedEntry ~= nil and droppedEntry.drop_enabled == true}
        end""")()
        values = list(result.values())
        self.assertEqual(values[0], owned["templateId"])
        self.assertTrue(values[1], values[2])
        self.assertTrue(values[3])
        self.assertNotEqual(values[4], owned["templateId"])
        self.assertTrue(values[5])

    def test_inventory_compatibility_preflight_preserves_future_markers_and_receipts(self):
        self.h.load_class("PlayerInventorySupportLogic", {"BuildMigrateToCurrent", "EnsureItemEngravingSockets"})
        self.h.load_class("PlayerInventoryComponent", {
            "Hydrate", "GetData", "CreateWorkingCopy", "RestorePayload", "MigrateToCurrent", "ValidatePayload"})
        self.h.load_class("PersistenceDomainRegistryLogic", {"HydrateLogical", "CollectPayloadsResult", "MatchesSchemaVersion"})
        root = Path(__file__).resolve().parents[4]
        with (root / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            descriptor = next(row for row in csv.DictReader(stream) if row["domainKey"] == "Inventory")
        self.h.lua.globals().inventoryDescriptor = self.h.lua.table_from({
            "key": descriptor["domainKey"], "componentType": descriptor["componentType"],
            "schemaVersion": int(descriptor["schemaVersion"]), "validate": descriptor["validate"] == "true"})
        self.h.lua.globals().sameLogicalInventoryJson = lambda left, right: json.loads(left) == json.loads(right)
        # 32926403c: the compatibility gate resolves every owned EQUIPMENT row through the authored
        # EquipmentCatalogLogic:GetOwned (current catalog only). Hydrate its ready cache from authored rows.
        self.h.load_class("EquipmentCatalogLogic", only={"GetOwned"})
        self.h.load_class("SkillCatalogCodecLogic", only={"CopyValue"})
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            templates = {row["templateId"]: {"id": row["templateId"], "slot": row["slot"]}
                         for row in csv.DictReader(stream) if row["enabled"] == "true"}
        self.assertEqual("WEAPON", templates["wp_rust_sword"]["slot"])
        catalog = self.h.lua.globals()._EquipmentCatalogLogic
        catalog.Templates = self.h.lua.table_from(templates, recursive=True)
        catalog.IsReady = True
        self.h.lua.execute('''
            -- Native JSON/cache and unrelated catalog/conversion work are explicit ports.
            -- The authored compatibility, migration control flow and binding repair run unchanged.
            _InventoryDefaultDataDomainLogic = {
                BuildDefaultStackables=function() return {schemaVersion=1} end,
                BuildDefaultData=function() return {capacity=200,items={schemaVersion=1},
                    equippedByCharacter={schemaVersion=1}} end,
                EnsureStarterEquipment=function() end
            }
            _SkillProjectionDomainLogic = {NormalizeSkillStoneStackables=function() return false end,
                ConvertLegacyFragments=function() return false end}
            _PlayerInventorySupportLogic.ConsolidateEngravingScrolls=function() return {ok=true,changed=false} end
            _PlayerInventorySupportLogic.ArchiveRetiredUnusedMaterials=function() return false end
            _ResourceLedgerDomainLogic = {ReportMisfiledBalances=function() end}
            local inventory = _PlayerInventoryComponent
            local registry = _PersistenceDomainRegistryLogic
            registry.EnsureLoaded=function() return true end
            registry.CachedDescriptors={inventoryDescriptor}
            registry.CachedDescriptorsByKey={Inventory=inventoryDescriptor}
            registry.CachedStorageKeys={'Inventory'}
            -- 7e1ce194b: the registry now reads the composition-wired load-isolation state port, which asks
            -- the live save/DB authorities. This owner carries only the inventory component, so (like a native
            -- Entity) those lookups return nil: nothing is isolated and isolation cannot be published, so an
            -- invalid payload must still fail closed. Every payload read must resolve the descriptor component.
            local authorities={['script.PlayerSaveCoordinatorComponent']=true,['script.PlayerDBManagerComponent']=true}
            local owner={GetComponent=function(_,name)
                if authorities[name] then return nil end
                assert(name==inventoryDescriptor.componentType)
                return inventory
            end}
            local encodes=0
            _PersistencePayloadCodecLogic={EncodePayload=function(_,raw)
                encodes=encodes+1
                return {ok=true,storedJson=raw}
            end}
            local function fixture()
                return {schemaVersion=2,dataVersion=7,growthDataVersion=3,capacity=200,
                    items={schemaVersion=1,owned={kind='EQUIPMENT',templateId='wp_rust_sword',slot='WEAPON',boundCharacterId='',
                        optimizedCharacterId='hero',optimizationActionId='retained-item-receipt',
                        bonuses={str=99},engravingSockets={{occupied=true,optionType='STAT_STR',tier='T7',value=42}}}},
                    equippedByCharacter={schemaVersion=1},stackables={schemaVersion=1,mastery_stone=17},
                    appliedOps={schemaVersion=1,['old-grant']=true},unknownOwnedField={held=23},
                    itemUseBindings={schemaVersion=1,['old-use']={itemId='mastery_stone',fingerprint='held-binding'}},
                    legacyEngravingScrolls={schemaVersion=1,engraving_scroll_low_str=4},
                    retiredUnusedMaterials={schemaVersion=1,MAT_SLIME_GEL=8},
                    pendingEngravingChoice={schemaVersion=1,token='held-choice',itemInstanceId='owned',socketIndex=1,
                        prepareOperationId='old-grant',costSnapshot={engraving_scroll_chaos_free=1},
                        previousSocket={optionType='STAT_STR',tier='T7',value=42,occupied=true},
                        candidateSocket={optionType='STAT_STR',tier='T5',value=19,occupied=true}}}
            end
            local function rejected(data,code)
                local raw=_HttpService:JSONEncode(data)
                inventory:RestorePayload(raw)
                assert(not inventory:ValidatePayload(), 'unsupported data passed save validation')
                local encodedBefore=encodes
                local collected=registry:CollectPayloadsResult(owner,{'Inventory'})
                assert(not collected.ok and collected.code=='PERSIST_PAYLOAD_INVALID')
                assert(encodes==encodedBefore, 'invalid inventory reached save encoding')
                assert(not registry:HydrateLogical(owner,{Inventory=raw}), 'invalid inventory opened hydrate gate')
                local result=inventory:MigrateToCurrent()
                assert(not result.ok and result.code==code, tostring(result.code))
                assert(result.payloadJson==nil and inventory.PayloadJson==raw, 'failed migration published data')
                local direct=_PlayerInventorySupportLogic:BuildMigrateToCurrent(data)
                assert(not direct.ok and direct.code==code)
                assert(_HttpService:JSONEncode(data)==raw, 'failed preflight mutated detached data')
            end
            for _,version in ipairs({5,99,'3',false,-1,0.5}) do
                local data=fixture();data.growthDataVersion=version
                rejected(data,'INVENTORY_GROWTH_SCHEMA_UNSUPPORTED')
            end
            for _,key in ipairs({'items','equippedByCharacter','stackables','appliedOps','pendingEngravingChoice',
                    'itemUseBindings','legacyEngravingScrolls','retiredUnusedMaterials'}) do
                local data=fixture();data[key].schemaVersion=2
                rejected(data,'INVENTORY_NESTED_SCHEMA_UNSUPPORTED')
                data=fixture();data[key]='preserve-malformed'
                rejected(data,'INVENTORY_STATE_INVALID')
            end
            for _,version in ipairs({0,-1,1.5,'2',false}) do
                local data=fixture();data.schemaVersion=version
                rejected(data,'INVENTORY_SCHEMA_UNSUPPORTED')
            end
            local future=fixture();future.schemaVersion=3
            rejected(future,'INVENTORY_SCHEMA_FUTURE')
            -- An owned item whose definition left the current catalog keeps its raw bytes and blocks the save.
            local orphan=fixture();orphan.items.owned.templateId='not-current-equipment'
            rejected(orphan,'INVENTORY_CONTENT_REFERENCE_UNRESOLVED')
            for _,rootVersion in ipairs({1,2}) do
                local data=fixture();data.schemaVersion=rootVersion;data.appliedOps=nil
                inventory:RestorePayload(_HttpService:JSONEncode(data))
                local migrated=inventory:MigrateToCurrent()
                assert(migrated.ok and migrated.changed, 'missing operation ledger was not supplemented')
                local restored=inventory:GetData()
                assert(type(restored.appliedOps)=='table' and restored.appliedOps.schemaVersion==1)
                assert(restored.itemUseBindings['old-use'].fingerprint=='held-binding')
                assert(restored.pendingEngravingChoice.token=='held-choice' and restored.stackables.mastery_stone==17)
                assert(restored.dataVersion==(rootVersion==1 and 9 or 8))
                local second=inventory:MigrateToCurrent()
                assert(second.ok and not second.changed, 'ledger supplementation repeated')
            end
            -- Supported released roots and growth markers supplement once, preserving owned state.
            for _,rootVersion in ipairs({1,2}) do
                for _,growth in ipairs({'ABSENT',0,1,2,3}) do
                    local data=fixture();data.schemaVersion=rootVersion
                    if growth=='ABSENT' then data.growthDataVersion=nil else data.growthDataVersion=growth end
                    inventory:RestorePayload(_HttpService:JSONEncode(data))
                    local result=inventory:MigrateToCurrent()
                    assert(result.ok, result.code)
                    local saved=inventory.PayloadJson
                    inventory:RestorePayload(saved)
                    assert(inventory:ValidatePayload())
                    local loaded=inventory:GetData()
                    -- Soul stones (soulStoneDataVersion 1): the engraving moves to an unequipped stone, original kept.
                    assert(loaded.items.owned.bonuses.str==99 and loaded.items.owned.engravingSockets[1].occupied==false)
                    assert(loaded.soulStones['soul-migrated:owned'].engravingSockets[1].value==42)
                    assert(loaded.soulStones['soul-migrated:owned'].color=='RED')
                    assert(loaded.soulStones['soul-migrated:owned'].boundCharacterId=='')
                    assert(loaded.soulStoneMigration.items.owned.sockets[1].value==42)
                    assert(loaded.items.owned.optimizationActionId=='retained-item-receipt')
                    assert(loaded.items.owned.optimizedCharacterId=='hero')
                    assert(loaded.stackables.mastery_stone==17 and loaded.appliedOps['old-grant']==true)
                    -- growthDataVersion stays 3 so live 24652947a still loads the account (2026-10-23).
                    assert(loaded.unknownOwnedField.held==23 and loaded.growthDataVersion==3 and loaded.soulStoneDataVersion==1)
                    assert(loaded.pendingEngravingChoice.token=='held-choice')
                    assert(loaded.pendingEngravingChoice.itemInstanceId=='soul-migrated:owned')
                    assert(loaded.pendingEngravingChoice.targetKind=='SOUL_STONE')
                    assert(loaded.pendingEngravingChoice.candidateSocket.value==19)
                    assert(loaded.pendingEngravingChoice.costSnapshot.engraving_scroll_chaos_free==1)
                    assert(loaded.itemUseBindings['old-use'].fingerprint=='held-binding')
                    assert(loaded.legacyEngravingScrolls.engraving_scroll_low_str==4)
                    assert(loaded.retiredUnusedMaterials.MAT_SLIME_GEL==8)
                    local repeatMigration=inventory:MigrateToCurrent()
                    assert(repeatMigration.ok and not repeatMigration.changed)
                    -- Successful JSON reloads may reorder object keys; every saved value must remain equal.
                    assert(sameLogicalInventoryJson(inventory.PayloadJson,saved))
                end
            end
        ''')

    def test_saved_bonuses_survive_reload_and_migration_without_catalog_rebuild(self):
        root = Path(__file__).resolve().parents[4]
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            row = next(item for item in csv.DictReader(stream) if item["templateId"] == "wp_rust_sword")
        self.h.load_class("CombatFormulaLogic", only={"NormalizeElementKey"})
        self.h.load_class("PersistencePayloadCacheLogic", only={"Resolve"})
        # a68c9f651: owned-item reads during migration go through GetOwned (current catalog only).
        self.h.load_class("EquipmentCatalogLogic", only={
            "Get", "GetOwned", "BuildInventoryItem", "ApplyOption", "ElementKey"})
        self.h.load_class("PlayerInventorySupportLogic", only={
            "BuildMigrateToCurrent", "EnsureItemEngravingSockets", "FindEquippedOwner"})
        self.h.load_class("PlayerInventoryComponent", only={
            "GetData", "CreateWorkingCopy", "ReplaceData", "RestorePayload",
            "MigrateToCurrent", "RepairEquipmentBindings", "FindEquippedOwner",
            "BuildDefaultStackables"})
        self.h.lua.globals().sword = self.h.lua.table_from(
            self._equipment_entry(row), recursive=True)
        result = self.h.lua.eval("""function()
            local catalog = _EquipmentCatalogLogic
            catalog.Templates = {wp_rust_sword=sword}
            catalog.EnsureLoaded = function() return true end
            _SkillCatalogCodecLogic = {CopyValue=function(_, value) return value end}
            _CombatRuntimeCatalogLogic = {EnsureLoaded=function() return true end, GetInteger=function(_, key)
                local values = {MILLI_PER_WORLD_UNIT=1000, EQUIPMENT_RANGED_THRESHOLD_MILLI=3000,
                    EQUIPMENT_PREFERRED_RANGE_MILLI_PER_WORLD=850, MILLISECONDS_PER_SECOND=1000,
                    BASIC_ATTACK_DEFAULT_INTERVAL_MS=1000, BASIS_POINTS=10000, PERCENTAGE_POINT_BP=100}
                return values[key]
            end}
            _CombatSpatialCatalogLogic = { GetDeploymentRules=function() return authoredCombatDeployment end,GetWeaponRuleForTemplate=function() return nil end,
                GetInteger=function() return 100 end}
            _SkillProjectionDomainLogic = {NormalizeSkillStoneStackables=function() return false end, ConvertLegacyFragments=function() return false end}
            _ResourceLedgerDomainLogic = {ReportMisfiledBalances=function() end}
            local inventory = _PlayerInventoryComponent
            inventory.BuildDefaultStackables = function() return {schemaVersion=1} end
            local current = catalog:BuildInventoryItem("saved-sword", "wp_rust_sword", false)
            local stored = catalog:BuildInventoryItem("saved-sword", "wp_rust_sword", false)
            stored.bonuses.str = 99
            stored.bonuses.masterOptions = {{op="STAT_FLAT", stat="str", value=99}}
            local data = {schemaVersion=2, dataVersion=4, capacity=200,
                items={schemaVersion=1, ["saved-sword"]=stored},
                equippedByCharacter={schemaVersion=1}, stackables={schemaVersion=1},
                growthDataVersion=2, appliedOps={schemaVersion=1}, lastActionId=""}
            inventory:ReplaceData(data)
            local migrated = inventory:MigrateToCurrent()
            local reloaded = inventory:GetData().items["saved-sword"]
            return {migrated.ok, current.bonuses.str, reloaded.bonuses.str,
                reloaded.bonuses.masterOptions[1].value, reloaded.templateId}
        end""")()
        values = list(result.values())
        self.assertTrue(values[0])
        self.assertEqual(values[1], 0)
        self.assertEqual(values[2], 99)
        self.assertEqual(values[3], 99)
        self.assertEqual(values[4], "wp_rust_sword")

    def test_isolated_aegis_options_drop_grant_and_reload_inventory_json(self):
        """EQ02: drop, grant, equip, then JSON reload before combat and exploration consumption."""
        root = Path(__file__).resolve().parents[4]
        catalog_path = root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv"
        template_id = "eq_eq02_isolated_aegis"
        with catalog_path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertNotIn(template_id, {row["templateId"] for row in rows})
        source = next(row for row in rows if row["templateId"] == "ar_world_aegis")
        isolated = self._equipment_entry(source)
        isolated["id"] = template_id
        with (root / "RootDesk/MyDesk/Data/Catalogs/SettlementProgressionGradeData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            top = next(row for row in csv.DictReader(stream) if row["grade"] == "TOP")
        with (root / "RootDesk/MyDesk/Data/Catalogs/ExplorationThemeRuleData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            lava = next(row for row in csv.DictReader(stream) if row["themeId"] == "LAVA")
        lava_rules = {
            column: int(lava[column]) for column in (
                "actionMaxHpDamageBp", "ambushBonusBp", "guardedAmbushBonusBp", "traceBonusTurns",
                "gimmickDifficultyBp", "failedGimmickRewardQualityBp")}
        self.assertEqual(lava_rules["actionMaxHpDamageBp"], 300)
        self.h.load_class("DeterministicRandomLogic", only={"Djb2HashFromSeedV1"})
        self.h.load_class("FixedPointMathLogic", only={"BasisPointsFull", "BasisPointsPerPercent"})
        self.h.load_class("ExplorationPartyHpDomainLogic")
        self.h.load_class("CombatFormulaLogic", only={
            "NormalizeElementKey", "Clamp", "MulBp", "ReduceStatusDuration"})
        self.h.load_class("PersistencePayloadCacheLogic", only={"Resolve"})
        self.h.load_class("EquipmentCatalogLogic", only={
            "Get", "BuildInventoryItem", "ApplyOption", "ElementKey", "ProjectCurrentItem"})
        self.h.load_class("PlayerInventorySupportLogic", only={
            "EquipmentSlotField", "FindEquippedOwner", "BuildSimulateEquip", "BuildApplyEquip",
            "BuildEquippedCombatBonuses", "EnsureItemEngravingSockets"})
        self.h.load_class("PlayerInventoryComponent", only={
            "GetData", "CreateWorkingCopy", "ReplaceData", "RestorePayload",
            "ApplyEquip", "IsValidEquippedItem", "GetEquippedCombatBonuses",
            "BuildEquipmentExplorationModifiers"})
        self.h.load_class("SettlementRewardPolicyLogic", only={
            "AppendEquipmentDrop", "AppendEquipmentDropFor", "SelectDroppedEquipmentTemplate",
            "SelectDroppedEquipmentTemplateFor", "StableRewardRoll", "RollEquipmentLevel", "RollEquipmentLevelFor",
            "ResolveEquipmentLevelWeights", "RetainDiscreteDrop", "ReportRewardFault", "AddFact"})
        self.h.load_class("SettlementRewardSupportLogic", only={
            "SupportGrantInventory", "SupportGrantInventoryData"})
        self.h.load_class("ExpeditionMaintenanceRosterPolicyLogic", only={
            "BuildDynamicSelections", "SlotLabel", "NonWeaponStatLines", "ExplorationOptionLine"})
        self.h.load_class("WarehousePresentationLogic", only={
            "EquipmentStatLines", "FormatEquipmentValue"})
        self.h.load_class("ClientDisplaySettingsLogic", only={"StatLabel", "UsesEnglishStatLabels"})
        # Feed the current authored Korean labels to the real formatters. The
        # old echo-key port cannot verify the visible status-reduction line.
        translations = {}
        for path in (root / "RootDesk/MyDesk/Data/Catalogs").glob("Locale*Data.csv"):
            with path.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream):
                    if "Key" in row and "ko" in row:
                        translations[row["Key"]] = row["ko"]
        self.h.lua.globals().equipmentPresentationStrings = self.h.lua.table_from(translations)
        self._install_presentation_copy("equipmentPresentationStrings")
        self.h.load_class("DungeonExplorationRulesSupportLogic", only={
            "BuildApplyThemeAction", "BuildPartyExplorationModifier", "ExplorationEffectMatches"})
        self.h.lua.globals().isolatedTemplate = self.h.lua.table_from(isolated, recursive=True)
        self.h.lua.globals().topGrade = self.h.lua.table_from({
            "equipmentLevelWeights": json.loads(top["equipmentLevelWeightsJson"]),
            "equipmentSlotWeights": json.loads(top["equipmentSlotWeightsJson"]),
        }, recursive=True)
        self.h.lua.globals().lavaRules = self.h.lua.table_from(lava_rules)
        result = self.h.lua.eval("""function()
            local catalog = _EquipmentCatalogLogic
            catalog.Templates = { [isolatedTemplate.id] = isolatedTemplate }
            catalog.BySlot = { ARMOR = { isolatedTemplate.id } }
            catalog.EnsureLoaded = function() return true end
            _SkillCatalogCodecLogic = {CopyValue=function(_, value) return value end}
            _CombatRuntimeCatalogLogic = {EnsureLoaded=function() return true end, GetInteger=function(_, key)
                local values = {BASIS_POINTS=10000, PERCENTAGE_POINT_BP=100}
                return values[key]
            end}
            _CombatDefinitionRepositoryLogic = {GetCombatInteger=function(_, key)
                local values = {STATUS_REDUCTION_CAP_BP=8000, BASIS_POINTS=10000, HALF_UP_OFFSET=5000}
                return values[key]
            end}
            _ResourceEconomyCatalogLogic = {
                GetSettlementNumber=function(_, key)
                    if key == "BASIS_POINTS" then return 10000 end
                    return 0
                end,
                GetSettlementGrade=function(_, grade)
                    if grade == "TOP" then return topGrade end
                    return nil
                end,
                GetSettlementJson=function() return nil end
            }
            _ExplorationRuleCatalogLogic = {
                GetThemeRules=function(_, theme)
                    if string.upper(theme or "") == "LAVA" then return lavaRules end
                    return nil
                end,
                GetAction=function(_, action)
                    if action == "ACTION" then return {consumesAction=true, themeEffect=""} end
                    return nil
                end,
                NormalizeTheme=function(_, theme) return string.upper(theme or "") end
            }
            local policy = _SettlementRewardPolicyLogic
            local droppedSeed = 0
            local cargoItems = nil
            for seed = 1, 240 do
                local items = {}
                local accepted = policy:AppendEquipmentDrop(items, {runId="eq02", seed=seed}, "TOP", 10000, "eq02")
                if accepted and items[1] ~= nil and items[1].templateId == isolatedTemplate.id then
                    droppedSeed = seed
                    cargoItems = items
                    break
                end
            end
            if droppedSeed == 0 then return {0, "", false, "", "", "", false, "", 0, 0, 0, 0} end
            local inventory = _PlayerInventoryComponent
            inventory:ReplaceData({schemaVersion=2, dataVersion=1, capacity=8,
                items={schemaVersion=1}, equippedByCharacter={schemaVersion=1},
                stackables={schemaVersion=1}, growthDataVersion=1,
                appliedOps={schemaVersion=1}, lastActionId=""})
            local settlement = {settlementId="eq02-settlement", cargo={items=cargoItems}, reportFacts={}}
            local granted = _SettlementRewardSupportLogic:SupportGrantInventory(settlement, inventory)
            local instanceId = "eq02-settlement:inventory:1:1"
            local grantedData = inventory:GetData()
            local characters = {FindCharacter=function(_, id)
                if id == "hero" then return {level=99, retired=false, runLockId=""} end
            end, BumpEquipmentVersion=function() end}
            local applied = inventory:ApplyEquip("hero", instanceId, grantedData.dataVersion, "eq02-equip", characters)
            if not applied.ok then
                return {droppedSeed, instanceId, false, "", "", "", false, applied.code or "", 0, 0, 0, 0}
            end
            local saved = inventory.PayloadJson
            inventory:RestorePayload(saved)
            local reloaded = inventory:GetData()
            local item = reloaded.items[instanceId]
            local slots = reloaded.equippedByCharacter.hero
            local first = item ~= nil and item.bonuses.masterOptions[1] or nil
            local second = item ~= nil and item.bonuses.masterOptions[2] or nil
            local kept = granted.ok == true and item ~= nil and slots ~= nil and slots.armor == instanceId
                and item.templateId == isolatedTemplate.id
                and first.op == "ENVIRONMENT_DAMAGE_RATE" and first.value == -0.15
                and second.op == "STATUS_DURATION_REDUCTION_RATE" and second.value == 0.2
            local selection = _ExpeditionMaintenanceRosterPolicyLogic:BuildDynamicSelections({
                characters={{characterId="hero", retired=false}}, inventory=reloaded}, "hero", instanceId, "ARMOR")
            local lines = _WarehousePresentationLogic:EquipmentStatLines(item)
            local shownId = selection.itemIdsBySlot.ARMOR[1] or ""
            local statusLine = ""
            for _, line in ipairs(lines) do
                if string.find(line, "상태이상 감소", 1, true) ~= nil then statusLine = line end
            end
            local bonuses = item.bonuses
            local formula = _CombatFormulaLogic
            local plainDuration = formula:ReduceStatusDuration(10000, {statusReductionBp=0})
            local gearedDuration = formula:ReduceStatusDuration(10000, {statusReductionBp=bonuses.statusReductionBp})
            local modifiers = inventory:BuildEquipmentExplorationModifiers(bonuses.masterOptions)
            local function party(withGear)
                return {snapshots={{characterId="hero",
                    explorationModifiers=withGear and modifiers or {}}},
                    memberHpBp={schemaVersion=2, hero=10000}}
            end
            local rules = _DungeonExplorationRulesSupportLogic
            local plainTheme = rules:BuildApplyThemeAction(party(false), "LAVA", "ACTION")
            local gearedTheme = rules:BuildApplyThemeAction(party(true), "LAVA", "ACTION")
            return {droppedSeed, instanceId, kept, saved,
                shownId, statusLine, true, "",
                plainDuration, gearedDuration,
                plainTheme.appliedHpDeltaBp or 0, gearedTheme.appliedHpDeltaBp or 0}
        end""")()
        values = list(result.values())
        self.assertGreater(values[0], 0)
        self.assertEqual(values[1], "eq02-settlement:inventory:1:1")
        self.assertTrue(values[2])
        self.assertIn(template_id, values[3])
        self.assertEqual(values[4], values[1])
        self.assertEqual(values[5], "상태이상 감소  20%")
        self.assertTrue(values[6], values[7])
        self.assertEqual(values[8], 10000)
        self.assertEqual(values[9], 8000)
        self.assertEqual(values[8] - values[9], 2000)
        self.assertEqual(values[10], -300)
        self.assertEqual(values[11], -255)
        self.assertEqual(values[11] - values[10], 45)

    def _load_authored_equipment_catalog(self):
        """Load the real catalog and its authored dependencies for integration checks."""
        root = Path(__file__).resolve().parents[4]
        catalog_dir = root / "RootDesk/MyDesk/Data/Catalogs"
        with (catalog_dir / "EquipmentCatalogData.csv").open(encoding="utf-8-sig", newline="") as stream:
            equipment_rows = list(csv.DictReader(stream))
        enabled_ids = [row["templateId"] for row in equipment_rows if row["enabled"] == "true"]
        self.assertEqual(len(equipment_rows), 82)
        self.assertEqual(len(enabled_ids), 82)
        for name in (
                "MasterDataValueLogic", "ValidationResultLogic", "SkillCatalogCodecLogic",
                "CombatDefinitionRepositoryLogic", "CombatRuntimeCatalogLogic",
                "CombatSpatialCatalogLogic", "EquipmentOptionContractLogic"):
            self.h.load_class(name)
        self.h.load_class("CombatFormulaLogic", only={"NormalizeElementKey"})
        self.h.load_class("EquipmentCatalogLogic")
        handles = {}
        for name in (
                "CombatRuntimeRuleData", "DataSetManifestData", "CombatRoleAliasData",
                "CombatSkillData", "CombatEffectData", "CombatEncounterData", "CombatFormulaData",
                "CombatSpatialRuleData", "WeaponReachRuleData",
                "EquipmentCatalogData", "EquipmentAliasData", "EquipmentData"):
            with (catalog_dir / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            handles[name] = self.h.lua.table_from({
                "GetRowCount": lambda _, rows=rows: len(rows),
                "GetCell": lambda _, index, key, rows=rows: rows[index - 1].get(key, ""),
            })
        self.h.lua.globals()._DataService = self.h.lua.table_from({
            "GetTable": lambda _, name: handles.get(name),
        })
        return enabled_ids

    def test_enabled_catalog_loads_and_builds_every_template(self):
        enabled_ids = self._load_authored_equipment_catalog()
        checked = self.h.lua.eval("""function()
            local catalog = _EquipmentCatalogLogic
            if catalog:EnsureLoaded() ~= true or catalog.IsReady ~= true then
                local errors = security_error_logs or {}
                return {false, 0, errors[#errors] or "ENSURE_LOADED_FAILED"}
            end
            local built = 0
            for _, templateId in ipairs(catalog.TemplateOrder) do
                local entry = catalog:Get(templateId)
                local item = catalog:BuildInventoryItem("item-" .. templateId, templateId, false)
                local optionCount = 0
                for _, _ in ipairs(entry ~= nil and entry.options or {}) do
                    optionCount = optionCount + 1
                end
                local storedCount = 0
                local stored = item ~= nil and item.bonuses ~= nil and item.bonuses.masterOptions or nil
                if stored ~= nil then
                    for _, _ in ipairs(stored) do storedCount = storedCount + 1 end
                end
                if entry == nil or entry.id ~= templateId or item == nil
                    or item.templateId ~= templateId or item.itemInstanceId ~= "item-" .. templateId
                    or type(item.bonuses) ~= "table" or optionCount ~= storedCount then
                    return {false, built, templateId}
                end
                built = built + 1
            end
            return {true, built, ""}
        end""")()
        values = list(checked.values())
        self.assertTrue(values[0], values[2])
        self.assertEqual(values[1], len(enabled_ids))
        self.assertEqual(values[2], "")

        # Old saved gear uses the current range without rewriting its instance.
        ranges = {
            "wp_rust_sword": 0, "wp_mercenary_greatsword": 0, "wp_flame_blade": 0,
            "wp_guardian_blade": 0, "wp_volcanic_greatsword": 0, "wp_worldroot_blade": 0,
            "wp_frost_spear": 1, "wp_hunter_shortbow": 2,
            "wp_eagle_longbow": 2, "wp_tempest_longbow": 2,
            "wp_plague_staff": 3, "wp_frost_archon_staff": 3,
        }
        for template_id in enabled_ids:
            for prefix, bonus in (("wp_sword_", 0), ("wp_bow_", 2), ("wp_staff_", 3)):
                if template_id.startswith(prefix):
                    ranges[template_id] = bonus
        project = self.h.lua.eval("""function(templateId)
            local fresh = _EquipmentCatalogLogic:BuildInventoryItem("owned", templateId, true)
            local saved = _MasterDataValueLogic:CopyValue(fresh)
            saved.bonuses.rangeBonusCells = 9
            saved.locked = true
            local current = _EquipmentCatalogLogic:ProjectCurrentItem(saved)
            return fresh.bonuses.rangeBonusCells, current.bonuses.rangeBonusCells,
                saved.bonuses.rangeBonusCells, current.itemInstanceId, current.locked
        end""")
        for template_id, bonus in ranges.items():
            with self.subTest(template=template_id):
                self.assertEqual(project(template_id), (bonus, bonus, 9, "owned", True))

    def test_new_bows_are_physical_ranged_three_cell_weapons(self):
        self._load_authored_equipment_catalog()
        count = self.h.lua.eval('''function()
            local catalog = _EquipmentCatalogLogic
            assert(catalog:EnsureLoaded())
            local count = 0
            for _, id in ipairs(catalog.BySlot.WEAPON) do
                if string.sub(id, 1, 7) == "wp_bow_" then
                    local entry = catalog:Get(id)
                    local item = catalog:BuildInventoryItem("bow-probe", id, false)
                    assert(entry.drop_enabled == true)
                    assert(item.bonuses.weaponReachType == "BOW")
                    assert(item.bonuses.weaponType == "RANGED" and item.bonuses.attackType == "PHYSICAL")
                    assert(item.bonuses.rangeBonusCells == 2 and item.bonuses.rangeMilli == 3000)
                    assert(item.bonuses.attackIntervalMs == 700)
                    count = count + 1
                end
            end
            return count
        end''')()
        self.assertEqual(count, 10)

    def test_weapon_catalog_rejects_fixed_options(self):
        self._load_authored_equipment_catalog()
        result = self.h.lua.eval('''function()
            local catalog = _EquipmentCatalogLogic
            assert(catalog:EnsureLoaded())
            local count = 0
            for _, id in ipairs(catalog.BySlot.WEAPON) do
                assert(next(catalog.Templates[id].options) == nil, id)
                count = count + 1
            end
            local entry = catalog.Templates[catalog.BySlot.WEAPON[1]]
            entry.options = {{op="STAT_FLAT", stat="str", value=1}}
            local rejected = catalog:ValidateCatalog() ~= true
            local built = catalog:BuildInventoryItem("test", entry.id, false)
            entry.options = {}
            return count, rejected, built.bonuses.str, built.bonuses.masterOptions == nil,
                catalog:ValidateCatalog()
        end''')()
        self.assertEqual(result, (50, True, 0, True, True))

    def test_owned_weapon_projection_removes_old_effects_and_keeps_engravings(self):
        self._load_authored_equipment_catalog()
        self.h.load_class("PlayerClientSnapshotProjectorLogic", only={"CopyValue", "ProjectInventory"})
        self.h.load_class("PlayerInventorySupportLogic", only={
            "BuildEquippedCombatBonuses", "EnsureItemEngravingSockets"})
        self.h.load_class("PlayerInventoryComponent", only={"GetEquippedStatBonuses", "IsValidEquippedItem"})
        result = self.h.lua.eval('''function()
            local catalog = _EquipmentCatalogLogic
            local saved = catalog:BuildInventoryItem("owned", "wp_rust_sword", true)
            saved.locked, saved.boundCharacterId = true, "hero"
            saved.bonuses.str, saved.bonuses.maxHp = 99, 999
            saved.bonuses.defense, saved.bonuses.criticalDamageBp = 500, 9000
            saved.bonuses.fireResistBp, saved.bonuses.healingDoneBp = 1000, 2000
            saved.bonuses.masterOptions = {{op="ENVIRONMENT_DAMAGE_RATE", value=-0.5}}
            saved.bonuses.roleLabel, saved.bonuses.combatSkillId = "MELEE", "starter"
            saved.engravingSockets = {
                {occupied=true, optionType="STAT_STR", tier="T1", value=4},
                {occupied=true, optionType="ACCURACY", tier="T1", value=100},
                {occupied=true, optionType="ELEMENT_ATTACK_FIRE", tier="T1", value=3}}
            local original = _HttpService:JSONEncode(saved)
            local data = {items={owned=saved}, equippedByCharacter={hero={weapon="owned", armor="", accessory=""}}}
            _PlayerInventoryComponent.GetData = function() return data end
            _SkillEconomyCatalogLogic = {ResolveEngravingPower=function() return 1 end}
            local display = _PlayerClientSnapshotProjectorLogic:ProjectInventory(data).items.owned
            local stats = _PlayerInventoryComponent:GetEquippedStatBonuses("hero")
            local combat = _PlayerInventorySupportLogic:BuildEquippedCombatBonuses(data, "hero", _PlayerInventoryComponent)
            assert(display.bonuses.str == 0 and (display.bonuses.maxHp or 0) == 0)
            assert(display.bonuses.defense == nil and display.bonuses.criticalDamageBp == nil)
            assert(display.bonuses.fireResistBp == nil and display.bonuses.healingDoneBp == nil)
            assert(display.bonuses.masterOptions == nil and #combat.masterOptions == 0)
            assert(combat.defense == 0 and combat.maxHp == 0 and combat.criticalDamageBp == 0)
            assert(combat.elementResistBp.FIRE == 0 and combat.healingDoneBp == 0)
            assert(stats.str == 4 and combat.accuracyBp == 100 and combat.elementAttackFlat.FIRE == 3)
            assert(display.locked and display.accountBound and not display.decomposable)
            assert(display.itemInstanceId == "owned" and display.boundCharacterId == "hero")
            assert(display.bonuses.roleLabel == "MELEE" and display.bonuses.combatSkillId == "starter")
            assert(display.engravingSockets[1].value == 4 and display.engravingSockets[3].value == 3)
            assert(_HttpService:JSONEncode(saved) == original, "projection mutated the saved item")
            display.engravingSockets[1].value = 999
            assert(saved.engravingSockets[1].value == 4, "projection aliases engraving state")
            return true
        end''')()
        self.assertTrue(result)

    def test_warehouse_and_picker_show_only_core_weapon_stats_and_one_cell_range(self):
        self._load_authored_equipment_catalog()
        self.h.load_class("ExpeditionMaintenanceRosterPolicyLogic", only={
            "WeaponStatLines", "FormatItemSpec", "SlotLabel"})
        self.h.load_class("WarehousePresentationLogic", only={"EquipmentStatLines", "FormatEquipmentValue"})
        root = Path(__file__).resolve().parents[4]
        translations = {}
        for path in (root / "RootDesk/MyDesk/Data/Catalogs").glob("Locale*Data.csv"):
            with path.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream):
                    if "Key" in row and "ko" in row:
                        translations[row["Key"]] = row["ko"]
        self.h.lua.globals().weaponLabels = self.h.lua.table_from(translations)
        self._install_presentation_copy("weaponLabels")
        result = self.h.lua.eval(r'''function()
            local catalog = _EquipmentCatalogLogic
            assert(catalog:EnsureLoaded())
            local count = 0
            -- The authored header copy (ui.maintenance.083 starts with a blank line) owns its own breaks.
            local copy = _PresentationCopyCatalogLogic
            local _, headerBreaks = string.gsub(copy:Text("ui.maintenance.083") .. copy:Text("ui.maintenance.084"), "\n", "")
            for _, id in ipairs(catalog.BySlot.WEAPON) do
                local item = catalog:BuildInventoryItem("test", id, false)
                -- Old hidden effects must never leak into the presentation whitelist.
                item.bonuses.str, item.bonuses.healingDoneBp = 999, 999
                local lines = _WarehousePresentationLogic:EquipmentStatLines(item)
                local spec = _ExpeditionMaintenanceRosterPolicyLogic:FormatItemSpec({}, item)
                local expected = item.bonuses.attackElement == "NONE" and 7 or 8
                assert(#lines == expected + 2, id)
                local _, breaks = string.gsub(spec, "\n", "")
                assert(breaks == headerBreaks + expected, "picker must fit header plus core stats: " .. id)
                local core = "\n" .. table.concat(lines, "\n", 1, expected)
                assert(string.sub(spec, -#core) == core, "picker must end with exactly the core stats: " .. id)
                local text = table.concat(lines, "\n")
                assert(string.find(text, "사거리  " .. tostring(1 + item.bonuses.rangeBonusCells) .. " 칸", 1, true), id)
                assert(not string.find(text, "추가 사거리", 1, true), id)
                assert(not string.find(text, "999", 1, true), id)
                if item.bonuses.attackElement == "NONE" then
                    assert(string.find(text, "공격 속성  무속성", 1, true), id)
                    assert(not string.find(text, "속성 비율", 1, true), id)
                end
                count = count + 1
            end
            local bare = _ExpeditionMaintenanceRosterPolicyLogic:WeaponStatLines({slot="WEAPON", bonuses={}})
            assert(bare[5] == "사거리  1 칸" and bare[6] == "치명타 확률  0%")
            return count
        end''')()
        self.assertEqual(result, 50)


    def _load_equipment_presentation(self):
        self.h.load_class("ExpeditionMaintenanceRosterPolicyLogic", only={
            "NonWeaponStatLines", "ExplorationOptionLine", "FormatItemSpec", "SlotLabel"})
        self.h.load_class("WarehousePresentationLogic", only={"EquipmentStatLines"})
        self.h.load_class("ClientDisplaySettingsLogic", only={"StatLabel", "UsesEnglishStatLabels"})
        translations = {}
        for path in (Path(__file__).resolve().parents[4] / "RootDesk/MyDesk/Data/Catalogs").glob("Locale*Data.csv"):
            with path.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream):
                    if "Key" in row and "ko" in row:
                        translations[row["Key"]] = row["ko"]
        self.h.lua.globals().equipmentLabels = self.h.lua.table_from(translations)
        self._install_presentation_copy("equipmentLabels")

    def test_armor_and_accessory_details_show_real_effects_without_weapon_fields(self):
        self._load_authored_equipment_catalog()
        self._load_equipment_presentation()
        result = self.h.lua.eval(r'''function()
            local catalog = _EquipmentCatalogLogic
            assert(catalog:EnsureLoaded())
            local count = 0
            local details = {}
            for _, slot in ipairs({"ARMOR", "ACCESSORY"}) do
                for _, id in ipairs(catalog.BySlot[slot]) do
                    local item = catalog:BuildInventoryItem("owned", id, false)
                    -- Legacy weapon fields must not be presented as armor/accessory effects.
                    item.bonuses.attack, item.bonuses.magic = 999, 999
                    item.bonuses.attackIntervalMs, item.bonuses.rangeMilli = 999, 999
                    local lines = _WarehousePresentationLogic:EquipmentStatLines(item)
                    local text = table.concat(lines, "\n")
                    local spec = _ExpeditionMaintenanceRosterPolicyLogic:FormatItemSpec({}, item)
                    assert(#lines > 0, id)
                    assert(not string.find(text, "999", 1, true), id)
                    for _, forbidden in ipairs({"AD", "AP", "공격 간격", "사거리", "공격 방식", "masterOptions", "Bp"}) do
                        assert(not string.find(spec, forbidden, 1, true), id .. ":" .. forbidden)
                    end
                    for _, line in ipairs(_ExpeditionMaintenanceRosterPolicyLogic:NonWeaponStatLines(item)) do
                        assert(string.find(spec, line, 1, true) and string.find(text, line, 1, true), id)
                    end
                    if slot == "ARMOR" then
                        assert(string.find(text, "물리 피해 감소", 1, true), id)
                        assert(string.find(text, "마법 피해 감소", 1, true), id)
                    end
                    details[id] = text
                    count = count + 1
                end
            end
            local expected = {
                ar_world_aegis={"38%", "30%", "50%", "20%", "환경 피해 -15%"},
                ar_ember_vest={"화산 · 환경 피해 -5%"},
                ar_tideweave_coat={"협곡 · 전투 후 보급품 비용 -1"},
                ar_glacier_mantle={"빙하 · 기동력 페널티 완화 +10%p"},
                -- bc7c76ae rebalance (mirrored in GDD appendix 13): ration +3 -> +4, mining 1.54% -> 4%.
                ac_ration_pouch={"시작/최대 보급품 +4 (파티 합산 최대 +10)"},
                ac_miner_charm={"채광 보너스 +4%"},
                ac_runic_decoder={"유적/마법 기믹 판정 +6%p"},
                ac_swift_anklet={"파티 기동력 +1 (동일 효과 최고값만)"},
                ac_path_compass={"발견한 노드의 인접 링크 위험도 공개"},
                ac_watchers_monocle={"정밀 명중  8%p", "흔적 해석 결과 +1단계"},
                ac_crown_fortunate_paths={"추가 일반 묶음 확률 +12%p", "좋은 이벤트 가중치 +12%"}
            }
            for id, phrases in pairs(expected) do
                for _, phrase in ipairs(phrases) do
                    assert(string.find(details[id], phrase, 1, true), id .. ": " .. phrase .. "\n" .. details[id])
                end
            end
            return count
        end''')()
        self.assertEqual(result, 32)

    def test_owned_nonweapon_projection_replaces_stale_effects_without_mutating_save(self):
        self._load_authored_equipment_catalog()
        result = self.h.lua.eval('''function()
            local catalog = _EquipmentCatalogLogic
            assert(catalog:EnsureLoaded())
            local count = 0
            for _, slot in ipairs({"ARMOR", "ACCESSORY"}) do
                for _, id in ipairs(catalog.BySlot[slot]) do
                    local fresh = catalog:BuildInventoryItem("owned", id, false)
                    local saved = _MasterDataValueLogic:CopyValue(fresh)
                    saved.bonuses.attack, saved.bonuses.magic = 999, 999
                    saved.bonuses.attackIntervalMs, saved.bonuses.rangeMilli = 999, 999
                    saved.bonuses.defense, saved.bonuses.healingDoneBp = 999, 999
                    saved.bonuses.masterOptions = {{op="STAT_FLAT", stat="str", value=999}}
                    saved.locked, saved.accountBound, saved.decomposable = true, true, false
                    saved.boundCharacterId = "hero"
                    saved.engravingSockets = {{occupied=true, optionType="MAX_HP_FLAT", value=42}}
                    local original = _HttpService:JSONEncode(saved)
                    local current = catalog:ProjectCurrentItem(saved)
                    local function same(a, b)
                        if type(a) ~= "table" or type(b) ~= "table" then return a == b end
                        for k, v in pairs(a) do if not same(v, b[k]) then return false end end
                        for k, _ in pairs(b) do if a[k] == nil then return false end end
                        return true
                    end
                    assert(same(current.bonuses, fresh.bonuses), id)
                    assert(current.itemInstanceId == "owned" and current.boundCharacterId == "hero", id)
                    assert(current.locked and current.accountBound and not current.decomposable, id)
                    assert(current.engravingSockets[1].value == 42, id)
                    current.engravingSockets[1].value = 0
                    assert(_HttpService:JSONEncode(saved) == original, "mutated saved item " .. id)
                    count = count + 1
                end
            end
            return count
        end''')()
        self.assertEqual(result, 32)

    def test_accessory_names_and_icons_match_verified_maple_sources(self):
        root = Path(__file__).resolve().parents[4]
        def rows(name):
            with (root / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
                return list(csv.DictReader(stream))
        catalog = {r["templateId"]: r for r in rows("EquipmentCatalogData") if r["slot"] == "ACCESSORY"}
        visuals = {r["templateId"]: r for r in rows("EquipmentVisualData")}
        # Since 7cbe359c the Locale "Source" column holds source-language copy, not the legacy
        # alias; accessory copy is keyed equipment.accessory.NN after the EQ_X_NN alias.
        locales = {r["Key"]: r for r in rows("LocaleCharacterData")}
        sources = json.loads((root / "Docs/Assets/AccessorySources.json").read_text(encoding="utf-8"))["rows"]
        self.assertEqual(set(catalog), {r["templateId"] for r in sources})
        self.assertEqual(len({r["avatarItemRuid"] for r in sources}), 17)
        for source in sources:
            with self.subTest(template=source["templateId"]):
                item, visual = catalog[source["templateId"]], visuals[source["templateId"]]
                self.assertEqual(item["displayName"], source["verifiedResourceName"])
                self.assertEqual(item["sourceItemId"], source["sourceItemId"])
                locale_key = "equipment.accessory." + item["legacyAlias"].rsplit("_", 1)[1]
                self.assertEqual(locales[locale_key]["ko"], item["displayName"])
                self.assertEqual(visual["avatarSlot"], "EAR_ACCESSORY")
                # 2026-10-21: equipped accessories draw their earring on the member's avatar.
                self.assertEqual(visual["rendererContract"], "EQUIP_AND_ICON")
                self.assertEqual(visual["avatarItemRuid"], source["avatarItemRuid"])
                self.assertEqual(visual["iconImageRuid"], "thumbnail://" + source["avatarItemRuid"])


    def test_equipment_visual_startup_validation_accepts_accessories(self):
        root = Path(__file__).resolve().parents[4] / "RootDesk/MyDesk/Data/Catalogs"
        with (root / "EquipmentVisualData.csv").open(encoding="utf-8-sig", newline="") as stream:
            visuals = list(csv.DictReader(stream))
        with (root / "EquipmentCatalogData.csv").open(encoding="utf-8-sig", newline="") as stream:
            ids = {r["templateId"]: True for r in csv.DictReader(stream)}
        self.h.load_class("ContentValidatorLogic", only={"ValidateEquipmentVisualMappings", "IsPlainRuid"})
        handle = self.h.lua.table_from({
            "GetRowCount": lambda _: len(visuals),
            "GetCell": lambda _, index, key: visuals[index - 1].get(key, ""),
        })
        self.h.lua.globals()._DataService = self.h.lua.table_from({"GetTable": lambda _, name: handle})
        validate = self.h.lua.eval("function(ids) return _ContentValidatorLogic:ValidateEquipmentVisualMappings(ids) end")
        result = validate(self.h.lua.table_from(ids))
        self.assertTrue(result["ok"], result["code"])
        self.assertEqual(result["equipmentCount"], 82)
        visuals[-1]["avatarSlot"] = "UNKNOWN_SLOT"
        result = validate(self.h.lua.table_from(ids))
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "EQUIPMENT_VISUAL_INVALID")

    def _equipment_entry(self, row):
        entry = {
            "id": row["templateId"],
            "slot": row["slot"],
            "level": int(row["level"]),
            "power_score": int(row["powerScore"]),
            "options": json.loads(row["optionsJson"] or "[]"),
            "range_bonus_cells": int(row["rangeBonusCells"] or 0),
            "drop_enabled": row["dropEnabled"] == "true",
        }
        for target, column in (("damage_type", "damageType"), ("element", "element")):
            if row[column]:
                entry[target] = row[column]
        for target, column in (
                ("element_ratio", "elementRatio"), ("attack", "attack"),
                ("base_attack_interval_sec", "attackIntervalSec"), ("range", "range"),
                ("reach_milli_override", "reachMilliOverride"),
                ("critical_rate", "criticalRate"),
                ("physical_reduction", "physicalReduction"),
                ("magic_reduction", "magicReduction")):
            if row[column] != "":
                entry[target] = float(row[column])
        if row["elementResistJson"]:
            entry["element_resist"] = json.loads(row["elementResistJson"])
        return entry


if __name__ == "__main__":
    unittest.main(verbosity=2)
