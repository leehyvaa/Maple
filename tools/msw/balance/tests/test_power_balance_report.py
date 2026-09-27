import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.power_balance_report import group_averages, publication_history, refinement_delta, current_equipment_records
from tools.msw.balance.power_balance_measure import PROTOCOL


class BalanceReportArithmeticTests(unittest.TestCase):
    def test_current_effect_report_never_labels_unpublished_candidate_as_live(self):
        old = {"templateId": "fixture", "attack": "10", "rangeBonusCells": "", "physicalReduction": "",
               "magicReduction": "", "elementResistJson": "{}", "optionsJson": "[]"}
        new = {**old, "attack": "20"}
        final = {"target": {"id": "fixture", "kind": "equipment", "row": old}, "row": new,
                 "selected": "solo", "score": 2., "standalone": 2., "high": 2., "seed_blocks": 24,
                 "score_seed_blocks": [2.] * 24, "combat_target": 2.,
                 "baseline_same_package": {"score": 1., "standalone": 1., "high": 1., "selected": "solo"},
                 "baseline_same_package_records": {"solo": {"seed_contributions": [1.] * 24}}}
        result = current_equipment_records({"fixture": final}, [old])
        self.assertEqual(result["fixture"]["score"], 1.)
        self.assertEqual(result["fixture"]["measured_effect_version"], "ORIGINAL_SAME_HOLDOUT")
        self.assertEqual(current_equipment_records({"fixture": final}, [new])["fixture"]["score"], 2.)
        self.assertEqual(current_equipment_records({"fixture": final}, [{**old, "attack": "15"}]), {})
        delta = refinement_delta(final)
        self.assertEqual(delta["change_same_holdout_pp"], 1.)
        self.assertEqual(delta["change_ci95_low"], 1.)
        self.assertEqual(delta["change_ci95_high"], 1.)

    def test_actual_growth_and_estimated_utility_are_kept_separate(self):
        records = {}
        for level, score, utility in ((1, 1., 2.), (2, 1.2, 2.4)):
            records[str(level)] = {"target": {"slot": "ACCESSORY", "tier": level},
                "standalone": score, "high": score, "score": score,
                "score_seed_blocks": [score] * 24, "combat_target": score,
                "total_value_target": score + utility, "provisional": False}
        rows = group_averages(records, "validation")
        self.assertIsNone(rows[0]["previous_tier_ratio"])
        self.assertAlmostEqual(rows[1]["increase_percent"], 20.)
        self.assertAlmostEqual(rows[1]["combat_plus_estimated_utility"], 3.6)
        self.assertEqual(rows[1]["score_pp"], 1.2)
        self.assertAlmostEqual(rows[1]["score_ci95_low"], 1.2)

    def test_missing_tier_or_nonpositive_previous_score_has_no_fabricated_ratio(self):
        records = {"a": {"target": {"slot": "WEAPON", "tier": 1}, "standalone": 0,
                         "high": 0, "score": 0},
                   "b": {"target": {"slot": "WEAPON", "tier": 3}, "standalone": 2,
                         "high": 2, "score": 2}}
        rows = group_averages(records, "fit_training")
        self.assertTrue(all(row["previous_tier_ratio"] is None for row in rows))

    def test_near_zero_positive_baseline_keeps_the_point_ratio_but_flags_uncertainty(self):
        records = {str(tier): {"target": {"slot": "ACCESSORY", "tier": tier},
            "standalone": score, "high": score, "score": score, "score_seed_blocks": blocks}
            for tier, score, blocks in ((1, .01, [-.99, 1.01] * 12), (2, 1., [1.] * 24))}
        rows = group_averages(records, "validation")
        self.assertEqual(rows[1]["previous_tier_ratio"], 100.)
        self.assertEqual(rows[1]["growth_ratio_status"], "UNSTABLE_DENOMINATOR_CI_INCLUDES_ZERO")

    def test_partial_tier_is_not_reported_as_complete_growth(self):
        population = {key: {"target": {"slot": "WEAPON", "tier": tier},
                      "standalone": score, "high": score, "score": score}
                      for key, tier, score in (("a", 1, 1.), ("b", 1, 2.), ("c", 2, 1.8))}
        partial = {key: population[key] for key in ("a", "c")}
        rows = group_averages(partial, "validation", population)
        self.assertEqual(rows[0]["count"], 1)
        self.assertEqual(rows[0]["expected_count"], 2)
        self.assertFalse(rows[0]["complete_tier"])
        self.assertIsNone(rows[0]["score_pp"])
        self.assertEqual(rows[0]["partial_observed_mean_pp"], 1.)
        self.assertIsNone(rows[1]["previous_tier_ratio"])
        empty = group_averages({}, "validation", population)
        self.assertTrue(all(row["score_pp"] is None for row in empty))

    def test_partial_publication_is_retained_without_counting_preview(self):
        with tempfile.TemporaryDirectory(prefix="de-report-receipt-test-") as folder:
            root = Path(folder)
            for name, applied in (("publication-partial-example", True), ("publication-preview-partial-example", False)):
                path = root / name / "receipt.json"
                path.parent.mkdir()
                path.write_text(json.dumps({"applied": applied, "protocol": PROTOCOL,
                    "measurement_identity": "test-only", "scope": "EXPLICIT_PARTIAL_TARGETS",
                    "target_ids": ["fixture-item"], "growth_goal_verified": False}), encoding="utf-8")
            history = publication_history(root, "test-only")
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0][1]["scope"], "EXPLICIT_PARTIAL_TARGETS")
            self.assertFalse(history[0][1]["growth_goal_verified"])
            with self.assertRaisesRegex(ValueError, "different experiment"):
                publication_history(root, "different-source")


if __name__ == "__main__":
    unittest.main()
