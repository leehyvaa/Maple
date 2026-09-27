"""Mean/rounding/utility contracts, not fabricated real-combat measurements."""
import copy
import unittest

from tools.msw.balance.power_display_calibration import SLOTS, derive_equipment_scores, score_rows


class FixtureModel:
    p = {"reference_stat": 20, "growth_per_level": 1.2}

    def evaluate(self, row):
        combat, utility = row["combat"], row["utility"]
        return {"id": row["templateId"], "slot": row["slot"], "level": int(row["level"]),
                "combat_value": combat, "utility_reserved": utility, "total_value": combat + utility}


def population():
    return [{"templateId": f"{slot}-{level}", "slot": slot, "level": str(level),
             "displayName": f"{slot} {level}", "enabled": "true", "combat": base*1.2**(level-1), "utility": 0}
            for slot, base in zip(SLOTS, (40, 15, 5)) for level in range(1, 11)]


class PublicMeanCalibrationTests(unittest.TestCase):
    def test_arithmetic_mean_includes_utility_before_rounding(self):
        rows = population()
        item = next(r for r in rows if r["templateId"] == "ACCESSORY-1")
        item.update(combat=0, utility=5)
        other = {**item, "templateId": "utility-peer", "combat": 4, "utility": .4}
        rows.append(other)
        derived = derive_equipment_scores(FixtureModel(), rows)
        mean = next(r for r in derived["levels"] if r["slot"] == "ACCESSORY" and r["level"] == 1)
        self.assertAlmostEqual(mean["mean_total_points"], 9.4)
        self.assertEqual(mean["public_points"], 9)
        self.assertEqual(derived["outliers"], [])

    def test_common_scale_does_not_erase_slot_budget_differences(self):
        result = derive_equipment_scores(FixtureModel(), population())
        self.assertEqual(result["scale"], 2)
        self.assertEqual([result["scores"][s][1] for s in SLOTS], [80, 30, 10])
        for row in result["levels"]:
            if row["level"] > 1:
                self.assertAlmostEqual(row["mean_growth"], 1.2)
            self.assertLessEqual(abs(row["rounding_error"]), .5)

    def test_outliers_are_listed_not_clamped_or_removed_from_mean(self):
        rows = population()
        source = next(r for r in rows if r["templateId"] == "WEAPON-1")
        rows.append({**source, "templateId": "overpowered", "combat": 120})
        result = derive_equipment_scores(FixtureModel(), rows)
        self.assertEqual(result["scores"]["WEAPON"][1], 160)
        self.assertEqual(set(result["outliers"]), {"WEAPON-1", "overpowered"})
        strong = next(r for r in result["items"] if r["id"] == "overpowered")
        self.assertEqual(strong["internal_total_points"], 240)

    def test_duplicate_missing_group_or_nonpositive_value_rejected(self):
        rows = population()
        for candidate in (rows + [rows[0]], rows[1:], [{**rows[0], "combat": 0}, *rows[1:]]):
            with self.assertRaises(ValueError):
                derive_equipment_scores(FixtureModel(), candidate)

    def test_publication_preserves_unrelated_skill_rows_and_source_input(self):
        rows = population(); original = copy.deepcopy(rows)
        derived = derive_equipment_scores(FixtureModel(), rows)
        headers = ["sourceKind", "sourceKey", "powerScore", "enabled", "maintainerNote"]
        skill = dict(zip(headers, ["SLOT_GRADE", "COMMON", "20", "true", "keep"]))
        old = dict(zip(headers, ["EQUIPMENT_LEVEL", "1", "25", "true", "old"]))
        result = score_rows(headers, [skill, old], derived)
        self.assertEqual(len(result), 31)
        self.assertEqual(result[0], skill)
        self.assertFalse(any(r["sourceKind"] == "EQUIPMENT_LEVEL" for r in result))
        self.assertEqual(rows, original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
