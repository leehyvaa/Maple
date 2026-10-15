"""Execute the shared motion runner through both public APIs with deterministic time."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SharedMotionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ('UIMotionRunnerSupportLogic', 'UIMotionLogic', 'UIPresentationMotionLogic'):
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            reduced=false; timers={}; nextId=0; failTimer=false
            _UtilLogic.ElapsedSeconds=0
            _TimerService={SetTimerRepeat=function(_,cb)
                if failTimer then return 0 end
                nextId=nextId+1;timers[nextId]=cb;return nextId end,
                ClearTimer=function(_,id) timers[id]=nil end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function()return reduced end}
            _UIPresentationRuleCatalogLogic={GetNumber=function()return 0.02 end}
            _UIPresentationWidgetMotionLogic={Cancel=function()end}
            _UIMotionPresetCatalogLogic={Resolve=function(_,id)
                return {presetId=id,channels={SCALE=true,ALPHA=true},durationSeconds=0.2,
                    delaySeconds=0,easeKind='LINEAR',fromScale=0.9,toScale=1,
                    fromAlpha=0,toAlpha=1,blockInput=true,restoreOnFinish=true}
            end}
            runner=_UIMotionRunnerSupportLogic
            runner:EnsureLedger()
            target={Id='target',Name='target',Enable=true,EnabledInHierarchy=true,
                UITransformComponent={UIScale=Vector3(2,3,1),anchoredPosition=Vector2(4,5)},
                CanvasGroupComponent={GroupAlpha=0.7,Interactable=true,BlocksRaycasts=true}}
            function countTimers() local n=0;for _ in pairs(timers)do n=n+1 end;return n end
            function advance(dt)
                _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+dt
                local copy={};for id,cb in pairs(timers)do copy[id]=cb end
                for _,cb in pairs(copy)do cb()end
            end
            function restored()
                assert(target.UITransformComponent.UIScale.x==2)
                assert(target.UITransformComponent.UIScale.y==3)
                assert(target.CanvasGroupComponent.GroupAlpha==0.7)
                assert(target.CanvasGroupComponent.Interactable)
                assert(target.CanvasGroupComponent.BlocksRaycasts)
            end
        ''')

    def test_legacy_and_current_api_replace_one_timer_without_pose_drift(self):
        self.lua.execute('''
            _UIPresentationMotionLogic:Play(target,'SCREEN_ENTER')
            local stale=timers[1]
            advance(0.05)
            _UIMotionLogic:Play(target,'PRESS')
            assert(countTimers()==1)
            stale()
            assert(countTimers()==1)
            advance(0.3);restored();assert(countTimers()==0)
        ''')

    def test_prepare_then_play_uses_original_capture(self):
        self.lua.execute('''
            _UIPresentationMotionLogic:PrepareScreenEnter(target)
            assert(target.UITransformComponent.UIScale.x==1.8)
            -- 2026-10-16: an entry motion never makes the group non-interactable (that tints buttons DisabledColor).
            assert(target.CanvasGroupComponent.Interactable)
            _UIPresentationMotionLogic:Play(target,'SCREEN_ENTER')
            assert(target.UITransformComponent.UIScale.x==1.8)
            advance(0.3);restored()
        ''')

    def test_hidden_screen_cancels_and_reduced_motion_settles(self):
        self.lua.execute('''
            _UIMotionLogic:Play(target,'POP_IN')
            target.EnabledInHierarchy=false;advance(0.05);restored()
            assert(countTimers()==0)
            target.EnabledInHierarchy=true
            _UIMotionLogic:Play(target,'POP_IN')
            reduced=true;advance(0.01);restored();assert(countTimers()==0)
        ''')

    def test_destroyed_target_and_alpha_component_leave_no_live_timer(self):
        self.lua.execute('''
            _UIMotionLogic:Play(target,'POP_IN')
            target.destroyed=true;advance(0.05)
            assert(countTimers()==0 and runner.Captured.target==nil)
            target.destroyed=false
            _UIMotionLogic:Play(target,'POP_IN')
            target.CanvasGroupComponent.destroyed=true
            advance(0.3);assert(countTimers()==0)
        ''')

    def test_timer_failure_restores_input_and_pose(self):
        self.lua.execute('''
            failTimer=true;_UIMotionLogic:Play(target,'POP_IN')
            restored();assert(not runner:IsPlaying(target))
        ''')

    def test_spotlight_preserves_backdrop_dismiss_input(self):
        self.lua.execute('''
            target.SpriteGUIRendererComponent={Color={r=0,g=0,b=0,a=1}}
            target.ButtonComponent={Enable=true}
            _UIMotionLogic:Spotlight(target,0.55,true)
            advance(0.3)
            assert(target.CanvasGroupComponent.Interactable)
            target.ButtonComponent=nil
            _UIMotionLogic:Spotlight(target,0.55,true)
            advance(0.3)
            assert(not target.CanvasGroupComponent.Interactable)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
