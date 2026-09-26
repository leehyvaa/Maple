"""Identity and contamination checks for the explicit calibration controls."""
import copy
import json
import os
import unittest
from pathlib import Path

from tools.msw.balance.power_calibration_host import CalibrationHost
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import base_build


ROOT = Path(os.environ.get("DE_BALANCE_BASELINE", Path(__file__).resolve().parents[4]))


class CalibrationControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ordinary = PowerHost(ROOT, verify_each_snapshot=False)
        cls.controlled = CalibrationHost(ROOT)
        cls.build = base_build("physical", 10)
        cls.build["character"].update(uniqueSkillId="unique_v2_flurry_s3", uniqueSkillLevel=5,
                                       equippedUniqueSkillId="unique_v2_flurry_s3")
        cls.build["character"]["skillSlots"]["slot1"] = "skill_monster_mon_orange_mushroom"

    def test_frozen_ordinary_inputs_preserve_complete_result(self):
        left = self.ordinary.snapshot(self.build)
        right_build = base_build("magic", 10)
        right = self.ordinary.snapshot(right_build)
        frozen_left = self.controlled.freeze(self.build, suppress_fallback=False)
        frozen_right = self.controlled.freeze(right_build, suppress_fallback=False)
        for frozen, original in ((frozen_left, left), (frozen_right, right)):
            self.assertEqual({k: v for k, v in frozen.items() if k != "_powerCalibration"}, original)
        for mode in (1, 3):
            for seed in (71201, 71202):
                expected = self.ordinary.duel(left, right, seed, mode, [left, right])
                actual = self.controlled.duel(frozen_left, frozen_right, seed, mode,
                                              [frozen_left, frozen_right])
                self.assertEqual(actual, expected)

    def test_explicit_no_skill_has_basic_attacks_without_role_fallback(self):
        empty = self.controlled.freeze(base_build("physical", 10), omit_unique=True)
        self.assertEqual(empty["uniqueSkillId"], "")
        bundles = empty["_powerCalibration"]["bundles"]
        for bundle in bundles:
            self.assertNotIn("skill", bundle["choice"])
            self.assertFalse(bundle["loadout"]["skills"])
        result = self.controlled.duel(empty, empty, 81301)
        self.assertTrue(any(unit["damage"] > 0 for unit in result["units"]))
        self.assertTrue(all(unit["casts"] == 0 for unit in result["units"]))

    def test_changed_runtime_catalog_does_not_change_frozen_reference(self):
        rows = self.controlled.rows("MonsterSkillData")
        for row in rows:
            if row["skillId"] == "skill_monster_mon_orange_mushroom":
                parameters = json.loads(row["parametersJson"])
                parameters["coefficientBp"] = 24000
                row["parametersJson"] = json.dumps(parameters, separators=(",", ":"))
        unique_rows = self.controlled.rows("UniqueSkillEvolutionData")
        for row in unique_rows:
            if row["stageSkillId"] == "unique_v2_flurry_s3":
                parameters = json.loads(row["parametersJson"])
                parameters["hasteBp"] = 1600
                row["parametersJson"] = json.dumps(parameters, separators=(",", ":"))
        changed = CalibrationHost(ROOT, row_overrides={"MonsterSkillData": rows,
                                                       "UniqueSkillEvolutionData": unique_rows})
        left = self.controlled.freeze(self.build)
        right = self.controlled.freeze(base_build("magic", 10))
        before_hash = self.controlled.fingerprint(left)
        for mode in (1, 3):
            expected = self.controlled.duel(left, right, 91401, mode, [left, right])
            actual = changed.duel(left, right, 91401, mode, [left, right])
            self.assertEqual(actual, expected)
        self.assertEqual(self.controlled.fingerprint(left), before_hash)
        self.assertNotEqual(changed.freeze(self.build)["_powerCalibration"], left["_powerCalibration"])

    def test_prepared_lua_snapshots_preserve_results_and_inputs(self):
        left = self.controlled.freeze(self.build)
        right = self.controlled.freeze(base_build("magic", 10))
        companions = [left, right]
        prepared_left, prepared_right = self.controlled.table(left), self.controlled.table(right)
        prepared_companions = self.controlled.table(companions)
        for mode in (1, 3):
            for seed in (927101, 927102):
                expected = self.controlled.duel(left, right, seed, mode, companions)
                actual = self.controlled.duel(prepared_left, prepared_right, seed, mode, prepared_companions)
                self.assertEqual(actual, expected)
        self.assertEqual(self.controlled.plain(prepared_left), left)
        self.assertEqual(self.controlled.plain(prepared_right), right)
        self.assertEqual(self.controlled.plain(prepared_companions), companions)


if __name__ == "__main__":
    unittest.main()
