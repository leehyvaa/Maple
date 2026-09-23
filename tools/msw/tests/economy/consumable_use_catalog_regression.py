"""Host checks for data-driven consumable use resolution."""
import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, ROOT

DATA = ROOT / "RootDesk/MyDesk/Data/Catalogs"


class ConsumableUseCatalog(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        with (DATA / "ItemUseData.csv").open(encoding="utf-8-sig", newline="") as handle:
            source = list(csv.DictReader(handle))
        def get_table(_, name):
            if name != "ItemUseData":
                return None
            return self.h.lua.table_from({
                "GetRowCount": lambda _: len(source),
                "GetCell": lambda _, index, key: source[index - 1].get(key, ""),
            })
        self.h.lua.globals()._DataService = self.h.lua.table_from({"GetTable": get_table})
        self.h.lua.globals()._MasterDataValueLogic = self.h.lua.table_from({"CopyValue": lambda _, value: value})
        self.h.load_class("ItemUseCatalogLogic")

    def test_mastery_stone_reuses_the_existing_rule_reference(self):
        use = self.h.lua.eval("""function()
            return _ItemUseCatalogLogic:Resolve("mastery_stone")
        end""")()
        self.assertEqual(use["useKind"], "MASTERY")
        self.assertEqual(use["parameterSource"], "SKILL_SYSTEM_RULE")
        self.assertEqual(use["parameterKey"], "MASTERY_STONE_EXP")
        self.assertEqual(use["targetKind"], "CHARACTER")

    def test_skill_book_prefix_resolves_without_hiding_the_exact_stone(self):
        kind = self.h.lua.eval("""function()
            local book=_ItemUseCatalogLogic:Resolve("skill_stone.skill_monster_mon_slime")
            local stone=_ItemUseCatalogLogic:Resolve("mastery_stone")
            return book.useKind .. ":" .. stone.useKind
        end""")()
        self.assertEqual(kind, "SKILL_BOOK:MASTERY")


if __name__ == "__main__":
    unittest.main(verbosity=2)
