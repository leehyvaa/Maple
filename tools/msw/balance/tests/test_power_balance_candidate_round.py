"""Candidate/seed contracts. These fixtures are not measured combat evidence."""
import copy
import json
import unittest

from tools.msw.balance.power_balance_candidate_round import budget_fields

from tools.msw.balance.power_balance_candidate_round import patched_row, seed_partition, select_development


class CandidateRoundTests(unittest.TestCase):
    def test_skill_utility_needs_real_noncombat_scope_and_deducts_same_budget(self):
        utility={"reserved_fraction":.4,"scope":"NONCOMBAT_ONLY",
                 "valuation_method":"synthetic-test","valued_effects":[{"op":"MINING_YIELD_RATE","value":.05}]}
        spec={"desired_pp":3.,"total_value_target_pp":5.,"exploration_reservation":utility}
        for kind in ("slot","unique"):
            result=budget_fields(spec,{"kind":kind})
            self.assertEqual(result["combat_target"],3.)
            self.assertEqual(result["total_value_target"],5.)
            full={**spec,"desired_pp":0.,"exploration_reservation":{**utility,"reserved_fraction":1.}}
            self.assertEqual(budget_fields(full,{"kind":kind})["combat_target"],0.)
            with self.assertRaises(ValueError):
                budget_fields({**spec,"exploration_reservation":{**utility,"scope":"WEAK_COMBAT"}},{"kind":kind})

    def test_exploration_credit_is_explicit_and_cannot_replace_combat_evidence(self):
        spec = {"desired_pp": 3., "total_value_target_pp": 4.,
                "exploration_reservation": {"reserved_fraction": .25, "uncertain": True}}
        result = budget_fields(spec, {"kind": "equipment"})
        self.assertEqual(result["combat_target"], 3.)
        self.assertEqual(result["total_value_target"], 4.)
        self.assertEqual(result["utility"], spec["exploration_reservation"])
        self.assertIsNot(result["utility"], spec["exploration_reservation"])
        with self.assertRaises(ValueError):
            budget_fields({**spec, "desired_pp": 2.}, {"kind": "equipment"})
        with self.assertRaises(ValueError):
            budget_fields(spec, {"kind": "unique"})
        with self.assertRaises(ValueError):
            budget_fields({"desired_pp": 3., "total_value_target_pp": 4.}, {"kind": "equipment"})

    def test_partitions_are_disjoint_reproducible_and_exclude_prior_round(self):
        plan = {"seed_salt": 2026092706}
        seeds = seed_partition(plan)
        self.assertEqual(seeds, seed_partition(plan))
        union = sum(seeds.values(), [])
        self.assertEqual(len(set(union)), len(union))
        excluded = seed_partition({**plan, "excluded_seeds": union})
        self.assertFalse(set(union).intersection(sum(excluded.values(), [])))

    def test_numeric_patch_preserves_ids_art_and_lower_stage_rows(self):
        target = {"kind": "unique", "row": {"stageSkillId": "fixture_s5", "iconRuid": "unchanged",
            "parametersJson": '{"echoBp":1500,"echoDelaySec":0.15}'}}
        original = copy.deepcopy(target)
        changed = patched_row(target, {"name": "timing", "parameters": {"echoDelaySec": .2}})
        self.assertEqual(target, original)
        self.assertEqual(changed["stageSkillId"], "fixture_s5")
        self.assertEqual(changed["iconRuid"], "unchanged")
        self.assertEqual(json.loads(changed["parametersJson"]), {"echoBp": 1500, "echoDelaySec": .2})
        with self.assertRaises(ValueError):
            patched_row(target, {"name": "invalid", "parameters": {"inventedDamage": 100}})
        with self.assertRaises(ValueError):
            patched_row(target, {"name": "invalid", "cells": {"stageSkillId": "replacement"}})

    def test_selection_uses_only_development_and_ties_keep_existing(self):
        rows = [{"name": "unchanged", "score": 2.}, {"name": "candidate", "score": 4.}]
        self.assertEqual(select_development(rows, 3.)["name"], "unchanged")
        self.assertEqual(select_development(rows, 4.)["name"], "candidate")
        with self.assertRaises(ValueError):
            select_development([{"name": "invalid", "score": None}], 3.)


if __name__ == "__main__":
    unittest.main()
