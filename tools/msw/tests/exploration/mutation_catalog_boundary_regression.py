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
    def test_authored_rules_match_master_and_original_effect_values(self):
        catalog_dir = ROOT / "RootDesk/MyDesk/Data/Catalogs"
        master = json.loads((ROOT / "master/live_dungeon_catalog.json").read_text(encoding="utf-8"))
        with (catalog_dir / "MutationRuleData.csv").open(encoding="utf-8-sig", newline="") as stream:
            actual = {row["ruleId"]: (row["unit"], int(row["intValue"])) for row in csv.DictReader(stream)}
        self.assertEqual(actual, {row["ruleId"]: (row["unit"], row["intValue"]) for row in master["mutation"]["rules"]})
        self.assertEqual({key: actual[key][1] for key in (
            "SUPPLY_SHORTAGE_START_SUPPLY", "SUPPLY_SHORTAGE_MAX_SUPPLY", "TRAP_OVERLOAD_DAMAGE_BP",
            "RECOVERY_REDUCTION_REST_HEAL_BP", "RIVAL_BUFF_POWER_PERCENT", "RIVAL_BUFF_MOBILITY_FLAT")}, {
            "SUPPLY_SHORTAGE_START_SUPPLY": 50, "SUPPLY_SHORTAGE_MAX_SUPPLY": 70,
            "TRAP_OVERLOAD_DAMAGE_BP": 20000, "RECOVERY_REDUCTION_REST_HEAL_BP": 5000,
            "RIVAL_BUFF_POWER_PERCENT": 125, "RIVAL_BUFF_MOBILITY_FLAT": 1,
        })
        for name in ("MutationRotationData", "MutationDifficultyOptionData", "MutationRuleData",
                     "MutationDungeonData", "MutationEncounterPoolData"):
            meta = json.loads((catalog_dir / (name + ".userdataset")).read_text(encoding="utf-8-sig"))
            self.assertEqual(meta["ContentProto"]["Json"]["serveronly"],
                             name in ("MutationDungeonData", "MutationEncounterPoolData"))

    def setUp(self):
        self.h = create_harness()
        # Exercise the authored dataset path, not a production fallback created for tests.
        # f9e6f4e3a: public and server-only mutation tables both read through the real
        # GameDataRepositoryLogic, which delegates to the native canonical _DataService (authored CSVs here).
        tables = {}
        for name in ("MutationDungeonData", "MutationRotationData", "MutationEncounterPoolData",
                     "MutationDifficultyOptionData", "MutationRuleData"):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            tables[name] = self.h.lua.table_from({
                "GetRowCount": lambda _, records=rows: len(records),
                "GetCell": lambda _, index, column, records=rows: records[int(index) - 1][column],
            })
        native = self.h.lua.globals()._DataService
        self.h.lua.globals()._DataService = self.h.lua.table_from({
            "GetTable": lambda _, name: tables[name] if name in tables else native.GetTable(native, name),
        })
        self.h.load_class("GameDataRepositoryLogic")
        self.h.load_class("MutationCatalogLogic", only={
            "EnsureLoaded", "EnsurePublicLoaded", "CopyValue", "ResolveEncounterPool",
            "GetMutationDungeons", "GetMutationDungeon",
            "GetRotation", "GetOpenDungeonIdsForDay", "GetEncounterPool",
            "GetOptions", "GetDefaultOption", "GetRule", "GetRequiredRule", "GetOption"
        })
        self.h.load_class("MutationSchedulePolicyLogic", only={
            "GetDayOfWeek", "IsDungeonOpenToday", "GetOpenDungeonsToday",
            "GetDayName", "GetMutationDungeons", "GetMutationDungeon"
        })
        self.h.load_class("MutationDifficultyPolicyLogic", only={
            "GetDefaultConfig", "ComputeTotalScore", "GetExpBuffPercent",
            "GetDropRateBuffPercent", "GetMesoMultiplierPercent",
            "FormatRewardSummary", "ResolveEncounterDungeonId",
            "ResolveEncounterGradeOrder", "ResolveThemeKey", "NormalizeConfig", "GetOptionPoints", "GetLevelPercent"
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

    def test_public_catalog_without_private_repository_and_changed_points(self):
        # f9e6f4e3a retired the separate private repository: the public catalog now loads through the
        # shared native-delegating GameDataRepositoryLogic, so only the server-only tables stay unread here.
        self.h.lua.execute("""
            local repository = _GameDataRepositoryLogic
            local publicOnly = {MutationRotationData=true, MutationDifficultyOptionData=true, MutationRuleData=true}
            _GameDataRepositoryLogic = {GetTable=function(_, name)
                assert(publicOnly[name], 'public catalog read a server-only table: ' .. tostring(name))
                return repository:GetTable(name)
            end}
            assert(_MutationCatalogLogic:EnsurePublicLoaded())
            local config = {monsterTier='HIGHEST', supplyShortage=true, trapOverload=true,
                recoveryReduction=true, physicalDef=3, magicRes=3, monsterAtk=3, rivalBuff=true}
            assert(_MutationDifficultyPolicyLogic:ComputeTotalScore(config) == 27)
            for _, row in ipairs(_MutationCatalogLogic.OptionsByField.monsterTier) do
                if row.optionKey == 'HIGHEST' then row.points = 10 end
            end
            assert(_MutationDifficultyPolicyLogic:ComputeTotalScore(config) == 28)
            assert(_MutationDifficultyPolicyLogic:GetLevelPercent('monsterAtk', 3) == 80)
        """)

    def test_missing_public_table_closes_dungeon(self):
        self.h.lua.execute("""
            _DataService = {GetTable=function() return nil end}
            assert(not _MutationCatalogLogic:EnsurePublicLoaded())
            assert(not _MutationCatalogLogic.IsPublicReady)
            assert(not _MutationSchedulePolicyLogic:IsDungeonOpenToday('DUN_MUT_FOREST', 4*86400000))
        """)

    def test_invalid_public_rows_are_not_published(self):
        # Exercise missing rule, missing field, level gap and duplicate default independently.
        for table_name, column, row_index, replacement in (
            ('MutationRuleData', 'ruleId', 1, 'UNKNOWN_RULE'),
            ('MutationDifficultyOptionData', 'fieldId', 5, 'unknownField'),
            ('MutationDifficultyOptionData', 'optionKey', 9, 'LEVEL_9'),
            ('MutationDifficultyOptionData', 'isDefault', 2, 'true'),
        ):
            with self.subTest(table=table_name, column=column):
                self.h.lua.globals().badTable = table_name
                self.h.lua.globals().badColumn = column
                self.h.lua.globals().badRow = row_index
                self.h.lua.globals().badValue = replacement
                self.h.lua.execute("""
                    local original = _DataService
                    _MutationCatalogLogic.IsPublicReady = false
                    _DataService = {GetTable=function(_, name)
                        local source = original:GetTable(name)
                        if name ~= badTable then return source end
                        return {GetRowCount=function() return source:GetRowCount() end,
                            GetCell=function(_, row, col)
                                if row == badRow and col == badColumn then return badValue end
                                return source:GetCell(row, col)
                            end}
                    end}
                    assert(not _MutationCatalogLogic:EnsurePublicLoaded())
                    assert(not _MutationCatalogLogic.IsPublicReady)
                    _DataService = original
                """)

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
