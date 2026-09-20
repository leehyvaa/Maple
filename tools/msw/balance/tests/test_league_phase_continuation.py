"""Authored season/rollover boundaries with explicitly synthetic standings.

These are boundary fixtures, not 30 played games, observed wins or diamond dates.
"""
from __future__ import annotations

import copy
import unittest
from pathlib import Path

from tools.msw.balance.runtime_adapter import RuntimeAdapter
from tools.msw.balance.runtime_continuation_probe import seed_synthetic_validation_domains


class LeaguePhaseContinuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adapter = RuntimeAdapter(Path(__file__).resolve().parents[1] / "runs/baseline_inputs",
                                     {"start_utc_ms": 1789830000000, "runtime": {"fast_json": True}})
        cls.handle = cls.adapter.create_account(59, {"initial_crystals": 0, "monthly_pass": False})
        result = cls.adapter.call_action(cls.handle, "GET_LEAGUE", {}, 0)
        if not result.get("ok"):
            raise AssertionError(result)
        cls.initial = copy.deepcopy(cls.adapter.export_state(cls.handle)["league"])

    def seed_rank(self, rank: int, tier: str = "BRONZE") -> None:
        league = copy.deepcopy(self.initial)
        season = league["season"]
        season["tierId"] = tier
        season["currentRound"] = len(season["schedule"]["rounds"]) + 1
        player = season["playerTeamIndex"] - 1
        rivals = [index for index in range(len(season["teams"])) if index != player]
        ordered = rivals[:rank - 1] + [player] + rivals[rank - 1:]
        for place, index in enumerate(ordered):
            season["standings"][index] = {"points": 1000 - 10 * place, "performance": 0, "played": 30}
        evidence = seed_synthetic_validation_domains(self.adapter, self.handle, {"League": league}, 0)
        self.assertEqual(evidence["classification"], "SYNTHETIC_VALIDATION_INPUT_ONLY")

    def refresh(self) -> dict:
        result = self.adapter.call_action(self.handle, "GET_LEAGUE", {}, 0)
        self.assertTrue(result.get("ok"), result)
        state = self.adapter.export_state(self.handle)
        self.assertFalse(state["hostStateUnknown"])
        return state["league"]

    def test_direct_promotion_rolls_to_next_authored_tier_once(self):
        self.seed_rank(1)
        first = self.refresh()
        self.assertEqual(first["season"]["tierId"], "SILVER")
        self.assertEqual(first["season"]["seasonIndex"], 2)
        again = self.refresh()
        self.assertEqual(again["season"]["seasonIndex"], 2)
        self.assertEqual(again["season"]["currentRound"], 1)

    def test_regular_relegation_and_staying_are_distinct(self):
        self.seed_rank(12, "SILVER")
        self.assertEqual(self.refresh()["season"]["tierId"], "BRONZE")
        self.seed_rank(9, "SILVER")
        self.assertEqual(self.refresh()["season"]["tierId"], "SILVER")

    def test_playoff_is_not_direct_promotion_then_authored_finish_rolls_over(self):
        self.seed_rank(3)
        league = self.refresh()
        season = league["season"]
        self.assertEqual(season["phase"], "PLAYOFF")
        self.assertEqual(season["tierId"], "BRONZE")
        self.assertGreater(len(season["playoff"]["rounds"]), 0)
        self.assertEqual(season["playoff"]["currentRound"], 1)
        playoff = season["playoff"]
        playoff["currentRound"] = len(playoff["rounds"]) + 1
        playoff["scores"] = {str(index): (1000 if index == season["playerTeamIndex"] else 1)
                             for index in playoff["teamIndexes"]}
        seed_synthetic_validation_domains(self.adapter, self.handle, {"League": league}, 0)
        next_league = self.refresh()
        self.assertEqual(next_league["season"]["tierId"], "SILVER")
        self.assertEqual(next_league["season"]["seasonIndex"], 2)


if __name__ == "__main__":
    unittest.main()
