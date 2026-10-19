"""Starter trio cosmetics and one-time existing-account revision (2026-10-19).

Every account gets the same three looks regardless of its seed; each saved index points at the pool entry of
the authored RUID so the appearance editor starts from it; a missing row keeps the random generator.
Installed host Lua through PowerHost; no Maker, accounts or storage.
"""
from pathlib import Path
import sys
import copy
import json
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
            self.assertTrue(equipment["ApplyStarterWeapon"](equipment, restored))
            self.assertEqual(restored["oneHandRuid"], row["oneHandRuid"])
            self.assertEqual(restored["twoHandRuid"], "")
            self.assertEqual(restored["subWeaponRuid"], "")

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

    def test_missing_row_or_unknown_part_falls_back_to_random(self):
        self.assertIsNone(self.starters["Get"](self.starters, "char-unknown"))
        self.assertIsNone(self.generation["BuildFixedAppearance"](self.generation, 7, None))
        row = self.starters["Get"](self.starters, "char-guardian")
        broken = self.host.lua.table_from({k: v for k, v in row.items()})
        broken["hairRuid"] = "0" * 32
        self.assertIsNone(self.generation["BuildFixedAppearance"](self.generation, 7, broken))

    def test_existing_starters_change_only_appearance_and_keep_extra_members(self):
        support = self.host.load("CharacterDataSupportLogic")
        roster = support["BuildStarterRoster"](support, "existing-owner")
        self.assertTrue(roster["ok"])
        records = self.host.plain(roster["characters"])
        for record in records:
            record["displayName"] = "보존할 이름"
            record["level"] = 27
            record["exp"] = 123
            record["equipmentVersion"] = 8
            record["runLockId"] = "active-run"
            record["appearance"] = {"seed": 9, "hairRuid": "old-hair"}
        extra = copy.deepcopy(records[0])
        extra["characterId"] = "recruit-existing"
        records.append(extra)
        before = copy.deepcopy(records)
        data = self.host.table({"schemaVersion": 2, "dataVersion": 8, "characters": records})
        result = support["ApplyStarterRosterRevision"](support, data, "existing-owner")
        self.assertTrue(result["ok"])
        self.assertEqual(result["updated"], 3)
        self.assertEqual(result["added"], 0)
        after = self.host.plain(data["characters"])
        self.assertEqual(after[3], before[3])
        for old, new in zip(before[:3], after[:3]):
            self.assertEqual({k: v for k, v in old.items() if k != "appearance"},
                             {k: v for k, v in new.items() if k != "appearance"})
            self.assertIn("starterCostumeId", new["appearance"])

    def test_missing_starters_are_added_once_and_later_edits_remain_intact(self):
        support = self.host.load("CharacterDataSupportLogic")
        data = self.host.table({"schemaVersion": 2, "dataVersion": 1, "characters": []})
        result = support["ApplyStarterRosterRevision"](support, data, "missing-owner")
        self.assertTrue(result["ok"])
        self.assertEqual(result["added"], 3)
        self.assertEqual({v["characterId"] for v in data["characters"].values()},
                         {"char-guardian", "char-scout", "char-mage"})
        component = self.host.load("CharacterDataComponent")
        for character in data["characters"].values():
            self.assertTrue(component["ValidateCharacter"](component, character))
        data["characters"][1]["appearance"] = self.host.table({"hairRuid": "later-custom"})
        before = self.host.plain(data)
        again = support["ApplyStarterRosterRevision"](support, data, "missing-owner")
        self.assertTrue(again["ok"])
        self.assertFalse(again["changed"])
        self.assertEqual(self.host.plain(data), before)
        # Explicit later removal is not an unlimited grant loop.
        data["characters"][3] = None
        self.assertFalse(support["ApplyStarterRosterRevision"](support, data, "missing-owner")["changed"])
        self.assertEqual(len(data["characters"]), 2)

    def test_invalid_revision_or_missing_costume_never_mutates_the_account(self):
        support = self.host.load("CharacterDataSupportLogic")
        for revision in ("1", -1, 0.5):
            data = self.host.table({"characters": [], "starterRosterRevision": revision})
            before = self.host.plain(data)
            self.assertFalse(support["ApplyStarterRosterRevision"](support, data, "owner")["ok"])
            self.assertEqual(self.host.plain(data), before)
        row = self.starters["Rows"]["char-mage"]
        try:
            self.starters["Rows"]["char-mage"] = None
            data = self.host.table({"characters": []})
            before = self.host.plain(data)
            self.assertFalse(support["ApplyStarterRosterRevision"](support, data, "owner")["ok"])
            self.assertEqual(self.host.plain(data), before)
        finally:
            self.starters["Rows"]["char-mage"] = row

    def test_roster_revision_and_cosmetics_survive_the_real_storage_codec(self):
        from tools.msw.probes.credit_full_flow_probe import CodecMeter
        support = self.host.load("CharacterDataSupportLogic")
        data = self.host.table({"schemaVersion": 2, "dataVersion": 1, "characters": []})
        self.assertTrue(support["ApplyStarterRosterRevision"](support, data, "codec-owner")["ok"])
        meter = CodecMeter()
        logical = self.host.plain(data)
        wire = meter.encode("Characters", json.dumps(logical, ensure_ascii=False))
        restored = json.loads(meter.decode("Characters", wire))
        self.assertEqual(restored, logical)
        self.assertFalse(support["ApplyStarterRosterRevision"](
            support, self.host.table(restored), "codec-owner")["changed"])


if __name__ == "__main__":
    unittest.main()
