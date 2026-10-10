"""Authored death lifecycle: concurrent fades, pause, duplicate cues and END ordering."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class DeathPresentationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("PlacementCombatPresenterLogic", {
            "BeginDeath", "UpdateDeath", "FinishDeath", "Render", "BuildPresenterContext"})
        self.h.load_class("PlacementCombatEffectsPresenterLogic", {
            "Install", "GetContext", "ResetHitTint", "QueueImpact", "DrainImpacts", "MonsterState", "ReleasePassiveEffects",
            "MonsterBasePosition"})
        # Board base positions strip art-only offsets through the authored preset owner (identity when unregistered).
        self.h.load_class("CombatVisualPresetCatalogLogic")
        self.h.load_class("CombatVisualPresetLogic")
        self.lua = self.h.lua
        self.lua.execute("""
            function isvalid(e) return e ~= nil end
            function Vector2(x,y) return {x=x,y=y} end
            Color=setmetatable({white={a=1}}, {__call=function(_,r,g,b,a) return {a=a} end})
            function DataRef(s) return s end
            SpriteAnimClipPlayType={Onetime='once',Loop='loop'}
            MapleAvatarBodyActionState={Dead='dead'}
            _PlacementCombatGridLogic={Cell=function() return {x=10,y=20} end}
            _AvatarMotionPresenterLogic={PlayBodyActionState=function(_,e,s) e.state=s end}
            _ExpeditionReplayCueSupportLogic={PlayMonsterSfx=function() end}
            -- Collapse visuals are outside this test; this port isolates the actual death clock/END ownership.
            _PlacementBossDeathPresenterLogic={Begin=function() end,Update=function() end,Finish=function() end}
            p=_PlacementCombatPresenterLogic
            fx=_PlacementCombatEffectsPresenterLogic
            fx:Install('default', p:BuildPresenterContext())
            p.Units={}; p.Moves={}; p.Timers={}; p.ImpactJobs={}; p.ImpactQueues={}
            drops=0; ended=0
            function fx:ReleaseMotion(r) r.motionKind=nil end
            function fx:ResetSkillEffect(r) end
            function p:ShowDeathDrops() drops=drops+1 end
            function p:RenderBars(r) end
            function p:Find() return nil end
            function p:WriteActorPosition(e,h,c,v) e.UITransformComponent.anchoredPosition=v end
            function p:ApplyCue(f,c) if c.type=='END' then ended=ended+1 end end
            function actor(id,avatar)
                local r={hp=100,maxHp=100,cell=1,avatar=avatar,visual={die='die_clip'},
                    entity={Id=id,Enable=true,UITransformComponent={anchoredPosition=Vector2(33,44)},
                        AvatarGUIRendererComponent={},SpriteGUIRendererComponent={}}}
                p.Units[id]=r; return r
            end
        """)

    def test_lethal_hp_keeps_actor_and_freezes_position(self):
        self.lua.execute("""
            a=actor('a',false); p.Moves.a={}; a.hp=0
            p:Render(a); assert(a.entity.Enable and p.Moves.a==nil)
            p:Render(a); assert(a.entity.UITransformComponent.anchoredPosition.x==33)
            p:BeginDeath('a',a,false); assert(a.entity.SpriteGUIRendererComponent.ImageRUID=='die_clip')
            assert(a.entity.SpriteGUIRendererComponent.AnimClipPlayType=='once')
            p:BeginDeath('a',a,false); assert(drops==1)
        """)

    def test_parallel_deaths_wait_for_longest_and_pause_holds_alpha(self):
        self.lua.execute("""
            a=actor('a',false); b=actor('b',true)
            p:BeginDeath('a',a,false); p:BeginDeath('b',b,false)
            assert(b.entity.state=='dead' and drops==2)
            fx:QueueImpact('default', {type='END'})
            p:UpdateDeath('a',a,0.25); p:UpdateDeath('b',b,0.25)
            local alpha=a.entity.SpriteGUIRendererComponent.Color.a
            assert(alpha>0 and alpha<1)
            p:UpdateDeath('a',a,0); assert(a.entity.SpriteGUIRendererComponent.Color.a==alpha)
            p:UpdateDeath('a',a,0.1); p:UpdateDeath('b',b,0.1); fx:DrainImpacts(false)
            assert(a.visualGone and not a.entity.Enable and b.entity.Enable and ended==0)
            p:UpdateDeath('b',b,1.0); fx:DrainImpacts(false); fx:DrainImpacts(false)
            assert(b.visualGone and ended==1)
        """)

    def test_skip_finishes_existing_and_new_deaths(self):
        self.lua.execute("""
            a=actor('a',true); p:BeginDeath('a',a,false)
            fx:QueueImpact('default', {type='END'})
            fx:QueueImpact('default', {type='END',suppressAudio=true})
            assert(a.visualGone and a.deathElapsed==nil and ended==1)
            b=actor('b',true); p:BeginDeath('b',b,true)
            assert(b.visualGone and b.entity.state==nil and b.deathElapsed==nil)
        """)

    def test_boss_death_holds_end_concurrently(self):
        self.lua.execute("""
            a=actor('boss1',false); a.boss=true
            b=actor('boss2',false); b.boss=true
            p:BeginDeath('boss1',a,false); p:BeginDeath('boss2',b,false)
            local hold=_UIPresentationRuleCatalogLogic:GetNumber('BOSS_DEATH_HOLD_SECONDS')
            local fade=_UIPresentationRuleCatalogLogic:GetNumber('BOSS_DEATH_FADE_SECONDS')
            assert(a.deathHold==hold and a.deathFade==fade)
            fx:QueueImpact('default', {type='END'})
            p:UpdateDeath('boss1',a,hold+fade/2); p:UpdateDeath('boss2',b,hold+fade/2); fx:DrainImpacts(false)
            assert(ended==0 and a.entity.Enable and b.entity.Enable)
            p:UpdateDeath('boss1',a,fade); p:UpdateDeath('boss2',b,fade); fx:DrainImpacts(false)
            assert(ended==1 and a.visualGone and b.visualGone and drops==2)
        """)

    def test_exit_during_native_setup_cannot_arm_old_actor(self):
        self.lua.execute("""
            a=actor('a',true); p.Generation=1
            function _AvatarMotionPresenterLogic:PlayBodyActionState(e,s)
                assert(a.deathPending and a.deathElapsed==nil)
                p.Generation=2; a.deathPending=false
            end
            p:BeginDeath('a',a,false)
            assert(a.deathElapsed==nil)
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
