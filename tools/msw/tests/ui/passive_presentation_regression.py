"""Production passive cue/presenter methods with deterministic native ports."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class PassivePresentation(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name, methods in {
            'PlacementCombatManaLogic': {'PushPassiveCue', 'SecondsToTicks'},
            'CombatManaStateLogic': {'PushPassiveCue', 'SecondsToTicks'},
            'MonsterSkillV2PassiveLogic': {'Cue', 'ApplyPassiveVital'},
            'CombatDamageCalculationLogic': {'CaptureSkillMetadata'},
            'UniqueSkillEvolutionCombatLogic': {'Cue', 'Heal', 'ExecutionContext'},
            'PlacementCombatEffectsPresenterLogic': {'GetContext', 'PlayPassiveEffect', 'AcquireSkillEffectLayer',
                'RequestMotion', 'PresentIndependentSkill', 'UpdatePassiveEffects', 'ReleasePassiveEffects', 'ResetSkillEffect', 'UpdateSkillEffectLifetime'},
        }.items():
            self.h.load_class(name, only=methods)
        self.h.lua.execute('''
            isvalid=function(x) return x~=nil and not x.destroyed end
            function Vector2(x,y) return {x=x,y=y} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            _CombatRuntimeCatalogLogic={GetInteger=function() return 100 end}
            _HeadlessCombatResultLogic={PushCue=function(self,out,cue) table.insert(out,cue) end}
            source={id='A',hp=50,maxHp=100,mp=0,maxMp=0,shieldStacks={},alive=true,
                evolution={rule={stageSkillId='unique_v2_test_s1'},lastAction='attack'}}
            target={id='B'}; cues={}
            ctx={source=source,state=source.evolution,units={source,target},cues=cues,tick=1}
            _HeadlessCombatVitalEffectLogic={ApplyHealKindEffect=function(self,s,t,e)
                t.hp=math.min(t.maxHp,t.hp+e.baseHeal) end}
            _HeadlessCombatEffectLogic={}
            p=_PlacementCombatEffectsPresenterLogic
            record={entity={Id='A'},hp=100,mp=0,motionKind='ATTACK',moving=true,avatar=true,
                chargeEffect={Enable=true},skillEffect={Enable=true},passiveLayers={}}
            victim={entity={Id='B'}}
            function layer()
                local entity=record.entity
                local fx=function() return {Parent=entity,Enable=false,
                    UITransformComponent={},
                    ConnectEvent=function(self,e,fn) self.callback=fn; return fn end,
                    Destroy=function(self) self.destroyed=true end} end
                return {entity=entity,chargeEffect=fx(),skillEffect=fx()}
            end
            for i=1,8 do table.insert(record.passiveLayers,layer()) end
            p.PlaySkillEffectClips=function(self,l,t,v) l.effectAge=0;l.chargeEffect.Enable=true;l.target=t end
            p.ShowPassiveIcon=function() end
            p.ReleaseMotion=function() end
            p.UpdateSkillProjectile=function() end
            p.ClonePassiveSprite=function() return layer().chargeEffect end
            SpriteGUIAnimPlayerEndEvent={}
            visual={name='passive'}
        ''')

    def runlua(self, code):
        self.h.lua.execute(code)

    def test_server_keeps_fast_procs_and_deduplicates_only_same_tick_kind_target(self):
        self.runlua('''
            local m=_PlacementCombatManaLogic
            m:PushPassiveCue(source,target,'s','HIT',cues,1)
            m:PushPassiveCue(source,target,'s','HIT',cues,2)
            m:PushPassiveCue(source,target,'s','HIT',cues,2)
            m:PushPassiveCue(source,{id='C'},'s','HIT',cues,2)
            m:PushPassiveCue(source,target,'s','HIT',cues,9)
            assert(#cues==4 and source.mp==0 and source.maxMp==0)
            assert(cues[1].unitId=='A' and cues[1].targetId=='B' and cues[1].visualSkillId=='s')
        ''')

    def test_healing_always_applies_but_overheal_does_not_animate(self):
        self.runlua('''
            local e=_UniqueSkillEvolutionCombatLogic
            e:Heal(ctx,10); e:Heal(ctx,10)
            assert(source.hp==70 and #cues==1)
            ctx.tick=9;source.hp=100;e:Heal(ctx,10)
            assert(#cues==1 and source.hp==100)
            source.hp=95;e:Heal(ctx,10)
            assert(source.hp==100 and #cues==2 and cues[2].eventKind=='HEAL')
        ''')

    def test_monster_buff_cue_requires_actual_heal_or_shield(self):
        self.runlua('''
            _CombatSkillPrimitiveLogic.Ticks=function() return 10 end
            local state={id='monster',p={passive='LOW_HEAL_SHIELD',durationSec=1,healBp=1000,shieldBp=1000,valueBp=1000}}
            _HeadlessCombatVitalEffectLogic.ApplyHealKindEffect=function() end
            _HeadlessCombatVitalEffectLogic.ApplyBuffKindEffects=function() end
            _MonsterSkillV2PassiveLogic:ApplyPassiveVital(source,state,'HEAL',{},cues,1)
            _MonsterSkillV2PassiveLogic:ApplyPassiveVital(source,state,'ADD_SHIELD',{},cues,1)
            assert(#cues==0)
            _HeadlessCombatVitalEffectLogic.ApplyHealKindEffect=function(self,s,t,e) t.hp=t.hp+1 end
            _MonsterSkillV2PassiveLogic:ApplyPassiveVital(source,state,'HEAL',{},cues,1)
            assert(#cues==1 and cues[1].eventKind=='MONSTER_PROC')
        ''')

    def test_passive_does_not_interrupt_active_motion_or_effects(self):
        self.runlua('''
            assert(p:PlayPassiveEffect(record,victim,visual,'s','HIT'))
            assert(record.motionKind=='ATTACK' and record.moving and record.mp==0)
            assert(record.chargeEffect.Enable and record.skillEffect.Enable)
            assert(record.passiveLayers[1].target==victim)
            assert(p:PlayPassiveEffect(record,victim,visual,'s','HIT'))
            assert(p:PlayPassiveEffect(record,victim,visual,'other','HIT'))
            p:UpdatePassiveEffects(record,.75)
            assert(p:PlayPassiveEffect(record,victim,visual,'s','HIT'))
        ''')

    def test_pool_preserves_more_than_eight_effects_reuses_completed_layers_and_ignores_dead_targets(self):
        self.runlua('''
            for i=1,8 do assert(p:PlayPassiveEffect(record,victim,visual,tostring(i),'HIT')) end
            assert(p:PlayPassiveEffect(record,victim,visual,'overflow','HIT'))
            p:UpdatePassiveEffects(record,8)
            assert(p:PlayPassiveEffect(record,victim,visual,'reused','HIT'))
            victim.dead=true
            assert(not p:PlayPassiveEffect(record,victim,visual,'dead','HIT'))
            assert(#record.passiveLayers==9)
        ''')

    def test_cleanup_destroys_passive_clones_only(self):
        self.runlua('''
            local old=record.passiveLayers
            p:ReleasePassiveEffects(record)
            assert(record.passiveLayers==nil and record.passiveLast==nil)
            for _,l in ipairs(old) do assert(l.chargeEffect.destroyed and l.skillEffect.destroyed) end
            assert(record.chargeEffect.Enable and record.skillEffect.Enable and record.motionKind=='ATTACK')
        ''')

    def test_ten_cast_effects_start_while_body_motion_is_busy_without_replacing_prior_casts(self):
        self.runlua('''
            p.InstalledContexts={default={GetGeneration=function() return 0 end,
                GetUnits=function() return {B=victim} end}}
            _MonsterSkillCatalogLogic={GetPresentation=function() return visual end}
            p.ShowCue=function() end
            p.RequestMotionWithCadence=function() end
            local effects,flights=0,0
            p.PlaySkillEffectClips=function(self,l,t,v)
                effects=effects+1; l.effectAge=0; l.chargeEffect.Enable=true
                assert(v.projectileRuid=='' and v.hitRuid=='')
            end
            p.StartImpact=function(self,job) flights=flights+1; job.started=true end
            for i=1,10 do
                local job={sourceId='A',targetId='B',started=false}
                p:RequestMotion('A',record,'SKILL','B','cast',job)
                assert(job.started)
            end
            assert(effects==10 and flights==10 and #record.passiveLayers==10)
            assert(record.motionKind=='ATTACK' and record.moving and record.mp==0)
            for _,l in ipairs(record.passiveLayers) do assert(l.chargeEffect.Enable) end
        ''')

    def test_missing_skill_visual_does_not_hold_its_damage_impact(self):
        self.runlua('''
            p.InstalledContexts={default={GetGeneration=function() return 0 end,
                GetUnits=function() return {B=victim} end}}
            _MonsterSkillCatalogLogic={GetPresentation=function() end}
            _UniqueSkillEvolutionCatalogLogic={GetPresentation=function() end}
            _SkillSourceCatalogLogic={GetFirstJobPresentation=function() end}
            local job={started=false}
            p.StartImpact=function(self,j) j.started=true; j.ready=true end
            p:PresentIndependentSkill('A',record,'B','missing',job)
            assert(job.started and job.ready)
            assert(record.motionKind=='ATTACK')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
