"""Build-goal regressions using synthetic observations, not player evidence."""
from __future__ import annotations

import copy
import itertools
import unittest

from tools.msw.balance.account_simulator import (
    _engraving_build_value, _mark_milestones, _skill_build_value,
)
from tools.msw.balance.scenario_schema import validate_scenario
from tools.msw.balance.tests.test_account_simulator import FakeSnapshot
from tools.msw.balance.tests.test_analysis_core import scenario


def skill_state():
    return {"characters": {"characters": [{
        "characterId": "C1", "promotion": 1,
        "skillSlots": {"slot1": "SKILL_A", "slot2": "SKILL_B"},
        "skillSlotMetadata": {
            "slot1": {"skillId": "SKILL_A", "masteryLevel": 4},
            "slot2": {"skillId": "SKILL_B", "masteryLevel": 2},
        },
    }]}}


def skill_target():
    return {"id": "skill-build", "kind": "SKILL_BUILD", "character_id": "C1",
            "skill_ids": [{"skill_id": "SKILL_A", "min_mastery": 4, "slot": "slot1"}]}


def engraving_state():
    return {"inventory": {
        "items": {"item-1": {
            "itemInstanceId": "item-1", "kind": "EQUIPMENT", "slot": "WEAPON",
            "engravingSockets": [
                {"socketIndex": 1, "optionType": "STAT_STR", "tier": "T9", "value": 5, "occupied": True},
                {"socketIndex": 2, "optionType": "STAT_STR", "tier": "T1", "value": 1, "occupied": True},
            ],
        }},
        "equippedByCharacter": {"C1": {"weapon": "item-1"}},
    }}


def engraving_target(options):
    return {"id": "engraving-build", "kind": "ENGRAVING_BUILD",
            "character_id": "C1", "slot": "WEAPON", "options": options}


def validated(target):
    config = scenario()
    config["targets"] = [target]
    return validate_scenario(config)["targets"][0]


class BuildTargetRegressionTests(unittest.TestCase):
    def test_schema_accepted_skill_object_records_achieved_milestone(self):
        state, target = skill_state(), validated(skill_target())
        before = copy.deepcopy(state)
        milestones = {target["id"]: None}
        _mark_milestones(FakeSnapshot(), state, [target], milestones, {}, 123)
        self.assertEqual(milestones[target["id"]], 123)
        self.assertEqual(state, before)

    def test_mixed_string_and_object_skill_requirements(self):
        target = skill_target()
        target["skill_ids"].append("SKILL_B")
        self.assertTrue(_skill_build_value(skill_state(), validated(target), FakeSnapshot()))

    def test_skill_objects_preserve_slot_mastery_and_global_constraints(self):
        variants = [
            {"skill_ids": [{"skill_id": "SKILL_A", "min_mastery": 5}]},
            {"skill_ids": [{"skill_id": "SKILL_A", "slot": "slot2"}]},
            {"skill_ids": [{"skill_id": "NOT_EQUIPPED"}]},
            {"mastery_level": 5},
            {"slot": "slot2"},
        ]
        for changes in variants:
            with self.subTest(changes=changes):
                self.assertFalse(_skill_build_value(
                    skill_state(), validated({**skill_target(), **changes}), FakeSnapshot()))

    def test_skill_object_does_not_bypass_slot_unlock_or_character_availability(self):
        for kind in ("locked_slot", "retired", "busy", "other_character"):
            state, target = skill_state(), skill_target()
            character = state["characters"]["characters"][0]
            if kind == "locked_slot":
                character["promotion"] = 0
                target["skill_ids"] = [{"skill_id": "SKILL_B", "slot": "slot2"}]
            elif kind == "retired":
                character["retired"] = True
            elif kind == "busy":
                character["runLockId"] = "synthetic-active-run"
            else:
                target["character_id"] = "C2"
            with self.subTest(kind=kind):
                self.assertFalse(_skill_build_value(state, validated(target), FakeSnapshot()))

    def test_legacy_string_skill_requirements_unchanged(self):
        target = {**skill_target(), "skill_ids": ["SKILL_A"], "mastery_level": 4, "slot": "slot1"}
        self.assertTrue(_skill_build_value(skill_state(), validated(target), FakeSnapshot()))
        target["mastery_level"] = 5
        self.assertFalse(_skill_build_value(skill_state(), validated(target), FakeSnapshot()))

    def test_engraving_matching_independent_of_requirement_and_socket_order(self):
        requirements = ["STAT_STR", {"optionType": "STAT_STR", "min_tier": "T9"}]
        for options in itertools.permutations(requirements):
            for reverse in (False, True):
                state = engraving_state()
                if reverse:
                    state["inventory"]["items"]["item-1"]["engravingSockets"].reverse()
                before = copy.deepcopy(state)
                target = validated(engraving_target(list(options)))
                milestones = {target["id"]: None}
                with self.subTest(options=options, reverse=reverse):
                    _mark_milestones(FakeSnapshot(), state, [target], milestones, {}, 456)
                    self.assertEqual(milestones[target["id"]], 456)
                    self.assertEqual(state, before)

    def test_engraving_matching_preserves_socket_index_and_value_constraints(self):
        for narrow in ({"optionType": "STAT_STR", "socket_index": 1},
                       {"optionType": "STAT_STR", "min_value": 5}):
            with self.subTest(narrow=narrow):
                self.assertTrue(_engraving_build_value(FakeSnapshot(), engraving_state(),
                    validated(engraving_target(["STAT_STR", narrow]))))

    def test_engraving_cannot_reuse_one_socket_for_two_requirements(self):
        for options in ([{"optionType": "STAT_STR", "min_tier": "T9"}] * 2,
                        [{"optionType": "STAT_STR", "socket_index": 1}] * 2,
                        ["STAT_STR"] * 3,
                        ["STAT_INT"],
                        [{"optionType": "STAT_STR", "min_value": 6}]):
            with self.subTest(options=options):
                self.assertFalse(_engraving_build_value(FakeSnapshot(), engraving_state(),
                    validated(engraving_target(options))))

    def test_engraving_three_overlapping_requirements_use_distinct_sockets(self):
        state = engraving_state()
        state["inventory"]["items"]["item-1"]["engravingSockets"].append(
            {"socketIndex": 3, "optionType": "STAT_STR", "tier": "T5", "value": 3, "occupied": True})
        options = ["STAT_STR", {"optionType": "STAT_STR", "min_tier": "T5"},
                   {"optionType": "STAT_STR", "socket_index": 1}]
        for order in itertools.permutations(options):
            with self.subTest(options=order):
                self.assertTrue(_engraving_build_value(FakeSnapshot(), state,
                    validated(engraving_target(list(order)))))


if __name__ == "__main__":
    unittest.main()
