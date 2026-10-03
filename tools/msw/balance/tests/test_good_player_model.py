from __future__ import annotations

import unittest

from tools.msw.balance.good_player_model import (
    _advance_skill_state,
    _advance_expedition_account_progression,
    _apply_expected_character_xp,
    _apply_level_stat_points,
    _choose_dungeon,
    _choose_material_farm_dungeon,
    _apply_monthly_daily_grant,
    _expected_dungeon_loot_projection,
    _expected_equipment_power,
    _equipment_rows,
    _equipment_slot_level_score,
    _expected_run_xp,
    _expected_slot_skill_power,
    _expected_target_mana_resources,
    _game_day_index,
    _infer_repeat_battle_count,
    _initial_power_context,
    _monthly_pass_terms,
    _power_score_table,
    _promotion_completes_before_day_end,
    _session_has_energy,
    _session_start_minute,
    _trace_role_kills,
    estimate_safe_xp,
)


class FakeSnapshot:
    def __init__(self, **tables):
        self.tables = tables

    def rows(self, name):
        return self.tables.get(name, [])


class GoodPlayerModelTests(unittest.TestCase):
    def test_safe_xp_uses_pre_retention_resources_and_preserves_non_retention_component(self) -> None:
        terminal = {
            "expPerCharacter": 41,
            "xpCargoSources": {
                "retainedBp": 3000,
                "walletRewards": {},
                "manaSettlement": {"rows": [{"resourceId": "low_mana_stone", "quantity": 3}]},
                "items": [{"kind": "EQUIPMENT", "itemLevel": 1, "quantity": 1}],
                "preRetentionRecoveredResources": {"low_mana_stone": 11, "mid_mana_stone": 3, "high_mana_stone": 1},
                "preRetentionRecoveredItems": [{"kind": "EQUIPMENT", "itemLevel": 2, "quantity": 1}],
            },
        }
        result = estimate_safe_xp(terminal, resource_weights={"low_mana_stone": 7, "mid_mana_stone": 10,
                                                               "high_mana_stone": 15},
                                  equipment_exp=[30, 45], grade_exp={"LOW": 60})
        # Post-retention source component = 3*7 + Lv1 equipment 30 = 51,
        # which exceeds the supplied synthetic total, so residual is conservatively zero.
        self.assertEqual(result["non_retention_component"], 0)
        self.assertEqual(result["full_retention_resource_item_xp"], 167)
        self.assertEqual(result["safe_exit_xp"], 167)

    def test_ungraded_skill_stone_matches_current_product_low_grade_fallback(self) -> None:
        terminal = {
            "expPerCharacter": 7,
            "xpCargoSources": {
                "retainedBp": 3000,
                "walletRewards": {},
                "manaSettlement": {"rows": [{"resourceId": "low_mana_stone", "quantity": 1}]},
                "items": [],
                "preRetentionRecoveredResources": {"low_mana_stone": 1},
                "preRetentionRecoveredItems": [{"kind": "SKILL_STONE", "grade": "", "quantity": 1}],
            },
        }
        result = estimate_safe_xp(terminal, resource_weights={"low_mana_stone": 7},
                                  equipment_exp=[30], grade_exp={"": 60, "LOW": 60})
        self.assertEqual(result["safe_exit_xp"], 67)
        self.assertEqual(result["ungraded_skill_stones"], 1)

    def test_safe_xp_separates_monster_skill_stones_from_other_skill_rewards(self) -> None:
        terminal = {
            "expPerCharacter": 0,
            "xpCargoSources": {
                "retainedBp": 3000,
                "walletRewards": {}, "manaSettlement": {"rows": []}, "items": [],
                "preRetentionRecoveredResources": {},
                "preRetentionRecoveredItems": [
                    {"kind": "SKILL_STONE", "skillId": "skill_monster_mon_slime", "quantity": 1},
                    {"kind": "SKILL_STONE", "skillId": "skill_weakening_mark", "quantity": 2},
                ],
            },
        }
        result = estimate_safe_xp(terminal, resource_weights={"low_mana_stone": 7},
                                  equipment_exp=[30], grade_exp={"": 60, "LOW": 60})
        self.assertEqual(result["pre_retention_monster_skill_stone_xp"], 60)
        self.assertEqual(result["pre_retention_non_monster_skill_stone_xp"], 120)
        self.assertEqual(result["pre_retention_skill_stone_xp"], 180)

    def test_dungeon_loot_projection_uses_target_pool_grade_gates_and_observed_kill_budget(self) -> None:
        snapshot = FakeSnapshot(
            DungeonMonsterPoolData=[
                {"dungeonId": "D2", "monsterId": "A", "monsterRole": "NORMAL", "weight": "100"},
                {"dungeonId": "D2", "monsterId": "B", "monsterRole": "NORMAL", "weight": "100"},
                {"dungeonId": "D2", "monsterId": "E", "monsterRole": "ELITE", "weight": "100"},
            ],
            MonsterDropData=[
                {"monsterId": "A", "dropContext": "BASE", "itemTemplateId": "MAT_RUINS_ESSENCE",
                 "itemKind": "MATERIAL", "chanceBp": "10000", "minQuantity": "1", "maxQuantity": "1", "minGradeOrder": "1"},
                {"monsterId": "A", "dropContext": "BASE", "itemTemplateId": "MAT_RUINS_ESSENCE_MID",
                 "itemKind": "MATERIAL", "chanceBp": "10000", "minQuantity": "1", "maxQuantity": "1", "minGradeOrder": "2"},
                {"monsterId": "A", "dropContext": "BASE", "itemTemplateId": "skill_stone.skill_monster_A",
                 "itemKind": "SKILL_STONE", "chanceBp": "10000", "minQuantity": "1", "maxQuantity": "1", "minGradeOrder": "1"},
                {"monsterId": "B", "dropContext": "BASE", "itemTemplateId": "MAT_RUINS_ESSENCE",
                 "itemKind": "MATERIAL", "chanceBp": "5000", "minQuantity": "1", "maxQuantity": "3", "minGradeOrder": "1"},
                {"monsterId": "B", "dropContext": "BASE", "itemTemplateId": "MAT_RUINS_ESSENCE_UP",
                 "itemKind": "MATERIAL", "chanceBp": "10000", "minQuantity": "9", "maxQuantity": "9", "minGradeOrder": "3"},
                {"monsterId": "E", "dropContext": "BASE", "itemTemplateId": "MAT_RUINS_ESSENCE",
                 "itemKind": "MATERIAL", "chanceBp": "10000", "minQuantity": "2", "maxQuantity": "2", "minGradeOrder": "1"},
                {"monsterId": "E", "dropContext": "BASE", "itemTemplateId": "MAT_RUINS_ESSENCE_MID",
                 "itemKind": "MATERIAL", "chanceBp": "10000", "minQuantity": "2", "maxQuantity": "2", "minGradeOrder": "2"},
                {"monsterId": "E", "dropContext": "BASE", "itemTemplateId": "skill_stone.skill_monster_E",
                 "itemKind": "SKILL_STONE", "chanceBp": "5000", "minQuantity": "1", "maxQuantity": "1", "minGradeOrder": "1"},
            ],
        )
        result = _expected_dungeon_loot_projection(
            snapshot, {"dungeon_id": "D2", "grade_order": 2},
            observed_reward_eligible_kills=4, observed_monster_battles=2,
            observed_role_kills={"NORMAL": 3, "ELITE": 1, "BOSS": 0}, grade_exp={"": 60},
        )
        self.assertAlmostEqual(result["source_kills"], 4.0)
        self.assertAlmostEqual(result["kills_per_battle"], 2.0)
        self.assertAlmostEqual(result["expected_materials"]["MAT_RUINS_ESSENCE"], 5.0)
        self.assertAlmostEqual(result["expected_materials"]["MAT_RUINS_ESSENCE_MID"], 3.5)
        self.assertNotIn("MAT_RUINS_ESSENCE_UP", result["expected_materials"])
        self.assertAlmostEqual(result["expected_skill_stone_xp"], 120.0)

    def test_dungeon_loot_projection_never_invents_kills_without_observed_battles(self) -> None:
        snapshot = FakeSnapshot(
            DungeonMonsterPoolData=[
                {"dungeonId": "D1", "monsterId": "A", "monsterRole": "NORMAL", "weight": "100"},
            ],
            MonsterDropData=[
                {"monsterId": "A", "dropContext": "BASE", "itemTemplateId": "MAT_FOREST_ESSENCE",
                 "itemKind": "MATERIAL", "chanceBp": "10000", "minQuantity": "99", "maxQuantity": "99", "minGradeOrder": "1"},
            ],
        )
        result = _expected_dungeon_loot_projection(
            snapshot, {"dungeon_id": "D1", "grade_order": 1},
            observed_reward_eligible_kills=4, observed_monster_battles=0,
            observed_role_kills={"NORMAL": 4}, grade_exp={"": 60},
        )
        self.assertEqual(result["source_kills"], 0.0)
        self.assertEqual(result["expected_materials"], {})

    def test_reference_trace_classifies_elite_minions_by_actual_dungeon_pool_identity(self) -> None:
        snapshot = FakeSnapshot(DungeonMonsterPoolData=[
            {"dungeonId": "D1", "monsterId": "normal_a", "monsterRole": "NORMAL", "weight": "100"},
            {"dungeonId": "D1", "monsterId": "elite_a", "monsterRole": "ELITE", "weight": "35"},
        ])
        terminal = {"battleTrace": [
            {"isPlayerParty": True, "encounterKind": "ELITE",
             "defeatedMonsterIds": ["elite_a", "normal_a", "normal_a"]},
            {"isPlayerParty": False, "encounterKind": "ELITE", "defeatedMonsterIds": ["elite_a"]},
        ]}
        self.assertEqual(_trace_role_kills(terminal, snapshot, "D1"),
                         {"NORMAL": 2, "ELITE": 1, "BOSS": 0})

    def test_repeat_battle_count_uses_actual_player_replay_kill_groups(self) -> None:
        terminal = {
            "playerMonsterBattleWins": 3,
            "playerMonsterKills": 11,
            "playerRepeatMonsterKills": 3,
            "battleTrace": [
                {"isPlayerParty": True, "winner": "PARTY", "defeatedMonsterIds": ["a"] * 4},
                {"isPlayerParty": True, "winner": "PARTY", "defeatedMonsterIds": ["b"] * 4},
                {"isPlayerParty": True, "winner": "PARTY", "defeatedMonsterIds": ["c"] * 3},
                {"isPlayerParty": False, "winner": "PARTY", "defeatedMonsterIds": ["x"] * 3},
            ],
        }
        self.assertEqual(_infer_repeat_battle_count(terminal), 1.0)

    def test_target_mana_projection_uses_authored_battle_split_and_monster_grade_up(self) -> None:
        common_rules = [
            {"ruleId": "MANUAL_BP_FULL", "value": "10000"},
            {"ruleId": "MANUAL_MIN_REWARD_UNITS", "value": "1"},
            {"ruleId": "MANUAL_ITEM_REWARD_UNITS_PER_ELIGIBLE_NODE", "value": "10"},
            {"ruleId": "MANUAL_ITEM_BATTLE_LOW_MANA_WEIGHT_BP", "value": "7000"},
            {"ruleId": "MANUAL_ITEM_BATTLE_MID_MANA_WEIGHT_BP", "value": "2500"},
            {"ruleId": "MANUAL_ITEM_BATTLE_HIGH_MANA_WEIGHT_BP", "value": "500"},
            {"ruleId": "MANUAL_MONSTER_REPEAT_REWARD_BP", "value": "5000"},
            {"ruleId": "MANA_STONE_GRADE_UP_DROP_CHANCE_BP", "value": "400"},
        ]
        snapshot = FakeSnapshot(
            ExplorationNumericRuleData=common_rules,
            DungeonMonsterPoolData=[
                {"dungeonId": "LOW", "monsterId": "low_mon", "monsterRole": "NORMAL", "weight": "100"},
                {"dungeonId": "MID", "monsterId": "mid_mon", "monsterRole": "NORMAL", "weight": "100"},
            ],
            MonsterFullData=[
                {"monsterId": "low_mon", "sourceGradeOrder": "1"},
                {"monsterId": "mid_mon", "sourceGradeOrder": "2"},
            ],
        )
        kwargs = {
            "observed_full_reward_battles": 2.0,
            "observed_repeat_battles": 1.0,
            "observed_reward_eligible_kills": 8.0,
            "observed_role_kills": {"NORMAL": 11, "ELITE": 0, "BOSS": 0},
        }
        low = _expected_target_mana_resources(snapshot, {"dungeon_id": "LOW"}, **kwargs)
        mid = _expected_target_mana_resources(snapshot, {"dungeon_id": "MID"}, **kwargs)
        # Two full bundles (7/2/1) plus one repeat bundle (4/1/0).
        self.assertAlmostEqual(low["low_mana_stone"], 18.0)
        self.assertAlmostEqual(low["high_mana_stone"], 2.0)
        self.assertAlmostEqual(low["mid_mana_stone"], 5.0 + 8 * 0.04)
        self.assertAlmostEqual(mid["mid_mana_stone"], 5.0)
        self.assertAlmostEqual(mid["high_mana_stone"], 2.0 + 8 * 0.04)

    def test_monthly_pass_terms_daily_grant_and_expiry_match_authored_rules(self) -> None:
        snapshot = FakeSnapshot(
            CommerceRuleData=[
                {"ruleId": "MONTHLY_DAILY_CRYSTAL_QUANTITY", "integerValue": "2"},
                {"ruleId": "MONTHLY_MESO_MULTIPLIER_BP", "integerValue": "15000"},
            ],
            ShopProductData=[
                {"productId": "CASH_MONTHLY_PASS", "grantKind": "MONTHLY",
                 "grantDurationMs": str(30 * 86_400_000), "enabled": "true"},
            ],
        )
        terms = _monthly_pass_terms(snapshot)
        self.assertEqual(terms, {
            "duration_ms": 30 * 86_400_000,
            "daily_crystals": 2,
            "meso_multiplier_bp": 15000,
        })
        start = 10 * 86_400_000
        expiry = start + terms["duration_ms"]
        balance, last_day, granted = _apply_monthly_daily_grant(20, start, expiry, -1, 2)
        self.assertEqual((balance, granted), (22, 2))
        same_balance, same_day, same_grant = _apply_monthly_daily_grant(
            balance, start + 60_000, expiry, last_day, 2)
        self.assertEqual((same_balance, same_day, same_grant), (22, last_day, 0))
        next_balance, next_day, next_grant = _apply_monthly_daily_grant(
            balance, start + 86_400_000, expiry, last_day, 2)
        self.assertEqual((next_balance, next_grant), (24, 2))
        self.assertGreater(next_day, last_day)
        expired_balance, expired_day, expired_grant = _apply_monthly_daily_grant(
            next_balance, expiry, expiry, next_day, 2)
        self.assertEqual((expired_balance, expired_day, expired_grant), (24, next_day, 0))
        self.assertEqual(_game_day_index(start + 86_400_000), _game_day_index(start) + 1)

    def test_expected_run_xp_uses_observed_failure_sample_directly(self) -> None:
        self.assertAlmostEqual(_expected_run_xp(300, 20, 0.8), 244.0)
        self.assertNotAlmostEqual(_expected_run_xp(300, 20, 0.8), 300 * (0.8 + 0.2 * (20 / 100)))

    def test_xp_at_promotion_level_cap_is_discarded_and_next_tier_continues(self) -> None:
        curve = {level: (0 if level == 20 else 100) for level in range(1, 21)}
        level, exp, overflow, gained = _apply_expected_character_xp(10, 0.0, 0.0, 0, 9999.0, curve, {0: 10, 1: 20})
        self.assertEqual((level, exp, overflow, gained), (10, 0.0, 0.0, []))
        level, exp, overflow, gained = _apply_expected_character_xp(10, 0.0, 0.0, 1, 250.0, curve, {0: 10, 1: 20})
        self.assertEqual((level, exp, overflow, gained), (12, 50.0, 0.0, [11, 12]))

    def test_slot_skill_expected_state_preserves_probability_mass_and_unlock_boundary(self) -> None:
        snapshot = FakeSnapshot(
            SkillSlotUnlockData=[{"minPromotion": "0", "slotCount": "1", "enabled": "true"}],
            SkillGradeRollData=[{"promotion": "0", "sortOrder": "1", "grade": "LOW", "enabled": "true"}],
            SkillPowerScoreData=[{"sourceKind": "SLOT_GRADE", "sourceKey": "LOW", "powerScore": "10"}],
            LevelGrowthData=[{"level": "2", "generalSkillChance": "50"}],
        )
        result = _advance_skill_state(snapshot, {(0, (0, 0, 0, 0, 0)): 1.0}, 0, 2)
        self.assertAlmostEqual(sum(result.values()), 1.0)
        self.assertAlmostEqual(_expected_slot_skill_power(result), 5.0)
        self.assertTrue(all(slots[1:] == (0, 0, 0, 0) for (_fail, slots) in result))

    def test_login_duration_is_ignored_for_session_start(self) -> None:
        short = {"login_windows": [{"start_minute": 540, "duration_minutes": 1}]}
        long = {"login_windows": [{"start_minute": 540, "duration_minutes": 180}]}
        self.assertEqual(_session_start_minute(short), 540)
        self.assertEqual(_session_start_minute(long), 540)

    def test_session_spends_energy_until_below_cost(self) -> None:
        energy = 35.0
        runs = 0
        while _session_has_energy(energy, 10):
            energy -= 10
            runs += 1
        self.assertEqual(runs, 3)
        self.assertEqual(energy, 5.0)

    def test_expedition_level_plus100_energy_is_available_same_session(self) -> None:
        energy = 10.0
        self.assertTrue(_session_has_energy(energy, 10))
        energy -= 10
        level, xp, granted = _advance_expedition_account_progression(1, 90, award=10, step=100)
        energy += granted
        self.assertEqual((level, xp, granted), (2, 0, 100))
        self.assertTrue(_session_has_energy(energy, 10))

    def test_potential_cap_limits_level_stat_gain(self) -> None:
        members = [
            {"ability": 69, "potential": 70},
            {"ability": 70, "potential": 70},
            {"ability": 40, "potential": 75},
        ]
        gained = _apply_level_stat_points(members, 1)
        self.assertEqual(gained, 3)
        self.assertEqual([row["ability"] for row in members], [70, 70, 42])

    def test_expected_equipment_power_is_monotonic_with_additional_better_drops(self) -> None:
        context = {
            "initial_slots": {"ARMOR": [10.0], "ACCESSORY": [10.0]},
            "weapons": [{"character_id": "c1", "family": "SWORD", "power": 10.0}],
        }
        before = _expected_equipment_power(context, {})
        after = _expected_equipment_power(context, {
            ("ARMOR", "OTHER", 20.0): 1.0,
            ("ACCESSORY", "OTHER", 30.0): 1.0,
            ("WEAPON", "SWORD", 40.0): 1.0,
        })
        self.assertGreaterEqual(after, before)

    def test_initial_power_uses_product_matching_units_not_saved_item_cache(self) -> None:
        # CharacterDataSupportLogic: statSum x STAT_POINT + UNIQUE_LEVEL:<level> + slot-level equipment score.
        snapshot = FakeSnapshot(SkillPowerScoreData=[
            {"sourceKind": "STAT_POINT", "sourceKey": "ANY", "powerScore": "7", "enabled": "true"},
            {"sourceKind": "UNIQUE_LEVEL", "sourceKey": "1", "powerScore": "20", "enabled": "true"},
            {"sourceKind": "UNIQUE_LEVEL", "sourceKey": "2", "powerScore": "40", "enabled": "true"},
            {"sourceKind": "EQUIPMENT_WEAPON_LEVEL", "sourceKey": "1", "powerScore": "73", "enabled": "true"},
            {"sourceKind": "EQUIPMENT_ARMOR_LEVEL", "sourceKey": "1", "powerScore": "27", "enabled": "true"},
            {"sourceKind": "EQUIPMENT_ACCESSORY_LEVEL", "sourceKey": "2", "powerScore": "10", "enabled": "true"},
        ])
        state = {
            "characters": {"characters": [
                {"characterId": "a", "stats": {"str": 10, "agi": 5}, "uniqueSkillId": "u", "uniqueSkillLevel": 2},
                {"characterId": "b", "stats": {"int": 3}, "uniqueSkillId": ""},
            ]},
            "inventory": {
                "equippedByCharacter": {"a": {"weapon": "w", "armor": "r", "accessory": "c"}, "schemaVersion": 1},
                "items": {
                    # Saved powerScore caches are stale on purpose; the product never reads them.
                    "w": {"templateId": "wp_rust_sword", "slot": "WEAPON", "equipmentLevel": 1, "powerScore": 27},
                    "r": {"templateId": "ar_mail", "slot": "ARMOR", "equipmentLevel": 1, "powerScore": 26},
                    "c": {"templateId": "ac_pouch", "slot": "ACCESSORY", "equipmentLevel": 2, "powerScore": 25},
                },
            },
        }
        context = _initial_power_context(state, _power_score_table(snapshot))
        self.assertEqual(context["stat_point_score"], 7)
        self.assertEqual(context["base_stat_power"], (15 + 3) * 7)
        self.assertEqual(context["unique_power"], 40)
        self.assertEqual(context["weapons"][0]["power"], 73.0)
        self.assertEqual(context["weapons"][0]["family"], "SWORD")
        self.assertEqual(context["initial_slots"], {"ARMOR": [27.0, 0.0], "ACCESSORY": [10.0, 0.0]})

    def test_equipment_drop_rows_use_slot_level_score(self) -> None:
        snapshot = FakeSnapshot(
            SkillPowerScoreData=[
                {"sourceKind": "EQUIPMENT_ARMOR_LEVEL", "sourceKey": "3", "powerScore": "39", "enabled": "true"},
            ],
            EquipmentCatalogData=[
                {"templateId": "ar_x", "slot": "armor", "level": "3", "powerScore": "999", "enabled": "true"},
            ],
        )
        self.assertEqual(_equipment_rows(snapshot)[0]["power"], 39.0)
        table = _power_score_table(snapshot)
        self.assertEqual(_equipment_slot_level_score(table, "ARMOR", 3), 39)
        self.assertEqual(_equipment_slot_level_score(table, "ARMOR", 11), 0)
        self.assertEqual(_equipment_slot_level_score(table, "RING", 3), 0)

    def test_recommended_power_selects_highest_eligible_dungeon(self) -> None:
        dungeons = [
            {"dungeon_id": "LOW", "recommended_power": 100},
            {"dungeon_id": "MID", "recommended_power": 200},
            {"dungeon_id": "UP", "recommended_power": 300},
        ]
        self.assertEqual(_choose_dungeon(dungeons, 250)["dungeon_id"], "MID")

    def test_material_deficit_detours_to_highest_accessible_matching_theme_grade(self) -> None:
        dungeons = [
            {"dungeon_id": "FOREST_LOW", "theme": "FOREST", "grade_order": 1, "recommended_power": 100},
            {"dungeon_id": "FOREST_MID", "theme": "FOREST", "grade_order": 2, "recommended_power": 200},
            {"dungeon_id": "FOREST_UP", "theme": "FOREST", "grade_order": 3, "recommended_power": 300},
        ]
        job = {"costs": {"MAT_FOREST_ESSENCE_MID": 10}}
        chosen = _choose_material_farm_dungeon(
            dungeons, 250, {"MAT_FOREST_ESSENCE_MID": 0.0}, job, 3)
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen["dungeon_id"], "FOREST_MID")

    def test_promotion_wait_does_not_complete_before_authored_deadline(self) -> None:
        self.assertFalse(_promotion_completes_before_day_end(86_400_000, 86_400_000))
        self.assertTrue(_promotion_completes_before_day_end(86_399_999, 86_400_000))


if __name__ == "__main__":
    unittest.main()
