"""Skill descriptions exercised through the actual authored combat entry points.

Native dataset transport/logging use the existing host fixture; Maker is checked separately.
"""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Module import (not the TestCase class) so unittest does not re-run all V2Effects tests in this file;
# they already run in monster_skill_v2_effect_regression itself.
import monster_skill_v2_effect_regression as v2_support
ROOT = v2_support.ROOT


class SkillDescriptionContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v2_support.V2Effects.setUpClass()
        cls.rules = v2_support.V2Effects.rules

    def setUp(self):
        v2_support.V2Effects.setUp(self)
        self.h.load_class('SharedBossCombatPolicyLogic')

    def runlua(self, code):
        self.h.lua.execute(code)

    def test_v2_dot_reduction_and_healing_use_real_pipeline_and_second_cap(self):
        self.runlua('''
            fresh('invader_g4_scout');a.hp=500;b.attack=1000
            local ctx={source=b,units=units,cues=cues,tick=1,rng=rng,id='DOT',rule={},root='DOT'}
            _CombatSkillPrimitiveLogic:Damage(ctx,a,500,{v2Dot=true})
            assert(a.hp==465,a.hp) -- 50 incoming, 10 prevented, 5 healed.
            ctx.tick=2;_CombatSkillPrimitiveLogic:Damage(ctx,a,500,{v2Dot=true})
            assert(a.hp==430,a.hp)
            ctx.tick=3;_CombatSkillPrimitiveLogic:Damage(ctx,a,500,{v2Dot=true})
            assert(a.hp==390,a.hp) -- One-second healing cap of 10 HP is exhausted.
            assert(next(a.v2Arms)==nil)
        ''')

    def test_duel_blocks_derived_damage_but_keeps_participant_dot(self):
        self.runlua('''
            cast('boss_dimensional_lava',1)
            local outsider=actor('C','PARTY',19);table.insert(units,outsider)
            local ctx={source=outsider,units=units,cues=cues,tick=2,rng=rng,id='OUT',rule={},root='OUT'}
            _CombatSkillPrimitiveLogic:Damage(ctx,b,10000,{v2Dot=true});assert(b.hp==1000)
            ctx.source=a;ctx.tick=3
            _CombatSkillPrimitiveLogic:Damage(ctx,b,10000,{v2Dot=true});assert(b.hp==900,b.hp)
        ''')

    def test_legacy_and_unique_poison_also_apply_dot_defense(self):
        self.runlua('''
            fresh('invader_g4_scout');a.hp=500
            a.statuses.POISON={id='POISON',amount=50,tickInterval=10,nextTick=1,expireTick=100,sourceId=b.id}
            _HeadlessCombatEffectLogic:TickStatuses(units,cues,1,{})
            assert(a.hp==465,a.hp)
            fresh('invader_g4_scout');a.hp=500;b.magic=1000
        ''')
        self.h.load_class('UniqueSkillEvolutionRuntimeDomainLogic')
        self.h.load_class('UniqueSkillEvolutionCombatLogic', only={'Damage', 'TickOwned', 'Cue'})
        self.runlua('''
            b.evolution={rule={family='venom',behaviorKey='venom',stageSkillId='POISON',stage=1,parameters={dotBp=500}},
                lastAction='POISON',owned={A={stacks=1,expire=100,nextTick=1,magic=1000}}}
            _UniqueSkillEvolutionCombatLogic:TickOwned({source=b,units=units,cues=cues,tick=1,rng=rng})
            assert(a.hp==465,a.hp)
        ''')

    def shared_setup(self):
        self.runlua('''
            fresh();c=actor('C','PARTY',19);units={a,b,c}
            a.ownerPartyId='P1';a.partyId='P1';a.bossCombatMode='SHARED_BOSS'
            c.ownerPartyId='P2';c.partyId='P2';c.bossCombatMode='SHARED_BOSS'
            b.boss=true;b.bossCombatMode='SHARED_BOSS';b.targetPartyId='P1';b.committedAttackPartyId='P1'
        ''')

    def test_shared_boss_secondary_buff_and_cooldown_stay_in_own_party(self):
        self.shared_setup()
        self.runlua('''
            cast('mon_blood_harp',1)
            assert(a.naturalManaRateBp==1200 and (c.naturalManaRateBp or 0)==0)
            a.skills={{id='ACTIVE'}};c.skills={{id='ACTIVE'}}
            a.cooldownUntil.ACTIVE=100;c.cooldownUntil.ACTIVE=100
            cast('mon_stige',2)
            assert(a.cooldownUntil.ACTIVE<100 and c.cooldownUntil.ACTIVE==100)
            local ctx={source=a,units=units,cues=cues,tick=3,id='TEST',rule={},root='TEST',rng=rng}
            c.hp=500;_CombatSkillPrimitiveLogic:Heal(ctx,c,100);assert(c.hp==500)
        ''')

    def test_shared_boss_area_and_scheduled_damage_ignore_neutral_parties(self):
        self.shared_setup()
        self.runlua('''
            b.resolvingSkill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_boss_mix_golem')
            _HeadlessCombatEffectLogic:ApplyEffect({source=b,target=a,effect=b.resolvingSkill.effect,units=units,cues=cues,tick=1,rng=rng})
            assert(a.hp==900 and c.hp==1000)
            local ctx={source=b,units=units,cues=cues,tick=2,id='DOT',rule={},root='DOT',rng=rng}
            _MonsterSkillV2EffectLogic:Apply(ctx,c,{op='DOT',bp=1000,sec=3})
            assert(next(c.v2Marks)==nil)
            b.committedAttackPartyId='P2'
            _CombatSkillPrimitiveLogic:Damage(ctx,a,10000,{v2Dot=true})
            assert(a.hp==900)
        ''')

    def test_replay_rejects_all_v2_movement_channels_and_keeps_ordinary_damage(self):
        self.h.load_class('UniqueSkillEvolutionCombatLogic', only={'ReplayAllowed'})
        self.runlua('''
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetIds()) do
                local rule=_MonsterSkillCatalogLogic:Get(id)
                if rule.kind=='ACTIVE' then
                    local skill=_CombatSkillCatalogLogic:GetHeadlessSkill(id)
                    local v2=skill.effect.parameters.v2
                    local forbidden=(v2.channelSec or 0)>0
                    for _,op in ipairs(v2.ops or {}) do
                        if op.op=='MOVE' or op.op=='PUSH' or op.op=='PULL' or op.op=='OBSTACLE' or op.op=='HEAL_ALLIES' then forbidden=true end
                    end
                    if forbidden then assert(not _UniqueSkillEvolutionCombatLogic:ReplayAllowed(skill.effect),id) end
                end
            end
            local ordinary=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_horned_mushroom')
            assert(_UniqueSkillEvolutionCombatLogic:ReplayAllowed(ordinary.effect))
        ''')

    def test_cleanse_removes_one_dot_and_cancels_future_scheduled_ticks(self):
        self.runlua('''
            cast('invader_g2_scout',1)
            _HeadlessCombatEffectLogic:ApplyDispelKindEffect(a,b,{rateBp=0},cues,2,10000,rng)
            assert(b.v2Marks['skill_monster_invader_g2_scout:DOT']~=nil)
            _HeadlessCombatEffectLogic:ApplyDispelKindEffect(a,b,{rateBp=10000},cues,3,10000,rng)
            assert(b.v2Marks['skill_monster_invader_g2_scout:DOT']==nil)
            local hp=b.hp;advance(11);advance(21);assert(b.hp==hp and #a.v2Jobs==0)
            fresh();cast('invader_g2_scout',1)
            b.statuses.SLOW={id='SLOW',expireTick=100}
            _HeadlessCombatEffectLogic:ApplyDispelKindEffect(a,b,{rateBp=10000},cues,2,10000,rng)
            assert(b.statuses.SLOW==nil and b.v2Marks['skill_monster_invader_g2_scout:DOT']~=nil)
        ''')

    def test_extension_excludes_poison_and_uses_original_slow_duration(self):
        self.runlua('''
            cast('boss_hidden_stumpy__spore_burst',1)
            local key='skill_monster_boss_hidden_stumpy__spore_burst:DOT'
            local expiry=b.v2Marks[key].expireTick
            cast('mon_lava_fire_stone_ball',2);assert(b.v2Marks[key].expireTick==expiry)
            fresh();cast('boss_hidden_snow_witch__frost_shard',1)
            key='skill_monster_boss_hidden_snow_witch__frost_shard:v2MoveSpeedBp:'
            assert(b.uniqueTimedBonuses[key].expireTick==31)
            cast('mon_lava_fire_stone_ball',25);assert(b.uniqueTimedBonuses[key].expireTick==36)
            cast('mon_lava_fire_stone_ball',26);assert(b.uniqueTimedBonuses[key].expireTick==37)
            cast('mon_lava_fire_stone_ball',27);assert(b.uniqueTimedBonuses[key].expireTick==37)
        ''')

    def test_extension_handles_bleeding_legacy_slow_and_owned_unique_slow(self):
        self.runlua('''
            cast('mon_drake',1)
            local ctx={source=a,units=units,cues=cues,tick=2,id='EXT',rule={},root='EXT',rng=rng}
            local op={op='EXTEND_DEBUFF',seconds=.5,capBp=12000}
            _MonsterSkillV2EffectLogic:Apply(ctx,b,op)
            assert(b.v2Marks['skill_monster_mon_drake:DOT'].expireTick==25)
            fresh();_HeadlessCombatVitalEffectLogic:ApplyStatusKindEffect(a,b,{statusId='SLOW',durationTicks=30},cues,1,10000)
            ctx.units=units;ctx.source=a;ctx.tick=25;_MonsterSkillV2EffectLogic:Apply(ctx,b,op)
            assert(b.statuses.SLOW.expireTick==36)
            fresh();a.evolutions={{rule={family='frost',stageSkillId='FROST',parameters={slowBp=1000}},owned={B={slowUntil=31,slowStartedTick=1,originalSlowUntil=31}}}}
            ctx.units=units;ctx.source=a;ctx.tick=25;_MonsterSkillV2EffectLogic:Apply(ctx,b,op)
            assert(a.evolutions[1].owned.B.slowUntil==36)
        ''')

    def test_debuff_bonus_excludes_ally_buff_and_deduplicates_harmful_types(self):
        self.runlua('''
            b.statuses.TEMP_DAMAGE_DONE={id='TEMP_DAMAGE_DONE',sourceId='ALLY',valueBp=1000,expireTick=100,tickInterval=0,nextTick=100}
            cast('mon_fallen_imp',1);assert(b.hp==920,b.hp)
            b.statuses.SLOW={id='SLOW',expireTick=100}
            _PlacementCombatManaLogic:ApplyTimedBonus(b,'anotherSlow',{v2MoveSpeedBp=-2000},100)
            assert(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,2)==1)
            _PlacementCombatManaLogic:ApplyTimedBonus(b,'healDown',{v2HealingReductionBp=1000},100)
            assert(_MonsterSkillV2EffectLogic:CountDebuffKinds(b,units,2)==2)
        ''')

    def test_reflection_blocks_one_of_three_bullets_and_does_not_apply_all_hits_control(self):
        self.runlua('''
            cast('mon_forest_jr_balrog_elite',1)
            b.resolvingSkill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_mon_ruins_samiho_elite')
            local shot={sourceId=b.id,targetId=a.id,landingTick=2,skill=b.resolvingSkill,impact=b.resolvingSkill.effect,projectileKind='MAGIC'}
            _CombatColliderLogic.CollectProjectileHitTargets=function() return {targets={a},interval={}} end
            local projectiles={shot}
            _HeadlessCombatEffectLogic:LandProjectiles(units,projectiles,cues,2,rng,{})
            assert(b.hp==995,b.hp) -- One 25%-magic bullet reflected at 20%.
            assert(a.hp==950,a.hp) -- Two remaining 25%-magic bullets land.
            assert(a.statuses.STUN==nil and #projectiles==0)
            assert(a.v2Arms.PROJECTILE_REFLECT.charges==0)
        ''')

    def test_all_thirteen_passives_grow_live_v2_fields_without_mutating_catalog(self):
        self.h.load_class('SkillMasteryScalingLogic')
        self.runlua('''
            _SkillGrowthRuleCatalogLogic.GetMasteryLevel=function(self,level) return {powerBp=10400,sensitiveBp=10100} end
            -- a68c9f651: mastery scaling reads the exact owned curve row via GetOwnedMasteryLevel.
            _SkillGrowthRuleCatalogLogic.GetOwnedMasteryLevel=_SkillGrowthRuleCatalogLogic.GetMasteryLevel
            local count=0
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetIds()) do
                local rule=_MonsterSkillCatalogLogic:Get(id)
                if rule.kind=='PASSIVE' then
                    count=count+1;local effect=rule.effects[1]
                    local before=_HttpService:JSONEncode(effect)
                    local scaled=_SkillMasteryScalingLogic:ScaleMonsterPassive(effect,2)
                    assert(_HttpService:JSONEncode(scaled.parameters.v2)~=_HttpService:JSONEncode(effect.parameters.v2),id)
                    assert(_HttpService:JSONEncode(effect)==before,id)
                    assert(scaled.parameters.v2.sec==effect.parameters.v2.sec)
                    assert(scaled.parameters.v2.interval==effect.parameters.v2.interval)
                end
            end
            assert(count==13,count)
        ''')

    def test_fractional_mana_theft_description_and_actual_transfer_match(self):
        ids = ('mon_forest_curse_eye_elite', 'mon_dark_stone_golem', 'mon_ruins_samiho_elite')
        rules = {r['monsterId']: r for r in self.rules}
        operations = {}
        for monster in ids:
            rule = rules[monster]
            op = next(op for op in rule['parameters']['v2']['ops'] if op['op'] == 'MANA_DRAIN')
            amount_text = re.search(r"MP(?:를)? 최대 (\d+(?:\.\d+)?)", rule['description'])
            self.assertIsNotNone(amount_text, rule['description'])
            self.assertEqual(float(amount_text.group(1)), op['amount'])
            operations[monster] = op
        self.h.lua.globals().actual_drains = self.h.lua.table_from(operations, recursive=True)
        self.runlua('''
            for _,op in pairs(actual_drains) do
                for _,available in ipairs({0,.4,1,2}) do
                    fresh();a.mp=0;b.mp=available
                    local ctx={source=a,units=units,cues=cues,tick=1,rng=rng}
                    _MonsterSkillV2EffectLogic:Drain(ctx,b,op)
                    local removed=math.min(available,op.amount)
                    assert(math.abs(b.mp-(available-removed))<.000001)
                    local received=removed>=(op.minimum or 0) and removed or 0
                    assert(math.abs(a.mp-received)<.000001,'transfer must follow live fractional amount and threshold')
                end
            end
        ''')

    def test_catalog_descriptions_match_current_damage_and_spatial_rules(self):
        path = ROOT / 'RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv'
        with path.open(encoding='utf-8-sig', newline='') as stream:
            rows = {r['stageSkillId']: r for r in csv.DictReader(stream)}
        for stage in (3, 4):
            desc = rows[f'unique_v2_venom_s{stage}']['descriptionTemplate']
            self.assertIn('주는 피해량 -{weakenBp%}%', desc)
            # Harvest legitimately scales from attack; only the weaken rider must describe damage.
            self.assertNotIn('중첩당 공격력 -{weakenBp%}%', desc)
        rules = {r['monsterId']: r for r in self.rules if r['skillId'] == 'skill_monster_' + r['monsterId']}
        self.assertIn('1칸 넉백', rules['mon_dark_drake']['description'])
        self.assertIn('1칸 밀치기', rules['mon_wild_boar']['description'])
        obstacle_rule = rules['mon_forest_mix_golem_elite']
        obstacle = obstacle_rule['description']
        obstacle_hp = next(op['hpBp'] for op in obstacle_rule['parameters']['v2']['ops']
                           if op['op'] == 'OBSTACLE') / 100
        self.assertIn(f'최대 HP {obstacle_hp:g}%', obstacle)
        self.assertIn('1칸', obstacle)
        # The old 75% balancing note contradicts the live base coefficient and fixed critical.
        horn = rules['mon_horned_mushroom']
        self.assertIn(f"공격력 {horn['parameters']['coefficientBp'] / 100:g}%", horn['description'])
        self.assertIn(f"{horn['parameters']['v2']['forcedCriticalBp'] / 10000:g}배 고정", horn['description'])
        self.assertNotIn('최종 기본 계수', horn['description'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
