"""Regression coverage for viewer report population and dataset provenance state."""
import json
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_http import Viewer, make_handler
from analytics_store import import_documents


SECRET = 'viewer-report-provenance-synthetic-secret-32'


def created(identity):
    return {
        'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1,
        'batchId': 'batch-' + identity, 'worldId': 'viewer-test',
        'environment': 'MAKER', 'producerBootId': 'synthetic-boot',
        'events': [{
            'event_name': 'account_created', 'event_version': 1,
            'event_id': 'created-' + identity, 'subject_ref': identity,
            'source_authority': 'SERVER_COMMITTED', 'occurred_at_utc_ms': 10,
            'payload': {'created_at_utc_ms': 10},
        }],
    }


FRONTEND = r'''
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const [root, origin, capability, uploadText] = process.argv.slice(1);
class Element {
  constructor() { this.children = []; this.dataset = {}; this.value = ''; this.textContent = ''; this.disabled = false; this.files = []; }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = items; }
  click() {}
}
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const elements = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(match => [match[1], new Element()]));
const bannerMatch = html.match(/<p id="banner">([^<]*)<\/p>/);
elements.banner.textContent = bannerMatch ? bannerMatch[1] : '';
const defaultBanner = elements.banner.textContent;
const requests = [];
let pending = 0;
let savedBlob = null;
const objectUrls = {createObjectURL(blob) { savedBlob = blob; return 'blob:synthetic'; }, revokeObjectURL() {}};
async function transport(route, options) {
  const request = {route, body: typeof options?.body === 'string' ? JSON.parse(options.body) : null};
  requests.push(request);
  pending++;
  try { return await fetch(new URL(route, origin), options); }
  finally { pending--; }
}
const context = vm.createContext({
  document: {getElementById: id => elements[id] || null, createElement: () => new Element()},
  location: {hash: '#' + capability, pathname: '/', search: ''},
  history: {replaceState() {}}, window: {}, fetch: transport, setInterval() {}, setTimeout(fn) { fn(); },
  Blob, URL: Object.assign(URL, objectUrls)
});
vm.runInContext(fs.readFileSync(path.join(root, 'app.js'), 'utf8'), context);
const sleep = () => new Promise(resolve => setTimeout(resolve, 10));
async function until(predicate) {
  for (let i = 0; i < 500; i++) { if (predicate()) return; await sleep(); }
  throw Error('UI callback did not settle: ' + elements.quality.textContent);
}
async function settled() {
  await until(() => pending === 0); await sleep(); await until(() => pending === 0); await sleep();
}
async function click(element) { if (!element.disabled) element.onclick(); await settled(); }
async function navigate(target) { await click(elements.nav.children.find(button => button.dataset.screen === target)); }
async function main() {
  await until(() => elements.nav.children.length === 12);
  await settled();
  await navigate('collection');
  const initialQuery = requests.filter(request => request.route === '/api/query').at(-1).body;
  assert.deepEqual(initialQuery.filters, {});

  elements.query.value = 'character-134';
  savedBlob = null;
  await click(elements.csv);
  const unappliedReport = requests.filter(request => request.route === '/api/reports/create').at(-1).body;
  assert.deepEqual(unappliedReport.filters, {}, 'unapplied input must not change report population');
  const unappliedCsv = await savedBlob.text();
  assert.ok(unappliedCsv.includes('character-000'));
  assert.ok(unappliedCsv.includes('character-134'));
  savedBlob = null;
  await click(elements.report);
  const unappliedHtmlRequest = requests.filter(request => request.route === '/api/reports/create').at(-1).body;
  assert.deepEqual(unappliedHtmlRequest.filters, {}, 'unapplied input must not change HTML report population');
  const unappliedHtml = await savedBlob.text();
  assert.ok(unappliedHtml.includes('character-000'));
  assert.ok(unappliedHtml.includes('character-134'));

  await click(elements.apply);
  savedBlob = null;
  await click(elements.csv);
  const appliedReport = requests.filter(request => request.route === '/api/reports/create').at(-1).body;
  assert.deepEqual(appliedReport.filters, {query: 'character-134'});
  const appliedCsv = await savedBlob.text();
  assert.ok(appliedCsv.includes('character-134'));
  assert.ok(!appliedCsv.includes('character-133'));
  savedBlob = null;
  await click(elements.report);
  const appliedHtmlRequest = requests.filter(request => request.route === '/api/reports/create').at(-1).body;
  assert.deepEqual(appliedHtmlRequest.filters, {query: 'character-134'});
  const appliedHtml = await savedBlob.text();
  assert.ok(appliedHtml.includes('character-134'));
  assert.ok(!appliedHtml.includes('character-133'));

  await click(elements.demo);
  assert.equal(elements.banner.textContent, 'SYNTHETIC_TEST_ONLY 데모 자료입니다.');
  elements.file.files = [new Blob([uploadText])];
  elements.file.onchange();
  await settled();
  assert.equal(elements.banner.textContent, defaultBanner,
    'successful real upload must restore the generic local-viewer banner');
}
main().catch(error => { console.error(error); process.exitCode = 1; });
'''


class ViewerReportProvenanceRegressionTests(unittest.TestCase):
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

    def request(self, route, body, *, content_type='application/json'):
        request = urllib.request.Request(
            self.origin + route,
            data=body,
            headers={'Content-Type': content_type, 'X-Analytics-Capability': self.viewer.capability},
        )
        try:
            response = urllib.request.urlopen(request, timeout=5)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)

    def upload(self, text):
        return self.request('/api/dataset/open', text.encode('utf-8'), content_type='application/octet-stream')

    def health(self):
        with urllib.request.urlopen(self.origin + '/api/health', timeout=5) as response:
            return json.load(response)

    def test_report_export_tracks_last_successful_apply_and_real_upload_clears_demo_banner(self):
        result = subprocess.run(
            ['node', '-e', FRONTEND, str(ROOT), self.origin, self.viewer.capability, json.dumps(created('ui-real'))],
            capture_output=True, text=True, encoding='utf-8', timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_failed_real_upload_keeps_demo_provenance_until_a_successful_replacement(self):
        status, payload = self.request('/api/dataset/open', b'{"kind":"demo"}')
        self.assertEqual(status, 200, payload)
        demo_path = self.viewer.data_path
        self.assertEqual(self.health()['label'], 'SYNTHETIC_TEST_ONLY')

        invalid = created('invalid')
        invalid['events'][0]['payload']['token'] = 'synthetic-forbidden-field'
        status, payload = self.upload(json.dumps(invalid))
        self.assertEqual(status, 400, payload)
        self.assertEqual(self.viewer.data_path, demo_path)
        self.assertEqual(self.health()['label'], 'SYNTHETIC_TEST_ONLY')

        status, payload = self.upload(json.dumps(created('real')))
        self.assertEqual(status, 200, payload)
        self.assertEqual(payload['label'], 'UNKNOWN')
        self.assertNotEqual(self.viewer.data_path, demo_path)
        self.assertEqual(self.health()['label'], 'UNKNOWN')


if __name__ == '__main__':
    unittest.main()
