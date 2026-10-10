import json
import base64
import hashlib
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

LIVEOPS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIVEOPS))
from collector import Archive, SupportArchive, handler, support_checksum
from support_remote import download, read_state


def add_case(archive, case_id, export_id=None):
    bundle = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': case_id,
              'inquiry': {'body': case_id}}
    raw = json.dumps(bundle, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    archive.ingest(dict(kind='DE_SUPPORT_CASE_EXPORT', schemaVersion=1,
                        exportId=export_id or f'support-export-{case_id}-0001',
                        ticketId=f'ticket:{case_id}', worldId='world', environment='MAKER',
                        bytes=len(raw), checksum=support_checksum(raw),
                        bodyBase64=base64.b64encode(raw).decode()))
    return bundle, raw


class SupportProxy:
    def __init__(self, target):
        self.target = target

    def list(self, *args, **kwargs):
        return self.target.list(*args, **kwargs)

    def file(self, *args, **kwargs):
        return self.target.file(*args, **kwargs)


class SupportRemoteTests(unittest.TestCase):
    def test_bom_config_accepted_by_launcher_completes_real_archive_download(self):
        import launch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            support = SupportArchive(root / 'support.sqlite')
            _bundle, expected = add_case(support, 'bom-config')
            config = root / 'support-config.json'
            config.write_text(json.dumps(dict(origin='https://collector.example', worldId='world',
                                              environment='MAKER', support_download_token='s' * 32)),
                              encoding='utf-8-sig')
            self.assertEqual(launch.ensure_config(config, 'support')['environment'], 'MAKER')

            def offline_request(_client, path, body=None, maximum=1200000):
                if path == '/support/exports/list':
                    result = support.list(body['worldId'], body['environment'], body['after'], body['limit'])
                    return json.dumps(result).encode(), {}
                raw, status = support.file(path.removeprefix('/support/exports/file/'))
                return raw, {'ETag': '"' + status['sha256'] + '"'}

            # Substitute only the network boundary. Configuration, actual
            # Archive list/file, client integrity, HTML and cursor execute.
            output = root / 'SupportExports'
            with patch('support_remote.Client.request', autospec=True, side_effect=offline_request):
                self.assertEqual(len(download(config, output)), 1)
                self.assertEqual(len(download(config, output)), 0)
            self.assertEqual(next((output / 'MAKER').glob('*.json')).read_bytes(), expected)
            self.assertEqual(len(list((output / 'MAKER').glob('*.html'))), 1)
            self.assertEqual(json.loads((output / '.oracle-fetch.json').read_text())['cursor'], 1)

    def test_legacy_two_field_scope_resets_cursor(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / '.oracle-fetch.json'
            state_path.write_text(json.dumps({'scope': ['world', 'MAKER'], 'cursor': 77}), encoding='utf-8')
            config = dict(origin='https://collector.example', token='s' * 32,
                          world='world', environment='MAKER')
            self.assertEqual(read_state(state_path, config), {
                'scope': ['https://collector.example', 'world', 'MAKER'], 'cursor': 0})

    def test_same_origin_token_change_preserves_cursor(self):
        with tempfile.TemporaryDirectory() as directory:
            state_path = Path(directory) / '.oracle-fetch.json'
            state_path.write_text(json.dumps({
                'scope': ['https://collector.example', 'world', 'MAKER'], 'cursor': 42,
                'storeId': 'a' * 32}), encoding='utf-8')
            config = dict(origin='https://collector.example', token='new-token-' * 4,
                          world='world', environment='MAKER')
            self.assertEqual(read_state(state_path, config), {
                'scope': ['https://collector.example', 'world', 'MAKER'], 'cursor': 42,
                'storeId': 'a' * 32})

    def test_support_store_identity_is_stable_for_reopen_and_new_for_fresh_database(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first_path = root / 'support.sqlite'
            first = SupportArchive(first_path)
            first_id = first.list('world', 'MAKER')['storeId']
            reopened_id = SupportArchive(first_path).list('world', 'MAKER')['storeId']
            fresh_path = root / 'fresh.sqlite'
            fresh_id = SupportArchive(fresh_path).list('world', 'MAKER')['storeId']
            self.assertEqual(reopened_id, first_id)
            self.assertNotEqual(fresh_id, first_id)
            fresh_path.replace(first_path)
            self.assertEqual(first.list('world', 'MAKER')['storeId'], fresh_id)

    def test_same_origin_replacement_rescans_lower_equal_and_higher_sequence_ranges(self):
        for replacement_count in (1, 3, 5):
            with self.subTest(replacement_count=replacement_count), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                original = SupportArchive(root / 'support-original.sqlite')
                for index in range(1, 4):
                    add_case(original, f'old-{index}')
                replacement = SupportArchive(root / 'support-replacement.sqlite')
                for index in range(1, replacement_count + 1):
                    add_case(replacement, f'new-{replacement_count}-{index}')
                proxy = SupportProxy(original)
                archive = Archive(root / 'liveops.sqlite')
                token = 's' * 32
                server = ThreadingHTTPServer(('127.0.0.1', 0),
                                             handler(archive, 'i' * 32, None, proxy, token))
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                output = root / 'SupportExports'
                config = dict(origin=f'http://127.0.0.1:{server.server_port}', token=token,
                              world='world', environment='MAKER')
                try:
                    with patch('support_remote.load_config', return_value=config):
                        self.assertEqual(len(download(root / 'unused.json', output)), 3)
                        old_hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                                      for path in (output / 'MAKER').iterdir()
                                      if path.suffix in ('.json', '.html')}
                        proxy.target = replacement
                        self.assertEqual(len(download(root / 'unused.json', output)), replacement_count)
                    state = json.loads((output / '.oracle-fetch.json').read_text(encoding='utf-8'))
                    self.assertEqual(state['cursor'], replacement_count)
                    self.assertEqual(state['storeId'], replacement.list('world', 'MAKER')['storeId'])
                    self.assertEqual(
                        {name: hashlib.sha256((output / 'MAKER' / name).read_bytes()).hexdigest()
                         for name in old_hashes},
                        old_hashes,
                    )
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(3)

    def test_empty_same_origin_replacement_persists_new_store_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            original = SupportArchive(root / 'support-original.sqlite')
            add_case(original, 'old-one')
            replacement = SupportArchive(root / 'support-empty.sqlite')
            proxy = SupportProxy(original)
            archive = Archive(root / 'liveops.sqlite')
            token = 's' * 32
            server = ThreadingHTTPServer(('127.0.0.1', 0),
                                         handler(archive, 'i' * 32, None, proxy, token))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            output = root / 'SupportExports'
            config = dict(origin=f'http://127.0.0.1:{server.server_port}', token=token,
                          world='world', environment='MAKER')
            try:
                with patch('support_remote.load_config', return_value=config):
                    self.assertEqual(len(download(root / 'unused.json', output)), 1)
                    proxy.target = replacement
                    self.assertEqual(len(download(root / 'unused.json', output)), 0)
                state = json.loads((output / '.oracle-fetch.json').read_text(encoding='utf-8'))
                self.assertEqual(state['cursor'], 0)
                self.assertEqual(state['storeId'], replacement.list('world', 'MAKER')['storeId'])
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)

    def test_reopening_same_database_keeps_cursor_and_downloads_only_new_case(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            database = root / 'support.sqlite'
            support = SupportArchive(database)
            add_case(support, 'first')
            proxy = SupportProxy(support)
            archive = Archive(root / 'liveops.sqlite')
            token = 's' * 32
            server = ThreadingHTTPServer(('127.0.0.1', 0),
                                         handler(archive, 'i' * 32, None, proxy, token))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            output = root / 'SupportExports'
            config = dict(origin=f'http://127.0.0.1:{server.server_port}', token=token,
                          world='world', environment='MAKER')
            try:
                with patch('support_remote.load_config', return_value=config):
                    self.assertEqual(len(download(root / 'unused.json', output)), 1)
                    first_state = json.loads((output / '.oracle-fetch.json').read_text(encoding='utf-8'))
                    reopened = SupportArchive(database)
                    self.assertEqual(reopened.list('world', 'MAKER')['storeId'], first_state['storeId'])
                    add_case(reopened, 'second')
                    proxy.target = reopened
                    self.assertEqual(len(download(root / 'unused.json', output)), 1)
                second_state = json.loads((output / '.oracle-fetch.json').read_text(encoding='utf-8'))
                self.assertEqual(second_state['cursor'], 2)
                self.assertEqual(second_state['storeId'], first_state['storeId'])
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)

    def test_legacy_unbound_same_origin_state_rescans_and_binds_store(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            support = SupportArchive(root / 'support.sqlite')
            add_case(support, 'legacy-rescan')
            archive = Archive(root / 'liveops.sqlite')
            token = 's' * 32
            server = ThreadingHTTPServer(('127.0.0.1', 0),
                                         handler(archive, 'i' * 32, None, support, token))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            output = root / 'SupportExports'
            origin = f'http://127.0.0.1:{server.server_port}'
            output.mkdir(parents=True)
            (output / '.oracle-fetch.json').write_text(json.dumps({
                'scope': [origin, 'world', 'MAKER'], 'cursor': 99}), encoding='utf-8')
            config = dict(origin=origin, token=token, world='world', environment='MAKER')
            try:
                with patch('support_remote.load_config', return_value=config):
                    self.assertEqual(len(download(root / 'unused.json', output)), 1)
                state = json.loads((output / '.oracle-fetch.json').read_text(encoding='utf-8'))
                self.assertEqual(state['cursor'], 1)
                self.assertEqual(state['storeId'], support.list('world', 'MAKER')['storeId'])
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)

    def test_missing_server_store_identity_fails_before_using_cursor(self):
        class MissingIdentityClient:
            def __init__(self, _config):
                pass

            def list(self, _after):
                return {'ok': True, 'cases': []}

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = dict(origin='https://collector.example', token='s' * 32,
                          world='world', environment='MAKER')
            with patch('support_remote.load_config', return_value=config), \
                    patch('support_remote.Client', MissingIdentityClient):
                with self.assertRaisesRegex(RuntimeError, 'identity'):
                    download(root / 'unused.json', root / 'SupportExports')

    def test_report_failure_does_not_advance_cursor_and_retry_keeps_json_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            support = SupportArchive(root / 'support.sqlite')
            _bundle, raw = add_case(support, 'retry-after-report-failure')
            archive = Archive(root / 'liveops.sqlite')
            token = 's' * 32
            server = ThreadingHTTPServer(('127.0.0.1', 0),
                                         handler(archive, 'i' * 32, None, support, token))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            output = root / 'SupportExports'
            config = dict(origin=f'http://127.0.0.1:{server.server_port}', token=token,
                          world='world', environment='MAKER')
            try:
                with patch('support_remote.load_config', return_value=config), \
                        patch('support_remote.save_report', side_effect=RuntimeError('report failed')):
                    with self.assertRaisesRegex(RuntimeError, 'report failed'):
                        download(root / 'unused.json', output)
                state = json.loads((output / '.oracle-fetch.json').read_text(encoding='utf-8'))
                self.assertEqual(state['cursor'], 0)
                self.assertEqual(state['storeId'], support.list('world', 'MAKER')['storeId'])
                json_path = next((output / 'MAKER').glob('*.json'))
                first_hash = hashlib.sha256(json_path.read_bytes()).hexdigest()
                self.assertEqual(first_hash, hashlib.sha256(raw).hexdigest())
                with patch('support_remote.load_config', return_value=config):
                    self.assertEqual(len(download(root / 'unused.json', output)), 1)
                self.assertEqual(hashlib.sha256(json_path.read_bytes()).hexdigest(), first_hash)
                self.assertEqual(json.loads((output / '.oracle-fetch.json').read_text(encoding='utf-8'))['cursor'], 1)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)

    def test_mid_download_store_change_fails_without_rebinding_cursor(self):
        class SwitchingClient:
            def __init__(self, _config):
                self.calls = 0

            def list(self, _after):
                self.calls += 1
                if self.calls == 1:
                    return {'ok': True, 'storeId': 'a' * 32,
                            'cases': [{'seq': index} for index in range(1, 101)]}
                return {'ok': True, 'storeId': 'b' * 32, 'cases': []}

            def file(self, metadata):
                bundle = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1,
                          'caseId': f"case-{metadata['seq']}", 'inquiry': {'body': 'x'}}
                raw = json.dumps(bundle, separators=(',', ':')).encode('utf-8')
                return raw, bundle, hashlib.sha256(raw).hexdigest()

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = dict(origin='https://collector.example', token='s' * 32,
                          world='world', environment='MAKER')
            with patch('support_remote.load_config', return_value=config), \
                    patch('support_remote.Client', SwitchingClient), \
                    patch('support_remote.save_report', side_effect=lambda bundle, output: Path(output) / (bundle['caseId'] + '.html')):
                with self.assertRaisesRegex(RuntimeError, 'changed'):
                    download(root / 'unused.json', root / 'SupportExports')
            state = json.loads((root / 'SupportExports' / '.oracle-fetch.json').read_text(encoding='utf-8'))
            self.assertEqual(state['storeId'], 'a' * 32)
            self.assertEqual(state['cursor'], 100)

    def test_downloads_json_html_and_resumes_without_credentials_in_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = Archive(root / 'liveops.sqlite')
            support = SupportArchive(root / 'support.sqlite')
            bundle = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': 'case-one',
                      'inquiry': {'body': '<script>untrusted</script>', 'incidentTime': '5분 전'}}
            body = json.dumps(bundle, ensure_ascii=False, separators=(',', ':'))
            raw = body.encode('utf-8')
            support.ingest(dict(kind='DE_SUPPORT_CASE_EXPORT', schemaVersion=1,
                                exportId='support-export-0001', ticketId='ticket:one',
                                worldId='world', environment='MAKER', bytes=len(raw),
                                checksum=support_checksum(raw), bodyBase64=base64.b64encode(raw).decode()))
            token = 's' * 32
            server = ThreadingHTTPServer(('127.0.0.1', 0),
                                         handler(archive, 'i' * 32, None, support, token))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            output = root / 'SupportExports'
            config = dict(origin=f'http://127.0.0.1:{server.server_port}', token=token,
                          world='world', environment='MAKER')
            try:
                with patch('support_remote.load_config', return_value=config):
                    first = download(root / 'unused.json', output)
                    second = download(root / 'unused.json', output)
                self.assertEqual((len(first), len(second)), (1, 0))
                self.assertEqual(len(list((output / 'MAKER').glob('*.json'))), 1)
                self.assertEqual(len(list((output / 'MAKER').glob('*.html'))), 1)
                state = (output / '.oracle-fetch.json').read_text(encoding='utf-8')
                self.assertNotIn(token, state)
                self.assertEqual(json.loads(state)['cursor'], 1)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)

    def test_switching_origin_resets_database_local_cursor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            token = 's' * 32
            servers = []

            def start(case_id):
                archive = Archive(root / f'liveops-{case_id}.sqlite')
                support = SupportArchive(root / f'support-{case_id}.sqlite')
                bundle = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': case_id,
                          'inquiry': {'body': case_id}}
                raw = json.dumps(bundle, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
                support.ingest(dict(kind='DE_SUPPORT_CASE_EXPORT', schemaVersion=1,
                                    exportId=f'support-export-{case_id}-0001', ticketId=f'ticket:{case_id}',
                                    worldId='world', environment='MAKER', bytes=len(raw),
                                    checksum=support_checksum(raw), bodyBase64=base64.b64encode(raw).decode()))
                server = ThreadingHTTPServer(('127.0.0.1', 0),
                                             handler(archive, 'i' * 32, None, support, token))
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                servers.append((server, thread))
                return f'http://127.0.0.1:{server.server_port}'

            first_origin = start('case-a')
            second_origin = start('case-b')
            output = root / 'SupportExports'
            try:
                with patch('support_remote.load_config', return_value=dict(
                        origin=first_origin, token=token, world='world', environment='MAKER')):
                    self.assertEqual(len(download(root / 'unused.json', output)), 1)
                with patch('support_remote.load_config', return_value=dict(
                        origin=second_origin, token=token, world='world', environment='MAKER')):
                    self.assertEqual(len(download(root / 'unused.json', output)), 1)
                self.assertEqual(len(list((output / 'MAKER').glob('*.json'))), 2)
            finally:
                for server, thread in servers:
                    server.shutdown()
                    server.server_close()
                    thread.join(3)


if __name__ == '__main__':
    unittest.main()
