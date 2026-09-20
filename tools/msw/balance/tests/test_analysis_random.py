from __future__ import annotations

import random
import unittest

from tools.msw.balance.analysis_random import AnalysisRandom, analysis_u64, choice_index


class AnalysisRandomTests(unittest.TestCase):
    def test_same_coordinates_are_order_and_warm_state_independent(self) -> None:
        coordinates = [
            (11, 0, "battle", "run:4/node:9", 0),
            (11, 0, "battle", "run:4/node:9", 1),
            (11, 1, "battle", "run:4/node:9", 0),
            (29, 3, "kernel", "league:2/round:7", 8),
        ]
        forward = {row: analysis_u64(*row) for row in coordinates}
        reverse = {row: analysis_u64(*row) for row in reversed(coordinates)}
        self.assertEqual(forward, reverse)
        for row in coordinates:
            self.assertEqual(forward[row], analysis_u64(*row))

    def test_each_coordinate_dimension_changes_the_stream_address(self) -> None:
        baseline = analysis_u64(11, 0, "battle", "event", 0)
        values = {
            analysis_u64(12, 0, "battle", "event", 0),
            analysis_u64(11, 1, "battle", "event", 0),
            analysis_u64(11, 0, "kernel", "event", 0),
            analysis_u64(11, 0, "battle", "event-2", 0),
            analysis_u64(11, 0, "battle", "event", 1),
        }
        self.assertNotIn(baseline, values)
        self.assertEqual(len(values), 5)

    def test_choice_is_bounded_and_does_not_touch_python_gameplay_rng_state(self) -> None:
        random.seed(9931)
        before = random.getstate()
        bound = AnalysisRandom(31, 7, "battle-kernel", "expedition:17")
        picks = [bound.choice_index(7, draw) for draw in range(100)]
        self.assertTrue(all(0 <= value < 7 for value in picks))
        self.assertEqual(before, random.getstate())
        self.assertEqual(
            picks[19],
            choice_index(7, root_seed=31, replica=7, domain="battle-kernel",
                         logical_event="expedition:17", draw_index=19),
        )

    def test_invalid_coordinates_are_rejected_instead_of_coerced(self) -> None:
        with self.assertRaises(ValueError):
            analysis_u64(True, 0, "battle", "event", 0)
        with self.assertRaises(ValueError):
            choice_index(0, root_seed=1, replica=0, domain="battle", logical_event="e", draw_index=0)
        with self.assertRaises(ValueError):
            analysis_u64(1, 0, "", "event", 0)


if __name__ == "__main__":
    unittest.main()
