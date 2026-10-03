"""Unit contracts for the ev_model extensions of the good-player projection."""
from __future__ import annotations

import unittest

from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.good_player_model import (
    _advance_expedition_account_progression,
    _apply_level_energy,
    _choose_dungeon_by_clear,
    _daily_timeline,
    _dungeon_clear_rate,
    _boss_kill_rate,
    _expected_drop_engraving_power,
    _expected_refine_gold_cost,
    _expedition_required_xp,
    _minimum_power_band_share,
    _interpolate_curve,
    _plateaus,
    _purchasable_energy_bundles,
    _run_minutes,
    _reference_samples,
    _boss_failure_recovery_minutes,
    _consume_boss_recovery_hazard,
)
from tools.msw.balance.scenario_schema import _validate_ev_root, _validate_ev_profile

RULES = {"mode": "BASE_PLUS_STEP_SOFT_CAP", "base": 80, "step": 15, "soft_cap": 100,
         "multiplier_bp": 40000, "basis_points": 10000}
CURVE = {"clear_curve": {"default": [[0.8, 0.1], [1.0, 0.4], [1.25, 0.9], [2.0, 1.0]]}}
DUNGEONS = [
    {"dungeon_id": "A", "grade": "LOWER", "grade_order": 1, "theme": "FOREST", "recommended_power": 1000},
    {"dungeon_id": "B", "grade": "INTERMEDIATE", "grade_order": 2, "theme": "FOREST", "recommended_power": 2000},
]


class ReferenceSelectionTests(unittest.TestCase):
    def test_failure_control_does_not_dilute_hunting_activity(self) -> None:
        rows = [{"profile_id": "hunt", "outcome_code": "SUCCESS", "monster_kills": 12},
                {"profile_id": "control", "outcome_code": "FAILED", "monster_kills": 0},
                {"profile_id": "control", "outcome_code": "SUCCESS", "monster_kills": 5}]
        _, hunting = _reference_samples(rows, "hunt")
        _, failures = _reference_samples(rows, ["control"], failed_only=True)
        self.assertEqual([row["monster_kills"] for row in hunting], [12])
        self.assertEqual([row["monster_kills"] for row in failures], [0])
        with self.assertRaises(InputError):
            _reference_samples(rows, "hunt", failed_only=True)
        with self.assertRaises(InputError):
            _reference_samples(rows, "missing", failed_only=True)

    def test_failure_reference_requires_explicit_valid_ids(self) -> None:
        _validate_ev_profile({"reference_profile_id": "hunt",
                              "failure_reference_profile_id": ["control"]}, "test")
        for value in ([], ["control", "control"], [False], ""):
            with self.assertRaises(InputError):
                _validate_ev_profile({"failure_reference_profile_id": value}, "test")


class ExpeditionLevelTests(unittest.TestCase):
    def test_required_xp_mirrors_domain_logic(self) -> None:
        self.assertEqual(_expedition_required_xp(1, RULES), 95)
        self.assertEqual(_expedition_required_xp(99, RULES), 80 + 15 * 99)
        self.assertEqual(_expedition_required_xp(100, RULES), (80 + 1500) * 4)
        self.assertEqual(_expedition_required_xp(3, {"mode": "LEGACY_LEVEL_TIMES_STEP", "step": 100}), 300)

    def test_level_thirty_and_hundred_totals(self) -> None:
        self.assertEqual(sum(_expedition_required_xp(level, RULES) for level in range(1, 30)), 8845)
        self.assertEqual(sum(_expedition_required_xp(level, RULES) for level in range(1, 100)), 82170)

    def test_progression_uses_rules_and_reports_raw_grant(self) -> None:
        level, xp, granted = _advance_expedition_account_progression(1, 90, award=10, step=15, rules=RULES)
        self.assertEqual((level, xp, granted), (2, 5, 100))

    def test_level_energy_clamps_to_hold_but_never_lowers(self) -> None:
        self.assertEqual(_apply_level_energy(950, 100, 1000), 1000)
        self.assertEqual(_apply_level_energy(1200, 100, 1000), 1200)
        self.assertEqual(_apply_level_energy(50, 200, None), 250)


