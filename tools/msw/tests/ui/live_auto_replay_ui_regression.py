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
            _HiddenBossAltarPresenterLogic={Hide=function()end}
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
                GetPlayerParty=function() return view.Manual and view.Manual.parties.P01 end,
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
                SetIsShowingEventResult=function()end,
                SetPendingEventRewardSummary=function()end,
                SetActiveActivity=function()end,
                SetActivityActorsEnabled=function()end,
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

    def prepare_node_presentation(self):
        self.lua.execute('''
            live.PlayingBattleId='';view.RequestPhase='IDLE';view.ScreenRoot.Enable=true
            view.Manual={parties={P01={nodeId='N01'}}}
            shown={};moved={};rendered=0
            local c=live:GetContext('default')
            c.EventRoot={Enable=false};c.ActivityRoot={Enable=false}
            c.EventContinueButton={Enable=true};c.EventPassButton={Enable=true}
            c.Render=function() rendered=rendered+1 end
            c.StartEventPresentation=function(activity)
                c.EventRoot.Enable=true;table.insert(shown,'prompt')
            end
            c.ShowEventResultPresentation=function(result)
                c.EventRoot.Enable=true;table.insert(shown,'result')
            end
            c.AnimatePartyMarker=function(a,b)
                assert(not c.EventRoot.Enable,'event covers movement')
                table.insert(moved,{a,b})
            end
            _ManualExplorationPresentationCatalogLogic={GetSharedWalkReturnSeconds=function()return 1 end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            function nodeResult(node,sequence)
                return {liveAuto=true,run={runId='job',version=4,pendingBattleId='',
                    manual={parties={P01={nodeId=node}}}},
                    nodePresentation={sequence=sequence,activity={kind='EVENT',nodeId=node,eventId='event'},
                        eventResult={eventId='event',choice='AUTO'}}}
            end
        ''')

    def test_event_auto_result_is_held_until_departure_and_duplicate_does_not_replay(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default')
            assert(live:ApplyLiveResult('default','COMMAND:AUTO_STEP',nodeResult('N01',1)))
            assert(shown[1]=='prompt' and not c.EventContinueButton.Enable and not c.EventPassButton.Enable)
            _UtilLogic.ElapsedSeconds=11;live:Poll('default');assert(#shown==1 and #requests==0)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default');assert(shown[2]=='result' and #requests==0)
            _UtilLogic.ElapsedSeconds=14.9;live:Poll('default');assert(#requests==0)
            _UtilLogic.ElapsedSeconds=15;live:Poll('default');assert(c.EventRoot.Enable)
            live:ApplyLiveResult('default','COMMAND:AUTO_LOAD',nodeResult('N01',1))
            assert(#shown==2 and c.EventRoot.Enable)
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',nodeResult('N02',1))
            assert(not c.EventRoot.Enable and #moved==1)
        ''')

    def test_arrival_animation_precedes_event_and_terminal_result_waits(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local result=nodeResult('N02',1)
            result.autoSettled=true;result.settlementPayloadJson='{}'
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(#moved==1 and #shown==0 and #routes==0)
            _UtilLogic.ElapsedSeconds=11.2;live:Poll('default')
            assert(#shown==1 and #routes==0)
            _UtilLogic.ElapsedSeconds=13.2;live:Poll('default');assert(#shown==2 and #routes==0)
            _UtilLogic.ElapsedSeconds=16.3;live:Poll('default')
            assert(#routes==1 and routes[1].action=='SHOW_AUTO_SETTLEMENT')
        ''')

    def test_takeover_during_event_waits_for_presentation(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',nodeResult('N01',1))
            live:Send('default','AUTO_TAKEOVER','')
            assert(live.DeferredTakeover and #requests==0)
            _UtilLogic.ElapsedSeconds=15;live:Poll('default');live:Poll('default')
            assert(#requests==1 and requests[1].command=='AUTO_TAKEOVER')
        ''')

    def test_gathering_is_display_only_and_reset_cancels_pending_scene(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default')
            c.ActivityLog={Text=''};c.TrapNotice={Enable=false}
            c.ClearPresentationTimers=function()end
            _ManualExplorationMapGraphPresenterLogic={SupportApplyPartyActivityAppearances=function()end}
            _ManualExplorationActivityPresenterLogic={
                ApplyGatheringSceneStart=function(_,activity,port)port.activityRoot.Enable=true end,
                BuildGatheringFrame=function(_,activity,elapsed) return {complete=elapsed>=3,completeText='done'} end,
                ApplyGatheringFrame=function()end}
            local result=nodeResult('N01',1)
            result.nodePresentation.activity={kind='FARMING',nodeId='N01',miniGameKind='MINING'}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            _UtilLogic.ElapsedSeconds=13;live:Poll('default')
            assert(c.ActivityRoot.Enable and c.ActivityLog.Text=='ui.auto.node.resolved' and #requests==0)
            live:ResetSession()
            assert(not c.ActivityRoot.Enable and live.DeferredNodeResult==nil and live.JobId=='')
            assert(not live:Poll('default') and #requests==0)
        ''')

    def test_hidden_scene_time_does_not_consume_reading_time(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',nodeResult('N01',1))
            _UtilLogic.ElapsedSeconds=11;view.ScreenRoot.Enable=false;live:Poll('default')
            _UtilLogic.ElapsedSeconds=40;view.ScreenRoot.Enable=true;live:Poll('default')
            assert(#shown==1 and live.DeferredNodeResult~=nil and #requests==0)
            _UtilLogic.ElapsedSeconds=41;live:Poll('default');assert(shown[2]=='result')
            _UtilLogic.ElapsedSeconds=44;live:Poll('default');assert(live.DeferredNodeResult==nil)
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
