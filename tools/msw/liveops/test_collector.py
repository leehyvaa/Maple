import json
import base64
import contextlib
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from collector import Archive, DiscordWorker, SupportArchive, handler, support_checksum, webhook_url


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'archive.sqlite'
        self.archive = Archive(self.path)
        self.doc = dict(kind='DE_LIVEOPS_HEALTH', schemaVersion=1, sampleId='sample-1',
                        worldId='world', environment='MAKER', observedAtUtcMs=1000000,
                        groups=[dict(operation='SAVE', code='SAVE_FAILED', failures=1, successes=0)])

    def test_ingest_retry_and_restart_are_deduplicated(self):
        self.assertEqual(self.archive.ingest(self.doc)['ackId'], 'sample-1')
        Archive(self.path).ingest(self.doc)
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM documents').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM alerts').fetchone()[0], 1)
        with self.assertRaises(ValueError):
            self.archive.ingest(dict(self.doc, groups=[]))

    def test_disabled_sender_never_calls_transport(self):
        self.archive.ingest(self.doc)
        worker = DiscordWorker(self.archive, '', lambda _: self.fail('unexpected network'))
        self.assertEqual(worker.tick(), 'DISABLED')

    def test_rate_limit_then_confirmed_success(self):
        self.archive.ingest(self.doc)
        with self.archive.connect() as db:
            db.execute('UPDATE alerts SET due=0')
        answers = iter([(429, '{"retry_after":12}', {}), (200, '{"id":"123"}', {})])
        worker = DiscordWorker(self.archive, 'https://discord.com/api/webhooks/123/token', lambda _: next(answers))
        self.assertEqual(worker.tick(0), 'RETRY')
        self.assertEqual(worker.tick(11), 'IDLE')
        self.assertEqual(worker.tick(12), 'SENT')
        self.assertEqual(worker.tick(1000), 'IDLE')

    def test_permanent_error_blocks_and_secret_is_not_recorded(self):
        self.archive.ingest(self.doc)
        with self.archive.connect() as db:
            db.execute('UPDATE alerts SET due=0')
        worker = DiscordWorker(self.archive, 'https://discord.com/api/webhooks/123/secret', lambda _: (404, 'secret', {}))
        self.assertEqual(worker.tick(0), 'BLOCKED')
        self.assertEqual(worker.tick(1000), 'IDLE')
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT error FROM alerts').fetchone()[0], 'HTTP_404')

    def test_dead_worker_attempt_is_recovered(self):
        self.archive.ingest(self.doc)
        with self.archive.connect() as db:
            db.execute("UPDATE alerts SET state='IN_FLIGHT',due=60,attempts=1")
        worker = DiscordWorker(Archive(self.path), 'https://discord.com/api/webhooks/123/token', lambda _: (200, '{"id":"1"}', {}))
        self.assertEqual(worker.tick(59), 'IDLE')
        self.assertEqual(worker.tick(60), 'SENT')

    def test_scope_checkpoint_and_stream_export(self):
        doc = dict(kind='DE_ACCOUNT_EXPORT', schemaVersion=1, exportId='ex', profileCode='p',
                   worldId='w', environment='PUBLISHED', scanId='scan', domains={})
        self.archive.ingest(doc)
        self.assertTrue(self.archive.checkpoint('w', 'PUBLISHED', 'scan', 'p')['present'])
        self.assertFalse(self.archive.checkpoint('w', 'MAKER', 'scan', 'p')['present'])
        destination = Path(self.temp.name) / 'data.ndjson'
        self.archive.export(destination, 'w', 'PUBLISHED')
        self.assertEqual(json.loads(destination.read_text(encoding='utf-8')), doc)

    def test_account_reset_backup_is_acknowledged_once(self):
        backup_id = 'op-1:' + 'a' * 36
        doc = dict(kind='DE_ACCOUNT_RESET_BACKUP', schemaVersion=1, backupId=backup_id, operationId='op-1',
                   profileCode='p', worldId='w', environment='PUBLISHED', scopes=['TUTORIAL'],
                   domains={'PlayerCore': '{"resetEpoch":0}'}, shared={})
        self.assertEqual(self.archive.ingest(doc), {'ok': True, 'ackId': backup_id})
        self.assertEqual(self.archive.ingest(dict(doc)), {'ok': True, 'ackId': backup_id})
        with self.archive.connect() as db:
            rows = db.execute("SELECT profile, body FROM documents WHERE kind='DE_ACCOUNT_RESET_BACKUP'").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(json.loads(rows[0][1])['domains'], doc['domains'])
        with self.assertRaises(ValueError):
            self.archive.ingest(dict(doc, domains={}))

    def test_stream_export_rejects_source_path_before_truncating_the_archive(self):
        for alias in (False, True):
            with self.subTest(alias=alias):
                folder = Path(self.temp.name) / ('alias' if alias else 'exact')
                folder.mkdir()
                source = folder / 'source.sqlite'
                archive = Archive(source)
                archive.ingest(self.doc)
                before = source.read_bytes()
                destination = source
                if alias:
                    bridge = folder / 'bridge'
                    bridge.mkdir()
                    destination = bridge / '..' / source.name
                error = None
                try:
                    archive.export(destination)
                except Exception as exc:
                    error = exc
                # Check the real file before querying SQLite: even an error
                # response is unsafe if opening the output already destroyed it.
                self.assertEqual(source.read_bytes(), before, 'export changed its source archive')
                self.assertIsInstance(error, ValueError)
                self.assertEqual(str(error), 'EXPORT_SOURCE_COLLISION')
                with archive.connect() as db:
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM documents').fetchone()[0], 1)

    def test_stream_export_rejects_sqlite_companions_before_any_io(self):
        self.archive.ingest(self.doc)
        before = self.path.read_bytes()
        for suffix in ('-wal', '-shm', '-journal'):
            with self.subTest(suffix=suffix):
                destination = Path(str(self.path) + suffix)
                sentinel = ('synthetic path sentinel ' + suffix).encode('utf-8')
                destination.write_bytes(sentinel)
                # These are path-preservation sentinels, not valid SQLite
                # recovery files. Rejection must precede connecting to SQLite.
                with patch.object(self.archive, 'connect', side_effect=AssertionError('unexpected source IO')) as connection:
                    with self.assertRaisesRegex(ValueError, '^EXPORT_SOURCE_COLLISION$'):
                        self.archive.export(destination)
                    connection.assert_not_called()
                self.assertEqual(destination.read_bytes(), sentinel)
                self.assertEqual(self.path.read_bytes(), before)
                destination.unlink()

    def test_stream_export_can_replace_a_separate_output_without_changing_source(self):
        self.archive.ingest(self.doc)
        before = self.path.read_bytes()
        destination = Path(self.temp.name) / 'previous.ndjson'
        destination.write_text('previous export', encoding='utf-8')
        self.archive.export(destination, 'world', 'MAKER')
        self.assertEqual(json.loads(destination.read_text(encoding='utf-8')), self.doc)
        self.assertEqual(self.path.read_bytes(), before)

    def test_webhook_host_and_mention_protection(self):
        for url in ['http://discord.com/api/webhooks/1/x', 'https://evil.test/api/webhooks/1/x',
                    'https://discord.com@evil.test/api/webhooks/1/x']:
            with self.assertRaises(ValueError):
                webhook_url(url)
        self.archive.ingest(self.doc)
        with self.archive.connect() as db:
            body = json.loads(db.execute('SELECT body FROM alerts').fetchone()[0])
            self.assertEqual(body['allowed_mentions'], {'parse': []})

    def test_failure_rate_uses_all_outcomes(self):
        doc = dict(self.doc, groups=[dict(operation='BUY', code='OK', successes=1000, failures=0),
                                     dict(operation='BUY', code='FAILED', successes=0, failures=5)])
        self.assertEqual(list(Archive.detect(doc)), [])

    def test_bundle_partial_commit_retries_and_failed_scan_checkpoints(self):
        failure = dict(kind='DE_ACCOUNT_EXPORT_FAILURE', schemaVersion=1, eventId='scan:p',
                       worldId='w', environment='PUBLISHED', scanId='scan', profileCode='p', code='OWNER_UNVERIFIED')
        bundle = dict(kind='DE_LIVEOPS_BUNDLE', schemaVersion=1, bundleId='bundle', documents=[failure, {}])
        with self.assertRaises(ValueError):
            self.archive.ingest(bundle)
        bundle['documents'] = [failure]
        self.assertEqual(self.archive.ingest(bundle)['ackId'], 'bundle')
        saved = Archive(self.path).checkpoint('w', 'PUBLISHED', 'scan', 'p')
        self.assertEqual((saved['present'], saved['count'], saved['failed']), (True, 0, 1))
        self.assertEqual(self.archive.status()['scans'][0]['scanId'], 'scan')

    def test_split_export_preserves_every_record_and_refuses_overwrite(self):
        for i in range(4):
            self.archive.ingest(dict(self.doc, sampleId=str(i)))
        folder = Path(self.temp.name) / 'parts'
        self.archive.export_parts(folder, limit=1)
        self.assertEqual(len(list(folder.glob('*.ndjson'))), 4)
        self.assertEqual({json.loads(p.read_text(encoding='utf8'))['sampleId'] for p in folder.iterdir()}, {'0','1','2','3'})
        with self.assertRaises(ValueError):
            self.archive.export_parts(folder)

    def test_analytics_batch_accepts_once_and_rejects_conflicts(self):
        event = dict(event_name='account_created', event_version=1, event_id='created-1',
                     source_authority='SERVER_COMMITTED', occurred_at_utc_ms=10, subject_ref='user',
                     payload=dict(created_at_utc_ms=10))
        document = dict(kind='DE_ANALYTICS_BATCH', schemaVersion=1, batchId='batch-1', worldId='w',
                        environment='MAKER', producerBootId='boot', events=[event])
        first = self.archive.ingest(document)
        self.assertEqual((first['ackId'], first['acceptedEvents'], first['duplicateEvents']), ('batch-1', 1, 0))
        self.assertEqual(self.archive.ingest(document)['acceptedEvents'], 1)
        other = dict(document, batchId='batch-2')
        self.assertEqual(self.archive.ingest(other)['duplicateEvents'], 1)
        conflict = dict(event, payload=dict(created_at_utc_ms=11))
        with self.assertRaises(ValueError):
            self.archive.ingest(dict(document, batchId='batch-3', events=[conflict]))
        invalid = dict(document, batchId='batch-4', events=[dict(event, event_name='not-registered')])
        with self.assertRaises(ValueError):
            self.archive.ingest(invalid)
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM documents').fetchone()[0], 2)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM event_receipts').fetchone()[0], 1)

    def test_http_auth_ack_and_checkpoint_without_external_network(self):
        import threading
        import urllib.request
        import urllib.error
        from http.server import ThreadingHTTPServer
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler(self.archive, 'x' * 32))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f'http://127.0.0.1:{server.server_port}/ingest'
            request = urllib.request.Request(url, data=json.dumps(self.doc).encode(), headers={'Authorization': 'Bearer ' + 'x'*32})
            with urllib.request.urlopen(request, timeout=3) as response:
                self.assertEqual(json.load(response)['ackId'], self.doc['sampleId'])
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(urllib.request.Request(url, data=b'{}'), timeout=3)
            self.assertEqual(error.exception.code, 401)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(3)

    def test_support_archive_is_separate_idempotent_and_download_authenticated(self):
        import threading
        import urllib.request
        import urllib.error
        from http.server import ThreadingHTTPServer
        support = SupportArchive(Path(self.temp.name) / 'support.sqlite')
        bundle = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': 'case-1',
                  'inquiry': {'body': 'private'}}
        body = json.dumps(bundle, ensure_ascii=False, separators=(',', ':'))
        raw = body.encode('utf-8')
        document = dict(kind='DE_SUPPORT_CASE_EXPORT', schemaVersion=1,
                        exportId='support-export-0001', ticketId='ticket:profile:one',
                        worldId='world', environment='MAKER', bytes=len(raw),
                        checksum=support_checksum(raw), bodyBase64=base64.b64encode(raw).decode())
        server = ThreadingHTTPServer(('127.0.0.1', 0),
                                     handler(self.archive, 'i' * 32, None, support, 's' * 32))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            origin = f'http://127.0.0.1:{server.server_port}'
            ingest = urllib.request.Request(origin + '/ingest', data=json.dumps(document).encode(),
                                            headers={'Authorization': 'Bearer ' + 'i' * 32})
            with urllib.request.urlopen(ingest, timeout=3) as response:
                self.assertEqual(json.load(response)['durability'], 'LOCAL_COMMITTED')
            with self.archive.connect() as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM documents').fetchone()[0], 0)
            request = urllib.request.Request(origin + '/support/exports/list',
                                             data=json.dumps({'worldId': 'world', 'environment': 'MAKER'}).encode(),
                                             headers={'Authorization': 'Bearer ' + 's' * 32})
            with urllib.request.urlopen(request, timeout=3) as response:
                listed = json.load(response)
            self.assertEqual(listed['cases'][0]['exportId'], document['exportId'])
            file_request = urllib.request.Request(origin + '/support/exports/file/' + document['exportId'],
                                                  headers={'Authorization': 'Bearer ' + 's' * 32})
            with urllib.request.urlopen(file_request, timeout=3) as response:
                self.assertEqual(json.load(response), bundle)
            with self.assertRaises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(urllib.request.Request(
                    origin + '/support/exports/file/' + document['exportId']), timeout=3)
            self.assertEqual(error.exception.code, 401)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(3)

    def test_concurrent_support_retries_share_the_committed_ack(self):
        path = Path(self.temp.name) / 'support-concurrent.sqlite'
        SupportArchive(path)
        barrier = threading.Barrier(2)

        class ConnectionProxy:
            def __init__(self, inner):
                self.inner = inner
                self.serialized = False

            def __getattr__(self, name):
                return getattr(self.inner, name)

            def execute(self, sql, params=()):
                normalized = ' '.join(sql.split()).upper()
                if normalized == 'BEGIN IMMEDIATE':
                    self.serialized = True
                cursor = self.inner.execute(sql, params)
                if (not self.serialized
                        and normalized.startswith('SELECT SCOPE,TICKET_ID,CASE_ID,BYTES,CHECKSUM,SHA256,BODY')
                        and 'FROM SUPPORT_CASES WHERE EXPORT_ID=?' in normalized):
                    barrier.wait(timeout=5)
                return cursor

        class BarrierArchive(SupportArchive):
            @contextlib.contextmanager
            def connect(self):
                db = sqlite3.connect(self.filename, timeout=5)
                try:
                    db.execute('PRAGMA journal_mode=WAL')
                    db.execute('PRAGMA synchronous=FULL')
                    with db:
                        yield ConnectionProxy(db)
                finally:
                    db.close()

        archive = BarrierArchive(path)
        bundle = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': 'case-concurrent',
                  'inquiry': {'body': 'private'}}
        raw = json.dumps(bundle, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        document = dict(kind='DE_SUPPORT_CASE_EXPORT', schemaVersion=1,
                        exportId='support-export-concurrent-0001', ticketId='ticket:concurrent',
                        worldId='world', environment='MAKER', bytes=len(raw),
                        checksum=support_checksum(raw), bodyBase64=base64.b64encode(raw).decode())
        outcomes = []
        lock = threading.Lock()

        def ingest():
            try:
                value = archive.ingest(document)
                outcome = ('ok', value['ackId'])
            except Exception as exc:
                outcome = (type(exc).__name__, str(exc))
            with lock:
                outcomes.append(outcome)

        workers = [threading.Thread(target=ingest) for _ in range(2)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(8)

        self.assertEqual(outcomes, [('ok', document['exportId']), ('ok', document['exportId'])])
        with SupportArchive(path).connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM support_cases').fetchone()[0], 1)


if __name__ == '__main__':
    unittest.main()
