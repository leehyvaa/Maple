"""Reporting-only fixtures; none of these numbers are simulation evidence."""
import copy
import unittest

from tools.msw.balance.power_balance_panel_report import check_compatible, resolve_live, verify_blocks


class PanelReportTests(unittest.TestCase):
    def test_mixed_source_policy_or_seed_panels_are_rejected(self):
        m = {"seeds": {"development": [1], "validation": [2], "auxiliary": [3]}, "policies": {"x": "hash"}}
        files = {"catalog": "frozen"}
        self.assertEqual(check_compatible([m, m], [files, files]), [2])
        for changed in ({**m, "seeds": {"validation": [4]}}, {**m, "policies": {"x": "changed"}}):
            with self.assertRaises(ValueError):
                check_compatible([m, changed], [files, files])
        with self.assertRaises(ValueError):
            check_compatible([m, m], [files, {"catalog": "new"}])

    def test_holdout_context_and_seed_checks_are_not_just_equal_counts(self):
        seeds = [11, 12]
        pairs = [{"context": f"{style}-{n}", "treatment": {"seeds": seeds}, "control": {"seeds": seeds}}
                 for style in ("physical", "magic") for n in (10, 20, 30)]
        data = {"selected": "solo", "packages": {"solo": {"pairs": pairs}}, "score_seed_blocks": [1, 1]}
        verify_blocks(data, seeds)
        changed = copy.deepcopy(data)
        changed["packages"]["solo"]["pairs"][0]["control"]["seeds"] = [12, 11]
        with self.assertRaises(ValueError):
            verify_blocks(changed, seeds)
        changed = copy.deepcopy(data)
        changed["packages"]["solo"]["pairs"].pop()
        with self.assertRaises(ValueError):
            verify_blocks(changed, seeds)

    def test_unpublished_candidate_never_replaces_live_baseline_in_report(self):
        old = {"attack": "", "rangeBonusCells": "", "physicalReduction": ".1",
               "magicReduction": ".05", "elementResistJson": "{}", "optionsJson": "[]"}
        new = {**old, "physicalReduction": ".2"}
        measure = {"score": 2, "standalone": 2, "high": 2, "selected": "solo", "packages": {},
                   "score_seed_blocks": [2]*24, "score_ci95": [1, 3], "provisional": False,
                   "synergy_reproduced_conservative": True}
        final = {**measure, "target": {"kind": "equipment", "row": old}, "row": new,
                 "combat_target": 3, "total_value_target": 3, "utility": None, "seed_blocks": 24,
                 "baseline_independent": {**measure, "score": 1}}
        self.assertEqual(resolve_live(final, old)["score"], 1)
        self.assertEqual(resolve_live(final, new)["score"], 2)
        self.assertIsNone(resolve_live(final, {**old, "physicalReduction": ".3"}))


if __name__ == "__main__":
    unittest.main()
