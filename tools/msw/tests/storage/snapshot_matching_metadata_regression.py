"""Authored shared candidate predicate: malformed metadata is skipped, never rewritten.

Lua execution is detached; this fixture performs no native storage, matchmaking,
Maker, or live DB access. JSON copies represent persisted candidate rows.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class SnapshotMatchingMetadataRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.load_class("SnapshotMatchingPolicyLogic", {"IsUsable"})

    def usable(self, row, minimum=3):
        value = self.h.lua.table_from(row) if isinstance(row, dict) else row
        return self.h.classes["SnapshotMatchingPolicyLogic"].IsUsable(
            self.h.classes["SnapshotMatchingPolicyLogic"], value, 1000, minimum)

    def test_malformed_persisted_candidate_does_not_abort_next_candidate(self):
        valid = {"version": 3, "expiresAtUtcMs": 2000, "privateUserId": ""}
        bad = [dict(valid, version="3"), dict(valid, expiresAtUtcMs="2000"),
               dict(valid, version=False), dict(valid, expiresAtUtcMs=False),
               dict(valid, privateUserId=False), dict(valid, version=3.5)]
        for original in bad:
            with self.subTest(original=original):
                raw = json.dumps(original, separators=(",", ":"))
                candidate = json.loads(raw)
                value = self.h.lua.table_from(candidate)
                policy = self.h.classes["SnapshotMatchingPolicyLogic"]
                self.assertFalse(policy.IsUsable(policy, value, 1000, 3))
                self.assertTrue(self.usable(valid))
                self.assertEqual(json.dumps(dict(value.items()), separators=(",", ":"),
                                           sort_keys=True),
                                 json.dumps(candidate, separators=(",", ":"), sort_keys=True))

    def test_public_legacy_expiry_and_nonfinite_metadata(self):
        self.assertTrue(self.usable({"version": 4, "expiresAtUtcMs": 2000.5}))
        self.assertTrue(self.usable({"expiresAtUtcMs": 2000}, minimum=0))
        for row in (None, False, "bad", {},
                    {"version": 2, "expiresAtUtcMs": 2000},
                    {"version": 3, "expiresAtUtcMs": 1000},
                    {"version": 3, "expiresAtUtcMs": 2000, "privateUserId": "owner"},
                    {"version": float("inf"), "expiresAtUtcMs": 2000},
                    {"version": float("nan"), "expiresAtUtcMs": 2000},
                    {"version": 3, "expiresAtUtcMs": float("inf")},
                    {"version": 3, "expiresAtUtcMs": float("nan")}):
            with self.subTest(row=row):
                self.assertFalse(self.usable(row))


if __name__ == "__main__":
    unittest.main(verbosity=2)
