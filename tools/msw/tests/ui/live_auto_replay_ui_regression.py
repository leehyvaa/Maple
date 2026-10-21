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
        self.h=create_harness(); self.lua=self.h.lua;self.lua.execute('_ExplorationResourceDeltaPresenterLogic = _ExplorationResourceDeltaPresenterLogic or {RebaseClock=function() end, ObserveClock=function() end, Observe=function() end, ResetSession=function() end}; _LiveAutoExplorationHandoffLogic = _LiveAutoExplorationHandoffLogic or {HasLiveJob=function() return false end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}')
        self.h.load_class('SupportInquiryPolicyLogic')
        self.h.load_class('SupportDiagnosticLogic')
        self.h.load_class('LiveAutoExplorationUILogic')
        for name in ('UIRequestWaitLogic','AutoRequestRecoveryLogic','LiveAutoRequestRecoveryLogic'):self.h.load_class(name)
        self.h.load_class('MasterDataValueLogic')
        self.h.load_class('ManualExplorationMapViewPolicyLogic', {'CaptureBossObservation'})
        self.lua.execute('''
            live=_LiveAutoExplorationUILogic
            live._T={};live.JobId='job';live.PlayingBattleId='job:1'
            _UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            proofs={};observations={}
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)table.insert(proofs,{op=op,id=id,q=q})end}
            live.DeferredAcknowledgement='';live.StepPaused=false
            live.DeferredTakeover=false;live.RecoveryAttempts=0;live.RecoveryAt=0
            live.RenderControls=function()end
            _HiddenBossAltarPresenterLogic={Hide=function()end}
            -- Run-end presentation port (2026-10-18): plain endings route at once.
            runEnds={}
            _SupplyBlackoutOverlayLogic={CancelEscapeWait=function()end,CancelPredictedBlackout=function()end,PresentRunEnd=function(_,action,payload,hooks)
                table.insert(runEnds,{action=action,payload=payload,hooks=hooks});return false end}
            requests={};routes={};completions={}
            _UtilLogic.ElapsedSeconds=10
            _GameRequestBridgeExplorationLogic={RequestManualCommand=function(_,bridge,job,command,arg,version,id)
                table.insert(requests,{command=command,arg=arg,id=id}) end,
                RequestObserveLiveAuto=function(_,b,s,j,id)table.insert(observations,{job=j,id=id})end}
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON',Navigate=function(_,action,payload)
                table.insert(routes,{action=action,payload=payload}) end}
            _IllustratedLoadingLogic={Complete=function(_,mode,ticket,action,payload)
                table.insert(completions,{action=action,payload=payload});return true end}
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            _ManualExplorationRequestViewPolicyLogic={FormatAutoRequestError=function(_,code)return code end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw)return _HttpService:JSONDecode(raw) end}
            -- Shared presentation ports (2026-10-16): manual battle intro, pressed-choice motion, motion-tick timers.
            intros={};motions={};motionTimers={}
            Color=Color or function(r,g,b,a)return {r=r,g=g,b=b,a=a} end
            _BattleTransitionOverlayLogic={BeginIntro=function(_,source,hooks)
                table.insert(intros,{source=source,hooks=hooks});return true end}
            _UIMotionLogic={Play=function(_,entity,name)table.insert(motions,name)end,Cancel=function()end}
            _TimerService={SetTimerRepeat=function(_,fn)table.insert(motionTimers,fn);return #motionTimers end,
                ClearTimer=function(_,id)motionTimers[id]=false end}
            monsterChoices=0;monsterChoiceAvailable=false
            _ManualExplorationNodeFunctionChoicePresenterLogic={PresentAutomaticMonsterChoice=function()
                if not monsterChoiceAvailable then return false end
                monsterChoices=monsterChoices+1;return true end}
            -- The real motion timer fires between polls; run every live tick before each poll.
            local previousPollAt=10
            local poll=live.Poll
            live.Poll=function(self,key)
                local delta=math.max(0,_UtilLogic.ElapsedSeconds-previousPollAt);previousPollAt=_UtilLogic.ElapsedSeconds
                _UIRequestWaitLogic:Advance(delta);self:RecoveryState();_LiveAutoRequestRecoveryLogic:OnUpdate(delta)
                for _,fn in ipairs(motionTimers) do if fn then fn() end end
                return poll(self,key)
            end
            view={SessionActive=true,RequestPhase='COMMAND:AUTO_TAKEOVER',RequestTimeoutSeconds=12,ScreenRoot={Enable=false},
                Run={runId='job',version=3,pendingBattleId='job:1'},GetBridge=function()return {} end,
                StatusText={Text=''},PendingRequestId='request',RequestDeadline=20,
                Render=function()end}
            -- Install the explicit-closure context so LiveAuto methods read the fake view through it.
            live:Install('default', {
                GetLoadingTicket=function()return ''end,SetLoadingTicket=function()end,
                GetRequestPhase=function() return view.RequestPhase end,
                SetRequestPhase=function(value) view.RequestPhase=value end,
                GetRequestTimeoutSeconds=function() return view.RequestTimeoutSeconds end,
                GetPendingRequestId=function() return view.PendingRequestId end,
                SetPendingRequestId=function(value) view.PendingRequestId=value end,
                GetRequestDeadline=function() return view.RequestDeadline end,
                SetRequestDeadline=function(value) view.RequestDeadline=value end,
                GetRun=function() return view.Run end,
                GetManual=function() return view.Manual end,
                GetPlayerParty=function() return view.Manual and view.Manual.parties.P01 end,
                SetRun=function(value) view.Run=value end,
                SetManual=function(value) view.Manual=value end,
                GetSessionActive=function() return view.SessionActive end,
                SetSessionActive=function(value) view.SessionActive=value end,
                GetBridge=function() return view:GetBridge() end,
                GetMapWindow=function() return view.MapWindow end,
                ScreenRoot=view.ScreenRoot, StatusText=view.StatusText,
                Render=function() view:Render() end,
                ClearPollTimer=function() end,ClearPresentationTimers=function()end,
                SetRunInteractionEnabled=function() end,
                SetIsShowingEventResult=function()end,
                SetPendingEventRewardSummary=function()end,
                SetActiveActivity=function()end,
                SetActivityActorsEnabled=function()end,
                HideAltarPresentation=function()end,
                SetAltarInteractionEnabled=function()end,
                ApplyPartyActivityAppearances=function()end,
                StageCombatOutcome=function()end,
                StageRewardForReplay=function()return true end,
                HasPendingCombatOutcome=function()return false end,
                PresentPendingActivityIfNeeded=function() end,
            })
            function reply(ok,code,payload)
                return live:HandleResult('default','ManualCommand',{ok=ok,code=code,
                    clientActionId=view.PendingRequestId,payloadJson=_HttpService:JSONEncode(payload or {schemaVersion=1})})
            end
        ''')

    def prepare_exit_hold(self):
        self.lua.execute('''
            view.ScreenRoot.Enable=true;view.Run.pendingBattleId='';view.RequestPhase='COMMAND:AUTO_STEP'
            view.RequestDeadline=12;view.PendingRequestId='old-step';view.confirmOpen=false
            live.PlayingBattleId='';live:GetContext('default').GetAbandonConfirmOpen=function()return view.confirmOpen end
            _GameRequestBridgeExplorationLogic.RequestCancelAutoExploration=function(_,bridge,squad,job,id)
                table.insert(requests,{command='AUTO_EXIT',id=id}) end
        ''')

    def test_exit_after_lost_step_expires_old_owner_and_sends_cancel_once(self):
        self.prepare_exit_hold()
        self.lua.execute('''
            live:TrackLiveRequest('default','ManualCommand','AUTO_STEP')
            live:RequestExit('default');live:Poll('default');assert(#requests==0)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            assert(#requests==0 and view.RequestPhase=='RECOVERING' and live.StepPaused)
            assert(live:RecoveryState().jobs.job.id=='old-step')
            _UtilLogic.ElapsedSeconds=14;live:Poll('default');assert(#proofs==1 and #requests==0)
            -- Timeout is not evidence that cancellation is safe to send.
            live:RequestExit('default');live:RequestTakeover('default');assert(#requests==0)
        ''')

    def test_lost_exit_reply_releases_hold_and_reloads_before_any_step(self):
        self.prepare_exit_hold()
        self.lua.execute('''
            view.RequestPhase='IDLE';view.PendingRequestId='';view.RequestDeadline=0
            live:RequestExit('default');local id=view.PendingRequestId
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            assert(not live:IsPresentationHeld() and live.StepPaused and view.PendingRequestId=='')
            _UtilLogic.ElapsedSeconds=14;live:Poll('default')
            assert(#requests==1 and #proofs==1 and #observations==0)
            assert(live:HandleResult('default','CancelAuto',{ok=true,clientActionId=id}))
            assert(#routes==1 and routes[1].action=='OPEN_PRODUCT_HOME' and #requests==1)
        ''')

    def test_confirmation_pauses_presentation_but_not_transport_deadline(self):
        self.prepare_exit_hold()
        self.lua.execute('''
            live:TrackLiveRequest('default','ManualCommand','AUTO_STEP')
            view.confirmOpen=true;live:Poll('default')
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            assert(view.RequestPhase=='RECOVERING' and live.StepPaused and #requests==0)
            _UtilLogic.ElapsedSeconds=100;live:Poll('default');assert(#requests==0 and #proofs==1)
            view.confirmOpen=false;live:Poll('default');assert(#requests==0)
        ''')

    def test_exit_timeout_discards_held_step_until_authority_reload_succeeds(self):
        self.prepare_exit_hold()
        self.lua.execute('''
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            view.confirmOpen=true;live:Poll('default')
            assert(reply(true,'OK',{liveAuto=true,run={runId='job',version=4,pendingBattleId=''}}))
            assert(live._T.heldResult~=nil and view.Run.version==3)
            view.confirmOpen=false;live:RequestExit('default');local id=view.PendingRequestId
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            assert(live.StepPaused and live._T.heldResult==nil and view.Run.version==3 and #requests==1)
            _UtilLogic.ElapsedSeconds=14;live:Poll('default')
            assert(#proofs==1 and #observations==0)
            assert(live:HandleResult('default','CancelAuto',{ok=true,clientActionId=id}))
            assert(live.JobId=='' and #requests==1 and #routes==1)
        ''')

    def test_exit_timeout_discards_deferred_node_result_before_reload(self):
        self.prepare_exit_hold()
        self.lua.execute('''
            view.RequestPhase='IDLE'
            live.DeferredNodeResult={run={runId='job'}};live.PresentationPhase='EVENT'
            live:RequestExit('default')
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            assert(live.StepPaused and live.DeferredNodeResult==nil and live.PresentationPhase=='')
            _UtilLogic.ElapsedSeconds=14;live:Poll('default')
            assert(#requests==1 and #proofs==1 and #observations==0)
            _UtilLogic.ElapsedSeconds=100;live:Poll('default');assert(#requests==1)
        ''')

    def test_rejected_exit_still_applies_the_held_step(self):
        self.prepare_exit_hold()
        self.lua.execute('''
            _PresentationCopyCatalogLogic={Text=function(_,key)return key end}
            view.confirmOpen=true;live:Poll('default')
            assert(reply(true,'OK',{liveAuto=true,run={runId='job',version=4,pendingBattleId=''}}))
            view.confirmOpen=false;live:RequestExit('default')
            assert(live:HandleResult('default','CancelAuto',{ok=false,code='REFUSED',clientActionId=view.PendingRequestId}))
            assert(live._T.heldResult==nil and live.StepPaused and view.Run.version==3)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            assert(#observations==1 and #requests==1)
            live:HandleResult('default','LiveAutoState',{ok=true,clientActionId=observations[1].id,
                payloadJson=_HttpService:JSONEncode({liveAuto=true,run={runId='job',version=4,pendingBattleId=''}})})
            assert(view.Run.version==4 and not live.StepPaused and #requests==1)
        ''')

    def test_exit_recovery_blocks_replay_completion_and_direct_command_callbacks(self):
        self.prepare_exit_hold()
        self.lua.execute('''
            view.RequestPhase='IDLE';view.PendingRequestId='';view.RequestDeadline=0
            live:RequestExit('default')
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            live.PlayingBattleId='job:1';live:Resume('default')
            live:Send('default','AUTO_STEP','');live:Send('default','AUTO_TAKEOVER','')
            assert(#requests==1 and view.RequestPhase=='RECOVERING' and live.StepPaused)
            assert(live.DeferredAcknowledgement=='job:1' and live.DeferredTakeover)
            _UtilLogic.ElapsedSeconds=14;live:Poll('default');assert(#requests==1 and #proofs==1)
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

    def test_completed_boss_recording_starts_at_entrance_tick_without_live_rpc_or_chunk_wait(self):
        self.h.load_class('CombatReplayDirectorLogic', {'StartReplay', 'OnReplayTick', 'QueueLivePlaybackSpeed'})
        self.lua.execute('''
            local director=_CombatReplayDirectorLogic
            local finished=0;local emitted={}
            director.StopReplay=function()finished=finished+1 end
            director.PublishCue=function(_,cue)table.insert(emitted,cue.type)end
            _GameAudioPresentationLogic={}
            _CombatInspectionPresenterLogic={Flush=function()end}
            _ExpeditionPresentationRuleCatalogLogic={GetNumber=function()return 1 end,
                IsReplaySpeedSupported=function()return true end}
            _UIPresentationEventBusLogic.Replay=function()end
            _UserService={LocalPlayer={GetComponent=function()return {}end}}
            _GameRequestBridgeExplorationLogic.RequestSharedBossReplayReady=function()
                error('completed recording must not request manual live authority')end
            local replay={streamMode='LIVE',terminal=true,currentTick=120,stepSeconds=0.05,winner='PARTY',
                cues={{type='SPAWN',tick=120},{type='DAMAGE',tick=121},{type='END',tick=122}}}
            director:StartReplay(_HttpService:JSONEncode({replay=replay}))
            assert(director.CursorTick==120 and director._T.pendingLiveSpeed==nil)
            finished=0
            director:OnReplayTick();assert(finished==0 and #emitted==2)
            director:OnReplayTick();assert(finished==1 and emitted[3]=='END')
            assert(not director.WaitingForChunk)
        ''')

    def test_replay_completion_is_queued_until_takeover_request_finishes(self):
        self.lua.execute('''
            live:Resume('default')
            assert(#requests==0 and live.DeferredAcknowledgement=='job:1')
            view.RequestPhase='IDLE'
            live:Poll('default')
            assert(#requests==1 and requests[1].command=='AUTO_ACK_REPLAY')
        ''')

    def test_loss_feedback_finishes_before_ack_can_settle_or_transfer_the_run(self):
        self.lua.execute('''
            local pending=true;local c=live:GetContext('default')
            c.HasPendingCombatOutcome=function()return pending end
            view.RequestPhase='IDLE';view.ScreenRoot.Enable=true
            live:Resume('default')
            assert(live.DeferredAcknowledgement=='job:1' and #requests==0)
            live:Poll('default');assert(#requests==0)
            live:ApplyLiveResult('default','COMMAND:AUTO_LOAD',{liveAuto=true,
                run={runId='job',version=4,pendingBattleId='job:1'},replay={winner='MONSTER'}})
            assert(#requests==0)
            pending=false;live:Poll('default')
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
        self.prepare_exit_hold()
        self.lua.execute('''
            view.RequestPhase='IDLE';live.DeferredAcknowledgement='job:1'
            live:Send('default','AUTO_ACK_REPLAY','job:1');local id=view.PendingRequestId
            assert(reply(false,'SAVE_FAILED'));assert(live.DeferredAcknowledgement=='job:1')
            _UtilLogic.ElapsedSeconds=12;live:Poll('default');assert(#proofs==1 and #requests==1)
            _LiveAutoRequestRecoveryLogic:AccountProof(live:RecoveryState(),id,'RequestManualCommand',live:RecoveryPorts())
            _UtilLogic.ElapsedSeconds=14;live:Poll('default');assert(#observations==1 and #requests==1)
            live:HandleResult('default','LiveAutoState',{ok=true,clientActionId=observations[1].id,
                payloadJson=_HttpService:JSONEncode({liveAuto=true,run={runId='job',version=4,pendingBattleId=''}})})
            assert(live.DeferredAcknowledgement=='' and #routes==0 and #requests==1)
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
        self.prepare_exit_hold()
        self.lua.execute('''
            view.RequestPhase='IDLE';live:Send('default','AUTO_ACK_REPLAY','job:1')
            assert(reply(false,'SAVE_FAILED'))
            for i=1,20 do _UtilLogic.ElapsedSeconds=12+i*20;live:Poll('default');live:RequestTakeover('default')end
            -- An unknown proof is asked again at most every 30 s (~400 s here); the command itself is never resent.
            assert(#requests==1 and #proofs>=2 and #proofs<=14 and #observations==0 and live.StepPaused)
            assert(next(_UIRequestWaitLogic.Entries)==nil)
        ''')

    def test_invalid_success_payload_stops_automatic_steps(self):
        self.lua.execute('''
            assert(reply(true,'OK',{wrong=true}))
            assert(live.StepPaused and live:RecoveryState().jobs.job~=nil)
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

    def test_explicit_takeover_click_does_not_reset_uncertain_request_budget(self):
        self.lua.execute("view.RequestPhase='IDLE';live:Send('default','AUTO_TAKEOVER','');local id=view.PendingRequestId;reply(false,'SAVE_FAILED');_UtilLogic.ElapsedSeconds=12;live:Poll('default');for i=1,20 do live:RequestTakeover('default');_UtilLogic.ElapsedSeconds=20+i*20;live:Poll('default')end;assert(#requests==1 and #proofs>=2 and #proofs<=15 and #observations==0 and live:RecoveryState().jobs.job.id==id)")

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
            _ManualExplorationPresentationCatalogLogic={GetSharedWalkReturnSeconds=function()return 1 end,
                GetSharedMotionTickSeconds=function()return 1/30 end,GetNumber=function()return 1 end}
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
            -- 2026-10-16: watched answers look available; their taps are withheld by WatchInput.
            assert(shown[1]=='prompt' and c.EventContinueButton.Enable and c.EventPassButton.Enable)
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
            -- The settled ending first offers the shared run-end presentation (escape/rout), same payload.
            assert(#runEnds==1 and runEnds[1].action=='SHOW_AUTO_SETTLEMENT' and runEnds[1].payload==routes[1].payload)
            assert(type(runEnds[1].hooks.route)=='function' and type(runEnds[1].hooks.covered)=='function')
        ''')

    def test_takeover_during_event_waits_for_presentation(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',nodeResult('N01',1))
            live:Send('default','AUTO_TAKEOVER','')
            assert(live.DeferredTakeover and #requests==0)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            _UtilLogic.ElapsedSeconds=15;live:Poll('default');live:Poll('default')
            assert(#requests==1 and requests[1].command=='AUTO_TAKEOVER')
        ''')

    def test_defeat_pushback_does_not_walk_before_the_battle_replay(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local result=nodeResult('N02',1);result.nodePresentation=nil
            result.run.pendingBattleId='job:2';result.replay={winner='MONSTER'};result.replayNodeId='N01'
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(#moved==0 and live.DeferredNodeResult==nil)
            assert(#routes==1 and routes[1].action=='START_MANUAL_REPLAY')
            assert(#requests==0 and live.PlayingBattleId=='job:2')
        ''')

    def test_arrival_at_winning_battle_node_walks_before_replay(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local result=nodeResult('N02',1);result.nodePresentation=nil
            result.run.pendingBattleId='job:2';result.replay={winner='PARTY'};result.replayNodeId='N02'
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(#moved==1 and #routes==0)
            _UtilLogic.ElapsedSeconds=11.2;live:Poll('default')
            assert(#moved==1 and #routes==1 and routes[1].action=='START_MANUAL_REPLAY')
        ''')

    def test_combined_event_and_battle_loot_is_staged_once_after_replay(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default');local staged={};local outcomes=0
            c.StageCombatOutcome=function(key,plan,result)
                assert(key=='default' and plan.action=='REPLAY');outcomes=outcomes+1
            end
            c.StageRewardForReplay=function(summary,id)
                assert(summary.sourceActionId==id);table.insert(staged,summary);return true
            end
            c.DispatchImmediateRewardSummary=function()error('loot must follow battle')end
            local result=nodeResult('N01',1)
            result.run.pendingBattleId='job:2';result.replay={winner='PARTY'};result.replayNodeId='N01'
            result.nodePresentation.rewardSummary={sourceActionId='job:node:1'}
            result.replayRewardSummary={sourceActionId='job:battle:2',version=4}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            _UtilLogic.ElapsedSeconds=15;live:Poll('default')
            assert(#routes==1 and routes[1].action=='START_MANUAL_REPLAY')
            assert(#staged==1 and staged[1].autoContinueSeconds==3 and outcomes==1)
            assert(result.replayRewardSummary.autoContinueSeconds==nil)
            live:ApplyLiveResult('default','COMMAND:AUTO_LOAD',result)
            assert(#routes==1 and #staged==1)
            result.run.version=5;result.replayRewardSummary.version=5
            live:ApplyLiveResult('default','COMMAND:AUTO_TAKEOVER',result)
            assert(#routes==1 and #staged==2 and staged[2].version==5 and outcomes==1)
            result.run.pendingBattleId='';result.replay=nil
            live:ApplyLiveResult('default','COMMAND:AUTO_ACK_REPLAY',result)
            assert(live.DeferredNodeResult==nil and #staged==2)
        ''')

    def test_event_relocation_shows_the_original_node_story_before_final_map(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local result=nodeResult('N02',1);result.nodePresentation.activity.nodeId='N01'
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(#moved==0 and shown[1]=='prompt' and #routes==0)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default');assert(shown[2]=='result')
            _UtilLogic.ElapsedSeconds=15;live:Poll('default')
            assert(live.DeferredNodeResult==nil and view.Manual.parties.P01.nodeId=='N02')
        ''')

    def test_shared_encounter_approach_and_visible_choices_finish_before_next_ai_step(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default');local ready=false
            c.GetEncounterSceneReady=function()return ready end
            view.Run.pendingBattleId=''
            view.Manual.parties.P01.pendingEncounter={kind='SQUAD',presentationMode='APPROACH_CHOICE'}
            live:Poll('default');assert(#requests==0)
            _UtilLogic.ElapsedSeconds=20;live:Poll('default');assert(#requests==0)
            ready=true;live:Poll('default');assert(#requests==0)
            _UtilLogic.ElapsedSeconds=21;view.ScreenRoot.Enable=false;live:Poll('default')
            _UtilLogic.ElapsedSeconds=40;view.ScreenRoot.Enable=true;live:Poll('default');assert(#requests==0)
            _UtilLogic.ElapsedSeconds=41.9;live:Poll('default');assert(#requests==0)
            _UtilLogic.ElapsedSeconds=42;live:Poll('default')
            assert(#requests==1 and requests[1].command=='AUTO_STEP')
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
                ApplyGatheringFrame=function()end,PlayGatheringAction=function()end}
            local result=nodeResult('N01',1)
            result.nodePresentation.activity={kind='FARMING',nodeId='N01',miniGameKind='MINING'}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            _UtilLogic.ElapsedSeconds=13;live:Poll('default')
            _UtilLogic.ElapsedSeconds=14;live:Poll('default')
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

    def test_delayed_event_poll_still_gives_time_to_read_the_result(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',nodeResult('N01',1))
            _UtilLogic.ElapsedSeconds=30;live:Poll('default')
            assert(shown[2]=='result' and live.DeferredNodeResult~=nil and #requests==0)
            _UtilLogic.ElapsedSeconds=32.9;live:Poll('default')
            assert(live.DeferredNodeResult~=nil and #requests==0)
            _UtilLogic.ElapsedSeconds=33;live:Poll('default')
            assert(live.DeferredNodeResult==nil)
        ''')

    def test_loot_precedes_terminal_route_and_resume_does_not_ack_old_replay(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local result=nodeResult('N01',1)
            result.autoSettled=true;result.settlementPayloadJson='settled'
            result.nodePresentation.rewardSummary={schemaVersion=2,sourceActionId='job:node:1',
                runId='job',version=4,sourceKind='EVENT',rows={{kind='RESOURCE_ITEM',resourceId='low_mana_stone',quantity=1}}}
            loot={}
            live:GetContext('default').DispatchImmediateRewardSummary=function(summary,owned)
                assert(summary.sourceActionId==owned)
                table.insert(loot,summary)
                _UIScreenStateLogic:Navigate('OPEN_REWARD_SUMMARY','loot');return true end
            live.PlayingBattleId='old-battle'
            live.DeferredAcknowledgement='old-battle'
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            _UtilLogic.ElapsedSeconds=15;live:Poll('default')
            assert(#loot==1 and loot[1].autoContinueSeconds==3)
            assert(result.nodePresentation.rewardSummary.autoContinueSeconds==nil)
            assert(live.PresentationPhase=='REWARD_OPENING' and #routes==1)
            live:Poll('default');assert(live.DeferredNodeResult~=nil and #requests==0)
            view.ScreenRoot.Enable=false;_UIScreenStateLogic.CurrentScreen='REWARD_SUMMARY'
            live:Poll('default');assert(live.PresentationPhase=='REWARD')
            _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON';live:Resume('default')
            assert(#requests==0 and live.PlayingBattleId=='')
            live:Poll('default')
            assert(#routes==2 and routes[2].action=='SHOW_AUTO_SETTLEMENT')
            assert(#loot==1 and live.JobId=='')
        ''')

    def test_actual_reward_update_pauses_hidden_countdown_and_uses_confirm_path(self):
        self.h.load_class('RewardSummaryUILogic', {'OnUpdate', 'Confirm'})
        self.lua.execute('''
            local reward=_RewardSummaryUILogic
            reward._T={AutomaticConfirmationRemaining=3};reward.CurrentSummary={runId='job'}
            reward.ScreenRoot={Enable=true};reward.ConfirmButton={Enable=true}
            reward.CloseView=function(self) self.ScreenRoot.Enable=false end
            reward.PresentationMode='IMMEDIATE_REWARD'
            _UIScreenStateLogic.CurrentScreen='REWARD_SUMMARY'
            reward:OnUpdate(1);assert(reward._T.AutomaticConfirmationRemaining==2)
            _UIScreenStateLogic.CurrentScreen='RULE_CODEX';reward:OnUpdate(100)
            assert(reward._T.AutomaticConfirmationRemaining==2 and #routes==0)
            _UIScreenStateLogic.CurrentScreen='REWARD_SUMMARY';reward:OnUpdate(2)
            assert(reward.CurrentSummary==nil and not reward.ScreenRoot.Enable)
            assert(#routes==1 and routes[1].action=='RESUME_MANUAL')
            reward:OnUpdate(10);assert(#routes==1)
        ''')

    def test_retreat_loss_waits_for_shared_map_feedback_and_does_not_reopen_old_loot(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default');local pending=true;local presented=0
            c.HasPendingCombatOutcome=function()return pending end
            c.DispatchImmediateRewardSummary=function(summary)
                assert(summary.outcome=='LOSS');presented=presented+1;return true end
            live.PresentedNodeSequence=1;live.PresentedRewardActions['job:node:1']=true
            local result=nodeResult('N01',1)
            result.nodePresentation.rewardSummary={sourceActionId='job:node:1'}
            result.activityRewardSummary={sourceActionId='job:input:2',sourceKind='RIVAL',outcome='LOSS'}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(live.PresentationPhase=='OUTCOME' and presented==1)
            live:Poll('default');assert(#requests==0 and live.DeferredNodeResult~=nil)
            pending=false;live:Poll('default')
            assert(live.DeferredNodeResult==nil and presented==1)
            result.activityRewardSummary=nil
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(live.DeferredNodeResult==nil and presented==1)
        ''')

    def test_shared_replay_handoff_retains_automatic_confirmation_after_takeover_version_changes(self):
        self.h.load_class('ManualRewardSummaryDomainLogic', {'ValidateSummaryContract'})
        self.h.load_class('ManualProgressionCargoSupportLogic', {'GetOrderedResourceIds'})
        self.h.load_class('ManualRewardSummaryHandoffLogic', {'StageForReplay', 'PresentStaged'})
        self.h.load_class('RewardSummaryUILogic', {'DecodeAndValidate'})
        self.lua.execute('''
            local c=live:GetContext('default');view.SessionActive=true;view.RequestPhase='IDLE'
            _ManualExplorationMapGraphPresenterLogic={GetContext=function()return c end}
            c.StageRewardForReplay=function(summary,id)return _ManualRewardSummaryHandoffLogic:StageForReplay(summary,id)end
            local result={liveAuto=true,run={runId='job',version=4,pendingBattleId='job:2'},
                replay={winner='PARTY'},replayRewardSummary={schemaVersion=2,runId='job',version=4,
                    sourceActionId='job:battle:2',sourceKind='MONSTER',rows={{kind='RESOURCE_ITEM',resourceId='low_mana_stone',quantity=2}}}}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(_ManualRewardSummaryHandoffLogic.PendingSummary.version==4)
            result.run.version=5;result.replayRewardSummary.version=5;result.takeoverRequested=true
            live:ApplyLiveResult('default','COMMAND:AUTO_TAKEOVER',result)
            assert(#routes==1 and _ManualRewardSummaryHandoffLogic.PendingSummary.version==5)
            assert(_ManualRewardSummaryHandoffLogic.PendingSummary.autoContinueSeconds==3)
            -- 2026-10-16: like a manual regular battle, the auto replay returns to the map without the item popup.
            assert(_ManualRewardSummaryHandoffLogic:PresentStaged())
            assert(#routes==2 and routes[2].action=='RESUME_MANUAL')
            assert(_ManualRewardSummaryHandoffLogic.PendingSummary==nil)
        ''')

    def test_monster_battle_shows_marked_find_popup_and_manual_intro_before_replay(self):
        # 2026-10-16: auto follows the manual flow; the find popup's 싸운다 is marked, then the intro covers it.
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default');monsterChoiceAvailable=true;local closed=0
            local function button(text)
                local label={Text=text,FontColor={r=1,g=1,b=1,a=1},GetLocalizedText=function(self)return self.Text end}
                return {Enable=false,Entity={Enable=true,EnabledInHierarchy=true,TextGUIRendererComponent=label}}
            end
            local yes,no=button('Fight'),button('Leave');local root={Enable=true}
            c.GetNodeFunctionChoiceYesButton=function()return yes end
            c.GetNodeFunctionChoiceNoButton=function()return no end
            c.GetNodeFunctionChoiceRoot=function()return root end
            c.SetNodeFunctionChoiceOpen=function(v)if not v then closed=closed+1 end end
            c.ResetTransientPresentation=function()end
            local result=nodeResult('N01',1);result.nodePresentation=nil
            result.run.pendingBattleId='job:2';result.replay={winner='PARTY',presentationKind='MONSTER'};result.replayNodeId='N01'
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(live.PresentationPhase=='BATTLE_APPROACH' and #routes==0 and #intros==0 and monsterChoices==1)
            assert(yes.Entity.TextGUIRendererComponent.Text=='✓ Fight' and motions[1]=='PRESS')
            assert(no.Entity.TextGUIRendererComponent.FontColor.a<1 and #requests==0)
            _UtilLogic.ElapsedSeconds=11.4;live:Poll('default');assert(#routes==0)
            _UtilLogic.ElapsedSeconds=11.5;live:Poll('default')
            assert(#intros==1 and intros[1].source=='MONSTER' and monsterChoices==1)
            assert(#routes==1 and routes[1].action=='START_MANUAL_REPLAY' and live.PlayingBattleId=='job:2')
            assert(yes.Entity.TextGUIRendererComponent.Text=='✓ Fight','mark stays under the intro')
            assert(intros[1].hooks.pending())
            intros[1].hooks.covered()
            assert(not root.Enable and closed==1 and not c.ScreenRoot.Enable)
            assert(yes.Entity.TextGUIRendererComponent.Text=='Fight' and no.Entity.TextGUIRendererComponent.FontColor.a==1)
            live:ApplyLiveResult('default','COMMAND:AUTO_LOAD',result)
            assert(#routes==1 and monsterChoices==1 and #intros==1)
        ''')

    def test_boss_and_rival_battles_skip_the_find_popup(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            monsterChoiceAvailable=true
            local result=nodeResult('N01',1);result.nodePresentation=nil
            result.run.pendingBattleId='job:3';result.replay={winner='PARTY',presentationKind='BOSS'};result.replayNodeId='N01'
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(monsterChoices==0 and #intros==0 and routes[1].action=='START_MANUAL_REPLAY')
            live.PlayingBattleId=''
            result.run.pendingBattleId='job:4';result.replay={winner='PARTY',presentationKind='RIVAL'}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(monsterChoices==0 and #intros==1 and intros[1].source=='RIVAL_ATTACK' and #routes==2)
        ''')

    def test_gathering_continuation_uses_shared_site_transition_without_repeating_trap(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default')
            c.ActivityLog={Text=''};c.TrapNotice={Enable=false};c.ClearPresentationTimers=function()end
            starts=0;continues=0;swings=0;frames=0
            _ManualExplorationActivityPresenterLogic={
                ApplyGatheringSceneStart=function(_,a,v)starts=starts+1;v.activityRoot.Enable=true end,
                ApplyGatheringContinuation=function(_,a,v)assert(a.phase=='SITE');continues=continues+1 end,
                PlayGatheringAction=function()swings=swings+1 end,
                BuildGatheringFrame=function()return {complete=true,completeText='complete'}end,
                ApplyGatheringFrame=function()frames=frames+1 end}
            local result=nodeResult('N01',1)
            result.nodePresentation.activity={kind='FARMING',phase='TRAP'}
            result.nodePresentation.gatheringPhases={{activity={kind='FARMING',phase='TRAP'}},
                {activity={kind='FARMING',phase='SITE'}}}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            live:Poll('default');assert(swings==1 and #requests==0)
            _UtilLogic.ElapsedSeconds=11;live:Poll('default')
            assert(continues==1 and frames==1 and starts==1 and swings==1)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default');assert(swings==2 and #requests==0)
            _UtilLogic.ElapsedSeconds=13;live:Poll('default')
            assert(live.DeferredNodeResult==nil and frames==1 and starts==1)
        ''')


class LiveAutoSharedInputBoundary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness();cls.lua=cls.h.lua;cls.lua.execute('_ExplorationResourceDeltaPresenterLogic = _ExplorationResourceDeltaPresenterLogic or {RebaseClock=function() end, ObserveClock=function() end, Observe=function() end, ResetSession=function() end}; _LiveAutoExplorationHandoffLogic = _LiveAutoExplorationHandoffLogic or {HasLiveJob=function() return false end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}')
        cls.h.load_class('ManualExplorationUILogic', {'SendCommand','ChooseSquadEncounter','SetEncounterChoiceButtonsVisible'})
        cls.h.load_class('LiveAutoExplorationHandoffLogic', {'HasLiveJob'})

    def setUp(self):
        self.lua.execute('''
            _LiveAutoExplorationUILogic={JobId='job', WatchInput=function() end, IsExitRequested=function() return false end}
            _LaunchFeatureGateLogic={IsMakerOnlyVisible=function()return true end}
            manual=_ManualExplorationUILogic
            manual.EncounterAttackButton={Enable=true,Entity={Enable=true}}
            manual.EncounterCooperateButton={Enable=true,Entity={Enable=true}}
            manual.EncounterRetreatButton={Enable=true,Entity={Enable=true}}
            manual.EncounterRoot={Enable=true};manual.RequestPhase='IDLE';manual.ActivityRoot={Enable=true}
        ''')

    def test_auto_choices_remain_visible_but_only_manual_handoff_enables_them(self):
        self.lua.execute('''
            manual:SetEncounterChoiceButtonsVisible(true,true)
            for _,b in ipairs({manual.EncounterAttackButton,manual.EncounterCooperateButton,manual.EncounterRetreatButton})do
                assert(b.Entity.Enable and b.Enable)  -- available look while watched (2026-10-16)
            end
            _LiveAutoExplorationUILogic.JobId=''
            manual:SetEncounterChoiceButtonsVisible(true,false)
            assert(manual.EncounterAttackButton.Enable and manual.EncounterCooperateButton.Enable)
            assert(not manual.EncounterRetreatButton.Enable and manual.EncounterRetreatButton.Entity.Enable)
        ''')

    def test_auto_manual_clicks_and_direct_commands_do_not_mutate_scene_or_dispatch(self):
        self.lua.execute('''
            manual:ChooseSquadEncounter('ATTACK')
            manual:SendCommand('WAIT','')
            assert(manual.EncounterRoot.Enable and manual.ActivityRoot.Enable and manual.RequestPhase=='IDLE')
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
