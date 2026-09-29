"""Loopback analytics viewer. It serves only its own files and read-only queries."""
import json
from html import escape
import secrets
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from analytics_contracts import ContractError, canonical, loads_strict
from analytics_export import export_sqlite_from_package, html_report
from analytics_metrics import calculate, page_rows, result_csv
from analytics_store import import_json_text, import_ndjson, open_ready


STATIC_FILES = {'index.html': 'text/html; charset=utf-8', 'app.js': 'text/javascript; charset=utf-8',
                'analysis.js': 'text/javascript; charset=utf-8', 'style.css': 'text/css; charset=utf-8'}
MAX_BODY = 8 * 1024 * 1024


class Viewer:
    def __init__(self, root, data_path=None, idle_seconds=120, source_notice=''):
        self.root = Path(root)
        self.data_path = Path(data_path) if data_path else None
        self.capability = secrets.token_urlsafe(32)
        self.subject_secret = secrets.token_hex(32)
        self.idle_seconds = idle_seconds
        self.last_seen = time.time()
        self.jobs = {}
        self.lock = threading.Lock()
        self.server = None
        self.profile_label = 'UNKNOWN'
        self.source_notice = source_notice

    def touch(self):
        self.last_seen = time.time()

    def query(self, payload, cancel=None, *, paginate=True):
        if self.data_path is None:
            raise ContractError('NO_DATASET')
        db = open_ready(self.data_path)
        try:
            result = calculate(db, payload.get('metric_id'), payload.get('filters') or {}, cancel)
            # Display pagination must not truncate a report of the same query.
            if paginate:
                page, nxt, total = page_rows(result, int(payload.get('page_size') or 100), payload.get('cursor'))
                result['rows'] = page
                result['next_cursor'] = nxt
                result['matched'] = total
            return result
        finally:
            db.close()


