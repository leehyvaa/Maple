"""Execute authored producer and transport methods with memory-only external ports."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/liveops'))
from mlua_test_harness import create_harness
from resilience_reporting import validate_document
from collector import Archive


class ResilienceProducerTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.report = self.h.load_class('ResilienceReportLogic')
        self.h.load_class('ResilienceSourceLocationLogic')
        self.budget = self.h.load_class('LiveOpsHttpBudgetLogic')
        self.transport = self.h.load_class('LiveOpsTransportStorageLogic', {'SendCachedRaw'})
        self.lua.execute('''
          log=function() end; log_warning=function() end
          isvalid=function(value) return value ~= nil end
          now=1000000; clock=0; guid=0; sent={}; acknowledgements=true; flags=true
          _UtilLogic={ElapsedSeconds=0,NewGuid=function() guid=guid+1 return 'synthetic-'..guid end}
          _UtcSchedulePolicyLogic={NowUtcMs=function() return now end}
          _SupportInquiryPolicyLogic={BuildId='synthetic-build'}
          Environment={WorldId='synthetic-world',IsPublishedPlay=function() return true end,IsMakerPlay=function() return false end}
          _ResiliencePolicyLogic={IsEnabled=function() return flags end}
          _UserService={UserEntities={Values={}}}
          _TimerService={SetTimerOnce=function(_,fn,delay) scheduled=fn return 1 end,ClearTimer=function() end}
          native_storage_accesses=0
          poison=setmetatable({}, {__index=function() native_storage_accesses=native_storage_accesses+1;error('UNEXPECTED_DB') end})
          _DataStorageService=poison; _SharedStorageLogic=poison
          HttpContentType={ApplicationJson=1}
          _HttpService.PostAndWait=function(_,url,raw)
            table.insert(sent,raw)
            local doc=_HttpService:JSONDecode(raw)
            return _HttpService:JSONEncode({ok=acknowledgements,ackId=doc.sampleId})
          end
        ''')
        self.report.InitializeMemory(self.report)

    def tearDown(self):
        # A reporting pcall must not hide attempted fallback IO from the host verdict.
        self.assertEqual(self.lua.globals().native_storage_accesses, 0)

    def event(self):
        return self.lua.table_from(dict(eventType='DOMAIN_ISOLATED', ruleId='PERSIST.MAIL.SHAPE',
            code='INVALID', domain='GeneralMail', itemPath='mails[*]',
            ruleLocation='Mail/State/PlayerGeneralMailComponent.mlua:31',
            preFailure=dict(LoadComplete=True, RequestReady=True),
            postTransition=dict(LoadComplete=False, RequestReady=False)), recursive=True)

    def warm(self):
        self.lua.execute('''_LiveOpsTransportStorageLogic._T.configStatus='VALID'
          _LiveOpsTransportStorageLogic._T.nextConfig=10000
          _LiveOpsTransportStorageLogic._T.config={enabled=true,worldId=Environment.WorldId,url='https://synthetic.invalid',token='synthetic-token-not-a-secret-0123456789'}''')

    def test_record_is_nonblocking_and_strips_raw_payload(self):
        event = self.event()
        event.payload = 'SENTINEL_SECRET'
        event.valueShape = self.lua.table_from({'raw': 'SENTINEL_SECRET', 'valueType': 'object'})
        self.report.Record(self.report, None, event)
        event.preFailure.LoadComplete = False
        self.assertEqual(len(self.lua.globals().sent), 0)
        self.warm()
        self.report.Flush(self.report)
        doc = json.loads(self.lua.globals().sent[1])
        validate_document(doc)
        self.assertNotIn('SENTINEL_SECRET', self.lua.globals().sent[1])
        self.assertTrue(doc['resilienceEvents'][0]['preFailure']['LoadComplete'])

    def test_item_isolation_counts_are_bounded_integers_without_raw_fields(self):
        event = self.event()
        event.eventType, event.evaluatedCount, event.isolatedCount = 'ITEM_ISOLATED', 1000000, 2
        shaped = self.report.EventShape(self.report, None, event)
        self.assertEqual(shaped.evaluatedCount, 1000000)
        self.assertEqual(shaped.isolatedCount, 2)
        for value in (-1, 1000001, 1.5, '23', True):
            event.isolatedCount = value
            self.assertIsNone(self.report.EventShape(self.report, None, event).isolatedCount)

    def test_catalog_invalid_reaches_existing_transport_without_data_or_fallback_claim(self):
        event = self.lua.table_from(dict(eventType='CATALOG_INVALID', ruleId='CATALOG.FEATURE_AVAILABILITY',
            code='REQUIRED_ROW_MISSING', domain='feature', action='FEATURE_BLOCKED', payload='SENTINEL_SECRET'))
        self.report.Record(self.report, None, event)
        self.warm()
        self.report.Flush(self.report)
        doc = json.loads(self.lua.globals().sent[1])
        validate_document(doc)
        emitted = doc['resilienceEvents'][0]
        self.assertEqual(emitted['eventType'], 'CATALOG_INVALID')
        self.assertEqual(emitted['action'], 'FEATURE_BLOCKED')
        self.assertNotIn('SENTINEL_SECRET', self.lua.globals().sent[1])
        event.eventType = 'CATALOG_FALLBACK'
        self.assertEqual(self.report.EventShape(self.report, None, event).eventType, 'CATALOG_FALLBACK')

    def test_confirmed_login_budget_event_reaches_transport_as_budget_not_credit_error(self):
        event=self.lua.table_from(dict(eventType='WRITE_BUDGET_EXCEEDED',ruleId='PERSIST.LOGIN.WRITE_BUDGET',
            code='LOGIN_WRITE_BUDGET_EXCEEDED',requestKind='LOGIN_BOOTSTRAP',payload='SENTINEL_SECRET'))
        self.report.Record(self.report,None,event)
        self.warm();self.report.Flush(self.report)
        raw=self.lua.globals().sent[1]
        doc=json.loads(raw);validate_document(doc)
        emitted=doc['resilienceEvents'][0]
        self.assertEqual(emitted['eventType'],'WRITE_BUDGET_EXCEEDED')
        self.assertEqual(emitted['requestKind'],'LOGIN_BOOTSTRAP')
        self.assertNotIn('1000005',raw)
        self.assertNotIn('SENTINEL_SECRET',raw)

    def test_heartbeat_counts_native_dictionary_values_without_iterating_opaque_dictionary(self):
        self.lua.execute('''
          _UserService.UserEntities=setmetatable({Values={{alive=true},{alive=false},{alive=true}}},
            {__pairs=function()error('NATIVE_DICTIONARY_IS_NOT_A_LUA_TABLE')end})
          isvalid=function(value)return type(value)=='table' and value.alive==true end
          now=1060000
          _ResilienceReportLogic:CaptureWindow()
        ''')
        window = json.loads(self.report._T.windows[1].raw)['resilienceWindow']
        self.assertEqual(window['activeSessions'], 2)

    def test_cold_config_and_queue_overflow_never_read_or_write_db(self):
        for _ in range(400):
            self.report.Record(self.report, None, self.event())
        self.assertLessEqual(len(self.report._T.events), 256)
        self.assertLessEqual(self.report._T.eventBytes, 131072)
        self.assertGreater(self.report._T.droppedEvents, 0)
        self.report.Flush(self.report)
        self.assertEqual(len(self.lua.globals().sent), 0)
        self.assertEqual(self.report._T.pending.attempts, 0)

    def test_terminal_preserves_pre_reset_state_and_resolves_build_source_lines(self):
        self.lua.execute('''
            state={persistenceFailureSnapshot={originEventType='WRITE_UNCERTAIN',
                preFailure={LoadComplete=true,LoadSucceeded=true,RequestReady=true},
                requestKind='USER_MUTATION',requestOperation='RequestPickLeagueRewardChest',
                ruleLocation='Shared/Persistence/PlayerDBManagerComponent.mlua:BlockUnsafeSaves',
                terminalTransitionLocation='Shared/Persistence/PlayerDBManagerComponent.mlua:HandleTerminalLoadFailure'}}
            terminal_owner={PlayerComponent={ProfileCode='synthetic-profile'},GetComponent=function()
                return {_T=state,LoadComplete=false,LoadSucceeded=false,RequestReady=false}end}
            _ResilienceReportLogic:Record(terminal_owner,{eventType='TERMINAL',code='ATOMIC_COMMIT_UNCERTAIN',
                ruleId='PERSIST.INCIDENT.TERMINAL'})
        ''')
        event = json.loads(self.report._T.events[1])
        self.assertTrue(event['preFailure']['RequestReady'])
        self.assertEqual(event['requestKind'], 'USER_MUTATION')
        self.assertEqual(event['requestOperation'], 'RequestPickLeagueRewardChest')
        for key in ('ruleLocation', 'terminalTransitionLocation'):
            name, line = event[key].rsplit(':', 1)
            self.assertTrue(line.isdecimal())
            source = (ROOT/'RootDesk/MyDesk'/name).read_text(encoding='utf-8-sig').splitlines()
            self.assertIn('method ', source[int(line)-1])

    def test_rule_source_map_and_request_kind_are_present_without_account_or_storage(self):
        self.report.ObserveMarketSettlement(self.report, 'TRANSIENT_FAILURE', '1000001', '')
        event = json.loads(self.report._T.events[1])
        self.assertRegex(event['ruleLocation'], r'\.mlua:\d+$')
        self.assertEqual(event['requestOperation'], 'MARKET_PERIODIC_SETTLEMENT')
        self.assertEqual(event['requestKind'], 'SYSTEM_PERIODIC')

    def source_location(self, relative, method):
        lines = (ROOT / 'RootDesk/MyDesk' / relative).read_text(encoding='utf-8-sig').splitlines()
        matches = [index for index, line in enumerate(lines, 1) if 'method ' in line and (' ' + method + '(') in line]
        self.assertEqual(len(matches), 1)
        return relative + ':' + str(matches[0])

    def test_distinct_actual_postcommit_emitters_keep_their_own_rule_locations(self):
        self.h.load_class('DiamondLeagueRegistrationLogic', {'AttemptFinalize', 'ReportFinalizerFailure', 'QueueRegistration'})
        self.h.load_class('ChampionsCommandRecoveryLogic', {'FlushAcknowledgedRequest'})
        self.lua.execute('''
            queueCount=0;save={_T={},Closing=false,QueueBusinessContinuation=function()queueCount=queueCount+1 end}
            owner={PlayerComponent={ProfileCode='synthetic-owner'},GetComponent=function(_,kind)
                if kind=='script.PlayerSaveCoordinatorComponent'then return save end end}
            _DiamondLeagueRegistrationLogic.Finalize=function()error('PRIVATE_FINALIZER_CANARY')end
            local result=_DiamondLeagueRegistrationLogic:AttemptFinalize(owner,{requestOperation='RequestStartLeagueMatch',requestId='diamond-original'})
            assert(result.code=='DIAMOND_FINALIZE_EXCEPTION' and queueCount==1)
            save._T.championsAcknowledgedRequest={owner=owner,operation='JoinChampionsQueue',requestId='champions-original',
                requestOperation='RequestJoinChampionsQueue',code='CHAMPIONS_SHARED_CONFIRMED'}
            _PersistenceResiliencePortLogic.PublishConfirmedRequest=function()error('PRIVATE_PROJECTION_CANARY')end
            assert(not _ChampionsCommandRecoveryLogic:FlushAcknowledgedRequest(owner,'JoinChampionsQueue','champions-original'))
            assert(save._T.championsAcknowledgedRequest~=nil)
        ''')
        self.assertEqual(len(self.report._T.events), 2)
        expected = {
            'DIAMOND_FINALIZE_EXCEPTION': self.source_location('League/Application/DiamondLeagueRegistrationLogic.mlua', 'AttemptFinalize'),
            'CHAMPIONS_PROOF_PENDING': self.source_location('Champions/Application/ChampionsCommandRecoveryLogic.mlua', 'FlushAcknowledgedRequest')}
        for raw in self.report._T.events.values():
            event = json.loads(raw)
            with self.subTest(code=event['code']):
                self.assertEqual(event['ruleId'], 'PERSIST.REQUEST.EXCEPTION')
                self.assertEqual(event['ruleLocation'], expected[event['code']])
                self.assertEqual(event['failureLocation'], expected[event['code']])
                self.assertNotIn('PRIVATE_', raw)

    def test_explicit_rule_failure_snapshot_and_common_fallback_location_precedence(self):
        explicit = 'Shared/Persistence/PlayerDBManagerComponent.mlua:FailLoad'
        failure = 'League/Application/DiamondLeagueRegistrationLogic.mlua:AttemptFinalize'
        snapshot = 'Shared/Persistence/PlayerDBManagerComponent.mlua:BlockUnsafeSaves'
        self.lua.globals().location_snapshot = self.lua.table_from({'ruleLocation': snapshot})
        self.lua.execute('''
            location_owner={PlayerComponent={ProfileCode='synthetic-owner'}}
            _ResilienceReportLogic:RegisterDiagnosticStatePort({read=function()return {snapshot=location_snapshot}end})
        ''')
        source_map = self.lua.globals()._ResilienceSourceLocationLogic
        rule_id = 'PERSIST.REQUEST.EXCEPTION'
        cases = [({'ruleLocation': explicit, 'failureLocation': failure}, explicit),
                 ({'ruleLocation': '', 'failureLocation': failure}, failure),
                 ({'failureLocation': failure}, failure), ({}, snapshot)]
        for fields, expected in cases:
            event = self.lua.table_from(dict(eventType='REQUEST_EXCEPTION', ruleId=rule_id, code='SYNTHETIC', **fields))
            shaped = self.report.EventShape(self.report, self.lua.globals().location_owner, event)
            self.assertEqual(shaped.ruleLocation, source_map.Resolve(source_map, expected, ''))
        self.lua.execute('location_snapshot={}')
        event = self.lua.table_from(dict(eventType='REQUEST_EXCEPTION', ruleId=rule_id, code='SYNTHETIC'))
        shaped = self.report.EventShape(self.report, self.lua.globals().location_owner, event)
        self.assertEqual(shaped.ruleLocation, source_map.Resolve(source_map, '', rule_id))

    def test_frozen_retry_is_bounded_and_never_uses_archive_fallback(self):
        self.warm()
        self.lua.execute('acknowledgements=false')
        self.report.Record(self.report, None, self.event())
        for _ in range(3):
            self.report.Flush(self.report)
            self.lua.execute('_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+30')
        values = [self.lua.globals().sent[i] for i in range(1, 4)]
        self.assertEqual(len(set(values)), 1)
        self.assertIsNone(self.report._T.pending)
        self.assertEqual(self.report._T.droppedEvents, 1)

    def test_windows_are_delta_and_duplicates_keep_identity(self):
        self.warm()
        self.report.ObserveResponse(self.report, 'PickLeagueRewardChest', 2100, True)
        self.lua.execute('now=1060000')
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        first = json.loads(self.lua.globals().sent[1])
        validate_document(first)
        counts = {x['metric']: x['value'] for x in first['resilienceWindow']['counters']}
        self.assertEqual(counts['request_completed'], 1)
        self.assertEqual(counts['request_failed'], 1)
        self.assertEqual(counts['request_slow'], 1)
        self.lua.execute('now=1120000')
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        second = json.loads(self.lua.globals().sent[2])
        self.assertFalse(second['resilienceWindow']['counters'])
        self.assertEqual(second['resilienceWindow']['sequence'], 2)

    def test_kill_switch_drops_unsent_event_without_db_access(self):
        self.report.Record(self.report, None, self.event())
        self.lua.execute('flags=false')
        self.warm()
        self.report.Flush(self.report)
        self.assertEqual(len(self.lua.globals().sent), 0)
        self.assertEqual(len(self.report._T.events), 0)

    def test_shared_http_budget_and_lane_reservation(self):
        for _ in range(30):
            self.assertTrue(self.budget.TryAcquire(self.budget, 'REPORTER'))
        self.assertFalse(self.budget.TryAcquire(self.budget, 'REPORTER'))
        for _ in range(60):
            self.assertTrue(self.budget.TryAcquire(self.budget, 'EXISTING'))
        self.assertFalse(self.budget.TryAcquire(self.budget, 'EXISTING'))
        self.lua.execute('_UtilLogic.ElapsedSeconds=60')
        self.assertTrue(self.budget.TryAcquire(self.budget, 'REPORTER'))

    def test_on_end_invalidates_pending_callback(self):
        self.report.OnUpdate(self.report, 5)
        self.report.OnEndPlay(self.report)
        self.lua.execute('scheduled()')
        self.assertIsNone(self.report._T.events)
        self.assertEqual(len(self.lua.globals().sent), 0)

    def test_timer_cancel_exception_cannot_keep_a_departed_report_generation_alive(self):
        self.warm()
        self.report.Record(self.report, None, self.event())
        self.report.OnUpdate(self.report, 5)
        before = self.report._T.generation
        self.lua.execute("_TimerService.ClearTimer=function()error('synthetic cancel failure')end")
        self.report.OnEndPlay(self.report)
        self.assertEqual(self.report._T.generation, before + 1)
        self.lua.execute('scheduled()')
        self.assertIsNone(self.report._T.events)
        self.assertIsNone(self.report._T.pending)
        self.assertFalse(self.report._T.busy)
        self.assertEqual(self.report._T.timer, 0)
        self.assertEqual(len(self.lua.globals().sent), 0)

    def test_timer_reservation_failure_preserves_queue_until_the_next_five_second_tick(self):
        for failure in ('THROW', 'ZERO'):
            with self.subTest(failure=failure):
                self.setUp()
                self.warm()
                self.report.Record(self.report, None, self.event())
                self.lua.globals().timer_failure = failure
                self.lua.execute('''
                    reserve_calls=0
                    _TimerService.SetTimerOnce=function(_,fn,delay)
                        reserve_calls=reserve_calls+1
                        if reserve_calls==1 then
                            if timer_failure=='THROW'then error('synthetic reserve failure')end
                            return 0
                        end
                        scheduled=fn;return 2
                    end
                ''')
                self.report.OnUpdate(self.report, 5)
                self.assertEqual(self.report._T.timer, 0)
                self.assertEqual(len(self.report._T.events), 1)
                self.report.OnUpdate(self.report, 4.9)
                self.assertEqual(self.lua.globals().reserve_calls, 1)
                self.report.OnUpdate(self.report, 0.1)
                self.assertEqual(self.report._T.timer, 2)
                self.assertEqual(len(self.lua.globals().sent), 0, 'OnUpdate must never perform HTTP')
                self.lua.execute('scheduled()')
                self.assertEqual(len(self.lua.globals().sent), 1)
                self.assertEqual(len(self.report._T.events), 0)
                self.assertEqual(self.lua.globals().native_storage_accesses, 0)

    def test_timer_callback_exception_releases_busy_without_losing_queued_events(self):
        self.warm()
        self.report.Record(self.report, None, self.event())
        self.lua.execute('''
            original_flush=_ResilienceReportLogic.Flush
            _ResilienceReportLogic.Flush=function(self)
                self._T.busy=true;error('synthetic flush callback failure')
            end
        ''')
        self.report.OnUpdate(self.report, 5)
        self.lua.execute('scheduled()')
        self.assertFalse(self.report._T.busy)
        self.assertEqual(self.report._T.timer, 0)
        self.assertEqual(len(self.report._T.events), 1)
        self.lua.execute('_ResilienceReportLogic.Flush=original_flush')
        self.report.OnUpdate(self.report, 5)
        self.lua.execute('scheduled()')
        self.assertEqual(len(self.lua.globals().sent), 1)
        self.assertEqual(len(self.report._T.events), 0)

    def test_periodic_callback_flags_drop_unsent_then_send_only_the_new_enabled_event(self):
        self.warm()
        self.report.Record(self.report, None, self.event())
        self.lua.execute('flags=false')
        self.report.OnUpdate(self.report, 5)
        self.lua.execute('scheduled()')
        self.assertEqual(len(self.lua.globals().sent), 0)
        self.assertEqual(len(self.report._T.events), 0)
        self.lua.execute('flags=true')
        event = self.event()
        event.code = 'ENABLED_AGAIN'
        self.report.Record(self.report, None, event)
        self.report.OnUpdate(self.report, 5)
        self.assertEqual(len(self.lua.globals().sent), 0)
        self.lua.execute('scheduled()')
        self.assertEqual(len(self.lua.globals().sent), 1)
        document = json.loads(self.lua.globals().sent[1])
        self.assertEqual([row['code'] for row in document['resilienceEvents']], ['ENABLED_AGAIN'])
        self.assertEqual(self.lua.globals().native_storage_accesses, 0)

    def test_actual_market_projection_reaches_collector_without_skip_counts(self):
        self.warm()
        for outcome, code in [('TRANSIENT_FAILURE', '1000001'), ('CONFLICT_SKIPPED', ''),
                              ('TRANSIENT_FAILURE', '1000004'), ('NO_USERS_SKIPPED', ''),
                              ('TRANSIENT_FAILURE', '1000006')]:
            self.report.ObserveMarketSettlement(self.report, outcome, code, 'MARKET_READ_'+code)
            self.lua.execute('now=now+90000')
        self.report.Flush(self.report)
        doc = json.loads(self.lua.globals().sent[1])
        self.assertEqual(len(doc['resilienceEvents']), 3)
        with tempfile.TemporaryDirectory() as temporary:
            archive = Archive(Path(temporary)/'synthetic.sqlite')
            archive.ingest(doc)
            with archive.connect() as db:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM alerts').fetchone()[0], 1)

    def test_storage_snapshot_is_delta_and_flag_evidence_stays_local_fact(self):
        self.warm()
        self.lua.execute('''
          _DiagnosticLogLogic={StorageMetricsSnapshot=function() return {instanceToken='fixture',generation=1,
            buckets={bucket={group='WRITE',exhausted=2}}} end}
          _OperationalFlagLogic={GetApplicationEvidence=function() return {{flagId='RESILIENCE_REPORTING_ENABLED',
            revision=2,effectiveValue=false,snapshotVerified=true,source='COMMITTED_OFF_HINT',atUtcMs=1000000,
            buildId='synthetic-build',worldInstanceId='synthetic-instance'}} end}
          now=1060000
        ''')
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        first = json.loads(self.lua.globals().sent[1])
        validate_document(first)
        self.assertEqual(first['resilienceWindow']['counters'][0]['value'], 2)
        self.assertFalse(first['resilienceWindow']['flagApplications'][0]['effectiveValue'])
        self.lua.execute('now=1120000')
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        self.assertFalse(json.loads(self.lua.globals().sent[2])['resilienceWindow']['counters'])

    def test_inflight_signed_delta_is_a_persistent_current_gauge(self):
        self.warm()
        self.report.RecordCounter(self.report, 'request_inflight', 'TEST', 1)
        self.lua.execute('now=1060000')
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        self.assertEqual(json.loads(self.lua.globals().sent[1])['resilienceWindow']['counters'][0]['value'], 1)
        self.report.RecordCounter(self.report, 'request_inflight', 'TEST', -1)
        self.lua.execute('now=1120000')
        self.report.CaptureWindow(self.report)
        self.report.Flush(self.report)
        self.assertEqual(json.loads(self.lua.globals().sent[2])['resilienceWindow']['counters'][0]['value'], 0)


if __name__ == '__main__':
    unittest.main()
