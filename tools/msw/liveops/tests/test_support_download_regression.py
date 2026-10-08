import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer

from test_support_remote_regression import add_case
from collector import Archive, SupportArchive, handler
from support_download import SupportDownloads


class BrowserDownloadTests(unittest.TestCase):
    def test_html_module_imports_from_shallow_server_directory(self):
        import support_case_html
        source = Path(support_case_html.__file__).read_text(encoding='utf-8')
        namespace = {'__file__': '/support_case_html.py', '__name__': 'standalone_html'}
        exec(compile(source, '/support_case_html.py', 'exec'), namespace)
        self.assertEqual(namespace['DEFAULT_DIRECTORY'], Path.cwd() / 'SupportExports')

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.archive = SupportArchive(root / 'support.sqlite')
        _, self.raw = add_case(self.archive, 'first')
        add_case(self.archive, 'second')
        self.downloads = SupportDownloads(self.archive, 'i' * 32)
        self.query = dict(exportId='support-export-first-0001', ticketId='ticket:first',
                          worldId='world', environment='MAKER')
        self.server = ThreadingHTTPServer(('127.0.0.1', 0),
            handler(Archive(root / 'liveops.sqlite'), 'i' * 32, None, self.archive, 's' * 32))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def request(self, path, payload=None, token=''):
        req = Request(f'http://127.0.0.1:{self.server.server_port}' + path,
                      data=None if payload is None else json.dumps(payload).encode(),
                      headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
        try:
            response = urlopen(req)
        except HTTPError as exc:
            response = exc
        with response:
            return response.status, response.headers, response.read()

    def test_browser_download_exact_case_html_and_json(self):
        status, headers, body = self.request('/support/exports/link', self.query, 'i' * 32)
        self.assertEqual(status, 200)
        self.assertEqual(headers['Cache-Control'], 'no-store')
        token = json.loads(body)['downloadToken']
        status, headers, raw = self.request('/support/download/file', {'format': 'json'}, token)
        self.assertEqual((status, raw), (200, self.raw))
        self.assertIn('attachment;', headers['Content-Disposition'])
        status, _, html = self.request('/support/download/file', {'format': 'html'}, token)
        self.assertEqual(status, 200)
        self.assertIn(b'first', html)
        self.assertNotIn(b'"caseId":"second"', html)
        self.assertEqual(self.request('/support/download/file',
            {'format': 'json', 'exportId': 'support-export-second-0001'}, token)[0], 403)
        self.assertEqual(self.request('/support/exports/list',
            {'worldId': 'world', 'environment': 'MAKER'}, token)[0], 401)

    def test_corrupt_archived_body_or_metadata_fails_both_paths_without_row_mutation(self):
        identity = self.query['exportId']
        with self.archive.connect() as db:
            original = db.execute('SELECT body,bytes,sha256 FROM support_cases WHERE export_id=?',
                                  (identity,)).fetchone()
        changed = self.raw.replace(b'"body":"first"', b'"body":"other"')
        self.assertNotEqual(changed, self.raw)
        self.assertEqual(len(changed), len(self.raw))
        faults = [('body', changed.decode()), ('bytes', len(self.raw) + 1), ('sha256', '0' * 64)]
        for column, value in faults:
            with self.subTest(column=column):
                token = self.downloads.issue(self.query)['downloadToken']
                with self.archive.connect() as db:
                    db.execute(f'UPDATE support_cases SET {column}=? WHERE export_id=?', (value, identity))
                    faulted = db.execute('SELECT body,bytes,sha256 FROM support_cases WHERE export_id=?',
                                         (identity,)).fetchone()
                with self.assertRaisesRegex(RuntimeError, 'SUPPORT_ARCHIVE_INTEGRITY'):
                    self.archive.file(identity)
                for kind in ('json', 'html'):
                    status, _, body = self.request('/support/download/file', {'format': kind}, token)
                    self.assertEqual(status, 503)
                    self.assertEqual(json.loads(body)['code'], 'SUPPORT_UNAVAILABLE')
                status, _, body = self.request('/support/exports/file/' + identity, token='s' * 32)
                self.assertEqual(status, 503)
                self.assertEqual(json.loads(body)['code'], 'SUPPORT_UNAVAILABLE')
                with self.archive.connect() as db:
                    self.assertEqual(db.execute('SELECT body,bytes,sha256 FROM support_cases WHERE export_id=?',
                                                (identity,)).fetchone(), faulted)
                    db.execute('UPDATE support_cases SET body=?,bytes=?,sha256=? WHERE export_id=?',
                               (*original, identity))
                self.assertEqual(self.archive.file(identity)[0], self.raw)

    def test_issuance_requires_server_key_and_exact_scope(self):
        for token in ('', 's' * 32):
            self.assertEqual(self.request('/support/exports/link', self.query, token)[0], 401)
        for key, value in [('ticketId', 'ticket:second'), ('worldId', 'other'), ('environment', 'PUBLISHED')]:
            self.assertEqual(self.request('/support/exports/link', dict(self.query, **{key: value}), 'i' * 32)[0], 400)

    def test_expired_tampered_and_rotated_tokens_rejected(self):
        with patch('support_download.time.time', return_value=1000):
            token = self.downloads.issue(self.query)['downloadToken']
        with patch('support_download.time.time', return_value=1299):
            self.assertEqual(self.downloads.file(token, 'json')[0], self.raw)
            with self.assertRaises(ValueError):
                self.downloads.file('x' + token, 'json')
            with self.assertRaises(ValueError):
                SupportDownloads(self.archive, 'rotated-key').file(token, 'json')
        with patch('support_download.time.time', return_value=1300):
            self.assertEqual(self.request('/support/download/file', {'format': 'json'}, token)[0], 403)

    def test_landing_uses_fragment_and_no_external_resources(self):
        status, headers, body = self.request('/support/download')
        self.assertEqual(status, 200)
        self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        self.assertEqual(headers['Referrer-Policy'], 'no-referrer')
        self.assertIn(b'location.hash.slice(1)', body)
        self.assertIn(b'history.replaceState', body)
        self.assertNotIn(b'https://', body)


if __name__ == '__main__':
    unittest.main()
