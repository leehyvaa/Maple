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


if __name__ == '__main__':
    unittest.main()
