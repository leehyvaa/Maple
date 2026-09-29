"""Fixed-scope exports through the real collector, temporary SQLite and loopback HTTP."""
import hashlib
import json
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import analytics_export
from analytics_contracts import ContractError
from analytics_remote import RemoteExports, configured_exports
from collector import Archive, handler


INGEST = 'synthetic-ingest-token-' * 2
EXPORT = 'synthetic-export-token-' * 2
SECRET = 'synthetic-subject-secret-' * 2
SELECTION = {'worldId': 'synthetic-world', 'environment': 'MAKER', 'profile': 'ANALYTICS'}


class RemoteExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = Archive(self.root / 'archive.sqlite')
        self.document = {'kind': 'DE_ACCOUNT_JOURNAL', 'schemaVersion': 1,
                         'eventId': 'synthetic-journal', 'worldId': SELECTION['worldId'],
                         'environment': 'MAKER', 'profileCode': 'synthetic-user',
                         'atUtcMs': 10, 'changes': [{'path': 'gold', 'before': 1, 'after': 2, 'delta': 1}]}
        self.archive.ingest(self.document)
        self.exports = self.service()

    def service(self, **overrides):
        args = dict(archive=self.archive, directory=self.root / 'exports', token=EXPORT,
                    ingest_token=INGEST, world=SELECTION['worldId'], environment='MAKER', secret=SECRET)
        args.update(overrides)
        return RemoteExports(**args)

    def server(self, enabled=True):
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler(self.archive, INGEST, self.exports if enabled else None))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        return f'http://127.0.0.1:{server.server_port}'

    def post(self, origin, route, payload, token=EXPORT):
        request = urllib.request.Request(origin + route, data=json.dumps(payload).encode(),
                                         headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
        try:
            response = urllib.request.urlopen(request, timeout=5)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def get(self, origin, file_id, token=EXPORT, byte_range=None):
        headers = {'Authorization': 'Bearer ' + token}
        if byte_range is not None:
            headers['Range'] = byte_range
        try:
            response = urllib.request.urlopen(urllib.request.Request(origin + '/exports/file/' + file_id,
                                                                       headers=headers), timeout=5)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, dict(response.headers), response.read()

    def ready(self):
        created = self.exports.request(SELECTION)
        self.assertEqual(self.exports.tick(), 'READY')
        return created['fileId']

    def test_disabled_by_default_and_same_ingest_token_is_rejected(self):
        with patch.dict('os.environ', {}, clear=True):
            self.assertIsNone(configured_exports(self.archive, INGEST))
        with self.assertRaises(ContractError):
            self.service(token=INGEST)
        status, payload = self.post(self.server(enabled=False), '/exports/request', SELECTION)
        self.assertEqual((status, payload['code']), (404, 'EXPORT_DISABLED'))

    def test_http_tokens_and_fixed_scope_are_enforced(self):
        origin = self.server()
        self.assertEqual(self.post(origin, '/exports/request', SELECTION, INGEST)[0], 401)
        self.assertEqual(self.post(origin, '/ingest', self.document, EXPORT)[0], 401)
        self.assertEqual(self.post(origin, '/ingest', self.document, INGEST)[0], 200)
        for selection in (dict(SELECTION, worldId='other'), dict(SELECTION, environment='PUBLISHED'),
                          dict(SELECTION, profile='OWNER_INSPECTION'), dict(SELECTION, path='archive.sqlite')):
            with self.subTest(selection=selection):
                status, payload = self.post(origin, '/exports/request', selection)
                self.assertEqual((status, payload['code']), (400, 'EXPORT_SCOPE_DENIED'))
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM export_jobs').fetchone()[0], 0)

    def test_queue_bound_and_download_before_ready(self):
        origin = self.server()
        first = self.post(origin, '/exports/request', SELECTION)[1]['fileId']
        second = self.post(origin, '/exports/request', SELECTION)[1]['fileId']
        status, result = self.post(origin, '/exports/request', SELECTION)
        self.assertEqual((status, result['code']), (409, 'EXPORT_QUEUE_FULL'))
        self.assertEqual(self.get(origin, first)[0], 409)
        self.assertEqual(self.exports.tick(), 'READY')
        self.assertEqual(self.exports.status(second)['state'], 'QUEUED')
        self.assertEqual(self.exports.status(first)['state'], 'READY')

    def test_full_download_and_single_byte_ranges(self):
        file_id = self.ready()
        origin = self.server()
        status, headers, body = self.get(origin, file_id)
        self.assertEqual(status, 200)
        self.assertEqual(hashlib.sha256(body).hexdigest(), self.exports.status(file_id)['sha256'])
        for requested, expected in (('bytes=5-', body[5:]), ('bytes=2-8', body[2:9]),
                                    ('bytes=-10', body[-10:])):
            with self.subTest(requested=requested):
                status, headers, part = self.get(origin, file_id, byte_range=requested)
                self.assertEqual(status, 206)
                self.assertEqual(part, expected)
                self.assertEqual(int(headers['Content-Length']), len(expected))
        for requested in (f'bytes={len(body)}-', 'bytes=9-2', 'bytes=0-1,3-4', 'bytes=-0'):
            with self.subTest(requested=requested):
                status, headers, part = self.get(origin, file_id, byte_range=requested)
                self.assertEqual(status, 416)
                self.assertEqual(headers['Content-Range'], f'bytes */{len(body)}')
                self.assertEqual(part, b'')
        self.assertEqual(self.get(origin, file_id, token=INGEST)[0], 401)
        self.assertEqual(self.get(origin, '../archive.sqlite')[0], 409)

    def test_failed_build_is_redacted_and_does_not_stall_next_job(self):
        first = self.exports.request(SELECTION)['fileId']
        second = self.exports.request(SELECTION)['fileId']
        with patch('analytics_remote.build_package', side_effect=RuntimeError('private path and secret')):
            self.assertEqual(self.exports.tick(), 'FAILED')
        status = self.exports.status(first)
        self.assertEqual(status['code'], 'EXPORT_BUILD_FAILED')
        self.assertNotIn('private', json.dumps(status))
        self.assertEqual(self.exports.tick(), 'READY')
        self.assertEqual(self.exports.status(second)['state'], 'READY')

    def test_restart_recovers_inflight_and_keeps_ready_files(self):
        ready = self.ready()
        interrupted = self.exports.request(SELECTION)['fileId']
        with self.archive.connect() as db:
            db.execute("UPDATE export_jobs SET state='BUILDING' WHERE file_id=?", (interrupted,))
        restarted = self.service()
        self.assertEqual(restarted.status(interrupted)['state'], 'FAILED')
        self.assertEqual(restarted.status(ready)['state'], 'READY')
        self.assertTrue(restarted.file(ready)[0].is_file())

    def test_changed_scope_cannot_leave_old_queued_jobs_blocking_new_exports(self):
        old = [self.exports.request(SELECTION)['fileId'] for _ in range(2)]
        changed = self.service(world='another-world')
        selection = dict(SELECTION, worldId='another-world')
        self.assertEqual(changed.request(selection)['state'], 'QUEUED')
        with self.archive.connect() as db:
            states = [db.execute('SELECT state FROM export_jobs WHERE file_id=?', (file_id,)).fetchone()[0]
                      for file_id in old]
        self.assertEqual(states, ['FAILED', 'FAILED'])

    def test_expired_queued_job_releases_capacity_before_building(self):
        old = [self.exports.request(SELECTION)['fileId'] for _ in range(2)]
        with self.archive.connect() as db:
            db.execute('UPDATE export_jobs SET expiry=0')
        self.assertEqual(self.exports.status(old[0])['state'], 'EXPIRED')
        self.assertEqual(self.exports.request(SELECTION)['state'], 'QUEUED')

    def test_failed_state_write_is_retried_after_database_recovers(self):
        first = self.exports.request(SELECTION)['fileId']
        second = self.exports.request(SELECTION)['fileId']
        real_connect = self.archive.connect
        database_down = False

        @contextmanager
        def connection():
            if database_down:
                raise sqlite3.OperationalError('synthetic temporary database outage')
            with real_connect() as db:
                yield db

        def failed_build(*_args):
            nonlocal database_down
            database_down = True
            raise OSError('synthetic interrupted build')

        with patch.object(self.archive, 'connect', side_effect=connection), patch('analytics_remote.build_package', side_effect=failed_build):
            with self.assertRaises(sqlite3.OperationalError):
                self.exports.tick()
        # The next worker iteration must recover, not stay BUSY forever.
        self.assertEqual(self.exports.tick(), 'READY')
        self.assertEqual(self.exports.status(first)['state'], 'FAILED')
        self.assertEqual(self.exports.status(second)['state'], 'READY')

    def test_ready_commit_with_lost_ack_keeps_verified_file(self):
        file_id = self.exports.request(SELECTION)['fileId']
        real_connect = self.archive.connect
        interrupted = False

        @contextmanager
        def connection():
            nonlocal interrupted
            with real_connect() as db:
                yield db
                became_ready = db.execute('SELECT state FROM export_jobs WHERE file_id=?', (file_id,)).fetchone()[0] == 'READY'
            # The transaction above really committed before the simulated ACK
            # failure. Recovery must not delete/downgrade this successful copy.
            if became_ready and not interrupted:
                interrupted = True
                raise sqlite3.OperationalError('synthetic lost commit acknowledgement')

        with patch.object(self.archive, 'connect', side_effect=connection):
            self.exports.tick()
        self.assertTrue(interrupted)
        self.assertEqual(self.exports.status(file_id)['state'], 'READY')
        analytics_export.verify_package(self.exports.file(file_id)[0])

    def test_owner_inspection_requires_explicit_configuration_but_still_works(self):
        owner = self.service(profiles=('ANALYTICS', 'OWNER_INSPECTION'))
        file_id = owner.request(dict(SELECTION, profile='OWNER_INSPECTION'))['fileId']
        self.assertEqual(owner.tick(), 'READY')
        manifest = analytics_export.verify_package(owner.file(file_id)[0])
        self.assertEqual(manifest['export_profile'], 'OWNER_INSPECTION')

    def test_expiration_deletes_only_export_copy_not_source_documents(self):
        file_id = self.ready()
        path = self.exports.file(file_id)[0]
        with self.archive.connect() as db:
            before = db.execute('SELECT id,body FROM documents').fetchall()
            db.execute('UPDATE export_jobs SET expiry=0 WHERE file_id=?', (file_id,))
        self.assertEqual(self.exports.status(file_id)['state'], 'EXPIRED')
        self.assertFalse(path.exists())
        self.assertTrue(Path(self.archive.filename).is_file())
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT id,body FROM documents').fetchall(), before)

    def test_fetch_uses_real_collector_and_resumes_same_export_after_interruption(self):
        origin = self.server()
        config = self.root / 'fetch.json'
        config.write_text(json.dumps(dict(SELECTION, origin='https://collector.invalid', export_token=EXPORT)), encoding='utf-8')
        output = self.root / 'download'
        real_open = analytics_export._open_remote

        def loopback(request, timeout):
            self.assertTrue(request.full_url.startswith('https://collector.invalid/'))
            forwarded = urllib.request.Request(origin + request.full_url[len('https://collector.invalid'):],
                                               data=request.data, headers=dict(request.header_items()),
                                               method=request.get_method())
            response = real_open(forwarded, timeout)
            if request.full_url.endswith('/exports/request'):
                self.assertEqual(self.exports.tick(), 'READY')
            return response

        with patch.object(analytics_export, '_open_remote', side_effect=loopback):
            with patch.object(analytics_export, '_download_range', side_effect=ConnectionError('interrupted')):
                with self.assertRaises(ConnectionError):
                    analytics_export.fetch_package(config, output)
            result = analytics_export.fetch_package(config, output)
        self.assertTrue(result['ok'])
        analytics_export.verify_package(output / 'analytics.zip')
        self.assertFalse((output / 'analytics.fetch.json').exists())
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM export_jobs').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM documents').fetchone()[0], 1)


if __name__ == '__main__':
    unittest.main()
