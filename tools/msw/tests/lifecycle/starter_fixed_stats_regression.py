"""New accounts keep the released 42-point presets; scouting retains random allocation."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost

KEYS = ("str", "agi", "int", "vit", "sense", "luck")
EXPECTED = {"char-guardian": (10, 5, 4, 10, 7, 6),
            "char-scout": (5, 10, 4, 6, 11, 6), "char-mage": (4, 5, 11, 6, 9, 7)}


class StarterFixedStatsRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host = PowerHost(ROOT, verify_each_snapshot=False, gates={})
        cls.support = cls.host.load("CharacterDataSupportLogic")

    def test_new_accounts_keep_the_released_42_point_presets(self):
        for profile in ("owner-a", "owner-b", "owner-c"):
            result = self.support["BuildStarterRoster"](self.support, profile)
            self.assertTrue(result["ok"])
            for row in self.host.plain(result["characters"]):
                self.assertEqual(row["stats"], dict(zip(KEYS, EXPECTED[row["characterId"]])))
                self.assertEqual(row["ability"], 42)
                self.assertEqual(sum(row["stats"].values()), 42)

    def test_scout_allocation_stays_seeded_random_with_its_original_cap(self):
        policy = {"primary": ["str", "vit"], "secondary": ["agi", "sense"]}
        results = []
        for seed in range(1, 21):
            stats = self.host.plain(self.host.call("FacilityScoutPolicyLogic",
                "BuildScoutCharacter_AllocateStats", policy, 42, seed))
            self.assertEqual(sum(stats.values()), 42)
            self.assertTrue(all(1 <= v <= 13 for v in stats.values()))
            results.append(tuple(stats[k] for k in KEYS))
        self.assertGreater(len(set(results)), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
