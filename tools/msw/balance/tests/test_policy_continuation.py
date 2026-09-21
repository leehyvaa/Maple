"""Continuation regressions for policy wiring over the frozen authored snapshot.

These tests verify planner decisions only. They do not treat fixture state as a
gameplay sample or replace the mLua applications that execute each action.
"""
from __future__ import annotations

import copy
import unittest
from pathlib import Path

from tools.msw.balance.catalog_snapshot import CatalogSnapshot
from tools.msw.balance.dungeon_policy import _active_promotion_characters
from tools.msw.balance.investment_policy import plan_investment
from tools.msw.balance.player_policies import _plan_owned_skill_acquisition, plan_maintenance


ROOT = Path(__file__).resolve().parents[4]
SNAPSHOT_ID = "327805e6ac4bfc6880ee0a4663e366b085dc5ce623b43d19102b654eba7aae62"


def character(character_id: str, *, level: int = 1, promotion: int = 0,
              slots: dict[str, str] | None = None, injury: str = "NONE") -> dict:
    return {
        "characterId": character_id,
        "templateId": "guardian_physical",
        "level": level,
        "promotion": promotion,
        "retired": False,
        "runLockId": "",
        "stats": {"str": 10, "agi": 10, "int": 10, "vit": 10, "sense": 10, "luck": 10},
        "skillSlots": slots or {"slot1": ""},
        "pendingLevelUps": {"count": 0, "offersById": {}},
        "injury": {"severity": injury, "healCompleteAtUtcMs": 0},
    }


def account_state(characters: list[dict], *, stackables: dict | None = None,
                  jobs: dict | None = None, gold: int = 100000) -> dict:
    return {
        "characters": {
            "schemaVersion": 1,
            "characterMeta": {"schemaVersion": 1, "rosterBaseCapacity": 15, "rosterExtraSlots": 0},
            "characters": copy.deepcopy(characters),
        },
        "inventory": {"dataVersion": 1, "items": {}, "stackables": dict(stackables or {}),
                      "equippedByCharacter": {}},
        "resources": {"gold": gold, "wallet": {}},
        "pending": {"lifecycle": {"schemaVersion": 4, "facilities": {"scout": 1, "clinic": 1},
                                  "jobs": copy.deepcopy(jobs or {})}},
    }


class PolicyContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = CatalogSnapshot(ROOT / "tools/msw/balance/runs/baseline_inputs")
        if cls.snapshot.snapshot_id != SNAPSHOT_ID:
            raise AssertionError("policy continuation tests require the frozen baseline snapshot")

    def test_owned_canonical_stone_precedes_fragment_exchange(self):
        state = account_state([character("c1")],
                              stackables={"skill_stone.skill_power_strike": 1,
                                          "skill_fragment_low": 99})
        action = _plan_owned_skill_acquisition(
            self.snapshot, state, {"skill_priority": ["skill_power_strike"]})
        self.assertIsNotNone(action)
        self.assertEqual(action.kind, "USE_SKILL_STONE")
        self.assertEqual(action.params["skill_id"], "skill_power_strike")
        self.assertEqual(action.params["replace_slot"], "slot1")

    def test_fragment_exchange_uses_authored_grade_cost_then_stone(self):
        state = account_state([character("c1")], stackables={"skill_fragment_low": 6})
        profile = {"skill_priority": ["skill_power_strike"]}
        exchange = _plan_owned_skill_acquisition(self.snapshot, state, profile)
        self.assertIsNotNone(exchange)
        self.assertEqual(exchange.kind, "EXCHANGE_SKILL_FRAGMENTS")
        self.assertEqual(exchange.params["grade"], "COMMON")
        self.assertEqual(exchange.resource_id, "skill_fragment_low")

        # Model only the observed post-transaction inventory shape; the real mutation belongs to mLua.
        state["inventory"]["stackables"] = {
            "skill_fragment_low": 0,
            "skill_stone.skill_power_strike": 1,
        }
        use = _plan_owned_skill_acquisition(self.snapshot, state, profile)
        self.assertIsNotNone(use)
        self.assertEqual(use.kind, "USE_SKILL_STONE")

    def test_skill_priority_never_replaces_a_higher_priority_skill(self):
        state = account_state(
            [character("c1", slots={"slot1": "skill_power_strike"})],
            stackables={"skill_stone.skill_guard": 1})
        action = _plan_owned_skill_acquisition(
            self.snapshot, state, {"skill_priority": ["skill_power_strike", "skill_guard"]})
        self.assertIsNone(action)

    def test_weapon_requirement_blocks_incompatible_owned_stone(self):
        state = account_state([character("c1")], stackables={"skill_stone.skill_arc_bolt": 1})
        action = _plan_owned_skill_acquisition(
            self.snapshot, state, {"skill_priority": ["skill_arc_bolt"]})
        self.assertIsNone(action)

    def test_nested_pending_lifecycle_jobs_are_seen_by_player_and_dungeon_policies(self):
        jobs = {"JOB_7": {"jobId": "JOB_7", "kind": "PROMOTE", "characterId": "c1",
                          "state": "READY", "completeAtUtcMs": 1}}
        state = account_state([character("c1", level=10), character("c2", level=10)], jobs=jobs)
        result = plan_maintenance(
            self.snapshot, state,
            {"growth_policy": "BALANCED", "maintenance": {"auto_promote": True, "auto_skill": False}}, 0)
        self.assertEqual(result["actions"][0]["kind"], "CLAIM_LIFECYCLE_JOB")
        self.assertEqual(result["actions"][0]["params"]["job_id"], "JOB_7")
        self.assertEqual(_active_promotion_characters(state), {"c1"})

    def test_running_lifecycle_job_requests_native_refresh_before_other_actions(self):
        jobs = {"JOB_8": {"jobId": "JOB_8", "kind": "PROMOTE", "characterId": "c1",
                          "state": "RUNNING", "completeAtUtcMs": 999999999999}}
        state = account_state([character("c1", level=10), character("c2", level=1)], jobs=jobs)
        result = plan_maintenance(
            self.snapshot, state,
            {"growth_policy": "BALANCED", "maintenance": {"auto_promote": True, "auto_skill": False}}, 0)
        self.assertEqual(result["actions"][0]["kind"], "GET_LIFECYCLE")

    def test_parallel_promotion_preserves_minimum_available_expedition_members(self):
        jobs = {"JOB_9": {"jobId": "JOB_9", "kind": "PROMOTE", "characterId": "c1",
                          "state": "RUNNING"}}
        materials = {name: 20 for name in (
            "MAT_FOREST_ESSENCE", "MAT_RUINS_ESSENCE", "MAT_SNOW_ESSENCE",
            "MAT_LAVA_ESSENCE", "MAT_UNDERWATER_ESSENCE")}
        four = account_state([character(f"c{i}", level=10, promotion=1) for i in range(1, 5)],
                             jobs=jobs, stackables=materials)
        profile = {"growth_policy": "BALANCED", "maintenance": {"auto_promote": True, "auto_skill": False},
                   "promotion_policy": {"mode": "PARALLEL", "min_available_for_expedition": 3}}
        held = plan_maintenance(self.snapshot, four, profile, 0)
        self.assertFalse(any(action["kind"] == "START_PROMOTION" for action in held["actions"]))
        self.assertTrue(any(delay["reason"] == "PROMOTION_EXPEDITION_RESERVE" for delay in held["delays"]))

        five = account_state([character(f"c{i}", level=10, promotion=1) for i in range(1, 6)],
                             jobs=jobs, stackables=materials)
        allowed = plan_maintenance(self.snapshot, five, profile, 0)
        self.assertTrue(any(action["kind"] == "START_PROMOTION" for action in allowed["actions"]))

    def test_auto_heal_and_scout_use_authored_available_actions(self):
        heal_state = account_state([character("c1", injury="HEAVY")])
        heal = plan_maintenance(
            self.snapshot, heal_state,
            {"growth_policy": "BALANCED", "maintenance": {"auto_promote": False, "auto_skill": False,
                                                               "auto_heal": True}}, 0)
        self.assertEqual(heal["actions"][0]["kind"], "START_HEAL")

        scout_state = account_state([character("c1")], stackables={"scout_ticket": 1})
        scout = plan_maintenance(
            self.snapshot, scout_state,
            {"growth_policy": "BALANCED", "maintenance": {"auto_promote": False, "auto_skill": False,
                                                               "auto_scout": True}}, 0)
        self.assertEqual(scout["actions"][0]["kind"], "START_SCOUT")

    def test_unbound_upgrade_uses_equip_item_even_when_slot_is_occupied(self):
        state = account_state([character("c1")])
        state["inventory"]["items"] = {
            "old": {"kind": "EQUIPMENT", "itemInstanceId": "old", "templateId": "old_armor",
                    "slot": "ARMOR", "equipmentLevel": 1, "boundCharacterId": "c1", "engravingSockets": []},
            "new": {"kind": "EQUIPMENT", "itemInstanceId": "new", "templateId": "new_armor",
                    "slot": "ARMOR", "equipmentLevel": 2, "boundCharacterId": "", "engravingSockets": []},
        }
        state["inventory"]["equippedByCharacter"] = {"c1": {"weapon": "", "armor": "old", "accessory": ""}}
        result = plan_maintenance(
            self.snapshot, state,
            {"growth_policy": "BALANCED", "maintenance": {"auto_promote": False, "auto_skill": False,
                                                               "auto_equip": True}}, 0)
        equipment = [action for action in result["actions"] if action["domain"] == "equipment"]
        self.assertEqual(equipment[0]["kind"], "EQUIP_ITEM")
        self.assertEqual(equipment[0]["params"]["item_instance_id"], "new")

    def test_inheritance_refuses_to_erase_unrelated_existing_socket(self):
        class EngravingSnapshot:
            def rows(self, name):
                return {
                    "EngravingRuleData": [{"tier": f"T{i}", "rank": str(i), "enabled": "true"}
                                           for i in range(1, 10)],
                    "EngravingOptionPoolData": [
                        {"slot": "WEAPON", "optionType": "STAT_STR", "targetedScrollItemId": "str_scroll", "enabled": "true"},
                    ],
                    "ShopProductData": [],
                }[name]

            def value(self, *args):
                return "10000"

        state = {"resources": {"gold": 10000, "wallet": {}},
                 "inventory": {"dataVersion": 1, "stackables": {},
                               "equippedByCharacter": {"c1": {"weapon": "dest"}},
                               "items": {
                                   "dest": {"kind": "EQUIPMENT", "itemInstanceId": "dest", "equipmentLevel": 2,
                                            "slot": "WEAPON", "boundCharacterId": "c1", "engravingSockets": [
                                                {"socketIndex": 1, "occupied": False},
                                                {"socketIndex": 2, "occupied": True, "optionType": "KEEP_ME", "tier": "T7"},
                                            ]},
                                   "source": {"kind": "EQUIPMENT", "itemInstanceId": "source", "equipmentLevel": 1,
                                              "slot": "WEAPON", "boundCharacterId": "", "engravingSockets": [
                                                  {"socketIndex": 1, "occupied": True, "optionType": "STAT_STR", "tier": "T7"},
                                                  {"socketIndex": 2, "occupied": False},
                                              ]},
                               }}}
        profile = {"maintenance": {"auto_inherit": True, "auto_engrave": False},
                   "engraving_targets": [{"character_id": "c1", "slot": "WEAPON", "socket_index": 1,
                                          "option_type": "STAT_STR", "min_tier": "T7"}]}
        result = plan_investment(EngravingSnapshot(), state, profile)
        self.assertFalse(any(action["kind"] == "INHERIT_ENGRAVING" for action in result["actions"]))


if __name__ == "__main__":
    unittest.main()
