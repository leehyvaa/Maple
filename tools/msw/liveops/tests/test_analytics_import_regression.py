"""Importer regressions using synthetic records, never a live account/database."""
import contextlib
import copy
import hashlib
import hmac
import io
import itertools
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import analytics
from analytics_contracts import canonical, subject_key, validate_batch
from analytics_export import build_package, verify_package
from analytics_metrics import calculate
from analytics_store import import_documents, open_ready


SECRET = 'synthetic-import-regression-key-32chars'
PROFILE = 'PRIVATE_ACCOUNT_QZ918'
NICKNAME = 'PRIVATE_NICKNAME_QZ918'
SAVE_ONLY = 'PRIVATE_SAVE_ONLY_QZ918'


def event(name, identity, when, payload, **extra):
    return dict(event_name=name, event_version=1, event_id=identity,
                source_authority='SERVER_COMMITTED', subject_ref=PROFILE,
                occurred_at_utc_ms=when, payload=payload, **extra)


def batch(identity, events):
    return dict(kind='DE_ANALYTICS_BATCH', schemaVersion=1, batchId=identity,
                worldId='w', environment='MAKER', producerBootId=PROFILE + ':boot',
                events=events)


def run_events():
    run = PROFILE + ':run'
    return [
        event('expedition_entry_result', PROFILE + ':entry', 10,
              dict(dungeon_id='dungeon-test', mode='STANDARD', run_id=run,
                   outcome='STARTED'), balance_version='balance-test'),
        event('expedition_terminal', PROFILE + ':terminal', 20,
              dict(run_id=run, outcome='DEFEAT')),
        event('settlement_committed', PROFILE + ':settlement', 30,
              dict(run_id=run, settlement_id=PROFILE + ':receipt', outcome='DEFEAT')),
    ]


def private_documents():
    common = dict(schemaVersion=1, worldId='w', environment='MAKER', profileCode=PROFILE)
    events = [event('account_created', PROFILE + ':created', 1, dict(created_at_utc_ms=1))]
    events += run_events()
    events += [
        event('command_observed', PROFILE + ':command', 40,
              dict(phase='SERVER_RESULT', attempt_id=PROFILE + ':attempt', outcome='OK'),
              request_id=PROFILE + ':request', operation_id=PROFILE + ':operation'),
        event('economy_detail_committed', PROFILE + ':gross', 50,
              dict(transaction_id=PROFILE + ':transaction', coverage='GROSS',
                   resource_id='gold', direction='IN', amount=7,
                   transfer_id=PROFILE + ':transfer')),
        event('character_xp_committed', PROFILE + ':xp', 60,
              dict(character_id=PROFILE + ':character', source_xp=10, applied_xp=10,
                   level_before=1, level_after=2)),
        event('activity_window', PROFILE + ':window', 70,
              dict(start_ms=60, end_ms=70, active_ms=10, watching_ms=0, idle_ms=0, unknown_ms=0),
              connection_id=PROFILE + ':connection'),
    ]
    return [
        batch(PROFILE + ':batch', events),
        dict(common, kind='DE_ACCOUNT_JOURNAL', eventId=PROFILE + ':journal', atUtcMs=80,
             changes=[dict(path='gold', delta=3, before=7, after=10, private_extra=SAVE_ONLY)]),
        dict(common, kind='DE_ACCOUNT_ACTIVITY', eventId=PROFILE + ':day', dayUtc=0,
             atUtcMs=90, createdAtUtcMs=1),
        dict(common, kind='DE_ACCOUNT_EXPORT', exportId=PROFILE + ':export',
             scanId=PROFILE + ':scan', observedAtUtcMs=100, complete=True,
             nickname=NICKNAME, private_extra=SAVE_ONLY, domains={
                 'Characters': {'data': {'characters': {
                     PROFILE + ':character': {'id': PROFILE + ':character', 'level': 2, 'name': NICKNAME},
                 }}},
                 'Inventory': {'data': {'items': [
                     {'id': PROFILE + ':equipment', 'level': 3, 'private_extra': SAVE_ONLY},
                 ]}},
                 'RunHistory': {'data': {'entries': {
                     PROFILE + ':history': {'runId': PROFILE + ':run', 'dungeonId': 'dungeon-test',
                                            'settlementOutcome': 'DEFEAT'},
                 }}},
                 'PrivateSave': {'data': {'unrestricted': SAVE_ONLY}},
             }),
        dict(common, kind='DE_ACCOUNT_EXPORT_FAILURE', eventId=PROFILE + ':failure',
             observedAtUtcMs=101, code='READ_FAILED', private_extra=SAVE_ONLY),
        dict(common, kind='DE_LIVEOPS_HEALTH', sampleId=PROFILE + ':health',
             observedAtUtcMs=102, profiles={PROFILE: {'nickname': NICKNAME}},
             groups=[dict(operation='SAVE', code='OK', successes=1, failures=0,
                          latencyCount=1, latencyTotalMs=5, private_extra=SAVE_ONLY)],
             storage=dict(generation=1, private_extra=SAVE_ONLY,
                          buckets=[dict(attempts=1, profileCode=PROFILE)])),
    ]


class ImportRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def load(self, documents, name='analytics', profile='ANALYTICS'):
        path = self.root / (name + '.sqlite')
        import_documents(path, documents, profile, SECRET, as_of=100)
        db = open_ready(path)
        self.addCleanup(db.close)
        return path, db

    def test_run_projection_is_independent_of_delivery_order(self):
        for index, ordered in enumerate(itertools.permutations(run_events())):
            with self.subTest(order=[item['event_name'] for item in ordered]):
                _, db = self.load([batch(str(n), [item]) for n, item in enumerate(ordered)],
                                  name=str(index), profile='OWNER_INSPECTION')
                run = dict(db.execute('SELECT * FROM runs').fetchone())
                self.assertEqual((run['started_at_ms'], run['ended_at_ms'], run['settled_at_ms']),
                                 (10, 20, 30))
                self.assertEqual((run['dungeon_id'], run['mode'], run['balance_version'], run['outcome']),
                                 ('dungeon-test', 'STANDARD', 'balance-test', 'DEFEAT'))
                rows = calculate(db, 'content_outcomes', {'dungeon_ids': ['dungeon-test']})['rows']
                self.assertEqual(len(rows), 1)
                self.assertEqual((rows[0]['starts'], rows[0]['defeat'], rows[0]['open']), (1, 1, 0))

    def test_late_entry_preserves_terminal_without_inventing_settlement(self):
        entries = run_events()
        _, db = self.load([batch('terminal-first', [entries[1], entries[0]])])
        run = db.execute('SELECT * FROM runs').fetchone()
        self.assertEqual(run['started_at_ms'], 10)
        self.assertEqual(run['ended_at_ms'], 20)
        self.assertIsNone(run['settled_at_ms'])
        self.assertEqual(run['outcome'], 'DEFEAT')

    def test_missing_entry_remains_unknown(self):
        _, db = self.load([batch('no-entry', [run_events()[1]])])
        run = db.execute('SELECT * FROM runs').fetchone()
        self.assertIsNone(run['started_at_ms'])
        self.assertIsNone(run['dungeon_id'])
        self.assertEqual(run['outcome'], 'DEFEAT')

    def test_envelope_references_reach_events_growth_and_activity_for_both_profiles(self):
        scope = canonical(['w', 'MAKER'])
        run_id = PROFILE + ':run'
        connection_id = PROFILE + ':connection'
        operation_id = PROFILE + ':operation'
        boot_id = PROFILE + ':event-boot'
        entries = [run_events()[0],
                   event('character_xp_committed', PROFILE + ':xp-linked', 40,
                         dict(character_id=PROFILE + ':character', source_xp=10, applied_xp=10,
                              level_before=1, level_after=2), run_id=run_id,
                         operation_id=operation_id, connection_id=connection_id,
                         producer_boot_id=boot_id, producer_seq=0, build_id='build-test',
                         level_at_event=0, play_mode='STANDARD'),
                   event('expedition_progress_committed', PROFILE + ':progress-linked', 41,
                         dict(level_before=1, level_after=2, levelup_count=1), run_id=run_id),
                   event('activity_window', PROFILE + ':window-linked', 50,
                         dict(start_ms=40, end_ms=50, active_ms=10, watching_ms=0, idle_ms=0,
                              unknown_ms=0), connection_id=connection_id)]
        documents = [batch('envelope-references', entries)]
        before = copy.deepcopy(documents)
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            with self.subTest(profile=profile):
                _, db = self.load(documents, name=profile, profile=profile)

                def expected_reference(value):
                    if profile == 'OWNER_INSPECTION':
                        return value
                    message = canonical([canonical(['reference-v1', scope]), value]).encode('utf-8')
                    return hmac.new(SECRET.encode('utf-8'), message, hashlib.sha256).hexdigest()

                xp = db.execute("SELECT * FROM events WHERE event_name='character_xp_committed'").fetchone()
                for field, value in (('run_id', run_id), ('connection_id', connection_id),
                                     ('operation_id', operation_id), ('producer_boot_id', boot_id)):
                    with self.subTest(field=field):
                        self.assertEqual(xp[field], expected_reference(value))
                self.assertEqual((xp['producer_seq'], xp['level_at_event'], xp['build_id'], xp['play_mode']),
                                 (0, 0, 'build-test', 'STANDARD'))
                self.assertEqual([row[0] for row in db.execute('SELECT run_id FROM growth_changes')],
                                 [expected_reference(run_id), expected_reference(run_id)])
                self.assertEqual(db.execute('SELECT connection_id FROM activity_windows').fetchone()[0],
                                 expected_reference(connection_id))
                raw = json.loads(db.execute('SELECT body_json FROM raw_records').fetchone()[0])
                self.assertEqual(raw['events'][1]['run_id'], xp['run_id'])
                self.assertEqual(raw['events'][1]['connection_id'], xp['connection_id'])
                entry = db.execute("SELECT * FROM events WHERE event_name='expedition_entry_result'").fetchone()
                self.assertEqual(entry['producer_boot_id'], expected_reference(PROFILE + ':boot'))
                self.assertIsNone(entry['connection_id'])
                self.assertIsNone(entry['operation_id'])
        self.assertEqual(documents, before)

    def test_analytics_does_not_write_identifiers_or_full_save_even_to_raw(self):
        documents = private_documents()
        before = copy.deepcopy(documents)
        path, db = self.load(documents)
        payload = path.read_bytes()
        for private in (PROFILE, NICKNAME, SAVE_ONLY, SECRET):
            with self.subTest(private=private):
                self.assertFalse(private.encode('utf-8') in payload, 'Private value remains in analytics SQLite')
        self.assertEqual(documents, before)
        scope = canonical(['w', 'MAKER'])
        subjects = list(db.execute('SELECT subject_key,display_label FROM users'))
        self.assertEqual([(row[0], row[1]) for row in subjects], [(subject_key(SECRET, scope, PROFILE), '')])
        self.assertEqual(db.execute('SELECT COUNT(*) FROM collection_items').fetchone()[0], 2)
        self.assertEqual(db.execute('SELECT SUM(net) FROM economy_transactions').fetchone()[0], 10)
        self.assertEqual(db.execute('SELECT COUNT(*) FROM runs').fetchone()[0], 1)
        raw = [json.loads(row[0]) for row in db.execute('SELECT body_json FROM raw_records')]
        safe_batch = next(item for item in raw if item['kind'] == 'DE_ANALYTICS_BATCH')
        validate_batch(safe_batch)
        for item in safe_batch['events']:
            self.assertEqual(item['subject_ref'], subjects[0][0])
        safe_entry = next(item for item in safe_batch['events'] if item['event_name'] == 'expedition_entry_result')
        self.assertEqual(safe_entry['payload']['run_id'], db.execute('SELECT run_id FROM runs').fetchone()[0])
        safe_xp = next(item for item in safe_batch['events'] if item['event_name'] == 'character_xp_committed')
        character_id = db.execute("SELECT item_id FROM collection_items WHERE item_kind='character'").fetchone()[0]
        self.assertEqual(safe_xp['payload']['character_id'], character_id)
        self.assertEqual(db.execute('SELECT target_id FROM growth_changes').fetchone()[0], character_id)
        self.assertEqual(db.execute('SELECT successes FROM metric_windows WHERE producer=?', ('SAVE',)).fetchone()[0], 1)
        self.assertEqual(db.execute("SELECT count FROM quality_intervals WHERE reason='EXPLICIT_FAILURE'").fetchone()[0], 1)
        exported = next(item for item in raw if item['kind'] == 'DE_ACCOUNT_EXPORT')
        self.assertNotIn('domains', exported)
        self.assertNotIn('private_extra', exported)

    def test_owner_inspection_keeps_approved_account_details(self):
        documents = private_documents()
        _, db = self.load(documents, profile='OWNER_INSPECTION')
        raw = json.loads(db.execute("SELECT body_json FROM raw_records WHERE source_kind='DE_ACCOUNT_EXPORT'").fetchone()[0])
        self.assertEqual(raw, next(item for item in documents if item['kind'] == 'DE_ACCOUNT_EXPORT'))
        self.assertEqual(db.execute('SELECT display_label FROM users').fetchone()[0], PROFILE)
        self.assertEqual(db.execute("SELECT item_id FROM collection_items WHERE item_kind='character'").fetchone()[0],
                         PROFILE + ':character')

    def test_package_enforces_profile_without_mutating_collector(self):
        from collector import Archive
        source = self.root / 'collector.sqlite'
        archive = Archive(source)
        for document in private_documents():
            archive.ingest(document)
        before = hashlib.sha256(source.read_bytes()).hexdigest()
        package = self.root / 'analytics.zip'
        build_package(source, package, 'ANALYTICS', SECRET, 'w', 'MAKER', ROOT)
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), before)
        self.assertEqual(verify_package(package)['completion_state'], 'FINALIZED')
        with zipfile.ZipFile(package) as zipped:
            data = zipped.read('data/analytics.sqlite')
            for private in (PROFILE, NICKNAME, SAVE_ONLY, SECRET):
                with self.subTest(private=private):
                    self.assertFalse(private.encode('utf-8') in data, 'Private value remains in packaged SQLite')


class ImportScopeIsolationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    @staticmethod
    def document(identity, world, environment):
        return dict(kind='DE_ACCOUNT_JOURNAL', schemaVersion=1, eventId=identity,
                    worldId=world, environment=environment, profileCode='synthetic-scope-user',
                    atUtcMs=10, changes=[])

    def documents(self):
        return [
            self.document('w1-maker', 'w1', 'MAKER'),
            self.document('w2-maker', 'w2', 'MAKER'),
            self.document('w1-published', 'w1', 'PUBLISHED'),
        ]

    @staticmethod
    def stored_scopes(db):
        return sorted((doc['worldId'], doc['environment']) for doc in
                      (json.loads(row[0]) for row in db.execute('SELECT body_json FROM raw_records')))

    def assert_import_scope(self, name, documents, expected, **scope):
        path = self.root / (name + '.sqlite')
        before = copy.deepcopy(documents)
        result = import_documents(path, documents, 'OWNER_INSPECTION', '', **scope)
        self.assertEqual(documents, before)
        self.assertEqual(result['counts']['accepted'], len(expected))
        self.assertEqual(result['counts']['excluded'], len(self.documents()) - len(expected))
        db = open_ready(path)
        try:
            self.assertEqual(self.stored_scopes(db), sorted(expected))
        finally:
            db.close()

    def test_partial_and_complete_scope_filters_are_independent(self):
        documents = self.documents()
        cases = [
            ('environment-only', dict(environment='MAKER'), [('w1', 'MAKER'), ('w2', 'MAKER')]),
            ('world-only', dict(world='w1'), [('w1', 'MAKER'), ('w1', 'PUBLISHED')]),
            ('both', dict(world='w1', environment='MAKER'), [('w1', 'MAKER')]),
            ('none', {}, [('w1', 'MAKER'), ('w2', 'MAKER'), ('w1', 'PUBLISHED')]),
        ]
        for name, scope, expected in cases:
            with self.subTest(name=name):
                self.assert_import_scope(name, documents, expected, **scope)

    def test_nested_bundle_applies_partial_scope_to_each_document(self):
        documents = self.documents()
        bundle = {'kind': 'DE_LIVEOPS_BUNDLE', 'schemaVersion': 1, 'documents': documents}
        path = self.root / 'bundle.sqlite'
        before = copy.deepcopy(bundle)
        result = import_documents(path, [bundle], 'OWNER_INSPECTION', '', environment='MAKER')
        self.assertEqual(bundle, before)
        self.assertEqual((result['counts']['accepted'], result['counts']['excluded']), (2, 1))
        db = open_ready(path)
        try:
            self.assertEqual(self.stored_scopes(db), [('w1', 'MAKER'), ('w2', 'MAKER')])
        finally:
            db.close()

    def test_cli_json_and_ndjson_honor_partial_scope(self):
        cases = [
            ('json', ['--environment', 'MAKER'], [('w1', 'MAKER'), ('w2', 'MAKER')]),
            ('ndjson', ['--world', 'w1'], [('w1', 'MAKER'), ('w1', 'PUBLISHED')]),
        ]
        for suffix, scope_args, expected in cases:
            with self.subTest(suffix=suffix):
                source = self.root / ('scope.' + suffix)
                documents = self.documents()
                if suffix == 'ndjson':
                    source.write_text('\n'.join(json.dumps(doc, separators=(',', ':')) for doc in documents) + '\n',
                                      encoding='utf-8')
                else:
                    source.write_text(json.dumps(documents), encoding='utf-8')
                output = self.root / ('cli-' + suffix + '.sqlite')
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout):
                    code = analytics.main([
                        'import', '--input', str(source), '--output', str(output),
                        '--profile', 'OWNER_INSPECTION', *scope_args,
                    ])
                self.assertEqual(code, 0, stdout.getvalue())
                payload = json.loads(stdout.getvalue())
                self.assertEqual(payload['counts']['accepted'], len(expected))
                self.assertEqual(payload['counts']['excluded'], len(documents) - len(expected))
                db = open_ready(output)
                try:
                    self.assertEqual(self.stored_scopes(db), sorted(expected))
                finally:
                    db.close()


class ImportOutputCollisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def document(self, identity):
        return batch(identity, [event('account_created', identity + ':created', 10,
                                      {'created_at_utc_ms': 10})])

    def write_source(self, directory, name, identity):
        path = directory / name
        document = self.document(identity)
        if path.suffix == '.ndjson':
            path.write_text(json.dumps(document, separators=(',', ':')) + '\n', encoding='utf-8')
        else:
            path.write_text(json.dumps(document), encoding='utf-8')
        return path

    def write_key(self, directory, name='subject.key'):
        path = directory / name
        path.write_text(SECRET, encoding='utf-8')
        return path

    def cli_import(self, source, output, key):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = analytics.main([
                'import', '--input', str(source), '--output', str(output),
                '--profile', 'ANALYTICS', '--subject-key', str(key),
            ])
        return code, json.loads(stdout.getvalue())

    def assert_collision_preserves(self, source, output, key, protected):
        before = {Path(path): hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in protected}
        code, payload = self.cli_import(source, output, key)
        self.assertEqual(code, 2)
        self.assertEqual(payload, {'ok': False, 'code': 'IMPORT_OUTPUT_COLLISION'})
        after = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in before}
        self.assertEqual(after, before)

    def test_import_refuses_input_key_and_partial_output_collisions(self):
        for name in ('source.json', 'source.ndjson'):
            with self.subTest(case='direct-input', name=name):
                directory = self.root / name.replace('.', '-')
                directory.mkdir()
                source = self.write_source(directory, name, name)
                key = self.write_key(directory)
                self.assert_collision_preserves(source, source, key, (source, key))

        direct_key_dir = self.root / 'direct-key'
        direct_key_dir.mkdir()
        source = self.write_source(direct_key_dir, 'source.json', 'direct-key')
        key = self.write_key(direct_key_dir)
        self.assert_collision_preserves(source, key, key, (source, key))

        partial_source_dir = self.root / 'partial-source'
        partial_source_dir.mkdir()
        output = partial_source_dir / 'analytics.sqlite'
        source = Path(str(output) + '.partial')
        source.write_text(json.dumps(self.document('partial-source')), encoding='utf-8')
        key = self.write_key(partial_source_dir)
        self.assert_collision_preserves(source, output, key, (source, key))

        partial_key_dir = self.root / 'partial-key'
        partial_key_dir.mkdir()
        source = self.write_source(partial_key_dir, 'source.json', 'partial-key')
        output = partial_key_dir / 'analytics.sqlite'
        key = Path(str(output) + '.partial')
        key.write_text(SECRET, encoding='utf-8')
        self.assert_collision_preserves(source, output, key, (source, key))

    def test_import_resolves_aliases_and_keeps_distinct_paths_working(self):
        alias_dir = self.root / 'alias'
        alias_dir.mkdir()
        source = self.write_source(alias_dir, 'source.json', 'alias')
        key = self.write_key(alias_dir)
        nested = alias_dir / 'nested'
        nested.mkdir()
        old_cwd = Path.cwd()
        try:
            os.chdir(alias_dir)
            self.assert_collision_preserves(Path('source.json'), Path('nested') / '..' / 'source.json',
                                            Path('subject.key'), (source, key))
        finally:
            os.chdir(old_cwd)

        normal_dir = self.root / 'normal'
        normal_dir.mkdir()
        normal_source = self.write_source(normal_dir, 'source.json', 'normal')
        normal_key = self.write_key(normal_dir)
        normal_output = normal_dir / 'analytics.sqlite'
        code, payload = self.cli_import(normal_source, normal_output, normal_key)
        self.assertEqual(code, 0)
        self.assertTrue(payload['ok'])
        db = open_ready(normal_output)
        try:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM events').fetchone()[0], 1)
        finally:
            db.close()

    def test_collision_refusal_preserves_existing_ready_output(self):
        source = self.write_source(self.root, 'first.json', 'first')
        key = self.write_key(self.root, 'first.key')
        output = self.root / 'ready.sqlite'
        self.assertEqual(self.cli_import(source, output, key)[0], 0)
        ready_before = hashlib.sha256(output.read_bytes()).hexdigest()

        replacement = self.write_source(self.root, 'replacement.json', 'replacement')
        protected_key = Path(str(output) + '.partial')
        protected_key.write_text(SECRET, encoding='utf-8')
        key_before = hashlib.sha256(protected_key.read_bytes()).hexdigest()
        code, payload = self.cli_import(replacement, output, protected_key)
        self.assertEqual(code, 2)
        self.assertEqual(payload, {'ok': False, 'code': 'IMPORT_OUTPUT_COLLISION'})
        self.assertEqual(hashlib.sha256(output.read_bytes()).hexdigest(), ready_before)
        self.assertEqual(hashlib.sha256(protected_key.read_bytes()).hexdigest(), key_before)


