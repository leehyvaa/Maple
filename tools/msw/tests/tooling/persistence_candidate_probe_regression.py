"""Verify the comparison oracle before using a candidate's byte counts as evidence.

These are host prototype checks, not production persistence/recovery tests.
"""
import copy
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
import credit_persistence_candidate_probe as candidate


class PersistenceCandidateProbeRegression(unittest.TestCase):
    def check_roundtrip(self, before, after):
        old_before, old_after = copy.deepcopy(before), copy.deepcopy(after)
        patch = candidate.delta(before, after)
        restored = candidate.restore(before, patch)
        self.assertTrue(candidate.same(restored, after))
        self.assertTrue(candidate.same(before, old_before))
        self.assertTrue(candidate.same(after, old_after))

    def test_boolean_number_and_absence_are_distinct(self):
        self.assertFalse(candidate.same(False, 0))
        self.assertFalse(candidate.same({'value': True}, {'value': 1}))
        self.assertFalse(candidate.same({}, {'value': None}))
        self.check_roundtrip({'value': False, 'removed': 9}, {'value': 0, 'added': None})
        self.check_roundtrip({'nested': [0, True]}, {'nested': [False, 1]})

    def test_array_append_truncate_reorder_and_empty_shapes(self):
        for before, after in [([1, 2], [1, 2, 3]), ([1, 2, 3], [1]),
                              ([1, 2], [2, 1]), ({}, []), ([], {}),
                              ({'old': 3}, {}), ([], [None, False, 0, '한글'])]:
            with self.subTest(before=before, after=after):
                self.check_roundtrip(before, after)

    def test_deterministic_mixed_values(self):
        rng = random.Random(924)

        def tree(depth=0):
            if depth > 3 or rng.randrange(3) == 0:
                return rng.choice([None, True, False, 0, 1, 1.5, '', '원문', '"\\'])
            if rng.randrange(2):
                return [tree(depth + 1) for _ in range(rng.randrange(5))]
            return {str(i): tree(depth + 1) for i in range(rng.randrange(5))}

        for _ in range(250):
            self.check_roundtrip(tree(), tree())

    def test_resolved_cue_order_unknown_fields_and_changed_values_survive(self):
        cues = {'schemaVersion': 1, 'cues': [
            {'type': 'SPAWN', 'unitId': 'P1', 'tick': 0, 'appearance': {'label': '한글'}},
            {'type': 'MOVE', 'unitId': 'P1', 'tick': 1, 'x': 100, 'alive': True},
            {'type': 'MOVE', 'unitId': 'P1', 'tick': 2, 'x': 0, 'alive': 1},
            {'type': 'HIT', 'unitId': 'P1', 'tick': 3, 'damage': 17, 'futureField': [False, 0]},
            {'type': 'MOVE', 'unitId': 'P1', 'tick': 4, 'x': 102, 'alive': False},
        ]}
        for pack, restore in [(candidate.row_pack, candidate.row_restore),
                              (candidate.cue_pack, candidate.cue_restore)]:
            self.assertTrue(candidate.same(restore(pack(cues)), cues))

    def test_prototype_reserved_markers_fail_instead_of_corrupting_data(self):
        with self.assertRaises(AssertionError):
            candidate.row_pack({'$rows': 'user-value'})
        with self.assertRaises(AssertionError):
            candidate.cue_pack({'$cues': 'user-value'})


if __name__ == '__main__':
    unittest.main(verbosity=2)
