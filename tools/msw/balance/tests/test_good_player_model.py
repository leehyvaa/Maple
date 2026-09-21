from __future__ import annotations

import unittest

from tools.msw.balance.good_player_model import estimate_safe_xp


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


if __name__ == "__main__":
    unittest.main()
