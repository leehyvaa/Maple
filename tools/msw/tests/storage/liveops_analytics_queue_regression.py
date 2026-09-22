"""Actual mLua producer/transport -> actual collector; only native IO/clock are ports.

No external HTTP, production account data, or Maker runtime is used. The HTTP
port can deliver another committed event while the original request is waiting.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/liveops'))

from mlua_test_harness import create_harness
from analytics_contracts import canonical, validate_batch
from collector import Archive


class AnalyticsQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.archive = Archive(Path(self.temp.name) / 'collector.sqlite')
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('MasterDataValueLogic', {'CopyJsonSafe'})
        self.h.load_class('LiveOpsAnalyticsLogic')
        self.h.load_class('LiveOpsTransportStorageLogic')
        self.lua.execute('''
            now = 1000000
            captureEnabled = true
            Environment.WorldId = 'synthetic-world'
            HttpContentType = {ApplicationJson = 'json'}
            _OperationalFlagLogic.IsFeatureEnabled = function() return captureEnabled end
            _UtcSchedulePolicyLogic.NowUtcMs = function() return now end
            -- Private configuration lookup is a native storage boundary, not a
            -- secret or live server connection in this regression.
            _LiveOpsTransportStorageLogic.Configuration = function()
                return {enabled=true,url='https://unused.invalid',token=string.rep('x',32)}
            end
            _LiveOpsAnalyticsLogic:OnBeginPlay()
        ''')
        self.posts = []
        self.errors = []
        self.during_post = None
        self.response_mode = 'ok'
        self.lua.globals()._HttpService.PostAndWait = self.post

    def post(self, _http, _url, raw, _content_type, _headers):
        document = json.loads(raw)
        self.posts.append(document)
        callback = self.during_post
        self.during_post = None
        if callback is not None:
            callback()
        if self.response_mode == 'exception':
            raise RuntimeError('synthetic transport failure')
        if self.response_mode == 'failed':
            return '{"ok":false}'
        try:
            ack = self.archive.ingest(document)
        except ValueError as exc:
            self.errors.append(str(exc))
            return '{"ok":false}'
        if self.response_mode == 'lost_ack':
            raise RuntimeError('synthetic response lost after durable ingest')
        if self.response_mode == 'wrong_ack':
            ack['ackId'] = 'different-document'
        return json.dumps(ack)

    def record(self, count=1, large=False):
        for _ in range(count):
            if large:
                # Every field is within the real event catalog's limits. A
                # full 128-event document exceeds 64 KiB despite small payloads.
                self.lua.execute('''_LiveOpsAnalyticsLogic:RecordCommitted(
                    'settlement_committed', string.rep('u',64), {
                        run_id=string.rep('r',128), settlement_id=string.rep('s',128),
                        outcome='SUCCESS'})''')
            else:
                self.lua.execute('''_LiveOpsAnalyticsLogic:RecordCommitted(
                    'account_created','synthetic-user',{created_at_utc_ms=now})''')

    def flush(self):
        self.lua.execute('_LiveOpsAnalyticsLogic:Flush()')

    def queued(self):
        return self.lua.eval('#_LiveOpsAnalyticsLogic._T.queue')

    def received(self):
        with self.archive.connect() as db:
            return db.execute('SELECT COUNT(*) FROM event_receipts').fetchone()[0]

    def assert_accounting(self):
        self.lua.execute('''local x=_LiveOpsAnalyticsLogic
            local bytes=0
            for _,item in ipairs(x._T.queue) do bytes=bytes+item.bytes end
            assert(x._T.bytes==bytes,'queue byte accounting mismatch')
        ''')

    def test_split_batches_have_distinct_ids_and_deliver_every_event(self):
        self.record(129)
        self.flush()
        self.flush()
        self.assertEqual(self.errors, [])
        self.assertEqual(self.received(), 129)
        self.assertEqual([len(doc['events']) for doc in self.posts], [128, 1])
        self.assertNotEqual(self.posts[0]['batchId'], self.posts[1]['batchId'])
        self.assertEqual(self.queued(), 0)
        self.assert_accounting()

    def test_success_preserves_events_recorded_during_http_wait(self):
        self.record()

        def concurrent_commit():
            self.record()
            self.flush()  # The in-flight guard must prevent overlapping sends.

        self.during_post = concurrent_commit
        self.flush()
        self.assertEqual(len(self.posts), 1)
        self.assertEqual(self.queued(), 1)
        self.assert_accounting()
        self.flush()
        self.assertEqual(self.received(), 2)
        self.assertEqual(self.queued(), 0)

    def test_lost_ack_retries_identical_document_before_new_events(self):
        self.record()
        self.response_mode = 'lost_ack'
        self.flush()
        self.assertEqual(self.received(), 1)
        self.record()
        self.response_mode = 'ok'
        self.flush()
        self.assertEqual(self.posts[1], self.posts[0])
        self.assertEqual(self.queued(), 1)
        self.flush()
        self.assertEqual(self.received(), 2)
        self.assertEqual(self.queued(), 0)
        self.assert_accounting()

    def test_byte_limit_counts_entire_document_not_only_payloads(self):
        self.record(128, large=True)
        for _ in range(3):
            self.flush()
        self.assertEqual(self.errors, [])
        self.assertEqual(self.received(), 128)
        self.assertEqual(self.queued(), 0)
        self.assertGreater(len(self.posts), 1)
        for document in self.posts:
            validate_batch(document)
            self.assertLessEqual(len(canonical(document).encode('utf-8')), 65536)
        self.assert_accounting()

    def test_expired_queue_releases_bytes_without_an_http_success(self):
        self.record(3)
        self.lua.execute('now=now+600001')
        self.flush()
        self.assertEqual(self.queued(), 0)
        self.assertEqual(len(self.posts), 0)
        self.assertEqual(self.lua.eval('_LiveOpsAnalyticsLogic._T.drops'), 3)
        self.assert_accounting()
        self.flush()
        self.assertEqual(self.lua.eval('_LiveOpsAnalyticsLogic._T.drops'), 3)
        self.record()
        self.flush()
        self.assertEqual(self.received(), 1)

    def test_expired_retry_does_not_reuse_an_accepted_batch_identity(self):
        self.record()
        self.response_mode = 'lost_ack'
        self.flush()
        self.lua.execute('now=now+300000')
        self.record()
        self.lua.execute('now=now+300001')
        self.response_mode = 'ok'
        self.flush()
        self.assertEqual(self.received(), 2)
        self.assertNotEqual(self.posts[0]['batchId'], self.posts[1]['batchId'])
        self.assertEqual(len(self.posts[1]['events']), 1)
        self.assertEqual(self.lua.eval('_LiveOpsAnalyticsLogic._T.drops'), 1)
        self.assert_accounting()

    def test_failure_and_exception_preserve_queue_and_release_inflight(self):
        self.record()
        for mode in ('failed', 'exception', 'wrong_ack'):
            with self.subTest(mode=mode):
                self.response_mode = mode
                self.flush()
                self.assertEqual(self.queued(), 1)
                self.assertFalse(self.lua.eval('_LiveOpsAnalyticsLogic._T.inflight'))
                self.assert_accounting()
        self.response_mode = 'ok'
        self.flush()
        self.assertEqual(self.received(), 1)
        self.assertEqual(self.queued(), 0)

    def test_disabled_capture_and_payload_copy_do_not_send_from_business_path(self):
        self.lua.execute('captureEnabled=false')
        self.record()
        self.assertEqual(self.queued(), 0)
        self.lua.execute('''captureEnabled=true
            local payload={created_at_utc_ms=now}
            _LiveOpsAnalyticsLogic:RecordCommitted('account_created','synthetic-user',payload)
            payload.created_at_utc_ms=5
        ''')
        self.assertEqual(self.posts, [])
        self.flush()
        self.assertEqual(self.posts[0]['events'][0]['payload']['created_at_utc_ms'], 1000000)

    def test_failed_send_preserves_concurrent_commits_and_fifo(self):
        self.record()
        self.response_mode = 'failed'
        self.during_post = lambda: self.record()
        self.flush()
        self.assertEqual(self.queued(), 2)
        self.response_mode = 'ok'
        self.flush()
        self.assertEqual(self.posts[1], self.posts[0])
        self.flush()
        self.assertEqual(self.received(), 2)
        self.assertEqual([doc['events'][0]['event_id'] for doc in self.posts],
                         ['server-guid-1:1', 'server-guid-1:1', 'server-guid-1:2'])
        self.assert_accounting()

    def test_per_minute_attempt_limit_and_recovery_remain_bounded(self):
        self.record()
        self.response_mode = 'failed'
        for _ in range(12):
            self.flush()
        self.assertEqual(len(self.posts), 8)
        self.assertEqual(self.queued(), 1)
        self.lua.execute('now=now+60000')
        self.response_mode = 'ok'
        self.flush()
        self.assertEqual(len(self.posts), 9)
        self.assertEqual(self.received(), 1)


if __name__ == '__main__':
    unittest.main()
