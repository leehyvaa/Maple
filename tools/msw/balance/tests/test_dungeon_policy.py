from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.msw.balance.catalog_snapshot import CatalogSnapshot
from tools.msw.balance.dungeon_policy import choose_dungeon


class FakeSnapshot:
    def __init__(self, tables):
        self.tables = tables

    def rows(self, name):
        if name not in self.tables:
            raise KeyError(name)
        return copy.deepcopy(self.tables[name])


def fixture_snapshot() -> FakeSnapshot:
    return FakeSnapshot({
        "DungeonCatalogData": [
            {"dungeonId": "D1", "grade": "LOW", "gradeOrder": "1", "recommendedPower": "100", "themeId": "A", "enabled": "true"},
            {"dungeonId": "D2", "grade": "LOW", "gradeOrder": "1", "recommendedPower": "200", "themeId": "B", "enabled": "true"},
            {"dungeonId": "D3", "grade": "MID", "gradeOrder": "2", "recommendedPower": "300", "themeId": "C", "enabled": "true"},
        ],
        "LifecycleJobData": [
            {"ruleId": "PROMOTE_0", "jobKind": "PROMOTE", "promotion": "0",
             "cost1Id": "MAT_A", "cost1Amount": "3",
             "cost2Id": "MAT_HIDDEN", "cost2Amount": "2",
             "cost3Id": "MAT_DIM", "cost3Amount": "1",
             "cost4Id": "", "cost4Amount": "", "cost5Id": "", "cost5Amount": ""},
        ],
        "DungeonMonsterPoolData": [
            {"dungeonId": "D1", "monsterId": "m1"},
            {"dungeonId": "D3", "monsterId": "m1"},
        ],
        "DungeonHiddenBossPoolData": [{"dungeonId": "D2", "monsterId": "hidden"}],
        "DungeonDimensionalBossPoolData": [{"dungeonId": "D3", "monsterId": "dim"}],
        "MonsterDropData": [
            {"monsterId": "m1", "dropContext": "BASE", "itemTemplateId": "MAT_A", "minGradeOrder": "2"},
            {"monsterId": "hidden", "dropContext": "HIDDEN", "itemTemplateId": "MAT_HIDDEN", "minGradeOrder": "1"},
            {"monsterId": "dim", "dropContext": "BASE", "itemTemplateId": "MAT_DIM", "minGradeOrder": "2"},
        ],
    })


def state_with_materials(**amounts):
    return {
        "characters": {"characters": [
            {"characterId": "char-b", "level": 10, "promotion": 0,
             "pendingLevelUps": {"count": 0, "offersById": {}}},
            {"characterId": "char-a", "level": 10, "promotion": 0,
             "pendingLevelUps": {"count": 0, "offersById": {}}},
        ]},
        "inventory": {"stackables": dict(amounts)},
        "resources": {"wallet": {}, "gold": 0},
    }


def material_profile():
    return {"target_dungeon_id": "D1", "dungeon_policy": {"mode": "MATERIALS_THEN_FRONTIER"}}


