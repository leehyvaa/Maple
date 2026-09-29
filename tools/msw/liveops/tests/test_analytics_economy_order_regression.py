"""Transaction balances must survive reordered gross legs during real import.

Synthetic records only. Expected balances follow the existing transaction
identity: opening + all inflows - all outflows = closing.
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_metrics import calculate
from analytics_store import import_documents, open_ready


SECRET = 'synthetic-economy-order-key-32chars'


def leg(identity, direction, amount, **balances):
    return {
        'event_name': 'economy_detail_committed', 'event_version': 1,
        'event_id': identity, 'source_authority': 'SERVER_COMMITTED',
        'subject_ref': 'synthetic-owner', 'occurred_at_utc_ms': 100,
        'payload': dict(transaction_id='synthetic-transaction', coverage='GROSS',
                        resource_id='gold', direction=direction, amount=amount,
                        **balances),
    }


def batch(identity, events):
    return {
        'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': identity,
        'worldId': 'synthetic-economy-order', 'environment': 'MAKER',
        'producerBootId': 'synthetic-boot', 'events': events,
    }


class EconomyOrderRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'analytics.sqlite'

    def load(self, documents, profile='ANALYTICS'):
        result = import_documents(self.path, documents, profile, SECRET, as_of=200)
        self.assertTrue(result['ok'])
        db = open_ready(self.path)
        self.addCleanup(db.close)
        return calculate(db, 'economy', {'from_utc_ms': 100, 'to_utc_ms': 101,
                                         'resource_ids': ['gold']})

    def assert_balances(self, result, opening=100, closing=170, valid=True):
        self.assertEqual(len(result['rows']), 1)
        row = result['rows'][0]
        self.assertEqual((row['opening'], row['closing']), (opening, closing))
        self.assertEqual((row['gross_in'], row['gross_out'], row['net']), (100, 30, 70))
        self.assertIs(row['identity_ok'], valid)
        self.assertEqual([check['ok'] for check in result['summary']['identities']], [valid])
        self.assertEqual('BALANCE_IDENTITY_MISMATCH' in result['quality_flags'], not valid)

    def test_balance_bearing_leg_arrives_last_in_same_batch(self):
        rows = [leg('out', 'OUT', 30), leg('in', 'IN', 100, opening=100, closing=170)]
        self.assert_balances(self.load([batch('same-batch', rows)]))

    def test_balance_bearing_leg_arrives_in_later_batch(self):
        documents = [batch('early', [leg('out', 'OUT', 30)]),
                     batch('late', [leg('in', 'IN', 100, opening=100, closing=170)])]
        self.assert_balances(self.load(documents))

    def test_owner_inspection_preserves_late_balances_too(self):
        rows = [leg('out', 'OUT', 30), leg('in', 'IN', 100, opening=100, closing=170)]
        self.assert_balances(self.load([batch('owner', rows)], 'OWNER_INSPECTION'))

    def test_opening_and_closing_can_be_supplied_by_different_legs(self):
        rows = [leg('in', 'IN', 100, opening=100), leg('out', 'OUT', 30, closing=170)]
        self.assert_balances(self.load([batch('separate-balances', rows)]))

    def test_late_balance_mismatch_is_reported_instead_of_lost(self):
        rows = [leg('out', 'OUT', 30), leg('in', 'IN', 100, opening=100, closing=171)]
        self.assert_balances(self.load([batch('mismatch', rows)]), closing=171, valid=False)

    def test_first_leg_balances_are_not_erased_by_missing_later_fields(self):
        rows = [leg('in', 'IN', 100, opening=100, closing=170), leg('out', 'OUT', 30)]
        self.assert_balances(self.load([batch('normal-order', rows)]))

    def test_unobserved_balances_remain_unknown(self):
        result = self.load([batch('unknown', [leg('in', 'IN', 100), leg('out', 'OUT', 30)])])
        row = result['rows'][0]
        self.assertEqual((row['gross_in'], row['gross_out'], row['net']), (100, 30, 70))
        self.assertIsNone(row['opening'])
        self.assertIsNone(row['closing'])
        self.assertIsNone(row['identity_ok'])
        self.assertEqual(result['summary']['identities'], [])
        self.assertNotIn('BALANCE_IDENTITY_MISMATCH', result['quality_flags'])

    def test_retransmitted_leg_does_not_change_balances_or_double_flow(self):
        incoming = leg('in', 'IN', 100, opening=100, closing=170)
        documents = [batch('original', [incoming, leg('out', 'OUT', 30)]),
                     batch('retry', [incoming])]
        self.assert_balances(self.load(documents))


if __name__ == '__main__':
    unittest.main()
