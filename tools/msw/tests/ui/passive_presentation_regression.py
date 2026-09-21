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
            'MonsterSkillCombatLogic': {'Cue', 'Buff'},
            'UniqueSkillEvolutionCombatLogic': {'Cue', 'Heal'},
            'PlacementCombatPresenterLogic': {'PlayPassiveEffect', 'UpdatePassiveEffects',
                'ReleasePassiveEffects', 'ResetSkillEffect', 'UpdateSkillEffectLifetime'},
        }.items():
            self.h.load_class(name, only=methods)
        self.h.lua.execute('''
            isvalid=function(x) return x~=nil and not x.destroyed end
            _CombatRuntimeCatalogLogic={GetInteger=function() return 100 end}
            _HeadlessCombatResultLogic={PushCue=function(self,out,cue) table.insert(out,cue) end}
            source={id='A',hp=50,maxHp=100,mp=0,maxMp=0,shieldStacks={},alive=true,
                evolution={rule={stageSkillId='unique_v2_test_s1'},lastAction='attack'}}
            target={id='B'}; cues={}
            ctx={source=source,units={source,target},cues=cues,tick=1}
            _HeadlessCombatEffectLogic={ApplyHealKindEffect=function(self,s,t,e)
                t.hp=math.min(t.maxHp,t.hp+e.baseHeal) end}
            p=_PlacementCombatPresenterLogic
            record={entity={Id='A'},mp=0,motionKind='ATTACK',moving=true,avatar=true,
                chargeEffect={Enable=true},skillEffect={Enable=true},passiveLayers={}}
            victim={entity={Id='B'}}
            function layer()
                local entity=record.entity
                local fx=function() return {Parent=entity,Enable=false,Destroy=function(self) self.destroyed=true end} end
                return {entity=entity,chargeEffect=fx(),skillEffect=fx()}
            end
            for i=1,8 do table.insert(record.passiveLayers,layer()) end
            p.PlaySkillEffectClips=function(self,l,t,v) l.effectAge=0;l.chargeEffect.Enable=true;l.target=t end
            p.ShowPassiveIcon=function() end
            p.ReleaseMotion=function() end
            p.UpdateSkillProjectile=function() end
            visual={name='passive'}
        ''')

    def runlua(self, code):
        self.h.lua.execute(code)

    def test_server_throttle_keeps_targets_and_does_not_touch_mp(self):
        self.runlua('''
            local m=_PlacementCombatManaLogic
            m:PushPassiveCue(source,target,'s','HIT',cues,1)
            m:PushPassiveCue(source,target,'s','HIT',cues,2)
            m:PushPassiveCue(source,{id='C'},'s','HIT',cues,2)
            m:PushPassiveCue(source,target,'s','HIT',cues,9)
            assert(#cues==3 and source.mp==0 and source.maxMp==0)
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
            _MonsterSkillCombatLogic.Ticks=function() return 10 end
            local state={id='monster',p={durationSec=1,healBp=1000,shieldBp=1000,valueBp=1000}}
            _HeadlessCombatEffectLogic.ApplyEffect=function() end
            _MonsterSkillCombatLogic:Buff(source,state,'HEAL',{},cues,1)
            _MonsterSkillCombatLogic:Buff(source,state,'ADD_SHIELD',{},cues,1)
            assert(#cues==0)
            _HeadlessCombatEffectLogic.ApplyEffect=function(self,c) c.target.hp=c.target.hp+1 end
            _MonsterSkillCombatLogic:Buff(source,state,'HEAL',{},cues,1)
            assert(#cues==1 and cues[1].eventKind=='MONSTER_PROC')
        ''')

    def test_passive_does_not_interrupt_active_motion_or_effects(self):
        self.runlua('''
            assert(p:PlayPassiveEffect(record,victim,visual,'s','HIT'))
            assert(record.motionKind=='ATTACK' and record.moving and record.mp==0)
            assert(record.chargeEffect.Enable and record.skillEffect.Enable)
            assert(record.passiveLayers[1].target==victim)
            assert(not p:PlayPassiveEffect(record,victim,visual,'s','HIT'))
            assert(p:PlayPassiveEffect(record,victim,visual,'other','HIT'))
            p:UpdatePassiveEffects(record,.75)
            assert(p:PlayPassiveEffect(record,victim,visual,'s','HIT'))
        ''')

    def test_pool_is_bounded_and_death_target_is_ignored(self):
        self.runlua('''
            for i=1,8 do assert(p:PlayPassiveEffect(record,victim,visual,tostring(i),'HIT')) end
            assert(not p:PlayPassiveEffect(record,victim,visual,'overflow','HIT'))
            p:UpdatePassiveEffects(record,8)
            assert(p:PlayPassiveEffect(record,victim,visual,'reused','HIT'))
            victim.dead=true
            assert(not p:PlayPassiveEffect(record,victim,visual,'dead','HIT'))
            assert(#record.passiveLayers==8)
        ''')

    def test_cleanup_destroys_passive_clones_only(self):
        self.runlua('''
            local old=record.passiveLayers
            p:ReleasePassiveEffects(record)
            assert(record.passiveLayers==nil and record.passiveLast==nil)
            for _,l in ipairs(old) do assert(l.chargeEffect.destroyed and l.skillEffect.destroyed) end
            assert(record.chargeEffect.Enable and record.skillEffect.Enable and record.motionKind=='ATTACK')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
