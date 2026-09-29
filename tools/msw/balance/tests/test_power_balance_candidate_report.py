"""Mixed-catalog reporting contracts. Fabricated values are not battle evidence."""
import unittest

from tools.msw.balance.power_balance_candidate_report import effect_values, matches_effect


class CandidateReportTests(unittest.TestCase):
    def test_equipment_checks_every_effect_cell_without_requiring_skill_parameters(self):
        target = {"kind": "equipment"}
        row = {"attack": "", "rangeBonusCells": "", "physicalReduction": ".12",
               "magicReduction": ".05", "elementResistJson": '{"ice":0.2}',
               "optionsJson": '[{"op":"MAX_HP_FLAT","value":10}]'}
        self.assertTrue(matches_effect(target, row, {**row, "physicalReduction": "0.1200"}))
        self.assertFalse(matches_effect(target, row, {**row, "magicReduction": ".06"}))
        self.assertFalse(matches_effect(target, row, None))
        values = effect_values(target, row)
        self.assertEqual(values["elementResistJson"], {"ice": .2})
        self.assertEqual(values["optionsJson"][0]["value"], 10)

    def test_unique_and_slot_values_compare_semantically_without_using_display_scores(self):
        row = {"parametersJson": '{"coefficientBp":1500,"durationSec":2}'}
        for kind in ("unique", "slot"):
            target = {"kind": kind}
            self.assertTrue(matches_effect(target, row, {
                "parametersJson": '{"durationSec":2.0,"coefficientBp":1500}', "powerScore": "999"}))
            self.assertFalse(matches_effect(target, row, {"parametersJson": '{"coefficientBp":1600}'}))
            self.assertEqual(effect_values(target, row)["durationSec"], 2)


if __name__ == "__main__":
    unittest.main()
