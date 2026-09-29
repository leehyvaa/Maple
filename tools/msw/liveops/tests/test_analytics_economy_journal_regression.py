"""A committed journal and its gross details are one transaction, not two.

Synthetic documents exercise the public importer and real SQLite projections.
The journal is the authoritative net; detail legs explain its inflows/outflows.
"""
import copy
import itertools
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_metrics import calculate
from analytics_store import import_documents, import_json_text, import_ndjson, open_ready


SECRET = 'synthetic-journal-regression-key-32chars'
WORLD = 'synthetic-journal-review'


def journal(transaction='transaction', resource='gold', delta=70, before=100, after=170, world=WORLD):
    change = {'path': resource, 'delta': delta}
    if before is not None:
        change['before'] = before
    if after is not None:
        change['after'] = after
    return {'kind': 'DE_ACCOUNT_JOURNAL', 'schemaVersion': 1, 'eventId': transaction,
            'worldId': world, 'environment': 'MAKER', 'profileCode': 'synthetic-user',
            'atUtcMs': 100, 'changes': [change]}


def detail(identity, direction, amount, transaction='transaction', resource='gold', world=WORLD, **balances):
    event = {'event_name': 'economy_detail_committed', 'event_version': 1,
             'event_id': identity, 'subject_ref': 'synthetic-user',
             'source_authority': 'SERVER_COMMITTED', 'occurred_at_utc_ms': 100,
             'payload': dict(transaction_id=transaction, resource_id=resource,
                             coverage='GROSS', direction=direction, amount=amount, **balances)}
    return {'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': identity,
            'worldId': world, 'environment': 'MAKER', 'producerBootId': 'synthetic-boot',
            'events': [event]}


class EconomyJournalRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.sequence = 0

    def load(self, documents, profile='ANALYTICS', method='documents'):
        self.sequence += 1
        path = self.folder / f'analytics-{self.sequence}.sqlite'
        original = copy.deepcopy(documents)
        if method == 'json':
            imported = import_json_text(path, json.dumps(documents), profile, SECRET)
        elif method == 'ndjson':
            source = self.folder / f'input-{self.sequence}.ndjson'
            source.write_text('\n'.join(json.dumps(doc) for doc in documents) + '\n', encoding='utf-8')
            imported = import_ndjson(path, source, profile, SECRET)
        else:
            imported = import_documents(path, documents, profile, SECRET)
        self.assertTrue(imported['ok'])
        self.assertEqual(documents, original)
        db = open_ready(path)
        try:
            result = calculate(db, 'economy')
            transactions = [dict(row) for row in db.execute('SELECT * FROM economy_transactions')]
            leg_count = db.execute('SELECT COUNT(*) FROM economy_legs').fetchone()[0]
            raw_kinds = {row['source_ref']: row['source_kind'] for row in db.execute('SELECT * FROM raw_records')}
        finally:
            db.close()
        return result, transactions, leg_count, raw_kinds

    def assert_linked(self, documents, net=70, opening=100, closing=170,
                      gross_in=100, gross_out=30, identity_ok=True, **kwargs):
        result, transactions, leg_count, raw_kinds = self.load(documents, **kwargs)
        self.assertEqual(len(transactions), 1)
        self.assertEqual(len(result['rows']), 1)
        row = result['rows'][0]
        self.assertEqual(row['net'], net)
        self.assertEqual((row['opening'], row['closing']), (opening, closing))
        self.assertEqual((row['gross_in'], row['gross_out']), (gross_in, gross_out))
        self.assertEqual((row['gross_transactions'], row['net_only']), (1, 0))
        self.assertIs(row['identity_ok'], identity_ok)
        self.assertEqual(raw_kinds.get(transactions[0]['source_ref']), 'DE_ACCOUNT_JOURNAL')
        return result, leg_count

    def test_complete_transaction_all_arrival_orders_and_profiles(self):
        documents = [journal(), detail('in', 'IN', 100), detail('out', 'OUT', 30)]
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            for index, ordered in enumerate(itertools.permutations(documents)):
                with self.subTest(profile=profile, order=index):
                    _, count = self.assert_linked(list(ordered), profile=profile)
                    self.assertEqual(count, 2)

    def test_partial_gross_does_not_replace_the_journal_net(self):
        documents = [journal(), detail('in', 'IN', 100)]
        for ordered in (documents, list(reversed(documents))):
            with self.subTest(journal_first=ordered[0]['kind'] == 'DE_ACCOUNT_JOURNAL'):
                result, count = self.assert_linked(ordered, gross_out=0, identity_ok=False)
                self.assertEqual(count, 1)
                self.assertIn('BALANCE_IDENTITY_MISMATCH', result['quality_flags'])

    def test_journal_known_balances_take_precedence_over_detail_observations(self):
        documents = [journal(), detail('in', 'IN', 100, opening=900, closing=970),
                     detail('out', 'OUT', 30)]
        for ordered in itertools.permutations(documents):
            with self.subTest(order=[doc.get('batchId', 'journal') for doc in ordered]):
                self.assert_linked(list(ordered))

    def test_missing_journal_balances_do_not_erase_observed_detail_balances(self):
        documents = [journal(before=None, after=None),
                     detail('in', 'IN', 100, opening=100, closing=170), detail('out', 'OUT', 30)]
        for ordered in itertools.permutations(documents):
            with self.subTest(order=[doc.get('batchId', 'journal') for doc in ordered]):
                self.assert_linked(list(ordered))

    def test_zero_and_negative_journal_net_survive_later_legs(self):
        for outgoing in (100, 130):
            net = 100 - outgoing
            documents = [journal(delta=net, after=100 + net),
                         detail('in', 'IN', 100), detail('out', 'OUT', outgoing)]
            for ordered in itertools.permutations(documents):
                with self.subTest(net=net, order=[doc.get('batchId', 'journal') for doc in ordered]):
                    self.assert_linked(list(ordered), net=net, closing=100 + net, gross_out=outgoing)

    def test_different_transaction_ids_are_not_matched_by_amount_or_time(self):
        result, transactions, count, _ = self.load([
            journal(transaction='journal-only'), detail('in', 'IN', 100), detail('out', 'OUT', 30)])
        self.assertEqual(len(transactions), 2)
        self.assertEqual(count, 2)
        row = result['rows'][0]
        self.assertEqual((row['net'], row['gross_in'], row['gross_out']), (140, 100, 30))
        self.assertEqual((row['gross_transactions'], row['net_only']), (1, 1))
        self.assertIsNone(row['identity_ok'])

    def test_same_id_in_other_scopes_or_resources_is_not_linked(self):
        result, transactions, count, _ = self.load([
            journal(), detail('other-world', 'IN', 70, world='another-world'),
            detail('other-resource', 'IN', 70, resource='token')])
        self.assertEqual(len(transactions), 3)
        self.assertEqual(count, 2)
        rows = {row['resource_id']: row for row in result['rows']}
        self.assertEqual(rows['gold']['net'], 140)
        self.assertEqual(rows['gold']['net_only'], 1)
        self.assertEqual(rows['token']['net'], 70)
        self.assertEqual(rows['token']['gross_transactions'], 1)

    def test_retransmitted_journal_and_legs_do_not_change_any_total(self):
        incoming, outgoing = detail('in', 'IN', 100), detail('out', 'OUT', 30)
        retry = copy.deepcopy(incoming)
        retry['batchId'] = 'retry-in-new-batch'
        _, count = self.assert_linked([journal(), incoming, outgoing, journal(), incoming, retry])
        self.assertEqual(count, 2)

    def test_json_and_ndjson_import_preserve_the_same_linked_transaction(self):
        documents = [detail('in', 'IN', 100), journal(), detail('out', 'OUT', 30)]
        for method in ('json', 'ndjson'):
            with self.subTest(method=method):
                self.assert_linked(documents, method=method)

    def test_journal_without_details_remains_net_only(self):
        result, transactions, count, _ = self.load([journal()])
        self.assertEqual(len(transactions), 1)
        self.assertEqual(count, 0)
        row = result['rows'][0]
        self.assertEqual((row['net'], row['opening'], row['closing']), (70, 100, 170))
        self.assertEqual((row['net_only'], row['gross_transactions']), (1, 0))
        self.assertIsNone(row['gross_in'])
        self.assertIsNone(row['gross_out'])
        self.assertIsNone(row['identity_ok'])


if __name__ == '__main__':
    unittest.main()