class DungeonPolicyFixtureTests(unittest.TestCase):
    def test_fixed_mode_returns_exact_profile_target(self):
        result = choose_dungeon(fixture_snapshot(), {}, {"target_dungeon_id": "D2",
                                                         "dungeon_policy": {"mode": "FIXED"}}, [])
        self.assertEqual(result["dungeon_id"], "D2")
        self.assertEqual(result["reason"], "FIXED_PROFILE_TARGET")
        self.assertEqual(set(result), {"dungeon_id", "reason", "evidence", "details"})

    def test_material_join_enforces_grade_context_and_shared_one_character_scope(self):
        state = state_with_materials(MAT_A=0, MAT_HIDDEN=0, MAT_DIM=0)
        result = choose_dungeon(fixture_snapshot(), state, material_profile(), [])
        # D1 has m1 but MAT_A is authored minGradeOrder=2, so the exact source is D3.
        self.assertEqual(result["dungeon_id"], "D3")
        self.assertEqual(result["details"]["material_target"]["resource_id"], "MAT_A")
        self.assertEqual(result["details"]["selected_promotion_character_id"], "char-a")
        self.assertEqual(result["details"]["promotion_cost_scope"],
                         "ONE_PRIORITY_CHARACTER_NEXT_PROMOTION_SHARED_BALANCE_NO_MULTI_CHARACTER_SUM")
        self.assertEqual(result["evidence"]["selected_exact_joins"][0]["drop_context"], "BASE")

    def test_hidden_and_dimensional_pools_are_exact_sources(self):
        state = state_with_materials(MAT_A=3, MAT_HIDDEN=0, MAT_DIM=0)
        hidden = choose_dungeon(fixture_snapshot(), state, material_profile(), [])
        self.assertEqual(hidden["dungeon_id"], "D2")
        self.assertEqual(hidden["details"]["material_target"]["resource_id"], "MAT_HIDDEN")
        self.assertEqual(hidden["evidence"]["selected_exact_joins"][0]["pool_table"], "DungeonHiddenBossPoolData")

        dimensional = choose_dungeon(
            fixture_snapshot(), state, material_profile(),
            [{"dungeon_id": "D2", "cleared": True, "boss_cleared": True, "time_ms": 1}],
        )
        self.assertEqual(dimensional["dungeon_id"], "D3")
        self.assertEqual(dimensional["details"]["material_target"]["resource_id"], "MAT_DIM")
        self.assertEqual(dimensional["evidence"]["selected_exact_joins"][0]["pool_table"],
                         "DungeonDimensionalBossPoolData")

    def test_frontier_uses_only_observed_cleared_samples(self):
        state = state_with_materials(MAT_A=3, MAT_HIDDEN=2, MAT_DIM=1)
        history = [
            {"dungeon_id": "D1", "cleared": True, "boss_cleared": False, "time_ms": 1},
            {"dungeon_id": "D1", "cleared": True, "boss_cleared": False, "time_ms": 2},
            {"dungeon_id": "D1", "cleared": True, "boss_cleared": False, "time_ms": 3},
        ]
        result = choose_dungeon(fixture_snapshot(), state, material_profile(), history)
        self.assertEqual(result["dungeon_id"], "D2")
        self.assertEqual(result["reason"], "FRONTIER_ADVANCE_OBSERVED_CLEAR_RATE")

        unknown_clear = [
            {"dungeon_id": "D1", "cleared": None, "boss_cleared": True, "time_ms": index}
            for index in range(3)
        ]
        held = choose_dungeon(fixture_snapshot(), state, material_profile(), unknown_clear)
        self.assertEqual(held["dungeon_id"], "D1")
        self.assertEqual(held["evidence"]["current_stats"]["samples"], 0)
        self.assertEqual(held["evidence"]["current_stats"]["boss_clears"], 3)

    def test_frontier_retreats_after_two_consecutive_observed_failures(self):
        state = state_with_materials(MAT_A=3, MAT_HIDDEN=2, MAT_DIM=1)
        history = [
            {"dungeon_id": "D1", "cleared": True, "boss_cleared": True, "time_ms": 1},
            {"dungeon_id": "D1", "cleared": True, "boss_cleared": True, "time_ms": 2},
            {"dungeon_id": "D1", "cleared": True, "boss_cleared": True, "time_ms": 3},
            {"dungeon_id": "D2", "cleared": False, "boss_cleared": False, "time_ms": 4},
            {"dungeon_id": "D2", "cleared": False, "boss_cleared": False, "time_ms": 5},
        ]
        result = choose_dungeon(fixture_snapshot(), state, material_profile(), history)
        self.assertEqual(result["dungeon_id"], "D1")
        self.assertEqual(result["reason"], "FRONTIER_RETREAT_CONSECUTIVE_FAILURES")
        self.assertEqual(result["evidence"]["observed_trailing_failures"], 2)

    def test_missing_source_is_explicit_and_does_not_invent_item_prefix_mapping(self):
        snapshot = fixture_snapshot()
        snapshot.tables["LifecycleJobData"][0]["cost1Id"] = "MAT_UNKNOWN"
        state = state_with_materials(MAT_UNKNOWN=0, MAT_HIDDEN=2, MAT_DIM=1)
        result = choose_dungeon(snapshot, state, material_profile(), [])
        self.assertEqual(result["dungeon_id"], "D1")
        self.assertEqual(result["reason"], "PROMOTION_MATERIAL_SOURCE_UNRESOLVED")
        self.assertEqual(result["evidence"]["unresolved_resources"], ["MAT_UNKNOWN"])


class DungeonPolicyFixedCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = CatalogSnapshot(ROOT / "tools/msw/balance/runs/baseline_inputs")

    def _state(self, promotion: int) -> dict:
        return {
            "characters": {"characters": [{"characterId": "char-main", "level": 10,
                                               "promotion": promotion,
                                               "pendingLevelUps": {"count": 0, "offersById": {}}}]},
            "inventory": {"stackables": {}},
            "resources": {"wallet": {}, "gold": 0},
        }

    def _profile(self) -> dict:
        return {"target_dungeon_id": "DUN_LOW_FOREST",
                "dungeon_policy": {"mode": "MATERIALS_THEN_FRONTIER"}}

    def test_fixed_snapshot_round_robin_finds_all_five_exact_base_material_themes(self):
        self.assertEqual(self.snapshot.snapshot_id,
                         "327805e6ac4bfc6880ee0a4663e366b085dc5ce623b43d19102b654eba7aae62")
        expected = [
            ("MAT_FOREST_ESSENCE", "DUN_LOW_FOREST"),
            ("MAT_RUINS_ESSENCE", "DUN_LOW_RUINS"),
            ("MAT_SNOW_ESSENCE", "DUN_LOW_SNOW"),
            ("MAT_LAVA_ESSENCE", "DUN_LOW_LAVA"),
            ("MAT_UNDERWATER_ESSENCE", "DUN_LOW_UNDERWATER"),
        ]
        for index, (resource_id, dungeon_id) in enumerate(expected):
            history = [{"dungeon_id": prior_dungeon, "cleared": None,
                        "boss_cleared": None, "time_ms": offset}
                       for offset, (_, prior_dungeon) in enumerate(expected[:index])]
            result = choose_dungeon(self.snapshot, self._state(1), self._profile(), history)
            self.assertEqual(result["details"]["material_target"]["resource_id"], resource_id)
            self.assertEqual(result["dungeon_id"], dungeon_id)

    def test_fixed_snapshot_min_grade_moves_mid_and_upper_materials_to_authored_grades(self):
        mid = choose_dungeon(self.snapshot, self._state(2), self._profile(), [])
        self.assertEqual(mid["details"]["material_target"]["resource_id"], "MAT_FOREST_ESSENCE_MID")
        self.assertEqual(mid["dungeon_id"], "DUN_MID_FOREST")
        upper = choose_dungeon(self.snapshot, self._state(3), self._profile(), [])
        self.assertEqual(upper["details"]["material_target"]["resource_id"], "MAT_FOREST_ESSENCE_UP")
        self.assertEqual(upper["dungeon_id"], "DUN_UP_FOREST")


if __name__ == "__main__":
    unittest.main()
