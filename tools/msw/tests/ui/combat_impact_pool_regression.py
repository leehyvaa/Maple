"""Exercise production board VFX leases with explicit native event/spawn ports."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class CombatImpactPool(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PlacementCombatEffectsPresenterLogic', only={
            'GetContext', 'CreateImpactEffect', 'ReleaseImpactEffect',
            'ClearImpactEffects', 'UpdateImpacts', 'StartImpact',
            'ResetSkillEffect', 'ObserveSkillEffect'})
        self.lua = self.h.lua
        self.lua.execute('''
            isvalid=function(e) return e~=nil and not e.destroyed end
            local v={}
            function Vector2(x,y) return setmetatable({x=x,y=y},v) end
            v.__add=function(a,b) return Vector2(a.x+b.x,a.y+b.y) end
            v.__sub=function(a,b) return Vector2(a.x-b.x,a.y-b.y) end
            v.__mul=function(a,b) return Vector2(a.x*b,a.y*b) end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            Color={white={r=1,g=1,b=1,a=1}}
            function DataRef(r) if onResource then onResource() end return r end
            ImageType={Simple=0};PreserveSpriteType={NativeSize=2}
            SpriteAnimClipPlayType={Loop=1,Onetime=0};SpriteGUIAnimPlayerEndEvent={}
            Environment={IsPublishedPlay=function() return true end}
            _CombatReplayDirectorLogic={Speed=1,IsPaused=false}
            _UILogic={SetSiblingIndex=function() end}
            spawned={};destroyCount=0
            _EntityService={Destroy=function(self,e)
                assert(not e.destroyed,'double destruction')
                e.destroyed=true;destroyCount=destroyCount+1
            end}
            _SpawnService={SpawnByEntity=function(self,template,name,pos,parent)
                local e={Enable=true,Parent=parent,UITransformComponent={},SpriteGUIRendererComponent={},callbacks={}}
                function e:ConnectEvent(event,fn) table.insert(self.callbacks,fn);return fn end
                function e:DisconnectEvent(event,fn) self.disconnected=(self.disconnected or 0)+1 end
                table.insert(spawned,e)
                if onSpawn then onSpawn() end
                return e
            end}
            p=_PlacementCombatEffectsPresenterLogic
            effects={};jobs={};queues={};generation=1;board={};template={}
            target={entity={UITransformComponent={anchoredPosition=Vector2(10,20),RectSize=Vector2(80,100)}},avatar=true}
            p.InstalledContexts={default={GetImpactEffects=function() return effects end,
                GetImpactJobs=function() return jobs end,GetImpactQueues=function() return queues end,
                GetGeneration=function() return generation end,GetReplaySpeed=function() return 1 end,
                GetDropTemplate=function() return template end,Find=function() return board end,
                GetUnits=function() return {s=target,t=target} end}}
            p.DrainImpacts=function() end
            function finish(e) e.callbacks[#e.callbacks]({Entity=e}) end
        ''')

    def test_sequential_native_hits_reuse_entity_and_disconnect_leases(self):
        self.lua.execute('''
            for i=1,256 do
                local e=p:CreateImpactEffect(target,'hit',false)
                assert(e.Enable)
                finish(e)
                assert(not e.Enable)
            end
            assert(#spawned==1 and #effects==1 and destroyCount==0)
            assert(spawned[1].disconnected==256)
        ''')

    def test_update_between_pool_insert_and_lease_reservation_is_safe(self):
        self.lua.execute('''
            local originalInsert=table.insert
            local observed=false
            table.insert=function(list,value)
                originalInsert(list,value)
                if list==effects then
                    p:UpdateImpacts(.016,1)
                    observed=true
                end
            end
            local effect=p:CreateImpactEffect(target,'cold-resource',true)
            table.insert=originalInsert
            assert(observed and effect.Enable and effects[1].remaining==4)
        ''')

    def test_delayed_end_from_previous_lease_cannot_hide_reused_effect(self):
        self.lua.execute('''
            local first=p:CreateImpactEffect(target,'same',false)
            local late=first.callbacks[1]
            finish(first)
            local next=p:CreateImpactEffect(target,'same',false)
            assert(next==first and next.Enable)
            late({Entity=first})
            assert(next.Enable,'old completion hid current lease')
            finish(next); assert(not next.Enable)
        ''')

    def test_native_end_detaches_old_melee_job_before_pool_reuse(self):
        self.lua.execute('''
            local first=p:CreateImpactEffect(target,'slash',false)
            jobs.old={basic=true,effect=first,ready=false}
            finish(first);assert(jobs.old.effect==nil)
            local next=p:CreateImpactEffect(target,'new',true)
            assert(next==first and next.Enable and jobs.old.effect==nil)
        ''')

    def test_cast_layer_old_end_is_inert_after_recast_or_battle_exit(self):
        self.lua.execute('''
            local e=p:CreateImpactEffect(target,'cast',true)
            local record={entity=target.entity,chargeEffect=e,skillEffectToken=0}
            p:ObserveSkillEffect(record,e)
            local late=e.callbacks[#e.callbacks]
            p:ResetSkillEffect(record)
            e.Enable=true;p:ObserveSkillEffect(record,e)
            late({Entity=e});assert(e.Enable)
            generation=generation+1
            e.callbacks[#e.callbacks]({Entity=e});assert(e.Enable)
            p:ResetSkillEffect(record);assert(not e.Enable and record.skillEffectConnections==nil)
        ''')

    def test_overlap_keeps_every_effect_but_bounds_idle_pool(self):
        self.lua.execute('''
            for i=1,48 do p:CreateImpactEffect(target,'hit',false) end
            assert(#spawned==48)
            for _,e in ipairs(spawned) do assert(e.Enable) end
            for _,e in ipairs(spawned) do finish(e) end
            assert(#effects<=32 and destroyCount==16)
            for i=1,32 do p:CreateImpactEffect(target,'hit',false) end
            assert(#spawned==48,'warm pool spawned replacements')
        ''')

    def test_arrow_area_and_pause_state_does_not_leak_into_hit(self):
        self.lua.execute('''
            local e=p:CreateImpactEffect(target,'arrow',true)
            e.UITransformComponent.UIRotation=Vector3(0,0,90)
            e.UITransformComponent.RectSize=Vector2(600,300)
            local r=e.SpriteGUIRendererComponent
            r.Color={a=.4};r.LocalScale=Vector2(2,.5);r.FlipX=true;r.FlipY=true
            r.PlayRate=0;r.StartFrameIndex=3;r.EndFrameIndex=4
            p:UpdateImpacts(4.1,1)
            local next=p:CreateImpactEffect(target,'hit',false)
            assert(next==e and e.Enable)
            assert(e.UITransformComponent.UIRotation.z==0 and e.UITransformComponent.RectSize.x==160)
            assert(r.Color.a==1 and r.LocalScale.x==1 and r.LocalScale.y==1)
            assert(not r.FlipX and not r.FlipY and r.PlayRate==1)
            assert(r.StartFrameIndex==0 and r.EndFrameIndex==2147483647)
            p:UpdateImpacts(0,0);assert(e.Enable and r.PlayRate==0)
            p:UpdateImpacts(4.1,1);assert(not e.Enable)
        ''')

    def test_exit_clears_active_and_idle_and_late_callback_is_inert(self):
        self.lua.execute('''
            local idle=p:CreateImpactEffect(target,'hit',false);finish(idle)
            local active=p:CreateImpactEffect(target,'hit',false)
            local late=active.callbacks[#active.callbacks]
            p:CreateImpactEffect(target,'loop',true)
            p:ClearImpactEffects()
            assert(#effects==0 and destroyCount==#spawned)
            late({Entity=active});assert(destroyCount==#spawned)
        ''')

    def test_replacement_during_native_spawn_or_resource_read_leaks_nothing(self):
        self.lua.execute('''
            onSpawn=function() generation=generation+1;effects={} end
            assert(p:CreateImpactEffect(target,'hit',false)==nil)
            assert(#effects==0 and spawned[1].destroyed)
            onSpawn=nil
            onResource=function()
                onResource=nil;p:ClearImpactEffects();generation=generation+1;effects={}
            end
            assert(p:CreateImpactEffect(target,'hit',false)==nil)
            assert(#effects==0 and spawned[2].destroyed)
            onResource=function() onResource=nil;generation=generation+1 end
            assert(p:CreateImpactEffect(target,'hit',false)==nil)
            assert(#effects==0 and spawned[3].destroyed)
        ''')

    def test_missing_or_removed_target_releases_impact_without_native_access(self):
        self.lua.execute('''
            local removed={entity={destroyed=true}}
            local ctx=p.InstalledContexts.default
            ctx.GetUnits=function() return {s=target,t=removed} end
            local job={sourceId='s',targetId='t',visual={projectileRuid='shot'}}
            p:StartImpact(job);assert(job.ready and #spawned==0)
            onSpawn=function() target.entity.destroyed=true end
            assert(p:CreateImpactEffect(target,'hit',false)==nil)
            assert(#effects==0 and spawned[1].destroyed)
            target.entity.destroyed=false
            ctx.GetUnits=function() return {s=target,t=removed} end
            removed.entity={UITransformComponent={anchoredPosition=Vector2(1,1),RectSize=Vector2(80,100)}}
            onSpawn=function() removed.entity.destroyed=true end
            job={sourceId='s',targetId='t',visual={projectileRuid='shot'}}
            p:StartImpact(job);assert(job.ready and job.effect==nil)
            p:UpdateImpacts(.1,1)
        ''')

    def test_completed_skill_jobs_retire_like_basic_jobs(self):
        self.lua.execute('''
            for i=1,50 do jobs['skill:'..i]={ready=true,hits={}} end
            jobs.basic={basic=true,ready=true,hits={}}
            p:UpdateImpacts(0,0);assert(jobs['skill:1']~=nil)
            p:UpdateImpacts(1.1,1);assert(next(jobs)==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
