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
        self.h.load_class('CombatVisualPresetCatalogLogic')
        self.h.load_class('CombatVisualPresetLogic')
        self.h.lua.execute('_CombatVisualPresetCatalogLogic.Presets={}; _CombatVisualPresetCatalogLogic.Scene={}')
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


class MonsterImageBaseline(unittest.TestCase):
    """Real presenter methods; resource/event/render geometry are explicit host ports."""
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('CombatVisualPresetCatalogLogic')
        self.h.load_class('CombatVisualPresetLogic')
        self.h.lua.execute('_CombatVisualPresetCatalogLogic.Presets={}; _CombatVisualPresetCatalogLogic.Scene={}')
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={
            'MonsterState', 'PrepareMonsterImage', 'FitMonsterImageFrame', 'ReleaseMotion'})
        self.h.load_class('PlacementCombatPresenterLogic', only={'WriteActorPosition'})
        self.h.lua.execute('''
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            DataRef=function(s) return s end
            PreserveSpriteType={None=0,AspectOnly=1}
            SpriteAnimClipPlayType={Onetime=1,Loop=0}
            ResourceType={AnimationClip=6,Sprite=1}
            SpriteGUIAnimPlayerChangeFrameEvent='frame'
            p=_PlacementCombatEffectsPresenterLogic
            p._T={};loads=0;queue={};resources={};warnings={}
            log_warning=function(s) table.insert(warnings,s) end
            function p:ResetMonsterPose() end
            function p:ApplyMonsterPose(_,v) return v end
            _ResourceService={
                PreloadAsync=function(_,ids,callback) table.insert(queue,callback) end,
                GetTypeAndWait=function(_,ruid)
                    if duringRead then local f=duringRead;duringRead=nil;f() end
                    return resources[ruid].Type
                end,
                LoadAnimationClipAndWait=function(_,ruid) loads=loads+1;return resources[ruid] end,
                LoadSpriteAndWait=function(_,ruid) loads=loads+1;return resources[ruid] end}
            function flush(index) local f=table.remove(queue,index or 1);f() end
            function clip(ruid,sizes)
                local frames={}
                for index,size in ipairs(sizes) do
                    table.insert(frames,{FrameIndex=index-1,FrameSprite={Width=size[1],Height=size[2],
                        Pivot=Vector2(size[3] or .5,0),
                        PivotPixel=Vector2(size[1]/2,-1000)},Offset=Vector2(0,999)})
                end
                resources[ruid]={Type=ResourceType.AnimationClip,IsLoadComplete=true,
                    Frames={ToTable=function() return frames end}}
            end
            -- Dimensions of the registered stand frames: slime and Manon.
            clip('slime',{{64,52},{72,52},{60,52}})
            clip('manon',{{196,244},{196,248},{196,248},{196,248},
                {196,248},{216,248},{212,248},{220,248}})
            function record(ruid,boss)
                local e={Id=ruid,Enable=true,events={},SpriteGUIRendererComponent={
                    PreserveSprite=1,FlipX=false,LocalPosition=Vector2(0,500),LocalScale=Vector2(3,3)},
                    UITransformComponent={RectSize=Vector2(boss and 176 or 88,boss and 148 or 74),
                        Pivot=Vector2(.5,0),UIScale=Vector3(1,1,1),UIRotation=Vector3(0,0,0)}}
                function e:ConnectEvent(kind,fn) self.events[kind]=fn;return fn end
                function e:DisconnectEvent(kind) self.events[kind]=nil end
                local hp={UITransformComponent={}}
                function hp:GetChildByName() return nil end
                return {entity=e,avatar=false,boss=boss,monsterImageBox=e.UITransformComponent.RectSize,hpText=hp,
                    visual={stand=ruid,move=ruid,attack=ruid,die=ruid}}
            end
            function checkFrame(r,index,width,height)
                r.entity.events.frame({FrameIndex=index})
                local s=r.entity.SpriteGUIRendererComponent
                local box=r.monsterImageBox
                local actualW,actualH=box.x*s.LocalScale.x,box.y*s.LocalScale.y
                assert(math.abs(actualW/actualH-width/height)<1e-9)
                -- Native art can grow beyond the actor box; tier caps bound the artwork, not the combat cell.
                assert(actualW<=(r.boss and 448 or 190)+.0001 and actualH<=(r.boss and 364 or 150)+.0001)
                local frames=r.monsterImageFrames
                local oldFit=math.min(box.x/frames.width,box.y/frames.height)
                assert(actualW>=width*oldFit-.0001 and actualH>=height*oldFit-.0001)
                -- The renderer scales around the box center (Maker 2026-10-15); art taller than the box is lifted.
                local lift=math.max(0,(actualH-box.y)/2)
                assert(s.PreserveSprite==0 and s.LocalPosition.x==0 and math.abs(s.LocalPosition.y-lift)<1e-9)
                _PlacementCombatPresenterLogic:WriteActorPosition(r.entity,r.hpText,nil,Vector2(200,100))
                local rectBottom=r.entity.UITransformComponent.anchoredPosition.y-box.y*r.entity.UITransformComponent.Pivot.y
                local bottom=rectBottom+box.y/2-actualH/2+s.LocalPosition.y
                local gap=bottom-r.hpText.UITransformComponent.anchoredPosition.y
                assert(gap>=28-1e-9)
                if lift>0 then assert(math.abs(gap-28)<1e-9) end
            end
        ''')

    def test_slime_and_manon_every_frame_keep_ratio_size_limit_and_hp_gap(self):
        self.h.lua.execute('''
            for _,boss in ipairs({false,true}) do
                local slime=record('slime',boss);p:MonsterState(slime,'stand')
                if #queue>0 then flush() end
                checkFrame(slime,0,64,52);checkFrame(slime,1,72,52);checkFrame(slime,2,60,52)
                local manon=record('manon',boss);p:MonsterState(manon,'stand')
                if #queue>0 then flush() end
                for index,size in ipairs({{196,244},{196,248},{196,248},{196,248},
                    {196,248},{216,248},{212,248},{220,248}}) do
                    checkFrame(manon,index-1,size[1],size[2])
                end
            end
            assert(loads==2)
        ''')

    def test_movement_attack_and_death_change_frames_without_resetting_native_playback(self):
        self.h.lua.execute('''
            local r=record('slime',false);p:MonsterState(r,'stand');flush()
            local observer=r.monsterImageConnection
            for _,state in ipairs({'move','attack','attack','die','stand'}) do
                p:MonsterState(r,state);checkFrame(r,1,72,52)
                assert(r.monsterImageConnection==observer)
                assert(r.entity.SpriteGUIRendererComponent.ImageRUID=='slime')
                local once=state=='attack' or state=='die'
                assert(r.entity.SpriteGUIRendererComponent.AnimClipPlayType==(once and 1 or 0))
            end
            assert(loads==1 and #queue==0)
        ''')

    def test_late_loads_cannot_overwrite_new_state_or_reused_actor(self):
        self.h.lua.execute('''
            local r=record('slime',false)
            r.visual.move='manon';p:MonsterState(r,'stand');p:MonsterState(r,'move')
            flush(2);local latest=r.entity.SpriteGUIRendererComponent.LocalScale.x
            flush(1);assert(r.entity.SpriteGUIRendererComponent.LocalScale.x==latest)
            r.visual.attack='pending';clip('pending',{{40,100}})
            p:MonsterState(r,'attack');p:ReleaseMotion(r)
            assert(r.entity.events.frame==nil and r.monsterImageConnection==nil)
            local nextBattle=record('manon',true);nextBattle.entity=r.entity
            nextBattle.entity.UITransformComponent.RectSize=nextBattle.monsterImageBox
            p:MonsterState(nextBattle,'stand');latest=r.entity.SpriteGUIRendererComponent.LocalScale.x
            flush();assert(r.entity.SpriteGUIRendererComponent.LocalScale.x==latest)
            assert(r.monsterImageFrames==nil and nextBattle.monsterImageFrames~=nil)
        ''')

    def test_native_read_yield_and_frame_before_load_completion_are_handled(self):
        self.h.lua.execute('''
            local r=record('slime',false);p:MonsterState(r,'stand')
            r.entity.events.frame({FrameIndex=2});flush();checkFrame(r,2,60,52)
            local other=record('manon',false);p:MonsterState(other,'stand')
            duringRead=function() p:ReleaseMotion(other) end
            local before=other.entity.SpriteGUIRendererComponent.LocalScale.x
            flush();assert(other.entity.SpriteGUIRendererComponent.LocalScale.x==before)
            assert(other.monsterImageFrames==nil)
        ''')

    def test_static_sprite_and_unavailable_frames_have_finite_safe_layout(self):
        self.h.lua.execute('''
            resources.static={Type=ResourceType.Sprite,IsLoadComplete=true,Width=50,Height=100,Pivot=Vector2(.5,0)}
            local r=record('static',false);p:MonsterState(r,'stand');flush();checkFrame(r,0,50,100)
            clip('empty',{{0,0}})
            local empty=record('empty',false);p:MonsterState(empty,'stand');flush()
            assert(empty.monsterImageFrames==nil and #warnings==1)
            local before=r.entity.SpriteGUIRendererComponent.LocalScale.x
            r.monsterImageBox=Vector2(0,0);p:FitMonsterImageFrame(r,0)
            assert(r.entity.SpriteGUIRendererComponent.LocalScale.x==before)
        ''')

    def test_native_pivot_stays_on_actor_anchor_across_facing_and_frame_changes(self):
        self.h.lua.execute('''
            clip('offset',{{80,100,.25},{120,100,.75}})
            local r=record('offset',false);p:MonsterState(r,'stand');flush()
            local sprite=r.entity.SpriteGUIRendererComponent
            local function centered(pivot)
                local drawnWidth=r.monsterImageBox.x*sprite.LocalScale.x
                local body=(pivot-.5)*drawnWidth
                if sprite.FlipX then body=-body end
                assert(math.abs(sprite.LocalPosition.x+body)<.000001)
                local drawnHeight=r.monsterImageBox.y*sprite.LocalScale.y
                assert(math.abs(sprite.LocalPosition.y-math.max(0,(drawnHeight-r.monsterImageBox.y)/2))<.000001)
            end
            centered(.25)
            sprite.FlipX=true;p:ApplyMonsterImageOffset(r);centered(.25)
            r.entity.events.frame({FrameIndex=1});centered(.75)
            sprite.FlipX=false;p:ApplyMonsterImageOffset(r);centered(.75)
            p:ReleaseMotion(r)
            assert(r.monsterImagePivotShift==nil and r.monsterImagePivotFlip==nil and r.monsterImageLift==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
