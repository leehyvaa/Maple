"""Authored inspection input / preparation and half-speed replay contracts.

Native cursor, transform conversion, UI and timer ports are doubles, not Maker proof.
"""
import re
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/tests'))
from mlua_test_harness import create_harness
from native_localization_test_support import install_native_localization


class InspectionInputSpeed(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        install_native_localization(self.h)
        self.h.load_class('CombatReplayDirectorLogic')
        self.h.load_class('ExpeditionPresentationRuleCatalogLogic',
                          {'IsReplaySpeedSupported', 'GetNextReplaySpeed'})
        self.lua = self.h.lua
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = [r for r in csv.DictReader(f) if r['groupId']=='REPLAY_SPEED' and r['enabled']=='true']
        self.lua.globals().catalogSpeeds = self.lua.table_from(
            [float(r['value']) for r in sorted(rows, key=lambda r: int(r['sortOrder']))])
        # The ordinary harness loads methods; compile the authored service handler too.
        source = (ROOT / 'RootDesk/MyDesk/Replay/Presentation/CombatInspectionPresenterLogic.mlua').read_text(encoding='utf-8-sig')
        for name, event_type in [('OnInspectionKeyDown', 'KeyDownEvent'), ('OnInspectionTouch', 'ScreenTouchEvent')]:
            handler = re.search(r'handler ' + name + r'\(' + event_type + r' event\)\s*\n(.*?)\n\tend', source, re.S)
            self.assertIsNotNone(handler)
            self.lua.globals()._CombatInspectionPresenterLogic[name] = self.lua.eval(
                'function(self,event)\n' + handler[1] + '\nend')
        self.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function node(x,y,w,h,px,py,scale)
                local t={x=x or 0,y=y or 0,scale=scale or 1,
                    RectSize=Vector2(w or 100,h or 100),Pivot=Vector2(px or .5,py or .5)}
                local e={Enable=true,EnabledInHierarchy=true,UITransformComponent=t,events={},children={},TextGUIRendererComponent={}}
                function e:GetChildByName(n) return self.children[n] end
                function e:ConnectEvent(k,fn) self.events[k]=fn;return fn end
                function e:DisconnectEvent(k,fn) assert(self.events[k]==fn);self.events[k]=nil end
                return e
            end
            _UILogic={SetSiblingIndex=function() end,
                ScreenToLocalUIPosition=function(_,v,t) return Vector2((v.x-t.x)/t.scale,(v.y-t.y)/t.scale) end}
            _UIScreenStateLogic={CurrentLayer='BASE',CurrentScreen='NODE'}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            _SkillLoadoutUILogic={IsOpen=false}
            _SkillLoadoutViewStateLogic={IsOpen=function() return _SkillLoadoutUILogic.IsOpen end}
            _PlacementCombatPresenterLogic={Preparing=true,Active=false}
            _ExpeditionPresentationUILogic={PlayClick=function() end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            ButtonClickEvent='click';UITouchUpEvent='up';KeyboardKey={Mouse1=324,Mouse0=323}
            cursor=Vector2(0,0);_InputService={GetCursorPosition=function() return cursor end}
            local rules=_ExpeditionPresentationRuleCatalogLogic
            rules.ReplaySpeeds=catalogSpeeds
            function rules:EnsureLoaded() return true end
            function rules:GetNumber(key) if key=='REPLAY_SPEED_NORMAL' then return 1 else return .05 end end
            intervals={};cleared={}
            _TimerService={SetTimerRepeat=function(_,fn,seconds) table.insert(intervals,seconds);return #intervals end,
                ClearTimer=function(_,id) table.insert(cleared,id) end}
            _MonsterNodeCombatFSMLogic={Stop=function() end}
            _UIPresentationEventBusLogic={Replay=function() end}
            p=_CombatInspectionPresenterLogic;d=_CombatReplayDirectorLogic
            p:Install({GetReplaySpeed=function() return d.Speed end,SetReplaySpeed=function(v) d:SetSpeed(v) end,
                GetReplayCursor=function() return d.CursorTick end,GetStartPending=function() return _PlacementCombatPresenterLogic.StartPending end,
                GetOutroStarted=function() return _PlacementCombatPresenterLogic.OutroStarted end})
            nodes={['']=node(),['/ReplayControls/Speed5']=node(),['/ReplayControls/Speed10']=node(),['/ReplayControls/Speed20']=node()}
            function p:Find(path) return nodes[path] end
            function p:Refresh() self._T.refreshCount=(self._T.refreshCount or 0)+1 end
            p:Begin({preparation=true})
            function spawn(id,team,x,y,scale)
                local e=node(x,y,100,100,.5,0,scale)
                e.children.InspectTarget=node()
                local record={entity=e,team=team,dead=false,boss=id=='boss'}
                p:Spawn({unitId=id,inspection={stats={attack=123},effects={}}},record)
                return record
            end
            mob=spawn('mob','MONSTER',200,100,2)
            rival=spawn('rival','RIVAL',500,100,1)
            party=spawn('party','PARTY',-200,100,1)
            function right(x,y) cursor=Vector2(x,y);p:OnInspectionKeyDown({key=KeyboardKey.Mouse1}) end
            function tap(x,y) p:OnInspectionTouch({TouchId=1,TouchPoint=Vector2(x,y)}) end
        ''')

    def test_preparation_pc_right_click_uses_actor_rect_not_ui_touch(self):
        self.lua.execute('''
            assert(not _PlacementCombatPresenterLogic.Active and _PlacementCombatPresenterLogic.Preparing)
            cursor=Vector2(200,120);p:OnInspectionKeyDown({key=KeyboardKey.Mouse0});assert(p.SelectedId=='')
            right(290,250);assert(p.SelectedId=='mob' and p.Records.mob.data.stats.attack==123)
            right(500,140);assert(p.SelectedId=='rival')
            right(200,99);assert(p.SelectedId=='rival','bottom pivot must exclude below feet')
            right(200,301);assert(p.SelectedId=='rival','scaled actor top boundary')
            right(-200,120);assert(p.SelectedId=='rival','party must not be selected')
            mob.entity.Enable=false;right(200,120);assert(p.SelectedId=='rival')
            mob.entity.Enable=true;mob.entity.EnabledInHierarchy=false
            right(200,120);assert(p.SelectedId=='rival')
        ''')

    def test_panels_modal_transition_and_stale_session_block_selection(self):
        self.lua.execute('''
            for _,name in ipairs({'Boss','Selected','Tooltip','ReplayControls'}) do
                nodes['/'..name]=node(200,150,400,400)
                right(200,120);tap(200,120);assert(p.SelectedId=='')
                nodes['/'..name]=nil
            end
            _UIScreenStateLogic.CurrentLayer='MODAL';tap(200,120);right(200,120);assert(p.SelectedId=='')
            _UIScreenStateLogic.CurrentLayer='BASE';_UIScreenStateLogic.CurrentScreen='HOME'
            right(200,120);assert(p.SelectedId=='')
            _UIScreenStateLogic.CurrentScreen='NODE';_SkillLoadoutUILogic.IsOpen=true
            right(200,120);assert(p.SelectedId=='')
            _SkillLoadoutUILogic.IsOpen=false;_UITransitionStatusLogic.IsIdle=function() return false end
            right(200,120);assert(p.SelectedId=='')
            _UITransitionStatusLogic.IsIdle=function() return true end
            _PlacementCombatPresenterLogic.StartPending=true;right(200,120);assert(p.SelectedId=='')
            _PlacementCombatPresenterLogic.StartPending=false
            right(200,120);assert(p.SelectedId=='mob')
            p:OnEndPlay();right(200,120);assert(p.SelectedId=='' and not p.Active)
            assert(next(mob.entity.children.InspectTarget.events)==nil)
            assert(next(nodes['/ReplayControls/Speed5'].events)==nil)
        ''')

    def test_overlap_is_deterministic_and_mobile_tap_still_works(self):
        self.lua.execute('''
            spawn('aaa','MONSTER',200,100,2)
            right(200,160);assert(p.SelectedId=='aaa')
            mob.entity.children.InspectTarget.events.up({TouchId=1})
            assert(p.SelectedId=='mob')
        ''')

    def test_primary_click_selects_regular_monster_boss_and_rival_without_ui_receiver(self):
        self.lua.execute('''
            mob.entity.children.InspectTarget.Enable=false
            boss=spawn('boss','MONSTER',800,100,1)
            assert(p.SelectedId=='','spawning a boss must not select an enemy')
            tap(200,160);assert(p.SelectedId=='mob')
            _PlacementCombatPresenterLogic.Preparing=false;_PlacementCombatPresenterLogic.Active=true
            tap(800,150);assert(p.SelectedId=='boss')
            tap(500,150);assert(p.SelectedId=='rival')
            tap(-200,120);assert(p.SelectedId=='rival')
            p:OnInspectionTouch({TouchId=2,TouchPoint=Vector2(800,150)})
            assert(p.SelectedId=='rival','secondary touch must not change selection')
            p:Stop();tap(200,160);assert(p.SelectedId=='' and not p.Active)
        ''')

    def test_single_speed_button_cycles_and_survives_start_restart_and_pause(self):
        self.lua.execute('''
            -- 2026-10-16: one button walks 0.5 -> 1 -> 2 -> 0.5; the old 1x/2x buttons are hidden.
            assert(not nodes['/ReplayControls/Speed10'].Enable and not nodes['/ReplayControls/Speed20'].Enable)
            assert(next(nodes['/ReplayControls/Speed10'].events)==nil and next(nodes['/ReplayControls/Speed20'].events)==nil)
            assert(d.Speed==1 and nodes['/ReplayControls/Speed5'].TextGUIRendererComponent.Text=='1배속')
            nodes['/ReplayControls/Speed5'].events.click({})
            assert(d.Speed==2 and nodes['/ReplayControls/Speed5'].TextGUIRendererComponent.Text=='2배속')
            nodes['/ReplayControls/Speed5'].events.click({})
            assert(d.Speed==.5 and #intervals==0,'preparation has no combat clock')
            assert(nodes['/ReplayControls/Speed5'].TextGUIRendererComponent.Text=='0.5배속')
            local payload=_HttpService:JSONEncode({replay={stepSeconds=.05,cues={{type='SPAWN',tick=0},{type='END',tick=20}}}})
            d:StartReplay(payload);assert(d.Speed==.5 and #intervals==0)
            d.CombatStarted=true;d:ScheduleTick();assert(intervals[1]==.1)
            d:SetPaused(true);assert(d.TimerId==0)
            nodes['/ReplayControls/Speed5'].events.click({})
            assert(d.Speed==1 and d.IsPaused and #intervals==1)
            d:SetPaused(false);assert(intervals[2]==.05)
            nodes['/ReplayControls/Speed5'].events.click({})
            assert(d.Speed==2 and intervals[3]==.025 and cleared[#cleared]==2)
            d:SetSpeed(0);d:SetSpeed(-1);assert(d.Speed==2 and #intervals==3)
            d:StartReplay(payload);assert(d.Speed==2 and #intervals==3)
        ''')

    def test_slow_intro_and_proc_motion_share_rate(self):
        self.lua.execute('''
            d.Speed=.5;d.ReplayData={};d.IntroActive=true;d.IntroRemaining=.9;d.IntroMaxRate=1.8
            d:OnUpdate(1);assert(math.abs(d.IntroRemaining-.4)<.00001)
            d.IsPaused=true;d:OnUpdate(10);assert(math.abs(d.IntroRemaining-.4)<.00001)
            local e=node();e.SpriteGUIRendererComponent={}
            p.Bursts={{entity=e,start=Vector2(0,0),finish=Vector2(100,0),elapsed=0,impact=true}}
            p:Update(.2*.5,.5)
            assert(p.Bursts[1].elapsed==.1 and e.SpriteGUIRendererComponent.PlayRate==.5)
            assert(math.abs(e.UITransformComponent.anchoredPosition.x-31.25)<.00001)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
