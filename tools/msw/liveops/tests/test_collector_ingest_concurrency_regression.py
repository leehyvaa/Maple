"""Exercise collector identity checks with two real, interleaved SQLite writers.

Only synthetic documents and temporary databases are used. The connection proxy
coordinates SQL boundaries, without replacing queries, commits, or results.
"""
import copy
import sys
import tempfile
import threading
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from collector import Archive, encoded


def event(identity='event-one', when=10):
    return dict(event_name='account_created', event_version=1, event_id=identity,
                source_authority='SERVER_COMMITTED', occurred_at_utc_ms=when,
                subject_ref='synthetic-account', payload={'created_at_utc_ms': when})


def batch(identity='batch-one', item=None):
    return dict(kind='DE_ANALYTICS_BATCH', schemaVersion=1, batchId=identity,
                worldId='synthetic-world', environment='MAKER',
                producerBootId='synthetic-boot', events=[item or event()])


class CollectorIngestConcurrencyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.archive = Archive(Path(temporary.name) / 'archive.sqlite')

    def interleave(self, first, second):
        """Let writer one commit after writer two reaches its write boundary.

        Without an explicit transaction, both writers have already checked
        absent identities at this point. With BEGIN IMMEDIATE, writer two must
        wait before those reads, then see writer one's committed representation.
        """
        first_ready = threading.Event()
        second_ready = threading.Event()
        first_done = threading.Event()
        role = threading.local()
        outcomes = {}
        original_connect = self.archive.connect

        def wait(signal):
            if not signal.wait(5):
                raise AssertionError('Concurrent writer did not reach its SQL boundary')

        class ConnectionProxy:
            def __init__(self, connection):
                self.connection = connection

            def execute(self, sql, *args, **kwargs):
                statement = ' '.join(sql.upper().split())
                is_insert = statement.startswith('INSERT OR IGNORE INTO DOCUMENTS ')
                if role.name == 'first' and is_insert:
                    first_ready.set()
                    wait(second_ready)
                elif role.name == 'second':
                    if statement == 'BEGIN IMMEDIATE':
                        second_ready.set()
                    elif is_insert:
                        second_ready.set()
                        wait(first_done)
                return self.connection.execute(sql, *args, **kwargs)

            def __getattr__(self, name):
                return getattr(self.connection, name)

        @contextmanager
        def coordinated_connect():
            with original_connect() as connection:
                yield ConnectionProxy(connection)

        def run(name, document):
            role.name = name
            try:
                outcomes[name] = self.archive.ingest(document)
            except Exception as exc:
                outcomes[name] = exc
            finally:
                if name == 'first':
                    first_done.set()

        first_thread = threading.Thread(target=run, args=('first', first), daemon=True)
        second_thread = threading.Thread(target=run, args=('second', second), daemon=True)
        with patch.object(self.archive, 'connect', coordinated_connect):
            first_thread.start()
            ready = first_ready.wait(5)
            if ready:
                second_thread.start()
            else:
                second_ready.set()
            first_thread.join(10)
            if ready:
                second_thread.join(10)
            self.assertTrue(ready, outcomes)
            self.assertFalse(first_thread.is_alive(), 'First writer did not finish')
            self.assertFalse(second_thread.is_alive(), 'Second writer did not finish')
        self.assertIsInstance(outcomes['first'], dict, outcomes)
        return outcomes['first'], outcomes['second']

    def assert_stored(self, documents, events):
        with self.archive.connect() as db:
            self.assertEqual(sorted(row[0] for row in db.execute('SELECT body FROM documents')),
                             sorted(encoded(document) for document in documents))
            self.assertEqual({row[0] for row in db.execute('SELECT event_id FROM event_receipts')},
                             set(events))
            self.assertEqual(db.execute('SELECT COUNT(*) FROM ingest_receipts').fetchone()[0],
                             len(documents))

    def test_changed_concurrent_batch_cannot_ack_unstored_events(self):
        first = batch()
        second = batch(item=event('event-two', 20))
        _, outcome = self.interleave(first, second)
        self.assertIsInstance(outcome, ValueError, outcome)
        self.assertEqual(str(outcome), 'Identity collision')
        self.assert_stored([first], ['event-one'])
        # A rejected event must not acquire a deduplication receipt that would
        # make a later, legitimate batch silently skip it.
        retry = batch('legitimate-retry', event('event-two', 20))
        ack = self.archive.ingest(retry)
        self.assertEqual((ack['acceptedEvents'], ack['duplicateEvents']), (1, 0))
        self.assert_stored([first, retry], ['event-one', 'event-two'])

    def test_identical_concurrent_batch_returns_original_ack(self):
        document = batch()
        first, second = self.interleave(document, copy.deepcopy(document))
        self.assertEqual(second, first)
        self.assertEqual((first['acceptedEvents'], first['duplicateEvents']), (1, 0))
        self.assert_stored([document], ['event-one'])

    def test_same_event_in_concurrent_different_batches_is_duplicate(self):
        first, second = batch('batch-one'), batch('batch-two')
        _, ack = self.interleave(first, second)
        self.assertIsInstance(ack, dict, ack)
        self.assertEqual((ack['acceptedEvents'], ack['duplicateEvents']), (0, 1))
        self.assert_stored([first, second], ['event-one'])

    def test_changed_event_in_concurrent_different_batches_is_conflict(self):
        first = batch('batch-one')
        second = batch('batch-two', event(when=20))
        _, outcome = self.interleave(first, second)
        self.assertIsInstance(outcome, ValueError, outcome)
        self.assertEqual(str(outcome), 'EVENT_CONFLICT')
        self.assert_stored([first], ['event-one'])

    def test_independent_concurrent_batches_are_both_stored(self):
        first = batch('batch-one')
        second = batch('batch-two', event('event-two', 20))
        _, ack = self.interleave(first, second)
        self.assertIsInstance(ack, dict, ack)
        self.assertEqual((ack['acceptedEvents'], ack['duplicateEvents']), (1, 0))
        self.assert_stored([first, second], ['event-one', 'event-two'])

    def test_changed_concurrent_legacy_document_is_rejected(self):
        first = dict(kind='DE_ACCOUNT_EXPORT', schemaVersion=1, exportId='export-one',
                     worldId='synthetic-world', environment='MAKER',
                     profileCode='synthetic-account', scanId='scan-one', domains={})
        second = dict(first, domains={'Resources': {'gold': 999}})
        _, outcome = self.interleave(first, second)
        self.assertIsInstance(outcome, ValueError, outcome)
        self.assertEqual(str(outcome), 'Identity collision')
        self.assert_stored([first], [])

    def test_identical_concurrent_legacy_document_stays_idempotent(self):
        document = dict(kind='DE_ACCOUNT_EXPORT', schemaVersion=1, exportId='export-one',
                        worldId='synthetic-world', environment='MAKER',
                        profileCode='synthetic-account', scanId='scan-one', domains={})
        first, second = self.interleave(document, copy.deepcopy(document))
        self.assertEqual(second, first)
        self.assert_stored([document], [])


if __name__ == '__main__':
    unittest.main()
