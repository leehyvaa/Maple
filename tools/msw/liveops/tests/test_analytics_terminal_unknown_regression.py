"""Unknown terminal observations cannot erase a known committed result.

Only synthetic registered events and temporary analytics databases are used.
"""
import copy
import itertools
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_metrics import calculate
from analytics_store import import_documents, logical_fingerprint, open_ready


SECRET = 'synthetic-terminal-unknown-review-key-32'


def event(name, identity, when, payload):
    return {
        'event_name': name, 'event_version': 1, 'event_id': identity,
        'source_authority': 'SERVER_COMMITTED', 'subject_ref': 'synthetic-user',
        'occurred_at_utc_ms': when, 'payload': payload,
    }


def document(identity, entry):
    return {
        'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': identity,
        'worldId': 'synthetic-review-world', 'environment': 'MAKER',
        'producerBootId': 'synthetic-review-boot', 'events': [entry],
    }


def start():
    return event('expedition_entry_result', 'start', 10, {
        'dungeon_id': 'synthetic-dungeon', 'mode': 'STANDARD',
        'run_id': 'synthetic-run', 'outcome': 'STARTED',
    })


def terminal(outcome):
    return event('expedition_terminal', 'terminal', 20, {
        'run_id': 'synthetic-run', 'outcome': outcome,
    })


def settlement(outcome):
    return event('settlement_committed', 'settlement', 30, {
        'run_id': 'synthetic-run', 'settlement_id': 'synthetic-receipt',
        'outcome': outcome,
    })


class TerminalUnknownRegressionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sequence = 0

    def load(self, entries, profile):
        self.sequence += 1
        path = self.root / f'terminal-{self.sequence}.sqlite'
        documents = [document(str(index), entry) for index, entry in enumerate(entries)]
        before = copy.deepcopy(documents)
        import_documents(path, documents, profile, SECRET, as_of=100)
        self.assertEqual(documents, before)
        db = open_ready(path)
        self.addCleanup(db.close)
        return db

    def test_known_settlement_survives_unknown_terminal_in_every_arrival_order(self):
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            for outcome in ('SUCCESS', 'DEFEAT', 'ESCAPE', 'CANCEL'):
                for order in itertools.permutations([start(), terminal('UNKNOWN'), settlement(outcome)]):
                    with self.subTest(profile=profile, outcome=outcome,
                                      order=[entry['event_name'] for entry in order]):
                        db = self.load(order, profile)
                        run = db.execute('SELECT * FROM runs').fetchone()
                        self.assertEqual(run['outcome'], outcome)
                        self.assertEqual((run['started_at_ms'], run['ended_at_ms'], run['settled_at_ms']),
                                         (10, 20, 30))
                        self.assertEqual(run['terminal_known'], 1)
                        self.assertEqual(db.execute('SELECT COUNT(*) FROM events').fetchone()[0], 3)
                        before = logical_fingerprint(db)
                        result = calculate(db, 'content_outcomes', {'from_utc_ms': 0, 'to_utc_ms': 15})
                        self.assertEqual(len(result['rows']), 1)
                        row = result['rows'][0]
                        self.assertEqual((row['starts'], row[outcome.lower()], row['unknown'], row['open']),
                                         (1, 1, 0, 0))
                        self.assertEqual(logical_fingerprint(db), before)

    def test_unknown_only_stays_unknown_without_inventing_success(self):
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            for entries in ([terminal('UNKNOWN')], [start(), terminal('UNKNOWN'), settlement('UNKNOWN')]):
                with self.subTest(profile=profile, events=len(entries)):
                    db = self.load(entries, profile)
                    run = db.execute('SELECT * FROM runs').fetchone()
                    self.assertEqual(run['outcome'], 'UNKNOWN')
                    result = calculate(db, 'content_outcomes')['rows'][0]
                    self.assertEqual((result['unknown'], result['success'], result['open']), (1, 0, 0))
                    self.assertIsNone(result['terminal_success_rate'])

    def test_known_terminal_retains_priority_over_conflicting_settlement(self):
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            for entries in ([terminal('DEFEAT'), settlement('SUCCESS')],
                            [settlement('SUCCESS'), terminal('DEFEAT')]):
                with self.subTest(profile=profile, first=entries[0]['event_name']):
                    db = self.load(entries, profile)
                    run = db.execute('SELECT * FROM runs').fetchone()
                    self.assertEqual(run['outcome'], 'DEFEAT')
                    self.assertEqual((run['started_at_ms'], run['ended_at_ms'], run['settled_at_ms']),
                                     (None, 20, 30))


if __name__ == '__main__':
    unittest.main()
