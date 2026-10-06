"""Equipment CSV rates through actual player/NPC snapshots and combat consumers.

Installed host Lua only: no Maker, accounts, storage, or widened PvP guards.
"""
from pathlib import Path
import hashlib
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import base_build


class EquipmentRateProjectionRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host = PowerHost(ROOT, gates={})
        for path in ("tools/msw/balance/power_host.py",
                     "tools/msw/balance/power_simulator.py",
                     "tools/msw/mlua_test_harness.py"):
            cls.host._read(ROOT / path)
        # Isolate equipment rates from the staff's MAGIC_WEAPON_SKILL_BONUS_BP skill/heal amplification.
        cls.host.lua.globals()._CombatDamageCalculationLogic.GetWeaponSkillBonusBp = lambda *_: 0

    @classmethod
    def tearDownClass(cls):
        cls.host.verify()
        digest = hashlib.sha256(json.dumps(cls.host.inputs, sort_keys=True,
                                          separators=(",", ":")).encode()).hexdigest()
        print(f"INPUTS_STABLE count={len(cls.host.inputs)} sha256={digest}")

    def tearDown(self):
        self.host.verify()
        self.assertEqual(self.host.adaptations, [])

    def snapshot(self, **equipment):
        build = base_build("magic", 10)
        build["equipment"].update(equipment)
        return self.host.snapshot(build)

    def unit(self, snapshot):
        return self.host.call("HeadlessCombatUnitTargetLogic", "BuildUnits",
                              [snapshot], {"kind": "MONSTER", "monsters": []})[1]

    def coefficient(self, unit):
        return self.host.call("CombatDamageCalculationLogic", "ResolveDamageEffect",
                              unit, {"kind": "DAMAGE", "damageType": "MAGICAL",
                                     "coefficientBp": 10000}).coefficientBp

    def heal(self, unit, amount, max_hp=1000):
        unit.hp, unit.maxHp = 1, max_hp
        self.host.call("HeadlessCombatVitalEffectLogic", "ApplyHealKindEffect",
                       unit, unit, {"kind": "HEAL", "baseHeal": amount,
                                    "intScale": 0, "coefficientBp": 10000},
                       [unit], [], 1, 10000)
        return unit.hp - 1

    def npc(self):
        snapshot = self.snapshot(accessory="ac_healer_brooch")
        snapshot["baseStats"] = base_build("magic", 10)["character"]["stats"]
        snapshot["generatedEquipment"] = [{"templateId": "wp_staff_1382000"},
                                          {"templateId": "ac_healer_brooch"}]
        compact = self.host.call("RivalSquadGenerationLogic", "CompactMember", snapshot)
        expanded = self.host.call("RivalSquadGenerationLogic", "ExpandMember", compact)
        self.assertIsNotNone(expanded)
        return self.host.plain(expanded)

    def finalize(self, snapshot, equipment):
        character = base_build("magic", 10)["character"]
        character["uniqueSkillId"] = ""
        return self.host.call("CharacterDataSupportLogic", "FinalizeCombatantCombatStats",
                              character, snapshot, equipment, [], 100, 10000, 10000)

    def test_player_magic_csv_rate(self):
        snapshot = self.snapshot(accessory="ac_mana_thread")
        self.assertEqual(snapshot["equipmentBonuses"]["magicDamageBp"], 200)
        self.assertEqual(self.coefficient(self.unit(snapshot)), 10200)

    def test_player_healer_csv_rate(self):
        snapshot = self.snapshot(accessory="ac_healer_brooch")
        self.assertEqual(snapshot["equipmentBonuses"]["healingDoneBp"], 500)
        self.assertEqual(self.heal(self.unit(snapshot), 100), 105)

    def test_phoenix_csv_rate_and_hp_cap(self):
        snapshot = self.snapshot(armor="ar_phoenix_robe")
        self.assertEqual(snapshot["equipmentBonuses"]["healingDoneBp"], 754)
        unit = self.unit(snapshot)
        self.assertEqual(self.heal(unit, 1000), 999)
        self.assertEqual(self.heal(unit, 1000, max_hp=2000), 1075)

    def test_npc_compact_expand_uses_finalizer_rate(self):
        snapshot = self.npc()
        self.assertEqual(snapshot["equipmentBonuses"]["healingDoneBp"], 500)
        unit = self.unit(snapshot)
        unit.hp, unit.maxHp = 1, 1000
        self.host.call("MonsterSkillV2CombatLogic", "Heal",
                       {"source": unit, "units": [unit], "cues": [], "tick": 1}, unit, 100)
        self.assertEqual(unit.hp - 1, 105)

    def test_no_rate_bonuses_keep_base_damage_and_healing(self):
        snapshot = self.snapshot()
        unit = self.unit(snapshot)
        self.assertEqual(self.coefficient(unit), 10000)
        self.assertEqual(self.heal(unit, 100), 100)

    def test_other_equipment_bonuses_remain_consumed_once(self):
        snapshot = self.snapshot(accessory="ac_ember_talisman", armor="ar_recruit_mail")
        unit = self.unit(snapshot)
        for key in ("maxHp", "attack", "magic", "statusReductionBp"):
            self.assertEqual(unit[key], snapshot[key])
        self.assertEqual(unit.elementResistBp.FIRE,
                         snapshot["equipmentBonuses"]["elementResistBp"]["FIRE"])
        self.assertEqual(unit.rangeCells, 1 + snapshot["equipmentBonuses"]["rangeBonusCells"])
        self.assertEqual(snapshot["equipmentBonuses"]["magicDamageBp"], 0)
        self.assertEqual(snapshot["equipmentBonuses"]["healingDoneBp"], 0)

    def test_existing_modifiers_survive_and_equipment_replacement_is_idempotent(self):
        snapshot = self.host.table({"stats": base_build("magic", 10)["character"]["stats"],
                                   "uniqueSkillId": "", "modifiers": {
                                       "magicDamageBp": 700, "healingDoneBp": 300,
                                       "damageDoneBp": 91}})
        equipment = self.snapshot(accessory="ac_mana_thread",
                                  armor="ar_phoenix_robe")["equipmentBonuses"]
        snapshot = self.finalize(snapshot, equipment)
        self.assertEqual(snapshot.modifiers.magicDamageBp, 900)
        self.assertEqual(snapshot.modifiers.healingDoneBp, 1054)
        snapshot.modifiers.magicDamageBp += 17
        for _ in range(3):
            snapshot = self.finalize(snapshot, equipment)
            self.assertEqual(snapshot.modifiers.magicDamageBp, 917)
            self.assertEqual(snapshot.modifiers.healingDoneBp, 1054)
            self.assertEqual(snapshot.modifiers.damageDoneBp, 91)
        snapshot = self.finalize(snapshot, {})
        self.assertEqual(snapshot.modifiers.magicDamageBp, 717)
        self.assertEqual(snapshot.modifiers.healingDoneBp, 300)
        snapshot = self.finalize(snapshot, equipment)
        self.assertEqual(snapshot.modifiers.magicDamageBp, 917)
        self.assertEqual(snapshot.modifiers.healingDoneBp, 1054)

    def test_repeated_player_and_npc_finalization_does_not_double_rates(self):
        for original in (self.snapshot(accessory="ac_mana_thread", armor="ar_phoenix_robe"),
                         self.npc()):
            with self.subTest(npc=original.get("generatedRival", False)):
                snapshot = self.host.table(original)
                expected = original["equipmentBonuses"]
                for _ in range(3):
                    snapshot = self.finalize(snapshot, expected)
                    self.assertEqual(snapshot.modifiers.magicDamageBp, expected["magicDamageBp"])
                    self.assertEqual(snapshot.modifiers.healingDoneBp, expected["healingDoneBp"])

    def test_distinct_equipment_healing_rates_stack_once(self):
        snapshot = self.snapshot(accessory="ac_healer_brooch", armor="ar_phoenix_robe")
        self.assertEqual(snapshot["equipmentBonuses"]["healingDoneBp"], 1254)
        self.assertEqual(self.heal(self.unit(snapshot), 1000, max_hp=2000), 1125)

    def test_public_and_legacy_frozen_modifiers_are_consumed_without_refinalizing(self):
        snapshot = self.snapshot(accessory="ac_mana_thread", armor="ar_phoenix_robe")
        before = json.dumps(snapshot, sort_keys=True)
        public = self.host.call("AsyncSnapshotLogic", "ProjectPublicCombatant", snapshot, 1)
        self.assertIsNone(public.characterId)
        self.assertEqual(self.coefficient(self.unit(public)), 10200)
        self.assertEqual(self.heal(self.unit(public), 1000, max_hp=2000), 1075)
        public.equipmentBonuses.maxHp = 99999
        self.assertEqual(json.dumps(snapshot, sort_keys=True), before)
        # Historical persisted modifiers are facts, even if today's CSV differs.
        frozen = self.snapshot(accessory="ac_mana_thread")
        frozen["modifiers"]["magicDamageBp"] = 700
        frozen.pop("appliedEquipmentRateModifiers", None)
        public = self.host.call("AsyncSnapshotLogic", "ProjectPublicCombatant", frozen, 1)
        self.assertEqual(self.coefficient(self.unit(public)), 10700)


if __name__ == "__main__":
    unittest.main(verbosity=2)
