"""Run production caught-error reporting with isolated transport, clock, and entity ports."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/liveops'))
from mlua_test_harness import create_harness
from collector import Archive


class RuntimeReportingTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ['SupportInquiryPolicyLogic', 'RuntimeErrorPolicyLogic', 'RuntimeErrorReportLogic',
                     'SupportDiagnosticLogic', 'GameRequestBridgeRuntimeDiagnosticLogic']:
            self.h.load_class(name)
        self.h.load_class('GameRequestBridgeSupportLogic', {'AdmitRequest', 'ConsumeRequestToken'})
        self.lua.execute(r'''
            now=100; utc=1800000000000; enabled=true; sequence=0
            sends={};archives={};alerts={};timers={};timerSeq=0;wireCalls=0
            isvalid=function(v)return type(v)=='table' and not v.destroyed end
            _UtilLogic={ElapsedSeconds=now,NewGuid=function()sequence=sequence+1;return 'runtime-test-'..sequence end}
            DateTime={UtcNow={Elapsed=now*1000}}
            _PersistenceRuntimePolicyCatalogLogic={GetRequestRateLimitSpec=function(_,name)
                if name=='RequestRuntimeErrorReport' then return {maxCalls=2,refillPerSecond=.05}end
                return {maxCalls=30,refillPerSecond=10}end,
                GetInteger=function(_,key)return key=='RPC_TOTAL_MAX_CALLS' and 30 or 10 end}
            _UtcSchedulePolicyLogic={NowUtcMs=function()return utc end}
            Environment={WorldId='world-fixture',IsPublishedPlay=function()return true end}
            _OperationalFlagLogic={IsFeatureEnabled=function(_,key)
                assert(key=='RUNTIME_ERROR_REPORTING_ENABLED');return enabled end}
            _TimerService={SetTimerOnce=function(_,fn,delay)
                timerSeq=timerSeq+1;timers[timerSeq]=fn;return timerSeq end,
                ClearTimer=function(_,id)timers[id]=nil end}
            _LiveOpsTransportStorageLogic={Send=function(_,doc)table.insert(sends,_HttpService:JSONEncode(doc));return true end}
            _SharedStorageLogic={WriteLiveOpsRecord=function(_,name,key,tag,raw)
                assert(name=='DE_LIVEOPS_OBSERVATIONS_V1' and tag=='sample' and key:match('^sample:runtime:'))
                table.insert(archives,raw);return 0 end}
            _SupportDiscordStorageLogic={QueueIncident=function(_,record)table.insert(alerts,record)end}
            game={gold=50,paidCrystals=12,receipts={old_payment=true},pending={job='legacy-progress'},dirty=true}
            manager={LoadComplete=true,RequestReady=true,_T={bootstrapMigrationStage='READY'}}
            owner={Id='owner',PlayerComponent={UserId='user',ProfileCode='profile'}}
            bridge={Entity=owner,_T={supportResponses={{operation='PurchaseShop',ok=true,code='OK',
                version=7,requestId='old-request',atUtcMs=utc-1000,build='old-build',secret='NEVER_SEND'}}}}
            owner.GetComponent=function(_,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.GameRequestBridgeComponent' then return bridge end
                if name=='script.PlayerResourceComponent' then error('must not inspect account')end
            end
            _UserService={LocalPlayer=owner}
            _GameRequestBridgeSupportLogic._T={}
            _GameRequestBridgeSupportLogic.IsCallerBridge=function(_,candidate,user)
                return candidate==bridge and user=='user' and not owner.destroyed end
            _GameRequestBridgeSupportLogic.IsRequestEnvelope=function(_,values)
                return type(values[1])=='string' and #values[1]<=32000 end
            senderUserId='user'
            r=_RuntimeErrorReportLogic;r._T={};r.Pending={};r.Seen={};r.TimerId=0;r.Generation=0;r.Flushing=false;r.Suppressed=0
            d=_SupportDiagnosticLogic;d.Entries={};d.RuntimePending={};d.RuntimeNext=0;d.RuntimeDelay=0
            d.Tabs={};_UIScreenStateLogic={CurrentScreen='SHOP',CurrentLayer='MODAL'}
            _SupportInquiryPolicyLogic.GetPolicy=function()return {WINDOW_SECONDS=7200}end
            d.GetPolicy=function()return {WINDOW_SECONDS=7200}end
            function serverFailure(operation)
                r:CaptureServer(owner,'SERVER_REQUEST','string',
                    'GameplayLogic.mlua:42: attempt to index a nil value token=NEVER_SEND',operation or 'RequestEquipItem')
            end
            function clientReport(site)
                return {version=1,site=site or 'UI_ROUTE',operation='OPEN_SHOP',
                    failure={category='NIL_ACCESS',errorType='string',symbol='ShopUILogic',line=12},
                    context={screen='SHOP',build='client-build'},timeline={}}
            end
            function useNativeEmptyTableContract()
                local encode=_HttpService.JSONEncode
                _HttpService.JSONEncode=function(service,value)
                    local function check(row,nested)
                        if type(row)~='table' then return end
                        assert(not nested or next(row)~=nil,'native JSON rejects a nested empty table')
                        for _,child in pairs(row)do check(child,true)end
                    end
                    check(value,false)
                    return encode(service,value)
                end
            end
        ''')

    def tearDown(self):
        self.lua.execute("assert(#archives==0,'runtime diagnostic attempted an MSW database backup')")

    def test_capture_is_memory_only_and_preserves_account_state(self):
        self.lua.execute(r'''
            local before=_HttpService:JSONEncode(game)
            serverFailure()
            assert(#r.Pending==1 and #sends==0 and #archives==0 and #alerts==0)
            assert(r.Pending[1].document.incidents[1].report.failure.symbol=='GameplayLogic')
            assert(r.Pending[1].document.incidents[1].report.failure.line==42)
            local raw=_HttpService:JSONEncode(r.Pending[1].document)
            assert(not raw:find('NEVER_SEND',1,true) and not raw:find('old_payment',1,true))
            r:Flush()
            assert(#sends==1 and #archives==0 and #alerts==1 and #r.Pending==0)
            assert(before==_HttpService:JSONEncode(game) and manager.RequestReady)
        ''')

    def test_client_snapshot_is_frozen_redacted_and_sent_after_recovery(self):
        self.lua.execute(r'''
            for i=1,20 do d.Entries[i]={action='OPEN_SHOP',status='OPEN',at=now-i,firstAt=now-i,count=1,
                detail={requestId='request-'..i,screen='SHOP',payload='NEVER_SEND'}}end
            d:ReportException('UI_ROUTE','string','ShopUILogic.mlua:12: nil value secret=NEVER_SEND','OPEN_SHOP')
            assert(#d.RuntimePending==1 and #r.Pending==0 and #sends==0)
            local raw=d.RuntimePending[1].raw
            assert(not raw:find('NEVER_SEND',1,true))
            d.Entries={};_UIScreenStateLogic.CurrentScreen='HOME'
            d:FlushRuntimeReport(.5);assert(#r.Pending==0)
            d:FlushRuntimeReport(.6);assert(#r.Pending==1 and #sends==0)
            local record=r.Pending[1].document.incidents[1]
            assert(record.source=='CLIENT_REPORTED' and record.profileCode=='profile')
            assert(record.report.context.screen=='SHOP' and #record.report.timeline==12)
        ''')

    def test_server_report_with_no_ui_history_or_responses_encodes_in_native_json(self):
        self.lua.execute(r'''
            useNativeEmptyTableContract()
            bridge._T.supportResponses={}
            manager.LoadComplete=false;manager.RequestReady=false
            serverFailure()
            assert(#r.Pending==1,'empty optional diagnostics discarded the server error')
            local record=r.Pending[1].document.incidents[1]
            assert(record.report.context==nil and record.report.timeline==nil)
            assert(record.serverContext.responses==nil)
            assert(record.serverContext.loadComplete==false and record.serverContext.requestReady==false)
            r:Flush();assert(#sends==1 and #r.Pending==0)
        ''')

    def test_first_client_error_without_history_survives_native_encoding_and_transport_retry(self):
        self.lua.execute(r'''
            useNativeEmptyTableContract()
            bridge._T.supportResponses={}
            d.Entries={}
            d:ReportException('UI_ROUTE','string','ShopUILogic.mlua:12: nil value','OPEN_SHOP')
            assert(#d.RuntimePending==1,'first client error was lost while encoding empty history')
            local captured=_HttpService:JSONDecode(d.RuntimePending[1].raw)
            assert(captured.timeline==nil and captured.context.screen=='SHOP')
            d:FlushRuntimeReport(1.1)
            assert(#r.Pending==1)
            _LiveOpsTransportStorageLogic.Send=function()return false end
            r:Flush()
            assert(#archives==0 and #r.Pending==1)
            _LiveOpsTransportStorageLogic.Send=function(_,doc)
                table.insert(sends,_HttpService:JSONEncode(doc));return true end
            r:Flush()
            assert(#r.Pending==0 and #archives==0 and #alerts==1)
            local stored=_HttpService:JSONDecode(sends[1])
            assert(stored.incidents[1].report.failure.symbol=='ShopUILogic')
        ''')

    def test_rpc_rejects_foreign_oversized_and_forged_server_reports(self):
        self.lua.execute(r'''
            local rpc=_GameRequestBridgeRuntimeDiagnosticLogic
            local raw=_HttpService:JSONEncode(clientReport())
            senderUserId='foreign';rpc:RequestRuntimeErrorReport(bridge,raw);assert(#r.Pending==0)
            senderUserId='user';rpc:RequestRuntimeErrorReport({Entity=owner},raw);assert(#r.Pending==0)
            rpc:RequestRuntimeErrorReport(bridge,string.rep('x',12001));assert(#r.Pending==0)
            rpc:RequestRuntimeErrorReport(bridge,_HttpService:JSONEncode(clientReport('SERVER_REQUEST')));assert(#r.Pending==0)
            local forged=clientReport();forged.profileCode='victim';forged.source='SERVER';forged.account=game
            forged.context.token='NEVER_SEND';forged.failure.message='NEVER_SEND'
            rpc:RequestRuntimeErrorReport(bridge,_HttpService:JSONEncode(forged))
            assert(#r.Pending==1)
            local record=r.Pending[1].document.incidents[1]
            assert(record.profileCode=='profile' and record.source=='CLIENT_REPORTED')
            assert(not _HttpService:JSONEncode(record):find('NEVER_SEND',1,true))
        ''')

    def test_diagnostic_ingress_cannot_spend_the_last_gameplay_request_token(self):
        self.lua.execute(r'''
            local support=_GameRequestBridgeSupportLogic
            for i=1,29 do assert(support:AdmitRequest(owner,'GameplayAction'))end
            r.AcceptClient=function()wireCalls=wireCalls+1 end
            local rpc=_GameRequestBridgeRuntimeDiagnosticLogic
            local raw=_HttpService:JSONEncode(clientReport())
            rpc:RequestRuntimeErrorReport(bridge,raw)
            assert(wireCalls==1)
            assert(support:AdmitRequest(owner,'GameplayAction'),'diagnostic spent the last gameplay token')
            assert(not support:AdmitRequest(owner,'GameplayAction'))
            rpc:RequestRuntimeErrorReport(bridge,raw)
            rpc:RequestRuntimeErrorReport(bridge,raw)
            assert(wireCalls==2,'diagnostic burst limit was not enforced independently')
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+20000
            rpc:RequestRuntimeErrorReport(bridge,raw)
            assert(wireCalls==3)
            assert(support._T.requestRateBuckets[owner.Id].total.tokens==0,'telemetry changed gameplay admission state')
        ''')

    def test_early_client_report_waits_for_owned_bridge_without_losing_snapshot(self):
        self.lua.execute(r'''
            d:ReportException('UI_ROUTE','string','ShopUILogic.mlua:12: nil value','OPEN_SHOP')
            _UserService.LocalPlayer=nil
            d:FlushRuntimeReport(1.1)
            assert(#d.RuntimePending==1 and #r.Pending==0,'early error was discarded before player arrival')
            _UserService.LocalPlayer=owner
            local lookup=owner.GetComponent
            owner.GetComponent=function()return nil end
            d:FlushRuntimeReport(2)
            assert(#d.RuntimePending==1 and #r.Pending==0,'early error was discarded before bridge arrival')
            owner.GetComponent=lookup
            _UIScreenStateLogic.CurrentScreen='HOME'
            d:FlushRuntimeReport(2)
            assert(#d.RuntimePending==0 and #r.Pending==1)
            assert(r.Pending[1].document.incidents[1].report.context.screen=='SHOP')
        ''')

    def test_client_dispatch_failure_retries_but_disconnected_reports_expire(self):
        self.lua.execute(r'''
            local rpc=_GameRequestBridgeRuntimeDiagnosticLogic.RequestRuntimeErrorReport
            _GameRequestBridgeRuntimeDiagnosticLogic.RequestRuntimeErrorReport=function()error('bridge unavailable')end
            d:ReportException('UI_ROUTE','string','nil value','OPEN_SHOP')
            d:FlushRuntimeReport(1.1)
            assert(#d.RuntimePending==1,'dispatch exception discarded the only copy')
            _GameRequestBridgeRuntimeDiagnosticLogic.RequestRuntimeErrorReport=rpc
            d:FlushRuntimeReport(2)
            assert(#d.RuntimePending==0 and #r.Pending==1)
            _UtilLogic.ElapsedSeconds=131
            d:ReportException('UI_ROUTE','string','nil value','OPEN_SETTINGS')
            _UserService.LocalPlayer=nil
            for i=1,16 do d:FlushRuntimeReport(2)end
            assert(#d.RuntimePending==0 and #r.Pending==1,'disconnected telemetry did not expire')
        ''')

    def test_reporting_disabled_missing_flag_or_broken_observer_never_poison_game(self):
        self.lua.execute(r'''
            enabled=false;serverFailure();assert(#r.Pending==0)
            enabled=true;_OperationalFlagLogic.IsFeatureEnabled=function()error('missing flags')end
            serverFailure();assert(#r.Pending==0 and manager.RequestReady and game.dirty)
            d.Context=function()error('broken context')end
            d:ReportException('UI_ROUTE','string','failure','OPEN_SHOP')
            assert(#d.RuntimePending==0)
        ''')

    def test_dedup_and_flood_limits_are_bounded(self):
        self.lua.execute(r'''
            for i=1,100 do serverFailure()end
            assert(#r.Pending==1 and #r.Seen==1 and r.Suppressed==99)
            serverFailure('SecondOperation');serverFailure('ThirdOperation');assert(#r.Pending==2)
            for i=1,20 do owner.PlayerComponent.ProfileCode='profile-'..i;serverFailure()end
            assert(#r.Pending==6 and #r.Seen==6)
            _UtilLogic.ElapsedSeconds=161
            serverFailure('NextMinute');assert(#r.Pending==7 and #r.Seen==1)
            serverFailure('NextAgain');assert(#r.Pending==8)
            owner.PlayerComponent.ProfileCode='other';serverFailure();assert(#r.Pending==8)
        ''')

    def test_collector_exception_never_writes_diagnostics_or_account_storage(self):
        self.lua.execute(r'''
            _LiveOpsTransportStorageLogic.Send=function()error('network failure')end
            local before=_HttpService:JSONEncode(game)
            serverFailure();r:Flush()
            assert(#archives==0 and #r.Pending==1 and #alerts==1)
            assert(before==_HttpService:JSONEncode(game))
            local doc=r.Pending[1].document
            assert(doc.kind=='DE_LIVEOPS_HEALTH' and doc.sampleId:match('^runtime:'))
            r:Flush();r:Flush()
            assert(#archives==0 and #r.Pending==0 and #alerts==1)
        ''')

    def test_retries_keep_exact_bytes_and_stop_on_exhaustion(self):
        self.lua.execute(r'''
            _LiveOpsTransportStorageLogic.Send=function(_,doc)table.insert(sends,_HttpService:JSONEncode(doc));return false end
            serverFailure();r:Flush();r:Flush();r:Flush()
            assert(#sends==3 and sends[1]==sends[2] and sends[2]==sends[3])
            assert(#archives==0 and #alerts==1 and #r.Pending==0)
            assert(manager.RequestReady and game.gold==50)
        ''')

    def test_distinct_reports_during_an_outage_never_spend_storage_credits(self):
        self.lua.execute(r'''
            local before=_HttpService:JSONEncode(game)
            _LiveOpsTransportStorageLogic.Send=function()return false end
            for i=1,6 do
                owner.PlayerComponent.ProfileCode='profile-'..i
                serverFailure('OUTAGE_'..i);r:Flush()
            end
            assert(#archives==0,'an error burst performed fallback writes')
            for i=1,20 do _UtilLogic.ElapsedSeconds=now+i*60;r:Flush()end
            assert(#archives==0 and #r.Pending==0 and #alerts==6)
            assert(before==_HttpService:JSONEncode(game) and manager.RequestReady)
        ''')

    def test_collector_recovery_stops_retries_without_backup_or_duplicate_alerts(self):
        self.lua.execute(r'''
            _LiveOpsTransportStorageLogic.Send=function(_,doc)
                table.insert(sends,_HttpService:JSONEncode(doc));return #sends==2 end
            serverFailure();r:Flush()
            assert(#r.Pending==1 and #archives==0 and #alerts==1)
            r:Flush();r:Flush()
            assert(#sends==2 and sends[1]==sends[2] and #r.Pending==0)
            assert(#archives==0 and #alerts==1 and manager.RequestReady)
        ''')

    def test_large_reports_keep_external_detail_without_spending_fallback_credits(self):
        self.lua.execute(r'''
            local report=clientReport()
            for i=1,12 do report.timeline[i]={action='OPEN_SHOP',status='OPEN',
                screen=string.rep('s',64),build=string.rep('b',64),content=string.rep('c',64),
                requestId=string.rep('r',120),count=1,secondsAgo=i}end
            r:AcceptClient(bridge,_HttpService:JSONEncode(report))
            assert(#r.Pending==1)
            local original=_HttpService:JSONEncode(r.Pending[1].document)
            assert(#original>4000 and #original<=20000)
            _LiveOpsTransportStorageLogic.Send=function(_,doc)
                table.insert(sends,_HttpService:JSONEncode(doc));return #sends==3 end
            r:Flush();r:Flush();r:Flush()
            assert(#archives==0,'large report consumed multiple fallback storage credits')
            assert(#sends==3 and sends[1]==original and sends[2]==original and sends[3]==original)
            assert(#r.Pending==0 and #alerts==1)
        ''')

    def test_late_collector_reply_cannot_remove_a_new_session_report(self):
        self.lua.execute(r'''
            for _,lateAck in ipairs({false,true})do
                r:OnEndPlay()
                _LiveOpsTransportStorageLogic.Send=function()
                    r:OnEndPlay();serverFailure('NEXT_SESSION');return lateAck end
                serverFailure('OLD_SESSION');r:Flush()
                assert(#r.Pending==1 and not r.Flushing and r.TimerId>0)
                assert(r.Pending[1].document.incidents[1].report.operation=='NEXT_SESSION')
                _LiveOpsTransportStorageLogic.Send=function()return true end
                r:Flush();assert(#r.Pending==0 and #archives==0 and manager.RequestReady)
            end
        ''')

    def test_timer_registration_failure_recovers_without_another_error_report(self):
        self.lua.execute(r'''
            local createTimer=_TimerService.SetTimerOnce
            _TimerService.SetTimerOnce=function()return 0 end
            serverFailure()
            assert(#r.Pending==1 and r.TimerId==0 and #sends==0 and #archives==0)
            _TimerService.SetTimerOnce=createTimer
            r:OnUpdate(4);assert(r.TimerId==0 and #sends==0)
            r:OnUpdate(1)
            assert(r.TimerId>0,'report was left without any delivery worker')
            local callback=timers[r.TimerId]
            callback()
            assert(#r.Pending==0 and #sends==1 and #alerts==1)
        ''')

    def test_retry_timer_exception_preserves_transport_backoff_and_is_bounded(self):
        self.lua.execute(r'''
            local createTimer=_TimerService.SetTimerOnce
            _LiveOpsTransportStorageLogic.Send=function()return false end
            serverFailure()
            local callback=timers[r.TimerId]
            local attempts=0
            _TimerService.SetTimerOnce=function()attempts=attempts+1;error('timer unavailable')end
            local ok=pcall(callback)
            assert(ok,'diagnostic retry scheduling raised a new unhandled exception')
            assert(#r.Pending==1 and r.Pending[1].attempts==1 and not r.Flushing)
            local resumedDelay=0
            _TimerService.SetTimerOnce=function(service,fn,delay)
                resumedDelay=delay;return createTimer(service,fn,delay)end
            r:OnUpdate(5)
            assert(r.TimerId>0 and resumedDelay>=60,'timer recovery shortened delivery backoff')
            r:OnEndPlay()
            _TimerService.SetTimerOnce=function()attempts=attempts+1;return 0 end
            local before=attempts
            serverFailure('PERMANENT_TIMER_FAILURE')
            for i=1,10 do r:OnUpdate(5)end
            assert(attempts-before==3 and #r.Pending==0 and r.TimerId==0,'timer failure retried without a bound')
        ''')

    def test_timer_cleanup_exception_cannot_retain_diagnostics_across_sessions(self):
        self.lua.execute(r'''
            serverFailure()
            local callback=timers[r.TimerId]
            _TimerService.ClearTimer=function()error('timer already destroyed')end
            local ok=pcall(function()r:OnEndPlay()end)
            assert(ok and #r.Pending==0 and #r.Seen==0 and r.TimerId==0 and not r.Flushing,
                'timer cleanup error retained old diagnostic state')
            callback()
            assert(#sends==0 and #archives==0 and #alerts==0)
        ''')

    def test_stop_and_disable_drop_only_diagnostics_and_reject_late_callbacks(self):
        self.lua.execute(r'''
            serverFailure();local callback=timers[r.TimerId]
            r:OnEndPlay();callback();assert(#sends==0 and #r.Pending==0)
            serverFailure();enabled=false;r:Flush();assert(#sends==0 and #r.Pending==0)
            enabled=true;serverFailure('NEW')
            _LiveOpsTransportStorageLogic.Send=function()r:OnEndPlay();return false end
            r:Flush();assert(#archives==0 and #r.Pending==0 and not r.Flushing)
            assert(manager.RequestReady and game.paidCrystals==12)
        ''')

    def test_collector_accepts_report_with_legacy_contract_and_idempotent_replay(self):
        self.lua.execute('serverFailure()')
        raw = self.lua.eval('_HttpService:JSONEncode(r.Pending[1].document)')
        document = json.loads(raw)
        with tempfile.TemporaryDirectory() as directory:
            archive = Archive(Path(directory) / 'isolated.sqlite')
            self.assertEqual(archive.ingest(document)['ackId'], document['sampleId'])
            self.assertEqual(archive.ingest(document)['ackId'], document['sampleId'])
            with archive.connect() as db:
                rows = db.execute('SELECT body FROM documents').fetchall()
                self.assertEqual(len(rows), 1)
                self.assertEqual(json.loads(rows[0][0])['incidents'], document['incidents'])


class RuntimeHookRecoveryTests(unittest.TestCase):
    def test_notice_exception_object_cannot_throw_from_logging_and_stall_fifo(self):
        h = create_harness()
        h.lua.execute('Vector2=function(x,y)return {x=x,y=y}end')
        h.load_class('NoticePopupLogic', {'FinishCurrentAndAdvance'})
        h.lua.execute(r'''
            v=_NoticePopupLogic;v.SessionGeneration=7;v._T={}
            local failure=setmetatable({}, {__tostring=function()error('unsafe exception formatter')end})
            local notice={reason='TEST',onConfirm=function()error(failure)end}
            v._T.completion={notice=notice,generation=7,outcome='CONFIRM'}
            v.HideRoot=function()end
            v.AdvanceQueue=function()advanced=(advanced or 0)+1 end
            _UITransitionLogic={ObserveException=function(_,site,kind,text)
                assert(site=='NOTICE_CALLBACK' and kind=='table' and text=='');reported=true end}
            local ok=pcall(function()v:FinishCurrentAndAdvance('CONFIRM',notice,7)end)
            assert(ok and reported and advanced==1,'exception formatting stalled notice recovery')
        ''')

    def test_account_exception_keeps_original_save_barrier_and_releases_operation(self):
        h = create_harness()
        h.load_class('PlayerSaveCoordinatorComponent', {'RunAccountOperation'})
        h.lua.execute(r'''
            local manager={RequestReady=true,BlockUnsafeSaves=function(_,reason)
                assert(reason=='ACCOUNT_OPERATION_EXCEPTION');blocked=(blocked or 0)+1 end}
            c=_PlayerSaveCoordinatorComponent
            c.Entity={GetComponent=function()return manager end}
            c.OperationInProgress=false;c.WriteInProgress=false;c.Closing=false
            _DiagnosticLogLogic={BeginStorageObservation=function()return {}end,FinishStorageObservation=function()end}
            _RuntimeErrorReportLogic={CaptureServer=function(_,owner,site,kind,text,operation)
                assert(site=='ACCOUNT_OPERATION' and operation=='EQUIP' and kind=='string')
                reported=true;error('diagnostic unavailable')end}
            local result=c:RunAccountOperation('EQUIP',false,function()error('business failure')end)
            assert(result.code=='ACCOUNT_OPERATION_EXCEPTION' and not result.ok and not result.mutated)
            assert(blocked==1 and reported and not c.OperationInProgress)
        ''')

    def test_notice_callback_keeps_fifo_after_diagnostic_failure(self):
        h = create_harness()
        h.lua.execute('Vector2=function(x,y)return {x=x,y=y}end')
        h.load_class('NoticePopupLogic', {'FinishCurrentAndAdvance'})
        h.lua.execute(r'''
            v=_NoticePopupLogic;v.SessionGeneration=7;v._T={}
            local notice={reason='TEST',onConfirm=function()error('callback failure')end}
            v._T.completion={notice=notice,generation=7,outcome='CONFIRM'}
            v.HideRoot=function()hidden=true end
            v.AdvanceQueue=function()advanced=(advanced or 0)+1 end
            _UITransitionLogic={ObserveException=function(_,site)
                assert(site=='NOTICE_CALLBACK');reported=true;error('diagnostic failure')end}
            v:FinishCurrentAndAdvance('CONFIRM',notice,7)
            assert(hidden and advanced==1 and reported and v.CurrentNotice==nil and not v.IsShowing)
        ''')

    def test_new_kill_switch_preserves_released_flag_envelope_and_rollback_reads(self):
        h = create_harness()
        h.load_class('OperationalFlagLogic', {'LoadState', 'SetValue'})
        h.lua.execute(r'''
            stored=_HttpService:JSONEncode({schemaVersion=1,revision=9,extension={keep='old'},
                values={LIVEOPS_ENABLED='true',ANALYTICS_CAPTURE_ENABLED='true',LEGACY_RESERVED='retain'}})
            local flags=_OperationalFlagLogic
            flags.GetPolicy=function()return {FLAG_RECONCILE_SECONDS=300}end
            flags.RefreshCatalog=function()end
            _LiveOpsOverrideSupportLogic={NotifyRevision=function()end}
            _LiveOpsCatalogLogic={Flags={RUNTIME_ERROR_REPORTING_ENABLED={enabled=true,valueType='boolean'}}}
            _SharedStorageLogic={Get=function()return {ok=true,value=stored}end,
                CompareAndSwap=function(_,name,key,expected,nextValue)
                    assert(expected==stored);stored=nextValue;return {ok=true}end}
            assert(flags:SetValue('RUNTIME_ERROR_REPORTING_ENABLED','false'))
            local updated=_HttpService:JSONDecode(stored)
            assert(updated.schemaVersion==1 and updated.revision==10 and updated.extension.keep=='old')
            assert(updated.values.LIVEOPS_ENABLED=='true' and updated.values.ANALYTICS_CAPTURE_ENABLED=='true')
            assert(updated.values.LEGACY_RESERVED=='retain' and updated.values.RUNTIME_ERROR_REPORTING_ENABLED=='false')
            -- An older reader ignores the new flag but preserves it when loading its released envelope.
            _LiveOpsCatalogLogic.Flags={LIVEOPS_ENABLED={enabled=true,valueType='boolean'}}
            local legacy=flags:LoadState()
            assert(legacy.ok and legacy.data.values.RUNTIME_ERROR_REPORTING_ENABLED=='false')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
