"""Market transfer checks must compare actual amounts of the same resource.

All events, identities, and SQLite databases in these tests are synthetic.
The normal document importer and metric calculator run without a DB stub.
"""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_metrics import calculate
from analytics_store import import_documents, open_ready


def leg(identity, cause, direction, amount, resource="gold"):
    signed = amount if direction == "IN" else -amount
    return {
        "event_name": "economy_detail_committed", "event_version": 1,
        "event_id": identity, "source_authority": "SERVER_COMMITTED",
        "subject_ref": "buyer" if cause == "BUY" else "seller",
        "occurred_at_utc_ms": 100,
        "payload": {
            "transaction_id": identity, "coverage": "GROSS",
            "resource_id": resource, "direction": direction, "amount": amount,
            "opening": 1000, "closing": 1000 + signed,
            "transfer_id": "same-transfer", "cause": cause,
        },
    }


class TransferConservationRegressionTests(unittest.TestCase):
    def calculate(self, rows, filters=None):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "analytics.sqlite"
            document = {
                "kind": "DE_ANALYTICS_BATCH", "schemaVersion": 1,
                "batchId": "synthetic-transfer-batch", "worldId": "synthetic-world",
                "environment": "MAKER", "producerBootId": "synthetic-boot",
                "events": rows,
            }
            import_documents(path, [document], "OWNER_INSPECTION",
                             "synthetic-transfer-key-32-characters", as_of=1000)
            db = open_ready(path)
            try:
                return calculate(db, "economy", filters)
            finally:
                db.close()

    def test_balanced_transfer_keeps_observed_fee(self):
        result = self.calculate([
            leg("buy", "BUY", "OUT", 100),
            leg("sell", "SELL", "IN", 100),
            leg("fee", "FEE", "OUT", 5),
        ])
        transfer, = result["summary"]["transfers"]
        self.assertEqual((transfer["mint"], transfer["burn"], transfer["conservation"]),
                         (0, 5, "CHECKED"))
        self.assertNotIn("CONSERVATION_MISMATCH", result["quality_flags"])

    def test_balanced_account_ledgers_do_not_certify_transfer_mint(self):
        result = self.calculate([
            leg("buy", "BUY", "OUT", 100),
            leg("sell", "SELL", "IN", 200),
            leg("fee", "FEE", "OUT", 5),
        ])
        self.assertTrue(all(item["ok"] for item in result["summary"]["identities"]))
        self.assertEqual(result["rows"][0]["net"], 95)
        transfer, = result["summary"]["transfers"]
        self.assertEqual(transfer["conservation"], "MISMATCH")
        self.assertIsNone(transfer["mint"])
        self.assertIsNone(transfer["burn"])
        self.assertIn("CONSERVATION_MISMATCH", result["quality_flags"])

    def test_extra_outflow_is_not_reported_as_only_the_declared_fee(self):
        result = self.calculate([
            leg("buy", "BUY", "OUT", 100),
            leg("sell", "SELL", "IN", 95),
            leg("fee", "FEE", "OUT", 5),
        ])
        self.assertEqual(result["rows"][0]["net"], -10)
        transfer, = result["summary"]["transfers"]
        self.assertEqual(transfer["conservation"], "MISMATCH")
        self.assertIsNone(transfer["burn"])

    def test_different_resources_cannot_supply_each_others_missing_side(self):
        result = self.calculate([
            leg("buy", "BUY", "OUT", 100, "gold"),
            leg("sell", "SELL", "IN", 100, "token"),
        ])
        transfers = result["summary"]["transfers"]
        self.assertEqual(len(transfers), 2)
        self.assertEqual({item["resource_id"] for item in transfers}, {"gold", "token"})
        self.assertTrue(all(item["conservation"] == "UNKNOWN" for item in transfers))
        self.assertTrue(all(item["mint"] is None and item["burn"] is None for item in transfers))
        self.assertIn("CONSERVATION_UNKNOWN", result["quality_flags"])

    def test_fee_amounts_are_never_summed_across_resources(self):
        rows = []
        for resource, amount, fee in (("gold", 100, 5), ("token", 10, 1)):
            rows.extend([
                leg(resource + "-buy", "BUY", "OUT", amount, resource),
                leg(resource + "-sell", "SELL", "IN", amount, resource),
                leg(resource + "-fee", "FEE", "OUT", fee, resource),
            ])
        result = self.calculate(rows)
        self.assertEqual(len(result["summary"]["transfers"]), 2)
        observed = {item["resource_id"]: item["burn"] for item in result["summary"]["transfers"]}
        self.assertEqual(observed, {"gold": 5, "token": 1})
        selected = self.calculate(rows, {"resource_ids": ["gold"]})
        self.assertEqual(selected["summary"]["transfers"],
                         [item for item in result["summary"]["transfers"] if item["resource_id"] == "gold"])

    def test_reversed_directions_do_not_certify_a_market_transfer(self):
        result = self.calculate([
            leg("buy", "BUY", "IN", 100),
            leg("sell", "SELL", "OUT", 100),
        ])
        transfer, = result["summary"]["transfers"]
        self.assertEqual(transfer["conservation"], "UNKNOWN")
        self.assertIsNone(transfer["mint"])
        self.assertIsNone(transfer["burn"])

    def test_mismatch_in_one_resource_is_not_canceled_by_another(self):
        result = self.calculate([
            leg("gold-buy", "BUY", "OUT", 100, "gold"),
            leg("gold-sell", "SELL", "IN", 200, "gold"),
            leg("token-buy", "BUY", "OUT", 200, "token"),
            leg("token-sell", "SELL", "IN", 100, "token"),
        ])
        transfers = result["summary"]["transfers"]
        self.assertEqual(len(transfers), 2)
        self.assertTrue(all(item["conservation"] == "MISMATCH" for item in transfers))
        self.assertIn("CONSERVATION_MISMATCH", result["quality_flags"])


if __name__ == "__main__":
    unittest.main()
