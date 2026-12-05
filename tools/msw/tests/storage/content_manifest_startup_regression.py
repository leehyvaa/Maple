"""Run the real startup manifest validator against all shipped CSV datasets.

Only native DataService delivery is a host port. Validation methods and manifest
declarations are authored production inputs, not success stubs or regenerated
row-count expectations. Negative cases mutate isolated in-memory copies only.
This does not run Maker, its CSV importer, player bootstrap, or DataStorage.
"""
import copy
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "RootDesk/MyDesk/Data/Catalogs"
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


def read_rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class ContentManifestStartupRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.load_class('PersistenceCodecAliasCatalogLogic')
        cls.validator = cls.h.load_class(
            "ContentValidatorLogic", {"BuildIdSet", "ValidateDataSetManifest"})
        manifest = read_rows("DataSetManifestData")
        cls.authored = {row["dataSetName"]: read_rows(row["dataSetName"])
                        for row in manifest}

    def setUp(self):
        self.rows = copy.deepcopy(self.authored)
        self.validator.ManifestSummary = None
        self.h.lua.execute("security_error_logs = {}")
        self.datasets = {
            name: self.h.lua.table_from({
                "GetRowCount": lambda _, data=data: len(data),
                "GetCell": lambda _, index, key, data=data: data[index - 1].get(key, ""),
            })
            for name, data in self.rows.items()
        }
        self.h.lua.globals()._DataService = self.h.lua.table_from({
            "GetTable": lambda _, name: self.datasets.get(name),
        })

    def declaration(self, name):
        return next(row for row in self.rows["DataSetManifestData"]
                    if row["dataSetName"] == name)

    def validate(self):
        return self.validator.ValidateDataSetManifest(self.validator)

    def assert_valid(self):
        result = self.validate()
        self.assertTrue(result.ok, dict(result.items()))
        self.assertEqual(result.dataSetCount, len(self.rows["DataSetManifestData"]))
        self.assertEqual(result.total, sum(len(rows) for rows in self.rows.values()))
        return result

    def assert_rejected(self, code, name):
        result = self.validate()
        self.assertFalse(result.ok)
        self.assertEqual(result.code, code, dict(result.items()))
        self.assertEqual(result.dataSetName, name)
        self.assertIsNone(self.validator.ManifestSummary)
        return result

    def test_shipped_catalogs_pass_actual_startup_manifest_validation(self):
        self.assert_valid()

    def test_stale_minimum_blocks_startup_then_corrected_declaration_recovers(self):
        name = "ExplorationActionRuleData"
        declaration = self.declaration(name)
        authored_minimum = declaration["minRows"]
        count = len(self.rows[name])
        # Reproduce the original 30-required/29-present failure without editing files.
        declaration["minRows"] = str(count + 1)
        result = self.assert_rejected("ROW_COUNT_BELOW_MINIMUM", name)
        self.assertEqual(result.minimum, count + 1)
        self.assertEqual(result.actual, count)
        declaration["minRows"] = authored_minimum
        self.assert_valid()

    def test_accidental_row_removal_below_declared_minimum_still_fails(self):
        name = "ExplorationActionRuleData"
        minimum = int(self.declaration(name)["minRows"])
        del self.rows[name][minimum - 1:]
        result = self.assert_rejected("ROW_COUNT_BELOW_MINIMUM", name)
        self.assertEqual(result.minimum, minimum)
        self.assertEqual(result.actual, len(self.rows[name]))

    def test_minimum_allows_unique_content_extension(self):
        name = "ExplorationActionRuleData"
        row = dict(self.rows[name][0], actionId="TEST_NEW_ACTION")
        self.rows[name].append(row)
        self.assert_valid()

    def test_extensible_exact_catalogs_require_matching_authored_counts(self):
        # These are exact for bundle integrity, not fixed product-size ceilings.
        for name, key in (
            ("UniqueSkillEvolutionData", "stageSkillId"),
            ("MonsterSkillData", "skillId"),
            ("ItemUseData", "itemId"),
            ("LeagueRuleData", "ruleKey"),
        ):
            with self.subTest(name=name):
                self.setUp()
                original = int(self.declaration(name)["minRows"])
                self.assertEqual(original, len(self.rows[name]))
                self.rows[name].append(dict(self.rows[name][0], **{key: "TEST_NEW_" + name}))
                self.assert_rejected("ROW_COUNT_NOT_EXACT", name)
                self.declaration(name)["minRows"] = str(original + 1)
                self.assert_valid()
                self.rows[name].pop()
                self.validator.ManifestSummary = None
                self.assert_rejected("ROW_COUNT_NOT_EXACT", name)

    def test_duplicate_action_cannot_pad_the_row_count(self):
        name = "ExplorationActionRuleData"
        self.rows[name].append(dict(self.rows[name][0]))
        result = self.assert_rejected("DECLARED_PRIMARY_KEY_INVALID", name)
        self.assertEqual(result.key, "actionId")

    def test_missing_action_id_is_rejected(self):
        name = "ExplorationActionRuleData"
        self.rows[name][0].pop("actionId")
        self.assert_rejected("DECLARED_PRIMARY_KEY_INVALID", name)

    def test_missing_dataset_is_rejected(self):
        name = "ExplorationActionRuleData"
        self.datasets.pop(name)
        self.assert_rejected("DATASET_MISSING", name)

    def test_exact_cardinality_rejects_row_addition_and_removal(self):
        name = "CalendarRuleData"
        for delta in (-1, 1):
            with self.subTest(delta=delta):
                self.setUp()
                expected = int(self.declaration(name)["minRows"])
                if delta < 0:
                    self.rows[name].pop()
                else:
                    self.rows[name].append(dict(self.rows[name][0], ruleId="TEST_NEW_RULE"))
                result = self.assert_rejected("ROW_COUNT_NOT_EXACT", name)
                self.assertEqual(result.expected, expected)
                self.assertEqual(result.actual, expected + delta)

    def test_composite_primary_key_duplicates_are_rejected(self):
        name = "AutoExplorationBandRuleData"
        self.rows[name][1] = dict(self.rows[name][0])
        self.assert_rejected("DECLARED_PRIMARY_KEY_INVALID", name)

    def test_manifest_self_cardinality_cannot_drift(self):
        name = "DataSetManifestData"
        self.declaration(name)["minRows"] = str(len(self.rows[name]) - 1)
        self.assert_rejected("DATASET_MANIFEST_SELF_CARDINALITY_INVALID", name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