class EnergyPurchaseTests(unittest.TestCase):
    def test_limits_follow_hold_cap_crystals_and_request(self) -> None:
        kwargs = {"amount": 100, "crystal_cost": 1, "hold_max": 1000}
        self.assertEqual(_purchasable_energy_bundles(0, 50, requested=20, **kwargs), 10)
        self.assertEqual(_purchasable_energy_bundles(0, 3, requested=20, **kwargs), 3)
        self.assertEqual(_purchasable_energy_bundles(950, 50, requested=5, **kwargs), 0)
        self.assertEqual(_purchasable_energy_bundles(0, 5, requested=5, reserve=4, **kwargs), 1)


class ClearCurveTests(unittest.TestCase):
    def test_interpolation_and_clamping(self) -> None:
        points = CURVE["clear_curve"]["default"]
        self.assertAlmostEqual(_interpolate_curve(points, 1.125), 0.65)
        self.assertEqual(_interpolate_curve(points, 0.1), 0.1)
        self.assertEqual(_interpolate_curve(points, 5), 1.0)

    def test_by_grade_curve_overrides_default(self) -> None:
        ev = {"clear_curve": {"default": [[0, 0], [2, 1]], "by_grade": {"LOW": [[0, 1], [2, 1]]}}}
        self.assertEqual(_dungeon_clear_rate(ev, DUNGEONS[0], 100), 1)
        self.assertAlmostEqual(_dungeon_clear_rate(ev, DUNGEONS[1], 2000), 0.5)

    def test_dungeon_curves_keep_distinct_theme_gate_and_validate_ids(self) -> None:
        curve={'default': [[0,0.1],[2,0.1]], 'by_grade': {'LOW': [[0,0.4],[2,0.4]]},
               'by_dungeon': {'A': [[0,0.8],[2,0.8]]}}
        ev={'evidence':'current theme bench','clear_curve':curve,
            'boss_attempt':{'evidence':'current boss retry bench','kill_curve':curve}}
        self.assertEqual(_dungeon_clear_rate(ev,DUNGEONS[0],1000),0.8)
        self.assertEqual(_boss_kill_rate(ev,DUNGEONS[0],1000),0.8)
        self.assertEqual(_dungeon_clear_rate(ev,DUNGEONS[1],2000),0.1)
        _validate_ev_root(ev,{'A','B'})
        with self.assertRaises(InputError): _validate_ev_root(ev,{'B'})
        escape={'loss_failure_share':1,'battles_per_run':{'normal':1},'win_curves':{'normal':curve}}
        self.assertAlmostEqual(_dungeon_clear_rate({'escape_model':escape},DUNGEONS[0],1000),0.8)

    def test_unmeasured_weak_party_cannot_inherit_entry_party_win_rate(self) -> None:
        curve={'default':[[0,1],[2,1]],'by_dungeon':{'B':[[.9,.75],[1.2,1]]}}
        self.assertEqual(_dungeon_clear_rate({'clear_curve':curve},DUNGEONS[1],1000),0)
        self.assertEqual(_boss_kill_rate({'boss_attempt':{'kill_curve':curve}},DUNGEONS[1],1000),0)
        self.assertEqual(_dungeon_clear_rate({'clear_curve':curve},DUNGEONS[1],1800),.75)

    def test_choice_requires_clear_rate_not_recommended_power(self) -> None:
        # Power 2100 meets B's recommendation, but its 1.05 ratio clears only ~50%.
        self.assertEqual(_choose_dungeon_by_clear(DUNGEONS, 2100, CURVE, 0.8)["dungeon_id"], "A")
        self.assertEqual(_choose_dungeon_by_clear(DUNGEONS, 2500, CURVE, 0.8)["dungeon_id"], "B")
        self.assertEqual(_choose_dungeon_by_clear(DUNGEONS, 2100, {}, 0.8)["dungeon_id"], "B")

    def test_schema_rejects_decreasing_curve(self) -> None:
        with self.assertRaises(InputError):
            _validate_ev_root({"evidence": "x", "clear_curve": {"default": [[1, 0.5], [2, 0.4]]}})


