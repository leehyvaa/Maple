"""Execute basic attack correlation and impact ordering in authored mLua."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class BasicProjectileRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('CombatVisualPresetCatalogLogic')
        self.h.load_class('CombatVisualPresetLogic')
        self.h.lua.execute('_CombatVisualPresetCatalogLogic.Presets={}; _CombatVisualPresetCatalogLogic.Scene={}')
        self.h.load_class('PlacementCombatPresenterLogic', {'BuildPresenterContext'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', {'GetContext',
            'QueueImpact', 'DrainImpacts', 'UpdateImpacts', 'CompleteBasicFlight', 'ResetMonsterPose', 'ReleaseImpactEffect'})
        self.lua = self.h.lua
        import csv
        assets_path = Path(__file__).resolve().parents[4] / 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv'
        with assets_path.open(encoding='utf-8-sig', newline='') as stream:
            assets = {row['assetKey']: row['ruid'] for row in csv.DictReader(stream)}
        self.lua.globals()._PresentationAssetCatalogLogic = self.lua.table_from({'GetRuid': lambda _, key: assets.get(key, '')})
        self.lua.execute('''
            p=_PlacementCombatEffectsPresenterLogic
            p.ImpactJobs={}; p.ImpactQueues={}; p.ImpactEffects={}
            p.BasicProjectileMinSeconds=.25; p.Generation=0
            p.InstalledContexts={default=_PlacementCombatPresenterLogic.BuildPresenterContext(p)}
            p.Units={a={hp=100},b={hp=100}}; applied={}; effects=0
            function p:CreateImpactEffect(t,r,l) effects=effects+1 end
            function p:ApplyCue(f,c)
                table.insert(applied,c)
                if c.remainingHp then self.Units[c.targetId].hp=c.remainingHp end
            end
            function shot(id, authoritative)
                local j={sourceId='s',targetId='a',basic=true,authoritative=authoritative,
                    started=true,duration=.2,elapsed=0,hits={},visual={hitRuid='hit'}}
                p.ImpactJobs[id]=j; return j
            end
            function result(id,kind,hp)
                return {basicAttackId=id,sourceId='s',targetId='a',type=kind,tick=9,
                    remainingHp=hp,amount=10}
            end
        ''')

    def test_overlapping_shots_same_source_tick_are_independent(self):
        self.lua.execute('''
            first=shot('s:basic:1',true); second=shot('s:basic:2',true)
            p:QueueImpact({},result('s:basic:2','DAMAGE',80)); p:DrainImpacts(false)
            assert(second.confirmed and not second.ready and #applied==0)
            p:UpdateImpacts(.2,1)
            assert(second.ready and not first.ready and #applied==1)
            p:QueueImpact({},result('s:basic:1','DAMAGE',60)); p:DrainImpacts(false)
            assert(first.ready and #applied==2 and p.Units.a.hp==60)
        ''')

    def test_pause_and_arrival_do_not_apply_unconfirmed_damage(self):
        self.lua.execute('''
            j=shot('x',true)
            p:UpdateImpacts(0,0); assert(j.elapsed==0)
            p:UpdateImpacts(.4,2); assert(not j.ready and #applied==0)
            p:QueueImpact({},result('x','DAMAGE',70)); p:DrainImpacts(false)
            assert(j.ready and p.Units.a.hp==70 and #applied==1)
        ''')

    def test_melee_preserves_damage_death_end_order(self):
        self.lua.execute('''
            j=shot('sword',false)
            p:QueueImpact({},result('sword','DAMAGE',0))
            p:QueueImpact({}, {type='DEATH',unitId='a',tick=9})
            p:QueueImpact({}, {type='END',tick=9})
            assert(#applied==0)
            p:UpdateImpacts(.2,1)
            assert(#applied==3 and applied[2].type=='DEATH' and applied[3].type=='END')
        ''')

    def test_miss_and_empty_landing_have_no_hit_clip(self):
        self.lua.execute('''
            j=shot('miss',true)
            p:QueueImpact({},result('miss','MISS')); p:DrainImpacts(false)
            p:UpdateImpacts(.2,1)
            assert(j.ready and effects==0 and #applied==1)
            k=shot('empty',true)
            p:CompleteBasicFlight({basicAttackId='empty',type='PROJECTILE_IMPACT',hitCount=0})
            p:UpdateImpacts(.2,1)
            assert(k.ready and effects==0 and p.Units.a.hp==100)
        ''')

    def test_fast_lethal_result_and_end_wait_for_visible_flight(self):
        self.lua.execute('''
            j=shot('fast',true); j.duration=.25
            p:UpdateImpacts(.05,1)
            p:QueueImpact({},result('fast','DAMAGE',0))
            p:QueueImpact({}, {type='DEATH',unitId='a',tick=9})
            p:QueueImpact({}, {type='END',tick=9})
            assert(j.confirmed and not j.ready and #applied==0)
            p:UpdateImpacts(0,0)
            assert(j.elapsed==.05 and p.Units.a.hp==100)
            p:UpdateImpacts(.19,1); assert(#applied==0)
            p:UpdateImpacts(.02,1)
            assert(j.ready and #applied==3 and p.Units.a.hp==0)
            assert(applied[2].type=='DEATH' and applied[3].type=='END')
        ''')

    def test_empty_confirmed_flight_delays_outro_but_skip_releases_it(self):
        self.lua.execute('''
            j=shot('empty',true); j.duration=.25
            p:CompleteBasicFlight({basicAttackId='empty',type='PROJECTILE_IMPACT',hitCount=0})
            p:QueueImpact({}, {type='END',tick=9})
            assert(#applied==0 and not j.ready)
            p:UpdateImpacts(.25,1)
            assert(#applied==1 and applied[1].type=='END' and effects==0)
            k=shot('skip',true)
            p:QueueImpact({},result('skip','DAMAGE',40))
            local ending={type='END',tick=10,suppressAudio=true}
            assert(not p:QueueImpact({},ending)); p:ApplyCue({},ending)
            assert(k.ready and p.Units.a.hp==40 and applied[#applied].type=='END')
        ''')

    def test_skip_flushes_old_results_before_new_result(self):
        self.lua.execute('''
            j=shot('sword',false)
            p:QueueImpact({},result('sword','DAMAGE',80))
            local c=result('later','DAMAGE',40); c.suppressAudio=true
            assert(not p:QueueImpact({},c)); p:ApplyCue({},c)
            assert(#applied==2 and applied[1].suppressAudio and p.Units.a.hp==40)
        ''')

    def test_end_cancels_unresolved_shots_and_releases_jobs(self):
        self.lua.execute('''
            j=shot('orphan',true)
            p:QueueImpact({}, {type='END',tick=9})
            assert(j.ready and #applied==1)
            p:UpdateImpacts(1.1,1); assert(p.ImpactJobs.orphan==nil)
        ''')


class BasicMotionReleaseRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('CombatVisualPresetCatalogLogic')
        self.h.load_class('CombatVisualPresetLogic')
        self.h.lua.execute('_CombatVisualPresetCatalogLogic.Presets={}; _CombatVisualPresetCatalogLogic.Scene={}')
        self.h.load_class('PlacementCombatPresenterLogic', {'BuildPresenterContext'})
        self.h.load_class('PlacementCombatEffectsPresenterLogic', {'GetContext',
            'BeginBasicImpact', 'StartBasicFlight', 'ReleaseBasicMotion', 'BasicAttackVisual',
            'RequestMotion', 'RequestMotionWithCadence', 'PlayManaSkill', 'ApplyMotionPlaybackRate', 'UpdateMotion', 'ObserveMotion', 'CompleteBasicFlight',
            'QueueImpact', 'DrainImpacts', 'UpdateImpacts', 'ResetMonsterPose', 'ReleaseImpactEffect'})
        self.lua = self.h.lua
        import csv
        assets_path = Path(__file__).resolve().parents[4] / 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv'
        with assets_path.open(encoding='utf-8-sig', newline='') as stream:
            assets = {row['assetKey']: row['ruid'] for row in csv.DictReader(stream)}
        self.lua.globals()._PresentationAssetCatalogLogic = self.lua.table_from({'GetRuid': lambda _, key: assets.get(key, '')})
        self.lua.execute('''
            local vector={}
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            function Vector2(x,y) return setmetatable({x=x,y=y},vector) end
            vector.__add=function(a,b) return Vector2(a.x+b.x,a.y+b.y) end
            vector.__sub=function(a,b) return Vector2(a.x-b.x,a.y-b.y) end
            vector.__mul=function(a,b) return Vector2(a.x*b,a.y*b) end
            SpriteAnimClipPlayType={Onetime='once'}; ActionStateChangedEvent={}
            _CombatReplayDirectorLogic={IsPaused=false,ReplayStepSeconds=.05}
            _EntityService={Destroy=function(self,e) e.destroyed=true end}
            _PlacementCombatGridLogic={Cell=function() return {x=200,y=0} end}
            body={ConnectEvent=function(self,event,fn) self.callback=fn; return fn end}
            _AvatarMotionPresenterLogic={PlayBasicAttack=function(self,actor,kind,ordinal,rate)
                lastProjectileKind=kind
                lastMotionRate=rate
                motionStarts=(motionStarts or 0)+1
                body.callback({PlayType='once'})
            end}
            p=_PlacementCombatEffectsPresenterLogic; p.ImpactJobs={}; p.ImpactQueues={}; p.ImpactEffects={}
            p.BasicProjectileMinSeconds=.25; p.Generation=0
            p.InstalledContexts={default=_PlacementCombatPresenterLogic.BuildPresenterContext(p)}
            local function actor()
                return {UITransformComponent={anchoredPosition=Vector2(0,0),RectSize=Vector2(100,100)},
                    AvatarGUIRendererComponent={GetBodyEntity=function() return body end}}
            end
            source={entity=actor(),hp=100,avatar=true,basicMotion='heal'}
            target={entity=actor(),hp=100,avatar=false}
            p.Units={s=source,a=target}; launches=0; applied={}
            function p:RestoreLocomotion() end
            function p:CreateImpactEffect()
                launches=launches+1
                return {UITransformComponent={anchoredPosition=Vector2(0,0)},SpriteGUIRendererComponent={}}
            end
            function p:ApplyCue(f,c) table.insert(applied,c) end
            function windup(id)
                p:BeginBasicImpact({type='WINDUP',basicAttackId=id,basicProjectile=true,sourceId='s',targetId='a'})
                local j=p.ImpactJobs[id]
                p:RequestMotion('s',source,'ATTACK','a','',j)
                return j
            end
            function launch(id)
                p:BeginBasicImpact({type='PROJECTILE',basicAttackId=id,sourceId='s',targetId='a',flightTicks=1,landingCell=2})
            end
        ''')

    def test_launch_does_not_wait_for_missing_native_end(self):
        self.lua.execute('''
            j=windup('x'); launch('x')
            assert(j.started and launches==1 and source.motionKind=='ATTACK')
            p:CompleteBasicFlight({basicAttackId='x'})
            p:UpdateImpacts(.24,1); assert(not j.ready)
            p:UpdateImpacts(.01,1); assert(j.ready)
            body.callback({PlayType='loop'}); assert(launches==1)
        ''')

    def test_art_scene_owns_its_clock_without_unpausing_the_dungeon(self):
        self.lua.execute('''
            local context=p.InstalledContexts.default
            context.IsPreview=true;p.PreviewContext=context
            _CombatReplayDirectorLogic.IsPaused=true
            j=windup('preview');launch('preview')
            assert(j.started and source.motionKind=='ATTACK')
            p:UpdateMotion('s',source,.1)
            assert(source.motionElapsed>.09 and _CombatReplayDirectorLogic.IsPaused)
            p.PreviewContext=nil;context.IsPreview=nil
            local elapsed=source.motionElapsed
            p:UpdateMotion('s',source,.1)
            assert(source.motionElapsed==elapsed and _CombatReplayDirectorLogic.IsPaused)
        ''')

    def test_native_end_before_launch_and_duplicate_cues_emit_once(self):
        self.lua.execute('''
            j=windup('x'); body.callback({PlayType='loop'})
            assert(not j.started and launches==0)
            launch('x'); launch('x'); body.callback({PlayType='loop'})
            assert(j.started and launches==1)
        ''')

    def test_three_overlapping_attacks_each_launch_despite_one_motion_slot(self):
        self.lua.execute('''
            first=windup('one'); launch('one')
            second=windup('two'); launch('two')
            third=windup('three'); launch('three')
            assert(first.started and second.started and third.started and launches==3)
            body.callback({PlayType='loop'}); p:UpdateMotion('s',source,.01)
            assert(launches==3)
        ''')

    def test_pause_holds_launch_and_resume_starts_once(self):
        self.lua.execute('''
            j=windup('x'); _CombatReplayDirectorLogic.IsPaused=true; launch('x')
            body.callback({PlayType='loop'}); p:UpdateImpacts(0,0)
            assert(not j.started and launches==0)
            _CombatReplayDirectorLogic.IsPaused=false
            p:UpdateImpacts(.02,1); p:UpdateMotion('s',source,.02)
            assert(j.started and launches==1)
        ''')

    def test_skip_cancels_reserved_shot_and_late_launch_cannot_respawn(self):
        self.lua.execute('''
            skipped=windup('skip')
            p:QueueImpact({}, {type='END',suppressAudio=true})
            launch('skip'); body.callback({PlayType='loop'})
            assert(skipped.ready and launches==0)
        ''')

    def test_bow_and_staff_use_distinct_projectiles(self):
        self.lua.execute('''
            local bow=p:BasicAttackVisual(true,'ARROW')
            local staff=p:BasicAttackVisual(true,'MAGIC')
            assert(bow.arrow and not staff.arrow and bow.projectileRuid~=staff.projectileRuid)
            p:BeginBasicImpact({type='WINDUP',basicAttackId='legacy',basicProjectile=true,
                skillId='BASIC_ATTACK',sourceId='s',targetId='a'})
            assert(p.ImpactJobs.legacy.visual.arrow)
            p:BeginBasicImpact({type='WINDUP',basicAttackId='bow',basicProjectile=true,
                projectileKind='ARROW',sourceId='s',targetId='a'})
            local job=p.ImpactJobs.bow
            p:RequestMotion('s',source,'ATTACK','a','',job)
            assert(lastProjectileKind=='ARROW')
            launch('bow'); assert(job.started and job.effect.UITransformComponent.UIRotation~=nil)
        ''')

    def test_bow_basic_shoots_the_plain_arrow_item_unsquashed(self):
        # 81c583... is a purple skill arrow effect; bow basics show MSW's plain "bow arrow" item clip.
        self.lua.execute('''
            local bow=p:BasicAttackVisual(true,'ARROW')
            assert(bow.projectileRuid=='2ddccada5b02442897c557596d0cfdc6', bow.projectileRuid)
            p:BeginBasicImpact({type='WINDUP',basicAttackId='plain',basicProjectile=true,
                projectileKind='ARROW',sourceId='s',targetId='a'})
            launch('plain')
            local scale=p.ImpactJobs.plain.effect.SpriteGUIRendererComponent.LocalScale
            assert(scale.x==scale.y, tostring(scale.x)..','..tostring(scale.y))
        ''')

    def test_melee_physical_basic_does_not_forward_arrow_kind(self):
        # The server gives every non-magical basic skill projectileKind=ARROW, including melee
        # swords. Only authoritative projectile shots may forward it, or swords play the bow shot.
        self.lua.execute('''
            p:BeginBasicImpact({type='WINDUP',basicAttackId='sword',basicProjectile=false,
                projectileKind='ARROW',skillId='BASIC_ATTACK',sourceId='s',targetId='a'})
            local job=p.ImpactJobs.sword
            assert(job.authoritative==false and job.projectileKind=='ARROW')
            lastProjectileKind=nil
            p:RequestMotion('s',source,'ATTACK','a','',job)
            assert(lastProjectileKind=='')
        ''')

    def test_attack_cadence_changes_native_rate_and_combines_replay_speed_once(self):
        self.lua.execute('''
            p:RequestMotionWithCadence('s',source,'ATTACK','a','',nil,500)
            assert(source.motionPlayRate==2 and lastMotionRate==2 and source.entity.AvatarGUIRendererComponent.PlayRate==1)
            p:ApplyMotionPlaybackRate(source,2,2)
            assert(source.entity.AvatarGUIRendererComponent.PlayRate==2 and lastMotionRate==2)
            p:ApplyMotionPlaybackRate(source,0,0)
            assert(source.entity.AvatarGUIRendererComponent.PlayRate==0)
            source.motionFinished=true; p:ApplyMotionPlaybackRate(source,1,1)
            assert(source.entity.AvatarGUIRendererComponent.PlayRate==1)
            source.motionKind=nil; source.motionStartWait=0
            _CombatReplayDirectorLogic.Speed=2
            p:RequestMotionWithCadence('s',source,'ATTACK','a','',nil,500)
            assert(lastMotionRate==4 and source.motionPlayRate==2)
            assert(source.entity.AvatarGUIRendererComponent.PlayRate==2)
            _CombatReplayDirectorLogic.Speed=1
            source.motionKind=nil; source.motionStartWait=0
            p:RequestMotionWithCadence('s',source,'ATTACK','a','',nil,1500)
            assert(math.abs(lastMotionRate-2/3)<1e-9)
            source.motionKind=nil; source.motionStartWait=0
            _MonsterSkillCatalogLogic={GetPresentation=function() end}
            _UniqueSkillEvolutionCatalogLogic={GetPresentation=function() end}
            _SkillSourceCatalogLogic={GetFirstJobPresentation=function() end}
            p.PlayManaSkill=function() end
            p:RequestMotionWithCadence('s',source,'SKILL','a','',nil,500)
            assert(source.entity.AvatarGUIRendererComponent.PlayRate==1)
        ''')

    def test_pending_attacks_keep_own_speed_and_hit_stop_freezes_watchdog(self):
        self.lua.execute('''
            p:RequestMotionWithCadence('s',source,'ATTACK','a','',nil,1000)
            p:RequestMotionWithCadence('s',source,'ATTACK','a','',nil,250)
            assert(source.pendingMotion.basicIntervalMs==250 and source.motionPlayRate==1)
            source.hitStop=.1; p:UpdateMotion('s',source,.1)
            assert(source.motionElapsed==0)
            source.hitStop=0; body.callback({PlayType='loop'}); p:UpdateMotion('s',source,.01)
            assert(source.motionKind==nil and source.pendingMotion~=nil)
            p:UpdateMotion('s',source,.49)
            assert(source.motionPlayRate==2 and lastMotionRate==2 and source.entity.AvatarGUIRendererComponent.PlayRate==1)
            p:UpdateMotion('s',source,1.49); assert(source.motionKind=='ATTACK')
            p:UpdateMotion('s',source,.02); assert(source.motionKind==nil and source.motionPlayRate==nil)
            source.entity.SpriteGUIRendererComponent={}
            source.avatar=false; source.motionKind='ATTACK'; source.motionPlayRate=2; source.motionFinished=false
            -- a23a64a6a: sprite clips also multiply the authored shared/species clip rate once.
            local clip=p:MonsterClipRate(source)
            assert(clip>0)
            p:ApplyMotionPlaybackRate(source,1.5,1.5)
            assert(math.abs(source.entity.SpriteGUIRendererComponent.PlayRate-3*clip)<1e-9)
            source.dead=true; p:ApplyMotionPlaybackRate(source,2,1.5)
            assert(math.abs(source.entity.SpriteGUIRendererComponent.PlayRate-1.5*clip)<1e-9)
        ''')

    def test_ten_shots_keep_ten_projectiles_hits_and_numbers_with_two_body_motions(self):
        self.lua.execute('''
            local fontCalls=0
            local projectiles=0
            local create=p.CreateImpactEffect
            function p:CreateImpactEffect(t,ruid,loop)
                if loop then projectiles=projectiles+1 end
                return create(self,t,ruid,loop)
            end
            function p:ApplyCue(f,c)
                table.insert(applied,c)
                if c.type=='DAMAGE' then fontCalls=fontCalls+1; target.hp=c.remainingHp end
            end
            motionStarts=0
            for i=1,10 do
                local id='fast:'..i
                p:BeginBasicImpact({type='WINDUP',basicAttackId=id,basicProjectile=true,
                    sourceId='s',targetId='a',skillId='BASIC_ATTACK',projectileKind='ARROW'})
                local j=p.ImpactJobs[id]
                p:RequestMotionWithCadence('s',source,'ATTACK','a','',j,100)
                launch(id)
                p:QueueImpact({}, {type='DAMAGE',basicAttackId=id,sourceId='s',targetId='a',
                    amount=1,remainingHp=100-i})
                if i<10 then
                    if source.motionKind and source.motionElapsed+.2>=.8 then
                        body.callback({PlayType='loop'})
                    end
                    p:UpdateMotion('s',source,.1)
                    p:UpdateImpacts(.1,1)
                end
            end
            p:UpdateImpacts(.5,1)
            assert(motionStarts==2, motionStarts)
            assert(projectiles==10,projectiles)
            assert(fontCalls==10 and #applied==10 and target.hp==90, fontCalls)
            assert(lastMotionRate==2)
        ''')

    def test_new_body_motion_waits_for_pause_and_hit_stop_without_losing_request(self):
        self.lua.execute('''
            motionStarts=0
            _CombatReplayDirectorLogic.IsPaused=true
            p:RequestMotionWithCadence('s',source,'ATTACK','a','',nil,100)
            assert(motionStarts==0 and source.pendingMotion~=nil)
            p:UpdateMotion('s',source,1); assert(motionStarts==0)
            _CombatReplayDirectorLogic.IsPaused=false; source.hitStop=.2
            p:UpdateMotion('s',source,1); assert(motionStarts==0)
            source.hitStop=0; p:UpdateMotion('s',source,.01)
            assert(motionStarts==1 and lastMotionRate==2 and source.pendingMotion==nil)
        ''')

    def test_skill_body_uses_replay_speed_without_resetting_independent_effects(self):
        self.lua.execute('''
            local rate
            _AvatarMotionPresenterLogic.PlaySkillAction=function(self,actor,action,value)
                rate=value; return true
            end
            _CombatReplayDirectorLogic.Speed=2
            source.motionVisual={sourceKind='ACTIVE',coreAction='heal'}
            source.chargeEffect={Enable=true}; source.skillEffect={Enable=true}
            p:PlayManaSkill('s',source,'a')
            assert(rate==2)
            assert(source.chargeEffect.Enable and source.skillEffect.Enable)
            assert(source.pendingSkillVisual==nil)
        ''')


class BasicServerMetadataRegression(unittest.TestCase):
    def test_windup_exports_weapon_haste_slow_and_tick_rounded_cadence(self):
        h = create_harness()
        h.load_class('HeadlessCombatActionLogic', {'StepUnitsAdvanceUnitHandleDecision', 'ScaleBasicCooldownTicks'})
        h.lua.execute('''
            _PlacementCombatManaLogic={TryCast=function() return false end}
            _CombatRuntimeCatalogLogic={GetInteger=function() return 1000 end}
            _CombatStatusLogic={Bucket=function(_,unit) return unit.statuses end}
            _CombatColliderLogic={IsTargetInAttackBox=function() return true end,
                ResolveHitType=function() return 'SINGLE' end}
            local skill={id='BASIC',cooldownTicks=20,windupTicks=1,recoveryTicks=1,effect={kind='DAMAGE'}}
            local unit={id='s',basicSkill=skill,statuses={}}
            local target={id='t',alive=true}
            local ctx={tick=10,basisPoints=10000,stepMs=50,decisionIntervalTicks=1}
            ctx.selectAction=function() return skill end
            ctx.selectTarget=function() return target end
            ctx.findUnitById=function() return target end
            ctx.setState=function() end
            local cue
            ctx.pushCue=function(c) if c.type=='WINDUP' then cue=c end end
            local function check(expected)
                local originalCooldown=skill.cooldownTicks
                unit.nextDecisionTick=0
                _HeadlessCombatActionLogic:StepUnitsAdvanceUnitHandleDecision(ctx,unit)
                assert(cue.basicMotionIntervalMs==expected, cue.basicMotionIntervalMs)
                assert(skill.cooldownTicks==originalCooldown and skill.windupTicks==1)
            end
            check(1000)
            unit.uniqueHasteBp=2000; check(800)
            unit.v2AttackSpeedBp=10000; check(400)
            unit.statuses.SLOW={magnitudeBp=5000}; check(600)
            unit.uniqueHasteBp=0; unit.v2AttackSpeedBp=0; unit.statuses={}
            skill.cooldownTicks=16; check(800)
            unit.v2AttackSpeedBp=5000
            unit.nextDecisionTick=0
            _HeadlessCombatActionLogic:StepUnitsAdvanceUnitHandleDecision(ctx,unit)
            -- 16 ticks at +50% speed is 10.67 ticks: the fraction carries to later attacks
            -- (10, 11, 11 = 32 ticks for 3 attacks) instead of always rounding up to 11.
            assert(cue.basicMotionIntervalMs==500, cue.basicMotionIntervalMs)
            local carried={}
            for i=1,3 do carried[i]=_HeadlessCombatActionLogic:ScaleBasicCooldownTicks(unit,16,10000,true) end
            assert(carried[1]==10 and carried[2]==11 and carried[3]==11, table.concat(carried,','))
            unit.v2AttackSpeedBp=0; unit.basicHasteRemainder=nil
            assert(_HeadlessCombatActionLogic:ScaleBasicCooldownTicks(unit,16,10000,true)==16)
            unit.statAttackSpeedBp=1000
            local total=0
            for i=1,11 do total=total+_HeadlessCombatActionLogic:ScaleBasicCooldownTicks(unit,22,10000,true) end
            assert(total==220, total)
        ''')

    def test_derived_skill_effect_does_not_inherit_basic_presentation(self):
        h = create_harness()
        h.load_class('HeadlessCombatEffectLogic', {'ApplyDamageKindEffect'})
        h.load_class('HeadlessCombatHitPipelineLogic')
        h.load_class('HeadlessCombatDamageResolutionLogic', {'ApplyDerivedDamage', 'ResolveDamageKindModifiers'})
        h.lua.execute('''
            local p=_HeadlessCombatEffectLogic
            _CombatDamageCalculationLogic={ResolveDamageKindModifiers=function() return {hit=false} end}
            _MonsterSkillV2PassiveLogic={ModifyEffect=function(self,source,effect) return effect end,Miss=function() end}
            _HeadlessCombatResultLogic={PushCue=function(s,c,q) table.insert(c,q) end, NextRandom=_HeadlessCombatResultLogic.NextRandom}
            local cues={}
            p:ApplyDamageKindEffect({id='s'},{id='t'},
                {basicAttackId='x'}, {},{},cues,10,{},10000)
            p:ApplyDamageKindEffect({id='s'},{id='t'},
                {basicAttackId='x',evolutionDerived=true}, {},{},cues,10,{},10000)
            assert(cues[1].basicAttackId=='x' and cues[2].basicAttackId==nil)
        ''')

    def test_overlapping_action_snapshots_survive_source_death(self):
        h = create_harness()
        h.load_class('HeadlessCombatActionLogic', {'StepUnitsAdvanceUnitHandleWindup', 'ScaleBasicCooldownTicks'})
        h.load_class('HeadlessCombatEffectLogic', {'ApplyProjectileKindEffects', 'LandProjectiles'})
        h.lua.execute('''
            _CombatRuntimeCatalogLogic={GetInteger=function(s,k) return 64 end}
            _CombatSpatialCatalogLogic={GetInteger=function(s,k) return 1000 end, GetDeploymentRules=function() return authoredCombatDeployment end}
            _PlacementCombatGridLogic={Distance=function(s,a,b) return 3 end}
            _CombatColliderLogic={
                AttackInterval=function() return {minX=0,maxX=3} end,
                ResolveHitType=function() return 'SINGLE' end,
                ResolveMaxTargets=function() return 1 end,
                CollectProjectileHitTargets=function(s,u,source,p,skill)
                    assert(skill.effect.basicAttackId==p.impact.basicAttackId)
                    return {targets={u[2]},interval={minX=0,maxX=3}}
                end}
            _HeadlessCombatResultLogic={PushCue=function(s,c,q) table.insert(c,q) end, NextRandom=_HeadlessCombatResultLogic.NextRandom}
            _HeadlessCombatUnitTargetLogic={GetUnitById=function(s,u,id) return u[1] end}
            local effectLogic=_HeadlessCombatEffectLogic
            applied={}
            function effectLogic:ApplyEffect(c)
                if c.effect.kind=='SPAWN_PROJECTILE' then
                    self:ApplyProjectileKindEffects(c.source,c.target,c.effect,c.units,c.projectiles,c.cues,c.tick,c.rng,c.coverage,c.depth)
                else table.insert(applied,c.effect.basicAttackId) end
            end
            local skill={id='BASIC_MAGIC',targetRule='NEAREST',projectile=true,
                projectileKind='MAGIC',projectileSpeedMilliPerTick=1000,
                effect={kind='DAMAGE',coefficientBp=10000},recoveryTicks=1,cooldownTicks=20}
            local source={id='s',cell=1,positionMilli=0,bodyWidthMilli=1,basicSkill=skill,
                statuses={},cooldownUntil={},state='WINDUP',stateUntil=10,pendingSkill=skill,
                pendingTargetId='t',pendingBasicAttackId='s:basic:9'}
            local target={id='t',alive=true,cell=4,positionMilli=3}
            local ctx={units={source,target},projectiles={},cues={},tick=10,rng={},coverage={},
                basisPoints=10000,activePadding=1,activeFloorBp=1}
            ctx.setState=function(u,state,t) u.state=state; u.stateUntil=t end
            ctx.pushCue=function(c) table.insert(ctx.cues,c) end
            _HeadlessCombatActionLogic:StepUnitsAdvanceUnitHandleWindup(ctx,source)
            source.state='WINDUP'; source.stateUntil=11; source.pendingSkill=skill
            source.pendingBasicAttackId='s:basic:10'; ctx.tick=11
            _HeadlessCombatActionLogic:StepUnitsAdvanceUnitHandleWindup(ctx,source)
            assert(skill.effect.basicAttackId==nil)
            assert(#ctx.projectiles==2 and ctx.projectiles[1].landingTick==13 and ctx.projectiles[2].landingTick==14)
            assert(ctx.projectiles[1].impact.basicAttackId=='s:basic:9')
            assert(ctx.projectiles[2].impact.basicAttackId=='s:basic:10')
            source.alive=false
            effectLogic:LandProjectiles(ctx.units,ctx.projectiles,ctx.cues,13,{}, {})
            effectLogic:LandProjectiles(ctx.units,ctx.projectiles,ctx.cues,14,{}, {})
            assert(#ctx.projectiles==0 and applied[1]=='s:basic:9' and applied[2]=='s:basic:10')
            assert(ctx.cues[2].basicAttackId=='s:basic:9' and ctx.cues[2].landingCell==4)
            assert(ctx.cues[5].type=='PROJECTILE_IMPACT' and ctx.cues[5].basicAttackId=='s:basic:9')
        ''')


if __name__ == '__main__':
    unittest.main()
