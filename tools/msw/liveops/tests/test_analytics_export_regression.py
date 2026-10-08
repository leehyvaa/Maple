"""Package/download regressions using synthetic files and an in-memory HTTP port."""
import hashlib
import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.request
import zipfile
from pathlib import Path
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import analytics_export as exports
from analytics_contracts import ContractError
from collector import Archive


class Response(io.BytesIO):
    def __init__(self, body, status=200, headers=None):
        super().__init__(body)
        self.status = status
        self.headers = headers or {}

    def getcode(self):
        return self.status


class ExportRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'source.sqlite'
        Archive(self.source).ingest({
            'kind': 'DE_ACCOUNT_JOURNAL', 'schemaVersion': 1,
            'eventId': 'synthetic-journal', 'worldId': 'w', 'environment': 'MAKER',
            'profileCode': 'synthetic-user', 'atUtcMs': 10,
            'changes': [{'path': 'gold', 'before': 1, 'after': 2, 'delta': 1}],
        })
        self.package = self.root / 'good.zip'
        exports.build_package(self.source, self.package, 'ANALYTICS',
                              'synthetic-test-secret-value-32chars', 'w', 'MAKER')

    def test_complete_package_remains_valid_and_source_is_unchanged(self):
        before = self.source.read_bytes()
        self.assertEqual(exports.verify_package(self.package)['completion_state'], 'FINALIZED')
        self.assertEqual(self.source.read_bytes(), before)

    def fetch_over_memory_http(self, config, output, package):
        body = package.read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        self.fetch_http_paths = []

        def response(request, timeout):
            self.fetch_http_paths.append(request.full_url)
            if request.full_url.endswith('/exports/request'):
                submitted = json.loads(request.data)
                self.assertEqual(submitted['worldId'], 'w')
                self.assertEqual(submitted['environment'], 'MAKER')
                self.assertEqual(submitted['profile'], 'ANALYTICS')
                return Response(json.dumps({'ok': True, 'fileId': 'synthetic-file'}).encode())
            if request.full_url.endswith('/exports/status'):
                return Response(json.dumps({'ok': True, 'fileId': 'synthetic-file',
                                            'state': 'READY', 'sha256': digest}).encode())
            self.assertTrue(request.full_url.endswith('/exports/file/synthetic-file'))
            return Response(body, headers={'ETag': '"' + digest + '"'})

        # Execute actual JSON request/range download/hash/ZIP validation and
        # publication; only the HTTP response port is a synthetic byte stream.
        with patch.object(exports, '_open_remote', side_effect=response):
            return exports.fetch_package(config, output)

    def write_fetch_config(self, path, *, bom=False):
        path.write_text(json.dumps({'origin': 'https://collector.invalid',
                                   'export_token': 'synthetic-token-value-32chars-long',
                                   'worldId': 'w', 'environment': 'MAKER', 'profile': 'ANALYTICS'}),
                        encoding='utf-8-sig' if bom else 'utf-8')
        return path

    def test_bom_launcher_config_fetches_and_extracts_matching_real_package(self):
        import launch
        config = self.write_fetch_config(self.root / 'bom-fetch.json', bom=True)
        self.assertEqual(launch.ensure_config(config, 'analytics')['worldId'], 'w')
        output = self.root / 'bom-download'
        result = self.fetch_over_memory_http(config, output, self.package)
        extracted = exports.export_sqlite_from_package(result['path'], output / 'analytics.sqlite')
        self.assertEqual(extracted['manifest']['world_id'], 'w')
        self.assertEqual(extracted['manifest']['environment'], 'MAKER')
        self.assertEqual(extracted['manifest']['export_profile'], 'ANALYTICS')
        self.assertTrue((output / 'analytics.sqlite').is_file())

    def test_each_wrong_selection_rejects_real_package_and_preserves_previous_zip_and_sqlite(self):
        selections = [('other-world', 'MAKER', 'ANALYTICS'),
                      ('w', 'PUBLISHED', 'ANALYTICS'),
                      ('w', 'MAKER', 'OWNER_INSPECTION')]
        for index, (world, environment, profile) in enumerate(selections):
            with self.subTest(world=world, environment=environment, profile=profile):
                source = self.root / f'other-source-{index}.sqlite'
                Archive(source).ingest({'kind': 'DE_ACCOUNT_JOURNAL', 'schemaVersion': 1,
                                       'eventId': 'synthetic-other', 'worldId': world,
                                       'environment': environment, 'profileCode': 'synthetic-other-user',
                                       'atUtcMs': 20,
                                       'changes': [{'path': 'gold', 'before': 2, 'after': 3, 'delta': 1}]})
                wrong = self.root / f'wrong-selection-{index}.zip'
                exports.build_package(source, wrong, profile, 'synthetic-subject-key-value-32chars',
                                      world, environment)
                self.assertEqual(exports.verify_package(wrong)['export_profile'], profile)
                output = self.root / f'selection-download-{index}'
                output.mkdir()
                previous_zip = output / 'analytics.zip'
                previous_zip.write_bytes(self.package.read_bytes())
                database = output / 'analytics.sqlite'
                exports.export_sqlite_from_package(previous_zip, database)
                before_zip, before_db = previous_zip.read_bytes(), database.read_bytes()
                config = self.write_fetch_config(self.root / f'config-{index}.json')
                with self.assertRaisesRegex(ContractError, '^FETCH_SELECTION_MISMATCH$'):
                    self.fetch_over_memory_http(config, output, wrong)
                self.assertEqual(previous_zip.read_bytes(), before_zip)
                self.assertEqual(database.read_bytes(), before_db)
                self.assertFalse((output / 'analytics.fetch.json').exists())
                self.assertFalse((output / 'analytics.zip.part').exists())
                self.assertFalse((output / 'analytics.zip.part.identity.json').exists())
                # Explicit retry starts a new request; no wrong-selection job
                # or staged package poisons every attempt until expiry.
                result = self.fetch_over_memory_http(config, output, self.package)
                self.assertTrue(any(path.endswith('/exports/request') for path in self.fetch_http_paths))
                self.assertEqual(Path(result['path']).read_bytes(), before_zip)
                self.assertFalse((output / 'analytics.fetch.json').exists())

    def test_extract_rejects_source_package_as_output_or_staging_file(self):
        for mode in ('output', 'partial'):
            with self.subTest(mode=mode):
                destination = self.root / f'extracted-{mode}.sqlite'
                package = self.root / f'extract-source-{mode}.zip'
                if mode == 'partial':
                    package = destination.with_suffix(destination.suffix + '.partial')
                package.write_bytes(self.package.read_bytes())
                before = hashlib.sha256(package.read_bytes()).hexdigest()
                if mode == 'output':
                    destination = package

                with self.assertRaisesRegex(ContractError, '^EXPORT_SOURCE_COLLISION$'):
                    exports.export_sqlite_from_package(package, destination)

                self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), before)
                self.assertEqual(exports.verify_package(package)['completion_state'], 'FINALIZED')
                self.assertFalse(destination.exists() and destination != package)

    def test_manifest_payload_must_actually_exist_in_zip(self):
        for missing in ('data/analytics.sqlite', 'app/analytics.py', 'app/app.js'):
            with self.subTest(missing=missing):
                broken = self.root / 'missing.zip'
                with zipfile.ZipFile(self.package) as source, zipfile.ZipFile(broken, 'w') as target:
                    for item in source.infolist():
                        if item.filename != missing:
                            target.writestr(item, source.read(item.filename))
                with self.assertRaises(ContractError):
                    exports.verify_package(broken)

    def test_invalid_download_never_replaces_previous_verified_package(self):
        output = self.root / 'downloads'
        output.mkdir()
        final = output / 'analytics.zip'
        previous = self.package.read_bytes()
        final.write_bytes(previous)
        config = self.root / 'fetch.json'
        config.write_text(json.dumps({
            'origin': 'https://collector.invalid', 'export_token': 'synthetic-token-' * 3,
            'worldId': 'w', 'environment': 'MAKER',
        }), encoding='utf-8')
        damaged = b'not a ZIP, even though the transport digest matches'
        digest = hashlib.sha256(damaged).hexdigest()

        def download(_url, _token, destination, _expected_hash):
            destination.write_bytes(damaged)
            return digest

        with patch.object(exports, '_json_request', side_effect=[
            {'fileId': 'synthetic-file'}, {'state': 'READY', 'sha256': digest},
        ]), patch.object(exports, '_download_range', side_effect=download):
            with self.assertRaises(Exception):
                exports.fetch_package(config, output)
        self.assertEqual(final.read_bytes(), previous)


class DownloadRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'analytics.zip.part'
        self.body = b'synthetic-package-content'
        self.digest = hashlib.sha256(self.body).hexdigest()
        self.url = 'https://collector.invalid/exports/file/synthetic-file'
        self.token = 'synthetic-token-' * 3

    def partial(self, value, url=None, digest=None):
        self.path.write_bytes(value)
        Path(str(self.path) + '.identity.json').write_text(json.dumps({
            'url': url or self.url, 'sha256': digest or self.digest,
        }), encoding='utf-8')

    def transport(self, response=None, error=None):
        # The pre-fix code calls urlopen directly; the secured code uses the
        # same HTTP response port through its no-redirect opener.
        if hasattr(exports, '_open_remote'):
            return patch.object(exports, '_open_remote', return_value=response, side_effect=error)
        return patch.object(exports.urllib.request, 'urlopen', return_value=response, side_effect=error)

    def test_full_response_to_range_restarts_instead_of_appending(self):
        self.partial(self.body[:5])
        with self.transport(Response(self.body)) as transport:
            self.assertEqual(exports._download_range(self.url, self.token, self.path, self.digest), self.digest)
            self.assertEqual(transport.call_args.args[0].get_header('Range'), 'bytes=5-')
        self.assertEqual(self.path.read_bytes(), self.body)

    def test_partial_response_must_match_requested_offset(self):
        self.partial(self.body[:5])
        before = self.path.read_bytes()
        # A proxy returning the wrong interval must not corrupt the resumable file.
        reply = Response(self.body[3:], 206, {'Content-Range': f'bytes 3-{len(self.body)-1}/{len(self.body)}'})
        with self.transport(reply):
            with self.assertRaises(ContractError):
                exports._download_range(self.url, self.token, self.path, self.digest)
        self.assertEqual(self.path.read_bytes(), before)

    def test_complete_partial_is_verified_without_unsatisfiable_range_request(self):
        self.path.write_bytes(self.body)
        with self.transport(error=AssertionError('already complete')):
            self.assertEqual(exports._download_range(self.url, self.token, self.path, self.digest), self.digest)

    def test_matching_partial_resumes_at_the_saved_offset(self):
        self.partial(self.body[:5])
        reply = Response(self.body[5:], 206, {'Content-Range': f'bytes 5-{len(self.body)-1}/{len(self.body)}'})
        with self.transport(reply) as transport:
            exports._download_range(self.url, self.token, self.path, self.digest)
            self.assertEqual(transport.call_args.args[0].get_header('Range'), 'bytes=5-')
        self.assertEqual(self.path.read_bytes(), self.body)

    def test_other_export_or_unidentified_partial_is_not_reused(self):
        for old_url, old_hash in ((self.url + '-old', self.digest), (self.url, '0' * 64)):
            with self.subTest(url=old_url, digest=old_hash):
                self.partial(b'old-download', old_url, old_hash)
                with self.transport(Response(self.body)) as transport:
                    exports._download_range(self.url, self.token, self.path, self.digest)
                    self.assertIsNone(transport.call_args.args[0].get_header('Range'))
                self.assertEqual(self.path.read_bytes(), self.body)

    def test_failed_digest_can_retry_without_a_corrupted_prefix(self):
        self.partial(self.body[:5])
        with self.transport(Response(b'wrong-body')):
            with self.assertRaises(ContractError):
                exports._download_range(self.url, self.token, self.path, self.digest)
        with self.transport(Response(self.body)) as transport:
            exports._download_range(self.url, self.token, self.path, self.digest)
            self.assertIsNone(transport.call_args.args[0].get_header('Range'))

    def test_missing_or_invalid_digest_does_not_start_download(self):
        for digest in (None, '', 'not-a-hash'):
            with self.subTest(digest=digest), self.transport(error=AssertionError('no trusted file identity')):
                with self.assertRaises(ContractError):
                    exports._download_range(self.url, self.token, self.path, digest)

    def test_wrong_response_length_does_not_poison_retry(self):
        self.partial(self.body[:5])
        reply = Response(self.body[5:] + b'excess', 206,
                         {'Content-Range': f'bytes 5-{len(self.body)-1}/{len(self.body)}'})
        with self.transport(reply):
            with self.assertRaises(ContractError):
                exports._download_range(self.url, self.token, self.path, self.digest)
        with self.transport(Response(self.body)) as transport:
            exports._download_range(self.url, self.token, self.path, self.digest)
            self.assertIsNone(transport.call_args.args[0].get_header('Range'))

    def test_unsatisfiable_saved_prefix_restarts_once(self):
        self.partial(b'corrupted data larger than the expected file size')
        error = urllib.error.HTTPError(self.url, 416, 'range', {}, io.BytesIO())
        with self.transport(error=[error, Response(self.body)]) as transport:
            exports._download_range(self.url, self.token, self.path, self.digest)
            self.assertEqual(transport.call_count, 2)
            self.assertIsNone(transport.call_args.args[0].get_header('Range'))
        self.assertEqual(self.path.read_bytes(), self.body)


class RedirectRegressionTests(unittest.TestCase):
    def test_redirect_never_forwards_bearer_token_to_another_origin(self):
        received = []

        class Target(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_GET(self):
                received.append(self.headers.get('Authorization'))
                self.send_response(200)
                self.send_header('Content-Length', '2')
                self.end_headers()
                self.wfile.write(b'{}')

        target = ThreadingHTTPServer(('127.0.0.1', 0), Target)

        class Redirect(Target):
            def do_POST(self):
                self.rfile.read(int(self.headers.get('Content-Length', '0')))
                self.send_response(302)
                self.send_header('Location', f'http://127.0.0.1:{target.server_port}/foreign')
                self.send_header('Content-Length', '0')
                self.end_headers()

        source = ThreadingHTTPServer(('127.0.0.1', 0), Redirect)
        for server in (target, source):
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(server.server_close)
            self.addCleanup(thread.join, 5)
            self.addCleanup(server.shutdown)
        with self.assertRaises(ContractError):
            exports._json_request(f'http://127.0.0.1:{source.server_port}/start', b'{}', 'synthetic-token')
        self.assertEqual(received, [])


if __name__ == '__main__':
    unittest.main()
