"""Authored presentation lifecycle; UI vectors are doubles, not Maker evidence."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class MonsterAttackPresentation(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PlacementCombatEffectsPresenterLogic')
        self.h.lua.execute('''
            local vector={}
            Vector2=function(x,y) return setmetatable({x=x,y=y},vector) end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            vector.__add=function(a,b) return Vector2(a.x+b.x,a.y+b.y) end
            vector.__sub=function(a,b) return Vector2(a.x-b.x,a.y-b.y) end
            vector.__mul=function(a,b) return Vector2(a.x*b,a.y*b) end
            reduced=false
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return reduced end}
            _CombatReplayDirectorLogic={IsPaused=false,ReplayStepSeconds=.05}
            _PlacementCombatGridLogic={Cell=function() return {x=200,y=0} end}
            _EntityService={Destroy=function(_,e) e.destroyed=true end}
            function actor(id,x)
                return {Id=id,UITransformComponent={anchoredPosition=Vector2(x,0),
                    RectSize=Vector2(100,100),UIScale=Vector3(1,1,1),UIRotation=Vector3(0,0,0)}}
            end
            source={entity=actor('monster',0),avatar=false,hp=100,cell=1}
            target={entity=actor('party',200),avatar=true,hp=100,cell=2}
            jobs={};effects={};units={m=source,p=target};applied={}
            p=_PlacementCombatEffectsPresenterLogic
            local ctx={GetUnits=function() return units end,GetImpactJobs=function() return jobs end,
                GetBasicProjectileMinSeconds=function() return .25 end,GetGeneration=function() return 0 end,
                GetImpactEffects=function() return effects end,GetImpactQueues=function() return {} end}
            function ctx.WriteActorPosition(entity,hp,cue,base)
                entity.UITransformComponent.anchoredPosition=p:ApplyMonsterPose(entity,base)
            end
            p.InstalledContexts={default=ctx}
            launches=0
            function p:CreateImpactEffect()
                launches=launches+1
                return {UITransformComponent={anchoredPosition=Vector2(0,50)},SpriteGUIRendererComponent={}}
            end
            function pose() return p.MonsterPoses[source.entity.Id] end
            function begin(projectile)
                p:BeginBasicImpact({type='WINDUP',sourceId='m',targetId='p',basicAttackId='attack',
                    basicProjectile=projectile,windupTicks=1})
                return jobs.attack
            end
            function restored()
                local t=source.entity.UITransformComponent
                assert(pose()==nil and t.UIScale.x==1 and t.UIScale.y==1 and t.UIRotation.z==0)
            end
        ''')

    def test_melee_shrink_dash_contact_growth_and_return_preserve_board_cell(self):
        self.h.lua.execute('''
            local j=begin(false)
            assert(j.started and j.monsterBody and launches==0)
            p:UpdateMonsterPoses(.10)
            local t=source.entity.UITransformComponent
            assert(t.UIScale.x<1 and t.UIRotation.z<0 and t.anchoredPosition.x<0)
            p:UpdateMonsterPoses(.20)
            assert(t.anchoredPosition.x>80 and t.UIScale.x<1)
            p:UpdateMonsterPoses(.045)
            assert(t.anchoredPosition.x==160 and t.UIScale.x>1)
            assert(source.cell==1 and p:MonsterBasePosition(source.entity).x==0)
            p:UpdateMonsterPoses(.40);restored();assert(t.anchoredPosition.x==0)
        ''')

    def test_pause_and_board_move_do_not_accumulate_attack_offsets(self):
        self.h.lua.execute('''
            begin(false);p:UpdateMonsterPoses(.20)
            local before=source.entity.UITransformComponent.anchoredPosition.x
            p:UpdateMonsterPoses(0)
            assert(source.entity.UITransformComponent.anchoredPosition.x==before)
            p:ApplyMonsterPose(source.entity,Vector2(30,12))
            for i=1,10 do p:UpdateMonsterPoses(0) end
            assert(p:MonsterBasePosition(source.entity).x==30)
            p:UpdateMonsterPoses(.6);restored()
            assert(source.entity.UITransformComponent.anchoredPosition.x==30)
            assert(source.entity.UITransformComponent.anchoredPosition.y==12)
        ''')

    def test_death_reduced_motion_and_replacement_restore_transform(self):
        self.h.lua.execute('''
            begin(false);p:UpdateMonsterPoses(.2);source.dead=true
            p:UpdateMonsterPoses(.01);restored()
            source.dead=false;jobs={};begin(false);p:UpdateMonsterPoses(.2)
            reduced=true;p:UpdateMonsterPoses(.01);restored()
            jobs={};begin(false);assert(pose()==nil)
            reduced=false;jobs={};begin(false);p:UpdateMonsterPoses(.2)
            p:BeginMonsterPose(source,target,{duration=.34,authoritative=false})
            assert(pose().base.x==0 and pose().scale.x==1 and pose().rotation.z==0)
            p:ResetMonsterPose(source);restored()
        ''')

    def test_ranged_charge_releases_once_then_recovers_while_projectile_flies(self):
        self.h.lua.execute('''
            local j=begin(true)
            p:BeginBasicImpact({type='PROJECTILE',sourceId='m',targetId='p',basicAttackId='attack',flightTicks=10,landingCell=2})
            p:UpdateMonsterPoses(.1)
            assert(not j.started and launches==0 and source.entity.UITransformComponent.UIRotation.z~=0)
            j.chargeElapsed=.2;j.motionReleased=true;p:StartBasicFlight(j);p:StartBasicFlight(j)
            assert(j.started and launches==1 and j.effect.SpriteGUIRendererComponent.LocalScale.x==1.35)
            p:UpdateMonsterPoses(.1)
            assert(source.entity.UITransformComponent.anchoredPosition.x<0)
            p:UpdateMonsterPoses(.3);restored()
            assert(j.duration==.5 and source.cell==1)
        ''')

    def test_reentrant_launch_during_native_read_spawns_only_one_projectile(self):
        self.h.lua.execute('''
            local j=begin(true)
            j.launchCue={type='PROJECTILE',flightTicks=7,landingCell=2}
            j.chargeElapsed=.2;j.motionReleased=true
            local once=true
            p.InstalledContexts.default.GetBasicProjectileMinSeconds=function()
                if once then once=false;p:StartBasicFlight(j) end
                return .25
            end
            p:StartBasicFlight(j)
            assert(launches==1 and j.started)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
