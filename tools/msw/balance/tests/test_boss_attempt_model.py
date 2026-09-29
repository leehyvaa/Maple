import unittest

from tools.msw.balance.good_player_model import _boss_attempt_seconds, _boss_kill_rate
from tools.msw.balance.scenario_schema import _validate_ev_root
from tools.msw.balance.catalog_snapshot import InputError

EV = {
    "evidence": "test",
    "boss_attempt": {
        "kill_curve": {"default": [[0.9, 0.1], [1.0, 0.7], [1.1, 1.0]],
                       "by_grade": {"TOP": [[0.9, 0.0], [1.0, 0.5], [1.2, 1.0]]}},
        "min_kill_rate": 0.5,
        "attempt_seconds_by_grade": {"LOW": {"kill": 50.0, "fail": 60.0}},
        "failed_escape": 0.0,
        "evidence": "boss_retry_bench",
    },
}
LOW = {"grade": "LOWER", "recommended_power": 2000}
TOP = {"grade": "HIGHEST", "recommended_power": 6000}


class BossAttemptModelTests(unittest.TestCase):
    def test_kill_rate_interpolates_by_power_ratio_and_grade(self):
        self.assertAlmostEqual(_boss_kill_rate(EV, LOW, 2000), 0.7)
        self.assertAlmostEqual(_boss_kill_rate(EV, LOW, 2100), 0.85)
        self.assertAlmostEqual(_boss_kill_rate(EV, LOW, 1000), 0.1)  # clamps at the first point
        self.assertAlmostEqual(_boss_kill_rate(EV, TOP, 6000), 0.5)  # grade curve wins

    def test_no_plan_returns_none(self):
        self.assertIsNone(_boss_kill_rate({"evidence": "x"}, LOW, 2000))

    def test_attempt_seconds_weight_kill_and_fail(self):
        self.assertAlmostEqual(_boss_attempt_seconds(EV, "LOWER", 0.5), 55.0)
        self.assertEqual(_boss_attempt_seconds(EV, "HIGHEST", 0.5), 0.0)

    def test_boss_only_essence_is_farmed_at_its_own_grade(self):
        from tools.msw.balance.good_player_model import _choose_material_farm_dungeon
        dungeons = [{"dungeon_id": "DUN_LOW_SNOW", "theme": "SNOW", "grade_order": 1, "recommended_power": 2250},
                    {"dungeon_id": "DUN_MID_SNOW", "theme": "SNOW", "grade_order": 2, "recommended_power": 3600}]
        job = {"costs": {"MAT_SNOW_ESSENCE": 3}}
        loose = _choose_material_farm_dungeon(dungeons, 9999, {}, job, 3, lambda row: True)
        exact = _choose_material_farm_dungeon(dungeons, 9999, {}, job, 3, lambda row: True, exact_grade=True)
        self.assertEqual(loose["dungeon_id"], "DUN_MID_SNOW")
        self.assertEqual(exact["dungeon_id"], "DUN_LOW_SNOW")

    def test_schema_accepts_plan_and_rejects_falling_curve(self):
        _validate_ev_root(EV)
        bad = {**EV, "boss_attempt": {**EV["boss_attempt"],
                                      "kill_curve": {"default": [[0.9, 0.5], [1.0, 0.2]]}}}
        with self.assertRaises(InputError):
            _validate_ev_root(bad)


if __name__ == "__main__":
    unittest.main()
