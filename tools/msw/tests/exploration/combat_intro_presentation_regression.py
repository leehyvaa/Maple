"""Replay startup gating, authoritative emphasis and bounded presentation lifetimes."""
import sys
import re
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class IntroRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('CombatReplayDirectorLogic', {'BuildIntro','ContinueStartupAfterReady','BeginReplayAfterIntro','OnUpdate','ScheduleTick','SetSpeed','SetPaused','StopReplay'})
        self.h.load_class('PlacementCombatPresenterLogic', {'BeginIntro','EndIntro'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', {'ResetHitTint'})
        self.lua = self.h.lua
        self.lua.execute('''
            function isvalid(e) return type(e)=='table' end
            Color=setmetatable({white={a=1}}, {__call=function(_,r,g,b,a) return {r=r,g=g,b=b,a=a} end})
            _HttpService={JSONEncode=function(_,x) return x end}
            events={}; ticks=0; schedules=0
            _UIPresentationEventBusLogic={Replay=function(_,a,p) table.insert(events,{action=a,payload=p}) end}
            _TimerService={SetTimerRepeat=function() schedules=schedules+1 return schedules end,ClearTimer=function() end}
            _ExpeditionPresentationRuleCatalogLogic={IsReplaySpeedSupported=function(_,s) return s==1 or s==2 or s==4 end}
            _MonsterNodeCombatFSMLogic={Stop=function() end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            d=_CombatReplayDirectorLogic; d.Speed=1; d.ReplayStepSeconds=0.1
            d.ReplayData={cues={{type='SPAWN',boss=true,displayName='Boss'},{type='DAMAGE',tick=1}}}
            function d:PublishCue(c) ticks=ticks+1 end
            p=_PlacementCombatPresenterLogic; p.Active=true; p.Units={}
            guide={TextGUIRendererComponent={}}
            function p:Find() return guide end
        ''')

    def test_kind_and_surprise_follow_server_metadata(self):
        self.lua.execute('''
            assert(d:BuildIntro({cues={}}).seconds==0.3)
            assert(d:BuildIntro({cues={},ambushNodeId='N1'}).seconds==0.3)
            assert(d:BuildIntro({cues={},ambushByPlayer=true}).seconds==0.85)
            assert(d:BuildIntro({cues={},ambushAgainstPlayer=true}).seconds==0.85)
            local i=d:BuildIntro(d.ReplayData)
            assert(i.boss and i.bossName=='Boss' and i.seconds==0.9)
        ''')

    def test_readiness_pause_speed_and_duplicate_ready(self):
        self.lua.execute('''
            d:SetSpeed(4); d:SetPaused(false); assert(schedules==0)
            d:ContinueStartupAfterReady(); d:ContinueStartupAfterReady()
            assert(ticks==1 and #events==1 and schedules==0)
            d:SetSpeed(2); assert(schedules==0)
            d:SetPaused(true); d:OnUpdate(99); assert(d.IntroActive)
            d:SetPaused(false); d:OnUpdate(0.49); assert(d.IntroActive and schedules==0)
            d:OnUpdate(0.02); assert(not d.IntroActive and schedules==1 and events[2].action=='INTRO_END')
            d:BeginReplayAfterIntro(); assert(schedules==1)
        ''')

    def test_stop_cancels_intro_without_restarting(self):
        self.lua.execute('''
            d:ContinueStartupAfterReady(); d:StopReplay(); d:OnUpdate(20)
            assert(d.ReplayData==nil and not d.IntroActive and not d.StartupReady and schedules==0)
            assert(events[2].action=='INTRO_END')
        ''')

    def test_native_spawn_yield_cannot_start_clock_or_restore_old_intro(self):
        self.lua.execute('''
            function d:PublishCue(c)
                d:SetSpeed(4); assert(schedules==0)
                d:StopReplay()
            end
            d:ContinueStartupAfterReady()
            assert(d.ReplayData==nil and not d.IntroActive and schedules==0 and #events==0)
        ''')

    def test_board_message_and_tint_restore_once(self):
        self.lua.execute('''
            local boss={boss=true,avatar=false,entity={SpriteGUIRendererComponent={Color=Color.white}}}
            p.Units.b=boss
            p:BeginIntro({boss=true,bossName='Boss',ambushByPlayer=true})
            assert(string.find(guide.TextGUIRendererComponent.Text,'Boss',1,true))
            assert(string.find(guide.TextGUIRendererComponent.Text,'surprise',1,true))
            assert(boss.entity.SpriteGUIRendererComponent.Color.g==0.75)
            local before=guide.TextGUIRendererComponent.Text
            p:BeginIntro({ambushAgainstPlayer=true}); assert(guide.TextGUIRendererComponent.Text==before)
            p:EndIntro(); p:EndIntro(); assert(not p.IntroVisible and boss.entity.SpriteGUIRendererComponent.Color==Color.white)
        ''')

class ReplayVersionRegression(unittest.TestCase):
    def test_owned_command_response_keeps_prepared_stage_until_replay_starts(self):
        h = create_harness()
        # The battle intro overlay is idle in these fixtures (2026-10-13).
        h.lua.execute("_BattleTransitionOverlayLogic={IsIntroActive=function() return false end,Abort=function() end,HideResult=function() end}")
        h.load_class('ManualExplorationMapGraphRequestPresenterLogic', {
            'Install', 'GetContext', 'SupportPresentCommandResult', 'SupportStageRewardSummary',
            'SupportReleasePendingCommand', 'SupportPresentCommandBranch'})
        h.load_class('ManualExplorationRequestViewPolicyLogic', {'PlanCommandPresentation', 'GetPendingCommand'})
        h.load_class('ExpeditionPresentationSinkLogic', {'RegisterHandlers', 'ReleaseCombatPresentation'})
        h.lua.execute('''
            local p=_ManualExplorationMapGraphRequestPresenterLogic
            local phase='COMMAND:START_COMBAT'
            local releaseCalls,mapResets,navigations,invalidations=0,0,0,0
            local stage={enabled=true,preparing=true,background='forest',generation=12}
            _HttpService={JSONEncode=function(_,v) return v end}
            _ManualCombatOutcomePresenterLogic={StageCommand=function() end}
            _ManualRewardSummaryHandoffLogic={StageForReplay=function() end}
            _ExpeditionPresentationSinkLogic:RegisterHandlers({releaseCombatPresentation=function()
                releaseCalls=releaseCalls+1
                stage.enabled=false;stage.preparing=false;stage.background='blue'
                stage.generation=stage.generation+1
            end})
            local temp={}
            local c={GetTemp=function()return temp end,GetRequestPhase=function() return phase end,GetActiveActivity=function() return nil end,
                GetPlayerParty=function() return {} end,ResetTransientPresentation=function() mapResets=mapResets+1 end,
                ScreenRoot={Enable=false},SetPendingRivalOrigins=function() end,
                SetRequestPhase=function(v) phase=v end,SetPendingRequestId=function() end,
                SetRequestDeadline=function() end,GetBridge=function() return {InvalidateSnapshotCache=function()
                    invalidations=invalidations+1 end} end}
            p:Install('default',c)
            local incoming={replay={preparation=false,cues={{type='DAMAGE'}}},rewardSummary={}}
            _UIScreenStateLogic={Navigate=function(_,action,payload)
                navigations=navigations+1
                assert(action=='START_MANUAL_REPLAY' and payload==incoming)
                assert(stage.enabled and stage.preparing and stage.background=='forest',
                    'owned START_COMBAT response tore down the prepared screen before Navigate')
                assert(phase=='IDLE','request ownership must be released before replay')
            end}
            p:SupportPresentCommandResult('default',incoming,incoming)
            assert(releaseCalls==0 and navigations==1 and mapResets==1 and invalidations==1)
            assert(stage.generation==12,'no preparation teardown/rebuild before replay')
            -- Real exits still clear combat; a later settlement must not inherit this board.
            _ManualExplorationRequestViewPolicyLogic.PlanCommandPresentation=function()
                return {action='SETTLEMENT',clearPendingCommand=true} end
            function p:SupportPresentCommandBranch() return true end
            p:SupportPresentCommandResult('default',{},'{}')
            assert(releaseCalls==1 and not stage.enabled and not stage.preparing)
        ''')

    def test_prepared_presenter_releases_jobs_without_rebuilding_board(self):
        h = create_harness()
        # The battle intro overlay is idle in these fixtures (2026-10-13).
        h.lua.execute("_BattleTransitionOverlayLogic={IsIntroActive=function() return false end,Abort=function() end,HideResult=function() end}")
        h.load_class('PlacementCombatPresenterLogic', {'Stop', 'ResetReplayState', 'BeginWithCompletion', 'BuildPresenterContext'})
        h.load_class('PlacementCombatEffectsPresenterLogic', {'GetContext', 'ClearImpactEffects'})
        h.lua.execute('''
            local p=_PlacementCombatPresenterLogic
            _PlacementCombatEffectsPresenterLogic.InstalledContexts={default=p:BuildPresenterContext()}
            p.OutcomePanel=nil
            local themeResets,boardBuilds,bindings,cleared=0,0,0,0
            function p:Find() return nil end
            function p:EndIntro() end
            function p:RefreshPlacementHighlights() end
            function p:PrepareBoardGraphics() boardBuilds=boardBuilds+1 end
            function p:PrepareDrops() end
            function p:GetContext() return {SetReplayComplete=function() end,
                BindPlacementBoard=function() bindings=bindings+1 end,GetPlacementAvatar=function() return nil end} end
            _GameAudioPresentationLogic={EndCombat=function() end,BeginCombat=function() end}
            _DungeonThemePresentationLogic={Reset=function() themeResets=themeResets+1 end,ApplyCombat=function() end}
            _CombatInspectionPresenterLogic={Stop=function() end,Begin=function() end}
            _PlacementCombatDragLogic={Reset=function() end}
            _UIPresentationWidgetMotionLogic={Cancel=function() end}
            _DamageNumberPresenterLogic={CancelParent=function() end}
            _UIFloatingIconFxLogic={CancelOwner=function() end}
            _TimerService={ClearTimer=function() cleared=cleared+1 end}
            _PartyStatusHudSinkLogic={BeginLiveAnalysis=function() end,EndLiveAnalysis=function() end}
            p.Preparing=true;p.PreparedSessionKey='default';p.Timers={7};p.Units={}
            local generation=p.Generation
            p:BeginWithCompletion('default',{},function() end)
            assert(themeResets==0 and boardBuilds==0 and bindings==0,'prepared board must stay installed')
            assert(cleared==1 and p.Generation==generation+1 and p.Active and not p.Preparing)
            assert(p.CompletionCallback~=nil and next(p.Timers)==nil,'old callbacks cleared; new completion retained')
            p:Stop();assert(themeResets==1 and not p.Active,'leaving combat still restores theme')
            p.Preparing=true;p.PreparedSessionKey='other'
            p:BeginWithCompletion('default',{},nil)
            assert(themeResets==2 and boardBuilds==1 and bindings==1,'another session rebuilds the stage')
        ''')

    def test_preparation_handoff_does_not_reopen_base_or_combat_background(self):
        h = create_harness()
        # The battle intro overlay is idle in these fixtures (2026-10-13).
        h.lua.execute("_BattleTransitionOverlayLogic={IsIntroActive=function() return false end,Abort=function() end,HideResult=function() end}")
        h.load_class('UIScreenCoordinatorLogic', {'SupportRegisterReplayActionHandlers', 'InstallExplorationPresentationPorts'})
        h.load_class('ExpeditionPresentationUILogic', {'RegisterManualRecoveryPort'})
        h.load_class('RewardSummaryUILogic', {'RegisterSettlementClaimPort'})
        h.load_class('ExpeditionCombatSessionOrchestratorLogic', {'Install', 'GetContext', 'BeginCombatReplay'})
        h.lua.execute('''
            local routes={};local baseCalls,screenCalls,combatCalls,starts=0,0,0,0
            local panel={Enable=true}
            _UIScreenStateLogic={CurrentLayer='BASE',CurrentScreen='NODE',ForceBase=function()
                baseCalls=baseCalls+1
            end}
            _ExpeditionPresentationUILogic=setmetatable({_T={},PrepareReplayOwner=function() end},
                {__index=_ExpeditionPresentationUILogic})
            _UIPresentationEventBusLogic={DecodeObject=function() return {replay={}} end}
            _PartyStatusHudUILogic={EnterManualReplay=function() end}
            _PartyStatusHudSinkLogic={EnterManualReplay=function() end}
            _PlacementCombatPresenterLogic={Preparing=true,PreparedSessionKey='default',
                BeginWithCompletion=function() starts=starts+1 end}
            _CombatReplayDirectorLogic={StartReplay=function() end,ContinueStartupAfterReady=function() end}
            _UIScreenCoordinatorLogic:SupportRegisterReplayActionHandlers(_UIScreenCoordinatorLogic,routes)
            routes.START_MANUAL_REPLAY('{}')
            assert(baseCalls==0,'same NODE must not ForceBase and reveal the common backdrop')
            local o=_ExpeditionCombatSessionOrchestratorLogic
            function o:ClearPostCombatTransitionTimer() end
            o:Install('default',{SetCombatPresentationKind=function() end,
                SetScreen=function() screenCalls=screenCalls+1 end,
                SetCombatPresentation=function() combatCalls=combatCalls+1 end,
                GetBattlePanel=function() return panel end,GetReplayOwner=function() return 'MANUAL' end,
                GetCombatPresentationKind=function() return 'MONSTER' end})
            local replay={simRuleVersion='placement-hex-56-rival-loadout-v13'}
            o:BeginCombatReplay('default',replay)
            assert(starts==1 and screenCalls==0 and combatCalls==0 and panel.Enable)
            _PlacementCombatPresenterLogic.Preparing=false
            o:BeginCombatReplay('default',replay)
            assert(starts==2 and screenCalls==1 and combatCalls==1,'fresh replay must still initialize its screen')
            _UIScreenStateLogic.CurrentLayer='MODAL'
            routes.START_MANUAL_REPLAY('{}')
            assert(baseCalls==1,'entry from the map still takes BASE ownership')
        ''')

    def test_current_server_version_and_v11_reach_intro_while_legacy_keeps_result_only(self):
        h = create_harness()
        # The battle intro overlay is idle in these fixtures (2026-10-13).
        h.lua.execute("_BattleTransitionOverlayLogic={IsIntroActive=function() return false end,Abort=function() end,HideResult=function() end}")
        h.load_class('HeadlessCombatLogic', {'InitializeBattleState'})
        h.load_class('ExpeditionCombatSessionOrchestratorLogic', {'Install', 'GetContext', 'BeginCombatReplay'})
        # Read the actual producer's version so a future version bump cannot silently
        # skip presentation again. Engine rendering and timer ports remain isolated.
        source = (ROOT / 'RootDesk/MyDesk/Combat/HeadlessCombatLogic.mlua').read_text(encoding='utf-8-sig')
        versions = re.findall(r'self\.SimRuleVersion\s*=\s*"([^"]+)"', source)
        self.assertEqual(len(versions), 1)
        h.lua.globals().currentVersion = versions[0]
        h.lua.execute('''
            local o=_ExpeditionCombatSessionOrchestratorLogic
            local complete=false;local panel={Enable=false}
            local calls={begin=0,intro=0,stop=0,terminal=0}
            _PlacementCombatPresenterLogic={
                BeginWithCompletion=function(self,key,replay,callback)
                    calls.begin=calls.begin+1;complete=false
                end,
                ApplyCue=function(self,key,cue)
                    assert(cue.type=='END');calls.terminal=calls.terminal+1
                end}
            _CombatReplayDirectorLogic={
                StopReplay=function() calls.stop=calls.stop+1 end,
                ContinueStartupAfterReady=function() calls.intro=calls.intro+1 end}
            _PartyStatusHudSinkLogic={EnterManualReplay=function() end}
            o.ClearPostCombatTransitionTimer=function() end
            o:Install('test',{
                SetCombatPresentationKind=function() end,SetScreen=function() end,
                SetCombatPresentation=function() end,GetBattlePanel=function() return panel end,
                GetReplayOwner=function() return 'MANUAL' end,GetCombatPresentationKind=function() return 'MONSTER' end,
                SetReplayComplete=function(value) complete=value end})
            for _,version in ipairs({currentVersion,'placement-hex-56-inherited-unique-v11','placement-hex-56-monster-balance-v12'}) do
                o:BeginCombatReplay('test',{simRuleVersion=version,winner='PARTY',endTick=80})
                assert(panel.Enable and not complete)
            end
            assert(calls.begin==3 and calls.intro==3 and calls.stop==0 and calls.terminal==0)
            o:BeginCombatReplay('test',{simRuleVersion='legacy-v1',winner='PARTY',endTick=80})
            assert(calls.intro==3 and calls.stop==1 and calls.terminal==1)
        ''')


class DialogTutorialOwnershipRegression(unittest.TestCase):
    def test_intro_replay_hides_only_tutorial_and_auto_intro_stays_disabled(self):
        h = create_harness()
        # The battle intro overlay is idle in these fixtures (2026-10-13).
        h.lua.execute("_BattleTransitionOverlayLogic={IsIntroActive=function() return false end,Abort=function() end,HideResult=function() end}")
        h.load_class('DungeonDialogUILogic', {'QueueFirstLoginIntro', 'ReceiveIntroReplay',
                                             'IsIntroBlockingTutorial'})
        h.load_class('TutorialFlowLogic', {'OnTutorialSignal', 'Hide'})
        h.load_class('UIPresentationEventBusLogic', {'Publish'})
        h.load_class('UIPresentationBridgeSupportLogic', {'Publish'})
        # The common harness loads methods, not declarative event handlers. Compile
        # this exact authored handler body; only native event delivery is replaced.
        source = (ROOT / 'RootDesk/MyDesk/Tutorial/TutorialFlowLogic.mlua').read_text(encoding='utf-8-sig')
        match = re.search(r'^\thandler OnTutorialSignal\(UIPresentationEvent event\)\s*\n(.*?)^\tend\s*$',
                          source, re.M | re.S)
        self.assertIsNotNone(match)
        h.lua.globals()._TutorialFlowLogic.OnTutorialSignal = h.lua.eval(
            'function(self,event)\n' + match.group(1) + '\nend')
        h.lua.execute('''
            -- Native event dispatch and screen navigation are explicit ports.
            function UIPresentationEvent() return {} end
            local tutorial=_TutorialFlowLogic
            local dialog=_DungeonDialogUILogic
            tutorial.TutorialRoot={Enable=true}
            tutorial.ActiveStepId='kept';tutorial.Completed=false;tutorial.Skipped=false
            events={};routes={}
            _OnboardingPresentationGateLogic={}
            _UserService={LocalPlayer={SendEvent=function(self,event)
                table.insert(events,event)
                tutorial:OnTutorialSignal(event)
            end}}
            _UIScreenStateLogic={Navigate=function(self,action,payload)
                assert(not tutorial.TutorialRoot.Enable,'hide must precede navigation')
                table.insert(routes,action)
            end}
            tutorial:OnTutorialSignal({Topic='DIALOG',Action='UNRELATED'})
            assert(tutorial.TutorialRoot.Enable)
            dialog:QueueFirstLoginIntro(false)
            assert(#events==0 and tutorial.TutorialRoot.Enable)
            dialog:QueueFirstLoginIntro(true)
            assert(#events==0 and tutorial.TutorialRoot.Enable and not dialog:IsIntroBlockingTutorial())
            assert(tutorial.ActiveStepId=='kept' and not tutorial.Completed and not tutorial.Skipped)
            dialog.IntroAttempted=true;tutorial.TutorialRoot.Enable=true
            dialog:QueueFirstLoginIntro(true)
            assert(#events==0 and tutorial.TutorialRoot.Enable)
            dialog:ReceiveIntroReplay()
            assert(#events==1 and events[1].Topic=='DIALOG' and events[1].Action=='INTRO_QUEUED')
            assert(#routes==1 and routes[1]=='OPEN_PRODUCT_HOME')
            assert(dialog.IntroReplay and not tutorial.TutorialRoot.Enable)
            assert(tutorial.ActiveStepId=='kept' and not tutorial.Completed and not tutorial.Skipped)
        ''')


if __name__=='__main__': unittest.main(verbosity=2)
