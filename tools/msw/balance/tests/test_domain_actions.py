"""Real authored application calls against the immutable host snapshot.

The finite starting crystal balance and monthly ownership are explicit scenario
conditions. No account rewards, equipment outcomes or payment callbacks are faked.
"""
from __future__ import annotations
import unittest
from pathlib import Path

from tools.msw.balance.runtime_adapter import RuntimeAdapter

SNAPSHOT = Path(__file__).resolve().parents[1] / "runs/baseline_inputs"


class ActualDomainActionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adapter = RuntimeAdapter(SNAPSHOT, {
            "start_utc_ms": 1789830000000,
            "runtime": {"max_commands": 192},
            "energy_exchange": {"enabled": True, "mode": "SCENARIO_RULE", "crystal_cost": 1,
                                "energy_gain": 100, "evidence": "EXPLICIT_TEST_SCENARIO"}})
        cls.handle = cls.adapter.create_account(29, {"initial_crystals": 200, "monthly_pass": True})

    def test_01_finite_initial_monthly_daily_and_offline_refresh(self):
        adapter, handle = self.adapter, self.handle
        state = adapter.export_state(handle)
        self.assertEqual(state["resources"]["wallet"]["dimension_crystal"], 202)
        self.assertEqual(state["profileApplication"], "SCENARIO_INITIAL_PROFILE_APPLIED")
        result = adapter.call_action(handle, "LOGIN", {}, 0)
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(adapter.export_state(handle)["resources"]["wallet"]["dimension_crystal"], 202)
        result = adapter.call_action(handle, "REFRESH_ENERGY", {}, 86400000)
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(adapter.export_state(handle)["resources"]["wallet"]["dimension_crystal"], 202)
        result = adapter.call_action(handle, "LOGIN", {}, 86400000)
        self.assertTrue(result.get("ok"), result)
        self.assertEqual(adapter.export_state(handle)["resources"]["wallet"]["dimension_crystal"], 204)

    def test_02_explicit_exchange_preserves_overflow(self):
        adapter, handle = self.adapter, self.handle
        before = adapter.export_state(handle)
        result = adapter.call_action(handle, "ENERGY_EXCHANGE", {"operation_id": "analysis-exchange-fixed"}, 86400000)
        self.assertTrue(result.get("ok"), result)
        after = adapter.export_state(handle)
        self.assertEqual(after["resources"]["wallet"]["dimension_crystal"], before["resources"]["wallet"]["dimension_crystal"] - 1)
        self.assertEqual(after["resources"]["energy"]["current"], before["resources"]["energy"]["current"] + 100)
        self.assertIn("SCENARIO", result.get("evidence", ""))
        duplicate = adapter.call_action(handle, "ENERGY_EXCHANGE", {"operation_id": "analysis-exchange-fixed"}, 86400000)
        self.assertTrue(duplicate.get("ok"), duplicate)
        self.assertEqual(adapter.export_state(handle)["resources"]["energy"]["current"], after["resources"]["energy"]["current"])

    def test_03_actual_shop_debits_finite_budget(self):
        adapter, handle = self.adapter, self.handle
        before = adapter.export_state(handle)
        result = adapter.call_action(handle, "PURCHASE_SHOP", {"product_id": "CASH_ENGRAVING_CHAOS", "quantity": 2,
                                                              "operation_id": "analysis-chaos-order"}, 86400000)
        self.assertTrue(result.get("ok"), result)
        after = adapter.export_state(handle)
        self.assertEqual(after["resources"]["wallet"]["dimension_crystal"], before["resources"]["wallet"]["dimension_crystal"] - 4)
        self.assertEqual(after["inventory"]["stackables"]["engraving_scroll_chaos"],
                         before["inventory"]["stackables"].get("engraving_scroll_chaos", 0) + 2)

    def test_04_actual_league_season_and_ticket_refill(self):
        result = self.adapter.call_action(self.handle, "GET_LEAGUE", {}, 86400000)
        self.assertTrue(result.get("ok"), result)
        state = self.adapter.export_state(self.handle)
        self.assertEqual(state["league"]["season"]["tierId"], "BRONZE")
        self.assertEqual(state["league"]["ticket"]["balance"], 5)

    def test_05_actual_engraving_roll_and_choice(self):
        adapter, handle = self.adapter, self.handle
        before = adapter.export_state(handle)
        items = before["inventory"]["items"]
        weapons = [item for item in items.values() if isinstance(item, dict)
                   and item.get("kind") == "EQUIPMENT" and str(item.get("slot", "")).upper() == "WEAPON"]
        self.assertTrue(weapons, "Actual account bootstrap must provide a weapon")
        selected = sorted(weapons, key=lambda item: item["itemInstanceId"])[0]
        item_id = selected["itemInstanceId"]
        prepared = adapter.call_action(handle, "PREPARE_CHAOS_ENGRAVING", {
            "item_instance_id": item_id, "socket_index": 1, "operation_id": "analysis-chaos-prepare"}, 86400000)
        self.assertTrue(prepared.get("ok"), prepared)
        pending = prepared["pendingChoice"]
        self.assertEqual(pending["itemInstanceId"], item_id)
        actual_tiers = {row["tier"] for row in adapter.snapshot.rows("EngravingRuleData")}
        self.assertIn(pending["candidateSocket"]["tier"], actual_tiers)
        self.assertEqual(adapter.export_state(handle)["inventory"]["stackables"]["engraving_scroll_chaos"],
                         before["inventory"]["stackables"]["engraving_scroll_chaos"] - 1)
        resolved = adapter.call_action(handle, "RESOLVE_CHAOS_ENGRAVING", {
            "token": pending["token"], "choice": "APPLY_CANDIDATE", "operation_id": "analysis-chaos-resolve"}, 86400000)
        self.assertTrue(resolved.get("ok"), resolved)
        after = adapter.export_state(handle)
        sockets = after["inventory"]["items"][item_id]["engravingSockets"]
        socket = sockets[0] if isinstance(sockets, list) else sockets.get("1", sockets.get(1))
        self.assertEqual(socket, pending["candidateSocket"])
        self.assertFalse(after["inventory"].get("pendingEngravingChoice"))

    def test_06_unaffordable_protected_refine_is_not_free(self):
        adapter, handle = self.adapter, self.handle
        before = adapter.export_state(handle)
        purchase = adapter.call_action(handle, "PURCHASE_SHOP", {
            "product_id": "CASH_ENGRAVING_REFINE", "quantity": 1, "operation_id": "analysis-refine-order"}, 86400000)
        self.assertTrue(purchase.get("ok"), purchase)
        state = adapter.export_state(handle)
        item = next(item for item in state["inventory"]["items"].values()
                    if isinstance(item, dict) and any(s.get("occupied") for s in item.get("engravingSockets", []) if isinstance(s, dict)))
        refused = adapter.call_action(handle, "REFINE_ENGRAVING", {
            "item_instance_id": item["itemInstanceId"], "socket_index": 1, "protect_downgrade": True,
            "operation_id": "analysis-refine-no-meso"}, 86400000)
        self.assertFalse(refused.get("ok"), refused)
        self.assertEqual(refused.get("code"), "GOLD_LOW")
        after = adapter.export_state(handle)
        self.assertEqual(after["resources"]["gold"], state["resources"]["gold"])
        self.assertEqual(after["inventory"]["items"][item["itemInstanceId"]], item)
        self.assertEqual(after["inventory"]["stackables"]["engraving_refine_stone"],
                         state["inventory"]["stackables"]["engraving_refine_stone"])


if __name__ == "__main__":
    unittest.main()
