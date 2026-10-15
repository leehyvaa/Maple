"""Regression coverage for the live 50ms skill clock and combined combat effects."""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import monster_skill_v2_effect_regression as fixture
from skill_mechanics_scalar_cases import controlled_strengths


class SkillSynergyContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.V2Effects.setUpClass()
        cls.rules = fixture.V2Effects.rules
        with (fixture.ROOT / 'RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv').open(encoding='utf-8-sig', newline='') as source:
            rows = list(csv.DictReader(source))
        cls.unique_rules = {r['stageSkillId']: {
            'stageSkillId': r['stageSkillId'], 'family': r['familyId'], 'behaviorKey': r['behaviorKey'],
            'stage': int(r['stage']), 'activationMode': r['activationMode'], 'parameters': json.loads(r['parametersJson'])
        } for r in controlled_strengths(rows)}

    def setUp(self):
        fixture.V2Effects.setUp(self)
        for name in ['UniqueSkillEvolutionRuntimeDomainLogic', 'UniqueSkillEvolutionCombatLogic', 'SharedBossCombatPolicyLogic']:
            self.h.load_class(name)
        self.h.lua.globals().uniqueRules = self.h.lua.table_from(self.unique_rules, recursive=True)
        maximum = self.h.load_class('UniqueSkillEvolutionCatalogLogic', only={'GetMaximumStage'})
        maximum['MaximumStage'] = max(rule['stage'] for rule in self.unique_rules.values())
        self.h.lua.execute('''
            values.STEP_MS=50 -- Retain the legacy DEFAULT_HEADLESS_TICK_MS=100 deliberately.
            values.PROJECTILE_SIZE_BP=10000
            _CombatSpatialCatalogLogic.GetInteger=function(self,key) return values[key] or 1 end
            function unique(unit,family,stage)
                unit.evolutions={}
                local rule=uniqueRules['unique_v2_'..family..'_s'..stage]
                _UniqueSkillEvolutionCombatLogic:AddState(unit,rule)
                unit.evolution=unit.evolutions[1];unit.uniqueCombatRule=rule
            end
        ''')

    def runlua(self, code):
        self.h.lua.execute(code)

    def test_all_active_cooldowns_match_live_clock_and_explicit_projection(self):
        red_seconds = float(next(row['cooldownSec'] for row in self.rules if row['skillId'] == 'skill_monster_mon_red_drake'))
        self.h.lua.globals().expectedRedTicks = int(red_seconds * 1000 / 50)
        self.h.lua.globals().expectedLegacyRedTicks = int(red_seconds * 1000 / 100)
        self.runlua('''
            -- Initialize through the public catalog; its storage is intentionally private.
            local red=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_red_drake')
            assert(red.cooldownTicks==expectedRedTicks,red.cooldownTicks)
            local channel=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_martian')
            assert(channel.windupTicks==10,channel.windupTicks)
            assert(_CombatSkillCatalogLogic:GetSkill(channel.id).windupTicks==10)
            assert(_CombatSkillCatalogLogic:DurationSecondsToTicks(2)==40)
            local legacy=_CombatSkillCatalogLogic:BuildRuntimeSkill(red.id,100)
            assert(legacy.cooldownTicks==expectedLegacyRedTicks)
        ''')
        active = [r for r in self.rules if r['kind'] == 'ACTIVE']
        self.assertEqual(len(active), 138)
        for row in active:
            ticks = self.h.lua.eval('_CombatSkillCatalogLogic.GetHeadlessSkill')(self.h.lua.globals()._CombatSkillCatalogLogic, row['skillId'])['cooldownTicks']
            self.assertEqual(ticks, int(float(row['cooldownSec']) * 1000 / 50), row['skillId'])

    def test_erode_preserves_harmful_heal_reduction(self):
        self.runlua('''
            fresh();cast('mon_fire_boar',1)
            local key='skill_monster_mon_fire_boar:v2HealingReductionBp:'
            _MonsterSkillV2EffectLogic:Erode(b,.3,false,2)
            assert(b.uniqueTimedBonuses[key].expireTick==41)
            assert(b.v2HealingReductionBp==1000)
            _CombatManaStateLogic:ApplyTimedBonus(b,'ordinary',{attack=20},100)
            _MonsterSkillV2EffectLogic:Erode(b,.3,false,2)
            assert(b.uniqueTimedBonuses.ordinary.expireTick==94)
        ''')

    def test_erode_preserves_mixed_and_protected_bonuses(self):
        self.runlua('''
            fresh()
            _CombatManaStateLogic:ApplyTimedBonus(b,'mixed',{attack=20,v2HealingReductionBp=1000},100)
            _CombatManaStateLogic:ApplyTimedBonus(b,'protected',{attack=20},100)
            b.uniqueTimedBonuses.protected.protected=true
            _MonsterSkillV2EffectLogic:Erode(b,.3,false,2)
            assert(b.uniqueTimedBonuses.mixed.expireTick==100)
            assert(b.uniqueTimedBonuses.protected.expireTick==100)
        ''')

    def test_burn_extension_keeps_linked_healing_reduction_until_expiry(self):
        self.runlua('''
            fresh();cast('mon_fire_boar',1);cast('mon_lava_fire_stone_ball',2)
            local mark=b.v2Marks['skill_monster_mon_fire_boar:DOT']
            local key='skill_monster_mon_fire_boar:v2HealingReductionBp:'
            assert(mark.expireTick==49)
            assert(b.uniqueTimedBonuses[key].expireTick==49)
            advance(41);assert(b.v2HealingReductionBp==1000)
            advance(49);assert(b.v2HealingReductionBp==0)
            assert(b.uniqueTimedBonuses[key]==nil)
        ''')

    def test_cleanse_removes_linked_bonus_immediately_and_preserves_independent_bonus(self):
        self.runlua('''
            fresh();cast('mon_fire_boar',1)
            _CombatManaStateLogic:ApplyTimedBonus(b,'independent',{v2HealingReductionBp=2000},100)
            _HeadlessCombatVitalEffectLogic:ApplyDispelKindEffect(a,b,{rateBp=10000},cues,2,10000,rng)
            assert(next(b.v2Marks)==nil)
            assert(b.v2HealingReductionBp==2000)
            assert(b.uniqueTimedBonuses.independent~=nil)
            advance(21);assert(b.v2HealingReductionBp==2000)
        ''')

    def test_recast_replaces_link_without_stacking_or_old_caster_pulse(self):
        self.runlua('''
            fresh();cast('mon_fire_boar',1)
            local old=b.v2Marks['skill_monster_mon_fire_boar:DOT']
            local c=actor('C','PARTY',19);table.insert(units,c)
            local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_fire_boar')
            _HeadlessCombatEffectLogic:ApplyEffect({source=c,target=b,effect=skill.effect,units=units,cues=cues,tick=1,rng=rng})
            local mark=b.v2Marks['skill_monster_mon_fire_boar:DOT']
            local buff=b.uniqueTimedBonuses['skill_monster_mon_fire_boar:v2HealingReductionBp:']
            assert(mark~=old and mark.sourceId=='C' and buff.linkedDot==mark)
            assert(b.v2HealingReductionBp==1000)
            local hp=b.hp
            _MonsterSkillV2EffectLogic:Apply({source=a,units=units,cues=cues,tick=21,id=skill.id,rule={},root='OLD',rng=rng},b,old.op)
            assert(b.hp==hp)
        ''')

    def test_gravity_debuff_count_deduplicates_and_excludes_expired_area(self):
        self.runlua('''
            fresh();unique(a,'gravity',3);b.controlImmune=true;a.mp=3
            _UniqueSkillEvolutionCombatLogic:Cast(_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng),b)
            _UniqueSkillEvolutionCombatLogic:Tick(units,cues,21,rng)
            assert(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,21)==2)
            b.statuses.SLOW={id='SLOW',expireTick=100}
            assert(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,21)==2)
            local expiry=a.evolution.area.expire
            b.statuses.SLOW.expireTick=expiry
            assert(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,expiry)==0)
        ''')

    def test_poison_counts_damage_and_healing_reduction_as_distinct_types(self):
        self.runlua('''
            fresh();unique(a,'venom',3);a.evolution.owned.B={stacks=5,expire=100,nextTick=100}
            assert(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,1)==3)
            b.statuses.WEAKEN={id='WEAKEN',expireTick=100,magnitudeBp=1000}
            assert(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,1)==3)
            assert(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,100)==0)
        ''')

    def test_partial_onhit_credit_is_shared_by_unique_and_monster_stacks(self):
        self.runlua('''
            fresh('mon_white_fang');unique(a,'venom',2)
            cast('invader_g1_raider',1)
            assert((b.v2Stacks['skill_monster_mon_white_fang'] or {}).count==nil)
            assert(a.evolution.owned.B==nil)
            cast('invader_g1_raider',2)
            assert(b.v2Stacks['skill_monster_mon_white_fang'].count==1)
            assert(a.evolution.owned.B.stacks==1)
            assert(a.evolution.basicProcProgressBp==2000)
            cast('invader_g1_raider',3);cast('invader_g1_raider',4)
            assert(b.v2Stacks['skill_monster_mon_white_fang'].count==2)
            assert(a.evolution.owned.B.stacks==2)
        ''')

    def test_primary_duplicate_and_generated_hit_never_add_extra_stacks(self):
        self.runlua('''
            fresh('mon_white_fang');unique(a,'venom',2);a.resolvingSkill=a.basicSkill
            hit(a,b,10000,1);hit(a,b,10000,1)
            assert(a.evolution.owned.B.stacks==1)
            assert(b.v2Stacks['skill_monster_mon_white_fang'].count==1)
            local ctx={source=a,units=units,cues=cues,tick=2,rng=rng,id='CHILD',rule={},root='CHILD'}
            _CombatSkillPrimitiveLogic:Damage(ctx,b,1000,{})
            assert(a.evolution.owned.B.stacks==1)
            assert(b.v2Stacks['skill_monster_mon_white_fang'].count==1)
        ''')

    def test_partial_efficiency_applies_to_third_basic_counter(self):
        self.runlua('''
            fresh();a.v2Arms.THIRD_BASIC={id='ARM',expireTick=100,charges=1,count=1,targets=1,radius=0,damageBp=1000,hits=1}
            cast('invader_g1_raider',1)
            assert(a.v2Arms.THIRD_BASIC.progress==0 and a.v2Arms.THIRD_BASIC.charges==1)
            local before=b.hp;cast('invader_g1_raider',2)
            assert(a.v2Arms.THIRD_BASIC.progress==1 and a.v2Arms.THIRD_BASIC.charges==0)
            assert(before-b.hp==70,before-b.hp)
        ''')

    def test_basic_tagged_active_keeps_independent_resonance_replays(self):
        self.runlua('''
            fresh();unique(a,'resonance',5)
            a.evolution.charge=a.evolution.rule.parameters.chargeMax
            local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_invader_g1_raider')
            _UniqueSkillEvolutionCombatLogic:BeginAction(a,skill,1);a.resolvingSkill=skill
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect=skill.effect,units=units,cues=cues,tick=1,rng=rng})
            local count=0
            for _,event in ipairs(a.evolution.events) do
                if event.eventKind=='REPLAY' then count=count+1;assert(event.coefficientBp==2340,event.coefficientBp) end
            end
            assert(count==2,count)
        ''')

    def test_weaken_scales_base_flat_and_stat_damage_once(self):
        self.runlua('''
            fresh();a.evolutionWeakenBp=1000;a.stats={int=100}
            local function damage(effect)
                return _HeadlessCombatDamageResolutionLogic:ResolveDamageKindModifiers(a,b,effect,rng,10000).amount
            end
            assert(damage({kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000})==90)
            assert(damage({kind='DAMAGE',damageType='PHYSICAL',coefficientBp=0,flatDamage=100})==90)
            assert(damage({kind='DAMAGE',damageType='PHYSICAL',coefficientBp=0,bonusStats={int=1}})==90)
            assert(damage({kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000,flatDamage=100,bonusStats={int=1}})==270)
            a.evolutionWeakenBp=20000
            assert(damage({kind='DAMAGE',damageType='PHYSICAL',coefficientBp=0,flatDamage=100})==1) -- Existing minimum-hit contract.
        ''')

    def test_resonance4_replays_base_and_resonance5_replays_amplified_power(self):
        self.runlua('''
            for stage=4,5 do
                fresh();unique(a,'resonance',stage);a.stats={int=100}
                local p=a.evolution.rule.parameters;a.evolution.charge=p.chargeMax
                local skill={id='ELIGIBLE',skillType='ACTIVE',effect={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000,flatDamage=100,bonusStats={int=1}}}
                _UniqueSkillEvolutionCombatLogic:BeginAction(a,skill,1);a.resolvingSkill=skill
                _HeadlessCombatEffectLogic:ApplyDamageKindEffect(a,b,skill.effect,units,{},cues,1,rng,10000)
                local event=a.evolution.events[1]
                local boost=stage==5 and 1+p.boostBp/10000 or 1
                assert(event.coefficientBp==math.floor(10000*p.replayBp/10000*boost))
                assert(math.abs(event.effect.flatDamage-100*p.replayBp/10000*boost)<.000001)
                local before=b.hp
                _UniqueSkillEvolutionCombatLogic:Tick(units,cues,event.tick,rng)
                local expected=math.floor(300*p.replayBp/10000*boost+.5)
                assert(before-b.hp==expected,tostring(before-b.hp)..':'..expected)
            end
        ''')

    def test_dot_echo_reflection_do_not_create_direct_hit_iframe(self):
        self.runlua('''
            for _,extra in ipairs({{v2Dot=true},{},{evolutionReflection=true}}) do
                fresh();b.hitIFrameTicks=2
                local ctx={source=a,units=units,cues=cues,tick=10,rng=rng,id='DERIVED',rule={},root='DERIVED'}
                _CombatSkillPrimitiveLogic:Damage(ctx,b,500,extra)
                local hp=b.hp
                hit(a,b,10000,11,{ignoreHitIFrame=false})
                assert(hp-b.hp==100)
                hp=b.hp;hit(a,b,10000,12,{ignoreHitIFrame=false});assert(b.hp==hp)
            end
        ''')

    def test_full_clock_applied_attack_speed_accelerates_poison_without_dot_iframe_loss(self):
        sys.path.insert(0, str(fixture.ROOT))
        from tools.msw.balance.power_host import PowerHost
        from tools.msw.balance.power_simulator import base_build
        class MechanicHost(PowerHost):
            def rows(self, name):
                rows = super().rows(name)
                return controlled_strengths(rows) if name in ('MonsterSkillData', 'UniqueSkillEvolutionData') else rows
        host = MechanicHost(fixture.ROOT, gates={}, verify_each_snapshot=False)
        host.lua.execute((fixture.ROOT / 'tools/msw/fixtures/skill_synergy_full_clock.lua').read_text(encoding='utf-8'))
        build = base_build('physical')
        build['character']['uniqueSkillId'] = 'unique_v2_venom'
        build['character']['uniqueSkillLevel'] = 2
        snapshot = host.snapshot(build)
        for seed in [1, 7, 123]:
            baseline = host.plain(host.lua.globals().reviewBattle(host.table(snapshot), seed, 80, False, None))
            haste = host.plain(host.lua.globals().reviewBattle(host.table(snapshot), seed, 80, False, 'skill_monster_mon_manon'))
            self.assertEqual(baseline['basicProcs'], baseline['basics'])
            self.assertEqual(baseline['finalStacks'], 4)
            self.assertEqual(haste['basicProcs'], haste['basics'])
            self.assertEqual(haste['finalStacks'], 5)
            self.assertGreater(haste['basics'], baseline['basics'])
            self.assertEqual(haste['firstDotCap'], haste['basicTicks'][4],
                             'the fifth successful primary hit must apply the fifth poison stack immediately')
        host.verify()

    def test_resonance_does_not_consume_charge_on_ultimate_grade(self):
        # Ultimate is grade-owned (2026-10-04); skillType no longer decides the exemption.
        self.runlua('''
            fresh();unique(a,'resonance',5);a.evolution.charge=3
            local skill={id='ULT',grade='ULTIMATE',skillType='ACTIVE',effect={kind='DAMAGE',coefficientBp=10000}}
            _UniqueSkillEvolutionCombatLogic:BeginAction(a,skill,1)
            assert(a.evolution.charge==3,a.evolution.charge)
            assert(skill.evolutionBoostBp==nil and skill.evolutionReplayBp==nil)
        ''')

    def test_ally_mark_excludes_other_expedition_and_preserves_its_cap(self):
        self.runlua('''
            fresh();cast('invader_g1_elite',1)
            a.bossCombatMode='SHARED_BOSS';a.partyId='P1'
            b.bossCombatMode='SHARED_BOSS';b.boss=true
            local c=actor('C','PARTY',19);c.bossCombatMode='SHARED_BOSS';c.partyId='P2';table.insert(units,c)
            local mark=b.v2Marks.ALLY_DAMAGE
            local result={amount=100}
            _MonsterSkillV2PassiveLogic:BeforeHit(c,b,{kind='DAMAGE',damageType='PHYSICAL'},result,units,cues,2)
            assert(result.amount==100,result.amount);assert(mark.remainingCap==60,mark.remainingCap)
            c.partyId='P1';result={amount=100}
            _MonsterSkillV2PassiveLogic:BeforeHit(c,b,{kind='DAMAGE',damageType='PHYSICAL'},result,units,cues,3)
            assert(result.amount==110,result.amount);assert(mark.remainingCap==50)
        ''')

    def test_resonance5_replay_includes_inherited_action_amplification(self):
        self.runlua('''
            fresh();unique(a,'resonance',5)
            _UniqueSkillEvolutionCombatLogic:AddState(a,uniqueRules.unique_v2_resonance_s3)
            for _,state in ipairs(a.evolutions) do state.charge=state.rule.parameters.chargeMax end
            local skill={id='DIRECT',skillType='ACTIVE',effect={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000}}
            _UniqueSkillEvolutionCombatLogic:BeginAction(a,skill,1);a.resolvingSkill=skill
            hit(a,b,10000,1)
            assert(1000-b.hp==156,1000-b.hp)
            local event=a.evolutions[1].events[1]
            assert(event.coefficientBp==9360,event.coefficientBp)
        ''')

    def test_resonance_replay_freezes_weaken_and_skill_damage_buffs(self):
        self.runlua('''
            local damages={}
            for index=1,2 do
                fresh();unique(a,'resonance',5);a.evolution.charge=3
                a.evolutionWeakenBp=1000;a.v2SkillDamageBp=1000
                local skill={id='DIRECT',skillType='ACTIVE',effect={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000}}
                _UniqueSkillEvolutionCombatLogic:BeginAction(a,skill,1);a.resolvingSkill=skill
                hit(a,b,10000,1)
                local event=a.evolution.events[1]
                if index==2 then a.evolutionWeakenBp=0;a.v2SkillDamageBp=2000 end
                local before=b.hp
                _UniqueSkillEvolutionCombatLogic:Tick(units,cues,event.tick,rng)
                damages[index]=before-b.hp
            end
            assert(damages[1]==damages[2],tostring(damages[1])..':'..tostring(damages[2]))
        ''')

    def test_reflection_cap_is_not_amplified_by_own_skill_damage_buff(self):
        self.runlua('''
            fresh();cast('mon_bonefish',1);a.v2SkillDamageBp=10000;b.attack=500
            local before=b.hp
            hit(b,a,10000,2)
            assert(before-b.hp==30,before-b.hp)
        ''')

    def test_poison_applies_and_harvest_removes_weaken_in_the_same_tick(self):
        self.runlua('''
            fresh();unique(a,'venom',4);a.resolvingSkill=a.basicSkill
            hit(a,b,10000,1)
            assert(b.evolutionWeakenBp==200,b.evolutionWeakenBp)
            assert(b.evolutionHealReductionBp==500,b.evolutionHealReductionBp)
            hit(a,b,10000,2);hit(a,b,10000,3)
            local ctx=_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,3,rng)
            _UniqueSkillEvolutionCombatLogic:Cast(ctx,b)
            assert(b.evolutionWeakenBp==0,b.evolutionWeakenBp)
            assert(b.evolutionHealReductionBp==0,b.evolutionHealReductionBp)
        ''')

    def test_frost_and_gravity_apply_slow_without_waiting_for_next_tick(self):
        self.runlua('''
            fresh();unique(a,'frost',3);a.resolvingSkill=a.basicSkill
            hit(a,b,10000,1)
            assert(b.evolutionSlowBp==1500,b.evolutionSlowBp)
            fresh();unique(a,'gravity',3)
            _UniqueSkillEvolutionCombatLogic:Cast(_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng),b)
            assert(b.evolutionSlowBp==2000,b.evolutionSlowBp)
        ''')

    def test_rock_obstacle_does_not_inherit_targets_unique_combat_states(self):
        self.runlua('''
            fresh();unique(b,'bulwark',3);b.team='RIVAL'
            cast('mon_forest_mix_golem_elite',1)
            local rock=nil
            for _,unit in ipairs(units) do if unit.isSkillObstacle then rock=unit end end
            assert(rock~=nil)
            assert(#_UniqueSkillEvolutionCombatLogic:States(rock)==0)
            assert(rock.evolution==nil and rock.uniqueCombatRule==nil)
            local before=a.hp
            hit(a,rock,10000,2)
            assert(a.hp==before)
        ''')

    def test_harvest_and_owner_death_preserve_other_casters_strongest_poison(self):
        self.runlua('''
            fresh();unique(a,'venom',4)
            local c=actor('C','PARTY',19);table.insert(units,c);unique(c,'venom',3)
            a.evolution.owned.B={stacks=3,expire=100,nextTick=100}
            c.evolution.owned.B={stacks=2,expire=100,nextTick=100}
            _UniqueSkillEvolutionCombatLogic:RefreshDebuffs(b,units,1)
            assert(b.evolutionWeakenBp==600 and b.evolutionHealReductionBp==1500)
            _UniqueSkillEvolutionCombatLogic:Cast(_UniqueSkillEvolutionCombatLogic:Context(a,units,cues,1,rng),b)
            assert(b.evolutionWeakenBp==400 and b.evolutionHealReductionBp==1000)
            c.alive=false;c.hp=0
            _UniqueSkillEvolutionCombatLogic:Tick(units,cues,2,rng)
            assert(b.evolutionWeakenBp==0 and b.evolutionHealReductionBp==0)
        ''')

    def test_replay_freezes_explicit_zero_against_buffs_applied_after_launch(self):
        self.runlua('''
            fresh();unique(a,'resonance',5);a.evolution.charge=3
            local skill={id='DIRECT',skillType='ACTIVE',effect={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000}}
            _UniqueSkillEvolutionCombatLogic:BeginAction(a,skill,1);a.resolvingSkill=skill
            hit(a,b,10000,1)
            local event=a.evolution.events[1]
            assert(event.offense.evolutionWeakenBp==0 and event.offense.v2SkillDamageBp==0)
            a.evolutionWeakenBp=5000;a.v2SkillDamageBp=5000
            local before=b.hp
            _UniqueSkillEvolutionCombatLogic:Tick(units,cues,event.tick,rng)
            assert(before-b.hp==78,before-b.hp)
        ''')

    def test_homing_volley_tracks_moving_target(self):
        self.runlua('''
            fresh();b.mp=3
            local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_ruins_samiho_elite')
            a.resolvingSkill=skill;local projectiles={}
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect={kind='SPAWN_PROJECTILE',speedMilliPerTick=100,impact=skill.effect},units=units,projectiles=projectiles,cues=cues,tick=1,rng=rng})
            local point=_PlacementCombatGridLogic:Cell(21);b.cell=21;b.gridQ=point.q;b.gridR=point.r;b.positionMilli=math.floor(point.x*10)
            _HeadlessCombatEffectLogic:LandProjectiles(units,projectiles,cues,100,rng,{})
            assert(b.hp==925,b.hp);assert(b.mp==2,b.mp);assert(b.statuses.STUN~=nil)
        ''')

    def test_line_projectile_uses_launch_origin_after_caster_moves(self):
        self.runlua('''
            fresh();local first=_PlacementCombatGridLogic:Cell(a.cell);local second=_PlacementCombatGridLogic:Cell(b.cell)
            local dq,dr=second.q-first.q,second.r-first.r
            local nextCell=nil;local farCell=nil
            for cell=1,56 do
                local point=_PlacementCombatGridLogic:Cell(cell)
                if point.q==first.q+2*dq and point.r==first.r+2*dr then nextCell=cell end
                if _PlacementCombatGridLogic:Distance(cell,b.cell)>3 then farCell=cell end
            end
            assert(nextCell~=nil and farCell~=nil)
            local c=actor('C','MONSTER',nextCell);table.insert(units,c)
            local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_invader_g2_raider');a.resolvingSkill=skill
            local projectiles={}
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect={kind='SPAWN_PROJECTILE',speedMilliPerTick=100,impact=skill.effect},units=units,projectiles=projectiles,cues=cues,tick=1,rng=rng})
            local point=_PlacementCombatGridLogic:Cell(farCell);a.cell=farCell;a.gridQ=point.q;a.gridR=point.r;a.positionMilli=math.floor(point.x*10)
            _HeadlessCombatEffectLogic:LandProjectiles(units,projectiles,cues,100,rng,{})
            assert(b.hp==940,b.hp);assert(c.hp==937,c.hp)
        ''')

    def test_projectile_reflection_previews_skill_damage_bonus(self):
        self.runlua('''
            fresh();a.v2SkillDamageBp=5000;a.resolvingSkill={id='SPELL',skillType='ACTIVE'}
            b.v2Arms.PROJECTILE_REFLECT={id='REFLECT',charges=1,expireTick=100,rateBp=2000,capAttackBp=5000}
            _MonsterSkillV2PassiveLogic:ReflectProjectile(a,b,{impact={kind='DAMAGE',damageType='MAGICAL',coefficientBp=10000}},units,cues,1,rng)
            assert(a.hp==970,a.hp)
        ''')

    def test_projectile_reflection_previews_incoming_physical_reduction(self):
        self.runlua('''
            fresh();b.physicalDamageReductionBp=5000;a.resolvingSkill={id='SPELL',skillType='ACTIVE'}
            b.v2Arms.PROJECTILE_REFLECT={id='REFLECT',charges=1,expireTick=100,rateBp=2000,capAttackBp=5000}
            _MonsterSkillV2PassiveLogic:ReflectProjectile(a,b,{impact={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000}},units,cues,1,rng)
            assert(a.hp==990,a.hp)
        ''')

    def test_projectile_reflection_previews_basic_enhancement_without_consuming_it(self):
        self.runlua('''
            fresh();a.v2Arms.CRITICAL_BASIC={id='CRIT',charges=1,expireTick=100,forcedCriticalBp=12000}
            b.v2Arms.PROJECTILE_REFLECT={id='REFLECT',charges=1,expireTick=100,rateBp=2000,capAttackBp=5000}
            _MonsterSkillV2PassiveLogic:ReflectProjectile(a,b,{skill=a.basicSkill,impact={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000}},units,cues,1,rng)
            assert(a.hp==976,a.hp);assert(a.v2Arms.CRITICAL_BASIC.charges==1)
        ''')

    def test_isolation_blocks_external_attack_side_effects_and_primary_procs(self):
        self.runlua('''
            fresh();cast('boss_dimensional_lava',1)
            local c=actor('C','PARTY',19);table.insert(units,c);unique(c,'venom',3)
            c.resolvingSkill=c.basicSkill;hit(c,b,10000,2)
            assert(b.hp==1000);assert(c.evolution.owned.B==nil)
            local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_fire_boar');c.resolvingSkill=skill
            _HeadlessCombatEffectLogic:ApplyEffect({source=c,target=b,effect=skill.effect,units=units,cues=cues,tick=3,rng=rng})
            assert(b.hp==1000);assert(next(b.v2Marks)==nil);assert((b.v2HealingReductionBp or 0)==0)
            c.resolvingSkill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_cold_eye')
            b.skills={{id='RUNNING',skillType='ACTIVE'}};b.cooldownUntil.RUNNING=100
            _HeadlessCombatEffectLogic:ApplyEffect({source=c,target=b,effect=c.resolvingSkill.effect,units=units,cues=cues,tick=4,rng=rng})
            assert(b.cooldownUntil.RUNNING==100)
        ''')

    def test_overlapping_areas_remove_only_exact_owner_even_for_suffix_related_ids(self):
        self.runlua('''
            fresh();local c=actor('BA','PARTY',19);local d=actor('D','MONSTER',21);units={c,a,b,d}
            local ca={source=a,units=units,cues=cues,tick=1,rng=rng,id='AREA_TEST',root='A:AREA_TEST:1',rule={targets=4}}
            local cc={source=c,units=units,cues=cues,tick=1,rng=rng,id='AREA_TEST',root='BA:AREA_TEST:1',rule={targets=4}}
            local op={op='AREA',radius=1,sec=3,stats={attackSpeed=-1200}}
            _MonsterSkillV2SpatialLogic:Apply(ca,b,op);_MonsterSkillV2SpatialLogic:Apply(cc,d,op)
            assert(b.v2AttackSpeedBp==-2400,b.v2AttackSpeedBp)
            local moved=nil
            for cell=1,56 do
                if _PlacementCombatGridLogic:Distance(cell,20)>1 and _PlacementCombatGridLogic:Distance(cell,21)<=1 then moved=cell break end
            end
            assert(moved~=nil)
            local point=_PlacementCombatGridLogic:Cell(moved);b.cell=moved;b.gridQ=point.q;b.gridR=point.r;b.positionMilli=math.floor(point.x*10)
            local areaA=a.v2Jobs[1].op;local areaC=c.v2Jobs[1].op;ca.tick=2;cc.tick=2
            _MonsterSkillV2SpatialLogic:AreaTick(cc,d,areaC)
            _MonsterSkillV2SpatialLogic:AreaTick(ca,b,areaA)
            assert(b.v2AttackSpeedBp==-1200,b.v2AttackSpeedBp)
        ''')

    def test_boss_poison_uses_the_same_debuff_kind_as_unique_poison(self):
        self.runlua('''
            fresh();unique(a,'venom',3);a.evolution.owned.B={stacks=1,expire=100,nextTick=100}
            cast('boss_hidden_stumpy__spore_burst',1)
            assert(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,1)==3)
        ''')

    def test_isolation_keeps_existing_non_healing_ally_buff_contract(self):
        self.runlua('''
            fresh();cast('boss_dimensional_lava',1)
            local c=actor('C','MONSTER',21);table.insert(units,c)
            _CombatSkillPrimitiveLogic:Stat({source=c,units=units,cues=cues,tick=2,id='ALLY',rule={},root='ALLY'},b,'naturalManaRateBp',800,2,'')
            assert(b.naturalManaRateBp==800)
        ''')

    def test_homing_does_not_change_ordinary_cell_hits_or_switch_from_dead_target(self):
        self.runlua('''
            fresh();local flights={}
            local skill={id='ORDINARY',effect={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000}}
            a.resolvingSkill=skill
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect={kind='SPAWN_PROJECTILE',speedMilliPerTick=100,impact=skill.effect},units=units,projectiles=flights,cues=cues,tick=1,rng=rng})
            local point=_PlacementCombatGridLogic:Cell(21);b.cell=21;b.gridQ=point.q;b.gridR=point.r;b.positionMilli=math.floor(point.x*10)
            _HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,100,rng,{})
            assert(b.hp==1000)
            fresh();flights={};a.resolvingSkill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_ruins_samiho_elite')
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=b,effect={kind='SPAWN_PROJECTILE',speedMilliPerTick=100,impact=a.resolvingSkill.effect},units=units,projectiles=flights,cues=cues,tick=1,rng=rng})
            b.hp=0;b.alive=false
            local c=actor('REPLACEMENT','MONSTER',20);table.insert(units,c)
            _HeadlessCombatEffectLogic:LandProjectiles(units,flights,cues,100,rng,{})
            assert(c.hp==1000)
        ''')


    def test_distinct_third_basic_skills_both_trigger_without_replacing_each_other(self):
        self.runlua('''
            fresh();cast('mon_shark',1);cast('mon_octopus',2)
            a.resolvingSkill=a.basicSkill
            hit(a,b,10000,3);hit(a,b,10000,4);hit(a,b,10000,5)
            assert(b.hp==600,b.hp) -- Three basics + shark 60 + octopus 4x10.
        ''')

    def test_same_third_basic_recast_refreshes_one_instance(self):
        self.runlua('''
            fresh();cast('mon_shark',1);cast('mon_shark',2)
            a.resolvingSkill=a.basicSkill
            hit(a,b,10000,3);hit(a,b,10000,4);hit(a,b,10000,5)
            assert(b.hp==640,b.hp)
        ''')

    def test_third_basic_counts_each_primary_hit_once(self):
        self.runlua('''
            fresh();cast('mon_shark',1);a.resolvingSkill=a.basicSkill
            local key='skill_monster_mon_shark:THIRD_BASIC'
            hit(a,b,10000,2);hit(a,b,10000,2);hit(a,b,10000,3)
            assert(a.v2Arms[key].charges==1 and a.v2Arms[key].progress==2)
            hit(a,b,10000,4)
            assert(a.v2Arms[key].charges==0 and b.hp==540,b.hp)
        ''')

    def test_expired_startup_shield_does_not_retaliate(self):
        self.runlua('''
            fresh('mon_forest_mix_golem')
            local shield=a.monsterPassives[1].shield
            shield.amount=0
            _MonsterSkillV2PassiveLogic:ShieldBroken(a,units,cues,shield.expireTick,rng)
            assert(not a.monsterPassives[1].broken and b.hp==1000)
        ''')

    def test_storage_never_stores_damage_that_was_not_prevented(self):
        self.runlua('''
            fresh('mon_iron_mutt')
            for tick=1,20 do hit(b,a,100,tick) end
            assert(a.hp==980,a.hp)
            local stored=0
            for _,batch in ipairs(a.monsterPassives[1].batches or {}) do stored=stored+batch.amount end
            assert(stored==0,stored)
            hit(b,a,10000,21)
            stored=0
            for _,batch in ipairs(a.monsterPassives[1].batches or {}) do stored=stored+batch.amount end
            assert(a.hp==888 and stored==8,tostring(a.hp)..':'..stored)
        ''')

    def test_explicit_shield_break_fires_retaliation_immediately_once(self):
        self.runlua('''
            fresh('mon_forest_mix_golem')
            a.physicalReductionBp=8000
            table.insert(a.shieldStacks,{amount=200,expireTick=100})
            local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_lava_pianus_elite')
            b.resolvingSkill=skill
            _HeadlessCombatEffectLogic:ApplyEffect({source=b,target=a,effect=skill.effect,units=units,cues=cues,tick=1,rng=rng})
            local state=a.monsterPassives[1]
            assert(state.shield.amount==0)
            assert(state.broken and b.hp==980,b.hp)
            hit(b,a,100,2);assert(b.hp==980,b.hp)
        ''')

if __name__ == '__main__':
    unittest.main()
