"""Shared manual/auto display ordering and interruption recovery; explicit UI/transport doubles."""
import unittest
import live_auto_replay_ui_regression as replay_tests


class LiveAutoParityReview(unittest.TestCase):
    setUp = replay_tests.LiveReplayUIRegression.setUp
    prepare_node_presentation = replay_tests.LiveReplayUIRegression.prepare_node_presentation

    def test_prompt_retains_hp_food_status_and_cargo_until_the_visible_choice(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default')
            local label={Text='Rest',GetLocalizedText=function(self)return self.Text end}
            c.EventContinueButton.Entity={TextGUIRendererComponent=label}
            local result=nodeResult('N01',1)
            result.run.manual.playerPartyId='P01'
            result.run.manual.parties.P01={partyId='P01',nodeId='N01',hpPercent=90,supply=12,
                resourceDeltaSequence=3,memberHud={{statuses={{kind='REGEN'}}}},cargo={totalItems=2}}
            result.nodePresentation.partyBefore={partyId='P01',nodeId='N01',hpPercent=40,supply=20,
                resourceDeltaSequence=2,memberHud={{statuses={{kind='POISON'}}}},cargo={totalItems=0}}
            local encoded=_HttpService:JSONEncode(result)
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(view.Manual.parties.P01.hpPercent==40 and view.Manual.parties.P01.supply==20)
            assert(view.Manual.parties.P01.memberHud[1].statuses[1].kind=='POISON')
            assert(view.Manual.parties.P01.cargo.totalItems==0 and view.Run.version==4)
            _UtilLogic.ElapsedSeconds=11;live:Poll('default')
            -- 2026-10-16: the watched answer keeps its available look; only its taps are withheld.
            assert(label.Text=='✓ Rest' and c.EventContinueButton.Enable and #requests==0)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            assert(shown[2]=='result' and view.Manual.parties.P01.hpPercent==90)
            assert(view.Manual.parties.P01.supply==12 and view.Manual.parties.P01.resourceDeltaSequence==3)
            assert(view.Manual.parties.P01.memberHud[1].statuses[1].kind=='REGEN')
            assert(view.Manual.parties.P01.cargo.totalItems==2)
            assert(_HttpService:JSONEncode(result)==encoded,'display must not mutate accepted response')
            _UtilLogic.ElapsedSeconds=15;live:Poll('default')
            live:ApplyLiveResult('default','COMMAND:AUTO_LOAD',result)
            assert(#shown==2 and view.Manual.parties.P01.hpPercent==90)
        ''')

    def test_event_battle_does_not_show_post_combat_hp_during_the_story(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local result=nodeResult('N01',1)
            result.run.manual.parties.P01.hpPercent=5
            result.nodePresentation.partyBefore={partyId='P01',nodeId='N01',hpPercent=40}
            result.nodePresentation.partyAfter={partyId='P01',nodeId='N01',hpPercent=80}
            result.run.pendingBattleId='job:2';result.replay={winner='PARTY'};result.replayNodeId='N01'
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(view.Manual.parties.P01.hpPercent==40)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default')
            assert(view.Manual.parties.P01.hpPercent==80 and #routes==0)
            _UtilLogic.ElapsedSeconds=15;live:Poll('default')
            assert(routes[1].action=='START_MANUAL_REPLAY' and view.Manual.parties.P01.hpPercent==5)
        ''')

    def test_rival_movement_uses_shared_animation_once_and_only_disclosed_positions(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            view.Run.manual={playerPartyId='P01',parties={P01={nodeId='N01'},P02={nodeId='KNOWN_OLD'}}}
            local animated={};local c=live:GetContext('default')
            c.AnimateRivalMarkers=function(origins)
                if origins and next(origins) then table.insert(animated,origins) end end
            local result=nodeResult('N01',1);result.nodePresentation=nil
            result.run.manual.playerPartyId='P01'
            result.run.manual.parties.P02={nodeId='KNOWN_NEW'}
            result.run.manual.parties.P03={nodeId='NEWLY_DISCLOSED'}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(#animated==1 and animated[1].P02=='KNOWN_OLD')
            assert(animated[1].P03==nil and animated[1].P01==nil)
            live:ApplyLiveResult('default','COMMAND:AUTO_LOAD',result)
            assert(#animated==1 and #requests==0)
        ''')

    def test_ai_encounter_choice_is_visible_before_replay_or_next_node(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default')
            c.EncounterAttackButton={Enable=false,Entity={TextGUIRendererComponent={Text='Attack',
                GetLocalizedText=function(self)return self.Text end}}}
            view.Manual.parties.P01.pendingEncounter={kind='SQUAD',otherPartyId='P02'}
            local result=nodeResult('N01',1);result.nodePresentation=nil
            result.run.pendingBattleId='job:2';result.replay={winner='PARTY'}
            result.encounterChoice={sequence=2,action='ATTACK',otherPartyId='P02'}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(live.PresentationPhase=='ENCOUNTER_CHOICE' and #routes==0)
            assert(c.EncounterAttackButton.Entity.TextGUIRendererComponent.Text=='✓ Attack')
            assert(view.Manual.parties.P01.pendingEncounter.kind=='SQUAD')
            _UtilLogic.ElapsedSeconds=11.4;live:Poll('default');assert(#routes==0)
            _UtilLogic.ElapsedSeconds=11.5;live:Poll('default')
            assert(#routes==1 and routes[1].action=='START_MANUAL_REPLAY' and #requests==0)
            assert(c.EncounterAttackButton.Entity.TextGUIRendererComponent.Text=='Attack','mark restored after the hold')
            live:ApplyLiveResult('default','COMMAND:AUTO_LOAD',result)
            assert(#routes==1)
        ''')

    def test_orphaned_approach_enters_bounded_recovery_instead_of_waiting_forever(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default');local reset=0
            c.GetEncounterSceneReady=function()return false end
            c.SetEncounterSceneKey=function(key)assert(key=='');reset=reset+1 end
            view.Run.pendingBattleId=''
            view.Manual.parties.P01.pendingEncounter={kind='SQUAD',presentationMode='APPROACH_CHOICE'}
            live:Poll('default')
            _UtilLogic.ElapsedSeconds=22;live:Poll('default')
            assert(live.StepPaused and reset==1 and #requests==0)
            _UtilLogic.ElapsedSeconds=24;live:Poll('default')
            assert(#requests==0 and #observations==1)
            assert(live.DeferredAcknowledgement=='')
        ''')

    def test_failed_reward_route_restores_control_without_new_simulation_or_ack(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default');local result=nodeResult('N01',1)
            result.nodePresentation=nil
            result.activityRewardSummary={sourceActionId='job:input:2',sourceKind='MINING',outcome='GAIN'}
            c.DispatchImmediateRewardSummary=function()return true end
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            assert(live.PresentationPhase=='REWARD_OPENING')
            view.ScreenRoot.Enable=false;_UIScreenStateLogic.CurrentScreen='NODE'
            _UtilLogic.ElapsedSeconds=22;live:Poll('default')
            assert(live.DeferredNodeResult==nil and live.StepPaused)
            assert(#routes==1 and routes[1].action=='RESUME_MANUAL' and #requests==0)
            _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON';live:Resume('default')
            _UtilLogic.ElapsedSeconds=100;live:Poll('default');assert(#requests==0)
            live:RequestTakeover('default');_UtilLogic.ElapsedSeconds=102;live:Poll('default')
            assert(#requests==0 and #observations==1)
        ''')

    def test_load_failure_exposes_existing_exit_as_well_as_takeover_retry(self):
        # Load the production control renderer; the generic replay fixture stubs it for unrelated tests.
        from mlua_test_harness import create_harness
        h=create_harness();h.load_class('LiveAutoExplorationUILogic', {'Install','RenderControls','ScheduleRecovery','GetContext','RecoveryState','TrackLiveRequest','RecoveryPorts','ReleaseLiveWait'})

        for name in ('UIRequestWaitLogic','LiveAutoRequestRecoveryLogic'):h.load_class(name)
        h.lua.execute('''
            local live=_LiveAutoExplorationUILogic
            live.MapTakeoverButton=nil;live.CombatTakeoverButton=nil;live.JobId='job'
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON'}
            live._T={};local id='';live.CloseNodePresentation=function()end;live.RestoreAutomaticChoiceMarks=function()end
            _SupplyBlackoutOverlayLogic={CancelEscapeWait=function()end,CancelPredictedBlackout=function()end}
            local c={CloseButton={Entity={Enable=false}},StatusText={},SetPendingRequestId=function(v)id=v end,
                GetPendingRequestId=function()return id end,SetRequestPhase=function()end,SetRequestDeadline=function()end,
                GetLoadingTicket=function()return ''end,GetSessionActive=function()return true end}
            live:Install('default',c)
            _UtilLogic.ElapsedSeconds=10
            _ManualExplorationRequestViewPolicyLogic={FormatAutoRequestError=function(_,code)return code end}
            live:RenderControls();assert(not c.CloseButton.Entity.Enable)
            live:ScheduleRecovery('default','EPHEMERAL_RUN_NOT_AVAILABLE')
            assert(c.CloseButton.Entity.Enable and c.CloseButton.Enable)
            live.StepPaused=false;live:RenderControls();assert(not c.CloseButton.Entity.Enable)
            live.StepPaused=true;live.JobId='';live:RenderControls();assert(not c.CloseButton.Entity.Enable)
        ''')

    def test_missing_outcome_route_is_requested_once_then_releases_the_wait(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default');local result=nodeResult('N01',1)
            result.nodePresentation=nil
            result.activityRewardSummary={sourceActionId='job:input:2',sourceKind='RIVAL',outcome='LOSS'}
            c.DispatchImmediateRewardSummary=function()return true end
            c.HasPendingCombatOutcome=function()return true end
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            view.ScreenRoot.Enable=false;_UIScreenStateLogic.CurrentScreen='NODE'
            _UtilLogic.ElapsedSeconds=12;live:Poll('default');assert(#routes==1)
            _UtilLogic.ElapsedSeconds=20;live:Poll('default')
            assert(#routes==1 and live._T.rewardRoute==nil and live.DeferredNodeResult==nil and live.StepPaused)
            _UtilLogic.ElapsedSeconds=100;live:Poll('default');assert(#routes==1 and #requests==0)
        ''')

    def test_visible_reward_is_intentional_but_missing_return_has_a_deadline(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default');local result=nodeResult('N01',1)
            result.nodePresentation=nil
            result.activityRewardSummary={sourceActionId='job:input:2',sourceKind='MINING',outcome='GAIN'}
            c.DispatchImmediateRewardSummary=function()return true end
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result)
            _UIScreenStateLogic.CurrentScreen='REWARD_SUMMARY'
            _UtilLogic.ElapsedSeconds=11;live:Poll('default');assert(live.PresentationPhase=='REWARD')
            _UtilLogic.ElapsedSeconds=100;live:Poll('default');assert(#routes==0 and live.PresentationPhase=='REWARD')
            _UIScreenStateLogic.CurrentScreen='NODE';view.ScreenRoot.Enable=false
            _UtilLogic.ElapsedSeconds=101;live:Poll('default');assert(#routes==0)
            _UtilLogic.ElapsedSeconds=103;live:Poll('default')
            assert(#routes==1 and live._T.rewardRoute==nil and #requests==0)
        ''')

    def test_trap_then_site_applies_each_phase_resource_state_after_its_action(self):
        self.prepare_node_presentation()
        self.lua.execute('''
            local c=live:GetContext('default')
            c.ActivityLog={Text=''};c.TrapNotice={Enable=false};c.ClearPresentationTimers=function()end
            _ManualExplorationActivityPresenterLogic={
                ApplyGatheringSceneStart=function(_,a,v)v.activityRoot.Enable=true end,
                ApplyGatheringContinuation=function()end,PlayGatheringAction=function()end,
                BuildGatheringFrame=function()return {complete=true}end,ApplyGatheringFrame=function()end}
            local result=nodeResult('N01',1)
            result.run.manual.parties.P01.supply=30
            result.nodePresentation.activity={kind='FARMING',phase='TRAP'}
            result.nodePresentation.partyBefore={partyId='P01',nodeId='N01',supply=50}
            result.nodePresentation.gatheringPhases={
                {activity={kind='FARMING',phase='TRAP'},partyAfter={partyId='P01',nodeId='N01',supply=40}},
                {activity={kind='FARMING',phase='SITE'},partyAfter={partyId='P01',nodeId='N01',supply=30}}}
            live:ApplyLiveResult('default','COMMAND:AUTO_STEP',result);live:Poll('default')
            assert(view.Manual.parties.P01.supply==50)
            _UtilLogic.ElapsedSeconds=11;live:Poll('default');assert(view.Manual.parties.P01.supply==40)
            _UtilLogic.ElapsedSeconds=12;live:Poll('default');assert(view.Manual.parties.P01.supply==40)
            _UtilLogic.ElapsedSeconds=13;live:Poll('default');assert(view.Manual.parties.P01.supply==30)
            assert(#requests==0)
        ''')


class SharedEncounterInterruption(unittest.TestCase):
    def setUp(self):
        from mlua_test_harness import create_harness
        self.h=create_harness();self.lua=self.h.lua;self.lua.execute('_ExplorationResourceDeltaPresenterLogic = _ExplorationResourceDeltaPresenterLogic or {RebaseClock=function() end, ObserveClock=function() end, Observe=function() end, ResetSession=function() end}; _LiveAutoExplorationHandoffLogic = _LiveAutoExplorationHandoffLogic or {HasLiveJob=function() return false end, WatchInput=function() end, ShowWatchedChoice=function() end, IsPresentationHeld=function() return false end}')
        self.h.load_class('ManualExplorationEncounterScenePresenterLogic',
            {'Install','SupportTickSquadApproach','RenderSquadEncounter','SupportPreloadRivalAppearances'})
        self.lua.execute('''
            scene=_ManualExplorationEncounterScenePresenterLogic
            elapsed=0;timer=42;key='P02:APPROACH_CHOICE';ready=false;active=true;cleared=0;completed=0;started=0
            _TimerService={ClearTimer=function()cleared=cleared+1 end}
            _UtilLogic.ElapsedSeconds=10
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON'}
            c={ScreenRoot={Enable=true},EncounterRoot={Enable=false},
                GetSessionActive=function()return active end,
                GetEncounterSceneKey=function()return key end,SetEncounterSceneKey=function(v)key=v end,
                GetEncounterSceneTimerId=function()return timer end,SetEncounterSceneTimerId=function(v)timer=v end,
                GetEncounterSceneElapsed=function()return elapsed end,SetEncounterSceneElapsed=function(v)elapsed=v end,
                GetEncounterSceneReady=function()return ready end,SetEncounterSceneReady=function(v)ready=v end,
                SetEncounterChoiceButtonsVisible=function()end,GetRun=function()return {runId='job'}end}
            scene:Install('default',c)
            scene.SupportCompleteSquadApproach=function()completed=completed+1;ready=true end
            scene.StartSquadApproachScene=function()started=started+1;timer=43 end
            _ManualExplorationMapViewPolicyLogic={BuildEncounter=function()return {visible=true,
                encounter={otherPartyId='P02',presentationMode='APPROACH_CHOICE'}}end}
        ''')

    def test_hidden_scene_pauses_and_resumes_without_orphaning_the_timer(self):
        self.lua.execute('''
            c.ScreenRoot.Enable=false
            local previous=scene:SupportTickSquadApproach('default',{}, {approachDuration=2},key,{}, {},10)
            assert(previous==10 and elapsed==0 and timer==42 and cleared==0)
            _UtilLogic.ElapsedSeconds=100
            previous=scene:SupportTickSquadApproach('default',{}, {approachDuration=2},key,{}, {},previous)
            c.ScreenRoot.Enable=true;_UtilLogic.ElapsedSeconds=101
            previous=scene:SupportTickSquadApproach('default',{}, {approachDuration=2},key,{}, {},previous)
            assert(elapsed==1 and completed==0)
            _UtilLogic.ElapsedSeconds=102
            scene:SupportTickSquadApproach('default',{}, {approachDuration=2},key,{}, {},previous)
            assert(ready and completed==1)
            active=false;scene:SupportTickSquadApproach('default',{}, {},key,{}, {},102)
            assert(timer==0 and cleared==1)
        ''')

    def test_lost_timer_is_rebuilt_once_from_the_same_pending_encounter(self):
        self.lua.execute('''
            timer=0;scene:RenderSquadEncounter('default',{})
            assert(started==1 and timer==43)
            scene:RenderSquadEncounter('default',{});assert(started==1)
        ''')

    def test_help_overlay_pauses_even_when_the_map_root_stays_enabled(self):
        self.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='RULE_CODEX'
            _UtilLogic.ElapsedSeconds=20
            local previous=scene:SupportTickSquadApproach('default',{}, {approachDuration=2},key,{}, {},10)
            assert(previous==20 and elapsed==0 and timer==42 and cleared==0)
            _UIScreenStateLogic.CurrentScreen='MANUAL_DUNGEON';_UtilLogic.ElapsedSeconds=21
            scene:SupportTickSquadApproach('default',{}, {approachDuration=2},key,{}, {},previous)
            assert(elapsed==1 and completed==0)
        ''')

    def test_matching_preload_may_complete_while_hidden_but_stale_scene_is_rejected(self):
        self.lua.execute('''
            local callback=nil;local applied=0
            _AvatarAppearanceUILogic={GetSessionGeneration=function()return 1 end,
                PreloadAppearances=function(_,rows,done)callback=done end,Apply=function()applied=applied+1 end}
            local actor={Enable=false};c.ScreenRoot.Enable=false
            scene:SupportPreloadRivalAppearances('default',{actor},{{hair='a'}},key);callback()
            assert(applied==1 and actor.Enable)
            scene:SupportPreloadRivalAppearances('default',{actor},{{hair='a'}},key)
            key='OTHER';callback();assert(applied==1)
        ''')


if __name__=='__main__': unittest.main(verbosity=2)
