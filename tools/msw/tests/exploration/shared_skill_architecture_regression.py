"""Shared status lifecycle, capability queries and executable effect registration."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import skill_synergy_contract_regression as fixture


class SharedSkillArchitecture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.SkillSynergyContract.setUpClass()
        cls.rules = fixture.SkillSynergyContract.rules
        cls.unique_rules = fixture.SkillSynergyContract.unique_rules

    def setUp(self):
        fixture.SkillSynergyContract.setUp(self)

    def test_shared_buckets_have_one_row_identity_and_independent_bonus_expiry(self):
        self.h.lua.execute('''
            fresh()
            _CombatStatusLogic:ApplyBonus(a,'ONE',{attack=20},10)
            _CombatStatusLogic:ApplyBonus(a,'TWO',{attack=30},20)
            local state=_CombatStatusLogic:State(a)
            assert(state.channels.BONUS==a.uniqueTimedBonuses and a.attack==150)
            _CombatStatusLogic:ApplyBonus(a,'ONE',{attack=40},15)
            assert(a.attack==170)
            _CombatStatusLogic:Expire(a,'BONUS',cues,15)
            assert(a.attack==130 and a.uniqueTimedBonuses.TWO~=nil)
            _CombatStatusLogic:Expire(a,'BONUS',cues,20);assert(a.attack==100)
        ''')

    def test_runtime_effect_schema_matches_authoring_cases_and_accepts_shipped_catalog(self):
        import json
        cases=json.loads((fixture.fixture.ROOT/'tools/msw/fixtures/skill_effect_validation_cases.json').read_text())
        policy=self.h.lua.globals()._MonsterSkillCatalogLogic
        for case in cases:
            rule={'coefficientBp':0,'hits':1,'targets':1,'ops':case['ops']}
            self.assertEqual(policy.ValidateV2(policy,self.h.lua.table_from(rule,recursive=True)),case['valid'],case['name'])
        import csv
        with (fixture.fixture.ROOT/'RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv').open(encoding='utf-8-sig',newline='') as source:
            rows=list(csv.DictReader(source))
        for row in rows:
            p=json.loads(row['parametersJson'])
            if 'v2' in p:self.assertTrue(policy.ValidateV2(policy,self.h.lua.table_from(p['v2'],recursive=True)),row['skillId'])

    def test_target_refresh_preserves_other_target_index_and_all_owners(self):
        self.h.lua.execute('''
            fresh();unique(a,'venom',3)
            local c=actor('C','PARTY',19);table.insert(units,c);unique(c,'venom',3)
            a.evolution.owned.B={stacks=1,expire=100,nextTick=20}
            c.evolution.owned.B={stacks=2,expire=100,nextTick=20}
            _UniqueSkillEvolutionCombatLogic:RegisterStatuses(units,1)
            local unrelated=_CombatStatusLogic:State(a).owned
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,2,rng)
            _UniqueSkillEvolutionCombatLogic:AddDot(ctx,b,1)
            assert(_CombatStatusLogic:State(a).owned==unrelated,'unaffected recipient rebuilt')
            assert(_CombatStatusLogic:CountDebuffKinds(b,2)==3)
            assert(b.evolutionWeakenBp==2*a.evolution.rule.parameters.weakenBp)
        ''')

    def test_shatter_preserves_another_skill_of_the_same_owner(self):
        self.h.lua.execute('''
            fresh();unique(a,'frost',3);b.hp=10000;b.maxHp=10000
            local lower=a.evolution
            _UniqueSkillEvolutionCombatLogic:AddState(a,uniqueRules.unique_v2_frost_s4)
            local higher=a.evolutions[2]
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            for i=1,lower.rule.parameters.coldMax do _UniqueSkillEvolutionCombatLogic:Cold(ctx,b) end
            ctx=_UniqueSkillEvolutionCombatLogic:ForState(ctx,higher,{});ctx.tick=2
            for i=1,higher.rule.parameters.coldMax do _UniqueSkillEvolutionCombatLogic:Cold(ctx,b) end
            local live=_CombatStatusLogic:Get(b,'STATUS','STUN')
            ctx=_UniqueSkillEvolutionCombatLogic:ForState(ctx,lower,{});ctx.tick=3
            _UniqueSkillEvolutionCombatLogic:OnBasicHit(ctx,b,{coefficientBp=10000})
            assert(_CombatStatusLogic:Get(b,'STATUS','STUN')==live)
            assert(live.sourceSkillId==higher.rule.stageSkillId and higher.owned.B.frozenUntil>3)
        ''')

    def test_exact_instance_removal_preserves_replacement_and_ordinary_stun(self):
        self.h.lua.execute('''
            fresh()
            _CombatStatusLogic:Put(b,'STATUS','STUN',{sourceId=a.id,sourceSkillId='ONE',statusInstanceId='NEW',expireTick=50})
            assert(not _CombatStatusLogic:RemoveOwnedInstance(b,'STATUS','STUN',a.id,'ONE','OLD',cues,3,'SHATTERED'))
            assert(not _CombatStatusLogic:RemoveOwnedInstance(b,'STATUS','STUN',a.id,'TWO','NEW',cues,3,'SHATTERED'))
            assert(_CombatStatusLogic:RemoveOwnedInstance(b,'STATUS','STUN',a.id,'ONE','NEW',cues,3,'SHATTERED'))
            _CombatStatusLogic:Put(b,'STATUS','STUN',{sourceId=a.id,expireTick=50})
            assert(not _CombatStatusLogic:RemoveOwnedInstance(b,'STATUS','STUN',a.id,'ONE','NEW',cues,3,'OWNER_ENDED'))
            assert(_CombatStatusLogic:Has(b,'STUN'))
        ''')

    def test_unique_contract_accepts_all_definitions_and_reports_exact_bad_fields(self):
        import copy
        policy=self.h.lua.globals()._MonsterSkillExecutionPolicyLogic
        for rule in self.unique_rules.values():
            self.assertEqual(policy.UniqueDefinitionError(policy,rule['behaviorKey'],self.h.lua.table_from(rule['parameters'],recursive=True),rule['activationMode']),'',rule['stageSkillId'])
        base=self.unique_rules['unique_v2_vitality_s3']['parameters']
        for key,value in [('radius',57),('healHpBp',-1),('targets',1.5),('unknownEffect',1),('thresholdBp',None)]:
            bad=copy.deepcopy(base)
            if value is None:bad.pop(key)
            else:bad[key]=value
            reason=policy.UniqueError(policy,'vitality',self.h.lua.table_from(bad,recursive=True))
            self.assertIn('parameters.'+key+':',reason)
        self.h.lua.execute('''
            local reason=_MonsterSkillExecutionPolicyLogic:RuleError({coefficientBp=0,hits=1,targets=1,ops={{op='PULSE',count=2,interval=1,actions={{op='DOT',bp=1000,sec=-3}}}}})
            assert(string.find(reason,'v2.ops[1].actions[1].sec: RANGE',1,true),reason)
            assert(string.find(reason,'actual=-3',1,true),reason)
            local missing=_MonsterSkillExecutionPolicyLogic:RuleError({coefficientBp=0,hits=1,targets=1,ops={{op='STAT',bp=1000,sec=3}}})
            assert(string.find(missing,'v2.ops[1].field: REQUIRED',1,true),missing)
        ''')

    def test_unique_relations_use_activation_and_match_authoring_cases(self):
        import json
        policy=self.h.lua.globals()._MonsterSkillExecutionPolicyLogic
        cases=json.loads((fixture.fixture.ROOT/'tools/msw/fixtures/unique_effect_validation_cases.json').read_text())
        for case in cases:
            rule=self.unique_rules[case['base']]
            p={**rule['parameters'],**case['patch']}
            reason=policy.UniqueDefinitionError(policy,rule['behaviorKey'],self.h.lua.table_from(p,recursive=True),rule['activationMode'])
            self.assertEqual(reason=='',case['valid'],case['name']+': '+reason)
            if not case['valid']:self.assertIn('parameters.'+case['field']+':',reason)

    def test_explicit_instance_context_survives_actor_alias_changes(self):
        self.h.lua.execute('''
            fresh();unique(a,'frost',3)
            local native=a.evolution
            _UniqueSkillEvolutionCombatLogic:AddState(a,uniqueRules.unique_v2_venom_s3)
            local inherited=a.evolutions[2]
            local ctx=_UniqueSkillEvolutionCombatLogic:ForState(_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng),inherited,{})
            _UniqueSkillEvolutionCombatLogic:AddDot(ctx,b,1)
            assert(a.evolution==native and native.owned.B==nil and inherited.owned.B.stacks==1)
            local skill={id='BASIC_SENTINEL'};a.resolvingSkill=skill
            _UniqueSkillEvolutionCombatLogic:FindNextRelevantTick(a,1,100)
            assert(a.evolution==native and a.resolvingSkill==skill and ctx.state==inherited)
        ''')

    def test_nested_and_failed_dispatch_never_swaps_actor_execution_fields(self):
        self.h.lua.execute('''
            fresh();unique(a,'flurry',3)
            _UniqueSkillEvolutionCombatLogic:AddState(a,uniqueRules.unique_v2_frost_s3)
            local native,inherited=a.evolution,a.evolutions[2]
            local skill={id='SENTINEL'};a.resolvingSkill=skill
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            local hooks=_UniqueSkillActionEffectLogic:GetBasicHandlers()
            local originalFlurry,originalFrost=hooks.flurry,hooks.frost
            hooks.flurry=function(runtime,outer,target,effect)
                assert(outer.state==native and a.evolution==native)
                runtime:OnBasicHit(runtime:ForState(outer,inherited,{}),target,effect)
                assert(outer.state==native and a.evolution==native and a.resolvingSkill==skill)
            end
            hooks.frost=function(runtime,inner,target,effect)
                assert(inner.state==inherited and a.evolution==native)
            end
            _UniqueSkillEvolutionCombatLogic:OnBasicHit(ctx,b,{})
            hooks.frost=function() error('INJECTED_DISPATCH_FAILURE') end
            local scoped=_UniqueSkillEvolutionCombatLogic:ForState(ctx,inherited,{})
            local ok,reason=pcall(function() _UniqueSkillEvolutionCombatLogic:OnBasicHit(scoped,b,{}) end)
            hooks.flurry,hooks.frost=originalFlurry,originalFrost
            assert(not ok and string.find(tostring(reason),'INJECTED_DISPATCH_FAILURE',1,true) and a.evolution==native and a.resolvingSkill==skill and ctx.state==native)
        ''')

    def test_behavior_modules_cannot_read_the_actor_native_slot(self):
        root=fixture.fixture.ROOT/'RootDesk/MyDesk/Combat/Domain'
        for name in ['UniqueSkillActionEffectLogic','UniqueSkillTimelineEffectLogic','UniqueSkillStatusAdapterLogic','UniqueSkillLifecycleLogic']:
            import re
            text=(root/(name+'.mlua')).read_text(encoding='utf-8-sig')
            self.assertIsNone(re.search(r'\.evolution\b|\.resolvingSkill\b',text),name)

    def test_scheduled_damage_failure_preserves_actor_and_outer_metadata(self):
        self.h.lua.execute('''
            fresh();unique(a,'resonance',3)
            local state=a.evolution
            state.events={{tick=1,targetId=b.id,eventKind='ECHO',attack=10,magic=20,coefficientBp=1000,damageType='PHYSICAL',element='',rootActionId='FROZEN'}}
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            ctx.rootActionId='OUTER';ctx.visualSkillId='OUTER_VISUAL'
            local runtime={}
            for k,v in pairs(_UniqueSkillEvolutionCombatLogic:GetBehaviorPorts()) do runtime[k]=v end
            local reached=false
            runtime.Damage=function(self,shot,target)
                reached=shot.offense.attack==10 and shot.offense.magic==20
                assert(a.attack==100 and a.magic==100 and shot.source==a and shot.state==state)
                error('INJECTED_DAMAGE_FAILURE')
            end
            local ok,reason=pcall(function() _UniqueSkillTimelineEffectLogic:TickSchedules(runtime,ctx) end)
            assert(not ok and reached and string.find(tostring(reason),'INJECTED_DAMAGE_FAILURE',1,true))
            assert(a.attack==100 and a.magic==100 and ctx.rootActionId=='OUTER' and ctx.visualSkillId=='OUTER_VISUAL')
        ''')

    def test_offense_projection_preserves_identity_and_excludes_state_overrides(self):
        self.h.lua.execute('''
            fresh()
            local source=_CombatDamageCalculationLogic:BuildOffenseInput(a,{attack=40,magic=20,id='BAD',hp=0,cell=1})
            assert(source~=a and source.attack==40 and source.magic==20)
            assert(source.id==a.id and source.hp==a.hp and source.cell==a.cell)
            assert(_CombatDamageCalculationLogic:BuildOffenseInput(a,{})==a)
            assert(a.attack==100 and a.magic==100)
        ''')

    def test_snapshot_damage_credits_live_actor_and_consumes_first_strike_once(self):
        self.h.lua.execute('''
            fresh();unique(a,'resonance',3)
            values.DAMAGE_VARIANCE_MIN_BP=10000;values.DAMAGE_VARIANCE_MAX_BP=10000
            a.attack=10000;a.v2SkillDamageBp=5000;b.hp=10000;b.maxHp=10000
            b.shieldStacks={{amount=20,sourceId=b.id,expireTick=100}}
            local snapshot={attack=40,stats={str=5},modifiers={firstStrikeDamageBp=10000},v2SkillDamageBp=1000}
            local ctx=_UniqueSkillEvolutionCombatLogic:ForOffense(_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng),snapshot)
            ctx.effectOverride={bonusStats={str=2},forcedCriticalBp=10000}
            local hooks=_HeadlessCombatDamageResolutionLogic.DamageHooks
            local previous=hooks.BeforeHit;local observed=0
            hooks.BeforeHit=function(source,target,effect,result,all,output,tick)
                assert(source==a and target==b and source.attack==10000)
                observed=observed+1;previous(source,target,effect,result,all,output,tick)
            end
            _UniqueSkillEvolutionCombatLogic:Damage(ctx,b,10000,'PHYSICAL','',0)
            _UniqueSkillEvolutionCombatLogic:Damage(ctx,b,10000,'PHYSICAL','',0)
            hooks.BeforeHit=previous
            assert(observed==2 and a.firstStrikeConsumed==true)
            assert(a.damageDealt==134,a.damageDealt)
            assert(b.damageTaken==134 and b.protectionDone==20)
            assert(a.attack==10000 and a.v2SkillDamageBp==5000 and snapshot.attack==40)
        ''')

    def test_periodic_hit_keeps_outer_offense_and_metadata_during_nested_damage(self):
        self.h.lua.execute('''
            fresh();unique(a,'ignition',3)
            local state=a.evolution
            state.owned.B={stacks=1,expire=100,nextTick=1,magic=25,rootActionId='DOT'}
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            ctx.rootActionId='OUTER'
            local runtime={};for k,v in pairs(_UniqueSkillEvolutionCombatLogic:GetBehaviorPorts()) do runtime[k]=v end
            local observed=false
            runtime.Damage=function(self,shot,target)
                assert(shot.offense.magic==25 and a.magic==100)
                local nested=self:ForOffense(shot,{magic=75})
                assert(nested.offense.magic==75 and shot.offense.magic==25 and nested.source==a)
                observed=true;return 1
            end
            _UniqueSkillTimelineEffectLogic:TickOwned(runtime,ctx)
            assert(observed and a.magic==100 and ctx.rootActionId=='OUTER' and ctx.effectOverride==nil and ctx.offense==nil)
        ''')

    def test_periodic_execution_cannot_temporarily_assign_actor_offense(self):
        import re
        text=(fixture.fixture.ROOT/'RootDesk/MyDesk/Combat/Domain/UniqueSkillTimelineEffectLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIsNone(re.search(r'(?:unit|ctx\.source)\.(?:attack|magic)(?:\s*,\s*(?:unit|ctx\.source)\.(?:attack|magic))*\s*=|unit\[key\]\s*=',text))

    def test_real_normalized_tag_method_handles_case_and_missing_tags(self):
        self.h.lua.execute('''
            assert(_SkillDefinitionCatalogLogic:HasNormalizedTag({tags={'AMBUSH','Lucky'}},'ambush'))
            assert(_SkillDefinitionCatalogLogic:HasNormalizedTag({tags={'AMBUSH','Lucky'}},'LUCKY'))
            assert(not _SkillDefinitionCatalogLogic:HasNormalizedTag({tags={}},'ambush'))
            assert(not _SkillDefinitionCatalogLogic:HasNormalizedTag(nil,'ambush'))
        ''')

    def test_scheduled_hit_keeps_original_tag_after_next_action_and_tag_mutation(self):
        self.h.lua.execute('''
            fresh();unique(a,'resonance',3);b.hp=10000;b.maxHp=10000
            a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000}
            local original={id='ORIGIN',tags={'AMBUSH'}};a.resolvingSkill=original
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            _UniqueSkillEvolutionCombatLogic:Schedule(ctx,b,.1,10000,'PHYSICAL','','ECHO')
            local event=a.evolution.events[1]
            original.tags[1]='lucky';a.resolvingSkill={id='NEXT',tags={'lucky'}}
            ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,event.tick,rng)
            local before=b.hp
            _UniqueSkillEvolutionCombatLogic:TickSchedules(ctx)
            assert(before-b.hp==110,before-b.hp)
            assert(event.skill.id=='ORIGIN' and event.skill.tags[1]=='AMBUSH')
            assert(a.resolvingSkill.id=='NEXT' and a.damageDealt==110)
        ''')

    def test_untagged_scheduled_hit_does_not_inherit_next_actions_tag(self):
        self.h.lua.execute('''
            fresh();unique(a,'resonance',3);b.hp=10000;b.maxHp=10000
            a.modifiers={ambushDamageBp=1000}
            a.resolvingSkill={id='PLAIN',tags={}}
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            _UniqueSkillEvolutionCombatLogic:Schedule(ctx,b,.1,10000,'PHYSICAL','','ECHO')
            local event=a.evolution.events[1]
            a.resolvingSkill={id='NEXT_AMBUSH',tags={'ambush'}}
            ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,event.tick,rng)
            local before=b.hp;_UniqueSkillEvolutionCombatLogic:TickSchedules(ctx)
            assert(before-b.hp==100,before-b.hp)
            assert(#event.skill.tags==0)
        ''')

    def test_resonance_replay_keeps_launch_tags_and_frozen_personality_bonuses(self):
        self.h.lua.execute('''
            fresh();unique(a,'resonance',5);b.hp=10000;b.maxHp=10000
            a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000};a.evolution.charge=3
            local skill={id='ORIGIN',tags={'Ambush'},skillType='ACTIVE',effect={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000}}
            _UniqueSkillEvolutionCombatLogic:BeginAction(a,skill,1);a.resolvingSkill=skill
            hit(a,b,10000,1)
            local event=a.evolution.events[1]
            assert(event.skill.tags[1]=='Ambush' and event.offense.modifiers.ambushDamageBp==1000)
            a.modifiers={ambushDamageBp=5000,luckySkillEffectBp=5000}
            a.resolvingSkill={id='NEXT',tags={'lucky'}}
            local before=b.hp
            _UniqueSkillEvolutionCombatLogic:Tick(units,cues,event.tick,rng)
            assert(before-b.hp==86,before-b.hp)
            assert(a.resolvingSkill.id=='NEXT' and a.modifiers.ambushDamageBp==5000)
        ''')

    def test_dot_retains_applied_skill_tag_after_another_action(self):
        self.h.lua.execute('''
            fresh();unique(a,'ignition',3);b.hp=10000;b.maxHp=10000
            a.evolution.rule.parameters.dotBp=10000
            a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000}
            a.resolvingSkill={id='LUCKY_DOT',tags={'LUCKY'}}
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            _UniqueSkillEvolutionCombatLogic:AddDot(ctx,b,1)
            local dot=a.evolution.owned.B
            a.resolvingSkill={id='NEXT_AMBUSH',tags={'ambush'}}
            ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,dot.nextTick,rng)
            local before=b.hp;_UniqueSkillEvolutionCombatLogic:TickOwned(ctx)
            assert(before-b.hp==130,before-b.hp)
            assert(dot.skill.id=='LUCKY_DOT' and dot.skill.tags[1]=='LUCKY')
        ''')

    def test_direct_kill_spread_keeps_original_burn_tags(self):
        self.h.lua.execute('''
            fresh();unique(a,'ignition',3)
            local other=actor('C','MONSTER',21);table.insert(units,other)
            a.resolvingSkill={id='LUCKY_BURN',tags={'LUCKY'}}
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            _UniqueSkillEvolutionCombatLogic:AddDot(ctx,b,1)
            a.resolvingSkill={id='KILLING_ATTACK',tags={'ambush'}};b.hp=0;b.alive=false
            ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,2,rng)
            _UniqueSkillEvolutionCombatLogic:SpreadFire(ctx,b)
            local spread=a.evolution.owned.C
            assert(spread and spread.skill.id=='LUCKY_BURN' and spread.skill.tags[1]=='LUCKY')
            assert(a.resolvingSkill.id=='KILLING_ATTACK')
        ''')

    def test_one_field_contract_controls_capture_apply_and_deep_value_ownership(self):
        self.h.lua.execute('''
            fresh();a.stats={str=11};a.modifiers={damageDoneBp=1000}
            local logic=_CombatDamageCalculationLogic
            table.insert(logic.OffenseFields,'futureOffenseBp');a.futureOffenseBp=25
            local snapshot=logic:CaptureOffense(a)
            a.futureOffenseBp=50;a.stats.str=99;a.modifiers.damageDoneBp=2000
            local input=logic:BuildOffenseInput(a,snapshot)
            table.remove(logic.OffenseFields)
            assert(input.futureOffenseBp==25 and snapshot.futureOffenseBp==25)
            assert(snapshot.stats.str==11 and snapshot.modifiers.damageDoneBp==1000)
            assert(snapshot.stats~=a.stats and snapshot.modifiers~=a.modifiers)
            assert(input.stats==snapshot.stats and input.id==a.id)
            assert(snapshot.evolutionWeakenBp==0 and snapshot.v2SkillDamageBp==0)
        ''')

    def test_live_direct_hit_still_uses_current_skill_tags_without_origin_metadata(self):
        self.h.lua.execute('''
            fresh();a.modifiers={ambushDamageBp=1000}
            a.resolvingSkill={id='CURRENT',tags={'ambush'}}
            hit(a,b,10000,1)
            assert(a.damageDealt==110 and b.hp==890)
            a.resolvingSkill={id='PLAIN',tags={}}
            hit(a,b,10000,2)
            assert(a.damageDealt==210 and b.hp==790)
        ''')

    def test_keen_personality_master_data_bonus_uses_real_ambush_tag_check(self):
        import csv
        import json
        with (fixture.fixture.ROOT/'RootDesk/MyDesk/Data/Catalogs/PersonalityData.csv').open(encoding='utf-8-sig',newline='') as source:
            keen=next(row for row in csv.DictReader(source) if row['personalityTag']=='KEEN')
        modifiers=json.loads(keen['modifiersJson'])
        self.h.lua.globals().keenModifiers=self.h.lua.table_from(modifiers,recursive=True)
        self.h.lua.globals().expectedKeenDamage=(100*(10000+modifiers['ambushDamageBp'])+5000)//10000
        self.h.lua.execute('''
            fresh();a.modifiers=keenModifiers
            a.resolvingSkill={id='KEEN_AMBUSH',tags={'Ambush'}}
            hit(a,b,10000,1,{forcedCriticalBp=10000})
            assert(a.damageDealt==expectedKeenDamage,a.damageDealt)
        ''')

    def test_monster_dot_requeues_original_tags_after_another_action(self):
        self.h.lua.execute('''
            fresh();a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000}
            local original={id='DOT_ORIGIN',tags={'AMBUSH'}};a.resolvingSkill=original
            local ctx={source=a,units=units,cues=cues,tick=1,id=original.id,root='ROOT',rule={damageType='PHYSICAL'},rng=rng}
            _MonsterSkillV2EffectLogic:Apply(ctx,b,{op='DOT',bp=10000,sec=2})
            local first=a.v2Jobs[1]
            original.tags[1]='LUCKY';a.resolvingSkill={id='NEXT',tags={'LUCKY'}}
            local step=_CombatSkillPrimitiveLogic:Ticks(1)
            advance(1+step);advance(1+step*2)
            assert(b.hp==780 and a.damageDealt==220,b.hp)
            assert(first.skill.id=='DOT_ORIGIN' and first.skill.tags[1]=='AMBUSH')
            assert(a.resolvingSkill.id=='NEXT' and #a.v2Jobs==0)
        ''')

    def test_monster_bomb_pulse_area_keep_original_tags(self):
        self.h.lua.execute('''
            for _,op in ipairs({{op='BOMB',bp=10000,sec=1,targets=1,spreadBp=10000},
                {op='PULSE',count=1,interval=1,actions={{op='DIRECT_DAMAGE',bp=10000}}},
                {op='AREA',sec=1,radius=2,targets=1,interval=1,damageBp=10000}}) do
                fresh();a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000}
                a.resolvingSkill={id='ORIGIN',tags={'AMBUSH'}}
                local ctx={source=a,units=units,cues=cues,tick=1,id='ORIGIN',root='ROOT',rule={damageType='PHYSICAL'},rng=rng}
                _MonsterSkillV2EffectLogic:Apply(ctx,b,op)
                a.resolvingSkill={id='NEXT',tags={'LUCKY'}}
                for tick=2,1+_CombatSkillPrimitiveLogic:Ticks(1) do advance(tick) end
                assert(b.hp==890,op.op..':'..b.hp)
            end
        ''')

    def test_legacy_monster_job_does_not_borrow_current_tags(self):
        self.h.lua.execute('''
            fresh();a.modifiers={ambushDamageBp=1000};a.resolvingSkill={id='NEXT',tags={'AMBUSH'}}
            a.v2Jobs={{id='PLAIN',root='ROOT',targetId=b.id,cell=b.cell,tick=1,rule={damageType='PHYSICAL'},op={op='DIRECT_DAMAGE',bp=10000}}}
            advance(1);assert(b.hp==900,b.hp)
        ''')

    def test_shared_deferred_builder_owns_values_and_isolates_child_context(self):
        self.h.lua.execute('''
            fresh();unique(a,'resonance',3)
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            ctx.skill={id='ORIGIN',tags={'AMBUSH'}};ctx.rootActionId='ROOT';ctx.visualSkillId='VISUAL'
            ctx.effectOverride={flatDamage=999}
            local snapshot={magic=25,modifiers={damageDoneBp=1000}}
            local row=_CombatDamageCalculationLogic:CaptureDeferredMetadata(ctx,snapshot,{expire=100})
            snapshot.magic=99;snapshot.modifiers.damageDoneBp=5000;ctx.skill.tags[1]='LUCKY'
            local shot=_CombatDamageCalculationLogic:BuildDeferredContext(ctx,row,':dot',nil)
            assert(row.expire==100 and shot.skill.tags[1]=='AMBUSH' and shot.offense.magic==25)
            assert(shot.offense.modifiers.damageDoneBp==1000 and shot.source==a and shot.state==ctx.state and shot.rng==rng)
            assert(shot.rootActionId=='ROOT:dot' and shot.visualSkillId=='VISUAL' and shot.effectOverride==nil)
            assert(ctx.rootActionId=='ROOT' and ctx.effectOverride.flatDamage==999)
            local legacy=_CombatDamageCalculationLogic:BuildDeferredContext(ctx,{},'',{magic=10})
            assert(#(legacy.skill.tags or {})==0 and legacy.offense.magic==10 and legacy.visualSkillId==nil)
            local oldRoot=_CombatDamageCalculationLogic:BuildDeferredContext(ctx,{root='OLD_ROOT'},'',nil)
            assert(oldRoot.rootActionId=='OLD_ROOT' and oldRoot.root=='OLD_ROOT')
        ''')

    def test_periodic_paths_use_shared_metadata_reconstruction(self):
        text=(fixture.fixture.ROOT/'RootDesk/MyDesk/Combat/Domain/UniqueSkillTimelineEffectLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertNotIn('runtime:ForOffense(',text)
        self.assertNotIn('shot.skill=',text)
        self.assertIn('runtime:ForDeferred(ctx,event,',text)

    def test_projectile_launch_owns_skill_tags_and_impact_values(self):
        self.h.lua.execute('''
            fresh();a.modifiers={ambushDamageBp=1000,luckySkillEffectBp=3000}
            local impact={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000,ignoreHitIFrame=true}
            local skill={id='LAUNCHED',tags={'AMBUSH'},effect=impact};a.resolvingSkill=skill
            local flights={}
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect={kind='SPAWN_PROJECTILE',speedMilliPerTick=100,impact=impact},units=units,projectiles=flights,cues=cues,tick=1,rng=rng})
            skill.tags[1]='LUCKY';impact.coefficientBp=30000;a.resolvingSkill={id='NEXT',tags={'LUCKY'}}
            _HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,100,rng,{})
            assert(b.hp==890 and a.damageDealt==110,b.hp)
            assert(a.resolvingSkill.id=='NEXT' and #flights==0)
        ''')

    def test_projectile_error_consumes_queue_without_swapping_actor(self):
        self.h.lua.execute('''
            fresh();a.resolvingSkill={id='CURRENT'}
            local flights={{sourceId=a.id,targetId=b.id,landingCell=b.cell,landingTick=1,skill={id='LAUNCHED'},impact={kind='DAMAGE'}}}
            local original=_HeadlessCombatEffectLogic.ApplyEffect
            _HeadlessCombatEffectLogic.ApplyEffect=function() assert(a.resolvingSkill.id=='CURRENT');error('INJECTED_IMPACT_FAILURE') end
            local ok,reason=pcall(function() _HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,1,rng,{}) end)
            _HeadlessCombatEffectLogic.ApplyEffect=original
            assert(not ok and string.find(tostring(reason),'INJECTED_IMPACT_FAILURE',1,true))
            assert(a.resolvingSkill.id=='CURRENT' and #flights==0)
            assert(#security_error_logs==1 and string.find(security_error_logs[1],'PROJECTILE_IMPACT_FAILED',1,true))
        ''')

    def test_partial_projectile_failure_cannot_reapply_damage(self):
        self.h.lua.execute('''
            fresh();a.modifiers={ambushDamageBp=1000};a.resolvingSkill={id='NEXT'}
            local damage={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000,ignoreHitIFrame=true}
            local flights={{sourceId=a.id,targetId=b.id,landingCell=b.cell,landingTick=1,skill={id='LAUNCHED',tags={'AMBUSH'}},impact={kind='SEQUENCE',effects={damage,damage}}}}
            local previous=_HeadlessCombatHitPipelineLogic.ApplyDirectHit;local count=0
            _HeadlessCombatHitPipelineLogic.ApplyDirectHit=function(self,source,target,effect,all,projectiles,output,tick,random,bp)
                assert(source==a and a.resolvingSkill.id=='NEXT');count=count+1
                if count==2 then error('SECOND_HIT_FAILURE') end
                previous(self,source,target,effect,all,projectiles,output,tick,random,bp)
            end
            local ok=pcall(function() _HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,1,rng,{}) end)
            _HeadlessCombatHitPipelineLogic.ApplyDirectHit=previous
            assert(not ok and count==2 and b.hp==890 and #flights==0,b.hp)
            _HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,2,rng,{})
            assert(b.hp==890 and a.damageDealt==110 and a.resolvingSkill.id=='NEXT')
        ''')

    def test_projectile_basic_procs_use_launched_action_in_both_directions(self):
        self.h.lua.execute('''
            for _,basic in ipairs({true,false}) do
                fresh();unique(a,'flurry',3)
                local skill={id=basic and 'BASIC' or 'ACTIVE',effect={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000,ignoreHitIFrame=true}}
                _UniqueSkillEvolutionCombatLogic:BeginAction(a,skill,1);a.resolvingSkill=skill
                local flights={}
                _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect={kind='SPAWN_PROJECTILE',speedMilliPerTick=100,impact=skill.effect},units=units,projectiles=flights,cues=cues,tick=1,rng=rng})
                a.resolvingSkill={id=basic and 'ACTIVE' or 'BASIC'}
                _HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,100,rng,{})
                assert((a.evolution.hits or 0)==(basic and 1 or 0),a.evolution.hits)
                assert(a.resolvingSkill.id==(basic and 'ACTIVE' or 'BASIC'))
            end
        ''')

    def test_projectile_nested_effects_and_boss_cues_keep_launched_action(self):
        self.h.lua.execute('''
            fresh();values.MAX_REPEAT_COUNT=2;a.boss=true;a.modifiers={ambushDamageBp=1000};a.resolvingSkill={id='BASIC'}
            local damage={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000,ignoreHitIFrame=true}
            local flights={{sourceId=a.id,targetId=b.id,landingCell=b.cell,landingTick=1,skill={id='BOSS_SKILL',tags={'AMBUSH'}},impact={kind='REPEAT',count=2,effect=damage}}}
            _HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,1,rng,{})
            assert(b.hp==780 and a.resolvingSkill.id=='BASIC',b.hp)
            local seen=0
            for _,cue in ipairs(cues) do if cue.type=='DAMAGE' then assert(cue.bossImpact==true);seen=seen+1 end end
            assert(seen==2)
        ''')

    def test_projectile_path_cannot_assign_actor_current_skill(self):
        import re
        text=(fixture.fixture.ROOT/'RootDesk/MyDesk/Combat/Domain/HeadlessCombatEffectLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIsNone(re.search(r'source\.resolvingSkill\s*=',text))

    def test_metadata_less_projectile_reflection_does_not_borrow_current_basic_arm(self):
        self.h.lua.execute('''
            fresh();a.resolvingSkill=a.basicSkill
            a.v2Arms.CRITICAL_BASIC={id='CRIT',charges=1,expireTick=100,forcedCriticalBp=12000}
            b.v2Arms.PROJECTILE_REFLECT={id='REFLECT',charges=1,expireTick=100,rateBp=2000,capAttackBp=5000}
            _MonsterSkillV2PassiveLogic:ReflectProjectile(a,b,{impact={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000}},units,cues,1,rng)
            assert(a.hp==980 and a.v2Arms.CRITICAL_BASIC.charges==1,a.hp)
        ''')

    def test_unique_queue_failure_preserves_future_and_unattempted_due_events(self):
        self.h.lua.execute('''
            fresh();unique(a,'resonance',3)
            local function event(root,tick) return {tick=tick,targetId=b.id,eventKind='ECHO',attack=10,magic=20,coefficientBp=1000,damageType='PHYSICAL',element='',rootActionId=root} end
            local beforeFuture,fail,afterFuture,due=event('BEFORE',100),event('FAIL',1),event('AFTER',101),event('DUE',1)
            a.evolution.events={beforeFuture,fail,afterFuture,due}
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            local runtime={};for k,v in pairs(_UniqueSkillEvolutionCombatLogic:GetBehaviorPorts()) do runtime[k]=v end
            local child=event('CHILD',1);local attempts={}
            runtime.Damage=function(self,shot,target)
                table.insert(attempts,shot.rootActionId)
                if shot.rootActionId=='FAIL' then table.insert(a.evolution.events,child);error('INJECTED_QUEUE_FAILURE') end
                return 1
            end
            local ok=pcall(function() _UniqueSkillTimelineEffectLogic:TickSchedules(runtime,ctx) end)
            assert(not ok and #attempts==1 and #a.evolution.events==4)
            assert(a.evolution.events[1]==beforeFuture and a.evolution.events[2]==child and a.evolution.events[3]==afterFuture and a.evolution.events[4]==due)
            _UniqueSkillTimelineEffectLogic:TickSchedules(runtime,ctx)
            assert(#attempts==3 and attempts[2]=='CHILD' and attempts[3]=='DUE')
            assert(#a.evolution.events==2 and a.evolution.events[1]==beforeFuture and a.evolution.events[2]==afterFuture)
        ''')

    def test_monster_queue_failure_preserves_due_tail_future_and_new_child(self):
        self.h.lua.execute('''
            fresh()
            local function job(id,tick) return {id=id,root=id,targetId=b.id,cell=b.cell,tick=tick,rule={damageType='PHYSICAL'},op={op='DIRECT_DAMAGE',bp=10000}} end
            local fail,due,future,child=job('FAIL',1),job('DUE',1),job('FUTURE',100),job('CHILD',1)
            a.v2Jobs={fail,due,future}
            local previous=_MonsterSkillV2EffectLogic.Apply;local attempts={}
            _MonsterSkillV2EffectLogic.Apply=function(self,ctx,target,op)
                table.insert(attempts,ctx.id)
                if ctx.id=='FAIL' then table.insert(a.v2Jobs,child);error('INJECTED_MONSTER_QUEUE_FAILURE') end
            end
            local ok=pcall(function() _MonsterSkillV2CombatLogic:Tick(units,{},cues,1,rng) end)
            assert(not ok and #a.v2Jobs==3 and a.v2Jobs[1]==future and a.v2Jobs[2]==child and a.v2Jobs[3]==due)
            _MonsterSkillV2CombatLogic:Tick(units,{},cues,1,rng)
            _MonsterSkillV2EffectLogic.Apply=previous
            assert(#attempts==3 and attempts[2]=='CHILD' and attempts[3]=='DUE' and #a.v2Jobs==1 and a.v2Jobs[1]==future)
        ''')

    def test_failed_field_pulse_keeps_lifespan_and_unprocessed_fields(self):
        self.h.lua.execute('''
            fresh();unique(a,'ignition',3)
            local first={cell=b.cell,expire=100,nextTick=1,magic=25,rootActionId='FIRST'}
            local second={cell=b.cell,expire=100,nextTick=2,magic=25,rootActionId='SECOND'}
            a.evolution.fields={first,second}
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            local runtime={};for k,v in pairs(_UniqueSkillEvolutionCombatLogic:GetBehaviorPorts()) do runtime[k]=v end
            local calls=0;runtime.Damage=function() calls=calls+1;error('INJECTED_FIELD_FAILURE') end
            local ok=pcall(function() _UniqueSkillTimelineEffectLogic:TickFieldsAndLinks(runtime,ctx) end)
            assert(not ok and calls==1 and #a.evolution.fields==2 and a.evolution.fields[1]==first and a.evolution.fields[2]==second)
            assert(first.nextTick>ctx.tick and second.nextTick==2)
            runtime.Damage=function() calls=calls+1;return 1 end
            _UniqueSkillTimelineEffectLogic:TickFieldsAndLinks(runtime,ctx)
            assert(calls==1 and #a.evolution.fields==2)
        ''')

    def test_failed_final_field_pulse_is_consumed_without_removing_other_fields(self):
        self.h.lua.execute('''
            fresh();unique(a,'ignition',3)
            local first={cell=b.cell,expire=1,nextTick=1,magic=25,rootActionId='FIRST'}
            local future={cell=b.cell,expire=100,nextTick=100,magic=25,rootActionId='FUTURE'}
            a.evolution.fields={first,future}
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng)
            local runtime={};for k,v in pairs(_UniqueSkillEvolutionCombatLogic:GetBehaviorPorts()) do runtime[k]=v end
            runtime.Damage=function() error('INJECTED_FINAL_FIELD_FAILURE') end
            local ok=pcall(function() _UniqueSkillTimelineEffectLogic:TickFieldsAndLinks(runtime,ctx) end)
            assert(not ok and #a.evolution.fields==1 and a.evolution.fields[1]==future)
        ''')

    def test_legacy_unique_damage_preserves_actor_on_failure_and_uses_explicit_action(self):
        self.h.lua.execute('''
            fresh();a.resolvingSkill={id='CURRENT',tags={'LUCKY'}};a.modifiers={luckySkillEffectBp=3000}
            a.uniqueSkillId='LEGACY';a.uniqueCombatRule={kind='DAMAGE',targets=1,hits=1,percent=100,damageType='PHYSICAL'}
            local ctx={units=units,projectiles={},cues=cues,tick=1,rng=rng,coverage={}}
            local previous=_HeadlessCombatEffectLogic.ApplyEffect
            _HeadlessCombatEffectLogic.ApplyEffect=function(self,cast)
                assert(a.resolvingSkill.id=='CURRENT' and cast.effect.actionSkill.id=='LEGACY' and #cast.effect.actionSkill.tags==0)
                error('INJECTED_LEGACY_FAILURE')
            end
            local ok=pcall(function() _PlacementCombatManaLogic:ExecuteDamage(ctx,a,b,a.uniqueCombatRule) end)
            _HeadlessCombatEffectLogic.ApplyEffect=previous
            assert(not ok and a.resolvingSkill.id=='CURRENT' and b.hp==1000)
            _PlacementCombatManaLogic:ExecuteDamage(ctx,a,b,a.uniqueCombatRule)
            assert(b.hp==900 and a.damageDealt==100 and a.resolvingSkill.id=='CURRENT',b.hp)
        ''')

    def test_legacy_unique_path_cannot_temporarily_assign_actor_current_skill(self):
        import re
        text=(fixture.fixture.ROOT/'RootDesk/MyDesk/Combat/Domain/PlacementCombatManaLogic.mlua').read_text(encoding='utf-8-sig')
        self.assertIsNone(re.search(r'unit\.resolvingSkill\s*=',text))

    def test_remaining_behavior_phases_are_registered(self):
        self.h.lua.execute('''
            for kind,_ in pairs(_SkillEffectSchemaLogic.passives) do
                assert(_MonsterSkillV2PassiveLogic:GetPassiveHandlers()[kind]~=nil,kind)
            end
            for behavior,_ in pairs(_SkillEffectSchemaLogic.unique) do
                assert(_UniqueSkillLifecycleLogic:GetHandlers()[behavior]~=nil,behavior)
            end
            assert(_UniqueSkillActionEffectLogic:GetActionHooks().resonance.AfterProc~=nil)
            assert(_UniqueSkillTimelineEffectLogic:GetOwnedHandlers().venom~=nil)
            assert(_UniqueSkillTimelineEffectLogic:GetAreaHandlers().gravity.Finish~=nil)
            assert(_MonsterSkillV2PassiveLogic:GetArmHandlers().THIRD_BASIC.BasicHit~=nil)
        ''')

    def test_shared_capabilities_preserve_root_silence_and_stun_distinctions(self):
        self.h.lua.execute('''
            fresh()
            _CombatStatusLogic:Put(a,'STATUS','V2_ROOT',{id='V2_ROOT',expireTick=10})
            assert(not _CombatStatusLogic:CanMove(a) and _CombatStatusLogic:CanAttack(a) and _CombatStatusLogic:CanUseSkill(a))
            _CombatStatusLogic:Put(a,'STATUS','MANA_SEAL',{id='MANA_SEAL',expireTick=10})
            assert(_CombatStatusLogic:CanAttack(a) and not _CombatStatusLogic:CanUseSkill(a))
            _CombatStatusLogic:Put(a,'STATUS','STUN',{id='STUN',expireTick=10})
            assert(not _CombatStatusLogic:CanAttack(a) and not _CombatStatusLogic:CanMove(a))
            _CombatStatusLogic:Expire(a,'STATUS',cues,10)
            assert(_CombatStatusLogic:CanMove(a) and _CombatStatusLogic:CanAttack(a) and _CombatStatusLogic:CanUseSkill(a))
        ''')

    def test_event_clock_and_repeated_disposal_do_not_remove_another_effect(self):
        self.h.lua.execute('''
            fresh()
            _CombatStatusLogic:Put(a,'STATUS','EVENT',{id='SLOW',expireTick=1,eventSource=true})
            _CombatStatusLogic:ApplyBonus(a,'X',{magic=20},2)
            _CombatStatusLogic:ApplyBonus(a,'Y',{magic=30},10)
            _CombatStatusLogic:Expire(a,'STATUS',cues,100)
            assert(a.statuses.EVENT~=nil)
            _CombatStatusLogic:Remove(a,'BONUS','X',cues,2,'DISPEL',true)
            _CombatStatusLogic:Remove(a,'BONUS','X',cues,2,'DISPEL',true)
            assert(a.magic==130 and a.uniqueTimedBonuses.Y~=nil)
        ''')

    def test_owned_statuses_have_no_unit_reference_cycles_and_clear_on_owner_death(self):
        self.h.lua.execute('''
            fresh();unique(a,'venom',3);unique(b,'venom',3)
            a.evolution.owned.B={stacks=2,expire=100,nextTick=20}
            b.evolution.owned.A={stacks=2,expire=100,nextTick=20}
            _UniqueSkillEvolutionCombatLogic:RegisterStatuses(units,1)
            local active={}
            local function walk(t)
                if type(t)~='table' then return end
                assert(not active[t],'status graph cycle');active[t]=true
                for _,v in pairs(t) do walk(v) end
                active[t]=nil
            end
            walk(units)
            assert(_CombatStatusLogic:CountDebuffKinds(b,1)==3)
            a.hp=0;a.alive=false
            _UniqueSkillEvolutionCombatLogic:RegisterStatuses(units,2)
            assert(_CombatStatusLogic:CountDebuffKinds(b,2)==0)
        ''')

    def test_registration_rejects_unknown_or_internal_operations_before_execution(self):
        self.h.lua.execute('''
            for _,op in ipairs({'STAT','DOT','AREA','MOVE','SHIELD'}) do assert(_MonsterSkillV2EffectLogic:HasOperation(op),op) end
            for _,op in ipairs({'NOT_REGISTERED','DOT_TICK','AREA_TICK'}) do assert(not _MonsterSkillV2EffectLogic:HasOperation(op),op) end
            assert(not _MonsterSkillCatalogLogic:ValidateV2({coefficientBp=0,hits=1,targets=1,ops={{op='NOT_REGISTERED'}}}))
            assert(_MonsterSkillCatalogLogic:ValidateV2({coefficientBp=0,hits=1,targets=1,ops={{op='PULSE',count=2,interval=1,actions={{op='STAT',field='attack',bp=1000,sec=3}}}}}))
        ''')

    def test_status_consumers_cannot_restore_direct_bucket_access(self):
        import re
        root = fixture.fixture.ROOT / 'RootDesk/MyDesk/Combat'
        write = re.compile(r'\.(?:statuses|v2Arms|v2Marks|uniqueTimedBonuses)\b')
        violations=[]
        for path in root.rglob('*.mlua'):
            if path.name == 'CombatStatusLogic.mlua' or 'Fixture' in path.parts:
                continue
            for line, source in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
                code=source.split('--',1)[0]
                if re.search(r'\.(statuses|uniqueTimedBonuses|v2Arms|v2Marks)\s*=|unit\.v2Jobs,',code):continue
                if write.search(code):
                    violations.append(f'{path.name}:{line}')
        self.assertEqual(violations, [])

    def test_status_peek_does_not_initialize_or_rebind_sparse_snapshots(self):
        self.h.lua.execute('''
            local empty={id='EMPTY'}
            local before=_HttpService:JSONEncode(empty)
            assert(next(_CombatStatusLogic:Peek(empty,'STATUS'))==nil)
            assert(_HttpService:JSONEncode(empty)==before)
            local original={SLOW={magnitudeBp=1000}}
            local replacement={SLOW={magnitudeBp=2000}}
            local sparse={combatStatusState={channels={STATUS=original}}}
            before=_HttpService:JSONEncode(sparse)
            assert(_CombatStatusLogic:Peek(sparse,'STATUS')==original and sparse.statuses==nil)
            assert(_HttpService:JSONEncode(sparse)==before)
            sparse.statuses=replacement
            assert(_CombatStatusLogic:Peek(sparse,'STATUS')==replacement)
            assert(sparse.combatStatusState.channels.STATUS==original,'projection rebound live buckets')
        ''')


if __name__ == '__main__':
    unittest.main()
