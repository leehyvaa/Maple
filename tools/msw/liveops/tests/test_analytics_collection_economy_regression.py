"""Native inventory projection and transaction-grain balance regressions.

All account IDs and amounts are synthetic. Inventory field names follow
EquipmentCatalogLogic.BuildInventoryItem; production data is never opened.
"""
import copy
import csv
import hashlib
import hmac
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_metrics import calculate, page_rows, result_csv
from analytics_store import import_documents, open_ready


SECRET = 'synthetic-collection-economy-key-32chars'
WORLD = 'collection-economy-test'
PROFILE = 'SYNTHETIC_INVENTORY_OWNER'


def reference(value):
    """Independent expected HMAC, without calling the projection helper."""
    encode = lambda value: json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    scope = encode([WORLD, 'MAKER'])
    message = encode([encode(['reference-v1', scope]), value]).encode('utf-8')
    return hmac.new(SECRET.encode('utf-8'), message, hashlib.sha256).hexdigest()


def inventory(items):
    return {'kind': 'DE_ACCOUNT_EXPORT', 'schemaVersion': 1, 'exportId': 'inventory-export',
            'worldId': WORLD, 'environment': 'MAKER', 'profileCode': PROFILE,
            'observedAtUtcMs': 100, 'complete': True,
            'domains': {'Inventory': {'status': 'READABLE', 'data': {'schemaVersion': 1, 'items': items}}}}


def batch(identity, rows, world=WORLD):
    return {'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': identity,
            'worldId': world, 'environment': 'MAKER', 'producerBootId': 'synthetic-boot',
            'events': rows}


def leg(identity, transaction, subject, when, direction, amount, opening=None, closing=None):
    payload = {'transaction_id': transaction, 'coverage': 'GROSS', 'resource_id': 'gold',
               'direction': direction, 'amount': amount}
    if opening is not None:
        payload['opening'] = opening
    if closing is not None:
        payload['closing'] = closing
    return {'event_name': 'economy_detail_committed', 'event_version': 1,
            'event_id': identity, 'source_authority': 'SERVER_COMMITTED',
            'subject_ref': subject, 'occurred_at_utc_ms': when, 'payload': payload}


class CollectionEconomyRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sequence = 0

    def load(self, documents, profile='OWNER_INSPECTION'):
        self.sequence += 1
        path = self.root / f'analytics-{self.sequence}.sqlite'
        import_documents(path, documents, profile, SECRET, as_of=1000)
        db = open_ready(path)
        self.addCleanup(db.close)
        return path, db

    def test_native_inventory_dictionary_is_identifiable_and_filterable(self):
        items = {'schemaVersion': 1,
                 'native-low': {'itemInstanceId': 'native-low', 'kind': 'EQUIPMENT',
                                'equipmentLevel': 3, 'powerScore': 80},
                 'native-high': {'itemInstanceId': 'native-high', 'kind': 'EQUIPMENT',
                                 'equipmentLevel': 2, 'powerScore': 150}}
        _, db = self.load([inventory(items)])
        result = calculate(db, 'collection')
        self.assertEqual([(row['item_id'], row['sort_value']) for row in result['rows']],
                         [('native-high', 150), ('native-low', 80)])
        selected = calculate(db, 'collection', {'query': 'native-high', 'min_value': 100})
        self.assertEqual(selected['summary']['matched'], 1)
        self.assertEqual(selected['rows'][0]['item_kind'], 'equipment')

    def test_native_inventory_list_keeps_pseudonyms_and_input_unchanged(self):
        identity = PROFILE + ':equipment'
        doc = inventory([{'itemInstanceId': identity, 'powerScore': 125, 'equipmentLevel': 7}])
        before = copy.deepcopy(doc)
        path, db = self.load([doc], 'ANALYTICS')
        result = calculate(db, 'collection', {'query': reference(identity)})
        self.assertEqual(result['summary']['matched'], 1)
        self.assertEqual(result['rows'][0]['item_id'], reference(identity))
        self.assertEqual(result['rows'][0]['sort_value'], 125)
        self.assertNotIn(PROFILE.encode('utf-8'), path.read_bytes())
        self.assertEqual(doc, before)

    def test_native_fields_take_precedence_and_zero_is_not_missing(self):
        _, db = self.load([inventory([
            {'itemInstanceId': 'native', 'itemId': 'old', 'id': 'older',
             'powerScore': 0, 'power': 100, 'equipmentLevel': 5, 'level': 99},
            {'itemInstanceId': 'level-only', 'equipmentLevel': 7, 'level': 99},
        ])])
        rows = {row['item_id']: row['sort_value'] for row in calculate(db, 'collection')['rows']}
        self.assertEqual(rows, {'native': 0, 'level-only': 7})

    def test_legacy_inventory_aliases_and_unknown_values_remain_supported(self):
        _, db = self.load([inventory([
            {'itemId': 'legacy-power', 'power': 30, 'level': 3},
            {'id': 'legacy-level', 'level': 4},
            {'itemId': 'unknown'},
            None,
        ])])
        rows = {row['item_id']: row['sort_value'] for row in calculate(db, 'collection')['rows']}
        self.assertEqual(rows, {'legacy-power': 30, 'legacy-level': 4, 'unknown': None})

    def test_native_equipment_after_first_page_is_in_search_and_full_csv(self):
        items = [{'itemInstanceId': f'equipment-{index:03d}', 'powerScore': index + 1,
                  'equipmentLevel': 1} for index in range(135)]
        _, db = self.load([inventory(items)])
        result = calculate(db, 'collection')
        first, cursor, total = page_rows(result, 100, None)
        second, cursor, _ = page_rows(result, 100, cursor)
        self.assertEqual((total, len(first), len(second), cursor), (135, 100, 35, None))
        self.assertEqual(first[0]['item_id'], 'equipment-134')
        self.assertEqual(second[-1]['item_id'], 'equipment-000')
        selected = calculate(db, 'collection', {'query': 'equipment-134', 'min_value': 135})
        self.assertEqual(selected['summary']['matched'], 1)
        exported = list(csv.DictReader(io.StringIO(result_csv(result))))
        self.assertEqual(len(exported), 135)
        self.assertEqual(exported[0]['sort_value'], '135')

    def test_valid_sequential_transactions_do_not_raise_a_balance_alarm(self):
        rows = [leg('first', 't1', 'u', 10, 'IN', 50, 100, 150),
                leg('second', 't2', 'u', 20, 'OUT', 20, 150, 130)]
        for ordered in (rows, list(reversed(rows))):
            with self.subTest(reversed=ordered[0]['event_id'] == 'second'):
                _, db = self.load([batch('sequential', ordered)])
                result = calculate(db, 'economy')
                self.assertNotIn('BALANCE_IDENTITY_MISMATCH', result['quality_flags'])
                self.assertTrue(result['rows'][0]['identity_ok'])
                self.assertEqual((result['rows'][0]['net'], result['rows'][0]['gross_in'],
                                  result['rows'][0]['gross_out']), (30, 50, 20))
                self.assertTrue(all(item['ok'] for item in result['summary']['identities']))

    def test_different_users_do_not_share_a_fictitious_opening_balance(self):
        _, db = self.load([batch('users', [leg('a', 'a', 'alice', 10, 'IN', 50, 100, 150),
                                         leg('b', 'b', 'bob', 20, 'IN', 25, 1000, 1025)])])
        result = calculate(db, 'economy')
        row = result['rows'][0]
        self.assertIsNone(row['opening'])
        self.assertIsNone(row['closing'])
        self.assertTrue(row['identity_ok'])
        self.assertNotIn('BALANCE_IDENTITY_MISMATCH', result['quality_flags'])

    def test_transaction_legs_do_not_mix_same_ids_from_different_scopes(self):
        _, db = self.load([batch('scope-a', [leg('event', 'same-id', 'u', 10, 'IN', 10, 100, 110)], 'world-a'),
                           batch('scope-b', [leg('event', 'same-id', 'u', 10, 'OUT', 20, 200, 180)], 'world-b')])
        result = calculate(db, 'economy')
        self.assertEqual(len(result['summary']['identities']), 2)
        self.assertTrue(all(item['ok'] for item in result['summary']['identities']))
        self.assertTrue(result['rows'][0]['identity_ok'])

    def test_real_transaction_mismatch_is_not_hidden_by_other_transactions(self):
        # The second transaction's opening plus combined flow happens to equal
        # its closing. That cannot validate the first transaction's bad balance.
        _, db = self.load([batch('bad', [leg('a', 'a', 'alice', 10, 'IN', 10, 100, 111),
                                       leg('b', 'b', 'bob', 20, 'OUT', 5, 200, 205)])])
        result = calculate(db, 'economy')
        self.assertFalse(result['rows'][0]['identity_ok'])
        self.assertIn('BALANCE_IDENTITY_MISMATCH', result['quality_flags'])
        self.assertEqual([item['ok'] for item in result['summary']['identities']], [False, False])

    def test_incomplete_gross_balance_is_unknown_not_a_false_alarm(self):
        _, db = self.load([batch('partial', [leg('a', 'a', 'alice', 10, 'IN', 10, 100, 110),
                                           leg('b', 'b', 'bob', 20, 'IN', 20)])])
        result = calculate(db, 'economy')
        self.assertIsNone(result['rows'][0]['identity_ok'])
        self.assertNotIn('BALANCE_IDENTITY_MISMATCH', result['quality_flags'])
        self.assertEqual(len(result['summary']['identities']), 1)
        self.assertTrue(result['summary']['identities'][0]['ok'])

    def test_net_only_does_not_gain_a_gross_balance_assertion(self):
        journal = {'kind': 'DE_ACCOUNT_JOURNAL', 'schemaVersion': 1, 'eventId': 'net-only',
                   'worldId': WORLD, 'environment': 'MAKER', 'profileCode': 'alice',
                   'atUtcMs': 10, 'changes': [{'path': 'gold', 'before': 100, 'after': 110, 'delta': 10}]}
        _, db = self.load([journal])
        result = calculate(db, 'economy')
        row = result['rows'][0]
        self.assertEqual((row['opening'], row['closing'], row['net']), (100, 110, 10))
        self.assertIsNone(row['gross_in'])
        self.assertIsNone(row['gross_out'])
        self.assertIsNone(row['identity_ok'])
        self.assertEqual(result['summary']['identities'], [])

    def test_selected_single_transaction_preserves_its_own_balances_and_legs(self):
        _, db = self.load([batch('filter', [leg('a', 'a', 'alice', 10, 'IN', 10, 100, 110),
                                          leg('b-in', 'b', 'bob', 20, 'IN', 100, 200, 270),
                                          leg('b-out', 'b', 'bob', 20, 'OUT', 30)])])
        result = calculate(db, 'economy', {'from_utc_ms': 20, 'to_utc_ms': 21})
        row = result['rows'][0]
        self.assertEqual((row['opening'], row['gross_in'], row['gross_out'], row['closing']),
                         (200, 100, 30, 270))
        self.assertTrue(row['identity_ok'])
        self.assertEqual(len(result['summary']['identities']), 1)

    def test_transfer_sides_from_different_scopes_stay_unknown(self):
        buy = leg('buy', 'buy', 'buyer', 10, 'OUT', 100)
        buy['payload'].update(transfer_id='shared-transfer-id', cause='BUY')
        sell = leg('sell', 'sell', 'seller', 10, 'IN', 100)
        sell['payload'].update(transfer_id='shared-transfer-id', cause='SELL')
        _, db = self.load([batch('buy-world', [buy], 'world-a'),
                           batch('sell-world', [sell], 'world-b')])
        result = calculate(db, 'economy')
        self.assertEqual(len(result['summary']['transfers']), 2)
        self.assertTrue(all(row['conservation'] == 'UNKNOWN' and row['mint'] is None
                            and row['burn'] is None for row in result['summary']['transfers']))
        self.assertIn('CONSERVATION_UNKNOWN', result['quality_flags'])

    def test_complete_transfer_in_one_scope_keeps_fee_result(self):
        rows = [leg('buy', 'buy', 'buyer', 10, 'OUT', 100),
                leg('sell', 'sell', 'seller', 10, 'IN', 100),
                leg('fee', 'fee', 'seller', 10, 'OUT', 5)]
        for row, cause in zip(rows, ('BUY', 'SELL', 'FEE')):
            row['payload'].update(transfer_id='shared-transfer-id', cause=cause)
        _, db = self.load([batch('one-world', rows)])
        result = calculate(db, 'economy')
        self.assertEqual(result['summary']['transfers'],
                         [{'transfer_id': 'shared-transfer-id', 'resource_id': 'gold',
                           'mint': 0, 'burn': 5, 'conservation': 'CHECKED'}])
        self.assertEqual(result['rows'][0]['net'], -5)
        self.assertNotIn('CONSERVATION_UNKNOWN', result['quality_flags'])


if __name__ == '__main__':
    unittest.main()