class EscapeModelTests(unittest.TestCase):
    def test_camping_escape_factor_multiplies_role_losses(self) -> None:
        model = {"loss_failure_share": 0.5, "battles_per_run": {"normal": 4, "elite": 1},
                 "win_curves": {"normal": {"default": [[0, 1.0], [2, 1.0]]},
                                "elite": {"default": [[0.5, 0.0], [1.5, 1.0]], "by_grade": {"LOW": [[0, 0.6], [2, 0.6]]}}}}
        ev = {"escape_model": model}
        # MID uses the default elite curve: ratio 1.0 wins 50%, half the losses fail the run.
        self.assertAlmostEqual(_dungeon_clear_rate(ev, DUNGEONS[1], 2000), 0.75)
        # LOW has its own elite curve (60% win) -> 1 - 0.5 * 0.4.
        self.assertAlmostEqual(_dungeon_clear_rate(ev, DUNGEONS[0], 1000), 0.8)

    def test_loss_failure_curve_replaces_scalar_share_by_ratio(self) -> None:
        model = {"loss_failure_share": 0.1, "loss_failure_curve": [[0.5, 1.0], [1.0, 0.2]],
                 "battles_per_run": {"elite": 1}, "win_curves": {"elite": {"default": [[0, 0.5], [2, 0.5]]}}}
        ev = {"escape_model": model}
        # MID recommended 2000: ratio 1.0 -> share 0.2; ratio 0.5 -> every loss ends the run.
        self.assertAlmostEqual(_dungeon_clear_rate(ev, DUNGEONS[1], 2000), 0.9)
        self.assertAlmostEqual(_dungeon_clear_rate(ev, DUNGEONS[1], 1000), 0.5)
        _validate_ev_root({"evidence": "x", "escape_model": model})
        with self.assertRaises(InputError):
            _validate_ev_root({"evidence": "x", "escape_model": dict(model, loss_failure_curve=[[0.5, 0.2], [1.0, 0.9]])})


class DropEngravingTests(unittest.TestCase):
    def test_socket_keeps_best_tier_of_its_rolls(self) -> None:
        tiers = [(0.5, 10.0), (0.5, 30.0)]
        self.assertEqual(_expected_drop_engraving_power(tiers, 0, 3), 0.0)
        # One roll per socket: mean tier power.
        self.assertAlmostEqual(_expected_drop_engraving_power(tiers, 3, 3), 60.0)
        # Two rolls per socket: T2 unless both miss (0.25).
        self.assertAlmostEqual(_expected_drop_engraving_power(tiers, 2, 1), 0.25 * 10 + 0.75 * 30)

    def test_fraction_of_a_scroll_fills_only_that_fraction_of_a_socket(self) -> None:
        # Regression: 0.5 scroll over 27 sockets used to count every socket as filled (~27 x 10).
        tiers = [(0.5, 10.0), (0.5, 30.0)]
        self.assertAlmostEqual(_expected_drop_engraving_power(tiers, 0.5, 27), 0.5 * 20.0)
        self.assertAlmostEqual(_expected_drop_engraving_power(tiers, 3, 27), 3 * 20.0)

    def test_refine_stones_cannot_fill_empty_sockets(self) -> None:
        tiers = [(0.5, 10.0), (0.5, 30.0)]
        self.assertEqual(_expected_drop_engraving_power(tiers, 0, 27, refines=50), 0.0)
        # One filled socket takes every refine: 1 + 3 keep-best rolls.
        self.assertAlmostEqual(_expected_drop_engraving_power(tiers, 1, 27, refines=3),
                               0.5 ** 4 * 10 + (1 - 0.5 ** 4) * 30)

    def test_refine_uses_unprotected_price_only_on_minimum_band(self) -> None:
        tiers = [(0.2, 10.0), (0.2, 10.0), (0.6, 20.0)]
        self.assertEqual(_minimum_power_band_share(tiers, 0, 27, 0), 0.0)
        self.assertAlmostEqual(_minimum_power_band_share(tiers, 27, 27, 0), 0.4)
        self.assertAlmostEqual(_minimum_power_band_share(tiers, 27, 27, 27), 0.4 ** 2)
        self.assertAlmostEqual(_expected_refine_gold_cost((10000, 50000), 0.4), 0.4 * 10000 + 0.6 * 50000)
        self.assertEqual(_expected_refine_gold_cost((10000, 50000), 0.0), 50000)
        self.assertEqual(_expected_refine_gold_cost((0, 50000), 1.0), 50000)
        self.assertEqual(_expected_refine_gold_cost((10000, 0), 1.0), 0.0)


