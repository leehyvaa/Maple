"""Starter characters wear the fixed loading-art look from StarterAppearanceData (2026-10-16).

Every account gets the same three looks regardless of its seed; each saved index points at the pool entry of
the authored RUID so the appearance editor starts from it; a missing row keeps the random generator.
Installed host Lua through PowerHost; no Maker, accounts or storage.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost

FIELDS = {"body": "bodyRuid", "hair": "hairRuid", "face": "faceRuid", "cap": "capRuid", "cape": "capeRuid",
          "coat": "coatRuid", "pants": "pantsRuid", "longcoat": "longcoatRuid", "glove": "gloveRuid",
          "shoes": "shoesRuid"}


class StarterFixedAppearanceRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.host = PowerHost(ROOT, verify_each_snapshot=False, gates={})
        cls.generation = cls.host.load("CharacterGenerationCatalogLogic")
        assert cls.generation["EnsureLoaded"](cls.generation)
        cls.host.load("CharacterAppearanceGenerationSupportLogic")
        cls.starters = cls.host.load("StarterAppearanceCatalogLogic")
        assert cls.starters["EnsureLoaded"](cls.starters)

    def build(self, character_id, seed):
        row = self.starters["Get"](self.starters, character_id)
        self.assertIsNotNone(row, character_id)
        return row, self.generation["BuildFixedAppearance"](self.generation, seed, row)

    def test_three_starters_are_identical_for_every_account_seed(self):
        # Showcase-only preview-* candidates share the table; starters read only the char-* rows.
        order = [i for i in self.starters["GetOrder"](self.starters).values() if i.startswith("char-")]
        self.assertEqual(order, ["char-guardian", "char-scout", "char-mage"])
        for character_id in order:
            row, first = self.build(character_id, 1234567)
            _, second = self.build(character_id, 98765)
            self.assertIsNotNone(first, character_id)
            for category, field in FIELDS.items():
                self.assertEqual(first[field], row[field], f"{character_id} {field}")
                self.assertEqual(second[field], first[field], f"{character_id} {field} differs between accounts")
            self.assertEqual(first["appearanceStyle"], row["appearanceStyle"])
            self.assertEqual(first["outfitMode"], "LONGCOAT" if row["longcoatRuid"] else "COAT_PANTS")
            for field in ("eyeAccessoryRuid", "faceAccessoryRuid", "earAccessoryRuid", "earRuid"):
                self.assertEqual(first[field], "", f"{character_id} wears no {field}")

    def test_saved_indices_point_at_the_authored_pool_entries(self):
        for character_id in ("char-guardian", "char-scout", "char-mage"):
            row, appearance = self.build(character_id, 42)
            for category, field in FIELDS.items():
                index = appearance[category + "Index"]
                if row[field] == "":
                    self.assertEqual(index, 0, f"{character_id} {category} unequipped")
                    continue
                entry = self.generation["GetPartEntry"](self.generation, category, index)
                self.assertIsNotNone(entry, f"{character_id} {category}")
                self.assertEqual(entry["ruid"], row[field], f"{character_id} {category} index")

    def test_every_showcase_candidate_is_adoptable(self):
        # Any preview-* look can replace a char-* row as-is: all of its parts resolve in the avatar pool.
        for character_id in self.starters["GetOrder"](self.starters).values():
            _, appearance = self.build(character_id, 5)
            self.assertIsNotNone(appearance, character_id)

    def test_missing_row_or_unknown_part_falls_back_to_random(self):
        self.assertIsNone(self.starters["Get"](self.starters, "char-unknown"))
        self.assertIsNone(self.generation["BuildFixedAppearance"](self.generation, 7, None))
        row = self.starters["Get"](self.starters, "char-guardian")
        broken = self.host.lua.table_from({k: v for k, v in row.items()})
        broken["hairRuid"] = "0" * 32
        self.assertIsNone(self.generation["BuildFixedAppearance"](self.generation, 7, broken))


if __name__ == "__main__":
    unittest.main()
