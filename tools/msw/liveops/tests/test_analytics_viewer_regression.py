"""Viewer regressions with temporary data, loopback HTTP and the real UI handlers.

The Node DOM below is an explicit host port, not a browser/rendering claim.
No production data, remote HTTP, or installed package is modified.
"""
import json
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_http import Viewer, make_handler
from analytics_store import Importer, import_documents, open_ready


SECRET = 'viewer-regression-synthetic-secret-32'


def created(identity):
    return {'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1,
            'batchId': 'batch-' + identity, 'worldId': 'viewer-test',
            'environment': 'MAKER', 'producerBootId': 'synthetic-boot',
            'events': [{'event_name': 'account_created', 'event_version': 1,
                        'event_id': 'created-' + identity, 'subject_ref': identity,
                        'source_authority': 'SERVER_COMMITTED', 'occurred_at_utc_ms': 10,
                        'payload': {'created_at_utc_ms': 10}}]}


FRONTEND = r'''
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const [root, origin, capability] = process.argv.slice(1);
class Element {
  constructor() { this.children = []; this.dataset = {}; this.value = ''; this.textContent = ''; this.disabled = false; }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = items; }
}
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const elements = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(match => [match[1], new Element()]));
const requests = [];
let pending = 0;
let intercept = null;
async function transport(route, options) {
  const request = {route, body: typeof options?.body === 'string' ? JSON.parse(options.body) : null};
  requests.push(request);
  pending++;
  try {
    if (intercept) {
      const response = intercept(request, options);
      if (response) return await response;
    }
    return await fetch(new URL(route, origin), options);
  } finally { pending--; }
}
const context = vm.createContext({
  document: {getElementById: id => elements[id] || null, createElement: () => new Element()},
  location: {hash: '#' + capability, pathname: '/', search: ''},
  history: {replaceState() {}}, window: {}, fetch: transport, setInterval() {},
  Blob, URL
});
vm.runInContext(fs.readFileSync(path.join(root, 'app.js'), 'utf8'), context);
const sleep = () => new Promise(resolve => setTimeout(resolve, 10));
async function until(predicate) {
  for (let i = 0; i < 500; i++) { if (predicate()) return; await sleep(); }
  throw Error('UI callback did not settle: ' + elements.quality.textContent);
}
async function settled() {
  await until(() => pending === 0);
  await sleep();
  await until(() => pending === 0);
  await sleep();
}
async function click(element) {
  assert.ok(element, 'missing reachable UI control');
  if (!element.disabled) element.onclick();
  await settled();
}
async function navigate(screen) {
  await click(elements.nav.children.find(button => button.dataset.screen === screen));
}
function column(name) {
  const head = elements.grid.children[0]?.children[0];
  if (!head) return [];
  // Headers show Korean labels; the calculator field name stays on dataset.key.
  const index = head.children.findIndex(cell => cell.dataset.key === name);
  assert.notEqual(index, -1, 'missing column ' + name);
  return elements.grid.children[1].children.map(row => row.children[index].textContent);
}
function lastQuery() { return requests.filter(request => request.route === '/api/query').at(-1).body; }
async function main() {
  await until(() => elements.nav.children.length === 12);
  await settled();
  await navigate('collection');
'''


class ViewerRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.initial = self.root / 'initial.sqlite'
        document = {
            'kind': 'DE_ACCOUNT_EXPORT', 'schemaVersion': 1, 'exportId': 'synthetic-collection',
            'worldId': 'viewer-test', 'environment': 'MAKER', 'profileCode': 'synthetic-owner',
            'observedAtUtcMs': 10, 'complete': True,
            'domains': {'Characters': {'status': 'READABLE', 'data': {'characters': [
                {'id': f'character-{index:03d}', 'level': index} for index in range(135)
            ]}}},
        }
        import_documents(self.initial, [document], 'OWNER_INSPECTION', SECRET, as_of=10)
        self.viewer = Viewer(self.root, self.initial, idle_seconds=0)
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.viewer))
        self.viewer.server = self.server
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)

    def stop_server(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()

    @property
    def origin(self):
        return f'http://127.0.0.1:{self.server.server_port}'

    def request(self, route, body, *, content_type='application/json', authorized=True):
        headers = {'Content-Type': content_type}
        if authorized:
            headers['X-Analytics-Capability'] = self.viewer.capability
        request = urllib.request.Request(self.origin + route, data=body, headers=headers)
        try:
            response = urllib.request.urlopen(request, timeout=5)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def upload(self, text, **kwargs):
        return self.request('/api/dataset/open', text.encode('utf-8'),
                            content_type='application/octet-stream', **kwargs)

    def new_users(self):
        status, result = self.request('/api/query', b'{"metric_id":"overview","filters":{}}')
        self.assertEqual(status, 200, result)
        return result['summary']['new_users']

    def test_main_file_upload_accepts_ndjson_without_requiring_a_final_newline(self):
        text = '\r\n'.join(('', json.dumps(created('one')), '', json.dumps(created('two'))))
        status, result = self.upload(text)
        self.assertEqual(status, 200, result)
        self.assertEqual(self.new_users(), 2)

    def test_main_file_upload_preserves_pretty_json_objects_and_arrays(self):
        for value, count in ((created('one'), 1), ([created('one'), created('two')], 2)):
            with self.subTest(count=count):
                status, result = self.upload(json.dumps(value, indent=2))
                self.assertEqual(status, 200, result)
                self.assertEqual(self.new_users(), count)

    def test_invalid_later_ndjson_record_keeps_the_last_opened_dataset(self):
        status, result = self.upload(json.dumps(created('previous')))
        self.assertEqual(status, 200, result)
        previous_path = self.viewer.data_path
        previous = previous_path.read_bytes()
        status, result = self.upload(json.dumps(created('new')) + '\n{"broken":')
        self.assertEqual(status, 400, result)
        self.assertEqual(self.viewer.data_path, previous_path)
        self.assertEqual(previous_path.read_bytes(), previous)
        self.assertEqual(self.new_users(), 1)

    def test_empty_upload_cannot_replace_the_dataset_with_an_empty_import(self):
        before = self.initial.read_bytes()
        for text in ('', ' \r\n\t\n'):
            with self.subTest(text=text):
                status, result = self.upload(text)
                self.assertEqual(status, 400, result)
                self.assertEqual(result['code'], 'JSON_INVALID')
                self.assertEqual(self.viewer.data_path, self.initial)
                self.assertEqual(self.initial.read_bytes(), before)

    def test_ndjson_reuses_the_existing_per_record_limit(self):
        # Whitespace is valid JSON but still consumes the existing line budget.
        text = json.dumps(created('large')) + ' ' * 2_100_000 + '\n' + json.dumps(created('next'))
        status, result = self.upload(text)
        self.assertEqual(status, 400, result)
        self.assertEqual(result['code'], 'NDJSON_LINE_TOO_LARGE')
        self.assertEqual(self.viewer.data_path, self.initial)

    def test_file_upload_keeps_capability_and_batch_validation(self):
        status, result = self.upload(json.dumps(created('one')), authorized=False)
        self.assertEqual(status, 403, result)
        invalid = created('invalid')
        invalid['events'][0]['payload']['token'] = 'synthetic-forbidden-field'
        status, result = self.upload(json.dumps(created('one')) + '\n' + json.dumps(invalid))
        self.assertEqual(status, 400, result)
        self.assertEqual(result['code'], 'PAYLOAD_FIELD')
        self.assertEqual(self.viewer.data_path, self.initial)

    def overlapping_uploads(self, second_invalid=False):
        # Pause only the scheduling boundary after the first real import has
        # committed its staging DB. Both requests still use the production HTTP
        # handler, importer, validation, SQLite and final file replacement.
        first_staged = threading.Event()
        second_staged = threading.Event()
        first_published = threading.Event()
        second_arrived = threading.Event()
        published_events = []
        real_finish = Importer.finish
        real_touch = self.viewer.touch

        def touch():
            if first_staged.is_set() and not first_published.is_set():
                second_arrived.set()
            real_touch()

        def finish(importer):
            if not first_staged.is_set():
                first_staged.set()
                try:
                    if not second_arrived.wait(3):
                        raise AssertionError('Second HTTP request did not arrive')
                    # A correctly serialized second request cannot stage yet.
                    # Without serialization it replaces this very staging DB.
                    second_staged.wait(1)
                    result = real_finish(importer)
                    db = open_ready(importer.output)
                    try:
                        published_events.extend(row[0] for row in db.execute(
                            'SELECT occurred_at_ms FROM events ORDER BY occurred_at_ms'))
                    finally:
                        db.close()
                    return result
                finally:
                    first_published.set()
            second_staged.set()
            if not first_published.wait(3):
                raise AssertionError('First publication did not finish')
            return real_finish(importer)

        first_document = created('first')
        first_document['events'][0]['occurred_at_utc_ms'] = 11
        first_document['events'][0]['payload']['created_at_utc_ms'] = 11
        second = [created('second-one'), created('second-two')]
        for document, when in zip(second, (22, 33)):
            document['events'][0]['occurred_at_utc_ms'] = when
            document['events'][0]['payload']['created_at_utc_ms'] = when
        if second_invalid:
            second[1]['events'][0]['payload']['token'] = 'synthetic-forbidden-field'
        with patch.object(Importer, 'finish', finish), patch.object(self.viewer, 'touch', touch):
            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(self.upload, json.dumps(first_document))
                self.assertTrue(first_staged.wait(3), 'First import did not stage')
                later = pool.submit(self.upload, json.dumps(second))
                first_response = first.result(timeout=10)
                second_response = later.result(timeout=10)
        self.assertEqual(first_response[0], 200, first_response)
        self.assertEqual(published_events, [11],
                         'A successful upload published another request\'s data')
        return second_response

    def test_overlapping_uploads_publish_only_their_own_complete_dataset(self):
        status, result = self.overlapping_uploads()
        self.assertEqual(status, 200, result)
        self.assertEqual(self.new_users(), 2)
        db = open_ready(self.viewer.data_path)
        try:
            self.assertEqual([row[0] for row in db.execute(
                'SELECT occurred_at_ms FROM events ORDER BY occurred_at_ms')], [22, 33])
        finally:
            db.close()

    def test_overlapping_invalid_upload_preserves_first_success_and_allows_retry(self):
        status, result = self.overlapping_uploads(second_invalid=True)
        self.assertEqual(status, 400, result)
        self.assertEqual(result['code'], 'PAYLOAD_FIELD')
        self.assertEqual(self.new_users(), 1)
        status, result = self.upload(json.dumps(created('retry')))
        self.assertEqual(status, 200, result)
        self.assertEqual(self.new_users(), 1)

    def frontend(self, assertions):
        script = FRONTEND + assertions + '\n}\nmain().catch(error => { console.error(error); process.exitCode = 1; });\n'
        completed = subprocess.run(['node', '-e', script, str(ROOT), self.origin, self.viewer.capability],
                                   capture_output=True, text=True, encoding='utf-8', timeout=20)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_frontend_pages_cover_all_rows_and_failed_next_can_retry(self):
        self.frontend(r'''
  const first = column('item_id');
  assert.equal(first.length, 100);
  assert.ok(elements.nextPage, 'first 100 rows have no next-page control');
  assert.equal(elements.previousPage.disabled, true);
  intercept = request => request.route === '/api/query' ? Promise.resolve({json: async () => ({ok: false, code: 'TEST_READ_FAILED'})}) : null;
  await click(elements.nextPage);
  assert.deepEqual(column('item_id'), first);
  assert.equal(elements.previousPage.disabled, true);
  assert.equal(elements.nextPage.disabled, false);
  intercept = null;
  await click(elements.nextPage);
  const second = column('item_id');
  assert.equal(second.length, 35);
  assert.equal(lastQuery().cursor, '100');
  assert.equal(elements.nextPage.disabled, true);
  assert.equal(new Set([...first, ...second]).size, 135);
  assert.deepEqual([...first, ...second], Array.from({length: 135}, (_, index) => 'character-' + String(134 - index).padStart(3, '0')));
  const requestCount = requests.length;
  await click(elements.nextPage);
  assert.equal(requests.length, requestCount);
  await click(elements.previousPage);
  assert.deepEqual(column('item_id'), first);
  assert.equal(elements.previousPage.disabled, true);
''')

    def test_frontend_page_filters_stay_fixed_until_apply_and_reset_on_navigation(self):
        self.frontend(r'''
  elements.query.value = 'character-134';
  await click(elements.nextPage);
  assert.equal(column('item_id').length, 35, 'unapplied input must not change a page cursor query');
  assert.deepEqual(lastQuery().filters, {});
  await click(elements.apply);
  assert.deepEqual(column('item_id'), ['character-134']);
  assert.ok(lastQuery().cursor == null);
  assert.equal(elements.previousPage.disabled, true);
  assert.equal(elements.nextPage.disabled, true);
  elements.query.value = '';
  await click(elements.apply);
  await click(elements.nextPage);
  await navigate('accounts');
  assert.equal(lastQuery().metric_id, 'accounts');
  assert.ok(lastQuery().cursor == null);
  assert.equal(elements.previousPage.disabled, true);
  await navigate('collection');
  assert.equal(column('item_id').length, 100);
  assert.ok(lastQuery().cursor == null);
''')

    def test_frontend_late_page_success_and_error_cannot_overwrite_a_new_filter(self):
        self.frontend(r'''
  for (const failure of [false, true]) {
    elements.query.value = '';
    await click(elements.apply);
    assert.ok(elements.nextPage, 'pagination must be reachable');
    let release;
    intercept = request => {
      if (request.route !== '/api/query' || request.body.cursor !== '100') return null;
      return new Promise(resolve => { release = () => resolve({json: async () => failure
        ? {ok: false, code: 'STALE_FAILURE'}
        : {ok: true, rows: [{item_id: 'STALE_ROW'}], summary: {}, next_cursor: null, matched: 135}}); });
    };
    elements.nextPage.onclick();
    await until(() => Boolean(release));
    elements.query.value = 'character-134';
    elements.apply.onclick();
    await until(() => column('item_id').length === 1 && column('item_id')[0] === 'character-134');
    release();
    await settled();
    assert.deepEqual(column('item_id'), ['character-134']);
    assert.ok(!elements.quality.textContent.includes('STALE'));
    assert.equal(elements.previousPage.disabled, true);
    assert.equal(elements.nextPage.disabled, true);
    intercept = null;
  }
''')

    def test_frontend_file_selection_opens_ndjson_and_discards_the_old_cursor(self):
        documents = []
        for identity in ('first', 'second'):
            documents.append({
                'kind': 'DE_ACCOUNT_EXPORT', 'schemaVersion': 1, 'exportId': identity,
                'worldId': 'viewer-test', 'environment': 'MAKER', 'profileCode': identity,
                'observedAtUtcMs': 20, 'complete': True,
                'domains': {'Characters': {'status': 'READABLE', 'data': {'characters': [
                    {'id': identity + '-character', 'level': 1}
                ]}}},
            })
        text = '\n'.join(json.dumps(document) for document in documents)
        self.frontend(r'''
  await click(elements.nextPage);
  assert.equal(column('item_id').length, 35);
  elements.file.files = [new Blob([UPLOAD_TEXT])];
  elements.file.onchange();
  await settled();
  assert.equal(column('item_id').length, 2);
  assert.ok(lastQuery().cursor == null);
  assert.equal(elements.previousPage.disabled, true);
  assert.equal(elements.nextPage.disabled, true);
'''.replace('UPLOAD_TEXT', json.dumps(text)))


if __name__ == '__main__':
    unittest.main()
