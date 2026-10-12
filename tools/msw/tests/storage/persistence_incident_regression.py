"""Incident transport, terminal timing and overlapping UI ownership with native ports."""
import json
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
        for name in ('PersistenceIncidentLogic', 'AccountMaintenanceOverlayLogic'):
            cls.h.load_class(name)
        cls.h.load_class('PlayerDBManagerComponent', {'HandleTerminalLoadFailure', 'OnEndPlay', 'LoadAndBootstrap'})

    def setUp(self):
        self.lua.execute('''
            function log()end
            function log_warning()end
            function log_error()end
            function isvalid(v)return v~=nil and not v.destroyed end
            _UIScreenStateLogic={AccountMaintenanceBlocked=false}
            _UIPresentationOverlayOrderLogic={EnsureGlobalOrder=function()end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            overlay=_AccountMaintenanceOverlayLogic
            overlay.Claims,overlay.Retired,overlay.RetiredOrder={},{},{}
            overlay.Blocker={Enable=false};overlay.Message={Text=''}
            incident=_PersistenceIncidentLogic
            incident.Pending={};incident.TimerId=0;incident.Flushing=false;incident.LifecycleGeneration=0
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
        ''')

    def check(self, script):
        self.lua.execute(script)

    def test_success_releases_only_matching_barrier(self):
        self.check("overlay:ReceivePersistence('old','CHECKING');overlay:ReceivePersistence('new','CHECKING');overlay:ReceivePersistence('old','DONE');assert(overlay.Blocker.Enable);overlay:ReceivePersistence('new','DONE');assert(not overlay.Blocker.Enable)")

    def test_late_progress_after_success_cannot_reblock(self):
        self.check("overlay:ReceivePersistence('a','DONE');overlay:ReceivePersistence('a','CHECKING');assert(not overlay.Blocker.Enable)")

    def test_late_checking_cannot_replace_terminal_notice(self):
        self.check("overlay:ReceivePersistence('a','TERMINAL');local text=overlay.Message.Text;overlay:ReceivePersistence('a','CHECKING');assert(overlay.Message.Text==text)")

    def test_reset_and_recovery_do_not_dismiss_each_other(self):
        self.check("overlay:SetClaim('RESET','r','reset',150);overlay:ReceivePersistence('p','CHECKING');assert(overlay.Message.Text=='reset');overlay:Release('RESET','r');assert(overlay.Blocker.Enable);overlay:ReceivePersistence('p','DONE');assert(not overlay.Blocker.Enable)")

    def test_reset_may_resume_same_job_after_failed_backup(self):
        self.check("overlay:SetClaim('RESET','r','reset',150);overlay:Release('RESET','r');overlay:SetClaim('RESET','r','retry',150);assert(overlay.Blocker.Enable and overlay.Message.Text=='retry')")

    def test_disconnect_is_delayed_once_and_bootstrap_cannot_reopen(self):
        self.check('''
            manager:HandleTerminalLoadFailure('ATOMIC_COMMIT_UNCERTAIN')
            assert(kicks==0 and manager.TerminalNoticeTimerId>0 and overlay.Blocker.Enable)
            local id=manager.TerminalNoticeTimerId;assert(timers[id].delay==5)
            local total=#timers;manager:HandleTerminalLoadFailure('OTHER');assert(#timers==total)
            manager:LoadAndBootstrap();assert(not manager.RequestReady)
            timers[id].fn();assert(kicks==1)
        ''')

    def test_destroyed_entity_prevents_late_kick(self):
        self.check("manager:HandleTerminalLoadFailure('CORRUPT');local id=manager.TerminalNoticeTimerId;owner.destroyed=true;timers[id].fn();assert(kicks==0)")

    def test_unavailable_timer_keeps_fail_closed_disconnect(self):
        self.check("_TimerService.SetTimerOnce=function()return 0 end;manager:HandleTerminalLoadFailure('CORRUPT');assert(kicks==1 and not manager.RequestReady)")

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
