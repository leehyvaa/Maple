"""Exercise authored presentation queues without changing authoritative combat results."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class ImpactTimingRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("PlacementCombatEffectsPresenterLogic", {
            "Install", "QueueImpact", "DrainImpacts", "UpdateImpacts", "StartImpact", "ReleaseImpactEffect"})
        self.lua = self.h.lua
        self.lua.execute("""
            p = _PlacementCombatEffectsPresenterLogic
            _CombatReplayDirectorLogic = {IsPaused=false, ReplayStepSeconds=0.05}
            p.ImpactJobs = {}; p.ImpactQueues = {}; p.ImpactEffects = {}
            p.Units = {a={hp=100}, b={hp=100}}; applied={}; effects=0
            function p:CreateImpactEffect(target, ruid, loop) effects=effects+1 end
            function p:ApplyCue(facade, cue)
                table.insert(applied, cue)
                if cue.remainingHp then self.Units[cue.targetId].hp=cue.remainingHp end
            end
            -- The production service receives board state through its installed context.
            -- Native actor effects and the final board sink remain explicit output ports.
            function p:ResetMonsterPose(record) end
            p:Install('default', {
                GetUnits=function() return p.Units end,
                GetImpactJobs=function() return p.ImpactJobs end,
                GetImpactQueues=function() return p.ImpactQueues end,
                GetImpactEffects=function() return p.ImpactEffects end,
                GetOutroStarted=function() return false end,
                GetPendingEnd=function() return p.PendingEnd end,
                SetPendingEnd=function(value) p.PendingEnd=value end,
                SetApplyingImpact=function(value) p.ApplyingImpact=value end,
                ApplyCue=function(sessionKey, value) p:ApplyCue(sessionKey, value) end,
                FinishDeath=function(unitId, record) record.deathPending=false end,
                FinishOutro=function() end,
                GetGeneration=function() return 1 end,
                GetBasicProjectileMinSeconds=function() return 0.25 end
            })
            function job(key, ready)
                local j={sourceId=key,targetId='a',elapsed=0,hits={},ready=ready}
                p.ImpactJobs[key..':1']=j; return j
            end
            function cue(kind, source, target, hp)
                return {type=kind,sourceId=source,targetId=target,tick=1,remainingHp=hp}
            end
        """)

    def test_multihit_death_end_wait_for_collision(self):
        self.lua.execute("""
            j=job('s',false)
            p:QueueImpact({},cue('DAMAGE','s','a',60))
            p:QueueImpact({},cue('DAMAGE','s','a',0))
            p:QueueImpact({},cue('DEATH',nil,'a'))
            p:QueueImpact({},cue('END',nil,''))
            p:DrainImpacts(false); assert(#applied==0 and p.Units.a.hp==100)
            j.ready=true; p:DrainImpacts(false)
            assert(#applied==4 and applied[3].type=='DEATH' and applied[4].type=='END')
            assert(p.Units.a.hp==0)
        """)

    def test_concurrent_targets_and_same_target_order(self):
        self.lua.execute("""
            first=job('first',false); second=job('second',true)
            p:QueueImpact({},cue('DAMAGE','first','a',70))
            p:QueueImpact({},cue('DAMAGE','second','a',40))
            p:QueueImpact({},cue('DAMAGE','second','b',20))
            p:DrainImpacts(false)
            assert(#applied==1 and p.Units.a.hp==100 and p.Units.b.hp==20)
            first.ready=true; p:DrainImpacts(false)
            assert(#applied==3 and applied[2].remainingHp==70 and applied[3].remainingHp==40)
        """)

    def test_pause_and_scaled_flight(self):
        self.lua.execute("""
            j=job('s',false); j.started=true; j.duration=0.3
            p:QueueImpact({},cue('DAMAGE','s','a',25))
            p:UpdateImpacts(0,0); assert(j.elapsed==0 and #applied==0)
            p:UpdateImpacts(0.1,2); assert(#applied==0)
            p:UpdateImpacts(0.2,2); assert(#applied==1 and p.Units.a.hp==25)
        """)

    def test_missing_native_start_releases_and_skip_preserves_order(self):
        self.lua.execute("""
            j=job('s',false)
            p:QueueImpact({},cue('DAMAGE','s','a',60))
            p:UpdateImpacts(0.9,1); assert(#applied==1)
            j=job('t',false)
            p:QueueImpact({},cue('HEAL','t','a',90))
            local skipped=cue('DAMAGE','u','a',10); skipped.suppressAudio=true
            assert(not p:QueueImpact({},skipped))
            p:ApplyCue({},skipped)
            assert(applied[2].type=='HEAL' and p.Units.a.hp==10)
        """)

    def test_failed_result_or_outro_does_not_poison_impact_guard(self):
        self.lua.execute("""
            j=job('s',true)
            p:QueueImpact({},cue('DAMAGE','s','a',60))
            local sink=p.ApplyCue
            p.ApplyCue=function() error('INJECTED_PRESENTATION_FAILURE') end
            local ok,reason=pcall(function() p:DrainImpacts(false) end)
            assert(not ok and string.find(tostring(reason),'INJECTED_PRESENTATION_FAILURE',1,true))
            assert(p.ApplyingImpact==false,'failed result left the impact guard enabled')
            p.PendingEnd={sessionKey='',cue={type='END'}}
            ok=pcall(function() p:DrainImpacts(false) end)
            assert(not ok and p.ApplyingImpact==false,'failed outro left the impact guard enabled')
            p.ApplyCue=sink
        """)


if __name__ == '__main__':
    unittest.main()
