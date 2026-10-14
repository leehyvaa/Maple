"""Cue batches retain immediate state/FX while static and time-only UI work separate."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import combat_inspection_regression as inspection


class InspectionRenderContract(unittest.TestCase):
    def setUp(self):
        inspection.InspectionClient.setUp(self)
        fixture=Path(__file__).resolve().parents[2]/"fixtures/combat_inspection_client_ui.lua"
        self.h.lua.execute(fixture.read_text(encoding="utf-8"))
        self.h.lua.execute("""
            p:Begin({stepSeconds=.1})
            mob=spawn('mob',true);p:Select('mob')
            p.Records.mob.data.skills={{skillId='test',readyTick=100,durationTicks=100}}
            p:Refresh()
            calls={structure=0,values=0}
            local structural=p.Refresh;local values=p.RefreshValues
            p.Refresh=function(self) calls.structure=calls.structure+1;return structural(self) end
            p.RefreshValues=function(self) calls.values=calls.values+1;return values(self) end
            function clock(tick,rate)
                _CombatReplayDirectorLogic.CursorTick=tick
                p:Update(.05*rate,rate)
            end
        """)

    def test_same_tick_batch_updates_vitals_once_without_rebinding_icons(self):
        self.h.lua.execute("""
            local writes=uiWrites.image
            mob.hp=42;mob.mp=.75
            for i=1,20 do p:Apply({type='MOVE',unitId='mob',tick=10}) end
            assert(p.Tick==10 and calls.structure==0 and calls.values==0)
            p:Flush()
            assert(calls.structure==0 and calls.values==1 and uiWrites.image==writes)
            local selected=p:Find('/Selected')
            assert(selected:GetChildByName('Vitals').TextGUIRendererComponent.Text=='HP 42 / 100\\nMP 0.75 / 3')
            local cooldown=selected:GetChildByName('Skill1'):GetChildByName('Cooldown')
            assert(math.abs(cooldown.SpriteGUIRendererComponent.FillAmount-.9)<1e-9)
            p:Flush();assert(calls.values==1)
        """)

    def test_latest_snapshot_binds_once_and_paused_frames_do_not_repaint(self):
        self.h.lua.execute("""
            for value=110,130,10 do
                p:Apply({type='INSPECTION',unitId='mob',tick=10,inspection={stats={attack=value},
                    skills={{skillId='test',readyTick=90,durationTicks=100}},effects={}}})
            end
            assert(p.Records.mob.data.stats.attack==130 and calls.structure==0)
            clock(10,0)
            assert(calls.structure==1 and calls.values==1)
            local selected=p:Find('/Selected')
            assert(selected:GetChildByName('StatRow1'):GetChildByName('Value').TextGUIRendererComponent.Text=='130 (+25)')
            assert(math.abs(selected:GetChildByName('Skill1'):GetChildByName('Cooldown').SpriteGUIRendererComponent.FillAmount-.8)<1e-9)
            local writes=uiWrites.image
            for i=1,120 do clock(10,0) end
            assert(calls.structure==1 and calls.values==1 and uiWrites.image==writes)
            clock(20,2)
            assert(calls.structure==1 and calls.values==2 and uiWrites.image==writes)
        """)

    def test_quiet_effect_expiry_removes_slots_and_tooltip_at_exact_tick(self):
        self.h.lua.execute("""
            local slot=p:Find('/Selected'):GetChildByName('Slot1')
            slot.events.enter({})
            assert(p:Find('/Tooltip').Enable and p.NextEffectExpiry==50)
            clock(49,.5)
            assert(slot.Enable and p:Find('/Tooltip').Enable and calls.structure==0)
            clock(50,2)
            assert(not slot.Enable and not p:Find('/Tooltip').Enable)
            assert(calls.structure==1 and p.NextEffectExpiry==0)
        """)

    def test_death_end_and_replay_reuse_flush_or_discard_owned_work(self):
        self.h.lua.execute("""
            mob.dead=true;mob.hp=0
            p:Apply({type='DEATH',unitId='mob',tick=8})
            p:Apply({type='END',tick=8})
            assert(calls.structure==1 and not p.RefreshPending and not p.ValuesPending)
            local panel=p:Find('/Selected')
            assert(not panel:GetChildByName('Slot1').Enable)
            assert(not panel:GetChildByName('Skill1'):GetChildByName('Cooldown').Enable)
            p:Apply({type='INSPECTION',unitId='mob',tick=9,inspection={stats={attack=999},effects={}}})
            p:Stop()
            assert(not p.RefreshPending and not p.ValuesPending and p.NextEffectExpiry==0)
            p:Begin({stepSeconds=.05});local replacement=spawn('mob',true);p:Select('mob')
            assert(p.Records.mob.record==replacement and p.Records.mob.data.stats.attack==105)
            assert(not p.RefreshPending and p.Tick==0)
        """)

    def test_selection_hover_and_locale_change_do_not_wait_for_a_new_cue(self):
        self.h.lua.execute("""
            p:Apply({type='INSPECTION',unitId='mob',tick=10,inspection={stats={attack=140},effects={}}})
            p:Select('mob')
            assert(not p.RefreshPending and calls.structure==1)
            local value=p:Find('/Selected'):GetChildByName('StatRow1'):GetChildByName('Value')
            assert(value.TextGUIRendererComponent.Text=='140 (+35)')
            p:Apply({type='INSPECTION',unitId='mob',tick=11,inspection={stats={attack=145},
                effects={{key='one',skillId='test',kind='BUFF',count=1,cap=0,expireTick=30,values={attack=5}}}}})
            p:Find('/Selected'):GetChildByName('Slot1').events.enter({})
            assert(not p.RefreshPending and p:Find('/Tooltip').Enable and calls.structure==2)
            _LocalizationService.CurrentLocaleId='en'
            p:Flush()
            assert(p.RenderedLocale=='en' and calls.structure==3)
        """)

    def test_director_flushes_the_actual_presenter_before_ending_a_tick(self):
        self.h.load_class("CombatReplayDirectorLogic")
        self.h.lua.execute("""
            local d=_CombatReplayDirectorLogic
            _UIPresentationEventBusLogic={Replay=function(_,action,raw)
                if action=='CUE' then p:Apply(_HttpService:JSONDecode(raw)) end
            end}
            local cues={}
            for i=1,20 do cues[i]={type='INSPECTION',unitId='mob',tick=1,
                inspection={stats={attack=100+i},effects={}}} end
            cues[21]={type='MOVE',tick=2}
            d.ReplayData={cues=cues};d.CueIndex=1;d.CursorTick=0
            d:OnReplayTick()
            assert(calls.structure==1 and calls.values==1 and d.CueIndex==21)
            assert(p.Records.mob.data.stats.attack==120 and not p.RefreshPending)
            assert(p:Find('/Selected'):GetChildByName('StatRow1'):GetChildByName('Value').TextGUIRendererComponent.Text=='120 (+15)')
        """)

    def test_delayed_impact_port_paints_at_impact_without_waiting_for_next_frame(self):
        self.h.load_class("PlacementCombatPresenterLogic", {"BuildPresenterContext", "ApplyCue"})
        self.h.lua.execute("""
            local board=_PlacementCombatPresenterLogic
            board.Active=true;board.ApplyingImpact=true;board.Units={mob=mob}
            board.RenderBars=function() end
            _PartyStatusHudSinkLogic={ApplyLiveAnalysisCue=function() end}
            _GameAudioPresentationLogic={OnCue=function() end}
            local context=board:BuildPresenterContext()
            context.ApplyCue('default',{type='MP',unitId='mob',tick=10,mp=2,maxMp=4})
            assert(mob.mp==2 and mob.maxMp==4 and calls.values==1)
            assert(not p.ValuesPending and p.RenderedTick==10)
            assert(p:Find('/Selected'):GetChildByName('Vitals').TextGUIRendererComponent.Text=='HP 100 / 100\\nMP 2 / 4')
            context.ApplyCue('default',{type='INSPECTION',unitId='mob',tick=10,
                inspection={stats={attack=130},effects={}}})
            assert(calls.structure==1 and not p.RefreshPending)
            assert(p:Find('/Selected'):GetChildByName('StatRow1'):GetChildByName('Value').TextGUIRendererComponent.Text=='130 (+25)')
        """)


if __name__=="__main__":
    unittest.main(verbosity=2)
