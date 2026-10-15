"""Manifest-owned engraving counts and contiguous tier draws, using actual mLua parsers."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class EngravingCatalogCountRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("SkillEconomyCatalogLogic")
        self.h.lua.execute('_ValidationResultLogic = {FailFalse=function() return false end}')

    def table(self, rows):
        return self.h.lua.table_from({
            "GetRowCount": lambda _: len(rows),
            "GetCell": lambda _, index, column: rows[int(index)-1].get(column, ""),
        })

    def rows(self, name):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    def test_grade_validation_reads_the_constant_bound_once(self):
        catalog = self.h.lua.globals()._SkillEconomyCatalogLogic
        self.h.lua.execute('''
            grade_bound_reads=0
            local original=_SkillInheritanceCatalogLogic.GetGradeLevel
            _SkillInheritanceCatalogLogic.GetGradeLevel=function(self, grade)
                grade_bound_reads=grade_bound_reads+1
                return original(self, grade)
            end
        ''')
        self.assertTrue(catalog.EnsureLoaded_ParseGradeEconomy(catalog, self.table(self.rows("SkillGradeEconomyData"))))
        self.assertEqual(self.h.lua.globals().grade_bound_reads,1)

    def test_current_rows_and_manifest_agree(self):
        catalog = self.h.lua.globals()._SkillEconomyCatalogLogic
        manifest = {row["dataSetName"]: row for row in self.rows("DataSetManifestData")}
        tiers = self.rows("EngravingRuleData")
        pool = self.rows("EngravingOptionPoolData")
        for name, rows in (("EngravingRuleData", tiers), ("EngravingOptionPoolData", pool)):
            self.assertEqual(manifest[name]["cardinalityMode"], "EXACT")
            self.assertEqual(int(manifest[name]["minRows"]), len(rows))
        self.assertTrue(catalog.EnsureLoaded_ParseEngravingRules(catalog, self.table(tiers)))
        slots = catalog.EnsureLoaded_ParseOptionPool(catalog, self.table(pool))
        self.assertEqual([len(slots[key]) for key in ("WEAPON", "ARMOR", "ACCESSORY")], [11, 13, 13])

    def test_two_tier_catalog_draws_every_probability_boundary(self):
        rows = self.rows("EngravingRuleData")[:2]
        rows[0]["probabilityBp"], rows[1]["probabilityBp"] = "4000", "6000"
        self.h.lua.globals().tiers = self.table(rows)
        self.h.lua.execute('''
            local c = _SkillEconomyCatalogLogic
            c.EngravingRules = c:EnsureLoaded_ParseEngravingRules(tiers)
            assert(type(c.EngravingRules) == "table")
            c.IsReady = true
            for _, sample in ipairs({{1,"T1"},{4000,"T1"},{4001,"T2"},{10000,"T2"}}) do
                math.random = function() return sample[1] end
                assert(c:RollEngravingTier() == sample[2])
            end
        ''')

    def test_gap_fraction_duplicate_and_inactive_tier_are_rejected(self):
        catalog = self.h.lua.globals()._SkillEconomyCatalogLogic
        for changes in ({"rank": "10", "tier": "T10"}, {"rank": "1.5", "tier": "T1.5"},
                        {"rank": "2", "tier": "T2"}, {"enabled": "false"}):
            rows = self.rows("EngravingRuleData")
            rows[0].update(changes)
            self.assertFalse(catalog.EnsureLoaded_ParseEngravingRules(catalog, self.table(rows)))

    def test_slot_counts_are_derived_but_empty_or_inactive_slots_fail(self):
        catalog = self.h.lua.globals()._SkillEconomyCatalogLogic
        rows = self.rows("EngravingOptionPoolData")
        subset = [next(row for row in rows if row["slot"] == slot) for slot in ("WEAPON", "ARMOR", "ACCESSORY")]
        slots = catalog.EnsureLoaded_ParseOptionPool(catalog, self.table(subset))
        self.assertEqual([len(slots[key]) for key in ("WEAPON", "ARMOR", "ACCESSORY")], [1, 1, 1])
        self.assertFalse(catalog.EnsureLoaded_ParseOptionPool(catalog, self.table(subset[:2])))
        subset[0] = {**subset[0], "enabled": "false"}
        self.assertFalse(catalog.EnsureLoaded_ParseOptionPool(catalog, self.table(subset)))

    def test_duplicate_targeted_scroll_is_rejected_without_publishing_partial_cache(self):
        self.h.load_class("SkillCatalogCodecLogic")
        catalog = self.h.lua.globals()._SkillEconomyCatalogLogic
        rows = self.rows("EngravingOptionPoolData")
        rows[1]["targetedScrollItemId"] = rows[0]["targetedScrollItemId"]
        self.assertFalse(catalog.EnsureLoaded_ParseOptionPool(catalog, self.table(rows)))
        datasets = {name: self.table(self.rows(name)) for name in (
            "SkillGradeEconomyData", "EngravingRuleData", "RoleStarterEquipmentData")}
        datasets["EngravingOptionPoolData"] = self.table(rows)
        self.h.lua.globals()._DataService = self.h.lua.table_from({
            "GetTable": lambda _, name: datasets.get(name)})
        self.assertFalse(catalog.EnsureLoaded(catalog))
        self.assertFalse(catalog.IsReady)
        self.assertIsNone(catalog.OptionPoolBySlot)
        self.assertIsNone(catalog.GradeEconomy)
        datasets["EngravingOptionPoolData"] = self.table(self.rows("EngravingOptionPoolData"))
        self.assertTrue(catalog.EnsureLoaded(catalog))
        self.assertTrue(catalog.IsReady)
        self.assertEqual(len(catalog.GetOptionPool(catalog, "WEAPON")), 11)


if __name__ == "__main__":
    unittest.main()
