"""Execute authored UI effect methods with deterministic native timer/spawn ports.

This verifies client logic only; it is not a Maker build or renderer test.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class FlyingRewardLifetime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.h.load_class('UIFlyingProjectileEmitterLogic')
        cls.h.load_class('UIFloatingIconFxLogic')
        cls.h.load_class('UISequentialItemConsumerLogic')

    def setUp(self):
        self.h.lua.execute('''
            p = _UIFlyingProjectileEmitterLogic
            p.Sessions={}; p.NextSessionId=0
            Vector3 = setmetatable({zero={x=0,y=0,z=0}}, {
                __call=function(_,x,y,z) return {x=x,y=y,z=z} end})
            Color = function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            Vector2 = function(x,y) return {x=x,y=y} end
            _UtilLogic = {ElapsedSeconds=0}
            _ClientDisplaySettingsLogic = {reduced=false,
                IsReducedMotion=function(self) return self.reduced end}
            _UIPresentationRuleCatalogLogic = {GetNumber=function() return .02 end}
            _UIMotionRunnerSupportLogic = {Ease=function(_,_,t) return t end}
            _TimerService = {next=0, callbacks={}, cleared={}, fail=false,
                SetTimerRepeat=function(self,fn)
                    if self.fail then return 0 end
                    self.next=self.next+1; self.callbacks[self.next]=fn; return self.next
                end,
                ClearTimer=function(self,id) self.cleared[id]=true end}
            _EntityService = {Destroy=function(_,e) e.destroyed=true end}
            clones={}
            _SpawnService = {SpawnByEntity=function(_,_,name)
                local e={Name=name,Enable=true,
                    UITransformComponent={WorldPosition={x=0,y=0,z=0},anchoredPosition={x=12,y=34}},
                    SpriteGUIRendererComponent={Color={r=1,g=1,b=1,a=1}}}
                table.insert(clones,e); return e
            end}
            owner={Id='owner',EnabledInHierarchy=true}
            source={EnabledInHierarchy=true,UITransformComponent={WorldPosition={x=0,y=0,z=0}}}
            target={EnabledInHierarchy=true,UITransformComponent={WorldPosition={x=1,y=1,z=0}}}
            root={EnabledInHierarchy=true}; template={}
            completed=0; arrived=0
            opts={durationSeconds=.1,staggerSeconds=0,arcHeightPixels=20,startSpreadPixels=0}
            function emit(onArrival)
                return p:Emit(owner,source,target,root,template,'coin',2,opts,onArrival,
                    function() completed=completed+1 end)
            end
            f=_UIFloatingIconFxLogic; f.ActiveByOwner={}; f.Sequence=0
            s=_UISequentialItemConsumerLogic; s.Sessions={}; s.SlideTimers={}
            row={Id='row',Enable=true,UITransformComponent={anchoredPosition={x=12,y=34}}}
            function floating(options)
                return f:Play(owner,source,root,template,'coin',options or {},
                    function() completed=completed+1 end)
            end
        ''')

    def check(self, script):
        self.h.lua.execute(script)

    def test_source_destroy_releases_timer_particles_and_session(self):
        self.check('''
            emit(); local id=p.Sessions.owner.timerId
            source.destroyed=true; source.UITransformComponent=nil
            _TimerService.callbacks[id]()
            assert(_TimerService.cleared[id] and p.Sessions.owner==nil)
            for _,e in ipairs(clones) do assert(e.destroyed) end
            assert(completed==0)
        ''')

    def test_hidden_owner_cancels_visual_work(self):
        self.check('''
            emit(); local id=p.Sessions.owner.timerId
            owner.EnabledInHierarchy=false
            _TimerService.callbacks[id]()
            assert(_TimerService.cleared[id] and p.Sessions.owner==nil)
            for _,e in ipairs(clones) do assert(e.destroyed) end
            assert(completed==0)
        ''')

    def test_reentrant_arrival_preserves_replacement_session(self):
        self.check('''
            emit(function()
                arrived=arrived+1
                emit()
            end)
            local old=p.Sessions.owner
            local oldTimer=old.timerId
            _UtilLogic.ElapsedSeconds=.2
            _TimerService.callbacks[oldTimer]()
            local replacement=p.Sessions.owner
            assert(replacement~=nil and replacement~=old)
            assert(arrived==1 and completed==0)
            assert(not _TimerService.cleared[replacement.timerId])
            assert(old.timerId==0)
            _TimerService.callbacks[oldTimer]()
            assert(p.Sessions.owner==replacement)
        ''')

    def test_reduced_motion_replacement_releases_existing_emitter(self):
        self.check('''
            emit(); local old=p.Sessions.owner
            local oldTimer=old.timerId
            _ClientDisplaySettingsLogic.reduced=true
            assert(emit()==0)
            assert(p.Sessions.owner==nil and _TimerService.cleared[oldTimer] and old.timerId==0)
            for _,e in ipairs(clones) do assert(e.destroyed) end
            assert(completed==1)
        ''')

    def test_timer_reservation_failure_settles_without_orphans(self):
        self.check('''
            _TimerService.fail=true
            assert(emit()==0)
            assert(p.Sessions.owner==nil and completed==1)
            for _,e in ipairs(clones) do assert(e.destroyed) end
        ''')

    def test_normal_completion_and_end_play_release_all(self):
        self.check('''
            emit(function() arrived=arrived+1 end)
            local id=p.Sessions.owner.timerId
            _UtilLogic.ElapsedSeconds=.2; _TimerService.callbacks[id]()
            assert(arrived==2 and completed==1 and p.Sessions.owner==nil)
            emit(); local second=p.Sessions.owner.timerId
            p:OnEndPlay()
            assert(next(p.Sessions)==nil and _TimerService.cleared[second])
            for _,e in ipairs(clones) do assert(e.destroyed) end
        ''')

    def test_floating_hidden_owner_releases_immediately(self):
        self.check('''
            floating(); local id=f.ActiveByOwner.owner[1].timerId
            owner.EnabledInHierarchy=false; _TimerService.callbacks[id]()
            assert(f.ActiveByOwner.owner==nil and _TimerService.cleared[id])
            assert(clones[1].destroyed and completed==0)
        ''')

    def test_floating_completion_releases_ledger_before_callback(self):
        self.check('''
            floating({durationSeconds=.1})
            local id=f.ActiveByOwner.owner[1].timerId
            _UtilLogic.ElapsedSeconds=.2; _TimerService.callbacks[id]()
            assert(f.ActiveByOwner.owner==nil and completed==1 and clones[1].destroyed)
            _TimerService.callbacks[id]()
            assert(completed==1)
        ''')

    def test_floating_timer_failure_and_missing_transform_leave_no_orphan(self):
        self.check('''
            _TimerService.fail=true
            assert(floating()==0 and f.ActiveByOwner.owner==nil and clones[1].destroyed)
            assert(completed==1)
            _TimerService.fail=false; source.UITransformComponent=nil
            assert(floating()==0 and f.ActiveByOwner.owner==nil and clones[2].destroyed)
            assert(completed==2)
        ''')

    def test_floating_cancel_late_tick_cannot_finish_replacement(self):
        self.check('''
            floating(); local id=f.ActiveByOwner.owner[1].timerId
            f:CancelOwner(owner); floating(); local new=f.ActiveByOwner.owner[1]
            _UtilLogic.ElapsedSeconds=10; _TimerService.callbacks[id]()
            assert(f.ActiveByOwner.owner[1]==new and not new.clone.destroyed and completed==0)
        ''')

    def test_slide_replaced_or_canceled_tick_cannot_mutate_recycled_row(self):
        self.check('''
            for _,method in ipairs({'SlideOut','SlideUp'}) do
                row.Enable=true; row.UITransformComponent.anchoredPosition=Vector2(12,34)
                s[method](s,row,50,.05,function() completed=completed+1 end)
                local key=method=='SlideOut' and 'row' or 'row_up'
                local old=s.SlideTimers[key]
                s:Cancel(owner)
                s[method](s,row,50,.05,function() completed=completed+1 end)
                local replacement=s.SlideTimers[key]
                local stale=_TimerService.callbacks[old]
                for i=1,10 do stale() end
                assert(s.SlideTimers[key]==replacement and row.Enable)
                assert(row.UITransformComponent.anchoredPosition.x==12)
                assert(row.UITransformComponent.anchoredPosition.y==34 and completed==0)
                s:Cancel(owner)
            end
        ''')

    def test_slide_reduced_motion_and_timer_failure_settle_once(self):
        self.check('''
            s:SlideOut(row,50,.1,function() completed=completed+1 end)
            local old=s.SlideTimers.row
            _ClientDisplaySettingsLogic.reduced=true
            s:SlideOut(row,50,.1,function() completed=completed+1 end)
            assert(s.SlideTimers.row==nil and _TimerService.cleared[old])
            _TimerService.callbacks[old]()
            assert(completed==1 and not row.Enable)
            _ClientDisplaySettingsLogic.reduced=false; _TimerService.fail=true
            row.Enable=true
            s:SlideOut(row,50,.1,function() completed=completed+1 end)
            assert(not row.Enable and s.SlideTimers.row==nil and completed==2)
            assert(row.UITransformComponent.anchoredPosition.x==12)
            s:SlideUp(row,50,.1,function() completed=completed+1 end)
            assert(s.SlideTimers.row_up==nil and completed==3)
            assert(row.UITransformComponent.anchoredPosition.y==84)
        ''')

    def test_shared_slide_driver_keeps_both_completion_policies(self):
        self.check('''
            for _,method in ipairs({'SlideOut','SlideUp'}) do
                row.Enable=true; row.UITransformComponent.anchoredPosition=Vector2(12,34)
                s[method](s,row,50,.05,function() completed=completed+1 end)
                local key=method=='SlideOut' and 'row' or 'row_up'
                local id=s.SlideTimers[key]
                for i=1,4 do _TimerService.callbacks[id]() end
                assert(s.SlideTimers[key]==nil and _TimerService.cleared[id])
                assert(row.Enable==(method=='SlideUp'))
                assert(row.UITransformComponent.anchoredPosition.x==12)
                assert(row.UITransformComponent.anchoredPosition.y==(method=='SlideUp' and 84 or 34))
            end
            assert(completed==2)
        ''')

    def test_retained_drop_uses_shared_release_without_requiring_a_timer(self):
        self.check('''
            local clone={}; local visual={}
            f.ActiveByOwner.owner={{drop=true,owner=owner,clone=clone,visual=visual,landed=true}}
            f:OnUpdate(.1)
            assert(f.ActiveByOwner.owner~=nil and not clone.destroyed)
            f:CancelOwner(owner)
            assert(f.ActiveByOwner.owner==nil and clone.destroyed)
            local other={}
            f.ActiveByOwner.owner={{drop=true,owner=owner,clone=other,visual=visual,landed=true}}
            f:OnEndPlay()
            assert(next(f.ActiveByOwner)==nil and other.destroyed)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
