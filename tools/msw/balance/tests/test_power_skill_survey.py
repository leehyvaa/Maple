"""Population accounting must not disguise incomplete or negative skill results."""
import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.power_skill_survey import summarize


class SkillSurveyAccountingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="de-skill-survey-test-")
        self.addCleanup(self.temporary.cleanup)
        self.work = Path(self.temporary.name)
        (self.work / "results").mkdir()

    def add(self, identifier, tier, score, reproduced=True, identity="fixture"):
        target = {"id": identifier, "kind": "unique", "tier": tier}
        record = {"identity": identity, "target": target, "summary": {
            "id": identifier, "kind": "unique", "tier": tier, "score": score,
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
