"""Contract tests for the analytics engine. Expected values are written here, not copied from production output."""
import csv
import hashlib
import hmac
import io
import json
import os
import sqlite3
import subprocess
import tempfile
import threading
import unittest
import urllib.request
import sys
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analytics_contracts import ContractError, csv_row, kst_day_index, validate_batch
from analytics_export import build_package, verify_package
from analytics_metrics import calculate
from analytics_store import import_documents, logical_fingerprint, open_ready


SECRET = 'analytics-test-secret-value-32chars'
ROOT = Path(__file__).resolve().parents[1]


def utc_ms(year, month, day, hour=0, minute=0):
    return int(datetime(year, month, day, hour, minute, tzinfo=timezone.utc).timestamp() * 1000)


def batch(batch_id, events, world='w', environment='MAKER'):
    return {'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': batch_id, 'worldId': world,
            'environment': environment, 'producerBootId': 'boot', 'events': events}


def event(name, event_id, subject, when, payload, **extra):
    item = {'event_name': name, 'event_version': 1, 'event_id': event_id, 'source_authority': extra.pop('authority', 'SERVER_COMMITTED'),
            'occurred_at_utc_ms': when, 'subject_ref': subject, 'payload': payload}
    item.update(extra)
    return item


class AnalyticsContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name) / 'analytics.sqlite'

    def load(self, documents, as_of=None, profile='ANALYTICS'):
        import_documents(self.output, documents, profile, SECRET, as_of=as_of)
        self.db = open_ready(self.output)
        self.addCleanup(self.db.close)

    def test_f01_funnel_ignores_duplicate_settlements(self):
        events = []
        base = utc_ms(2026, 9, 1, 1)
        for index in range(100):
            subject = f'u{index}'
            events.append(event('account_created', f'c{index}', subject, base, {'created_at_utc_ms': base}))
            events.append(event('controls_ready', f'r{index}', subject, base + 1, {'screen_id': 'base', 'client_elapsed_ms': 10}, authority='CLIENT_REPORTED'))
        for index in range(90):
            events.append(event('expedition_entry_result', f's{index}', f'u{index}', base + 2, {'dungeon_id': 'd', 'mode': 'STANDARD', 'run_id': f'run-{index}', 'outcome': 'STARTED'}))
        for index in range(80):
            events.append(event('settlement_committed', f't{index}', f'u{index}', base + 3, {'run_id': f'run-{index}', 'settlement_id': f'set-{index}', 'outcome': 'SUCCESS'}))
        for index in range(60):
            events.append(event('expedition_entry_result', f'second-{index}', f'u{index}', base + 4, {'dungeon_id': 'd', 'mode': 'STANDARD', 'run_id': f'run-b-{index}', 'outcome': 'STARTED'}))
        documents = [batch(f'b{page}', events[page * 100:(page + 1) * 100]) for page in range(5)]
        documents.append(batch('retry', events[290:300]))
        self.load(documents, as_of=base + 5)
        result = calculate(self.db, 'journey_funnel', {'steps': ['account_created', 'controls_ready', 'expedition_started', 'settlement_committed', 'second_expedition']})
        users = [row['users'] for row in result['rows']]
        self.assertEqual(users, [100, 100, 90, 80, 60])
        self.assertEqual(result['rows'][2]['from_first'], 0.9)
        self.assertEqual(result['rows'][3]['from_first'], 0.8)
        self.assertEqual(result['rows'][4]['from_first'], 0.6)
        self.assertEqual(result['rows'][3]['from_previous'], 80 / 90)
        self.assertEqual(result['rows'][4]['from_previous'], 60 / 80)

    def test_f02_does_not_invent_missing_steps(self):
        base = utc_ms(2026, 9, 2, 1)
        documents = [batch('order', [
            event('account_created', 'a', 'A', base, {'created_at_utc_ms': base}),
            event('expedition_entry_result', 'as', 'A', base + 10, {'dungeon_id': 'd', 'mode': 'STANDARD', 'run_id': 'ra', 'outcome': 'STARTED'}),
            event('settlement_committed', 'at', 'A', base + 20, {'run_id': 'ra', 'settlement_id': 'sa', 'outcome': 'SUCCESS'}),
            event('account_created', 'b', 'B', base, {'created_at_utc_ms': base}),
            event('settlement_committed', 'bt', 'B', base + 5, {'run_id': 'rb', 'settlement_id': 'sb', 'outcome': 'SUCCESS'}),
            event('expedition_entry_result', 'bs', 'B', base + 30, {'dungeon_id': 'd', 'mode': 'STANDARD', 'run_id': 'rb', 'outcome': 'STARTED'}),
            event('account_created', 'c', 'C', base, {'created_at_utc_ms': base}),
            event('expedition_entry_result', 'cs', 'C', base + 10, {'dungeon_id': 'd', 'mode': 'STANDARD', 'run_id': 'rc', 'outcome': 'STARTED'}),
            event('settlement_committed', 'ct', 'C', base + 10_000, {'run_id': 'rc', 'settlement_id': 'sc', 'outcome': 'SUCCESS'}),
            event('account_created', 'd', 'D', base, {'created_at_utc_ms': base}),
            event('settlement_committed', 'dt', 'D', base + 20, {'run_id': 'rd', 'settlement_id': 'sd', 'outcome': 'SUCCESS'}),
        ])]
        self.load(documents, as_of=base + 20_000)
        result = calculate(self.db, 'journey_funnel', {'steps': ['account_created', 'expedition_started', 'settlement_committed'], 'window_ms': 1000})
        self.assertEqual([row['users'] for row in result['rows']], [4, 3, 1])

    def test_f03_retention_uses_package_as_of(self):
        created = utc_ms(2026, 9, 19, 16)
        active = utc_ms(2026, 9, 20, 16)
        later = utc_ms(2026, 9, 21, 16)
        as_of = utc_ms(2026, 9, 22, 3)
        rows = []
        for name in 'ABCD':
            rows.append(event('account_created', 'c' + name, name, created, {'created_at_utc_ms': created}))
        for name in 'AC':
            rows.append(event('command_observed', 'p' + name, name, active, {'phase': 'SERVER_RESULT', 'attempt_id': name, 'outcome': 'OK'}))
        rows.append(event('account_created', 'cE', 'E', later, {'created_at_utc_ms': later}))
        self.load([batch('ret', rows)], as_of=as_of)
        result = calculate(self.db, 'retention')
        cohort = next(row for row in result['rows'] if row['users'] == 4)
        self.assertEqual(cohort['returned_d1'], 2)
        self.assertEqual(cohort['eligible_d1'], 4)
        self.assertEqual(cohort['d1'], 0.5)
        self.assertEqual(cohort['d3'], 'IMMATURE')
        young = next(row for row in result['rows'] if row['users'] == 1)
        self.assertEqual(young['d1'], 'IMMATURE')
        self.assertEqual(result['summary']['excluded_unknown_created'], 0)
        again = calculate(self.db, 'retention')
        self.assertEqual(again['rows'], result['rows'])

    def test_f04_kst_split_ignores_legacy_midnight(self):
        first = utc_ms(2026, 9, 20, 14, 59)
        second = utc_ms(2026, 9, 20, 15, 1)
        self.assertEqual(kst_day_index(second), kst_day_index(first) + 1)
        legacy = {'kind': 'DE_ACCOUNT_ACTIVITY', 'schemaVersion': 1, 'eventId': 'p:1', 'worldId': 'w', 'environment': 'MAKER',
                  'profileCode': 'legacy', 'dayUtc': 20000, 'atUtcMs': 20000 * 86400000, 'createdAtUtcMs': 0}
        self.load([batch('days', [
            event('command_observed', 'e1', 'n1', first, {'phase': 'SERVER_RESULT', 'attempt_id': 'a', 'outcome': 'OK'}),
            event('command_observed', 'e2', 'n2', second, {'phase': 'SERVER_RESULT', 'attempt_id': 'b', 'outcome': 'OK'}),
        ]), legacy], as_of=second + 1)
        days = list(self.db.execute("SELECT timezone,activity_definition,COUNT(*) n FROM activity_days GROUP BY 1,2"))
        self.assertIn(('KST', 'GAMEPLAY', 2), [(row[0], row[1], row[2]) for row in days])
        self.assertTrue(any(row[0] == 'UTC' and row[1] == 'LEGACY_UTC_ACTIVE_DAY' for row in days))

    def test_f05_content_rates_ignore_replays(self):
        base = utc_ms(2026, 9, 3, 1)
        events = []
        outcomes = [('SUCCESS', True), ('SUCCESS', True), ('DEFEAT', True), (None, False)]
        for index, (outcome, terminal) in enumerate(outcomes):
            events.append(event('expedition_entry_result', f's{index}', 'u', base, {'dungeon_id': 'd', 'mode': 'STANDARD', 'run_id': f'r{index}', 'outcome': 'STARTED'}))
            if terminal:
                events.append(event('expedition_terminal', f'e{index}', 'u', base + 1, {'run_id': f'r{index}', 'outcome': outcome}))
        for index in range(10):
            events.append(event('replay_observation', f'p{index}', 'u', base + 2, {'run_id': 'r0', 'speed': 4}, authority='SERVER_OBSERVED'))
        self.load([batch('runs', events)], as_of=base + 3)
        result = calculate(self.db, 'content_outcomes')
        row = result['rows'][0]
        self.assertEqual(row['starts'], 4)
        self.assertEqual(row['success'], 2)
        self.assertEqual(row['open'], 1)
        self.assertEqual(row['terminal_success_rate'], 2 / 3)
        self.assertEqual(row['start_success_rate'], 2 / 4)
        self.assertEqual(result['summary']['replay_observations'], 10)

    def test_f06_and_f07_economy_does_not_invent_gross(self):
        base = utc_ms(2026, 9, 4, 1)
        gross = [
            event('economy_detail_committed', 'in', 'buyer', base, {'transaction_id': 't1', 'coverage': 'GROSS', 'resource_id': 'gold', 'direction': 'IN', 'amount': 100, 'opening': 100, 'closing': 170}),
            event('economy_detail_committed', 'out', 'buyer', base, {'transaction_id': 't1', 'coverage': 'GROSS', 'resource_id': 'gold', 'direction': 'OUT', 'amount': 30}),
        ]
        net_only = {'kind': 'DE_ACCOUNT_JOURNAL', 'schemaVersion': 1, 'eventId': 'journal-1', 'worldId': 'w', 'environment': 'MAKER',
                    'profileCode': 'other', 'atUtcMs': base, 'changes': [{'path': 'gold', 'before': 0, 'after': 70, 'delta': 70}]}
        transfer = [
            event('economy_detail_committed', 'buy', 'buyer', base, {'transaction_id': 'buy', 'coverage': 'GROSS', 'resource_id': 'gold', 'direction': 'OUT', 'amount': 100, 'transfer_id': 'm1', 'cause': 'BUY'}),
            event('economy_detail_committed', 'sell', 'seller', base, {'transaction_id': 'sell', 'coverage': 'GROSS', 'resource_id': 'gold', 'direction': 'IN', 'amount': 95, 'transfer_id': 'm1', 'cause': 'SELL'}),
            event('economy_detail_committed', 'fee', 'seller', base, {'transaction_id': 'fee', 'coverage': 'GROSS', 'resource_id': 'gold', 'direction': 'OUT', 'amount': 5, 'transfer_id': 'm1', 'cause': 'FEE'}),
        ]
        self.load([batch('econ', gross + transfer), net_only], as_of=base + 1)
        result = calculate(self.db, 'economy')
        identities = result['summary']['identities']
        # The ledger identity must still join after ANALYTICS pseudonymization;
        # derive the expected HMAC independently of the importer's helper.
        scope = json.dumps(['w', 'MAKER'], separators=(',', ':'))
        reference_scope = json.dumps(['reference-v1', scope], separators=(',', ':'))
        reference_input = json.dumps([reference_scope, 't1'], separators=(',', ':')).encode('utf-8')
        transaction_id = hmac.new(SECRET.encode('utf-8'), reference_input, hashlib.sha256).hexdigest()
        self.assertTrue(any(row['transaction_id'] == transaction_id and row['ok'] for row in identities))
        # OUT 100 + IN 95 + a separate OUT 5 loses 10, not the declared fee 5.
        self.assertTrue(any(row['conservation'] == 'MISMATCH' and row['burn'] is None
                            and row['mint'] is None for row in result['summary']['transfers']))
        self.assertIn('CONSERVATION_MISMATCH', result['quality_flags'])
        self.assertGreater(next(row['net_only'] for row in result['rows'] if row['resource_id'] == 'gold'), 0)

    def test_f08_energy_and_f09_xp(self):
        base = utc_ms(2026, 9, 5, 1)
        events = [
            event('energy_change_observed', 'up', 'u', base, {'reason': 'LEVEL_UP', 'before': 5, 'after': 105, 'requested': 100, 'applied': 100}),
            event('energy_change_observed', 'spend', 'u', base + 1, {'reason': 'ENTRY', 'before': 105, 'after': 85, 'requested': 20, 'applied': 20}),
        ]
        for index, after in enumerate((10, 10, 4, 3)):
            before = 1
            events.append(event('character_xp_committed', f'x{index}', f'c{index}', base, {
                'character_id': f'c{index}', 'source_xp': 30, 'applied_xp': 25, 'level_before': before, 'level_after': after}))
            events.append(event('account_created', f'cu{index}', f'c{index}', base, {'created_at_utc_ms': base}))
        self.load([batch('growth', events)], as_of=base + 2)
        result = calculate(self.db, 'growth_energy', {'target_level': 10})
        self.assertEqual(result['summary']['energy_end'], 85)
        self.assertEqual(result['summary']['source_xp'], 120)
        self.assertEqual(result['summary']['applied_xp'], 100)
        self.assertEqual(result['summary']['capped_xp'], 20)
        self.assertEqual(result['summary']['reached'], 2)
        self.assertEqual(result['summary']['not_reached'], 2)

    def test_f10_unknown_commit_is_not_success_until_evidence(self):
        base = utc_ms(2026, 9, 6, 1)
        self.load([batch('cmd', [
            event('command_observed', 'unknown', 'u', base, {'phase': 'SERVER_RESULT', 'attempt_id': 'a1', 'outcome': 'UNKNOWN'}, authority='SERVER_OBSERVED'),
            event('command_observed', 'client', 'u', base, {'phase': 'CLIENT_RESPONSE', 'attempt_id': 'a1', 'outcome': 'OK'}, authority='CLIENT_REPORTED'),
        ])], as_of=base + 1)
        early = calculate(self.db, 'technical_quality')
        self.assertEqual(early['summary']['server_committed_ok'], 0)
        self.assertEqual(early['summary']['client_responses'], 1)

    def test_f11_storage_delta_and_union_windows(self):
        points = [(1, 1, 10), (2, 1, 15), (3, 1, 18), (4, 2, 0), (5, 2, 4)]
        db_path = self.output
        documents = [batch('empty', [event('account_created', 'c', 'u', 10, {'created_at_utc_ms': 10})])]
        for observed, generation, cumulative in points:
            documents.append({'kind': 'DE_LIVEOPS_HEALTH', 'schemaVersion': 1,
                              'sampleId': f'p{observed}', 'worldId': 'w', 'environment': 'MAKER',
                              'observedAtUtcMs': observed, 'omittedStorageBuckets': 0,
                              'storage': {'generation': generation, 'instanceToken': 1, 'instanceTokenKnown': True,
                                          'buckets': [{'methodName': 'GetAndWait', 'group': 'Get', 'attempts': cumulative}]}})
        import_documents(db_path, documents, 'ANALYTICS', SECRET, as_of=100)
        db = sqlite3.connect(db_path)
        for start, end in ((0, 60), (0, 60), (60, 120)):
            db.execute('''INSERT INTO activity_windows(scope,subject_key,connection_id,start_ms,end_ms,active_ms,watching_ms,idle_ms,unknown_ms,source_ref)
                          VALUES(?,?,?,?,?,0,0,0,0,?)''', ('scope', 'u', 'c', start, end, f'w{start}-{end}'))
        db.commit()
        db.close()
        self.db = open_ready(db_path)
        self.addCleanup(self.db.close)
        quality = calculate(self.db, 'technical_quality', {'from_utc_ms': 2, 'to_utc_ms': 6})
        self.assertEqual(quality['summary']['storage_delta'], 12)
        windows = calculate(self.db, 'activity_windows')
        self.assertEqual(windows['summary']['union_ms'], 120)
        self.assertEqual(windows['summary']['raw_sum_ms'], 180)

    def test_f13_collection_is_not_limited_to_a_page(self):
        items = [{'id': str(index), 'level': index} for index in range(31005)]
        document = {'kind': 'DE_ACCOUNT_EXPORT', 'schemaVersion': 1, 'exportId': 'ex', 'worldId': 'w', 'environment': 'MAKER',
                    'profileCode': 'owner', 'observedAtUtcMs': 10, 'complete': True, 'domains': {'Characters': {'status': 'READABLE', 'data': {'characters': items}}}}
        import_documents(self.output, [document], 'OWNER_INSPECTION', SECRET, as_of=10)
        self.db = open_ready(self.output)
        self.addCleanup(self.db.close)
        result = calculate(self.db, 'collection', {'min_value': 31000})
        self.assertEqual(result['matched'] if 'matched' in result else result['summary']['matched'], 5)
        self.assertEqual(result['rows'][0]['sort_value'], 31004)
        from analytics_metrics import result_csv
        full = calculate(self.db, 'collection')
        self.assertEqual(full['summary']['matched'], 31005)
        self.assertEqual(result_csv(full).count('\n'), 31006)

    def test_repeat_import_has_the_same_logical_fingerprint(self):
        document = batch('same', [event('account_created', 'c', 'u', 10, {'created_at_utc_ms': 10})])
        first = Path(self.temp.name) / 'a.sqlite'
        second = Path(self.temp.name) / 'b.sqlite'
        import_documents(first, [document], 'ANALYTICS', SECRET, as_of=10)
        import_documents(second, [document], 'ANALYTICS', SECRET, as_of=10)
        one = open_ready(first)
        two = open_ready(second)
        try:
            self.assertEqual(logical_fingerprint(one), logical_fingerprint(two))
        finally:
            one.close()
            two.close()

    def test_security_rejects_bad_batch_formula_and_package(self):
        bad = batch('bad', [event('account_created', 'c', 'u', 10, {'created_at_utc_ms': 10, 'token': 'x'})])
        with self.assertRaises(ContractError):
            validate_batch(bad)
        self.assertTrue(csv_row(['=1+1']).startswith('"\'=1+1"') or csv_row(['=1+1']).startswith("\"'=1+1\""))
        self.assertEqual(csv_row([-5]), '-5')
        truncated = Path(self.temp.name) / 'broken.zip'
        truncated.write_bytes(b'not-a-zip')
        with self.assertRaises(Exception):
            verify_package(truncated)


