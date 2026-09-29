"""Real importer/query regressions for advertised period and resource filters."""
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_contracts import ContractError
from analytics_http import Viewer
from analytics_metrics import calculate, result_csv
from analytics_store import import_documents, logical_fingerprint, open_ready


SECRET = 'query-regression-synthetic-secret-32'
PERIOD = {'from_utc_ms': 100, 'to_utc_ms': 200}


def event(name, identity, subject, when, payload, authority='SERVER_COMMITTED'):
    return {'event_name': name, 'event_version': 1, 'event_id': identity,
            'subject_ref': subject, 'occurred_at_utc_ms': when,
            'source_authority': authority, 'payload': payload}


def batch(identity, events, world='test-world'):
    return {'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': identity,
            'worldId': world, 'environment': 'MAKER', 'producerBootId': 'test-boot',
            'events': events}


def snapshot(identity, when):
    return {'kind': 'DE_ACCOUNT_EXPORT', 'schemaVersion': 1, 'exportId': identity,
            'worldId': 'test-world', 'environment': 'MAKER', 'profileCode': identity,
            'observedAtUtcMs': when, 'complete': True, 'domains': {}}


class QueryFilterRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'analytics.sqlite'

    def load(self, documents):
        import_documents(self.path, documents, 'ANALYTICS', SECRET, as_of=1000)
        self.db = open_ready(self.path)
        self.addCleanup(self.db.close)

    def load_periods(self):
        events = []
        documents = []
        for index, when in enumerate((99, 100, 150, 200)):
            subject = f'user-{index}'
            amount = (index + 1) * 10
            events.extend([
                event('account_created', f'created-{index}', subject, when,
                      {'created_at_utc_ms': when}),
                event('character_xp_committed', f'xp-{index}', subject, when,
                      {'character_id': f'character-{index}', 'source_xp': amount,
                       'applied_xp': amount - 1, 'level_before': 1, 'level_after': 2}),
                event('energy_change_observed', f'energy-{index}', 'energy-user', when,
                      {'reason': 'ENTRY', 'before': 100 - index * 10,
                       'after': 90 - index * 10, 'requested': 10, 'applied': 10}),
                event('command_observed', f'command-{index}', subject, when,
                      {'phase': 'CLIENT_RESPONSE' if index == 2 else 'SERVER_RESULT',
                       'attempt_id': f'attempt-{index}', 'outcome': 'OK'},
                      'CLIENT_REPORTED' if index == 2 else 'SERVER_COMMITTED'),
            ])
            for resource in ('gold', 'token'):
                events.append(event('economy_detail_committed', f'{resource}-{index}', subject, when,
                                    {'transaction_id': f'tx-{index}', 'coverage': 'GROSS',
                                     'resource_id': resource, 'direction': 'IN', 'amount': amount,
                                     'opening': 100, 'closing': 100 + amount}))
            documents.append(snapshot(f'snapshot-{index}', when))
        self.load([batch('periods', events), *documents])

    def test_growth_xp_and_energy_use_the_same_half_open_period(self):
        self.load_periods()
        result = calculate(self.db, 'growth_energy', PERIOD)
        self.assertEqual(result['summary']['source_xp'], 50)
        self.assertEqual(result['summary']['applied_xp'], 48)
        self.assertEqual(result['summary']['capped_xp'], 2)
        self.assertEqual(result['observed_users'], 2)
        self.assertEqual([row['after'] for row in result['summary']['energy']], [80, 70])
        self.assertEqual(result['summary']['energy_end'], 70)

    def test_economy_filters_transactions_legs_and_identity_details_together(self):
        self.load_periods()
        result = calculate(self.db, 'economy', dict(PERIOD, resource_ids=['gold']))
        self.assertEqual(len(result['rows']), 1)
        row = result['rows'][0]
        self.assertEqual((row['resource_id'], row['net'], row['gross_in']), ('gold', 50, 50))
        self.assertEqual(row['gross_transactions'], 2)
        self.assertEqual(len(result['summary']['identities']), 2)
        self.assertTrue(all(item['ok'] for item in result['summary']['identities']))

    def test_technical_commands_use_the_period_not_only_storage_deltas(self):
        self.load_periods()
        result = calculate(self.db, 'technical_quality', PERIOD)
        self.assertEqual(result['summary']['server_committed_ok'], 1)
        self.assertEqual(result['summary']['client_responses'], 1)
        self.assertEqual(len(result['rows']), 2)

    def test_account_snapshots_use_observation_time_and_keep_search(self):
        self.load_periods()
        result = calculate(self.db, 'accounts', PERIOD)
        self.assertEqual([row['observed_at_ms'] for row in result['rows']], [100, 150])
        self.assertEqual(result['summary']['matched'], 2)
        subject = result['rows'][0]['subject_key']
        selected = calculate(self.db, 'accounts', dict(PERIOD, query=subject))
        self.assertEqual(len(selected['rows']), 1)
        self.assertEqual(selected['rows'][0]['subject_key'], subject)

    def test_account_directory_lists_accounts_without_events_or_snapshots(self):
        # A legacy account sends only wallet journals and daily activity; it must still be visible.
        day = 20000
        when = day * 86400000 + 3600000
        self.load([
            {'kind': 'DE_ACCOUNT_JOURNAL', 'schemaVersion': 1, 'eventId': 'legacy-1', 'worldId': 'test-world',
             'environment': 'MAKER', 'profileCode': 'legacy', 'atUtcMs': when,
             'changes': [{'path': 'Resources.gold', 'before': 0, 'after': 5, 'delta': 5}]},
            {'kind': 'DE_ACCOUNT_ACTIVITY', 'schemaVersion': 1, 'eventId': 'legacy:day', 'worldId': 'test-world',
             'environment': 'MAKER', 'profileCode': 'legacy', 'atUtcMs': when, 'dayUtc': day},
            snapshot('snapshot-only', when + 10),
        ])
        result = calculate(self.db, 'accounts')
        self.assertEqual(result['summary']['observed_accounts'], 2)
        self.assertEqual(result['observed_users'], 2)
        newest, legacy = result['summary']['directory']
        self.assertEqual((newest['snapshots'], newest['last_seen_ms']), (1, when + 10))
        self.assertEqual((legacy['wallet_changes'], legacy['legacy_days'], legacy['events']), (1, 1, 0))
        self.assertEqual((legacy['first_seen_ms'], legacy['last_seen_ms']), (when, when))
        self.assertIsNone(legacy['created_at_ms'])
        self.assertEqual(calculate(self.db, 'overview')['summary']['observed_accounts'], 2)
        later = calculate(self.db, 'accounts', {'from_utc_ms': when + 1})
        self.assertEqual([row['snapshots'] for row in later['summary']['directory']], [1])
        self.assertEqual(calculate(self.db, 'overview', {'from_utc_ms': when + 11})['summary']['observed_accounts'], 0)

    def test_overview_new_users_and_first_funnel_step_share_the_period(self):
        self.load_periods()
        result = calculate(self.db, 'overview', PERIOD)
        self.assertEqual(result['summary']['new_users'], 2)
        self.assertEqual(result['observed_users'], 2)
        self.assertEqual(result['rows'][0]['users'], 2)

    def test_one_sided_and_empty_periods_do_not_fall_back_to_all_data(self):
        self.load_periods()
        for filters, expected in (({'from_utc_ms': 150}, 70),
                                  ({'to_utc_ms': 100}, 10),
                                  ({'from_utc_ms': 201}, 0)):
            with self.subTest(filters=filters):
                growth = calculate(self.db, 'growth_energy', filters)
                self.assertEqual(growth['summary']['source_xp'], expected)
                econ = calculate(self.db, 'economy', dict(filters, resource_ids=['gold']))
                self.assertEqual(sum(row['net'] for row in econ['rows']), expected)
        for metric in ('accounts', 'technical_quality', 'economy', 'growth_energy'):
            with self.subTest(empty_metric=metric):
                result = calculate(self.db, metric, {'from_utc_ms': 201})
                self.assertEqual(result['rows'], [])
        self.assertEqual(calculate(self.db, 'overview', {'from_utc_ms': 201})['summary']['new_users'], 0)

    def test_no_filter_preserves_full_totals_and_queries_are_read_only(self):
        self.load_periods()
        before = logical_fingerprint(self.db)
        self.assertEqual(calculate(self.db, 'growth_energy')['summary']['source_xp'], 100)
        self.assertEqual(calculate(self.db, 'overview')['summary']['new_users'], 4)
        self.assertEqual(calculate(self.db, 'accounts')['summary']['matched'], 4)
        self.assertEqual(calculate(self.db, 'technical_quality')['summary']['server_committed_ok'], 3)
        for metric in ('overview', 'growth_energy', 'economy', 'technical_quality', 'accounts'):
            calculate(self.db, metric, PERIOD)
        self.assertEqual(logical_fingerprint(self.db), before)

    def test_unknown_time_is_not_in_a_selected_period_and_zero_is_valid(self):
        documents = []
        for identity, when in (('unknown', None), ('epoch', 0), ('later', 10)):
            documents.append(snapshot(identity, when))
            documents.append({'kind': 'DE_ACCOUNT_JOURNAL', 'schemaVersion': 1,
                              'eventId': identity, 'worldId': 'test-world', 'environment': 'MAKER',
                              'profileCode': identity, 'atUtcMs': when,
                              'changes': [{'path': 'gold', 'before': 0, 'after': 1, 'delta': 1}]})
        self.load(documents)
        filters = {'from_utc_ms': 0, 'to_utc_ms': 1}
        self.assertEqual([row['observed_at_ms'] for row in calculate(self.db, 'accounts', filters)['rows']], [0])
        self.assertEqual(calculate(self.db, 'economy', filters)['rows'][0]['net'], 1)
        self.assertEqual(calculate(self.db, 'economy')['rows'][0]['net'], 3)

    def test_filtered_reports_and_pages_share_the_same_population(self):
        self.load_periods()
        viewer = Viewer(ROOT, self.path, idle_seconds=0)
        request = {'metric_id': 'accounts', 'filters': PERIOD, 'page_size': 1}
        first = viewer.query(request)
        self.assertEqual(first['matched'], 2)
        second = viewer.query(dict(request, cursor=first['next_cursor']))
        self.assertIsNone(second['next_cursor'])
        report = viewer.query(dict(request, cursor='1'), paginate=False)
        exported = list(csv.DictReader(io.StringIO(result_csv(report))))
        self.assertEqual([int(row['observed_at_ms']) for row in exported], [100, 150])
        self.assertEqual(first['rows'] + second['rows'], report['rows'])

    def test_transfer_summary_does_not_leak_unselected_resources_or_periods(self):
        events = []
        for transfer, resource, when in (('old', 'gold', 99), ('selected', 'gold', 150), ('other', 'token', 150)):
            for cause, direction, amount, subject in (('BUY', 'OUT', 100, 'buyer'),
                                                     ('SELL', 'IN', 95, 'seller'),
                                                     ('FEE', 'OUT', 5, 'seller')):
                identity = transfer + cause
                events.append(event('economy_detail_committed', identity, subject, when,
                                    {'transaction_id': identity, 'coverage': 'GROSS', 'resource_id': resource,
                                     'direction': direction, 'amount': amount, 'transfer_id': transfer, 'cause': cause}))
        self.load([batch('transfers', events)])
        result = calculate(self.db, 'economy', dict(PERIOD, resource_ids=['gold']))
        self.assertEqual(len(result['summary']['transfers']), 1)
        self.assertIsNone(result['summary']['transfers'][0]['burn'])
        self.assertEqual(result['summary']['transfers'][0]['conservation'], 'MISMATCH')
        self.assertIn('CONSERVATION_MISMATCH', result['quality_flags'])
        self.assertEqual(result['rows'][0]['net'], -10)
        empty = calculate(self.db, 'economy', dict(PERIOD, resource_ids=['absent']))
        self.assertEqual(empty['rows'], [])
        self.assertEqual(empty['summary'], {'transfers': [], 'identities': []})

    def test_selected_transaction_keeps_all_its_legs(self):
        self.load([batch('split', [
            event('economy_detail_committed', 'in', 'u', 150,
                  {'transaction_id': 'tx', 'coverage': 'GROSS', 'resource_id': 'gold',
                   'direction': 'IN', 'amount': 100, 'opening': 100, 'closing': 170}),
            event('economy_detail_committed', 'out', 'u', 200,
                  {'transaction_id': 'tx', 'coverage': 'GROSS', 'resource_id': 'gold',
                   'direction': 'OUT', 'amount': 30}),
        ])])
        result = calculate(self.db, 'economy', PERIOD)
        row = result['rows'][0]
        self.assertEqual((row['net'], row['gross_in'], row['gross_out']), (70, 100, 30))
        self.assertTrue(result['summary']['identities'][0]['ok'])

    def test_frontend_omits_unsupported_dates_without_weakening_server_validation(self):
        script = r'''
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const values = {from: {value: '2026-09-01'}, to: {value: '2026-09-02'}, query: {value: 'selected'}};
const context = vm.createContext({document: {getElementById: id => values[id] || null},
    location: {hash: ''}, window: {}, fetch: () => new Promise(() => {})});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), context);
const get = screen => JSON.parse(vm.runInContext(`screen=${JSON.stringify(screen)}; JSON.stringify(filters())`, context));
assert.deepEqual(get('collection'), {query: 'selected'});
assert.deepEqual(get('data_status'), {});
for (const screen of ['overview','journey_funnel','retention','paths','content_outcomes',
                       'growth_energy','economy','technical_quality','version_compare','accounts']) {
    const filters = get(screen);
    assert.equal(filters.from_utc_ms, Date.UTC(2026,8,1) - 32400000, screen);
    assert.equal(filters.to_utc_ms, Date.UTC(2026,8,3) - 32400000, screen);
}
assert.equal(get('accounts').query, 'selected');
'''
        result = subprocess.run(['node', '-e', script, str(ROOT / 'app.js')],
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.load_periods()
        for metric in ('collection', 'data_status'):
            with self.subTest(metric=metric), self.assertRaises(ContractError) as error:
                calculate(self.db, metric, PERIOD)
            self.assertEqual(error.exception.code, 'FILTER_UNSUPPORTED')


if __name__ == '__main__':
    unittest.main()
