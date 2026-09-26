"""Regression tests for MutationCatalogLogic and mutation data boundaries (Plan M1~M3)."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class MutationCatalogBoundaryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        # Exercise the authored dataset path, not a production fallback created for tests.
        tables = {}
        for name in ("MutationDungeonData", "MutationRotationData", "MutationEncounterPoolData",
                     "MutationDifficultyOptionData", "MutationRuleData"):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            tables[name] = self.h.lua.table_from({
                "GetRowCount": lambda _, records=rows: len(records),
                "GetCell": lambda _, index, column, records=rows: records[int(index) - 1][column],
            })
        self.h.lua.globals()._GameDataRepositoryLogic = self.h.lua.table_from({
            "GetTable": lambda _, name: tables.get(name),
        })
        self.h.load_class("MutationCatalogLogic", only={
            "EnsureLoaded", "CopyValue", "ResolveEncounterPool",
            "GetMutationDungeons", "GetMutationDungeon",
            "GetRotation", "GetOpenDungeonIdsForDay", "GetEncounterPool",
            "GetOptions", "GetDefaultOption", "GetRule", "GetRuleValue"
        })
        self.h.load_class("MutationSchedulePolicyLogic", only={
            "GetDayOfWeek", "IsDungeonOpenToday", "GetOpenDungeonsToday",
            "GetDayName", "GetMutationDungeons", "GetMutationDungeon"
        })
        self.h.load_class("MutationDifficultyPolicyLogic", only={
            "GetDefaultConfig", "ComputeTotalScore", "GetExpBuffPercent",
            "GetDropRateBuffPercent", "GetMesoMultiplierPercent",
            "FormatRewardSummary", "ResolveEncounterDungeonId",
            "ResolveEncounterGradeOrder", "ResolveThemeKey", "NormalizeConfig"
        })

    def test_mutation_catalog_canonical_5_dungeons(self):
        """M-01: Canonical 5 mutation dungeons are properly retrieved."""
        self.h.lua.execute("""
            _MutationCatalogLogic:EnsureLoaded()
            dungeons = _MutationCatalogLogic:GetMutationDungeons()
            count = #dungeons
            forest = _MutationCatalogLogic:GetMutationDungeon("DUN_MUT_FOREST")
            canyon = _MutationCatalogLogic:GetMutationDungeon("DUN_MUT_UNDERWATER")
        """)
        self.assertEqual(self.h.lua.globals().count, 5)
        self.assertEqual(self.h.lua.globals().forest["themeId"], "FOREST")
        self.assertEqual(self.h.lua.globals().forest["gradeOrder"], 5)
        self.assertEqual(self.h.lua.globals().canyon["themeId"], "CANYON")

    def test_mutation_catalog_has_no_dungeon_catalog_dependency(self):
        """M-05: MutationCatalogLogic has no reference to DungeonCatalogLogic."""
        path = ROOT / "RootDesk/MyDesk/Exploration/Catalog/MutationCatalogLogic.mlua"
        content = path.read_text(encoding="utf-8")
        self.assertNotIn("DungeonCatalogLogic", content)

    def test_missing_dataset_does_not_publish_synthetic_catalog(self):
        self.h.lua.execute("""
            _GameDataRepositoryLogic = {GetTable=function() return nil end}
            local catalog = _MutationCatalogLogic
            missingReady = catalog:EnsureLoaded()
            missingDungeons = catalog:GetMutationDungeons()
        """)
        self.assertFalse(self.h.lua.globals().missingReady)
        self.assertFalse(self.h.lua.globals()._MutationCatalogLogic.IsReady)
        self.assertEqual(len(self.h.lua.globals().missingDungeons), 0)

    def test_sixth_mutation_dungeon_is_data_driven(self):
        """M-04: A 6th mutation dungeon works in policy via catalog without policy code changes."""
        self.h.lua.execute("""
            _MutationCatalogLogic:EnsureLoaded()
            -- Inject a 6th mutation dungeon into catalog
            local extra = {
                dungeonId = "DUN_MUT_EXTRA",
                grade = "MUTATION",
                gradeOrder = 5,
                themeId = "DESERT",
                displayName = "모래바람 미궁",
                recommendedPower = 13000,
                nodeMapId = "GRAPH_59_UPPER",
                nodeCount = 59,
                durationMs = 43200000,
                lifetimeTicks = 72,
                rivalCount = 1,
                environmentSummary = "59노드·사막 변이",
                enabled = true
            }
            table.insert(_MutationCatalogLogic.MutationDungeons, extra)
            _MutationCatalogLogic.MutationDungeonsById["DUN_MUT_EXTRA"] = extra
            _MutationCatalogLogic.EncounterPools["DUN_MUT_EXTRA:HIGHEST"] = "DUN_TOP_DESERT"
            table.insert(_MutationCatalogLogic.RotationByDay[1], {
                weekday = 1, dungeonId = "DUN_MUT_EXTRA", sortOrder = 3
            })

            -- Query via policies
            local monUtc = 4 * 86400000 -- Monday
            openOnMon = _MutationSchedulePolicyLogic:IsDungeonOpenToday("DUN_MUT_EXTRA", monUtc)
            resolvedBase = _MutationDifficultyPolicyLogic:ResolveEncounterDungeonId("DUN_MUT_EXTRA", "HIGHEST")
            foundDungeon = _MutationSchedulePolicyLogic:GetMutationDungeon("DUN_MUT_EXTRA")
        """)
        self.assertTrue(self.h.lua.globals().openOnMon)
        self.assertEqual(self.h.lua.globals().resolvedBase, "DUN_TOP_DESERT")
        self.assertIsNotNone(self.h.lua.globals().foundDungeon)
        self.assertEqual(self.h.lua.globals().foundDungeon["displayName"], "모래바람 미궁")

    def test_rules_and_buff_multipliers_from_catalog(self):
        """M-03: Rule multipliers are consumed from catalog."""
        self.h.lua.execute("""
            _MutationCatalogLogic:EnsureLoaded()
            expBuff = _MutationDifficultyPolicyLogic:GetExpBuffPercent(10)
            dropBuff = _MutationDifficultyPolicyLogic:GetDropRateBuffPercent(10)
            mesoBuff = _MutationDifficultyPolicyLogic:GetMesoMultiplierPercent(10)
        """)
        self.assertEqual(self.h.lua.globals().expBuff, 50)
        self.assertEqual(self.h.lua.globals().dropBuff, 30)
        self.assertEqual(self.h.lua.globals().mesoBuff, 40)

    def test_builder_validation_rejects_duplicate_or_invalid_options(self):
        """M-06: Builder validation rejects duplicate or invalid option rows."""
        import subprocess
        script = """
        const { loadLiveDungeonCatalog } = require('./tools/msw/builders/lib/live_dungeon_catalog.cjs');
        try {
            loadLiveDungeonCatalog('./master/live_dungeon_catalog.json', { themeRows: [] });
            process.exit(1);
        } catch (e) {
            process.exit(0);
        }
        """
        result = subprocess.run(["node", "-e", script], cwd=str(ROOT))
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
