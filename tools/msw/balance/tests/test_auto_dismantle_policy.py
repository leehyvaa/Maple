import unittest

from tools.msw.balance.player_policies import AUTO_DISMANTLE_FREE_SLOTS, _dismantle_actions


def item(item_id, power, **extra):
    return {"itemInstanceId": item_id, "kind": "EQUIPMENT", "decomposable": True, "locked": False,
            "powerScore": power, "equipmentLevel": 1, **extra}


def state(items, capacity=60):
    return {"inventory": {"capacity": capacity, "items": {"schemaVersion": 1, **{row["itemInstanceId"]: row for row in items}},
                          "equippedByCharacter": {"schemaVersion": 1, "c1": {"weapon": "worn", "armor": "", "accessory": ""}}}}


class AutoDismantlePolicyTests(unittest.TestCase):
    def test_no_action_while_enough_free_slots(self):
        self.assertEqual(_dismantle_actions(state([item(f"i{n}", n) for n in range(60 - AUTO_DISMANTLE_FREE_SLOTS)])), [])

    def test_dismantles_weakest_spare_items_down_to_free_slots(self):
        bag = [item("worn", 1), item("locked", 0, locked=True), item("bound", 0, decomposable=False),
               item("engraved", 0, engravings=[{"optionType": "STAT_STR", "tier": "T3"}]),
               item("keep", 0)] + [item(f"i{n}", 10 + n) for n in range(40)]
        actions = _dismantle_actions(state(bag), keep={"keep"})
        self.assertEqual(len(actions), len(bag) - (60 - AUTO_DISMANTLE_FREE_SLOTS))
        ids = [action.params["item_instance_id"] for action in actions]
        self.assertEqual(ids, [f"i{n}" for n in range(len(ids))])  # weakest first, protected items skipped
        self.assertTrue(all(action.kind == "DISMANTLE_EQUIPMENT" for action in actions))


if __name__ == "__main__":
    unittest.main()
