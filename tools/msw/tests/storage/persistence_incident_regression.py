"""Incident transport, terminal timing and overlapping UI ownership with native ports."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/liveops'))
from mlua_test_harness import create_harness
from collector import Archive


class IncidentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('PersistenceIncidentLogic', 'AccountMaintenanceOverlayLogic', 'ResilienceReportLogic'):
            cls.h.load_class(name)
        cls.h.load_class('PlayerDBManagerComponent', {'HandleTerminalLoadFailure', 'OnEndPlay', 'LoadAndBootstrap'})
        source = (ROOT / 'RootDesk/MyDesk/Shared/Persistence/PersistenceIncidentLogic.mlua').read_text(encoding='utf-8')
        for name, event in [('OnUserDisconnected', 'UserDisconnectEvent'), ('OnWorldErrorKick', 'UserKickEvent')]:
            body = re.search(r'handler ' + name + r'\(' + event + r' event\)\n(.*?)\n\tend', source, re.S).group(1)
            cls.lua.globals()._PersistenceIncidentLogic[name] = cls.lua.eval('function(self,event)\n' + body + '\nend')

    def setUp(self):
        self.lua.execute('''
            function log()end
            function log_warning()end
            function log_error()end
            function isvalid(v)return v~=nil and not v.destroyed end
            _UIScreenStateLogic={AccountMaintenanceBlocked=false}
            _UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function()end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _SupportInquiryPolicyLogic={BuildId='fixture-build'}
            alerts={}
            _SupportDiscordStorageLogic={QueueIncident=function(_,row)table.insert(alerts,row)end}
            overlay=_AccountMaintenanceOverlayLogic
            overlay.Claims,overlay.Retired,overlay.RetiredOrder={},{},{}
            overlay.Blocker={Enable=false};overlay.Message={Text=''}
            overlay.RetryButton=nil
            incident=_PersistenceIncidentLogic
            incident.Pending={};incident.TimerId=0;incident.Flushing=false;incident.LifecycleGeneration=0;incident.ScheduleGeneration=0
            timers={};cleared={};sent={};saved={};kicks=0;deliver=true;storageCode=0
            _TimerService={SetTimerOnce=function(_,fn,delay)table.insert(timers,{fn=fn,delay=delay});return #timers end,
                ClearTimer=function(_,id)cleared[id]=true end}
            _UtcSchedulePolicyLogic.NowUtcMs=function()return 1234000 end
            Environment={WorldId='fixture-world',IsPublishedPlay=function()return true end}
            KickReason={WorldError='WorldError'}
            _UserService.KickUser=function(_,id)assert(id=='fixture-user');kicks=kicks+1 end
            _LiveOpsTransportStorageLogic={Send=function(_,d)table.insert(sent,d);return deliver end}
            _SharedStorageLogic={WriteLiveOpsRecord=function(_,storage,key,tag,raw)
                assert(storage=='DE_LIVEOPS_OBSERVATIONS_V1' and tag=='sample')
                table.insert(saved,{key=key,raw=raw});return storageCode end}
            manager=setmetatable({_T={},TerminalNoticeTimerId=0,AutosaveTimerId=0,LoadRetryTimerId=0,
                RequestReady=false,LoadComplete=false,LoadSucceeded=false},{__index=_PlayerDBManagerComponent})
            owner={PlayerComponent={ProfileCode='fixture-profile',UserId='fixture-user'},
                GetComponent=function()return manager end}
            manager.Entity=owner
            _UserService.GetUserEntityByUserId=function(_,id)assert(id=='fixture-user');return owner end
        ''')

    def check(self, script):
        self.lua.execute(script)

    def test_write_uncertain_keeps_pre_reset_readiness_and_native_codes(self):
        self.check('''
            manager._T.persistenceFailureSnapshot={originEventType='WRITE_UNCERTAIN',
              preFailure={LoadComplete=true,LoadSucceeded=true,RequestReady=true,IsLoading=false,UnsafeSession=false,phase='PLAYING'},
              requestKind='PickLeagueRewardChest',requestOperation='LEAGUE_REWARD_CHEST',
              nativeWriteCode=1000001,confirmationReadCode=1000006,
              ruleLocation='Shared/Persistence/SaveCoordinatorLogic.mlua:100',
              terminalTransitionLocation='Shared/Persistence/PlayerDBManagerComponent.mlua:851'}
            incident:Record(owner,'uncertain','LEAGUE_REWARD_CHEST',1000001,'TERMINAL','TERMINAL',{readCode=1000006})
            local row=incident.Pending[1].document.incidents[1]
            assert(row.originEventType=='WRITE_UNCERTAIN')
            assert(row.loadComplete and row.requestReady and row.preFailure.RequestReady)
            assert(not row.postTransition.RequestReady)
            assert(row.nativeWriteCode==1000001 and row.confirmationReadCode==1000006)
        ''')

    def test_success_releases_only_matching_barrier(self):
        self.check("overlay:ReceivePersistence('old','CHECKING');overlay:ReceivePersistence('new','CHECKING');overlay:ReceivePersistence('old','DONE');assert(overlay.Blocker.Enable);overlay:ReceivePersistence('new','DONE');assert(not overlay.Blocker.Enable)")

    def test_late_progress_after_success_cannot_reblock(self):
        self.check("overlay:ReceivePersistence('a','DONE');overlay:ReceivePersistence('a','CHECKING');assert(not overlay.Blocker.Enable)")

    def test_late_checking_cannot_replace_terminal_notice(self):
        self.check("overlay:ReceivePersistence('a','TERMINAL');local text=overlay.Message.Text;overlay:ReceivePersistence('a','CHECKING');assert(overlay.Message.Text==text)")

    def test_reset_and_recovery_do_not_dismiss_each_other(self):
        self.check("overlay:SetClaim('RESET','r','reset',150);overlay:ReceivePersistence('p','CHECKING');assert(overlay.Message.Text=='reset');overlay:Release('RESET','r');assert(overlay.Blocker.Enable);overlay:ReceivePersistence('p','DONE');assert(not overlay.Blocker.Enable)")

    def test_same_reset_job_progress_cannot_restart_retired_visual_barrier(self):
        self.check("overlay:SetClaim('RESET','r','reset',150);overlay:Release('RESET','r');overlay:SetClaim('RESET','r','retry',150);assert(not overlay.Blocker.Enable and overlay.Claims.RESET==nil)")

    def test_essential_read_disconnect_is_delayed_once_and_bootstrap_cannot_reopen(self):
        self.check('''
            manager:HandleTerminalLoadFailure('BATCH_GET_1000006_EXHAUSTED')
            assert(kicks==0 and manager.TerminalNoticeTimerId>0 and overlay.Blocker.Enable)
            local id=manager.TerminalNoticeTimerId;assert(timers[id].delay==5)
            local total=#timers;manager:HandleTerminalLoadFailure('BATCH_GET_1000006_EXHAUSTED');assert(#timers==total)
            manager:LoadAndBootstrap();assert(not manager.RequestReady)
            timers[id].fn();assert(kicks==1)
        ''')

    def test_destroyed_entity_prevents_late_kick(self):
        self.check("manager:HandleTerminalLoadFailure('BATCH_GET_1000006_EXHAUSTED');local id=manager.TerminalNoticeTimerId;owner.destroyed=true;timers[id].fn();assert(kicks==0)")

    def test_early_ui_failure_cannot_skip_report_or_terminal_disconnect(self):
        self.check('''
            local notify=incident.Notify
            incident.Notify=function()error('UI not initialized')end
            manager:HandleTerminalLoadFailure('BATCH_GET_1000006_EXHAUSTED')
            incident.Notify=notify
            assert(#incident.Pending==1 and incident.Pending[1].urgent)
            assert(timers[incident.TimerId].delay==.01)
            assert(timers[manager.TerminalNoticeTimerId].delay==5)
            timers[incident.TimerId].fn()
            assert(#sent==1 and sent[1].incidents[1].resolution=='BATCH_GET_1000006_EXHAUSTED')
            timers[manager.TerminalNoticeTimerId].fn();assert(kicks==1)
        ''')

    def test_report_captures_stage_without_account_payloads_or_raw_exception(self):
        self.check('''
            manager.LoadAttempt=2
            manager._T.bootstrapAccountKind='NEW';manager._T.bootstrapMigrationStage='FIRST_LOGIN'
            manager._T.bootstrapExceptionType='string';manager._T.bootstrapExceptionContext='DE-PERSIST LOAD_STAGE_EXCEPTION'
            manager._T.privatePayload={token='do-not-export'}
            manager:HandleTerminalLoadFailure('BOOTSTRAP_EXCEPTION')
            local doc=incident.Pending[1].document
            local row=doc.incidents[1]
            assert(row.accountKind=='NEW' and row.bootstrapStage=='FIRST_LOGIN' and row.loadAttempt==2)
            assert(row.exceptionType=='string' and row.exceptionContext=='DE-PERSIST LOAD_STAGE_EXCEPTION')
            assert(not row.requestReady and not row.loadComplete and row.ownerAvailable)
            assert(row.relatedIncidentId==manager._T.persistenceIncidentId)
            local raw=_HttpService:JSONEncode(doc)
            assert(not string.find(raw,'do-not-export',1,true) and doc.domains==nil)
        ''')

    def test_native_disconnect_before_account_entity_reports_event_profile(self):
        self.check('''
            owner.destroyed=true
            incident:OnUserDisconnected({UserId='fixture-user',ProfileCode='native-profile',DisconnectMapName='map01'})
            assert(#incident.Pending==1 and timers[incident.TimerId].delay==.01)
            local row=incident.Pending[1].document.incidents[1]
            assert(row.profileCode=='native-profile' and row.mapName=='map01' and not row.ownerAvailable)
            assert(row.bootstrapStage=='NO_ACCOUNT_COMPONENT' and row.accountKind=='UNKNOWN')
            assert(row.operation=='USER_DISCONNECTED')
            incident:Flush();assert(#sent==1 and #saved==0)
        ''')

    def test_world_error_event_is_reported_without_reporting_normal_kicks(self):
        self.check('''
            incident:OnWorldErrorKick({UserId='fixture-user',ProfileCode='fixture-profile',KickReason='IntentionalReset'})
            assert(#incident.Pending==0)
            manager._T.persistenceIncidentId='original-failure'
            incident:OnWorldErrorKick({UserId='fixture-user',ProfileCode='fixture-profile',KickReason=KickReason.WorldError})
            local row=incident.Pending[1].document.incidents[1]
            assert(row.operation=='WORLD_ERROR_KICK' and row.relatedIncidentId=='original-failure')
            assert(row.incidentId~='original-failure', 'native events must not collide with an earlier immutable sample')
        ''')

    def test_native_profile_survives_uninitialized_player_profile(self):
        self.check('''
            owner.PlayerComponent.ProfileCode=''
            incident:OnUserDisconnected({UserId='fixture-user',ProfileCode='native-profile',DisconnectMapName='map01'})
            local row=incident.Pending[1].document.incidents[1]
            assert(row.profileCode=='native-profile' and row.ownerAvailable)
        ''')

    def test_connection_event_survives_owner_lookup_exception(self):
        self.check('''
            _UserService.GetUserEntityByUserId=function()error('owner lookup unavailable')end
            incident:OnUserDisconnected({UserId='fixture-user',ProfileCode='event-profile',DisconnectMapName='map01'})
            assert(#incident.Pending==1 and #alerts==1, 'native event evidence was lost with owner lookup')
            local row=alerts[1]
            assert(row.profileCode=='event-profile' and row.mapName=='map01' and not row.ownerAvailable)
        ''')

    def test_connection_event_survives_component_diagnostic_exception(self):
        self.check('''
            owner.GetComponent=function()error('component already unavailable')end
            incident:OnUserDisconnected({UserId='fixture-user',ProfileCode='event-profile',DisconnectMapName='map01'})
            assert(#incident.Pending==1 and #alerts==1, 'optional component diagnostics swallowed the alert')
            local row=alerts[1]
            assert(row.profileCode=='event-profile' and row.operation=='USER_DISCONNECTED')
            assert(row.bootstrapStage=='DIAGNOSTICS_UNAVAILABLE')
        ''')

    def test_multibyte_diagnostic_labels_stay_valid_at_byte_limit(self):
        self.check('''
            local maps={string.rep('가',40),string.rep('a',99)..'가',string.rep('a',98)..'🙂',string.rep('a',100)}
            for i,name in ipairs(maps) do
                local id='unicode-'..i
                incident:Record(owner,id,string.rep('작업',30),-1,'CONNECTION','UNRESOLVED',{mapName=name})
                local row=alerts[#alerts]
                assert(#row.mapName<=100 and utf8.len(row.mapName)~=nil, 'map was split inside a UTF-8 character')
                assert(#row.operation<=100 and utf8.len(row.operation)~=nil, 'operation was split inside a UTF-8 character')
                local encoded=_HttpService:JSONEncode(row)
                assert(_HttpService:JSONDecode(encoded).mapName==row.mapName)
            end
        ''')

    def test_disconnect_alert_does_not_wait_for_collector_ack(self):
        self.check('''
            owner.destroyed=true;deliver=false;storageCode=1000005
            incident:OnUserDisconnected({UserId='fixture-user',ProfileCode='native-profile',DisconnectMapName='map01'})
            assert(#alerts==1 and alerts[1].operation=='USER_DISCONNECTED' and #sent==0)
            incident:Flush();assert(#alerts==1 and #sent==1)
        ''')

    def test_collector_queue_capacity_cannot_drop_discord_alert(self):
        self.check('''
            for i=1,16 do incident:Record(owner,'full-'..i,'LOAD',1,'TERMINAL','TERMINAL',{}) end
            incident:Record(owner,'overflow','WORLD_ERROR_KICK',-1,'CONNECTION','UNRESOLVED',{})
            assert(#incident.Pending==16 and #alerts==17 and alerts[17].incidentId=='overflow')
        ''')

    def test_discord_queue_exception_cannot_skip_report_or_kick(self):
        self.check('''
            _SupportDiscordStorageLogic.QueueIncident=function()error('notification unavailable')end
            manager:HandleTerminalLoadFailure('BATCH_GET_1000006_EXHAUSTED')
            assert(#incident.Pending==1 and manager.TerminalNoticeTimerId>0)
            timers[incident.TimerId].fn();assert(#sent==1)
            timers[manager.TerminalNoticeTimerId].fn();assert(kicks==1)
        ''')

    def test_terminal_preempts_progress_timer_and_cancelled_callback_cannot_flush(self):
        self.check('''
            incident:Record(owner,'progress','LOAD',0,'READ','CHECKING',{})
            local old=incident.TimerId
            incident:Record(owner,'terminal','LOAD',1,'READ','TERMINAL',{})
            local active=incident.TimerId
            assert(cleared[old] and timers[active].delay==.01)
            assert(incident.Pending[1].document.incidentId==nil)
            assert(incident.Pending[1].document.incidents[1].incidentId=='terminal')
            timers[old].fn();assert(#sent==0 and incident.TimerId==active)
            timers[active].fn();assert(sent[1].incidents[1].incidentId=='terminal')
        ''')

    def test_priority_insertion_during_http_preserves_inflight_ack_ownership(self):
        self.check('''
            incident:Record(owner,'first','LOAD',0,'READ','CHECKING',{})
            _LiveOpsTransportStorageLogic.Send=function(_,doc)
                table.insert(sent,doc)
                if #sent==1 then incident:Record(owner,'urgent','LOAD',1,'READ','TERMINAL',{}) end
                return true
            end
            local timer=incident.TimerId;timers[timer].fn()
            assert(#incident.Pending==1 and incident.Pending[1].document.incidents[1].incidentId=='urgent')
            assert(timers[incident.TimerId].delay==.01)
            timers[incident.TimerId].fn()
            assert(#sent==2 and sent[1].incidents[1].incidentId=='first' and sent[2].incidents[1].incidentId=='urgent')
            assert(#incident.Pending==0)
        ''')

    def test_full_progress_queue_reserves_space_for_terminal_evidence(self):
        self.check('''
            for i=1,16 do incident:Record(owner,'progress'..i,'LOAD',0,'READ','CHECKING',{}) end
            incident:Record(owner,'terminal','LOAD',1,'READ','TERMINAL',{})
            assert(#incident.Pending==16 and incident.Pending[1].document.incidents[1].incidentId=='terminal')
        ''')

    def test_continuous_failures_cannot_starve_an_accepted_incident(self):
        self.check('''
            incident:Record(owner,'oldest','LOAD',1,'TERMINAL','TERMINAL',{})
            for i=1,20 do
                incident:Record(owner,'new-'..i,'LOAD',1,'TERMINAL','TERMINAL',{})
                timers[incident.TimerId].fn()
            end
            assert(sent[1].incidents[1].incidentId=='oldest', 'new failures continually displaced an older incident')
        ''')

    def test_new_failure_does_not_cancel_an_older_retry_delay(self):
        self.check('''
            deliver=false;storageCode=1000001
            incident:Record(owner,'oldest','LOAD',1,'TERMINAL','TERMINAL',{})
            timers[incident.TimerId].fn()
            local retry=incident.TimerId
            assert(timers[retry].delay==2)
            incident:Record(owner,'new','LOAD',1,'TERMINAL','TERMINAL',{})
            assert(incident.TimerId==retry and not cleared[retry], 'arrival reset a scheduled retry')
            assert(incident.Pending[1].document.incidents[1].incidentId=='oldest')
        ''')

    def test_unavailable_timer_keeps_fail_closed_disconnect(self):
        self.check("_TimerService.SetTimerOnce=function()return 0 end;manager:HandleTerminalLoadFailure('BATCH_GET_1000006_EXHAUSTED');assert(kicks==1 and not manager.RequestReady)")

    def test_collector_first_avoids_failed_game_datastore(self):
        self.check("incident:Record(owner,'case','TUTORIAL_PROGRESS',1000001,'WRITE','UNRESOLVED',{});incident:Flush();assert(#sent==1 and #saved==0 and #incident.Pending==0)")

    def test_capture_exception_cannot_leave_recovered_player_blocked(self):
        self.check('''
            local record=incident.Record
            incident.Record=function()error('capture unavailable')end
            local id=incident:Begin(owner,'TUTORIAL_PROGRESS',1000001,'WRITE')
            local began=id~='' and overlay.Blocker.Enable
            pcall(function()incident:Finish(owner,id,'TUTORIAL_PROGRESS',1000001,{ok=true})end)
            incident.Record=record
            assert(began and not overlay.Blocker.Enable)
        ''')

    def test_failed_collector_uses_existing_durable_archive(self):
        self.check("deliver=false;incident:Record(owner,'case','LOAD',1000001,'READ','TERMINAL',{});incident:Flush();assert(#sent==1 and #saved==1 and #incident.Pending==0)")

    def test_delivery_failure_has_bounded_immutable_retries(self):
        self.check("deliver=false;storageCode=1000001;incident:Record(owner,'case','LOAD',1000001,'READ','TERMINAL',{});incident:Flush();incident:Flush();incident:Flush();assert(#sent==3 and #saved==3 and #incident.Pending==0);assert(saved[1].raw==saved[3].raw)")

    def test_thrown_collector_failure_still_reports_final_delivery_failure(self):
        self.check('''
            failures={};function log_error(value)table.insert(failures,value)end
            _LiveOpsTransportStorageLogic.Send=function()
                error('PRIVATE_TRANSPORT_EXCEPTION')
            end
            storageCode=1000001
            incident:Record(owner,'case','LOAD',1000001,'READ','TERMINAL',{})
            incident:Flush();incident:Flush();incident:Flush()
            assert(#incident.Pending==0 and not incident.Flushing and #saved==3)
            assert(#failures==1 and failures[1]=='DE-PERSIST INCIDENT_DELIVERY_FAILED id=case:READ:TERMINAL',
                'throwing transport silently discarded the exhausted incident')
        ''')

    def test_archive_credit_exhaustion_retries_collector_only(self):
        self.check("deliver=false;storageCode=1000005;incident:Record(owner,'case','LOAD',1000001,'READ','TERMINAL',{});incident:Flush();incident:Flush();incident:Flush();assert(#sent==3 and #saved==1 and #incident.Pending==0)")

    def test_duplicate_phase_and_new_session_cleanup(self):
        self.check("incident:Record(owner,'case','LOAD',1000001,'READ','TERMINAL',{});incident:Record(owner,'case','LOAD',1000001,'READ','TERMINAL',{});assert(#incident.Pending==1);local old=timers[1];incident:OnEndPlay();old.fn();assert(#sent==0);overlay:OnEndPlay();assert(not overlay.Blocker.Enable)")

    def test_released_collector_accepts_minimal_incident_and_retransmission(self):
        self.check("incident:Record(owner,'case','TUTORIAL_PROGRESS',1000001,'WRITE','UNRESOLVED',{reads=3,retries=2}); incident_json=_HttpService:JSONEncode(incident.Pending[1].document)")
        doc = json.loads(self.lua.globals().incident_json)
        with tempfile.TemporaryDirectory(prefix='de-incident-') as tmp:
            archive = Archive(Path(tmp) / 'archive.sqlite')
            self.assertTrue(archive.ingest(doc)['ok'])
            self.assertTrue(archive.ingest(doc)['ok'])
            with archive.connect() as db:
                self.assertEqual(db.execute('SELECT count(*) FROM documents').fetchone()[0], 1)
                saved = json.loads(db.execute('SELECT body FROM documents').fetchone()[0])
            self.assertEqual(saved['incidents'][0]['nativeCode'], 1000001)
            self.assertNotIn('domains', saved)


if __name__ == '__main__':
    unittest.main()
