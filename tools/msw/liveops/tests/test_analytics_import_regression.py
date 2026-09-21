"""Importer regressions using synthetic records, never a live account/database."""
import copy
import hashlib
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

from analytics_contracts import canonical, subject_key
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
        exported = next(item for item in raw if item['kind'] == 'DE_ACCOUNT_EXPORT')
        self.assertNotIn('domains', exported)
        self.assertNotIn('private_extra', exported)

    def test_owner_inspection_keeps_approved_account_details(self):
        documents = private_documents()
        _, db = self.load(documents, profile='OWNER_INSPECTION')
        raw = json.loads(db.execute("SELECT body_json FROM raw_records WHERE source_kind='DE_ACCOUNT_EXPORT'").fetchone()[0])
        self.assertEqual(raw, documents[-1])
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
