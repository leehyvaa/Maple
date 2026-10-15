"""A suspended cue publisher must never advance a replacement replay.

Authored director methods execute with explicit JSON, timer, and event ports.
The event port models a presentation load returning after StopReplay/StartReplay;
this verifies client state ownership, not native rendering or timer scheduling.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ReplayGenerationLifetimeRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.load_class('CombatReplayDirectorLogic')

    def setUp(self):
        self.h.lua.execute('''
            d=_CombatReplayDirectorLogic
            _HttpService={JSONEncode=function(_,v) return v end,JSONDecode=function(_,v) return v end}
            _GameAudioPresentationLogic={StopCombatSounds=function() end,CombatPaused=false}
            _CombatInspectionPresenterLogic={ClearBursts=function() end,ClearSkillCasts=function() end,Flush=function() end}
            _ExpeditionPresentationRuleCatalogLogic={GetNumber=function(_,key) return key=='REPLAY_SPEED_NORMAL' and 1 or .1 end,
                IsReplaySpeedSupported=function(_,speed) return speed==1 or speed==2 or speed==4 end}
            _UserService={LocalPlayer=nil}
            events={}; cleared={}; schedules=0
            _TimerService={ClearTimer=function(_,id) table.insert(cleared,id) end,
                SetTimerRepeat=function() schedules=schedules+1 return 100+schedules end}
            _UIPresentationEventBusLogic={Replay=function(_,action,payload)
                table.insert(events,{action=action,payload=payload})
                if action=='CUE' and onCue then onCue(payload) end
            end}
            onCue=nil
            d.IntroActive=false;d.TimerId=0;d.IntroTimerId=0;d:StopReplay()
            d.Speed=1;d.ReplayStepSeconds=.1;d.CombatStarted=true
            old={cues={{type='HEAL',tick=1,marker='old1'},{type='MP',tick=1,marker='old2'}}}
            replacement={cues={{type='HEAL',tick=10,marker='new1'}}}
            d.ReplayData=old;d.CueIndex=1;d.CursorTick=0;d.TimerId=7
        ''')

    def test_tick_stop_during_presentation_returns_without_nil_access(self):
        self.h.lua.execute('''
            onCue=function() d:StopReplay() end
            d:OnReplayTick()
            assert(d.ReplayData==nil and d.CueIndex==1 and d.CursorTick==0)
            assert(#events==1 and events[1].payload.marker=='old1')
        ''')

    def test_tick_replacement_keeps_its_first_cue_and_clock(self):
        self.h.lua.execute('''
            onCue=function() onCue=nil;d:StartReplay({replay=replacement}) end
            d:OnReplayTick()
            assert(d.ReplayData==replacement and d.CueIndex==1 and d.CursorTick==0)
            assert(d.TimerId==0 and not d.CombatStarted)
            assert(#events==2 and events[1].payload.marker=='old1' and events[2].action=='BEGIN')
        ''')

    def test_skip_stop_during_presentation_drops_remaining_old_cues(self):
        self.h.lua.execute('''
            onCue=function() d:StopReplay() end
            d:Skip()
            assert(d.ReplayData==nil and #events==1)
            assert(events[1].payload.suppressAudio==true)
            assert(old.cues[1].suppressAudio==nil)
        ''')

    def test_skip_replacement_does_not_stop_new_replay(self):
        self.h.lua.execute('''
            onCue=function() onCue=nil;d:StartReplay({replay=replacement}) end
            d:Skip()
            assert(d.ReplayData==replacement and d.CueIndex==1 and d.CursorTick==0)
            assert(#events==2 and events[2].action=='BEGIN')
        ''')

    def test_normal_tick_publishes_due_cues_once_then_stops(self):
        self.h.lua.execute('''
            d:OnReplayTick()
            assert(#events==2 and events[1].payload.marker=='old1' and events[2].payload.marker=='old2')
            assert(d.ReplayData==nil and #cleared==1 and cleared[1]==7)
            d:OnReplayTick();assert(#events==2)
        ''')

    def test_another_tick_during_presentation_cannot_repeat_claimed_cue(self):
        self.h.lua.execute('''
            onCue=function() onCue=nil;d:OnReplayTick() end
            d:OnReplayTick()
            assert(#events==2 and events[1].payload.marker=='old1' and events[2].payload.marker=='old2')
            assert(d.ReplayData==nil and #cleared==1)
        ''')

    def test_skip_cancels_clock_before_publishing_and_preserves_archive(self):
        self.h.lua.execute('''
            local clockGeneration=d.ReplayGeneration
            onCue=function()
                assert(d.TimerId==0 and #cleared==1 and cleared[1]==7)
                assert(d.ReplayGeneration~=clockGeneration,'skip must revoke an already suspended tick')
                assert(d.CueIndex==#events+1)
            end
            d:Skip()
            assert(#events==2 and d.ReplayData==nil and #cleared==1)
            assert(events[1].payload.suppressAudio and events[2].payload.suppressAudio)
            assert(old.cues[1].suppressAudio==nil and old.cues[2].suppressAudio==nil)
        ''')

    def test_live_exhaustion_waits_and_chunk_resumes_same_replay(self):
        self.h.lua.execute('''
            old.streamMode='LIVE';old.terminal=false;old.combatId=3
            d:OnReplayTick()
            assert(d.ReplayData==old and d.WaitingForChunk and d.TimerId==0 and d.CueIndex==3)
            assert(d:AppendReplayCues({combatId=3,cues={{type='HEAL',tick=2,sequence=3}},terminal=true}))
            assert(not d.WaitingForChunk and d.TimerId==101 and schedules==1)
            d:OnReplayTick();assert(d.ReplayData==nil and #events==3)
        ''')

    def test_live_silence_already_shown_is_not_replayed_after_chunk_arrives(self):
        self.h.lua.execute('''
            old.streamMode='LIVE';old.combatId=3;old.bossInstanceId='boss'
            d.StartupReady=true
            d:OnReplayTick()
            d:OnUpdate(1)
            assert(d.CursorTick==1 and #events==2,'waiting invented combat progress')
            d:AppendReplayCues({combatId=3,cues={{type='HEAL',tick=11,sequence=3},
                {type='MP',tick=16,sequence=4}}})
            d:OnReplayTick()
            assert(d.CursorTick==11 and #events==3,'quiet interval played twice after transport wait')
            for i=1,4 do d:OnReplayTick() end
            assert(#events==3,'catch-up compressed the spacing between actual effects')
            d:OnReplayTick();assert(#events==4 and d.CursorTick==16)
        ''')

    def test_live_silent_catchup_respects_pause_speed_and_cue_boundaries(self):
        self.h.lua.execute('''
            old.streamMode='LIVE';old.combatId=3;d.StartupReady=true
            d:OnReplayTick();d.IsPaused=true;d:OnUpdate(10)
            assert(d.LiveWaitingTicks==0)
            d.IsPaused=false;d.Speed=2;d:OnUpdate(.25)
            d.Speed=1;d:OnUpdate(.2)
            d:AppendReplayCues({combatId=3,cues={{type='HEAL',tick=20,sequence=3}}})
            d:OnReplayTick();assert(d.CursorTick==9 and #events==2)
            d:StopReplay();assert(d.LiveWaitingTicks==0)
        ''')

    def test_long_wait_cannot_skip_attacks_or_finish_without_real_end(self):
        self.h.lua.execute('''
            old.streamMode='LIVE';old.combatId=3;d.StartupReady=true
            d:OnReplayTick();d:OnUpdate(20)
            d:AppendReplayCues({combatId=3,cues={{type='HEAL',tick=3,sequence=3},
                {type='MP',tick=10,sequence=4}}})
            d:OnReplayTick();assert(#events==3 and d.CursorTick==3 and d.LiveWaitingTicks==0)
            d:OnReplayTick();assert(#events==3 and d.CursorTick==4 and d.ReplayData~=nil)
        ''')

    def test_duplicate_chunk_cannot_hide_a_stalled_stream_or_restart_its_timer(self):
        self.h.lua.execute('''
            old.streamMode='LIVE';old.combatId=3;old.cues[1].sequence=1;old.cues[2].sequence=2
            d.StartupReady=true;d:OnReplayTick();d:OnUpdate(1)
            local idle=d.LiveIdleSeconds;local silence=d.LiveWaitingTicks
            d:AppendReplayCues({combatId=3,cues={old.cues[2]}})
            d:AppendReplayCues({combatId=3,cues={}})
            assert(d.WaitingForChunk and d.TimerId==0 and schedules==0)
            assert(d.LiveIdleSeconds==idle and d.LiveWaitingTicks==silence and #old.cues==2)
        ''')

    def test_render_flush_stop_cannot_resume_old_clock(self):
        self.h.lua.execute('''
            _CombatInspectionPresenterLogic.Flush=function() d:StopReplay() end
            d:OnReplayTick()
            assert(d.ReplayData==nil and d.CursorTick==0 and d.TimerId==0)
            assert(#events==2 and #cleared==1)
        ''')

    def test_render_flush_replacement_survives_tick_skip_and_startup(self):
        for operation in ('OnReplayTick', 'Skip', 'ContinueStartupAfterReady'):
            with self.subTest(operation=operation):
                self.setUp()
                self.h.lua.execute('''
                    _CombatInspectionPresenterLogic.Flush=function()
                        d:StartReplay({replay=replacement})
                    end
                    d.StartupReady=false
                ''')
                self.h.lua.execute(f'd:{operation}()')
                self.h.lua.execute('''
                    assert(d.ReplayData==replacement and d.CueIndex==1 and d.CursorTick==0)
                    assert(not d.IntroActive and not d.StartupReady and not d.CombatStarted)
                    assert(d.TimerId==0 and events[#events].action=='BEGIN')
                ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
