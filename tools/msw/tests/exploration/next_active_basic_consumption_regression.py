"""CSV-backed ARM consumption through production mLua; not a Maker result.

Uses the existing V2Effects native/catalog ports and deterministic scalar tuning.
Owned reserve skills remain executable while acquisition gates stay closed.
ARM/MARK creation, Strike, hit calculation/application, proc counters, reflection,
windup cancellation and expiry execute their actual methods without replacement.
Live operations and multi-hit rules below come from the active CSV, not its
controlled-strength catalog. This does not cover full RunBattle or flight collision.
"""
import csv
import json
import unittest

import monster_skill_v2_effect_regression as v2_support


class NextActiveBasicConsumption(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v2_support.V2Effects.setUpClass()

    def setUp(self):
        self.support = v2_support.V2Effects('test_obstacle_hp_target_and_expiry')
        self.support.setUp()
        self.h = self.support.h
        catalogs = v2_support.ROOT / 'RootDesk/MyDesk/Data/Catalogs'
        ids = ('invader_g2_elite', 'invader_g3_raider', 'mon_shark', 'mon_octopus',
               'mon_cickle', 'invader_g4_raider', 'mon_forest_jr_balrog_elite',
               'invader_g1_raider', 'boss_dimensional_lava__meteor_barrage')
        with (catalogs / 'MonsterSkillData.csv').open(encoding='utf-8-sig', newline='') as handle:
            rows = {row['skillId']: row for row in csv.DictReader(handle)}
        live = {}
        for suffix in ids:
            row = rows['skill_monster_' + suffix]
            expected_gate = 'false' if suffix in {'mon_shark', 'mon_octopus', 'mon_cickle',
                                                       'mon_forest_jr_balrog_elite'} else 'true'
            self.assertEqual(row['acquisitionEnabled'], expected_gate)
            live[suffix] = json.loads(row['parametersJson'])['v2']
        # Independent integer arithmetic models the CSV inputs, not resolver output.
        def mul(value, bp):
            return (value * bp + 5000) // 10000
        meteor = live['boss_dimensional_lava__meteor_barrage']
        base_hit = mul(100, meteor['coefficientBp'] // meteor['hits'])
        power = live['invader_g2_elite']['ops'][0]
        cap = 500 * power['capAttackBp'] // 10000
        remaining = cap
        losses = []
        for _ in range(meteor['targets']):
            loss = 0
            for _ in range(meteor['hits']):
                bonus = min(remaining, base_hit * power['bp'] / 10000)
                loss += base_hit + int(bonus)
                remaining -= bonus
            losses.append(loss)
        down = live['invader_g3_raider']['ops'][0]['bp']
        basic = live['invader_g1_raider']
        basic_hit = mul(100, basic['coefficientBp'] // basic['hits'])
        shark = live['mon_shark']['ops'][0]
        octopus = live['mon_octopus']['ops'][0]
        expected = {'cap': cap, 'amplifiedHp': [1000-loss for loss in losses],
                    'amplifiedTotal': sum(losses), 'plainMeteor': base_hit * meteor['hits'],
                    'weakenedHp': 1000-(base_hit * (10000-down)//10000)*meteor['hits'],
                    'thirdBasicTotal': basic_hit * basic['hits'] * 5
                                      + mul(100, shark['damageBp'])
                                      + mul(100, octopus['damageBp']) * octopus['hits'],
                    'piercedTotal': mul(basic_hit, 6500) * basic['hits'],
                    'plainReducedBasic': mul(basic_hit, 5000) * basic['hits']}
        self.h.lua.globals().expected_json = json.dumps(expected)
        self.assertEqual((live['invader_g1_raider']['hits'],
                          live['invader_g1_raider']['onHitBp']), (2, 3000))
        meteor = live['boss_dimensional_lava__meteor_barrage']
        self.assertEqual((meteor['hits'], meteor['targets']), (3, 4))
        self.h.lua.globals().live_rules_json = json.dumps(live)
        self.h.load_class('HeadlessCombatActionLogic', only={'StepUnitsAdvanceUnitHandleWindup'})
        self.h.lua.execute('''
            liveRules=_HttpService:JSONDecode(live_rules_json)
            expected=_HttpService:JSONDecode(expected_json)
            function armFrom(suffix,kind,owner,recipient,tick)
                local op=nil
                for _,candidate in ipairs(liveRules[suffix].ops) do
                    if candidate.kind==kind then op=candidate break end
                end
                assert(op,kind)
                local ctx={source=owner,units=units,cues=cues,tick=tick or 1,rng=rng,
                    id='skill_monster_'..suffix,root='ARM_CAST',rule={damageType='PHYSICAL'}}
                if op.op=='ARM_ALLIES' then
                    _MonsterSkillV2EffectLogic:ApplyAllies(ctx,owner,op)
                else _MonsterSkillV2EffectLogic:ApplyArmMark(ctx,recipient,op) end
                local key=kind=='THIRD_BASIC' and ctx.id..':'..kind or kind
                return _CombatStatusLogic:Bucket(recipient,op.op=='MARK' and 'MARK' or 'ARM')[key]
            end
            function strikeLive(suffix,tick)
                local id='skill_monster_'..suffix
                local action={id=id,grade='COMMON',skillType='ACTIVE'}
                a.resolvingSkill=action
                _MonsterSkillV2CombatLogic:Strike({source=a,target=b,units=units,cues=cues,
                    projectiles={},tick=tick,rng=rng,effect={kind='MONSTER_STRIKE',skillId=id,
                        parameters={v2=liveRules[suffix]},actionSkill=action,originSkill=action}})
            end
            function directBasic(tick,root,extra)
                local effect={kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL',
                    actionSkill=a.basicSkill,rootActionId=root}
                for k,v in pairs(extra or {}) do effect[k]=v end
                local before=b.hp
                _HeadlessCombatHitPipelineLogic:ApplyDirectHit(a,b,effect,units,{},cues,tick,rng,10000)
                return before-b.hp
            end
            function expiredCount(instance)
                local count=0
                for _,cue in ipairs(cues) do
                    if cue.type=='STATUS_EXPIRE' and cue.statusInstanceId==instance then count=count+1 end
                end
                return count
            end
            function fourEnemies()
                fresh()
                -- Different IDs at the same controlled center exercise target fan-out;
                -- this fixture does not assert placement legality or collision.
                c,d,e=actor('C','MONSTER',20),actor('D','MONSTER',20),actor('E','MONSTER',20)
                units={a,b,c,d,e}
                a.attack=500
            end
        ''')

    def test_next_active_all_hits_and_targets_share_one_cast_cap(self):
        self.h.lua.execute('''
            fourEnemies()
            local caster=actor('G','PARTY',11) table.insert(units,caster)
            local power=armFrom('invader_g2_elite','NEXT_ACTIVE',caster,a,1)
            assert(power and power.remainingCap==expected.cap)
            strikeLive('boss_dimensional_lava__meteor_barrage',2)
            assert(b.hp==expected.amplifiedHp[1] and c.hp==expected.amplifiedHp[2])
            assert(d.hp==expected.amplifiedHp[3] and e.hp==expected.amplifiedHp[4])
            assert((1000-b.hp)+(1000-c.hp)+(1000-d.hp)+(1000-e.hp)==expected.amplifiedTotal)
            assert(power.charges==0 and power.remainingCap==0)
            assert(power.usedRoot=='A:skill_monster_boss_dimensional_lava__meteor_barrage:2')
            assert(expiredCount(power.statusInstanceId)==1)
            local before=b.hp
            strikeLive('boss_dimensional_lava__meteor_barrage',3)
            assert(before-b.hp==expected.plainMeteor and expiredCount(power.statusInstanceId)==1)
        ''')

    def test_next_active_down_covers_one_root_and_then_stops(self):
        self.h.lua.execute('''
            fourEnemies()
            local weaken=armFrom('invader_g3_raider','NEXT_ACTIVE_DOWN',b,a,1)
            strikeLive('boss_dimensional_lava__meteor_barrage',2)
            assert(b.hp==expected.weakenedHp and c.hp==expected.weakenedHp)
            assert(d.hp==expected.weakenedHp and e.hp==expected.weakenedHp)
            assert(weaken.charges==0 and expiredCount(weaken.statusInstanceId)==1)
            local before=b.hp
            strikeLive('boss_dimensional_lava__meteor_barrage',3)
            assert(before-b.hp==expected.plainMeteor)
            _CombatStatusLogic:Expire(a,'MARK',cues,weaken.expireTick)
            assert(_CombatStatusLogic:Bucket(a,'MARK').NEXT_ACTIVE_DOWN==nil)
            assert(expiredCount(weaken.statusInstanceId)==1)
        ''')

    def test_basic_derived_and_ultimate_do_not_consume_active_arms(self):
        self.h.lua.execute('''
            fresh()
            local caster=actor('G','PARTY',11) table.insert(units,caster)
            local power=armFrom('invader_g2_elite','NEXT_ACTIVE',caster,a,1)
            local weaken=armFrom('invader_g3_raider','NEXT_ACTIVE_DOWN',b,a,1)
            for _,effect in ipairs({
                {actionSkill=a.basicSkill},
                {actionSkill={id='DERIVED'},monsterDerived=true,evolutionDerived=true},
                {actionSkill={id='ULT',grade='ULTIMATE',skillType='ULTIMATE'}},
                {actionSkill={id='DOT'},v2Dot=true}
            }) do
                effect.damageType='PHYSICAL' effect.rootActionId='EXCLUDED'
                local result={hit=true,amount=100}
                _MonsterSkillV2PassiveLogic:BeforeHit(a,b,effect,result,units,cues,2)
                assert(result.amount==100 and power.charges==1 and weaken.charges==1)
            end
            assert(expiredCount(power.statusInstanceId)==0 and expiredCount(weaken.statusInstanceId)==0)
        ''')

    def test_third_basic_live_two_hit_efficiency_is_independent_and_nonrecursive(self):
        self.h.lua.execute('''
            fresh() b.hp=10000 b.maxHp=10000
            local shark=armFrom('mon_shark','THIRD_BASIC',a,a,1)
            local octopus=armFrom('mon_octopus','THIRD_BASIC',a,a,1)
            local expectedProgress={0,1,1,2,3}
            for castIndex=1,5 do
                local tick=castIndex+1
                strikeLive('invader_g1_raider',tick)
                assert(shark.progress==expectedProgress[castIndex] and octopus.progress==expectedProgress[castIndex])
                local before=b.hp
                strikeLive('invader_g1_raider',tick) -- Same cast is not dispatched twice.
                assert(b.hp==before)
            end
            assert(shark.charges==0 and octopus.charges==0)
            assert(shark.basicProcProgressBp==0 and octopus.basicProcProgressBp==0)
            -- Primary-hit and one proc per reserve skill use independent authored coefficients.
            assert(10000-b.hp==expected.thirdBasicTotal,10000-b.hp)
            assert(expiredCount(shark.statusInstanceId)==1 and expiredCount(octopus.statusInstanceId)==1)
        ''')

    def test_third_basic_duplicate_root_refresh_and_expiry(self):
        self.h.lua.execute('''
            fresh()
            local shark=armFrom('mon_shark','THIRD_BASIC',a,a,1)
            local octopus=armFrom('mon_octopus','THIRD_BASIC',a,a,1)
            directBasic(2,'ROOT_1') directBasic(2,'ROOT_1')
            assert(shark.progress==1 and octopus.progress==1)
            local refreshed=armFrom('mon_shark','THIRD_BASIC',a,a,3)
            assert(refreshed~=shark and refreshed.progress==nil and octopus.progress==1)
            assert(expiredCount(shark.statusInstanceId)==1)
            _CombatStatusLogic:Expire(a,'ARM',cues,octopus.expireTick)
            assert(_CombatStatusLogic:Bucket(a,'ARM')['skill_monster_mon_octopus:THIRD_BASIC']==nil)
            assert(_CombatStatusLogic:Bucket(a,'ARM')['skill_monster_mon_shark:THIRD_BASIC']==refreshed)
            assert(refreshed.charges==1)
        ''')

    def test_next_basic_miss_iframe_and_reflection_preview_preserve_charge(self):
        self.h.lua.execute('''
            fresh()
            local critical=armFrom('mon_cickle','CRITICAL_BASIC',a,a,1)
            -- Select a real RNG input whose first hit roll is below the authored dodge cap.
            for seed=1,100 do
                local trial={state=seed,drawIndex=0}
                if _HeadlessCombatResultLogic:NextRandom(trial)%10000<8000 then
                    rng={state=seed,drawIndex=0} break
                end
            end
            b.dodgeBp=8000
            assert(directBasic(2,'MISS')==0 and critical.charges==1)
            b.dodgeBp=0 b.lastHitTick=2 b.hitIFrameTicks=2
            assert(directBasic(3,'IFRAME')==0 and critical.charges==1)
            b.hitIFrameTicks=0
            local reflection=armFrom('mon_forest_jr_balrog_elite','PROJECTILE_REFLECT',b,b,3)
            assert(_MonsterSkillV2PassiveLogic:ReflectProjectile(a,b,
                {skill=a.basicSkill,impact={kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL'}},
                units,cues,4,rng))
            assert(reflection.charges==0 and critical.charges==1)
            assert(directBasic(5,'SUCCESS')==120 and critical.charges==0)
            assert(directBasic(6,'NEXT')==100 and expiredCount(critical.statusInstanceId)==1)
        ''')

    def test_next_basic_two_primary_judgments_consume_two_pierce_charges(self):
        self.h.lua.execute('''
            fresh() b.physicalReductionBp=5000 b.basePhysicalReductionBp=5000
            local pierce=armFrom('invader_g4_raider','PIERCE_BASIC',a,a,1)
            assert(pierce.charges==2)
            strikeLive('invader_g1_raider',2)
            assert(1000-b.hp==expected.piercedTotal and pierce.charges==0)
            assert(expiredCount(pierce.statusInstanceId)==1)
            local before=b.hp
            strikeLive('invader_g1_raider',3)
            assert(before-b.hp==expected.plainReducedBasic)
        ''')

    def test_dead_pending_target_cancels_windup_without_consuming_arms(self):
        self.h.lua.execute('''
            fresh()
            local critical=armFrom('mon_cickle','CRITICAL_BASIC',a,a,1)
            local shark=armFrom('mon_shark','THIRD_BASIC',a,a,1)
            b.hp=0 b.alive=false
            a.basicSkill={id='BASIC',cooldownTicks=5,recoveryTicks=1,
                effect={kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL'}}
            a.state='WINDUP' a.stateUntil=2 a.pendingSkill=a.basicSkill a.pendingTargetId=b.id
            local ctx={units=units,projectiles={},cues=cues,tick=2,rng=rng,coverage={},
                basisPoints=10000,activePadding=1,activeFloorBp=5000,
                setState=function(unit,state,untilTick) unit.state=state unit.stateUntil=untilTick end}
            assert(_HeadlessCombatActionLogic:StepUnitsAdvanceUnitHandleWindup(ctx,a))
            assert(a.state=='RECOVERY' and a.pendingSkill==nil)
            assert(critical.charges==1 and shark.charges==1 and shark.progress==nil)
            assert(expiredCount(critical.statusInstanceId)==0 and expiredCount(shark.statusInstanceId)==0)
        ''')


if __name__ == '__main__':
    unittest.main()
