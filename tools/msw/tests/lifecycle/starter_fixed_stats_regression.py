"""Fixed starter bases, earned-stat preservation and repeat-safe login migration."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from tools.msw.balance.power_host import PowerHost

KEYS = ("str", "agi", "int", "vit", "sense", "luck")
OLD = {"char-guardian": (10, 5, 4, 10, 7, 6),
       "char-scout": (5, 10, 4, 6, 11, 6), "char-mage": (4, 5, 11, 6, 9, 7)}
NEW = {"char-guardian": (8, 4, 4, 8, 4, 4),
       "char-scout": (4, 8, 4, 4, 8, 4), "char-mage": (4, 4, 8, 4, 4, 8)}


class StarterFixedStatsRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host = PowerHost(ROOT, verify_each_snapshot=False, gates={})
        cls.support = cls.host.load("CharacterDataSupportLogic")

    def roster(self, profile="stats-owner"):
        result = self.support["BuildStarterRoster"](self.support, profile)
        self.assertTrue(result["ok"])
        return self.host.plain(result["characters"])

    def migrate(self, data):
        table = self.host.table(data)
        result = self.support["ApplyStarterStatsRevision"](self.support, table)
        return self.host.plain(result), self.host.plain(table)

    def legacy(self):
        records = self.roster()
        for row in records:
            row.pop("starterStatsRevision")
            row["stats"] = dict(zip(KEYS, OLD[row["characterId"]]))
            row["ability"] = 42
        return {"characters": records}

    def test_new_accounts_have_exact_32_points_for_every_seed(self):
        for profile in ("owner-a", "owner-b", "owner-c"):
            for row in self.roster(profile):
                self.assertEqual(row["stats"], dict(zip(KEYS, NEW[row["characterId"]])))
                self.assertEqual(row["ability"], 32)
                self.assertEqual(row["starterStatsRevision"], 1)

    def test_each_earned_stat_and_every_other_field_survive_rebase(self):
        data = self.legacy()
        gains = dict(zip(KEYS, (3, 2, 5, 1, 4, 6)))
        for row in data["characters"]:
            row.update(level=27, promotion=2, exp=123, potential=90,
                       runLockId="ongoing", equipmentVersion=8, displayName="보존할 이름")
            row["stats"] = {k: v + gains[k] for k, v in row["stats"].items()}
            row["ability"] = sum(row["stats"].values())
        recruit = copy.deepcopy(data["characters"][0])
        recruit["characterId"] = "recruit-123"
        data["characters"].append(recruit)
        result, actual = self.migrate(data)
        self.assertTrue(result["ok"])
        self.assertEqual(result["preservedGrowth"], sum(gains.values()) * 3)
        self.assertEqual(actual["characters"][3], recruit)
        for before, after in zip(data["characters"][:3], actual["characters"][:3]):
            self.assertEqual(after["stats"], {k: base + gains[k]
                             for k, base in zip(KEYS, NEW[after["characterId"]])})
            self.assertEqual(after["ability"], 32 + sum(gains.values()))
            omit = {"stats", "ability", "starterStatsRevision"}
            self.assertEqual({k: v for k, v in before.items() if k not in omit},
                             {k: v for k, v in after.items() if k not in omit})
        again, repeated = self.migrate(actual)
        self.assertFalse(again["changed"])
        self.assertEqual(repeated, actual)

    def test_mage_luck_cap_does_not_destroy_earned_points(self):
        data = self.legacy()
        mage = next(c for c in data["characters"] if c["characterId"] == "char-mage")
        mage["stats"]["luck"] = 25
        mage["ability"] = 60
        _, actual = self.migrate(data)
        migrated = next(c for c in actual["characters"] if c["characterId"] == "char-mage")
        self.assertEqual(migrated["stats"]["luck"], 26)
        self.assertEqual(migrated["ability"], 50)
        normalized = self.host.call("CharacterDomainLogic", "NormalizeCharacter", migrated)
        self.assertEqual(normalized["stats"]["luck"], 26)
        self.assertTrue(self.host.call("CharacterDataComponent", "ValidateCharacter", normalized))

    def test_newly_added_starters_and_removed_starters_are_not_rebased_or_regranted(self):
        records = self.roster()
        result, actual = self.migrate({"characters": records})
        self.assertEqual(result["updated"], 0)
        self.assertEqual(actual["characters"], records)
        actual["characters"].pop()
        _, repeated = self.migrate(actual)
        self.assertEqual(repeated, actual)
        # Per-character marker also prevents double rebase if only the aggregate marker is absent.
        actual.pop("starterStatsRevision")
        result, repeated = self.migrate(actual)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(repeated["characters"], actual["characters"])

    def test_invalid_last_character_cannot_partially_migrate_prior_characters(self):
        for value in ("bad", -1, 0.5):
            data = self.legacy()
            data["characters"][-1]["stats"]["luck"] = value
            result, actual = self.migrate(data)
            self.assertFalse(result["ok"])
            self.assertEqual(actual, data)
        for value in ("1", -1, 0.5):
            data = self.legacy()
            data["starterStatsRevision"] = value
            result, actual = self.migrate(data)
            self.assertFalse(result["ok"])
            self.assertEqual(actual, data)

    def test_codec_retains_both_revision_markers_and_rebased_growth(self):
        from tools.msw.probes.credit_full_flow_probe import CodecMeter
        _, migrated = self.migrate(self.legacy())
        migrated.update(schemaVersion=2, dataVersion=9)
        meter = CodecMeter()
        restored = json.loads(meter.decode("Characters", meter.encode("Characters", json.dumps(migrated))))
        self.assertEqual(restored, migrated)
        result, again = self.migrate(restored)
        self.assertFalse(result["changed"])
        self.assertEqual(again, restored)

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
