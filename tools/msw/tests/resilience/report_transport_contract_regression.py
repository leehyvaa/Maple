"""Authored reporter -> cached transport -> loopback collector contract.

Game DataStorage is poisoned. The HTTP client may connect only to this fixture's
loopback server; DiscordWorker always receives a fake transport. Native Maker
scheduling/TLS, remote receipt and published rollout are deliberately not tested.
"""
import json
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.resilience import resilience_reporting_regression as producer_ports
from collector import Archive, DiscordWorker, handler
from resilience_reporting import EVENT_TYPES


class ReportTransportContracts(unittest.TestCase):
    def setUp(self):
        producer_ports.ResilienceProducerTests.setUp(self)
        self.h.load_class('ResilienceShapeLogic')
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'isolated.sqlite'
        self.archive = Archive(self.path)
        self.http_bodies = []
        self.outage = False
        self.lose_ack = False
        self.ingest_429 = False
        self.server = None
        self.addCleanup(self.stop_server)
        self.lua.execute('''
            switches={};_ResiliencePolicyLogic.IsEnabled=function(_,key)return switches[key]~=false end
            game={gold=913,receipt='UNCHANGED',barrier='KEEP',pending='FROZEN_BYTES'}
            memo={}
        ''')
        self.start_server()
        self.lua.globals()._HttpService.PostAndWait = self.post_local

    def tearDown(self):
        producer_ports.ResilienceProducerTests.tearDown(self)

    def start_server(self):
        self.archive = Archive(self.path)
        ingest = self.archive.ingest
        def guarded_ingest(document):
            if self.outage:
                raise RuntimeError('SYNTHETIC_ARCHIVE_UNAVAILABLE')
            return ingest(document)
        self.archive.ingest = guarded_ingest
        base_handler = handler(self.archive, 'synthetic-token-not-a-secret-0123456789')
        fixture = self
        class IsolatedFaultHandler(base_handler):
            def do_POST(self):
                if fixture.ingest_429:
                    self.reply(429, {'ok': False, 'retry_after': 12})
                    return
                super().do_POST()
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), IsolatedFaultHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={'poll_interval': 0.01}, daemon=True)
        self.thread.start()
        self.origin = 'http://127.0.0.1:' + str(self.server.server_port)
        producer_ports.ResilienceProducerTests.warm(self)
        self.transport._T.config.url = self.origin

    def stop_server(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(2)
            self.server = None

    def post_local(self, _http, url, raw, _content_type, headers):
        parsed = urlsplit(url)
        self.assertEqual(parsed.scheme, 'http')
        self.assertEqual(parsed.hostname, '127.0.0.1')
        self.assertEqual(parsed.port, self.server.server_port)
        self.assertEqual(parsed.path, '/ingest')
        self.http_bodies.append(raw)
        request = urllib.request.Request(url, data=raw.encode('utf-8'), headers={
            'Authorization': headers.Authorization, 'Content-Type': 'application/json'})
        # No proxy or redirect handler can send this fixture request elsewhere.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        try:
            with opener.open(request, timeout=2) as response:
                body = response.read(65536).decode('utf-8')
        except urllib.error.HTTPError as error:
            body = error.read(65536).decode('utf-8')
        if self.lose_ack:
            return '{"ok":false,"code":"SYNTHETIC_ACK_LOST"}'
        return body

    def record(self, event_type='DOMAIN_ISOLATED', event_id=None):
        event = producer_ports.ResilienceProducerTests.event(self)
        event.eventType = event_type
        if event_id:
            event.eventId = event_id
        self.report.Record(self.report, None, event)

    def advance(self, seconds):
        self.lua.globals().now += seconds * 1000
        self.lua.globals()._UtilLogic.ElapsedSeconds += seconds

    def assert_game_untouched(self):
        self.lua.execute("assert(game.gold==913 and game.receipt=='UNCHANGED' and game.barrier=='KEEP' and game.pending=='FROZEN_BYTES')")

    def prepare_client_recovery(self):
        for name, methods in (
                ('UIRequestWaitLogic', None), ('ResilienceClientMetricBridgeLogic', None),
                ('UIScreenCoordinatorLogic', {'InstallResilienceWaitPorts'}),
                ('ServerApplicationCompositionLogic', {'InstallResilienceClientMetricPorts'})):
            self.h.load_class(name, methods) if methods else self.h.load_class(name)
        self.lua.execute('''
            senderUserId='fixture-user';clientBridge={_T={}}
            _UserService={UserEntities={Values={}},
                GetUserEntityByUserId=function()return {PlayerComponent={UserId='fixture-user'},GetComponent=function()return clientBridge end}end}
            _ResiliencePolicyLogic.IsClientWaitRecoveryEnabled=function()return false end
            _UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
            _ServerApplicationCompositionLogic:InstallResilienceClientMetricPorts()
            clientWait=_UIRequestWaitLogic;released=0
            clientWait:Track({active=true},'GetShop','original',{
                visual=function()error('PRIVATE_UI_EXCEPTION_CANARY')end,
                expired=function()released=released+1 end})
        ''')

    def test_actual_ui_recovery_reaches_isolated_collector_without_account_or_deadline_misclassification(self):
        self.prepare_client_recovery()
        self.lua.execute('clientWait:OnUpdate(60);assert(released==1 and next(clientWait.Entries)==nil)')
        self.advance(60)
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        self.report.Flush(self.report)
        with self.archive.connect() as db:
            events = [json.loads(row[0]) for row in db.execute('SELECT body FROM resilience_events')]
            windows = [json.loads(row[0]) for row in db.execute('SELECT body FROM resilience_windows')]
            fingerprints = db.execute('SELECT root_fingerprint,fingerprint FROM resilience_events').fetchall()
        self.assertEqual(len(events), 1)
        event = events[0]
        self.assertEqual((event['ruleId'], event['occurrenceCount'], event['requestKind']),
                         ('UI.WAIT.VISUAL', 1, 'CLIENT_REPORTED'))
        self.assertRegex(event['ruleLocation'], r'Shared/UIShell/Screen/UIRequestWaitLogic\.mlua:\d+$')
        self.assertTrue(all(len(value) == 64 for value in fingerprints[0]))
        self.assertNotIn('profileCode', event)
        self.assertNotIn('preFailure', event)
        self.assertNotIn('PRIVATE_UI', ''.join(self.http_bodies))
        counts = {(row['metric'], row['operation']): row['value'] for row in windows[0]['counters']}
        self.assertEqual(counts[('client_recovery_occurrences', 'UI.WAIT.VISUAL')], 1)
        for deadline in ('VISUAL', 'HARD'):
            self.assertEqual(counts[('client_wait_eligible', 'CLIENT:GetShop:' + deadline)], 1)
            self.assertEqual(counts[('client_wait_timeout', 'CLIENT:GetShop:' + deadline)], 1)
        self.assertFalse(any(key[0] in ('login_failed', 'request_failed', 'commit_failed') for key in counts))
        self.assert_game_untouched()

    def test_client_recovery_reporting_and_counter_four_switch_combinations_are_independent(self):
        for reporting, counters in ((False, False), (False, True), (True, False), (True, True)):
            with self.subTest(reporting=reporting, counters=counters):
                self.report.OnEndPlay(self.report)
                self.report.OnBeginPlay(self.report)
                self.prepare_client_recovery()
                self.lua.globals().switches.RESILIENCE_REPORTING_ENABLED = reporting
                self.lua.globals().switches.RESILIENCE_COUNTERS_ENABLED = counters
                self.lua.execute('clientWait:OnUpdate(60);assert(released==1)')
                self.assertEqual(len(self.report._T.events), 1 if reporting else 0)
                values = {(v.metric, v.operation): v.value for v in self.report._T.counters.values()}
                self.assertEqual(values.get(('client_recovery_occurrences', 'UI.WAIT.VISUAL'), 0), 1 if counters else 0)
                self.assertFalse(any(key[0] in ('login_failed', 'request_failed', 'commit_failed') for key in values))
                self.lua.execute('clientWait:OnEndPlay()')
                self.assertEqual(len(self.lua.globals().clientWait.RecoveryCounters), 0)
                self.assert_game_untouched()

    def test_transport_outage_overflow_restart_duplicate_and_429_without_native_storage(self):
        # Full/cold queue: collecting and the first attempted flush never resolve configuration from DB.
        for index in range(400):
            self.record(event_id='queued-' + str(index))
        self.assertLessEqual(len(self.report._T.events), 256)
        self.assertLessEqual(self.report._T.eventBytes, 131072)
        self.assertGreater(self.report._T.droppedEvents, 0)
        self.transport._T.configStatus = None
        self.report.Flush(self.report)
        self.assertEqual(self.report._T.pending.attempts, 0)
        self.assertFalse(self.http_bodies)
        # Authenticated real loopback /ingest returns 503 during a collector storage outage.
        self.transport._T.configStatus = 'VALID'
        self.outage = True
        for _ in range(3):
            self.report.Flush(self.report)
            self.advance(60)
        self.assertEqual(len(self.http_bodies), 3)
        self.assertEqual(len(set(self.http_bodies)), 1)
        self.assertIsNone(self.report._T.pending)
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM documents').fetchone()[0], 0)
        # HTTP 429 at ingestion cannot create an unbounded game-side retry or DB fallback either.
        self.outage = False
        self.ingest_429 = True
        for _ in range(3):
            self.report.Flush(self.report)
            self.advance(60)
        self.assertEqual(len(self.http_bodies), 6)
        self.assertEqual(len(set(self.http_bodies[-3:])), 1)
        self.assertIsNone(self.report._T.pending)
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM documents').fetchone()[0], 0)
        self.ingest_429 = False
        # Counter windows also have an independent, finite queue, even while events fill theirs.
        for _ in range(5):
            self.advance(60)
            self.report.CaptureWindow(self.report)
        self.assertEqual(len(self.report._T.windows), 3)
        self.assertGreater(self.report._T.droppedWindows, 0)
        # Producer restart deliberately loses bounded volatile telemetry, never writes fallback records.
        old_producer = self.report._T.producerId
        self.report.OnEndPlay(self.report)
        self.report.OnBeginPlay(self.report)
        self.assertNotEqual(self.report._T.producerId, old_producer)
        self.assertEqual(len(self.report._T.events), 0)
        self.assertIsNone(self.report._T.pending)
        self.outage = False
        self.lose_ack = True
        self.record(event_id='committed-before-ack-loss')
        self.report.Flush(self.report)
        frozen = self.http_bodies[-1]
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM resilience_events').fetchone()[0], 1)
        # Collector restart reopens durable SQLite; identical game retry must not duplicate events or alerts.
        self.stop_server()
        self.start_server()
        self.lose_ack = False
        self.advance(10)
        self.report.Flush(self.report)
        self.assertEqual(self.http_bodies[-1], frozen)
        self.assertIsNone(self.report._T.pending)
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM documents').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM resilience_events').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM alerts').fetchone()[0], 1)
            db.execute('UPDATE alerts SET due=0')
        # The real delivery worker uses only this fake callback, never a Discord request.
        calls = []
        answers = iter([(429, '{"retry_after":12}', {}), (200, '{"id":"synthetic-message"}', {})])
        def discord_port(body):
            calls.append(body)
            return next(answers)
        worker = DiscordWorker(self.archive, 'https://discord.com/api/webhooks/123/synthetic', discord_port)
        self.assertEqual(worker.tick(0), 'RETRY')
        self.assertEqual(worker.tick(11), 'IDLE')
        restarted = DiscordWorker(Archive(self.path), 'https://discord.com/api/webhooks/123/synthetic', discord_port)
        self.assertEqual(restarted.tick(12), 'SENT')
        self.assertEqual(restarted.tick(100), 'IDLE')
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0], calls[1])
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT state,message_id,attempts FROM alerts').fetchone(),
                             ('SENT', 'synthetic-message', 2))
        self.assert_game_untouched()

    def test_typed_events_fingerprints_and_counters_reach_isolated_http_collector(self):
        for kind in sorted(EVENT_TYPES):
            event = producer_ports.ResilienceProducerTests.event(self)
            event.eventType, event.eventId = kind, 'typed-' + kind
            event.ruleId = 'PERSIST.INCIDENT.WRITE'
            event.requestKind, event.requestOperation = 'USER_MUTATION', 'LEAGUE_REWARD_CHEST'
            event.nativeWriteCode, event.confirmationReadCode = 1000001, 1000006
            event.failureLocation = 'Shared/Persistence/PlayerDBManagerComponent.mlua:1'
            event.terminalTransitionLocation = 'Shared/Persistence/PlayerDBManagerComponent.mlua:1'
            event.payload, event.rawException = 'PRIVATE_PAYLOAD_CANARY', 'PRIVATE_EXCEPTION_CANARY'
            self.report.Record(self.report, None, event)
        self.report.RecordCounter(self.report, 'login_attempted', 'LOGIN_BOOTSTRAP', 5)
        self.report.RecordCounter(self.report, 'login_succeeded', 'LOGIN_BOOTSTRAP', 4)
        self.report.RecordCounter(self.report, 'login_failed', 'LOGIN_BOOTSTRAP', 1)
        self.report.ObserveResponse(self.report, 'LEAGUE_REWARD_CHEST', 2101, True)
        self.report.ObserveResponse(self.report, 'LEAGUE_REWARD_CHEST', 20, False)
        self.advance(60)
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        self.report.Flush(self.report)
        with self.archive.connect() as db:
            events = [json.loads(row[0]) for row in db.execute('SELECT body FROM resilience_events')]
            windows = [json.loads(row[0]) for row in db.execute('SELECT body FROM resilience_windows')]
            fingerprints = db.execute('SELECT root_fingerprint,fingerprint FROM resilience_events').fetchall()
        self.assertEqual({row['eventType'] for row in events}, EVENT_TYPES)
        for row in events:
            self.assertTrue(row['preFailure']['RequestReady'])
            self.assertFalse(row['postTransition']['RequestReady'])
            self.assertEqual((row['nativeWriteCode'], row['confirmationReadCode']), (1000001, 1000006))
            self.assertEqual(row['requestKind'], 'USER_MUTATION')
            self.assertRegex(row['ruleLocation'], r'\.mlua:\d+$')
        self.assertTrue(all(len(root) == len(fingerprint) == 64 for root, fingerprint in fingerprints))
        counts = {row['metric']: row['value'] for row in windows[0]['counters'] if row['metric'] != 'auto_action'}
        self.assertEqual((counts['login_attempted'], counts['login_succeeded'], counts['login_failed']), (5, 4, 1))
        self.assertEqual((counts['request_completed'], counts['request_failed'], counts['request_slow']), (2, 1, 1))
        self.assertNotIn('PRIVATE_', ''.join(self.http_bodies))
        # Same rule/cause across builds keeps recurrence identity while build fingerprint changes.
        event = producer_ports.ResilienceProducerTests.event(self)
        event.eventType, event.eventId, event.ruleId = 'WRITE_UNCERTAIN', 'typed-next-build', 'PERSIST.INCIDENT.WRITE'
        self.lua.globals()._SupportInquiryPolicyLogic.BuildId = 'next-build'
        self.report.Record(self.report, None, event)
        self.report.Flush(self.report)
        with self.archive.connect() as db:
            rows = db.execute("SELECT root_fingerprint,fingerprint FROM resilience_events WHERE event_id IN ('typed-WRITE_UNCERTAIN','typed-next-build')").fetchall()
        self.assertEqual(rows[0][0], rows[1][0])
        self.assertNotEqual(rows[0][1], rows[1][1])
        self.assert_game_untouched()

    def test_counter_switch_off_discards_already_frozen_pending_window_and_on_has_fresh_delta(self):
        self.report.RecordCounter(self.report, 'login_attempted', 'LOGIN_BOOTSTRAP', 9)
        self.advance(60)
        self.report.CaptureWindow(self.report)
        self.outage = True
        self.report.Flush(self.report)
        self.assertTrue(self.report._T.pending.window)
        self.lua.execute('switches.RESILIENCE_COUNTERS_ENABLED=false')
        self.outage = False
        self.record(event_id='event-after-window-off')
        self.report.Flush(self.report)
        self.assertIsNone(self.report._T.pending)
        self.assertNotIn('resilienceWindow', json.loads(self.http_bodies[-1]))
        self.lua.execute('switches.RESILIENCE_COUNTERS_ENABLED=true')
        self.report.RecordCounter(self.report, 'login_succeeded', 'LOGIN_BOOTSTRAP', 1)
        self.advance(60)
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        with self.archive.connect() as db:
            windows = [json.loads(row[0]) for row in db.execute('SELECT body FROM resilience_windows')]
        self.assertEqual(len(windows), 1)
        self.assertEqual(windows[0]['counters'], [{'metric': 'login_succeeded', 'operation': 'LOGIN_BOOTSTRAP', 'value': 1}])
        self.assert_game_untouched()

    def test_each_reporting_flag_off_and_on_controls_only_its_channel(self):
        self.report.RecordCounter(self.report, 'login_attempted', 'LOGIN_BOOTSTRAP', 1)
        self.report.RecordCounter(self.report, 'request_inflight', 'TEST', 1)
        self.advance(60)
        self.report.CaptureWindow(self.report)
        self.lua.execute('switches.RESILIENCE_COUNTERS_ENABLED=false')
        self.record(event_id='event-while-counters-off')
        self.report.Flush(self.report)
        self.assertEqual(len(self.http_bodies), 1)
        self.assertNotIn('resilienceWindow', json.loads(self.http_bodies[-1]))
        self.advance(60)
        self.report.CaptureWindow(self.report)
        self.assertEqual(len(self.report._T.windows), 0)
        self.lua.execute('switches.RESILIENCE_REPORTING_ENABLED=false;switches.RESILIENCE_COUNTERS_ENABLED=true')
        self.record(event_id='must-not-report')
        self.report.RecordCounter(self.report, 'login_succeeded', 'LOGIN_BOOTSTRAP', 1)
        self.advance(60)
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        document = json.loads(self.http_bodies[-1])
        self.assertFalse(document['resilienceEvents'])
        counts = {row['metric']: row['value'] for row in document['resilienceWindow']['counters']}
        self.assertEqual(counts['login_succeeded'], 1)
        self.assertNotIn('login_attempted', counts)
        self.assertNotIn('request_inflight', counts)
        self.lua.execute('''
            switches.RESILIENCE_COUNTERS_ENABLED=false
            _ResilienceReportLogic:RecordShapes(memo,{_ResilienceShapeLogic:Capture('Resources',{schemaVersion=4},'RAW_JSON','LEGACY_KEY')},{})
            switches.RESILIENCE_SHAPE_CAPTURE_ENABLED=false
        ''')
        before = len(self.http_bodies)
        self.report.Flush(self.report)
        self.assertEqual(len(self.http_bodies), before)
        self.assertEqual(len(self.report._T.shapes), 0)
        self.lua.execute("switches.RESILIENCE_REPORTING_ENABLED=true")
        self.record(event_id='after-on')
        self.report.Flush(self.report)
        self.assertEqual(json.loads(self.http_bodies[-1])['resilienceEvents'][0]['eventId'], 'after-on')
        self.assert_game_untouched()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        raise AssertionError('EXTERNAL_REDIRECT_FORBIDDEN')


if __name__ == '__main__':
    unittest.main(verbosity=2)
