"""Policy-only fixtures are not game simulation outcomes."""
import copy
import unittest
from tools.msw.balance.investment_policy import plan_investment


class Catalog:
    def rows(self, name):
        return {
            "EngravingRuleData": [{"tier": f"T{i}", "rank": str(i), "enabled": "true"} for i in range(1, 10)],
            "EngravingOptionPoolData": [{"slot": "WEAPON", "optionType": "STAT_STR", "targetedScrollItemId": "str_scroll", "enabled": "true"},
                                       {"slot": "WEAPON", "optionType": "STAT_INT", "targetedScrollItemId": "int_scroll", "enabled": "true"}],
            "ShopProductData": [{"productId": "CASH_ENGRAVING_CHAOS", "enabled": "true", "currencyKey": "dimension_crystal", "price": "2"},
                                {"productId": "CASH_ENGRAVING_REFINE", "enabled": "true", "currencyKey": "dimension_crystal", "price": "1"}],
        }[name]

    def value(self, *args):
        return "10000"


def fixture():
    state = {"resources": {"gold": 0, "wallet": {"dimension_crystal": 10}},
             "inventory": {"dataVersion": 1, "stackables": {},
                 "equippedByCharacter": {"c1": {"weapon": "i1"}},
                 "items": {"i1": {"kind": "EQUIPMENT", "itemInstanceId": "i1", "equipmentLevel": 1,
                                    "slot": "WEAPON", "boundCharacterId": "c1", "engravingSockets": []}}}}
    profile = {"maintenance": {"auto_engrave": True, "auto_inherit": True},
               "engraving_targets": [{"character_id": "c1", "slot": "WEAPON", "socket_index": 1,
                                      "option_type": "STAT_STR", "min_tier": "T7", "protect_downgrade": True}]}
    return state, profile


class PolicyTests(unittest.TestCase):
    def test_purchases_are_finite_and_reserve_aware(self):
        state, profile = fixture()
        original = copy.deepcopy(state)
        self.assertEqual(plan_investment(Catalog(), state, profile)["actions"][0]["kind"], "PURCHASE_SHOP")
        profile["purchase_policy"] = {"reserve_crystals": 9}
        result = plan_investment(Catalog(), state, profile)
        self.assertFalse(result["actions"])
        self.assertEqual(result["delays"][0]["reason"], "FINITE_CRYSTAL_BUDGET_OR_RESERVE")
        self.assertEqual(state, original)

    def test_protection_needs_actual_meso(self):
        state, profile = fixture()
        state["inventory"]["items"]["i1"]["engravingSockets"] = [{"socketIndex": 1, "occupied": True, "optionType": "STAT_STR", "tier": "T2"}]
        result = plan_investment(Catalog(), state, profile)
        self.assertFalse(result["actions"])
        self.assertEqual(result["delays"][0]["reason"], "PROTECTED_REFINE_GOLD_LOW")

    def test_candidate_downgrade_not_accepted(self):
        state, profile = fixture()
        state["inventory"]["pendingEngravingChoice"] = {"token": "test", "itemInstanceId": "i1", "socketIndex": 1,
            "previousSocket": {"optionType": "STAT_STR", "tier": "T7"}, "candidateSocket": {"optionType": "STAT_STR", "tier": "T1"}}
        result = plan_investment(Catalog(), state, profile)
        self.assertEqual(result["actions"][0]["params"]["choice"], "KEEP_PREVIOUS")

    def test_same_slot_other_character_goal_not_used(self):
        state, profile = fixture()
        profile["engraving_targets"].insert(0, {"character_id": "c2", "slot": "WEAPON", "socket_index": 1, "option_type": "STAT_INT", "min_tier": "T7"})
        state["inventory"]["pendingEngravingChoice"] = {"token": "test", "itemInstanceId": "i1", "socketIndex": 1,
            "previousSocket": {}, "candidateSocket": {"optionType": "STAT_STR", "tier": "T1"}}
        result = plan_investment(Catalog(), state, profile)
        self.assertEqual(result["actions"][0]["params"]["choice"], "APPLY_CANDIDATE")

    def test_completed_build_does_not_spend(self):
        state, profile = fixture()
        state["inventory"]["items"]["i1"]["engravingSockets"] = [{"socketIndex": 1, "occupied": True, "optionType": "STAT_STR", "tier": "T9"}]
        self.assertFalse(plan_investment(Catalog(), state, profile)["actions"])


if __name__ == "__main__":
    unittest.main()