class PackageTests(unittest.TestCase):
    def test_package_roundtrip_and_source_unchanged(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        source = Path(temp.name) / 'liveops.sqlite'
        from collector import Archive
        archive = Archive(source)
        archive.ingest({'kind': 'DE_ACCOUNT_JOURNAL', 'schemaVersion': 1, 'eventId': 'j', 'worldId': 'w', 'environment': 'MAKER',
                        'profileCode': 'p', 'atUtcMs': 10, 'changes': [{'path': 'gold', 'delta': 1, 'before': 1, 'after': 2}]})
        before = hashlib.sha256(source.read_bytes()).hexdigest()
        secret = Path(temp.name) / 'key.txt'
        secret.write_text(SECRET, encoding='utf-8')
        package = Path(temp.name) / 'out.zip'
        build_package(source, package, 'ANALYTICS', SECRET, 'w', 'MAKER', ROOT)
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), before)
        manifest = verify_package(package)
        self.assertEqual(manifest['completion_state'], 'FINALIZED')
        names = __import__('zipfile').ZipFile(package).namelist()
        self.assertFalse(any('support' in name.lower() for name in names))
        self.assertNotIn(SECRET, Path(package).read_text(encoding='latin1'))

    def test_package_contains_its_html_scripts_and_demo_dependency(self):
        class ScriptSources(HTMLParser):
            def __init__(self):
                super().__init__()
                self.sources = []

            def handle_starttag(self, tag, attrs):
                if tag == 'script':
                    source = dict(attrs).get('src')
                    if source:
                        self.sources.append(source)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'liveops.sqlite'
            from collector import Archive
            Archive(source).ingest(batch('packaged', [
                event('account_created', 'created', 'synthetic-user', 10, {'created_at_utc_ms': 10}),
            ]))
            package = root / 'out.zip'
            build_package(source, package, 'ANALYTICS', SECRET, 'w', 'MAKER', ROOT)
            verify_package(package)
            extracted = root / 'extracted'
            with zipfile.ZipFile(package) as archive:
                parser = ScriptSources()
                parser.feed(archive.read('app/index.html').decode('utf-8'))
                for script in parser.sources:
                    with self.subTest(script=script):
                        self.assertIn('app/' + script, archive.namelist())
                archive.extractall(extracted)
            # A fresh interpreter prevents the checkout's imports from hiding a
            # missing module in the actual downloadable package.
            completed = subprocess.run([
                sys.executable, '-I', '-B', '-c',
                "import sys; from pathlib import Path; sys.path.insert(0, str(Path.cwd())); "
                "from analytics_demo import build_demo; from analytics_store import open_ready; "
                "build_demo('synthetic.sqlite'); db = open_ready('synthetic.sqlite'); "
                "assert db.execute('SELECT COUNT(*) FROM users').fetchone()[0] >= 100; db.close()",
            ], cwd=extracted / 'app', capture_output=True, text=True, timeout=15)
            self.assertEqual(completed.returncode, 0, completed.stderr)


class HttpReportRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        path = self.root / 'analytics.sqlite'
        items = [{'id': f'character-{index:03d}', 'level': index} for index in range(135)]
        document = {
            'kind': 'DE_ACCOUNT_EXPORT', 'schemaVersion': 1, 'exportId': 'synthetic-collection',
            'worldId': 'w', 'environment': 'MAKER', 'profileCode': 'synthetic-owner',
            'observedAtUtcMs': 10, 'complete': True,
            'domains': {'Characters': {'status': 'READABLE', 'data': {'characters': items}}},
        }
        import_documents(path, [document], 'OWNER_INSPECTION', SECRET, as_of=10)
        from analytics_http import Viewer, make_handler
        from http.server import ThreadingHTTPServer
        self.viewer = Viewer(self.root, path, idle_seconds=0)
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.viewer))
        self.viewer.server = self.server
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)

    def stop_server(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()

    def request(self, route, payload):
        request = urllib.request.Request(
            f'http://127.0.0.1:{self.server.server_port}' + route,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'X-Analytics-Capability': self.viewer.capability},
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            return json.load(response)

    def test_screen_pages_stay_bounded_without_missing_or_duplicate_rows(self):
        payload = {'metric_id': 'collection', 'filters': {}, 'page_size': 100}
        first = self.request('/api/query', payload)
        self.assertEqual(first['matched'], 135)
        self.assertEqual(len(first['rows']), 100)
        second = self.request('/api/query', dict(payload, cursor=first['next_cursor']))
        self.assertEqual(len(second['rows']), 35)
        self.assertIsNone(second['next_cursor'])
        self.assertEqual([row['item_id'] for row in first['rows'] + second['rows']],
                         [f'character-{index:03d}' for index in reversed(range(135))])

    def test_csv_exports_all_rows_even_with_a_display_cursor(self):
        for paging in ({}, {'page_size': 10, 'cursor': '100'}):
            with self.subTest(paging=paging):
                result = self.request('/api/reports/create', {
                    'metric_id': 'collection', 'filters': {}, 'format': 'csv', **paging,
                })
                rows = list(csv.DictReader(io.StringIO(result['body'])))
                self.assertEqual(len(rows), 135)
                self.assertEqual([row['item_id'] for row in rows],
                                 [f'character-{index:03d}' for index in reversed(range(135))])

    def test_csv_exports_the_complete_filtered_result(self):
        result = self.request('/api/reports/create', {
            'metric_id': 'collection', 'filters': {'min_value': 10, 'max_value': 130}, 'format': 'csv',
        })
        rows = list(csv.DictReader(io.StringIO(result['body'])))
        self.assertEqual([row['item_id'] for row in rows],
                         [f'character-{index:03d}' for index in reversed(range(10, 131))])

    def test_html_exports_all_rows_not_only_a_preview(self):
        class ReportRows(HTMLParser):
            def __init__(self):
                super().__init__()
                self.in_pre = False
                self.value = ''
                self.rows = []

            def handle_starttag(self, tag, attrs):
                if tag == 'pre':
                    self.in_pre = True
                    self.value = ''

            def handle_data(self, value):
                if self.in_pre:
                    self.value += value

            def handle_endtag(self, tag):
                if tag == 'pre':
                    self.in_pre = False
                    value = json.loads(self.value)
                    if isinstance(value, dict) and 'item_id' in value:
                        self.rows.append(value['item_id'])

        result = self.request('/api/reports/create', {
            'metric_id': 'collection', 'filters': {}, 'format': 'html',
        })
        parser = ReportRows()
        parser.feed(result['body'])
        self.assertEqual(parser.rows, [f'character-{index:03d}' for index in reversed(range(135))])


class HttpTests(unittest.TestCase):
    def test_query_requires_capability_and_host(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'data.sqlite'
        import_documents(path, [batch('h', [event('account_created', 'c', 'u', 10, {'created_at_utc_ms': 10})])], 'ANALYTICS', SECRET, as_of=10)
        from analytics_http import Viewer, make_handler
        from http.server import ThreadingHTTPServer
        viewer = Viewer(ROOT, path, idle_seconds=0)
        server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(viewer))
        viewer.server = server
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        url = f'http://127.0.0.1:{server.server_port}/api/query'
        body = json.dumps({'metric_id': 'overview', 'filters': {}}).encode()
        denied = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json', 'Host': f'127.0.0.1:{server.server_port}'})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(denied, timeout=3)
        self.assertEqual(error.exception.code, 403)
        allowed = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json', 'Host': f'127.0.0.1:{server.server_port}', 'X-Analytics-Capability': viewer.capability})
        with urllib.request.urlopen(allowed, timeout=3) as response:
            payload = json.load(response)
        self.assertEqual(payload['summary']['new_users'], 1)
        foreign = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json', 'Host': 'evil.test', 'X-Analytics-Capability': viewer.capability})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(foreign, timeout=3)
        self.assertEqual(error.exception.code, 400)


if __name__ == '__main__':
    unittest.main()