class ReserveSquadSchemaTests(unittest.TestCase):
    def test_reserve_squad_requires_evidence_and_positive_ratio(self) -> None:
        _validate_ev_root({"evidence": "x", "reserve_squad": {"power_ratio": 0.9, "evidence": "scouts"}})
        with self.assertRaises(InputError):
            _validate_ev_root({"evidence": "x", "reserve_squad": {"power_ratio": 0.9}})
        with self.assertRaises(InputError):
            _validate_ev_root({"evidence": "x", "reserve_squad": {"power_ratio": 0, "evidence": "scouts"}})


class TimeAndPlateauTests(unittest.TestCase):
    def test_recovery_hazard_closes_one_session_per_expected_failure(self) -> None:
        ev = {"boss_attempt": {"failure_recovery_minutes": 120}}
        pending = 0
        waits = []
        for _ in range(4):
            pending, wait = _consume_boss_recovery_hazard(pending, ev, .75)
            waits.append(wait)
        self.assertEqual(waits, [0, 0, 0, 120])
        self.assertEqual(pending, 0)
        self.assertEqual(_consume_boss_recovery_hazard(60, ev, None), (60, 0))

    def test_failed_boss_recovery_uses_calendar_wait_and_preserves_legacy_default(self) -> None:
        ev = {"boss_attempt": {"failure_recovery_minutes": 120}}
        self.assertEqual(_boss_failure_recovery_minutes(ev, 0), 120)
        self.assertEqual(_boss_failure_recovery_minutes(ev, 1), 0)
        self.assertEqual(_boss_failure_recovery_minutes(ev, .25), 90)
        self.assertEqual(_boss_failure_recovery_minutes(ev, None), 0)
        self.assertEqual(_boss_failure_recovery_minutes({}, 0), 0)
        valid = {"evidence": "actual heal DB", "boss_attempt": {
            "evidence": "actual boss retry bench", "kill_curve": {"default": [[0, 0], [2, 1]]},
            "failure_recovery_minutes": 120}}
        _validate_ev_root(valid)
        valid["boss_attempt"]["failure_recovery_minutes"] = -1
        with self.assertRaises(InputError):
            _validate_ev_root(valid)

    def test_run_minutes_weight_escape_and_failure(self) -> None:
        ev = {"run_minutes_by_grade": {"LOW": {"escape": 4.0, "fail": 2.0}, "DEFAULT": 3.0}}
        scenario = {"timing": {"assumed_run_minutes": 5}}
        self.assertAlmostEqual(_run_minutes(ev, scenario, "LOWER", 0.25), 2.5)
        self.assertEqual(_run_minutes(ev, scenario, "UPPER", 0.5), 3.0)
        self.assertEqual(_run_minutes({}, scenario, "LOWER", 0.5), 5.0)

    def test_plateau_spans_days_without_growth(self) -> None:
        daily = {}
        for day in range(1, 11):
            power = 1000 if day <= 8 else 2000
            daily[day] = {"day": day, "sessions": 1, "runs": 5, "play_ms": 60_000 * 30,
                          "energy_bundles_purchased": 0, "crystals_spent": 0, "session_end_reason": "ENERGY",
                          "party_power": power, "frontier_recommended_power": 1000, "promotion": 1,
                          "character_level": 10, "bottleneck": "PROMOTION_MATERIAL_LOCKED:MAT_X"}
        daily.pop(4)
        timeline = _daily_timeline(daily, 10)
        self.assertEqual(timeline[3]["runs"], 0)
        self.assertEqual(timeline[3]["party_power"], 1000)
        segments = _plateaus(timeline, 5, 3)
        self.assertEqual(len(segments), 1)
        self.assertEqual((segments[0]["start_day"], segments[0]["end_day"]), (1, 8))
        self.assertEqual(segments[0]["dominant_bottleneck"], "PROMOTION_MATERIAL_LOCKED:MAT_X")


if __name__ == "__main__":
    unittest.main()
