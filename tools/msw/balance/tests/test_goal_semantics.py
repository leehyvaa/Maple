"""Goal interpretation regression; synthetic observations are not player data."""
import unittest
from tools.msw.balance.account_simulator import _target_value


class GoalSemanticsTests(unittest.TestCase):
    def test_three_characters_requires_all_three_not_highest_one(self):
        state = {"characters": {"characters": [{"characterId": "a", "promotion": 2},
                 {"characterId": "b", "promotion": 1}, {"characterId": "c", "promotion": 1}]}}
        target = {"kind": "CHARACTER_PROMOTION", "value": 2, "character_count": 3}
        self.assertEqual(_target_value(None, state, target, {}), 1)

    def test_failed_settlements_not_stable_clear(self):
        target = {"kind": "STABLE_FARM", "dungeon_id": "a", "sample_count": 3, "min_win_rate": .8}
        metrics = {"max_stable_completed_runs": 100, "run_history": [
            {"dungeon_id": "a", "cleared": False}, {"dungeon_id": "a", "cleared": False},
            {"dungeon_id": "a", "cleared": True}]}
        self.assertFalse(_target_value(None, {}, target, metrics))
        metrics["run_history"] = [{"dungeon_id": "a", "cleared": True} for _ in range(3)]
        self.assertTrue(_target_value(None, {}, target, metrics))
        metrics["run_history"][0]["cleared"] = None
        self.assertIsNone(_target_value(None, {}, target, metrics))

    def test_other_dungeons_do_not_satisfy_stable_goal(self):
        self.assertFalse(_target_value(None, {}, {"kind": "STABLE_FARM", "dungeon_id": "a", "sample_count": 3},
            {"run_history": [{"dungeon_id": "b", "cleared": True} for _ in range(100)]}))


if __name__ == "__main__":
    unittest.main()
