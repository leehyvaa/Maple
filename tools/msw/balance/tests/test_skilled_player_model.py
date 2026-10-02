import unittest

from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.good_player_model import (
    _apply_skilled_player_overrides, _boss_kill_rate, _dungeon_clear_rate,
    _expected_drop_engraving_power)
from tools.msw.balance.scenario_schema import _validate_ev_profile

EV = {
    "evidence": "test",
    "clear_curve": {"default": [[0.8, 0.2], [1.0, 0.6], [1.2, 1.0]]},
    "boss_attempt": {
        "kill_curve": {"default": [[0.9, 0.1], [1.0, 0.5], [1.2, 1.0]]},
        "min_kill_rate": 0.5,
        "evidence": "boss_retry_bench",
    },
}
UP = {"grade": "UPPER", "recommended_power": 5000}


class SkilledPlayerModelTests(unittest.TestCase):
    def test_no_skill_keys_keeps_shared_model(self):
        self.assertIs(_apply_skilled_player_overrides(EV, {"escape_base": 0.9}), EV)

    def test_combat_multiplier_scales_ratio_not_displayed_power(self):
        skilled = _apply_skilled_player_overrides(EV, {"combat_power_multiplier": 1.2})
        self.assertAlmostEqual(_dungeon_clear_rate(EV, UP, 5000), 0.6)
        self.assertAlmostEqual(_dungeon_clear_rate(skilled, UP, 5000), 1.0)  # ratio 1.2
        self.assertNotIn("combat_power_multiplier", EV)  # shared model untouched

    def test_join_attempts_compound_boss_kill(self):
        base = _boss_kill_rate(EV, UP, 5000)
        joined = _boss_kill_rate(_apply_skilled_player_overrides(EV, {"boss_join_attempts": 3}), UP, 5000)
        self.assertAlmostEqual(base, 0.5)
        self.assertAlmostEqual(joined, 1.0 - 0.5 ** 3)

    def test_min_kill_override_and_schema(self):
        skilled = _apply_skilled_player_overrides(EV, {"boss_min_kill_rate": 0.3})
        self.assertEqual(skilled["boss_attempt"]["min_kill_rate"], 0.3)
        self.assertEqual(EV["boss_attempt"]["min_kill_rate"], 0.5)
        _validate_ev_profile({"combat_power_multiplier": 1.25, "boss_join_attempts": 2,
                              "boss_min_kill_rate": 0.3}, "p")
        with self.assertRaises(InputError):
            _validate_ev_profile({"combat_power_multiplier": 5}, "p")
        with self.assertRaises(InputError):
            _validate_ev_profile({"boss_join_attempts": 0}, "p")

    def test_refine_rolls_raise_engraving_power_like_scrolls(self):
        tiers = [(0.7, 10.0), (0.25, 30.0), (0.05, 100.0)]
        base = _expected_drop_engraving_power(tiers, 27, 27)
        more = _expected_drop_engraving_power(tiers, 27, 27, refines=27)
        self.assertGreater(more, base)
        # Once every socket is filled a refine and an extra chaos scroll are the same keep-best reroll.
        self.assertAlmostEqual(more, _expected_drop_engraving_power(tiers, 54, 27))

    def test_daily_refine_stones_schema(self):
        _validate_ev_profile({"daily_refine_stones": 3}, "p")
        with self.assertRaises(InputError):
            _validate_ev_profile({"daily_refine_stones": -1}, "p")
        with self.assertRaises(InputError):
            _validate_ev_profile({"daily_refine_stones": 1000}, "p")


if __name__ == "__main__":
    unittest.main()
