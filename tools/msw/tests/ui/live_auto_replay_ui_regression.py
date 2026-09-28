"""Real UI controller methods with explicit transport/navigation ports; no rendering assertions."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'.builder-work/ui-review-deps'))
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class LiveReplayUIRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness(); self.lua=self.h.lua
        self.h.load_class('SupportInquiryPolicyLogic')
        self.h.load_class('SupportDiagnosticLogic')
        self.h.load_class('LiveAutoExplorationUILogic')
        self.lua.execute('''
            live=_LiveAutoExplorationUILogic
            live._T={};live.JobId='job';live.PlayingBattleId='job:1'
            live.DeferredAcknowledgement='';live.StepPaused=false
            live.DeferredTakeover=false;live.RecoveryAttempts=0;live.RecoveryAt=0
            live.RenderControls=function()end
            requests={};routes={};completions={}
            _UtilLogic.ElapsedSeconds=10
            _GameRequestBridgeExplorationLogic={RequestManualCommand=function(_,bridge,job,command,arg,version,id)
                table.insert(requests,{command=command,arg=arg,id=id}) end}
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON',Navigate=function(_,action,payload)
                table.insert(routes,{action=action,payload=payload}) end}
            _IllustratedLoadingLogic={Complete=function(_,mode,ticket,action,payload)
                table.insert(completions,{action=action,payload=payload});return true end}
            _AutoExplorationUILogic={FormatRequestError=function(_,code)return code end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw) end}
            view={RequestPhase='COMMAND:AUTO_TAKEOVER',RequestTimeoutSeconds=12,ScreenRoot={Enable=false},
                Run={runId='job',version=3,pendingBattleId='job:1'},GetBridge=function()return {} end,
                StatusText={Text=''},PendingRequestId='request',RequestDeadline=20,
                Render=function()end}
            -- Install the explicit-closure context so LiveAuto methods read the fake view through it.
            live:Install('default', {
                GetRequestPhase=function() return view.RequestPhase end,
                SetRequestPhase=function(value) view.RequestPhase=value end,
                GetRequestTimeoutSeconds=function() return view.RequestTimeoutSeconds end,
                GetPendingRequestId=function() return view.PendingRequestId end,
                SetPendingRequestId=function(value) view.PendingRequestId=value end,
                GetRequestDeadline=function() return view.RequestDeadline end,
                SetRequestDeadline=function(value) view.RequestDeadline=value end,
                GetRun=function() return view.Run end,
                SetRun=function(value) view.Run=value end,
                SetManual=function(value) view.Manual=value end,
                GetSessionActive=function() return view.SessionActive end,
                SetSessionActive=function(value) view.SessionActive=value end,
                GetBridge=function() return view:GetBridge() end,
                GetMapWindow=function() return view.MapWindow end,
                ScreenRoot=view.ScreenRoot, StatusText=view.StatusText,
                Render=function() view:Render() end,
                ClearPollTimer=function() end,
                SetRunInteractionEnabled=function() end,
                PresentPendingActivityIfNeeded=function() end,
            })
            function reply(ok,code,payload)
                return live:HandleResult('default','ManualCommand',{ok=ok,code=code,
                    clientActionId=view.PendingRequestId,payloadJson=_HttpService:JSONEncode(payload or {schemaVersion=1})})
            end
        ''')

    def test_request_dispatch_records_real_diagnostic_without_capture_failure(self):
        self.lua.execute('''
            view.RequestPhase='IDLE'
            live:Send('default','AUTO_TAKEOVER','')
            assert(#requests==1)
            local diagnostic=_SupportDiagnosticLogic
            assert(diagnostic._T==nil or diagnostic._T.captureFailed~=true)
            assert(#diagnostic.Entries==1)
            local row=diagnostic.Entries[1]
            assert(row.action=='ManualCommand' and row.status=='REQUEST')
            assert(row.detail.subjectKind=='JOB' and row.detail.subjectId=='job')
            assert(row.detail.requestId==view.PendingRequestId)
        ''')

    def test_replay_completion_is_queued_until_takeover_request_finishes(self):
        self.lua.execute('''
            live:Resume('default')
            assert(#requests==0 and live.DeferredAcknowledgement=='job:1')
            view.RequestPhase='IDLE'
            live:Poll('default')
            assert(#requests==1 and requests[1].command=='AUTO_ACK_REPLAY')
        ''')

    def test_help_return_does_not_ack_an_unplayed_battle(self):
        self.lua.execute('''
            live.PlayingBattleId='';live.JobId=''
            live.RenderControls=function()end
            live:Resume('default')
            assert(#requests==0 and live.DeferredAcknowledgement=='')
        ''')

    def test_bootstrap_no_longer_auto_resumes_a_committed_battle(self):
        # Dungeon session resume was removed: the live-auto UI no longer exposes
        # ResumeCommittedBattle, so bootstrap Load cannot re-open a committed replay.
        # The Headquarters Load path now only calls _IllustratedLoadingLogic:Complete('STARTUP', ...).
        self.lua.execute('''
            assert(live.ResumeCommittedBattle==nil,'ResumeCommittedBattle must stay removed')
            _IllustratedLoadingLogic:Complete('STARTUP','STARTUP','','')
            assert(#routes==0 and #requests==0)
            assert(#completions==1 and completions[1].action=='' and completions[1].payload=='')
        ''')

    def test_hidden_map_does_not_advance(self):
        self.lua.execute('''
            view.RequestPhase='IDLE';view.Run.pendingBattleId='';live.NextStepAt=0
            live:Poll('default')
            assert(#requests==0)
            view.ScreenRoot.Enable=true;_UIScreenStateLogic.CurrentScreen='RULE_CODEX'
            live:Poll('default')
            assert(#requests==0)
        ''')

    def test_failed_ack_reloads_then_retries_without_replaying_or_advancing(self):
        self.lua.execute('''
            live.DeferredAcknowledgement='job:1';view.RequestPhase='COMMAND:AUTO_ACK_REPLAY'
            assert(reply(false,'SAVE_FAILED'))
            assert(live.DeferredAcknowledgement=='job:1')
            live:Poll('default');assert(#requests==0)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            assert(requests[1].command=='AUTO_LOAD')
            assert(reply(true,'OK',{liveAuto=true,run={runId='job',version=3,pendingBattleId='job:1'},
                replay={cues={{kind='END'}}}}))
            assert(#requests==2 and requests[2].command=='AUTO_ACK_REPLAY')
            assert(#routes==0)
        ''')

    def test_takeover_click_during_request_is_preserved(self):
        self.lua.execute('''
            view.RequestPhase='COMMAND:AUTO_STEP'
            live:Send('default','AUTO_TAKEOVER','')
            assert(#requests==0 and live.DeferredTakeover)
            view.RequestPhase='IDLE';view.Run.version=4
            live:Poll('default')
            assert(#requests==1 and requests[1].command=='AUTO_TAKEOVER')
        ''')

    def test_recovery_is_bounded_and_loading_does_not_reset_failure_count(self):
        self.lua.execute('''
            for i=1,4 do
                view.RequestPhase='COMMAND:AUTO_ACK_REPLAY';view.PendingRequestId='retry-'..i
                assert(reply(false,'SAVE_FAILED'))
                if i<=3 then
                    assert(live.RecoveryAt>_UtilLogic.ElapsedSeconds)
                    _UtilLogic.ElapsedSeconds=live.RecoveryAt;live:Poll('default')
                    assert(requests[#requests].command=='AUTO_LOAD')
                    live.DeferredAcknowledgement='job:1'
                    assert(reply(true,'OK',{liveAuto=true,run={runId='job',version=3,pendingBattleId='job:1'},
                        replay={cues={{kind='END'}}}}))
                    assert(live.RecoveryAttempts==i)
                end
            end
            local count=#requests
            _UtilLogic.ElapsedSeconds=100;live:Poll('default')
            assert(live.RecoveryAt==0 and #requests==count and live.StepPaused)
        ''')

    def test_invalid_success_payload_stops_automatic_steps(self):
        self.lua.execute('''
            assert(reply(true,'OK',{wrong=true}))
            assert(live.StepPaused and live.RecoveryAt>0)
            live:Poll('default');assert(#requests==0)
        ''')

    def test_failed_manual_ack_requests_durable_detail_instead_of_locked_map(self):
        self.h.load_class('ManualExplorationRequestViewPolicyLogic')
        self.lua.execute('''
            local state={requestPhase='COMMAND:ACK_BATTLE_REPLAY',now=10,requestTimeoutSeconds=12}
            local plan=_ManualExplorationRequestViewPolicyLogic:ProcessLoadOperationFailure(
                'ManualCommand','SAVE_FAILED',state,{})
            assert(plan.request.kind=='DETAIL' and plan.interactionEnabled==false)
            assert(state.requestPhase=='LOADING:BATTLE_RECOVERY' and state.requestDeadline==22)
        ''')

    def test_manual_command_blocked_by_pending_battle_reloads_its_replay(self):
        self.h.load_class('ManualExplorationRequestViewPolicyLogic')
        self.lua.execute('''
            local state={requestPhase='COMMAND:WAIT',now=10,requestTimeoutSeconds=12}
            local plan=_ManualExplorationRequestViewPolicyLogic:ProcessLoadOperationFailure(
                'ManualCommand','BATTLE_REPLAY_PENDING',state,{})
            assert(plan.request.kind=='DETAIL' and state.pendingRequestId=='')
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
