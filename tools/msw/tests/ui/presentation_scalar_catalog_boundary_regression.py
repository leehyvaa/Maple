"""Validate presentation scalar publication against actual CSV string cells."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PresentationScalarCatalogBoundaryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.catalogs = {}
        for name in ('UIPresentationRuleCatalogLogic', 'PartyStatusHudPresentationCatalogLogic'):
            self.h.classes.pop(name, None)
            self.catalogs[name] = self.h.load_class(name)
        self.h.load_class('ValidationResultLogic')
        self.records = {}
        tables = {}
        for name in ('UIPresentationRuleData', 'PartyStatusHudPresentationRuleData',
                     'CombatStatusPresentationData'):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(
                    encoding='utf-8-sig', newline='') as source:
                rows = self.records[name] = list(csv.DictReader(source))
            tables[name] = self.lua.table_from({
                'GetRowCount': lambda _, rows=rows: len(rows),
                'GetCell': lambda _, index, column, rows=rows: rows[int(index) - 1].get(column),
            })
        self.lua.globals()._DataService = self.lua.table_from({
            'GetTable': lambda _, name: tables.get(name),
        })

    def reset_catalogs(self):
        for catalog in self.catalogs.values():
            catalog.IsReady = False
            catalog.Rules = None
            catalog.NumberRules = None
            catalog.StatusById = None

    def test_authored_rules_publish_without_changing_tunings_or_status_copy_ownership(self):
        for catalog in self.catalogs.values():
            self.assertTrue(catalog.EnsureLoaded(catalog))
        self.lua.execute('''
            assert(_UIPresentationRuleCatalogLogic:GetNumber('UI_TRANSITION_TIMEOUT_SECONDS')==5)
            local catalog=_PartyStatusHudPresentationCatalogLogic
            for key,row in pairs(catalog.StatusById) do
                local copy=catalog:GetStatus(key)
                copy.sortOrder=-99
                assert(catalog:GetStatus(key).sortOrder==row.sortOrder)
            end
        ''')

    def test_overflowed_scalar_or_bounds_refuse_atomic_publication(self):
        for name, table_name, field in (
                ('UIPresentationRuleCatalogLogic', 'UIPresentationRuleData', 'Rules'),
                ('PartyStatusHudPresentationCatalogLogic', 'PartyStatusHudPresentationRuleData', 'NumberRules')):
            row = next(row for row in self.records[table_name] if row['enabled'] == 'true')
            original = dict(row)
            for changes in ({'minValue': '-1e309'}, {'maxValue': '1e309'},
                            {'value': '1e309', 'maxValue': '1e309'}):
                with self.subTest(catalog=name, changes=changes):
                    self.reset_catalogs()
                    row.update(changes)
                    catalog = self.catalogs[name]
                    self.assertFalse(catalog.EnsureLoaded(catalog))
                    self.assertFalse(catalog.IsReady)
                    self.assertIsNone(catalog[field])
                row.clear()
                row.update(original)

    def test_overflowed_status_order_refuses_both_hud_catalog_publications(self):
        row = next(row for row in self.records['CombatStatusPresentationData'] if row['enabled'] == 'true')
        row['sortOrder'] = '1e309'
        catalog = self.catalogs['PartyStatusHudPresentationCatalogLogic']
        self.assertFalse(catalog.EnsureLoaded(catalog))
        self.assertIsNone(catalog.StatusById)
        self.assertIsNone(catalog.NumberRules)


if __name__ == '__main__':
    unittest.main(verbosity=2)