class NativeRunHistoryProjectionTests(unittest.TestCase):
    """Native history has separate runId and settlementId; never count both."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sequence = 0

    def history(self):
        document = copy.deepcopy(private_documents()[3])
        entries = document['domains']['RunHistory']['data']['entries']
        entry = next(iter(entries.values()))
        # SettlementLogic.EnsureSettlement and SupportUpdateHistory persist
        # both fields, unlike the older runId-only import fixture.
        entry['settlementId'] = 'settlement:' + entry['runId']
        entry['settlementAtUtcMs'] = 30
        entry['winner'] = 'MONSTER'
        entry['balanceVersion'] = 'balance-test'
        document['domains']['RunHistory']['data']['entries'] = {
            'schemaVersion': 1, entry['settlementId']: entry}
        return document

    def load(self, documents, profile):
        self.sequence += 1
        path = self.root / f'native-history-{self.sequence}.sqlite'
        original = copy.deepcopy(documents)
        import_documents(path, documents, profile, SECRET, as_of=100)
        self.assertEqual(documents, original)
        if profile == 'ANALYTICS':
            for private in (PROFILE, NICKNAME, SAVE_ONLY, SECRET):
                self.assertNotIn(private.encode('utf-8'), path.read_bytes())
        db = open_ready(path)
        self.addCleanup(db.close)
        return db

    def test_native_receipt_and_run_ids_merge_in_every_delivery_order(self):
        events = run_events()
        events[2]['payload']['settlement_id'] = 'settlement:' + PROFILE + ':run'
        documents = [batch('native-' + str(i), [row]) for i, row in enumerate(events)]
        documents.append(self.history())
        for profile in ('OWNER_INSPECTION', 'ANALYTICS'):
            for order, ordered in enumerate(itertools.permutations(documents)):
                with self.subTest(profile=profile, order=order):
                    db = self.load(list(ordered), profile)
                    runs = db.execute('SELECT * FROM runs').fetchall()
                    self.assertEqual(len(runs), 1)
                    row = runs[0]
                    self.assertEqual((row['started_at_ms'], row['ended_at_ms'], row['settled_at_ms']),
                                     (10, 20, 30))
                    self.assertEqual((row['mode'], row['dungeon_id'], row['balance_version'], row['outcome']),
                                     ('STANDARD', 'dungeon-test', 'balance-test', 'DEFEAT'))
                    result = calculate(db, 'content_outcomes')['rows']
                    self.assertEqual(len(result), 1)
                    self.assertEqual((result[0]['starts'], result[0]['defeat'], result[0]['open']), (1, 1, 0))

    def test_history_completes_observed_start_when_terminal_event_is_missing(self):
        documents = [batch('start-only', [run_events()[0]]), self.history()]
        for profile in ('OWNER_INSPECTION', 'ANALYTICS'):
            for ordered in (documents, list(reversed(documents))):
                with self.subTest(profile=profile, history_first=ordered[0]['kind'] == 'DE_ACCOUNT_EXPORT'):
                    db = self.load(ordered, profile)
                    runs = db.execute('SELECT * FROM runs').fetchall()
                    self.assertEqual(len(runs), 1)
                    self.assertEqual((runs[0]['started_at_ms'], runs[0]['outcome'], runs[0]['terminal_known']),
                                     (10, 'DEFEAT', 1))
                    # Snapshot time is not an invented event/end/settlement time.
                    self.assertIsNone(runs[0]['ended_at_ms'])
                    self.assertIsNone(runs[0]['settled_at_ms'])
                    rows = calculate(db, 'content_outcomes', {'from_utc_ms': 5, 'to_utc_ms': 15})['rows']
                    self.assertEqual((rows[0]['starts'], rows[0]['defeat'], rows[0]['open']), (1, 1, 0))

    def test_history_fills_missing_dungeon_but_never_invents_a_start(self):
        documents = [batch('settlement-only', [run_events()[2]]), self.history()]
        for profile in ('OWNER_INSPECTION', 'ANALYTICS'):
            for ordered in (documents, list(reversed(documents))):
                with self.subTest(profile=profile, history_first=ordered[0]['kind'] == 'DE_ACCOUNT_EXPORT'):
                    db = self.load(ordered, profile)
                    runs = db.execute('SELECT * FROM runs').fetchall()
                    self.assertEqual(len(runs), 1)
                    self.assertEqual((runs[0]['dungeon_id'], runs[0]['balance_version']),
                                     ('dungeon-test', 'balance-test'))
                    self.assertIsNone(runs[0]['started_at_ms'])
                    result = calculate(db, 'content_outcomes', {'dungeon_ids': ['dungeon-test']})
                    self.assertEqual(sum(row['defeat'] for row in result['rows']), 1)
                    self.assertEqual(calculate(db, 'content_outcomes', {'from_utc_ms': 0})['rows'], [])

    def test_history_does_not_overwrite_explicit_terminal_result(self):
        terminal = run_events()[1]
        terminal['payload']['outcome'] = 'SUCCESS'
        documents = [batch('explicit-terminal', [run_events()[0], terminal]), self.history()]
        for profile in ('OWNER_INSPECTION', 'ANALYTICS'):
            for ordered in (documents, list(reversed(documents))):
                with self.subTest(profile=profile, history_first=ordered[0]['kind'] == 'DE_ACCOUNT_EXPORT'):
                    db = self.load(ordered, profile)
                    runs = db.execute('SELECT * FROM runs').fetchall()
                    self.assertEqual(len(runs), 1)
                    self.assertEqual((runs[0]['outcome'], runs[0]['ended_at_ms']), ('SUCCESS', 20))

    def test_native_history_cause_does_not_mask_known_settlement_outcome(self):
        # Native history stores injury/exit causes, while typed analytics events
        # use the registered terminal categories. Delivery order cannot turn a
        # known typed defeat/escape/cancel back into an unclassified cause.
        for cause, expected in (('MONSTER_DEFEAT', 'DEFEAT'),
                                ('EMERGENCY_ESCAPE', 'ESCAPE'),
                                ('ABANDON_RUN', 'CANCEL'), ('UNKNOWN', 'DEFEAT')):
            history = self.history()
            entry = next(row for row in history['domains']['RunHistory']['data']['entries'].values()
                         if isinstance(row, dict))
            entry['settlementOutcome'] = cause
            settled = run_events()[2]
            settled['payload']['outcome'] = expected
            documents = [batch('typed-outcome', [run_events()[0], settled]), history]
            for profile in ('OWNER_INSPECTION', 'ANALYTICS'):
                for ordered in (documents, list(reversed(documents))):
                    with self.subTest(cause=cause, profile=profile,
                                      history_first=ordered[0]['kind'] == 'DE_ACCOUNT_EXPORT'):
                        db = self.load(ordered, profile)
                        runs = db.execute('SELECT * FROM runs').fetchall()
                        self.assertEqual(len(runs), 1)
                        self.assertEqual(runs[0]['outcome'], expected)
                        row = calculate(db, 'content_outcomes')['rows'][0]
                        self.assertEqual((row[expected.lower()], row['unknown'], row['open']), (1, 0, 0))

    def test_legacy_missing_run_id_keeps_receipt_fallback_without_guessing(self):
        for run_id in (None, ''):
            history = self.history()
            entry = next(row for row in history['domains']['RunHistory']['data']['entries'].values()
                         if isinstance(row, dict))
            if run_id is None:
                entry.pop('runId')
            else:
                entry['runId'] = run_id
            retry = copy.deepcopy(history)
            retry['exportId'] += ':later'
            retry['observedAtUtcMs'] += 10
            with self.subTest(run_id=run_id):
                db = self.load([history, retry], 'OWNER_INSPECTION')
                rows = db.execute('SELECT * FROM runs').fetchall()
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]['run_id'], entry['settlementId'])
                self.assertIsNone(rows[0]['started_at_ms'])

    def test_same_native_ids_in_different_scopes_remain_two_runs(self):
        first = self.history()
        second = copy.deepcopy(first)
        second['worldId'] = 'other-world'
        for profile in ('OWNER_INSPECTION', 'ANALYTICS'):
            with self.subTest(profile=profile):
                db = self.load([first, second], profile)
                rows = db.execute('SELECT scope,run_id FROM runs').fetchall()
                self.assertEqual(len(rows), 2)
                self.assertNotEqual(rows[0]['scope'], rows[1]['scope'])


if __name__ == '__main__':
    unittest.main()
