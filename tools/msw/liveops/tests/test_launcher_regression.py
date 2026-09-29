"""Launcher orchestration uses fake downloads; the banner is checked over local HTTP."""
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import launch
from analytics_http import Viewer, make_handler


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.config = {'origin': 'https://example.test', 'worldId': 'world',
                       'environment': 'PUBLISHED', 'export_token': 'x' * 32}
        self.config_path = self.root / 'config.json'
        self.config_path.write_text(json.dumps(self.config), encoding='utf-8')

    def fresh(self):
        events = []
        def fetch(config, output):
            events.append('fetch')
            return {'path': str(output / 'analytics.zip')}
        def extract(package, database):
            events.append('extract')
            database.write_bytes(b'last-good')
        with patch.object(launch, 'fetch_package', side_effect=fetch), \
                patch.object(launch, 'export_sqlite_from_package', side_effect=extract), \
                patch.object(launch, 'serve', side_effect=lambda *a, **kw: events.append('serve') or 0) as serve:
            self.assertEqual(launch.launch_analytics(self.config_path, self.root / 'out', self.config), 0)
        self.assertEqual(events, ['fetch', 'extract', 'serve'])
        self.assertIn('이번 실행', serve.call_args.kwargs['source_notice'])
        return next((self.root / 'out').glob('*/analytics.sqlite'))

    def test_download_extract_then_open_exact_database(self):
        self.fresh()

    def test_failure_preserves_cache_and_does_not_silently_open_it(self):
        database = self.fresh()
        with patch.object(launch, 'fetch_package', side_effect=OSError('network')), \
                patch.object(launch.sys.stdin, 'isatty', return_value=False), \
                patch.object(launch, 'serve') as serve:
            self.assertEqual(launch.launch_analytics(self.config_path, self.root / 'out', self.config), 1)
            serve.assert_not_called()
        self.assertEqual(database.read_bytes(), b'last-good')

    def test_offline_notice_and_scope_isolation(self):
        self.fresh()
        with patch.object(launch, 'fetch_package') as fetch, patch.object(launch, 'serve', return_value=0) as serve:
            self.assertEqual(launch.launch_analytics(self.config_path, self.root / 'out', self.config, offline=True), 0)
            self.assertIn('최신 다운로드가 아닙니다', serve.call_args.kwargs['source_notice'])
            serve.reset_mock()
            other = dict(self.config, environment='MAKER')
            self.assertEqual(launch.launch_analytics(self.config_path, self.root / 'out', other, offline=True), 1)
            serve.assert_not_called()
            fetch.assert_not_called()

    def test_support_opens_folder_only_after_download(self):
        events = []
        with patch.object(launch, 'download', side_effect=lambda *a: events.append('download')), \
                patch.object(launch, 'open_folder', side_effect=lambda *a: events.append('open')):
            self.assertEqual(launch.launch_support(self.config_path, self.root / 'support'), 0)
        self.assertEqual(events, ['download', 'open'])

    def test_first_setup_then_reuse_without_prompt(self):
        path = self.root / 'first.json'
        with patch.object(launch.sys.stdin, 'isatty', return_value=True), \
                patch('builtins.input', side_effect=['https://example.test/', 'world', '']), \
                patch.object(launch.getpass, 'getpass', return_value='x' * 32):
            config = launch.ensure_config(path, 'analytics')
        self.assertEqual(config['environment'], 'PUBLISHED')
        with patch('builtins.input', side_effect=AssertionError('prompted twice')):
            self.assertEqual(launch.ensure_config(path, 'analytics'), config)

    def test_source_notice_is_visible_and_html_escaped(self):
        viewer = Viewer(ROOT, source_notice='기존 자료 <script>')
        server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(viewer))
        viewer.server = server
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(f'http://127.0.0.1:{server.server_port}/') as response:
                html = response.read().decode()
            self.assertIn('기존 자료 &lt;script&gt;', html)
            self.assertIn('class="source-notice"', html)
            self.assertLess(html.index('source-notice'), html.index('<header>'))
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
