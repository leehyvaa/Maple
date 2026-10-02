"""Arithmetic/partition checks for paired combat contributions, without mocks of combat."""
import json
import unittest

from tools.msw.balance.power_balance_measure import bootstrap_ci, summarize_pairs, effective_parameters, has_status
from tools.msw.balance.power_balance import scoring, TRAIN_SEEDS, VALIDATION_SEEDS, AUXILIARY_SEEDS


class PairedScoreTests(unittest.TestCase):
    def test_v2_metadata_overrides_stale_legacy_fields(self):
        row = {"parametersJson": json.dumps({"coefficientBp": 0, "passive": "V2", "v2": {
            "coefficientBp": 9000, "passive": "CHASE", "ops": [{"op": "PULSE", "actions": [
                {"op": "CONTROL", "kind": "STUN"}]}]}})}
        parameters = effective_parameters(row)
        self.assertEqual(parameters["coefficientBp"], 9000)
        self.assertEqual(parameters["passive"], "CHASE")
        self.assertTrue(has_status(parameters, "STUN"))
        self.assertFalse(has_status(parameters, "SLOW"))

    def test_v2_movement_debuff_and_legacy_status_are_detected(self):
        self.assertTrue(has_status({"ops": [{"op": "STAT", "field": "moveSpeed", "bp": -2000}]}, "SLOW"))
        self.assertFalse(has_status({"ops": [{"op": "STAT", "field": "moveSpeed", "bp": 2000}]}, "SLOW"))
        self.assertTrue(has_status({"status": "MANA_SEAL"}, "MANA_SEAL"))

    def test_identical_nonmonotone_profiles_have_zero_contribution(self):
        values = [25, 50, 0, 100] * 6
        curve = {"win_score_pp": sum(values) / len(values), "seed_scores_pp": values,
                 "seeds": list(range(24)), "saturated_win_curve": False}
        measured = summarize_pairs([{"treatment": curve, "control": curve}], bootstrap=200)
        self.assertEqual(measured["contribution"], 0)
        self.assertEqual(measured["ci95"], [0, 0])

    def test_pairing_and_exact_weights(self):
        self.assertEqual(scoring({"solo": {"contribution": 10}, "high": {"contribution": 20}})["score"], 13)
        self.assertEqual(scoring({"solo": {"contribution": 10}, "high": {"contribution": 5}}, "high")["score"], 8.5)
        self.assertIsNone(bootstrap_ci([1, 2, 3]))
        self.assertFalse(set(TRAIN_SEEDS) & set(VALIDATION_SEEDS))
        self.assertFalse(set(TRAIN_SEEDS) & set(AUXILIARY_SEEDS))
        self.assertFalse(set(VALIDATION_SEEDS) & set(AUXILIARY_SEEDS))


if __name__ == "__main__":
    unittest.main()
