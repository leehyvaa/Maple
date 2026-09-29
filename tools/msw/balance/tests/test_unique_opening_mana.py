"""Native capstone readiness: bounded authored input, never persisted resource.

These are functional and old-input equivalence checks, not measured balance.
Counterfactual rows stay in host memory; native Maker verification is separate.
"""
import copy
import json
import os
import unittest
from pathlib import Path

from tools.msw.balance.power_calibration_host import CalibrationHost
from tools.msw.balance.power_balance_design import BalanceDesign
from tools.msw.balance.power_balance_measure import stripped_build

ROOT = Path(__file__).resolve().parents[4]


class OpeningManaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = CalibrationHost(ROOT).rows("UniqueSkillEvolutionData")

    def host_with(self, identifier, value):
        rows = copy.deepcopy(self.rows)
        row = next(r for r in rows if r["stageSkillId"] == identifier)
        p = json.loads(row["parametersJson"])
        if value is None:
            p.pop("openingMp", None)
        else:
            p["openingMp"] = value
        row["parametersJson"] = json.dumps(p)
        return CalibrationHost(ROOT, row_overrides={"UniqueSkillEvolutionData": rows})

    def unit(self, host, identifier, inherited=(), starting=0):
        unit = host.table({"id": "fixture", "team": "PARTY", "alive": True, "hp": 1000,
            "maxHp": 1000, "mp": starting, "uniqueSkillId": identifier, "uniqueSkillLevel": 5,
            "inheritedUniqueSkillIds": list(inherited)})
        host.call("UniqueSkillEvolutionCombatLogic", "Initialize", unit)
        return unit

    def test_only_native_stage_five_sets_opening_value_and_never_stacks(self):
        for family in ("shadow", "gravity"):
            identifier = f"unique_v2_{family}_s5"
            for value in (1, 2):
                with self.subTest(family=family, value=value):
                    host = self.host_with(identifier, value)
                    unit = self.unit(host, identifier, [identifier, "unique_v2_bulwark_s4"])
                    self.assertEqual(unit.maxMp, 3)
                    self.assertEqual(unit.mp, value)
                    self.assertEqual(len(unit.evolutions), 2)
                    host.call("UniqueSkillEvolutionCombatLogic", "Initialize", unit)
                    self.assertEqual(unit.mp, value, "initialization sets a value, never adds it")
                    native_other = self.unit(host, "unique_v2_vitality_s1", [identifier])
                    self.assertEqual(native_other.mp, 0)
                    self.assertEqual(len(native_other.evolutions), 1)
                    host.verify()

    def test_omitted_or_zero_keeps_existing_initialization_semantics(self):
        for value in (None, 0):
            host = self.host_with("unique_v2_shadow_s5", value)
            unit = self.unit(host, "unique_v2_shadow_s5", starting=1)
            self.assertEqual(unit.mp, 1)
            self.assertEqual(unit.maxMp, 3)
            host.verify()

    def test_catalog_rejects_out_of_range_fractional_lower_stage_and_passive(self):
        for identifier, value in (("unique_v2_shadow_s5", 3), ("unique_v2_gravity_s5", 1.5),
                ("unique_v2_shadow_s5", -1), ("unique_v2_shadow_s4", 1),
                ("unique_v2_flurry_s5", 2)):
            with self.subTest(identifier=identifier, value=value):
                host = self.host_with(identifier, value)
                self.assertFalse(host.call("UniqueSkillEvolutionCatalogLogic", "EnsureLoaded"))
                self.assertTrue(host.errors)

    def test_normal_battle_initialization_and_spawn_cue_keep_the_declared_value(self):
        identifier = "unique_v2_shadow_s5"
        host = self.host_with(identifier, 2)
        build = stripped_build("physical", 20)
        build["character"].update(uniqueSkillId=identifier, equippedUniqueSkillId=identifier,
                                  uniqueSkillLevel=5)
        snapshot = host.freeze(build)
        state = host.call("HeadlessCombatLogic", "InitializeBattleState", [snapshot],
                          {"kind": "RIVAL", "monsters": []}, 123927)
        unit = state.units[1]
        self.assertEqual(unit.maxMp, 3)
        self.assertEqual(unit.mp, 2)
        host.call("HeadlessCombatLogic", "EmitBattleSpawnCues", state.units, state.cues)
        spawn = next(cue for cue in host.plain(state.cues)
                     if cue["type"] == "SPAWN" and cue["unitId"] == unit.id)
        self.assertEqual((spawn["mp"], spawn["maxMp"]), (2, 3))
        host.verify()

    @unittest.skipUnless(os.environ.get("DE_OPENING_BEFORE_SOURCE"), "Requires explicit immutable pre-change source")
    def test_missing_and_zero_preserve_complete_prechange_battles(self):
        source = Path(os.environ["DE_OPENING_BEFORE_SOURCE"])
        before = CalibrationHost(source)
        for family in ("shadow", "gravity"):
            identifier = f"unique_v2_{family}_s5"
            for value in (None, 0):
                # Freeze every other definition to the same dataset, including
                # armor changed by this session; this test isolates runtime MP.
                unique_rows = before.rows("UniqueSkillEvolutionData")
                row = next(r for r in unique_rows if r["stageSkillId"] == identifier)
                parameters = json.loads(row["parametersJson"])
                if value is None:
                    parameters.pop("openingMp", None)
                else:
                    parameters["openingMp"] = value
                row["parametersJson"] = json.dumps(parameters)
                current = CalibrationHost(ROOT, row_overrides={
                    name: unique_rows if name == "UniqueSkillEvolutionData" else before.rows(name)
                    for name in ("UniqueSkillEvolutionData", "EquipmentCatalogData", "MonsterSkillData", "SkillPowerScoreData")})
                for style in ("physical", "magic"):
                    designs = [BalanceDesign(h) for h in (before, current)]
                    targets = [next(t for t in d.targets if t["id"] == identifier) for d in designs]
                    pairs = [d.pair(t, style, 20, "solo") for d,t in zip(designs, targets)]
                    companions = [before.freeze(stripped_build(s, 20), omit_unique=True)
                                  for s in ("physical", "magic")]
                    for mode in (1, 3):
                        self.assertEqual(before.duel(*pairs[0], 198271, mode, companions),
                                         current.duel(*pairs[1], 198271, mode, companions))
                current.verify()
        before.verify()


if __name__ == "__main__":
    unittest.main()