def make_handler(viewer):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *_args):
            return

        def _host_ok(self):
            host = (self.headers.get('Host') or '').lower()
            return host in (f'127.0.0.1:{viewer.server.server_port}', f'localhost:{viewer.server.server_port}')

        def _origin_ok(self):
            origin = self.headers.get('Origin')
            if not origin:
                return True
            port = viewer.server.server_port
            return origin in (f'http://127.0.0.1:{port}', f'http://localhost:{port}')

        def _authorized(self):
            return secrets.compare_digest(self.headers.get('X-Analytics-Capability', ''), viewer.capability)

        def do_GET(self):
            if not self._host_ok():
                self._send(400, {'ok': False, 'code': 'HOST_REJECTED', 'message': '로컬 주소만 허용합니다.'})
                return
            path = urlparse(self.path).path
            if path == '/api/health':
                self._send(200, {'ok': True, 'service': 'de-analytics', 'ready': self._ready(), 'label': viewer.profile_label})
                return
            if path in ('/', '/index.html', '/app.js', '/analysis.js', '/style.css'):
                name = 'index.html' if path == '/' else path[1:]
                body = (viewer.root / name).read_bytes()
                if name == 'index.html' and viewer.source_notice:
                    banner = '<aside class="source-notice" role="status">' + escape(viewer.source_notice) + '</aside>'
                    body = body.replace(b'<header>', (banner + '<header>').encode('utf-8'), 1)
                self._send_bytes(200, body, STATIC_FILES[name])
                return
            self._send(404, {'ok': False, 'code': 'NOT_FOUND', 'message': '없는 주소입니다.'})

        def do_POST(self):
            if not self._host_ok() or not self._origin_ok():
                self._send(400, {'ok': False, 'code': 'HOST_REJECTED', 'message': '로컬 주소만 허용합니다.'})
                return
            if not self._authorized():
                self._send(403, {'ok': False, 'code': 'CAPABILITY', 'message': '이 브라우저 세션만 분석할 수 있습니다.'})
                return
            if self.headers.get('Content-Type', '').split(';')[0] not in ('application/json', 'application/octet-stream'):
                self._send(415, {'ok': False, 'code': 'CONTENT_TYPE', 'message': '지원하지 않는 요청입니다.'})
                return
            length = int(self.headers.get('Content-Length', '0') or 0)
            if length < 0 or length > MAX_BODY:
                self._send(413, {'ok': False, 'code': 'BODY_LIMIT', 'message': '요청이 너무 큽니다. NDJSON으로 나누세요.'})
                return
            raw = self.rfile.read(length)
            viewer.touch()
            path = urlparse(self.path).path
            try:
                if path == '/api/shutdown':
                    self._send(200, {'ok': True})
                    threading.Thread(target=viewer.server.shutdown, daemon=True).start()
                    return
                if path == '/api/heartbeat':
                    self._send(200, {'ok': True})
                    return
                if path == '/api/query':
                    self._send(200, viewer.query(loads_strict(raw)))
                    return
                if path == '/api/reports/create':
                    result = viewer.query(loads_strict(raw), paginate=False)
                    kind = (loads_strict(raw).get('format') or 'csv')
                    text = result_csv(result) if kind == 'csv' else html_report(result) if kind == 'html' else canonical(result['filters'])
                    self._send(200, {'ok': True, 'format': kind, 'body': text, 'quality_flags': result['quality_flags']})
                    return
                if path == '/api/dataset/open':
                    # Imports share staging paths. Hold ownership through
                    # publication so another request cannot replace that DB.
                    with viewer.lock:
                        self._open(raw)
                    return
                if path == '/api/jobs/cancel':
                    job_id = loads_strict(raw).get('job_id')
                    job = viewer.jobs.get(job_id)
                    if job:
                        job['cancel'].set()
                    self._send(200, {'ok': True, 'code': 'CANCEL_REQUESTED', 'message': '취소를 요청했습니다.'})
                    return
                self._send(404, {'ok': False, 'code': 'NOT_FOUND', 'message': '없는 주소입니다.'})
            except ContractError as exc:
                message = '분석할 자료를 아직 열지 않았습니다.' if exc.code == 'NO_DATASET' else '요청을 처리하지 못했습니다.'
                self._send(400, {'ok': False, 'code': exc.code, 'message': message, 'request_id': secrets.token_hex(8)})
            except Exception:
                self._send(500, {'ok': False, 'code': 'INTERNAL', 'message': '분석 중 오류가 났습니다.', 'request_id': secrets.token_hex(8)})

        def _ready(self):
            if viewer.data_path is None or not viewer.data_path.exists():
                return False
            try:
                db = open_ready(viewer.data_path)
                db.close()
                return True
            except ContractError:
                return False

        def _open(self, raw):
            if self.headers.get('Content-Type', '').startswith('application/octet-stream'):
                text = raw.decode('utf-8')
                destination = viewer.root / 'data' / 'opened.sqlite'
                destination.parent.mkdir(exist_ok=True)
                try:
                    import_json_text(destination, text, 'ANALYTICS', viewer.subject_secret)
                except ContractError as exc:
                    if exc.code != 'JSON_INVALID' or not text.strip():
                        raise
                    # The file chooser accepts line-delimited collector exports
                    # too. Keep pretty JSON on its original path and reuse the
                    # bounded NDJSON importer without publishing partial data.
                    with tempfile.TemporaryDirectory(prefix='viewer-import-', dir=destination.parent) as folder:
                        source = Path(folder) / 'input.ndjson'
                        source.write_bytes(raw)
                        import_ndjson(destination, source, 'ANALYTICS', viewer.subject_secret)
                viewer.data_path = destination
                viewer.profile_label = 'UNKNOWN'
                self._send(200, {'ok': True, 'dataset': 'opened', 'label': viewer.profile_label})
                return
            payload = loads_strict(raw)
            kind = payload.get('kind')
            if kind == 'demo':
                from analytics_demo import build_demo
                destination = viewer.root / 'data' / 'demo.sqlite'
                build_demo(destination)
                viewer.data_path = destination
                viewer.profile_label = 'SYNTHETIC_TEST_ONLY'
                self._send(200, {'ok': True, 'dataset': 'demo', 'label': 'SYNTHETIC_TEST_ONLY'})
                return
            if kind == 'package':
                name = Path(str(payload.get('name') or '')).name
                source = viewer.root / 'data' / name
                if not source.is_file() or source.suffix.lower() != '.zip':
                    raise ContractError('OPEN_UNSUPPORTED')
                destination = viewer.root / 'data' / 'package.sqlite'
                export_sqlite_from_package(source, destination)
                viewer.data_path = destination
                viewer.profile_label = 'UNKNOWN'
                self._send(200, {'ok': True, 'dataset': 'package', 'label': viewer.profile_label})
                return
            raise ContractError('OPEN_UNSUPPORTED')

        def _send(self, status, payload):
            body = canonical(payload).encode('utf-8')
            self._send_bytes(status, body, 'application/json; charset=utf-8')

        def _send_bytes(self, status, body, content_type):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(body)

    return Handler


def serve(root, data_path=None, port=8766, idle_seconds=120, open_browser=True, source_notice=''):
    viewer = Viewer(root, data_path, idle_seconds, source_notice)
    handler = make_handler(viewer)
    bind_port = port or 0
    try:
        server = ThreadingHTTPServer(('127.0.0.1', bind_port), handler)
    except OSError:
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    viewer.server = server
    actual = server.server_port
    url = f'http://127.0.0.1:{actual}/#{viewer.capability}'

    def idle():
        while True:
            time.sleep(2)
            if viewer.idle_seconds and time.time() - viewer.last_seen > viewer.idle_seconds and not viewer.jobs:
                server.shutdown()
                return
    if idle_seconds:
        threading.Thread(target=idle, daemon=True).start()
    print(f'analytics {url}', flush=True)
    if open_browser:
        import webbrowser
        webbrowser.open(url)
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0
