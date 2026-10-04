"""Population accounting must not disguise incomplete or negative skill results."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.power_skill_survey import summarize, combine_modes, publish_progress


class SkillSurveyAccountingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="de-skill-survey-test-")
        self.addCleanup(self.temporary.cleanup)
        self.work = Path(self.temporary.name)
        (self.work / "results").mkdir()

    def add(self, identifier, tier, score, reproduced=True, identity="fixture"):
        target = {"id": identifier, "kind": "unique", "tier": tier}
        record = {"identity": identity, "target": target, "summary": {
            "id": identifier, "kind": "unique", "tier": tier, "score": score, "standalone": score,
            "high_reproduced": reproduced, "new_battles": 7}}
        (self.work / "results" / (identifier + ".json")).write_text(json.dumps(record), encoding="utf-8")
        return target

    def test_negative_and_unreproduced_skills_remain_in_grade_mean(self):
        targets = [self.add("positive", 1, 3), self.add("negative", 1, -1, False)]
        levels = summarize(self.work, "fixture", targets)
        self.assertEqual(len(levels), 1)
        self.assertEqual(levels[0]["mean_pp"], 1)
        self.assertEqual(levels[0]["nonpositive"], 1)
        self.assertEqual(levels[0]["unreproduced_highs"], 1)
        verification = json.loads((self.work / "verification.json").read_text(encoding="utf-8"))
        self.assertTrue(verification["all_complete"])
        self.assertFalse(verification["growth_verified"])
        self.assertEqual(verification["new_skill_battles"], 14)

    def test_partial_grade_cannot_be_used_as_previous_complete_mean(self):
        targets = [self.add("first", 1, 2), {"id": "missing", "kind": "unique", "tier": 1},
                   self.add("second", 2, 3)]
        levels = summarize(self.work, "fixture", targets)
        self.assertFalse(levels[0]["complete_population"])
        self.assertTrue(levels[1]["complete_population"])
        self.assertIsNone(levels[1]["growth"])
        verification = json.loads((self.work / "verification.json").read_text(encoding="utf-8"))
        self.assertFalse(verification["all_complete"])

    def test_nonpositive_previous_mean_has_no_growth_ratio(self):
        targets = [self.add("first", 1, -2), self.add("second", 2, 3)]
        levels = summarize(self.work, "fixture", targets)
        self.assertIsNone(levels[1]["growth"])

    def test_mixed_experiment_identity_is_rejected(self):
        target = self.add("foreign", 1, 1, identity="different")
        with self.assertRaises(ValueError):
            summarize(self.work, "fixture", [target])

    def test_modes_have_equal_weight_and_unreproduced_high_is_retained_raw_only(self):
        modes = {"1": {"standalone": 10, "high": 20, "score": 13, "selected": "tempo",
                       "score_seed_blocks": [13, 13], "reproducible_score_seed_blocks": [10, 10]},
                 "3": {"standalone": 30, "high": 40, "score": 33, "selected": "spell",
                       "score_seed_blocks": [33, 33], "reproducible_score_seed_blocks": [33, 33]}}
        score, raw, accepted = combine_modes(modes)
        self.assertEqual(score["score"], 23)
        self.assertEqual(raw, [23, 23])
        self.assertEqual(accepted, [21.5, 21.5])
        modes["3"]["score_seed_blocks"].pop()
        with self.assertRaises(ValueError):
            combine_modes(modes)

    def test_running_report_does_not_certify_partial_population(self):
        target = self.add("one", 1, 2)
        path = self.work / "results/one.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        record["summary"].update(name="one", reproducible_score=2)
        path.write_text(json.dumps(record), encoding="utf-8")
        (self.work / "survey-manifest.json").write_text(json.dumps({"identity": "fixture"}), encoding="utf-8")
        targets = [target, {"id": "pending", "kind": "unique", "tier": 1}]
        out = self.work / "published"
        report = publish_progress(out, self.work, "fixture", targets)
        self.assertEqual(report["status"], "RUNNING")
        self.assertEqual(report["completed"], 1)
        self.assertIsNone(report["items"][0]["grade_mean_deviation_percent"])
        self.assertIsNone(report["items"][0]["growth_target_deviation_percent"])
        self.assertFalse(report["grade_means"][0]["complete_population"])
        self.assertTrue((out / "index.html").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
