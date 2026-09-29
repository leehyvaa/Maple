"""Balance patch invariants: old defaults, authored passives, owned-item projection."""
import copy
import json
import os
import unittest
from pathlib import Path

from tools.msw.balance.power_calibration_host import CalibrationHost
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import base_build

ROOT = Path(__file__).resolve().parents[4]
BASELINE = Path(os.environ.get("DE_BALANCE_BASELINE", ROOT))


class BalanceRuntimeProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host = CalibrationHost(ROOT)
        cls.before = CalibrationHost(BASELINE)
        cls.compatibility = CalibrationHost(ROOT, row_overrides={name: cls.before.rows(name) for name in
            ("EquipmentCatalogData", "MonsterSkillData", "UniqueSkillEvolutionData", "SkillPowerScoreData")})

    def test_default_passive_battle_results_unchanged(self):
        for suffix in ("mon_iron_mutt", "mon_forest_curse_eye", "mon_white_fang", "mon_coolie_zombie"):
            build = base_build("physical", 12)
            build["character"]["skillSlots"]["slot1"] = "skill_monster_" + suffix
            target = base_build("magic", 12)
            target["character"]["skillSlots"]["slot1"] = "skill_monster_mon_orange_mushroom"
            old_left, old_right = self.before.freeze(build), self.before.freeze(target)
            left, right = self.compatibility.freeze(build), self.compatibility.freeze(target)
            for mode in (1, 3):
                self.assertEqual(self.before.duel(old_left, old_right, 82711, mode, [old_left, old_right]),
                                 self.compatibility.duel(left, right, 82711, mode, [left, right]))

    def test_passive_mastery_scales_detached_nested_parameters(self):
        effect = {"op": "MONSTER_PASSIVE", "parameters": {"passive": "STORE", "healBp": 1500,
                  "shieldBp": 600, "valueBp": 1500}}
        one = self.host.plain(self.host.call("SkillMasteryScalingLogic", "ScaleMonsterPassive", effect, 1))
        higher = self.host.plain(self.host.call("SkillMasteryScalingLogic", "ScaleMonsterPassive", effect, 5))
        self.assertEqual(one, effect)
        self.assertGreater(higher["parameters"]["storeRateBp"], 2000)
        self.assertNotIn("storeRateBp", effect["parameters"])
        self.assertLessEqual(higher["parameters"]["valueBp"], 5000)

    def test_slow_resistance_threshold_changes_actual_status_duration_in_both_paths(self):
        for route in ("vital", "dispatch", "legacy"):
            for threshold, hp, status, reduction, expected in (
                (8000, 50, "SLOW", 0, 50), (2000, 30, "SLOW", 0, 100),
                (3500, 35, "SLOW", 0, 50), (3500, 36, "SLOW", 0, 100),
                (None, 35, "SLOW", 0, 50), (8000, 50, "STUN", 0, 100),
                (8000, 50, "SLOW", 2000, 40)):
                with self.subTest(route=route, threshold=threshold, hp=hp, status=status, reduction=reduction):
                    parameters = {"passive": "LOW_SLOW_RESIST", "valueBp": 5000}
                    if threshold is not None:
                        parameters["thresholdBp"] = threshold
                    self.host.lua.globals().balanceStatusCase = self.host.table({
                        "route": route, "hp": hp, "status": status, "reduction": reduction, "parameters": parameters})
                    duration = self.host.lua.execute('''
                        local case = balanceStatusCase
                        local source = {id="source"}
                        local target = {id="target",hp=case.hp,maxHp=100,statuses={},
                            statusReductionBp=case.reduction,monsterPassives={{p=case.parameters}}}
                        local effect = {statusId=case.status,durationTicks=100,magnitudeBp=1000}
                        local saved = _HeadlessCombatVitalEffectLogic
                        local logic = case.route == "vital" and saved or _HeadlessCombatEffectLogic
                        if case.route == "legacy" then _HeadlessCombatVitalEffectLogic = nil end
                        local ok, reason = pcall(function()
                            logic:ApplyStatusKindEffect(source,target,effect,{},7,10000)
                        end)
                        _HeadlessCombatVitalEffectLogic = saved
                        assert(ok,reason)
                        return target.statuses[case.status].expireTick - 7
                    ''')
                    self.assertEqual(duration, expected)

    def test_owned_equipment_projection_preserves_instance_and_does_not_mutate(self):
        item = self.host.plain(self.host.call("EquipmentCatalogLogic", "BuildInventoryItem",
                                             "persistent-instance", "wp_sword_1302000", True))
        item.update(locked=True, boundCharacterId="character-1", engravingSockets=[
                    {"occupied": True, "optionType": "STAT_STR", "tier": "T3", "value": 3}])
        item["bonuses"]["attack"] = 99999
        item["bonuses"]["magicDamageBp"] = 99999
        item["bonuses"]["roleLabel"] = "preserved-role"
        item["powerScore"] = 99999
        original = copy.deepcopy(item)
        projected = self.host.plain(self.host.call("EquipmentCatalogLogic", "ProjectCurrentItem", item))
        fresh = self.host.plain(self.host.call("EquipmentCatalogLogic", "BuildInventoryItem",
                                              "persistent-instance", item["templateId"], True))
        self.assertEqual(projected["bonuses"]["attack"], fresh["bonuses"]["attack"])
        self.assertNotIn("magicDamageBp", projected["bonuses"])
        self.assertEqual(projected["powerScore"], fresh["powerScore"])
        self.assertEqual(projected["bonuses"]["roleLabel"], "preserved-role")
        for key in item:
            if key not in ("bonuses", "equipmentLevel", "powerScore"):
                self.assertEqual(projected[key], item[key])
        self.assertEqual(item, original)
        self.assertEqual(self.host.plain(self.host.call("EquipmentCatalogLogic", "ProjectCurrentItem", projected)), projected)

    def test_client_inventory_receives_current_effects_without_storage_mutation(self):
        item = self.host.plain(self.host.call("EquipmentCatalogLogic", "BuildInventoryItem",
                                             "saved-item", "wp_sword_1302000", True))
        expected_attack = item["bonuses"]["attack"]
        item["bonuses"]["attack"] = 99999
        item["locked"] = True
        inventory = {"items": {"saved-item": item}, "dataVersion": 71,
                     "appliedOps": {"server-only-receipt": True}}
        lua_inventory = self.host.table(inventory)
        projected = self.host.plain(self.host.call("PlayerClientSnapshotProjectorLogic", "ProjectInventory", lua_inventory))
        self.assertEqual(projected["items"]["saved-item"]["bonuses"]["attack"], expected_attack)
        self.assertEqual(projected["items"]["saved-item"]["locked"], True)
        self.assertEqual(projected["dataVersion"], 71)
        self.assertNotIn("appliedOps", projected)
        self.assertEqual(self.host.plain(lua_inventory), inventory)

    def test_residual_accessory_hp_is_actual_combat_hp_not_exploration_vitality(self):
        rows = self.host.rows("EquipmentCatalogData")
        original = copy.deepcopy(next(row for row in rows if row["templateId"] == "ac_copper_luck_ring"))
        before_options = json.loads(original["optionsJson"])
        for row in rows:
            if row["templateId"] == original["templateId"]:
                row["optionsJson"] = json.dumps(before_options + [{"op": "MAX_HP_FLAT", "value": 33}])
        candidate = CalibrationHost(ROOT, row_overrides={"EquipmentCatalogData": rows})
        build = base_build("physical", 10)
        build["equipment"]["accessory"] = original["templateId"]
        old = self.host.freeze(build, omit_unique=True)
        new = candidate.freeze(build, omit_unique=True)
        self.assertEqual(new["maxHp"] - old["maxHp"], 33)
        self.assertEqual(new["stats"], old["stats"])
        self.assertEqual(json.loads(original["optionsJson"]), before_options)

    def test_every_owned_template_projects_live_catalog_without_losing_instance_state(self):
        previous = [r for r in self.before.rows("EquipmentCatalogData") if r["enabled"] == "true"]
        current = {r["templateId"] for r in self.host.rows("EquipmentCatalogData") if r["enabled"] == "true"}
        self.assertEqual({r["templateId"] for r in previous}, current)
        self.assertEqual(len(previous), 72)
        for row in previous:
            with self.subTest(template=row["templateId"]):
                item = self.before.plain(self.before.call("EquipmentCatalogLogic", "BuildInventoryItem",
                    "owned-" + row["templateId"], row["templateId"], True))
                item.update(locked=True, boundCharacterId="persisted-character", engravingSockets=[
                    {"occupied": True, "optionType": "STAT_STR", "tier": "T3", "value": 3}])
                saved = copy.deepcopy(item)
                actual = self.host.plain(self.host.call("EquipmentCatalogLogic", "ProjectCurrentItem", item))
                fresh = self.host.plain(self.host.call("EquipmentCatalogLogic", "BuildInventoryItem",
                    item["itemInstanceId"], row["templateId"], True))
                for key, value in fresh["bonuses"].items():
                    self.assertEqual(actual["bonuses"][key], value)
                self.assertEqual(actual["powerScore"], fresh["powerScore"])
                for key in saved:
                    if key not in ("bonuses", "equipmentLevel", "powerScore"):
                        self.assertEqual(actual[key], saved[key])
                self.assertEqual(item, saved)


if __name__ == "__main__":
    unittest.main()
