"""Exercise viewer authentication across fresh app.js contexts and real HTTP.

The DOM, history, and tab storage are explicit Node host ports, not a claim of
browser rendering. Every query/report reaches the production loopback handler
and a temporary, importer-created dataset. No installed viewer data is opened.
"""
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_http import Viewer, make_handler
from analytics_store import import_documents


FRONTEND = r'''
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const [root, origin, capability, scenario] = process.argv.slice(1);
const source = fs.readFileSync(path.join(root, 'app.js'), 'utf8');
const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
class Element {
  constructor() { this.children = []; this.dataset = {}; this.value = ''; this.textContent = ''; this.disabled = false; }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = items; }
}
function tabStorage() {
  const values = new Map();
  return {
    getItem(key) { return values.has(key) ? values.get(key) : null; },
    setItem(key, value) { values.set(key, String(value)); }
  };
}
async function boot(fragment, storage) {
  const elements = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(match => [match[1], new Element()]));
  const location = new URL('/?view=local' + fragment, origin);
  const history = [];
  const requests = [];
  const globals = {
    document: {getElementById: id => elements[id] || null, createElement: () => new Element()},
    location,
    history: {replaceState(state, unused, url) { history.push({state, url}); location.href = new URL(url, location).href; }},
    window: {}, setInterval() {}, Blob, URL,
    async fetch(route, options) {
      const response = await fetch(new URL(route, origin), {
        ...options, headers: {...options?.headers, Connection: 'close'}
      });
      requests.push({route, header: options?.headers?.['X-Analytics-Capability'], status: response.status});
      return response;
    }
  };
  Object.defineProperty(globals, 'localStorage', {get() { throw Error('Persistent storage must not be used'); }});
  if (storage === 'denied') {
    Object.defineProperty(globals, 'sessionStorage', {get() { throw Error('Storage disabled by the host'); }});
  } else if (storage !== 'missing') {
    globals.sessionStorage = storage;
  }
  const context = vm.createContext(globals);
  vm.runInContext(source, context);
  for (let i = 0; i < 500 && elements.nav.children.length !== 12; i++) {
    await new Promise(resolve => setTimeout(resolve, 10));
  }
  assert.equal(elements.nav.children.length, 12, 'application startup must finish');
  return {context, location, history, requests};
}
async function query(page) {
  const result = await vm.runInContext("api('/api/query', {metric_id: 'overview', filters: {}})", page.context);
  assert.equal(result.summary.new_users, 1, 'authorized query must read the actual imported dataset');
  return result;
}
function cleanUrl(page) {
  assert.equal(page.location.hash, '');
  assert.equal(page.location.search, '?view=local');
  assert.ok(!page.location.href.includes(capability), 'capability must not remain in the URL');
  assert.ok(page.history.every(item => !JSON.stringify(item).includes(capability)), 'history entries must not retain the capability');
}
async function unauthorized(page) {
  await assert.rejects(() => query(page));
  assert.ok(page.requests.some(request => request.route === '/api/query' && request.status === 403),
            'the real handler, not a client-side stub, must reject an unauthorized tab');
}
async function main() {
  if (scenario === 'launch') {
    const page = await boot('#' + capability, tabStorage());
    await query(page);
    cleanUrl(page);
    assert.ok(page.requests.some(request => request.route === '/api/query' && request.header === capability));
  } else if (scenario === 'reload') {
    const storage = tabStorage();
    const first = await boot('#' + capability, storage);
    await query(first);
    cleanUrl(first);
    // Reload discards all JS variables. Only the cleaned URL and tab storage survive.
    const reloaded = await boot(first.location.hash, storage);
    await query(reloaded);
    cleanUrl(reloaded);
    const report = await vm.runInContext("api('/api/reports/create', {metric_id: 'overview', filters: {}, format: 'csv'})", reloaded.context);
    assert.equal(report.ok, true);
    assert.ok(report.body.includes('account_created'));
  } else if (scenario === 'rotate') {
    const storage = tabStorage();
    await unauthorized(await boot('#expired-synthetic-capability', storage));
    const relaunched = await boot('#' + capability, storage);
    await query(relaunched);
    cleanUrl(relaunched);
    await query(await boot(relaunched.location.hash, storage));
  } else if (scenario === 'empty_tab') {
    await query(await boot('#' + capability, tabStorage()));
    await unauthorized(await boot('', tabStorage()));
  } else if (scenario === 'expired') {
    const storage = tabStorage();
    await unauthorized(await boot('#expired-synthetic-capability', storage));
    await unauthorized(await boot('', storage));
  } else if (scenario === 'denied' || scenario === 'missing') {
    const page = await boot('#' + capability, scenario);
    await query(page);
    cleanUrl(page);
  } else {
    throw Error('Unknown test scenario');
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
'''


class ViewerSessionRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        dataset = root / 'session.sqlite'
        document = {
            'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': 'session-test',
            'worldId': 'session-test-world', 'environment': 'MAKER', 'producerBootId': 'session-test-boot',
            'events': [{'event_name': 'account_created', 'event_version': 1,
                        'event_id': 'synthetic-account', 'subject_ref': 'synthetic-user',
                        'source_authority': 'SERVER_COMMITTED', 'occurred_at_utc_ms': 10,
                        'payload': {'created_at_utc_ms': 10}}],
        }
        import_documents(dataset, [document], 'ANALYTICS', 'session-regression-synthetic-key-32', as_of=20)
        self.viewer = Viewer(root, dataset, idle_seconds=0)
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.viewer))
        self.viewer.server = self.server
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server)

    def stop_server(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()

    def frontend(self, scenario):
        result = subprocess.run(
            ['node', '-e', FRONTEND, str(ROOT), f'http://127.0.0.1:{self.server.server_port}',
             self.viewer.capability, scenario],
            capture_output=True, text=True, encoding='utf-8', timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_initial_fragment_authorizes_requests_and_leaves_no_url_secret(self):
        self.frontend('launch')

    def test_reload_preserves_queries_and_reports_after_the_fragment_is_removed(self):
        self.frontend('reload')

    def test_new_launch_replaces_an_expired_capability_for_later_reloads(self):
        self.frontend('rotate')

    def test_independent_empty_tab_cannot_reuse_another_tabs_authentication(self):
        self.frontend('empty_tab')

    def test_expired_capability_still_fails_server_authorization(self):
        self.frontend('expired')

    def test_storage_access_denied_does_not_break_fragment_launch(self):
        self.frontend('denied')

    def test_missing_storage_api_does_not_break_fragment_launch(self):
        self.frontend('missing')


if __name__ == '__main__':
    unittest.main()
