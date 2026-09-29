"""Actual published effects must match the measured candidate in real mLua.

These short regression duels verify publication/runtime equivalence. They are
not extra validation seeds and must not be counted as growth-curve evidence.
The immutable source and measured work directory are explicit external inputs.
"""
import json
import os
import unittest
from pathlib import Path

from tools.msw.balance.power_balance_design import BalanceDesign
from tools.msw.balance.power_balance_measure import stripped_build
from tools.msw.balance.power_balance_publish import same_cell
from tools.msw.balance.power_calibration_host import CalibrationHost


ROOT = Path(__file__).resolve().parents[4]
SOURCE = os.environ.get("DE_BALANCE_SOURCE")
WORK = os.environ.get("DE_BALANCE_WORK")
NUMERIC_EQUIPMENT = ("attack", "rangeBonusCells", "physicalReduction", "magicReduction", "elementResistJson", "optionsJson")


@unittest.skipUnless(SOURCE and WORK, "Requires explicit immutable balance source and measurement work")
class PublishedEffectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = CalibrationHost(Path(SOURCE))
        cls.live = CalibrationHost(ROOT)
        cls.reference_rows = {name: cls.reference.rows(name) for name in (
            "EquipmentCatalogData", "MonsterSkillData", "UniqueSkillEvolutionData", "SkillPowerScoreData")}
        cls.live_rows = {name: cls.live.rows(name) for name in cls.reference_rows}
        cls.receipts = [json.loads(path.read_text(encoding="utf-8"))
                        for path in Path(WORK).glob("publication-partial-*/receipt.json")]
        cls.ids = sorted({identifier for receipt in cls.receipts if receipt.get("applied")
                          for identifier in receipt["target_ids"]})
        if not cls.ids:
            raise AssertionError("No actual numeric publication to verify")
        cls.fits = {identifier: json.loads((Path(WORK) / "fit-results" / (identifier + ".json")).read_text(encoding="utf-8"))
                    for identifier in cls.ids}

    def test_published_numbers_and_authored_identity_are_live(self):
        for identifier, fit in self.fits.items():
            with self.subTest(item=identifier):
                name, key = {"equipment": ("EquipmentCatalogData", "templateId"),
                             "slot": ("MonsterSkillData", "skillId"),
                             "unique": ("UniqueSkillEvolutionData", "stageSkillId")}[fit["target"]["kind"]]
                live = next(row for row in self.live_rows[name] if row[key] == identifier)
                self.assertEqual(live[key], fit["target"]["row"][key])
                if fit["target"]["kind"] == "equipment":
                    for field in NUMERIC_EQUIPMENT:
                        self.assertTrue(same_cell(live[field], fit["row"][field], field), (identifier, field))
                    for field in ("legacyAlias", "level", "enabled", "dropEnabled"):
                        self.assertEqual(live[field], fit["target"]["row"][field])
                else:
                    self.assertEqual(json.loads(live["parametersJson"]), json.loads(fit["row"]["parametersJson"]))
                    if fit["target"]["kind"] == "slot":
                        master = json.loads((ROOT / "master/monster_skills.json").read_text(encoding="utf-8"))
                        authored = next(row for row in master if row["skillId"] == identifier)
                        self.assertEqual(live["description"], authored["description"])
                        self.assertEqual(json.loads(live["parametersJson"]), authored["parameters"])
                        self.assertEqual(live["grade"], fit["target"]["row"]["grade"])
                        self.assertEqual(live["acquisitionEnabled"], fit["target"]["row"]["acquisitionEnabled"])

    def test_live_runtime_matches_the_frozen_measured_effect(self):
        for identifier, fit in self.fits.items():
            with self.subTest(item=identifier):
                name, key = {"equipment": ("EquipmentCatalogData", "templateId"),
                             "slot": ("MonsterSkillData", "skillId"),
                             "unique": ("UniqueSkillEvolutionData", "stageSkillId")}[fit["target"]["kind"]]
                live_row = next(row for row in self.live_rows[name] if row[key] == identifier)
                expected_rows = {**self.reference_rows, name: [fit["row"] if row[key] == identifier else row
                                 for row in self.reference_rows[name]]}
                observed_rows = {**self.reference_rows, name: [live_row if row[key] == identifier else row
                                 for row in self.reference_rows[name]]}
                expected = CalibrationHost(Path(SOURCE), row_overrides=expected_rows)
                actual = CalibrationHost(ROOT, row_overrides=observed_rows)
                designs = [BalanceDesign(host) for host in (expected, actual)]
                for style in ("physical", "magic"):
                    if fit["target"]["slot"] == "WEAPON" and style != fit["row"]["damageType"]:
                        continue
                    pairs = [design.pair(fit["target"], style, 20, fit["selected"]) for design in designs]
                    companions = [expected.freeze(stripped_build(kind, 20), omit_unique=True)
                                  for kind in ("physical", "magic")]
                    for mode in (1, 3):
                        left = expected.duel(*pairs[0], 190927, mode, companions)
                        right = actual.duel(*pairs[1], 190927, mode, companions)
                        self.assertEqual(right, left, (identifier, style, mode))
                expected.verify()
                actual.verify()


if __name__ == "__main__":
    unittest.main()
