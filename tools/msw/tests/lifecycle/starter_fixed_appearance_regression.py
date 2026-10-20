"""New-account starter cosmetics; existing accounts are preserved (2026-10-19).

Every account gets the same three looks regardless of its seed; each saved index points at the pool entry of
the authored RUID so the appearance editor starts from it; invalid starter data blocks new creation.
Installed host Lua through PowerHost; no Maker, accounts or storage.
"""
from pathlib import Path
import sys
import json
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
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

    def test_new_starter_costumes_and_transparent_gloves_survive_save_reload(self):
        codec = self.host.load("AppearanceCodeLogic")
        equipment = self.host.load("AvatarEquipmentAppearanceLogic")
        expected = {"char-guardian": "starter-paladin-202610",
                    "char-scout": "starter-bowmaster-202610",
                    "char-mage": "starter-ice-lightning-202610"}
        for character_id, costume_id in expected.items():
            row, appearance = self.build(character_id, 17)
            self.assertEqual(appearance["starterCostumeId"], costume_id)
            code = codec["Encode"](codec, appearance)
            self.assertEqual(code["gloveIndex"], 0)
            self.assertNotIn("oneHandRuid", dict(code.items()))
            restored = codec["Decode"](codec, codec["Encode"](codec, code))
            self.assertEqual(restored["starterCostumeId"], costume_id)
            self.assertEqual(restored["gloveRuid"], "")
            self.assertTrue(codec["IsSelectionValid"](codec, restored))
            # The saved marker is kept, but the avatar shows the equipped weapon (none here), not the costume one.
            rendered = equipment["ResolveAppearance"](equipment, self.host.table({"appearance": restored}))
            self.assertEqual(rendered["oneHandRuid"], "")
            self.assertEqual(rendered["twoHandRuid"], "")
            self.assertEqual(rendered["subWeaponRuid"], "")

    def test_existing_unmarked_appearance_is_not_upgraded_by_character_id(self):
        codec = self.host.load("AppearanceCodeLogic")
        equipment = self.host.load("AvatarEquipmentAppearanceLogic")
        _, old = self.build("preview-guardian-a", 29)
        restored = codec["Decode"](codec, codec["Encode"](codec, old))
        self.assertIsNone(restored["starterCostumeId"])
        for field in FIELDS.values():
            self.assertEqual(restored[field], old[field])
        snapshot = self.host.table({"characterId": "char-guardian", "appearance": restored})
        rendered = equipment["ResolveAppearance"](equipment, snapshot)
        self.assertEqual(rendered["oneHandRuid"], "")
        self.assertEqual(rendered["hairRuid"], old["hairRuid"])

    def test_appearance_editor_does_not_grant_or_keep_starter_weapon_marker(self):
        _, starter = self.build("char-scout", 31)
        edited = self.generation["BuildAppearanceFromSelection"](
            self.generation, 31, starter, starter["appearanceStyle"])
        self.assertIsNone(edited["starterCostumeId"])
        self.assertEqual(edited["gloveRuid"], "")

    def test_missing_row_or_unknown_part_rejects_fixed_creation(self):
        self.assertIsNone(self.starters["Get"](self.starters, "char-unknown"))
        self.assertIsNone(self.generation["BuildFixedAppearance"](self.generation, 7, None))
        row = self.starters["Get"](self.starters, "char-guardian")
        broken = self.host.lua.table_from({k: v for k, v in row.items()})
        broken["hairRuid"] = "0" * 32
        self.assertIsNone(self.generation["BuildFixedAppearance"](self.generation, 7, broken))

    def test_missing_starter_catalog_blocks_new_account_without_partial_roster(self):
        support = self.host.load("CharacterDataSupportLogic")
        row = self.starters["Rows"]["char-mage"]
        try:
            self.starters["Rows"]["char-mage"] = None
            self.assertFalse(support["BuildStarterRoster"](support, "new-owner")["ok"])
        finally:
            self.starters["Rows"]["char-mage"] = row

    def test_new_starter_cosmetics_survive_the_real_storage_codec(self):
        from tools.msw.probes.credit_full_flow_probe import CodecMeter
        support = self.host.load("CharacterDataSupportLogic")
        roster = support["BuildStarterRoster"](support, "codec-owner")
        self.assertTrue(roster["ok"])
        logical = {"schemaVersion": 2, "dataVersion": 1,
                   "characters": self.host.plain(roster["characters"])}
        meter = CodecMeter()
        wire = meter.encode("Characters", json.dumps(logical, ensure_ascii=False))
        self.assertEqual(json.loads(meter.decode("Characters", wire)), logical)


if __name__ == "__main__":
    unittest.main()
