"""Player-facing level/grade power must not leak the research valuation.

The production mLua creates items, projects saved inventory and builds character
snapshots. Formatter checks supply only localization strings; they are not a
claim that the native Maker UI was opened or visually inspected.
"""
from __future__ import annotations

import copy
import csv
import json
import unittest
from pathlib import Path

from tools.msw.balance.power_calibration_host import CalibrationHost
from tools.msw.balance.power_simulator import base_build

ROOT = Path(__file__).resolve().parents[4]


class PublicPowerSeparationTests(unittest.TestCase):
    def setUp(self):
        self.host = CalibrationHost(ROOT)

    def tearDown(self):
        self.host.verify()

    def equipment_score(self, slot, level):
        return self.host.call("SkillGrowthRuleCatalogLogic", "GetEquipmentSlotLevelScore", slot, level)

    def test_all_equipment_templates_use_their_level_not_individual_power(self):
        rows = self.host.rows("EquipmentCatalogData")
        self.assertEqual(len(rows), 72)
        for row in rows:
            with self.subTest(template=row["templateId"]):
                item = self.host.call("EquipmentCatalogLogic", "BuildInventoryItem", "owned", row["templateId"], True)
                self.assertEqual(item.powerScore, self.equipment_score(row["slot"], int(row["level"])))
        # Pure expedition utility has zero internal combat value, NOT zero level.
        pouch = self.host.call("EquipmentCatalogLogic", "BuildInventoryItem", "pouch", "ac_ration_pouch", True)
        self.assertEqual(pouch.powerScore, self.equipment_score("ACCESSORY", 1))

    def test_individual_csv_or_saved_power_cannot_change_public_item_score(self):
        rows = self.host.rows("EquipmentCatalogData")
        next(r for r in rows if r["templateId"] == "ac_ration_pouch")["powerScore"] = "999999"
        alternate = CalibrationHost(ROOT, row_overrides={"EquipmentCatalogData": rows})
        item = alternate.plain(alternate.call("EquipmentCatalogLogic", "BuildInventoryItem", "saved", "ac_ration_pouch", True))
        self.assertEqual(item["powerScore"], self.equipment_score("ACCESSORY", 1))
        item.update(powerScore=123456, locked=True, boundCharacterId="owner")
        item["bonuses"]["powerScore"] = 654321
        before = copy.deepcopy(item)
        projected = self.host.plain(self.host.call("EquipmentCatalogLogic", "ProjectCurrentItem", item))
        self.assertEqual(projected["powerScore"], self.equipment_score("ACCESSORY", 1))
        self.assertNotIn("powerScore", projected["bonuses"])
        self.assertEqual(item, before)
        self.assertTrue(projected["locked"])
        self.assertEqual(projected["boundCharacterId"], "owner")
        alternate.verify()

    def test_public_character_power_uses_stats_equipment_level_and_unique_grade(self):
        build = base_build("physical", 10)
        build["equipment"].update(armor="ar_recruit_mail", accessory="ac_ration_pouch")
        snapshot = self.host.snapshot(build)
        breakdown = snapshot["matchingPowerBreakdown"]
        self.assertEqual(breakdown["statScore"], 6 * 10 * 10)
        equipment = sum(self.equipment_score(slot, 1) for slot in ("WEAPON", "ARMOR", "ACCESSORY"))
        self.assertEqual(breakdown["equipmentScore"], equipment)
        self.assertEqual(breakdown["uniqueSkillScore"], 20)
        self.assertEqual(snapshot["power"], 600 + equipment + 20)
        swapped = copy.deepcopy(build)
        swapped["equipment"]["accessory"] = "ac_copper_luck_ring"
        self.assertEqual(self.host.snapshot(swapped)["power"], snapshot["power"])
        upgraded = copy.deepcopy(build)
        upgraded["equipment"]["armor"] = "ar_tracker_leather"
        self.assertEqual(self.host.snapshot(upgraded)["power"] - snapshot["power"],
                         self.equipment_score("ARMOR", 2) - self.equipment_score("ARMOR", 1))

    def test_all_six_base_stats_add_the_same_display_points(self):
        build = base_build("physical", 10)
        before = self.host.snapshot(build)
        for stat in ("str", "agi", "int", "vit", "sense", "luck"):
            with self.subTest(stat=stat):
                changed = copy.deepcopy(build)
                changed["character"]["stats"][stat] += 1
                self.assertEqual(self.host.snapshot(changed)["power"] - before["power"], 10)

    def test_same_grade_slot_skills_have_the_same_points_across_all_catalog_ids(self):
        scores = {"COMMON": 20, "RARE": 40, "EPIC": 80, "LEGENDARY": 150, "ULTIMATE": 260}
        rows = self.host.rows("MonsterSkillData")
        self.assertGreater(len(rows), 0)
        self.assertEqual(len({row["skillId"] for row in rows}), len(rows))
        for row in rows:
            with self.subTest(skill=row["skillId"]):
                character = {"promotion": 4, "skillSlots": {"slot1": row["skillId"]}}
                result = self.host.call("CharacterDataSupportLogic", "BuildCombatSkillSlotContext", character)
                self.assertEqual(result.slotSkillScore, scores[row["grade"]])

    def test_equipped_unique_stage_not_family_or_highest_unlock_sets_score(self):
        for stage, expected in enumerate((20, 40, 80, 150, 260), 1):
            for family in ("vitality", "gravity", "flurry"):
                with self.subTest(stage=stage, family=family):
                    build = base_build("physical", 20)
                    build["character"].update(uniqueSkillId="unique_v2_" + family,
                        uniqueSkillLevel=5, equippedUniqueSkillId=f"unique_v2_{family}_s{stage}")
                    result = self.host.snapshot(build)
                    self.assertEqual(result["matchingPowerBreakdown"]["uniqueSkillScore"], expected)

    def test_changing_actual_attack_leaves_public_score_unchanged(self):
        rows = self.host.rows("EquipmentCatalogData")
        row = next(r for r in rows if r["templateId"] == "wp_sword_1302000")
        row["attack"] = str(int(row["attack"]) + 50)
        changed = CalibrationHost(ROOT, row_overrides={"EquipmentCatalogData": rows})
        build = base_build("physical", 10)
        before, after = self.host.snapshot(build), changed.snapshot(build)
        self.assertEqual(before["power"], after["power"])
        self.assertEqual(after["attack"] - before["attack"], 50)
        changed.verify()

    def test_changing_only_display_score_does_not_change_the_battle(self):
        rows = self.host.rows("SkillPowerScoreData")
        for row in rows:
            if row["sourceKind"].startswith("EQUIPMENT_"):
                row["powerScore"] = str(int(row["powerScore"]) * 3)
        changed = CalibrationHost(ROOT, row_overrides={"SkillPowerScoreData": rows})
        a, b = base_build("physical", 14), base_build("magic", 14)
        left, right = self.host.freeze(a), self.host.freeze(b)
        new_left, new_right = changed.freeze(a), changed.freeze(b)
        self.assertNotEqual(left["power"], new_left["power"])
        for mode in (1, 3):
            self.assertEqual(self.host.duel(left, right, 17092651, mode, [left, right]),
                             changed.duel(new_left, new_right, 17092651, mode, [new_left, new_right]))
        changed.verify()

    def test_missing_equipment_level_fails_catalog_validation(self):
        rows = [r for r in self.host.rows("SkillPowerScoreData")
                if not (r["sourceKind"] == "EQUIPMENT_ARMOR_LEVEL" and r["sourceKey"] == "6")]
        broken = CalibrationHost(ROOT, row_overrides={"SkillPowerScoreData": rows})
        self.assertFalse(broken.call("SkillGrowthRuleCatalogLogic", "EnsureLoaded"))
        self.assertTrue(broken.errors)

    def test_equipment_formatters_do_not_print_individual_power(self):
        translations = {}
        for path in (ROOT / "RootDesk/MyDesk/Data/Catalogs").glob("Locale*Data.csv"):
            with path.open(encoding="utf-8-sig", newline="") as stream:
                for row in csv.DictReader(stream):
                    if "Key" in row and "ko" in row:
                        translations[row["Key"]] = row["ko"]
        self.host.lua.globals()._PresentationCopyCatalogLogic = self.host.table({
            "Text": lambda _, key: translations[key]})
        self.host.lua.globals()._ClientDisplaySettingsLogic = self.host.table({
            "StatLabel": lambda _, stat: stat.upper()})
        item = {"slot": "WEAPON", "equipmentLevel": 4, "powerScore": 987654,
                "description": "fixture-description", "bonuses": {"attack": 17, "powerScore": 123456}}
        lines = self.host.plain(self.host.call("WarehousePresentationLogic", "EquipmentStatLines", item))
        text = "\n".join(lines)
        engraving = self.host.call("MagicEngravingPresenterLogic", "FormatBaseStats", item)
        for rendered in (text, engraving):
            self.assertNotIn("987654", rendered)
            self.assertNotIn("123456", rendered)
            self.assertNotIn("powerScore", rendered)
            self.assertIn("17", rendered)
        self.assertIn("Lv.4", engraving)

    def test_injury_changes_combat_not_public_power_and_does_not_mutate_source(self):
        build = base_build("physical", 20)
        base = self.host.snapshot(build)
        expected = self.host.call("PlayerClientSnapshotProjectorLogic", "ResolveDisplayPower", base)
        for severity in ("LIGHT", "HEAVY"):
            injured = copy.deepcopy(build)
            injured["character"]["injury"] = {"severity": severity}
            # Light injury is intentionally cleared outside an active expedition.
            injured["character"]["runLockId"] = "injury-projection-fixture"
            snapshot = self.host.snapshot(injured)
            saved = copy.deepcopy(snapshot)
            public = self.host.call("PlayerClientSnapshotProjectorLogic", "ResolveDisplayPower", snapshot)
            self.assertEqual(public, expected)
            self.assertLess(snapshot["power"], base["power"])
            self.assertLess(snapshot["maxHp"], base["maxHp"])
            self.assertLess(snapshot["attack"], base["attack"])
            self.assertEqual(snapshot, saved)

    def test_real_roster_projection_uses_uninjured_sum_but_keeps_actual_derived_hp(self):
        build = base_build("physical", 20)
        build["character"]["injury"] = {"severity": "LIGHT"}
        build["character"]["runLockId"] = "injury-projection-fixture"
        snapshot = self.host.snapshot(build)
        character = {**build["character"], "characterId": "analysis-character", "appearance": {}}
        # Only component access and avatar rendering are fixtures; the roster
        # projector and derived combat calculation execute their production code.
        self.host.lua.globals()._AvatarEquipmentAppearanceLogic = self.host.table({"Build": lambda *_: self.host.table({})})
        domains = self.host.table({"characterComponent": {"BuildCombatantSnapshot": lambda *_: self.host.table(snapshot)},
                                   "inventoryComponent": {}})
        details = self.host.table({})
        projected = self.host.plain(self.host.call("PlayerClientSnapshotProjectorLogic", "SupportProjectCharacterRoster",
                                  domains, {"characters": [character]}, {}, details, 8000))[0]
        self.assertEqual(projected["power"], snapshot["uninjuredPower"])
        self.assertNotIn("injuryBp", projected["matchingPowerBreakdown"])
        self.assertNotEqual(snapshot["matchingPowerBreakdown"]["injuryBp"], 10000)
        self.assertEqual(projected["injury"]["severity"], "LIGHT")

    def test_public_slot_level_means_include_utility_and_all_items_fit_twenty_percent(self):
        from tools.msw.balance.equipment_value_budget import EquipmentValueModel
        from tools.msw.balance.power_display_calibration import derive_equipment_scores
        evidence = json.loads((ROOT / "SimulationReports/item-skill-balance-20260927/theme-display-round-06/mathematical-balance.json").read_text(encoding="utf-8"))
        model = EquipmentValueModel(evidence["runtime_constants"], evidence["policy"])
        model.anchors, model.utility_price = evidence["top_budgets"], evidence["utility_price"]
        derived = derive_equipment_scores(model, self.host.rows("EquipmentCatalogData"))
        self.assertEqual(derived["outliers"], [])
        for row in derived["levels"]:
            self.assertEqual(self.equipment_score(row["slot"], row["level"]), row["public_points"])
            self.assertLessEqual(abs(row["rounding_error"]), .5)
        pouch = next(v for v in derived["items"] if v["id"] == "ac_ration_pouch")
        self.assertEqual(pouch["internal_combat_points"], 0)
        self.assertGreater(pouch["internal_total_points"], 0)
        self.assertTrue(pouch["within_20_percent"])

    def test_theme_supply_saving_is_real_only_inside_its_theme(self):
        base = base_build("physical", 20)
        plain = self.host.freeze(base, omit_unique=True)
        equipped = copy.deepcopy(base)
        equipped["equipment"]["accessory"] = "ac_pearl_breather"
        wearer = self.host.freeze(equipped, omit_unique=True)
        self.assertEqual(wearer["stats"]["vit"], plain["stats"]["vit"])
        self.assertEqual(wearer["maxHp"] - plain["maxHp"], 11)
        for theme, expected in (("canyon", -1), ("forest", 0)):
            with self.subTest(theme=theme):
                control = self.host.call("DungeonExplorationRulesLogic", "GetMoveSupplyCost",
                                         [plain, plain, plain], theme, False)
                treatment = self.host.call("DungeonExplorationRulesLogic", "GetMoveSupplyCost",
                                           [wearer, plain, plain], theme, False)
                self.assertEqual(treatment - control, expected)

    def test_theme_modifier_buckets_keep_target_restrictions(self):
        base = base_build("physical", 20)
        plain = self.host.freeze(base, omit_unique=True)
        for template, slot, operation, theme, value in (
                ("ar_ember_vest", "armor", "ENVIRONMENT_DAMAGE_RATE", "volcano", -.05),
                ("ar_tideweave_coat", "armor", "POST_COMBAT_SUPPLY_FLAT", "canyon", -1),
                ("ar_glacier_mantle", "armor", "THEME_MOBILITY_PENALTY_PP", "glacier", -10),
                ("ac_ember_talisman", "accessory", "ENVIRONMENT_DAMAGE_RATE", "volcano", -.05),
                ("ac_frost_talisman", "accessory", "THEME_MOBILITY_PENALTY_PP", "glacier", -5)):
            with self.subTest(template=template):
                build = copy.deepcopy(base)
                build["equipment"][slot] = template
                snapshots = [self.host.freeze(build, omit_unique=True), plain, plain]
                active = self.host.call("DungeonExplorationRulesLogic", "GetPartyExplorationModifier",
                                        snapshots, operation, theme, "")
                inactive = self.host.call("DungeonExplorationRulesLogic", "GetPartyExplorationModifier",
                                          snapshots, operation, "forest", "")
                self.assertAlmostEqual(active, value)
                self.assertEqual(inactive, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
