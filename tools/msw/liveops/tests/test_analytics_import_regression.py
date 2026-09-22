"""Importer regressions using synthetic records, never a live account/database."""
import copy
import hashlib
import hmac
import itertools
import json
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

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


if __name__ == '__main__':
    unittest.main()
