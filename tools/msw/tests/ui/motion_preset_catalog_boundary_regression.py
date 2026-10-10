"""Exercise authored motion CSV loading and override validation without Maker."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

OFFSETS = ('fromOffsetX', 'fromOffsetY', 'toOffsetX', 'toOffsetY')
NUMBERS = ('durationSeconds', 'delaySeconds', 'staggerSeconds',
           'fromScale', 'toScale', 'fromAlpha', 'toAlpha', *OFFSETS,
           'alphaDurationSeconds')


class MotionPresetCatalogBoundaryRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.classes.pop('UIMotionPresetCatalogLogic', None)
        self.catalog = self.h.load_class('UIMotionPresetCatalogLogic')
        self.lua = self.h.lua
        self.lua.execute('errors={}; log_error=function(message) table.insert(errors,message) end')
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/UIMotionPresetData.csv').open(
                encoding='utf-8-sig', newline='') as source:
            self.rows = list(csv.DictReader(source))
        self.reads = 0
        data_set = self.lua.table_from({
            'GetRowCount': lambda _: len(self.rows),
            'GetCell': self.read_cell,
        })
        self.lua.globals()._DataService = self.lua.table_from({
            'GetTable': lambda _, name: data_set if name == 'UIMotionPresetData' else None,
        })

    def read_cell(self, _, index, column):
        self.reads += 1
        return self.rows[int(index) - 1].get(column)

    def reset_catalog(self):
        self.catalog.Presets = None
        self.catalog.IsReady = False
        self.catalog.HasFailed = False
        self.lua.execute('errors={}')

    def test_authored_rows_publish_and_fractional_overrides_do_not_mutate_catalog(self):
        self.assertTrue(self.catalog.EnsureLoaded(self.catalog))
        self.assertEqual(self.catalog.Count(self.catalog),
                         sum(row['enabled'] == 'true' for row in self.rows))
        self.lua.execute('''
            local catalog=_UIMotionPresetCatalogLogic
            local base=catalog:Get('SCREEN_ENTER')
            local original=base.fromOffsetX
            local resolved=catalog:Resolve('SCREEN_ENTER', {
                channels='OFFSET|ALPHA',fromOffsetX=-3840,toOffsetX=3840,
                fromOffsetY=-0.25,toOffsetY=0.5,alphaDurationSeconds=0.01})
            assert(resolved and resolved.fromOffsetY==-0.25 and resolved.toOffsetY==0.5)
            assert(base.fromOffsetX==original and base.alphaDurationSeconds==nil)
            resolved.channels.OFFSET=nil
            assert(catalog:Resolve('SCREEN_ENTER',nil).channels.ALPHA==base.channels.ALPHA)
        ''')

    def test_missing_or_malformed_each_offset_refuses_entire_publish_and_latches_once(self):
        row = next(row for row in self.rows if row['enabled'] == 'true')
        for field in OFFSETS:
            original = row[field]
            for invalid in ('', 'broken', None):
                with self.subTest(field=field, invalid=invalid):
                    self.reset_catalog()
                    row[field] = invalid
                    self.assertFalse(self.catalog.EnsureLoaded(self.catalog))
                    self.assertIsNone(self.catalog.Presets)
                    self.assertFalse(self.catalog.IsReady)
                    self.assertTrue(self.catalog.HasFailed)
                    reads = self.reads
                    self.assertFalse(self.catalog.EnsureLoaded(self.catalog))
                    self.assertEqual(self.reads, reads)
                    self.assertEqual(len(self.lua.globals().errors), 1)
            row[field] = original

    def test_nonfinite_overrides_never_reach_runner_and_leave_authored_row_usable(self):
        self.assertTrue(self.catalog.EnsureLoaded(self.catalog))
        for field in NUMBERS:
            for value in (float('nan'), float('inf'), -float('inf')):
                with self.subTest(field=field, value=value):
                    result = self.catalog.Resolve(self.catalog, 'SCREEN_ENTER',
                                                  self.lua.table_from({field: value}))
                    self.assertIsNone(result)
                    self.assertIsNotNone(self.catalog.Resolve(self.catalog, 'SCREEN_ENTER', None))


if __name__ == '__main__':
    unittest.main(verbosity=2)
