"""Host checks for the equipment option contract."""
import sys
import csv
import json
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class EquipmentOptionContract(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("EquipmentOptionContractLogic")

    def test_current_stat_flat_passes_and_unknown_op_fails(self):
        result = self.h.lua.eval("""function()
            local logic=_EquipmentOptionContractLogic
            local good=logic:ValidateOption("eq_test", 1, {op="STAT_FLAT", stat="str", value=2})
            local typo=logic:ValidateOption("eq_test", 2, {op="STAT_FLATT", stat="str", value=2})
            local missing=logic:ValidateOption("eq_test", 3, {op="STAT_FLAT", value=2})
            local exploration=logic:ValidateOption("eq_test", 4, {op="ENVIRONMENT_DAMAGE_RATE", theme="volcano", value=-0.1})
            local nan=logic:ValidateOption("eq_test", 5, {op="STAT_FLAT", stat="str", value=0/0})
            return {good, typo, missing, exploration, nan}
        end""")()
        values = list(result.values())
        self.assertEqual(values, [True, False, False, True, False])

    def test_global_status_duration_reduction_requires_only_a_finite_value(self):
        check = self.h.lua.eval('''function(option)
            return _EquipmentOptionContractLogic:ValidateOption("ar_recruit_mail", 1, option)
        end''')
        self.assertTrue(check(self.h.lua.table_from({"op": "STATUS_DURATION_REDUCTION_RATE", "value": 0.03})))
        self.assertFalse(check(self.h.lua.table_from({"op": "STATUS_DURATION_REDUCTION_RATE"})))
        self.assertFalse(check(self.h.lua.table_from({"op": "STATUS_DURATION_REDUCTION_RATE", "value": "0.03"})))

    def test_environment_reduction_allows_all_themes_but_rejects_unknown_theme(self):
        check = self.h.lua.eval('''function(option)
            return _EquipmentOptionContractLogic:ValidateOption("ar_world_aegis", 1, option)
        end''')
        self.assertTrue(check(self.h.lua.table_from({"op": "ENVIRONMENT_DAMAGE_RATE", "value": -0.15})))
        self.assertFalse(check(self.h.lua.table_from({"op": "ENVIRONMENT_DAMAGE_RATE", "theme": "TYPO", "value": -0.15})))

    def test_all_enabled_catalog_options_match_the_runtime_contract(self):
        root = Path(__file__).resolve().parents[4]
        check = self.h.lua.eval('''function(id, index, option)
            return _EquipmentOptionContractLogic:ValidateOption(id, index, option)
        end''')
        count = 0
        with (root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["enabled"] != "true":
                    continue
                for index, option in enumerate(json.loads(row["optionsJson"] or "[]"), 1):
                    with self.subTest(template=row["templateId"], option=option):
                        self.assertTrue(check(row["templateId"], index, self.h.lua.table_from(option, recursive=True)))
                    count += 1
        self.assertGreater(count, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
