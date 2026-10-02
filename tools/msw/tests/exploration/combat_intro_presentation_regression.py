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
    def test_current_server_version_and_v11_reach_intro_while_legacy_keeps_result_only(self):
        h = create_harness()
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
    def test_intro_signal_hides_only_tutorial_and_preserves_duplicate_guards(self):
        h = create_harness()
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
            assert(#events==1 and events[1].Topic=='DIALOG' and events[1].Action=='INTRO_QUEUED')
            assert(not tutorial.TutorialRoot.Enable and dialog:IsIntroBlockingTutorial())
            assert(tutorial.ActiveStepId=='kept' and not tutorial.Completed and not tutorial.Skipped)
            dialog.IntroAttempted=true;tutorial.TutorialRoot.Enable=true
            dialog:QueueFirstLoginIntro(true)
            assert(#events==1 and tutorial.TutorialRoot.Enable)
            dialog:ReceiveIntroReplay()
            assert(#events==2 and #routes==1 and routes[1]=='OPEN_PRODUCT_HOME')
            assert(dialog.IntroReplay and not tutorial.TutorialRoot.Enable)
        ''')


if __name__=='__main__': unittest.main(verbosity=2)
