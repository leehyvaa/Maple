"""Level-up offers include MonsterSkillData skills; the policy must resolve them like the product.

SkillDefinitionCatalogLogic registers every MonsterSkillData row as a definition with the alias
MONSTER_<monsterId> and no requirements. Before this mirror the planner returned no definition,
so every monster-skill offer stalled the account on SKILL_REPLACEMENT_POLICY_REQUIRED.
"""
from __future__ import annotations

import unittest

from tools.msw.balance.player_policies import _replacement_slot, _skill_definition


class FakeSnapshot:
    def __init__(self, **tables):
        self.tables = tables

    def rows(self, name):
        if name not in self.tables:
            raise KeyError(name)
        return self.tables[name]

    def value(self, table, key_column, key, column):
        for row in self.rows(table):
            if row.get(key_column) == key:
                return row[column]
        raise KeyError(key)


def _snapshot() -> FakeSnapshot:
    return FakeSnapshot(
        SkillCatalogData=[{"skillId": "skill_power_strike", "legacyAlias": "", "kind": "ACTIVE",
                           "grade": "COMMON", "enabled": "true", "requirementsJson": ""}],
        MonsterSkillData=[{"skillId": "skill_monster_mon_slime", "monsterId": "mon_slime",
                           "kind": "PASSIVE", "grade": "COMMON"},
                          {"skillId": "skill_monster_mon_stone_golem", "monsterId": "mon_stone_golem",
                           "kind": "ACTIVE", "grade": "RARE"}],
        SkillSlotUnlockData=[{"minPromotion": "0", "slotCount": "1", "activeAllowed": "true",
                              "topAllowed": "false", "enabled": "true"}],
        SkillSystemRuleData=[{"ruleId": "MAX_EQUIPPED_ACTIVE", "numberValue": "3"},
                             {"ruleId": "MAX_EQUIPPED_TOP", "numberValue": "1"}],
    )


class MonsterSkillDefinitionTests(unittest.TestCase):
    def test_catalog_skill_still_resolves_first(self) -> None:
        self.assertEqual(_skill_definition(_snapshot(), "skill_power_strike")["skillId"], "skill_power_strike")

    def test_monster_skill_resolves_by_id_and_alias(self) -> None:
        snapshot = _snapshot()
        by_id = _skill_definition(snapshot, "skill_monster_mon_stone_golem")
        by_alias = _skill_definition(snapshot, "MONSTER_mon_stone_golem")
        self.assertEqual(by_id, by_alias)
        self.assertEqual((by_id["kind"], by_id["grade"], by_id["requirementsJson"]), ("ACTIVE", "RARE", ""))
        self.assertIsNone(_skill_definition(snapshot, "skill_monster_unknown"))

    def test_monster_skill_offer_gets_an_empty_unlocked_slot(self) -> None:
        character = {"characterId": "c1", "promotion": 0, "skillSlots": {"slot1": ""}}
        slot = _replacement_slot(_snapshot(), character, "skill_monster_mon_stone_golem", {}, None)
        self.assertEqual(slot, "slot1")


if __name__ == "__main__":
    unittest.main()
