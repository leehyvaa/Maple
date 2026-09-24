"""Baseline N versus isolated 2N Inventory/Resources bytes.

Uses the shipped ledger and the real catalog loaders. The doubled input exists
only in memory. Native DataService/JSON and the fixed model envelope are ports.
This does not claim a live account or a live load.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from content_scale_storage_probe import measure


class ContentScaleStorageRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = measure()

    def test_baseline_n_and_isolated_2n_record_time_queries_and_bytes(self):
        baseline = self.report["baseline"]
        isolated = self.report["isolated"]
        print("CONTENT_SCALE " + json.dumps(self.report, ensure_ascii=False))
        self.assertTrue(baseline["loaded"], baseline["ledgerError"] or baseline["inventoryError"])
        self.assertTrue(isolated["loaded"], isolated["ledgerError"] or isolated["inventoryError"])
        n = baseline["input"]["enabled"]
        self.assertGreater(n, 1)
        self.assertEqual(isolated["input"]["enabled"], n * 2)
        self.assertEqual(baseline["input"]["GOLD"], 1)
        self.assertEqual(isolated["input"]["GOLD"], 1)
        self.assertEqual(isolated["stackableKeys"], baseline["stackableKeys"] * 2 + 1)
        self.assertEqual(isolated["walletKeys"], baseline["walletKeys"] * 2)
        self.assertGreater(isolated["bytes"]["inventoryModel"], baseline["bytes"]["inventoryModel"])
        self.assertGreater(isolated["bytes"]["resourcesModel"], baseline["bytes"]["resourcesModel"])
        self.assertLess(len(baseline["catalogQueriesOnLoad"]), n)
        self.assertEqual(baseline["catalogQueriesOnLoad"], isolated["catalogQueriesOnLoad"])
        self.assertEqual(baseline["catalogQueriesOnList"], [])
        self.assertEqual(isolated["catalogQueriesOnList"], [])
        self.assertLess(baseline["bytes"]["inventoryModel"], baseline["limits"]["Inventory"]["maxBytes"])
        self.assertLess(baseline["bytes"]["resourcesModel"], baseline["limits"]["Resources"]["maxBytes"])
        self.assertEqual(self.report["rule"]["notLiveLoad"], True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
