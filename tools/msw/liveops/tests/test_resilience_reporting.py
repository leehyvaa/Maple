"""Local collector contracts; synthetic SQLite and fake HTTP, never live services."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from collector import Archive, DiscordWorker
from resilience_reporting import ResilienceEngine, DEFAULT_CONFIG


class ResilienceCollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'archive.sqlite'
        self.config = copy.deepcopy(DEFAULT_CONFIG)
        self.config['watch_seconds'] = 0
        self.engine = ResilienceEngine(config=self.config)
        self.archive = Archive(self.path, resilience=self.engine)

    def event(self, event_id='event1', build='old', event_type='DOMAIN_ISOLATED'):
        return dict(eventId=event_id, incidentId='incident1', eventType=event_type,
                    originEventType='LOAD_FAILED', code='INVALID', ruleId='PERSIST.MAIL.SHAPE',
                    ruleRevision=1, domain='GeneralMail', itemPath='mails[*]',
                    valueShape=dict(valueType='object', violation='TYPE'),
                    ruleLocation='Mail/State/PlayerGeneralMailComponent.mlua:31',
                    patchHintId='PRESERVE_AND_ISOLATE', build=build, env='PUBLISHED',
                    profileCode='synthetic', occurredAtUtcMs=1000000,
                    preFailure=dict(LoadComplete=True, RequestReady=True, phase='PLAYING'),
                    postTransition=dict(LoadComplete=False, RequestReady=False))

    def doc(self, sample='sample1', events=None, window=None, build='old', env='PUBLISHED'):
        result = dict(kind='DE_LIVEOPS_HEALTH', schemaVersion=1, sampleId=sample,
                      worldId='world', environment=env, buildId=build, observedAtUtcMs=1000000,
                      coverage='RESILIENCE_V1', resilienceVersion=1,
                      resilienceEvents=events or [], groups=[], activeProfiles={})
        if window is not None:
            result['resilienceWindow'] = window
        return result

    def window(self, seq=1, at=1000000, counters=None, active=1):
        return dict(producerId='producer1', generation=1, sequence=seq,
                    windowStartedAtUtcMs=at-60000, windowEndedAtUtcMs=at,
                    counters=counters or [], activeSessions=active, droppedEvents=0,
                    droppedWindows=0, droppedCounters=0, reportingEnabled=True,
                    countersEnabled=True)

    def counter(self, metric, value, operation='ALL'):
        return dict(metric=metric, operation=operation, value=value)

    def rows(self, table):
        with self.archive.connect() as db:
            return db.execute('SELECT * FROM ' + table).fetchall()

    def test_event_identity_dedup_and_build_independent_root(self):
        event = self.event()
        self.archive.ingest(self.doc(events=[event]))
        self.archive.ingest(self.doc('second', events=[event]))
        other = self.event('event2', 'new')
        self.archive.ingest(self.doc('newdoc', events=[other], build='new'))
        with self.archive.connect() as db:
            rows = db.execute('SELECT root_fingerprint,fingerprint FROM resilience_events').fetchall()
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0][0], rows[1][0])
            self.assertNotEqual(rows[0][1], rows[1][1])

    def test_conflicting_event_id_rolls_back_whole_document(self):
        self.archive.ingest(self.doc(events=[self.event()]))
        changed = self.event()
        changed['code'] = 'DIFFERENT'
        with self.assertRaisesRegex(ValueError, 'RESILIENCE_EVENT_CONFLICT'):
            self.archive.ingest(self.doc('conflict', events=[self.event('fresh'), changed]))
        self.assertEqual(len(self.rows('resilience_events')), 1)
        self.assertEqual(len(self.rows('documents')), 1)

    def test_privacy_allowlist_rejects_payload_before_persistence(self):
        cases = [dict(payload={'gold': 'SENTINEL_SECRET'}),
                 dict(valueShape={'raw': 'SENTINEL_SECRET'}),
                 dict(itemPath='characters[SENTINEL_SECRET]'),
                 dict(preFailure={'PayloadJson': 'SENTINEL_SECRET'})]
        for index, values in enumerate(cases):
            with self.subTest(index=index):
                event = dict(self.event('privacy'+str(index)), **values)
                with self.assertRaises(ValueError):
                    self.archive.ingest(self.doc('private'+str(index), events=[event]))
        self.assertEqual(len(self.rows('documents')), 0)
        self.assertNotIn('SENTINEL_SECRET', self.path.read_bytes().decode(errors='ignore'))

    def test_item_isolation_counts_accept_only_bounded_integers(self):
        event = dict(self.event(), evaluatedCount=1000000, isolatedCount=2)
        self.archive.ingest(self.doc(events=[event]))
        with self.archive.connect() as db:
            stored = json.loads(db.execute('SELECT body FROM resilience_events').fetchone()[0])
        self.assertEqual(stored['evaluatedCount'], 1000000)
        self.assertEqual(stored['isolatedCount'], 2)
        for index, value in enumerate((-1, 1000001, 1.5, '23', True)):
            with self.assertRaises(ValueError):
                self.archive.ingest(self.doc('bad-count'+str(index), events=[dict(self.event('bad'+str(index)), isolatedCount=value)]))
        self.assertEqual(len(self.rows('resilience_events')), 1)

    def test_pre_failure_is_preserved_and_distinct_from_transition(self):
        self.archive.ingest(self.doc(events=[self.event()]))
        with self.archive.connect() as db:
            raw = json.loads(db.execute('SELECT body FROM resilience_events').fetchone()[0])
        self.assertTrue(raw['preFailure']['RequestReady'])
        self.assertFalse(raw['postTransition']['RequestReady'])

    def test_minimum_sample_and_one_percent_boundary(self):
        for seq, completed, failed in ((1, 99, 2), (2, 100, 1), (3, 100, 2)):
            at = 1000000 + seq * 1000000
            counters = [self.counter('request_completed', completed, 'PickLeagueRewardChest'),
                        self.counter('request_failed', failed, 'PickLeagueRewardChest')]
            self.archive.ingest(self.doc('window'+str(seq), window=self.window(seq, at, counters)))
            self.engine.tick(self.archive, now=at/1000)
            with self.archive.connect() as db:
                count = db.execute("SELECT COUNT(*) FROM resilience_notices WHERE kind='RATE:requestErrorRate'").fetchone()[0]
            self.assertEqual(count, 1 if seq == 3 else 0)

    def test_watch_mode_uses_30_and_finishes_after_two_hours(self):
        cfg = copy.deepcopy(DEFAULT_CONFIG)
        engine = ResilienceEngine(config=cfg)
        self.archive.resilience = engine
        counters = [self.counter('request_completed', 30, 'PickLeagueRewardChest'),
                    self.counter('request_slow', 2, 'PickLeagueRewardChest')]
        self.archive.ingest(self.doc(window=self.window(1, 1000000, counters)))
        engine.tick(self.archive, now=1000)
        with self.archive.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM resilience_notices WHERE kind='RATE:slowResponseRate'").fetchone()[0], 1)
        engine.tick(self.archive, now=1000+7201)
        # No traffic is insufficient evidence; it must not become a zero-rate recovery.
        self.assertEqual(self.engine.status(self.archive)['rules'], [])

    def test_duplicate_counter_window_is_not_counted_twice(self):
        window = self.window(counters=[self.counter('commit_exhausted', 1, 'WRITE')])
        self.archive.ingest(self.doc(window=window))
        self.archive.ingest(self.doc('duplicate-window', window=window))
        self.assertEqual(len(self.rows('resilience_windows')), 1)
        self.engine.tick(self.archive, now=1000)
        with self.archive.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM resilience_notices WHERE kind='CREDIT_EXHAUSTED'").fetchone()[0], 1)

    def test_terminal_is_immediate_without_samples(self):
        event = self.event(event_type='TERMINAL')
        event['terminalTransitionLocation'] = 'Shared/Persistence/PlayerDBManagerComponent.mlua:851'
        self.archive.ingest(self.doc(events=[event]))
        with self.archive.connect() as db:
            body = json.loads(db.execute('SELECT body FROM alerts').fetchone()[0])
        self.assertIn('SEV1', body['content'])
        self.assertIn('PB2', body['content'])
        self.assertEqual(body['allowed_mentions'], {'parse': []})

    def test_catalog_invalid_is_immediate_sev2_feature_block_and_economic_override_is_sev1(self):
        event = dict(self.event(event_type='CATALOG_INVALID'), ruleId='CATALOG.FEATURE_AVAILABILITY',
                     domain='feature', code='REQUIRED_ROW_MISSING', action='FEATURE_BLOCKED')
        self.archive.ingest(self.doc(events=[event]))
        with self.archive.connect() as db:
            content = json.loads(db.execute('SELECT body FROM alerts').fetchone()[0])['content']
        self.assertIn('SEV2 PB5 카탈로그 기능 차단 CATALOG_INVALID', content)
        self.assertNotIn('fallback', content)
        economic = dict(event, eventId='economic-event', code='ECONOMIC_OWNERSHIP_INVALID', severity='SEV1')
        self.archive.ingest(self.doc('economic', events=[economic]))
        with self.archive.connect() as db:
            contents = [json.loads(row[0])['content'] for row in db.execute('SELECT body FROM alerts')]
        self.assertTrue(any('SEV1 PB5 카탈로그 기능 차단 CATALOG_INVALID' in value for value in contents))

    def test_legacy_catalog_fallback_remains_ingestible_and_labeled_as_old_producer(self):
        self.archive.ingest(self.doc(events=[self.event(event_type='CATALOG_FALLBACK')]))
        with self.archive.connect() as db:
            content = json.loads(db.execute('SELECT body FROM alerts').fetchone()[0])['content']
        self.assertIn('PB5 구버전 카탈로그 fallback CATALOG_FALLBACK', content)

    def test_confirmed_login_budget_event_is_not_platform_credit_exhaustion(self):
        event=dict(self.event(event_type='WRITE_BUDGET_EXCEEDED'),ruleId='PERSIST.LOGIN.WRITE_BUDGET',
                   code='LOGIN_WRITE_BUDGET_EXCEEDED',requestKind='LOGIN_BOOTSTRAP')
        self.archive.ingest(self.doc(events=[event]))
        with self.archive.connect() as db:
            content=json.loads(db.execute('SELECT body FROM alerts').fetchone()[0])['content']
        self.assertIn('SEV2 PB4 로그인 쓰기 예산 초과 WRITE_BUDGET_EXCEEDED',content)
        self.assertNotIn('1000005',content)
        self.assertNotIn('크레딧 소진',content)

    def test_shared_mail_read_failure_is_not_titled_as_account_login_failure(self):
        event=dict(self.event(event_type='LOAD_FAILED'),ruleId='MAIL.LOGIN.REGISTRY',domain='GeneralMail',
                   code='STORAGE_READ_FAILED',confirmationReadCode=1000004,requestOperation='GLOBAL_MAIL')
        self.archive.ingest(self.doc(events=[event]))
        recovered=dict(event,eventId='recovered',eventType='ISOLATION_RELEASED',
                       code='MAIL_REGISTRY_RECONCILED',confirmationReadCode=0)
        self.archive.ingest(self.doc('recovered-doc',events=[recovered]))
        quota=dict(event,eventId='quota',confirmationReadCode=1000005)
        self.archive.ingest(self.doc('quota-doc',events=[quota]))
        with self.archive.connect() as db:
            contents=[json.loads(row[0])['content'] for row in db.execute('SELECT body FROM alerts')]
            stored=[json.loads(row[0]) for row in db.execute('SELECT body FROM resilience_events')]
        self.assertTrue(any('SEV2 PB6 경제 데이터 격리 공유우편 확인 실패' in value for value in contents))
        self.assertTrue(any('PB6 경제 데이터 격리 공유우편 확인 복구' in value for value in contents))
        self.assertTrue(any('SEV1 PB4 크레딧 소진 공유우편 확인 실패' in value for value in contents))
        self.assertTrue(all('PB1' not in value for value in contents))
        self.assertEqual([value['eventType'] for value in stored].count('LOAD_FAILED'),2)

    def test_deferred_login_settlement_titles_do_not_manufacture_login_failure_counters(self):
        event=dict(self.event(event_type='LOAD_FAILED'),ruleId='PERSIST.LOGIN.SETTLEMENT',domain='ActiveRun',
                   code='SETTLEMENT_DRAFT_INVALID',confirmationReadCode=1000004,requestOperation='EPHEMERAL_EXPLORATION')
        window=self.window(counters=[self.counter('login_attempted',1),self.counter('login_succeeded',1)])
        self.archive.ingest(self.doc(events=[event],window=window))
        self.archive.ingest(self.doc('quota',events=[dict(event,eventId='quota',confirmationReadCode=1000005)]))
        self.archive.ingest(self.doc('recovered',events=[dict(event,eventId='recovered',eventType='ISOLATION_RELEASED',
            confirmationReadCode=0,code='LOGIN_SETTLEMENT_RECONCILED')]))
        self.archive.ingest(self.doc('uncertain',events=[dict(event,eventId='write',eventType='WRITE_UNCERTAIN',
            confirmationReadCode=0,nativeWriteCode=1000001,code='SAVE_FAILED')]))
        with self.archive.connect() as db:
            contents=[json.loads(row[0])['content'] for row in db.execute('SELECT body FROM alerts')]
            windows=[json.loads(row[0]) for row in db.execute('SELECT body FROM resilience_windows')]
        self.assertTrue(any('SEV2 PB6 경제 데이터 격리 로그인 정산 확인 지연' in value for value in contents))
        self.assertTrue(any('SEV1 PB4 크레딧 소진 로그인 정산 확인 지연' in value for value in contents))
        self.assertTrue(any('로그인 정산 확인 복구' in value for value in contents))
        self.assertTrue(any('PB1 로그인 정산 저장 결과 불명' in value for value in contents))
        self.assertTrue(all('LOAD_FAILED rule=' not in value for value in contents))
        self.assertEqual(sum(counter['value'] for item in windows for counter in item['counters']
                             if counter['metric']=='login_failed'),0)

    def test_patch_without_traffic_cannot_verify_and_recurrence_regresses(self):
        self.archive.ingest(self.doc(events=[self.event()]))
        root = self.engine.status(self.archive)['rules'][0]['rootFingerprint']
        self.engine.mark_patched(self.archive, root, 'fixed', 'local-operator', now=1001)
        verdict = self.engine.verify(self.archive, root, now=1001+4*86400)
        self.assertFalse(verdict['verified'])
        self.assertEqual(verdict['reason'], 'INSUFFICIENT_COVERAGE')
        old = self.event('late-old')
        self.archive.ingest(self.doc('late-old-doc', events=[old]))
        self.assertEqual(self.engine.status(self.archive)['rules'][0]['state'], 'PATCHED')
        recurrence = self.event('fixed-event', 'fixed')
        recurrence['occurredAtUtcMs'] = 1002000
        self.archive.ingest(self.doc('fixed-doc', events=[recurrence], build='fixed'))
        self.assertEqual(self.engine.status(self.archive)['rules'][0]['state'], 'REGRESSED')

    def test_client_recovery_count_and_regression_never_claim_economic_failure(self):
        event = dict(self.event(event_type='REQUEST_EXCEPTION'), ruleId='UI.18.DELIVERY',
                     domain='UI', requestKind='CLIENT_REPORTED', requestPhase='CLIENT_PRESENTATION',
                     code='CLIENT_UI_EXCEPTION', action='ORIGINAL_INTENT_RETAINED',
                     occurrenceCount=3, severity='SEV1')
        for key in ('profileCode', 'preFailure', 'postTransition', 'itemPath', 'valueShape'):
            event.pop(key, None)
        window = self.window(counters=[self.counter('client_recovery_occurrences', 3, 'UI.18.DELIVERY')])
        self.archive.ingest(self.doc(events=[event], window=window))
        root = self.engine.status(self.archive)['rules'][0]['rootFingerprint']
        self.engine.mark_patched(self.archive, root, 'fixed', 'local-operator', now=1001)
        recurrence = dict(event, eventId='recurrence', build='fixed', occurredAtUtcMs=1002000)
        self.archive.ingest(self.doc('fixed', events=[recurrence], build='fixed'))
        self.assertEqual(self.engine.status(self.archive)['rules'][0]['state'], 'REGRESSED')
        with self.archive.connect() as db:
            contents = [json.loads(row[0])['content'] for row in db.execute('SELECT body FROM alerts')]
            windows = [json.loads(row[0]) for row in db.execute('SELECT body FROM resilience_windows')]
            events = [json.loads(row[0]) for row in db.execute('SELECT body FROM resilience_events')]
        self.assertEqual(len(contents), 2)
        self.assertTrue(all('SEV2 PB3 클라이언트 화면 관측' in body for body in contents))
        self.assertTrue(all('observations=3 source=CLIENT_REPORTED' in body for body in contents))
        self.assertFalse(any('SEV1' in body for body in contents))
        self.assertEqual([e['occurrenceCount'] for e in events], [3, 3])
        metrics = {counter['metric'] for window in windows for counter in window['counters']}
        self.assertEqual(metrics, {'client_recovery_occurrences'})

    def test_client_recovery_occurrence_count_is_bounded_integer(self):
        for count in (0, -1, 10001, 1.5, True, 'PRIVATE'):
            with self.subTest(count=count):
                event = dict(self.event(event_type='REQUEST_EXCEPTION'), occurrenceCount=count)
                with self.assertRaises(ValueError):
                    self.archive.ingest(self.doc(events=[event]))
        self.assertEqual(len(self.rows('documents')), 0)

    def test_heartbeat_gap_is_observation_loss_not_server_death(self):
        self.archive.ingest(self.doc(window=self.window()))
        self.engine.tick(self.archive, now=1299)
        self.assertEqual(len(self.rows('resilience_notices')), 0)
        self.engine.tick(self.archive, now=1300)
        with self.archive.connect() as db:
            row = db.execute('SELECT body FROM alerts').fetchone()
        self.assertIn('OBSERVATION_GAP', row[0])
        self.assertNotIn('SERVER_DEAD', row[0])

    def test_maker_filter_keeps_archive_without_sending_or_deleting(self):
        doc = self.doc(events=[dict(self.event(), env='MAKER')], env='MAKER')
        self.archive.ingest(doc)
        worker = DiscordWorker(self.archive, 'https://discord.com/api/webhooks/123/test',
                               lambda _: self.fail('Maker was sent to published channel'),
                               environments={'PUBLISHED'})
        with self.archive.connect() as db:
            db.execute('UPDATE alerts SET due=0')
        self.assertEqual(worker.tick(0), 'FILTERED_ENV')
        self.assertEqual(len(self.rows('resilience_events')), 1)
        self.assertEqual(len(self.rows('alerts')), 1)

    def test_invalid_config_reload_preserves_last_good(self):
        path = Path(self.temp.name) / 'rules.json'
        path.write_text(json.dumps(DEFAULT_CONFIG), encoding='utf-8')
        engine = ResilienceEngine(config_path=path)
        old = copy.deepcopy(engine.config)
        path.write_text('{"minimum_samples":0}', encoding='utf-8')
        self.assertFalse(engine.reload_configuration())
        self.assertEqual(engine.config, old)

    def market(self, serial, code, producer='instance1', at=None, build='old'):
        event = self.event('market-'+str(serial), build)
        event.update(ruleId='MARKET.PERIODIC_SETTLEMENT', domain='Market', code=code,
                     producerId=producer, detailCode='SYNTHETIC_'+code,
                     occurredAtUtcMs=(1000+serial*90)*1000 if at is None else at*1000)
        self.archive.ingest(self.doc('marketdoc-'+str(serial), events=[event], build=build))

    def test_market_three_transients_reset_and_neutral_skips(self):
        self.market(1, '1000001')
        self.market(2, '1000004')
        self.assertFalse(self.rows('alerts'))
        self.market(3, 'NO_CHANGE')
        self.market(4, '1000006')
        self.market(5, '1000001')
        self.assertFalse(self.rows('alerts'))
        self.market(6, '1000004')
        self.assertEqual(len(self.rows('alerts')), 1)
        self.assertEqual(len(self.rows('resilience_market')), 1)
        with self.archive.connect() as db:
            self.assertIn('SEV2 PB7', db.execute('SELECT body FROM alerts').fetchone()[0])

    def test_market_immediate_coalesces_instances_builds_and_edits_one_message(self):
        self.market(1, '1000005', at=1000)
        calls = []
        worker = DiscordWorker(self.archive, 'https://discord.com/api/webhooks/123/test',
                               lambda body: (calls.append(json.loads(body)) or (200, '{"id":"456"}', {})))
        self.assertEqual(worker.tick(1000), 'SENT')
        self.market(2, '1000005', 'instance2', at=1090, build='new')
        self.assertEqual(len(self.rows('alerts')), 1)
        self.assertEqual(worker.tick(1090), 'SENT')
        self.assertEqual(len(calls), 2)
        self.assertIn('servers=2 occurrences=2', calls[-1]['content'])
        self.assertIn('SEV1 PB4', calls[-1]['content'])
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT message_id,revision,delivered_revision FROM alerts').fetchone(), ('456', 2, 2))

    def test_market_repeated_ack_never_advances_streak(self):
        self.market(1, '1000001', at=1000)
        event = self.event('market-1')
        event.update(ruleId='MARKET.PERIODIC_SETTLEMENT', domain='Market', code='1000001',
                     producerId='instance1', detailCode='SYNTHETIC_1000001', occurredAtUtcMs=1000000)
        self.archive.ingest(self.doc('duplicate-market', events=[event]))
        with self.archive.connect() as db:
            self.assertEqual(db.execute('SELECT streak FROM resilience_market_state').fetchone()[0], 1)

    def test_market_late_success_does_not_reset_newer_failure(self):
        self.market(1, '1000001', at=1000)
        self.market(2, '1000004', at=1090)
        self.market(3, 'SUCCESS', at=900)
        self.market(4, '1000006', at=1180)
        self.assertEqual(len(self.rows('alerts')), 1)

    def test_market_coalescing_is_thirty_minutes_from_first_alert(self):
        self.market(1, 'MARKET_CATALOG_INVALID', at=1799)
        self.market(2, 'MARKET_CATALOG_INVALID', 'instance2', at=1801)
        self.assertEqual(len(self.rows('alerts')), 1)
        self.market(3, 'MARKET_CATALOG_INVALID', 'instance3', at=3599)
        self.assertEqual(len(self.rows('alerts')), 2)
        with self.archive.connect() as db:
            self.assertTrue(all('SEV2 PB5' in row[0] for row in db.execute('SELECT body FROM alerts')))


if __name__ == '__main__':
    unittest.main()
