"""Focused host checks for the authored shadow and guardian slot skill conditions.

The authored CSV is read directly; mLua execution uses the existing host harness.
This is not a Maker play result.
"""
import csv
import json
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import monster_skill_v2_effect_regression as v2_effects

ROOT = v2_effects.ROOT


def slot_effects(skill_id):
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        row = next(row for row in csv.DictReader(stream) if row["skillId"] == skill_id)
    return json.loads(row["effectsJson"])


class ConditionalSkillEffects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v2_effects.V2Effects.setUpClass()

    def setUp(self):
        self.base = v2_effects.V2Effects("test_obstacle_hp_target_and_expiry")
        self.base.setUp()
        self.h = self.base.h
        self.h.load_class("SharedBossCombatPolicyLogic")

    def test_v2_healing_keeps_original_tags_through_direct_and_reserved_operations(self):
        self.h.lua.execute('''
            for _,reserved in ipairs({false,true}) do
                for _,originalLucky in ipairs({false,true}) do
                    for _,laterLucky in ipairs({false,true}) do
                        fresh();values.STEP_MS=50
                        local ally=actor('C','PARTY',18);ally.hp=400
                        units={a,ally,b};a.modifiers.luckySkillEffectBp=5000
                        local ctx={source=a,units=units,cues=cues,tick=1,rng=rng,
                            id='ORIGINAL_HEAL',root='ORIGINAL_ROOT',rule={},
                            skill={id='ORIGINAL_HEAL',tags=originalLucky and {'LuCkY'} or {}}}
                        local before=_HttpService:JSONEncode(ctx.skill)
                        a.resolvingSkill={id='LATER_ACTION',tags=laterLucky and {'lucky'} or {}}
                        local later=a.resolvingSkill
                        if reserved then
                            _CombatSkillPrimitiveLogic:Schedule(ctx,ally,
                                {op='HEAL_ALLIES',hpBp=1000,targets=2,radius=2},.05)
                            assert(#a.v2Jobs==1 and a.v2Jobs[1].tick==2)
                            _MonsterSkillV2CombatLogic:Tick(units,{},cues,2,rng)
                            assert(#a.v2Jobs==0,'consumed heal must leave the reserved queue')
                            local hp=ally.hp
                            _MonsterSkillV2CombatLogic:Tick(units,{},cues,3,rng)
                            assert(ally.hp==hp,'reserved heal cannot apply twice')
                        else
                            _CombatSkillPrimitiveLogic:Heal(ctx,ally,100)
                        end
                        assert(ally.hp==400+(originalLucky and 150 or 100),
                            'V2 healing must use its original operation tags')
                        assert(a.resolvingSkill==later and _HttpService:JSONEncode(ctx.skill)==before)
                    end
                end
            end
            fresh();a.modifiers.luckySkillEffectBp=5000;a.resolvingSkill={tags={'lucky'}};a.hp=400
            _CombatSkillPrimitiveLogic:Heal({source=a,units=units,cues=cues,tick=1},a,100)
            assert(a.hp==550,'legacy direct healing context keeps its current-action fallback')
            fresh();a.modifiers.luckySkillEffectBp=5000;a.resolvingSkill={tags={}};a.hp=400
            _CombatSkillPrimitiveLogic:Heal({source=a,units=units,cues=cues,tick=1,
                actionSkill={id='EXPLICIT_ACTION',tags={'lucky'}}},a,100)
            assert(a.hp==550,'an explicit action-only context takes priority over the actor fallback')
        ''')

    def test_weapon_basis_uses_equipped_magic_or_physical_attack(self):
        authored = slot_effects("skill_hunters_mark")[0]
        self.assertEqual(authored["basis"], "WEAPON_ATTACK_TYPE")
        self.h.lua.globals().hunter_source = self.h.lua.table_from(authored)
        self.h.lua.execute('''
            fresh()
            local skill=_CombatSkillCatalogLogic:BuildHeadlessEffect(hunter_source)
            assert(skill.basis=='WEAPON_ATTACK_TYPE')
            a.attack=20;a.magic=200;a.criticalBp=0
            b.dodgeBp=0;b.physicalReductionBp=5000;b.magicReductionBp=0
            a.basicSkill={effect={damageType='MAGICAL'}}
            local magical=_CombatDamageCalculationLogic:ResolveDamageEffectFor(a,skill,a)
            assert(magical.damageType=='MAGICAL')
            local magicAmount=_CombatFormulaLogic:ResolveDamage(a,b,magical,9999,9999).amount
            a.basicSkill={effect={damageType='PHYSICAL'}}
            local physical=_CombatDamageCalculationLogic:ResolveDamageEffectFor(a,skill,a)
            assert(physical.damageType=='PHYSICAL')
            local physicalAmount=_CombatFormulaLogic:ResolveDamage(a,b,physical,9999,9999).amount
            assert(magicAmount>physicalAmount)
            assert(skill.damageType=='PHYSICAL')
            a.basicSkill=nil
            assert(_CombatDamageCalculationLogic:ResolveDamageEffectFor(a,skill,a).damageType=='PHYSICAL')
        ''')

    def test_weapon_basis_reaches_actual_hit_defensive_hooks(self):
        authored = slot_effects("skill_hunters_mark")[0]
        self.h.lua.globals().hunter_source = self.h.lua.table_from(authored)
        self.h.lua.execute('''
            function hunterHit(damageType, physicalArmor, magicArmor, guard, firstPhysical, derived)
                fresh()
                local effect=_CombatSkillCatalogLogic:BuildHeadlessEffect(hunter_source)
                a.attack=200;a.magic=200;a.criticalBp=0
                a.basicSkill={id='BASIC',effect={damageType=damageType}}
                a.resolvingSkill={id='skill_hunters_mark',grade='EPIC'}
                b.physicalReductionBp=physicalArmor;b.magicReductionBp=magicArmor
                b.physicalDamageReductionBp=guard
                local state={used=false}
                if firstPhysical then
                    _CombatSkillCatalogLogic:ApplyPassiveEffect(b,{op='MONSTER_PASSIVE',skillId='FIRST_PHYSICAL_CONTROL',
                        parameters={v2={passive='FIRST_PHYSICAL',reductionBp=5000}}})
                    _MonsterSkillV2CombatLogic:Initialize(b)
                    state=b.monsterPassives[1]
                end
                if derived then
                    effect.monsterDerived=true
                    _HeadlessCombatHitPipelineLogic:ApplyDerivedDamage(a,b,effect,units,{},cues,1,rng,10000)
                else
                    _HeadlessCombatHitPipelineLogic:ApplyDirectHit(a,b,effect,units,{},cues,1,rng,10000)
                end
                assert(effect.damageType=='PHYSICAL','authored effect must remain unchanged')
                return 1000-b.hp,state.used
            end
            assert(hunterHit('MAGICAL',5000,0,0,false,false)==80)
            assert(hunterHit('MAGICAL',5000,5000,0,false,false)==40)
            assert(hunterHit('PHYSICAL',0,5000,0,false,false)==80)
            assert(hunterHit('PHYSICAL',5000,5000,0,false,false)==40)
            assert(hunterHit('MAGICAL',5000,0,5000,false,false)==80)
            assert(hunterHit('PHYSICAL',5000,0,5000,false,false)==20)
            local magical,magicUsed=hunterHit('MAGICAL',0,0,0,true,false)
            local physical,physicalUsed=hunterHit('PHYSICAL',0,0,0,true,false)
            assert(magical==80 and not magicUsed)
            assert(physical==40 and physicalUsed)
            assert(hunterHit('MAGICAL',5000,0,5000,false,true)==80)
            assert(hunterHit('PHYSICAL',5000,0,5000,false,true)==20)

            fresh()
            local effect=_CombatSkillCatalogLogic:BuildHeadlessEffect(hunter_source)
            a.attack=200;a.magic=200;a.criticalBp=0
            a.basicSkill={id='BASIC',effect={damageType='MAGICAL'}}
            a.resolvingSkill={id='skill_hunters_mark',grade='EPIC'}
            a.modifiers.firstStrikeDamageBp=1000
            _HeadlessCombatHitPipelineLogic:ApplyDirectHit(a,b,effect,units,{},cues,1,rng,10000)
            assert(b.hp==912 and a.firstStrikeConsumed==true)
            _HeadlessCombatHitPipelineLogic:ApplyDirectHit(a,b,effect,units,{},cues,2,rng,10000)
            assert(b.hp==832 and effect.coefficientBp==4000 and effect.damageType=='PHYSICAL')
        ''')

    def test_shadow_final_rate_includes_flat_stats_defense_and_critical(self):
        authored = slot_effects("skill_shadow_attack")[0]
        self.assertEqual(authored["conditional_final_rate"],
                         {"condition": "AMBUSH_COMBAT", "value": 0.15})
        self.h.lua.globals().shadow_source = self.h.lua.table_from({
            "bonus_stats": self.h.lua.table_from(authored["bonus_stats"]),
            "conditional_final_rate": self.h.lua.table_from(authored["conditional_final_rate"]),
        })
        executioner = slot_effects("skill_executioner_blow")[0]
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            threshold = next(r for r in csv.DictReader(stream) if r['ruleId'] == 'EXECUTE_TARGET_HP_BP')
        self.assertEqual(int(threshold['integerValue']), 3500,
                         'TARGET_HP_BELOW_35_PERCENT must retain its declared 35% boundary')
        self.h.lua.globals().execute_threshold_bp = int(threshold['integerValue'])
        self.h.lua.globals().executioner_source = self.h.lua.table_from({
            "conditional_final_rate": self.h.lua.table_from(executioner["conditional_final_rate"]),
        })
        self.h.lua.execute('''
            fresh()
            local e=_CombatSkillCatalogLogic:HeadlessDamageEffect('PHYSICAL_ATTACK',1.35,shadow_source)
            a.attack=100;a.stats={sense=10,agi=10};a.criticalBp=10000;a.criticalDamageBp=15000
            b.physicalReductionBp=2000;a.firstStrikeConsumed=true
            a.modifiers.firstStrikeDamageBp=1000
            _UniqueSkillEffectPolicyLogic.States=function()
                return {{rule={family='bulwark',stageSkillId='BUL'},reductionBp=1000}}
            end
            a.ambushCombat=false
            a.stats={sense=0,agi=0}
            local noFlat=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            a.stats={sense=10,agi=0}
            local senseFlat=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            a.stats={sense=0,agi=10}
            local agilityFlat=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            a.stats={sense=10,agi=10}
            local ordinary=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            assert(noFlat.amount==162 and senseFlat.amount==171
                and agilityFlat.amount==171 and ordinary.amount==179,
                'flat stats: '..tostring(noFlat.amount)..' / '..tostring(senseFlat.amount)
                ..' / '..tostring(agilityFlat.amount)..' / '..tostring(ordinary.amount))
            b.physicalReductionBp=0
            local noDefense=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            assert(noDefense.amount==224 and noDefense.amount>ordinary.amount)
            b.physicalReductionBp=2000
            a.criticalBp=0
            local noCritical=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            assert(not noCritical.critical and noCritical.amount==119)
            a.criticalBp=10000
            b.ambushCombat=true
            local defenderMarked=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            assert(defenderMarked.amount==ordinary.amount)
            b.ambushCombat=false
            a.ambushCombat=true
            local surprise=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            assert(ordinary.hit and ordinary.critical and surprise.critical)
            assert(surprise.amount==_CombatFormulaLogic:MulBp(ordinary.amount,11500),
                tostring(ordinary.amount)..' / '..tostring(surprise.amount))
            assert(surprise.evolutionPreventedByStage.BUL>=ordinary.evolutionPreventedByStage.BUL)
            assert(surprise.evolutionPreventedByStage.BUL
                <=_CombatFormulaLogic:MulBp(ordinary.evolutionPreventedByStage.BUL,11500)+1)
            -- A first-strike modifier is unrelated to the per-combat conditional.
            a.ambushCombat=false;a.firstStrikeConsumed=false
            local restBonus=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            assert(restBonus.amount>ordinary.amount)
            a.firstStrikeConsumed=true
            local later=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,e,rng,10000)
            assert(later.amount==ordinary.amount)

            local execute=_CombatSkillCatalogLogic:HeadlessDamageEffect('PHYSICAL_ATTACK',1.7,executioner_source)
            values.EXECUTE_TARGET_HP_BP=execute_threshold_bp
            b.hp=b.maxHp*execute_threshold_bp/10000
            local edge=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,execute,rng,10000)
            b.hp=b.hp-1
            local below=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,execute,rng,10000)
            assert(below.amount>edge.amount)
        ''')

    def test_guardian_frontmost_same_party_and_status_lifetime(self):
        authored = slot_effects("skill_guardians_grace")
        self.assertEqual(authored[1]["condition"], "TARGET_FRONTMOST")
        self.assertEqual(authored[1]["value"], 15)
        self.assertEqual(authored[1]["duration_sec"], 6)
        self.h.lua.globals().guardian_source = self.h.lua.table_from(authored[1])
        self.h.lua.globals().guardian_heal_source = self.h.lua.table_from({
            **authored[0], "bonus_stats": self.h.lua.table_from(authored[0]["bonus_stats"]),
        })
        self.h.lua.execute('''
            fresh()
            local reduction=_CombatSkillCatalogLogic:BuildHeadlessReductionEffect(guardian_source)
            local c=actor('C','PARTY',18);c.stableIndex=2;c.hp=400
            a.cell=nil;b.cell=nil;c.cell=nil
            a.positionMilli=0;c.positionMilli=100;b.positionMilli=200
            units={a,c,b}
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=c,effect=reduction,
                units=units,cues=cues,tick=1,rng=rng})
            local status=c.statuses.TEMP_DAMAGE_REDUCTION
            assert(status and status.physicalBp==1500 and status.magicBp==1500)
            assert(status.expireTick==61,status.expireTick)
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=c,effect=reduction,
                units=units,cues=cues,tick=2,rng=rng})
            assert(c.statuses.TEMP_DAMAGE_REDUCTION.expireTick==62)
            _HeadlessCombatEffectLogic:TickStatuses(units,cues,62,{})
            assert(c.statuses.TEMP_DAMAGE_REDUCTION==nil)
            c.positionMilli=-100
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=c,effect=reduction,
                units=units,cues=cues,tick=63,rng=rng})
            assert(c.statuses.TEMP_DAMAGE_REDUCTION==nil)
            local heal=_CombatSkillCatalogLogic:BuildHeadlessBuffEffects(guardian_heal_source)
            local beforeHeal=c.hp
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=c,effect=heal,
                units=units,cues=cues,tick=63,rng=rng})
            assert(c.hp>beforeHeal and c.statuses.TEMP_DAMAGE_REDUCTION==nil)

            -- Another expedition's front unit does not disqualify this target.
            c.positionMilli=100;a.positionMilli=0
            local outsider=actor('D','PARTY',17);outsider.cell=nil
            outsider.positionMilli=150;outsider.ownerPartyId='P2';outsider.bossCombatMode='SHARED_BOSS'
            a.ownerPartyId='P1';c.ownerPartyId='P1'
            a.bossCombatMode='SHARED_BOSS';c.bossCombatMode='SHARED_BOSS'
            b.boss=true;b.bossCombatMode='SHARED_BOSS'
            units={a,c,outsider,b}
            _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=c,effect=reduction,
                units=units,cues=cues,tick=64,rng=rng})
            assert(c.statuses.TEMP_DAMAGE_REDUCTION~=nil)
        ''')

    def install_tooltip_copy(self):
        self.h.load_class('SkillDescriptionPresenterLogic', {'DescribeEffect'})
        self.h.load_class('PresentationCopyCatalogLogic', {'FormatText'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            copy = {r['Key']: r for r in csv.DictReader(stream)}
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ContentLocaleKeys.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            registered = [r['localeKey'] for r in csv.DictReader(stream)]
        for key in ['skill.desc.eff.frontmost_only', 'skill.desc.eff.stat_addition',
                    'skill.desc.eff.party_luck_addition', 'skill.desc.eff.damage_conditional_ambush',
                    'skill.desc.eff.damage_conditional_low_hp']:
            self.assertEqual(registered.count(key), 1)
        self.h.lua.globals().guardian_copy = self.h.lua.table_from(copy, recursive=True)
        self.h.lua.execute('''
            _LocalizationService={SmartFormat=function(_,text,...)
                local args={...}
                return (string.gsub(text,'{(%d+)}',function(i)return tostring(args[tonumber(i)+1] or '')end))
            end}
            _PresentationCopyCatalogLogic.Text=function(_,key)
                assert(guardian_copy[key],'missing tooltip key '..key)
                return guardian_copy[key][tooltip_locale]
            end
        ''')

    def install_mastery_curve(self):
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SkillMasteryRuleData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            levels = {int(r['masteryLevel']): {
                'level': int(r['masteryLevel']), 'powerBp': int(r['powerBp']),
                'sensitiveBp': int(r['sensitiveBp'])} for r in csv.DictReader(stream)}
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SkillSystemRuleData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            system = {r['ruleId']: float(r['numberValue']) for r in csv.DictReader(stream)
                      if r['enabled'] == 'true' and r['numberValue']}
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            runtime = {r['ruleId']: int(r['integerValue']) for r in csv.DictReader(stream)
                       if r['valueType'] == 'INTEGER'}
        # Mastery scaling reads the exact owned curve row (a68c9f651); keep the clamped reader for other callers.
        self.h.load_class('SkillGrowthRuleCatalogLogic', {'GetMasteryLevel', 'GetOwnedMasteryLevel'})
        self.h.load_class('SkillCatalogCodecLogic', {'CopyValue'})
        self.h.load_class('SkillMasteryScalingLogic')
        self.h.lua.globals().mastery_levels = self.h.lua.table_from(levels, recursive=True)
        self.h.lua.globals().mastery_system = self.h.lua.table_from(system)
        self.h.lua.globals().mastery_runtime = self.h.lua.table_from(runtime)
        self.h.lua.execute('''
            _SkillGrowthRuleCatalogLogic.IsReady=true
            _SkillGrowthRuleCatalogLogic.MasteryLevels=mastery_levels
            _SkillGrowthRuleCatalogLogic.SystemRules=mastery_system
            values.DEFAULT_HEAL_COEFFICIENT_BP=mastery_runtime.DEFAULT_HEAL_COEFFICIENT_BP
            values.DEFAULT_HEAL_INT_SCALE=mastery_runtime.DEFAULT_HEAL_INT_SCALE
        ''')

    def test_healing_mastery_applies_the_output_curve_once(self):
        self.install_mastery_curve()
        authored = slot_effects('skill_minor_heal')[0]
        self.h.lua.globals().mastery_heal_authored = self.h.lua.table_from(authored, recursive=True)
        self.h.lua.execute('''
            local effect=_CombatSkillCatalogLogic:BuildHeadlessEffect(mastery_heal_authored)
            local skill={id='skill_minor_heal',effect=effect,cooldownTicks=100}
            local before=_HttpService:JSONEncode(skill)
            local base=_SkillMasteryScalingLogic:ScaleHeadlessSkill(skill,1)
            local trained=_SkillMasteryScalingLogic:ScaleHeadlessSkill(skill,10)
            local function amount(healing)
                fresh();a.hp=500;a.stats={int=34}
                _HeadlessCombatVitalEffectLogic:ApplyHealKindEffect(a,a,healing,units,cues,1,10000)
                return a.hp-500
            end
            assert(mastery_levels[10].powerBp==13600)
            assert(amount(base.effect)==120,'authored 18 + INT34*3 baseline')
            local trainedAmount=amount(trained.effect)
            assert(trainedAmount==163,'Lv10 must apply the 36% output curve once; got '..trainedAmount)
            assert(trained.effect.baseHeal==18 and trained.effect.intScale==3,
                'base and INT contributions keep their authored meaning')
            assert(trained.effect.coefficientBp==13600)
            assert(base==skill and _HttpService:JSONEncode(skill)==before,
                'Lv1 and the authored skill graph must stay unchanged')
        ''')

    def test_healing_mastery_preserves_default_and_zero_multiplier_contracts(self):
        self.install_mastery_curve()
        self.h.lua.execute('''
            assert(mastery_runtime.DEFAULT_HEAL_COEFFICIENT_BP==7000)
            local implicit={kind='HEAL',baseHeal=100,intScale=0}
            local trained=_SkillMasteryScalingLogic:ScaleHeadlessEffect(implicit,10)
            assert(implicit.coefficientBp==nil and implicit.baseHeal==100)
            assert(trained.coefficientBp==9520 and trained.baseHeal==100)
            local function amount(effect)
                fresh();a.hp=500;a.stats={int=0,luck=20};a.magic=100
                _HeadlessCombatVitalEffectLogic:ApplyHealKindEffect(a,a,effect,units,cues,1,10000)
                return a.hp-500
            end
            assert(amount(implicit)==70 and amount(trained)==95)
            local fallback={kind='HEAL',baseHeal=0,intScale=0}
            assert(amount(fallback)==70)
            assert(amount(_SkillMasteryScalingLogic:ScaleHeadlessEffect(fallback,10))==95,
                'the runtime offense fallback must use the same single output multiplier')
            local auxiliary={kind='HEAL',baseHeal=100,intScale=0,coefficientBp=0,bonusStats={luck=1}}
            local zero=_SkillMasteryScalingLogic:ScaleHeadlessEffect(auxiliary,10)
            assert(zero.coefficientBp==0,'an authored zero must not turn into the default')
            assert(amount(auxiliary)==20 and amount(zero)==27)
        ''')

    def test_healing_mastery_keeps_auxiliary_contributions_and_sensitive_fields_separate(self):
        self.install_mastery_curve()
        authored = slot_effects('skill_miracle_of_fortune')[0]
        self.h.lua.globals().mastery_party_heal = self.h.lua.table_from(authored, recursive=True)
        self.h.lua.execute('''
            local effect=_CombatSkillCatalogLogic:BuildHeadlessEffect(mastery_party_heal)
            local tree={kind='SEQUENCE',effects={effect,{kind='APPLY_STATUS',durationTicks=100,magnitudeBp=1500}}}
            local before=_HttpService:JSONEncode(tree)
            local scaled=_SkillMasteryScalingLogic:ScaleHeadlessEffect(tree,10)
            assert(scaled.effects[1].baseHeal==30 and scaled.effects[1].intScale==3)
            assert(scaled.effects[1].coefficientBp==12240 and scaled.effects[1].partyLuckScaleBp==2040)
            assert(math.abs(scaled.effects[1].bonusStats.luck-1.632)<.000001)
            assert(scaled.effects[2].durationTicks==109 and scaled.effects[2].magnitudeBp==1635)
            fresh();a.hp=500;a.stats={int=40,luck=100}
            local ally=actor('C','PARTY',18);ally.stats={luck=100}
            units={a,ally,b}
            _HeadlessCombatVitalEffectLogic:ApplyHealKindEffect(a,a,scaled.effects[1],units,cues,1,10000)
            -- Round(150 * 1.224) + 100 * 1.632 + floor(200 * .204), then final half-up rounding.
            assert(a.hp==887,'base, personal Luck and party Luck must each grow once')
            assert(_HttpService:JSONEncode(tree)==before,'nested catalog graph must stay detached')
        ''')

    def test_guardian_tooltip_keeps_frontmost_condition_on_buff_in_all_locales(self):
        self.install_tooltip_copy()
        authored = slot_effects('skill_guardians_grace')
        self.h.lua.globals().guardian_authored = self.h.lua.table_from(authored, recursive=True)
        self.h.lua.execute('''
            local presenter=_SkillDescriptionPresenterLogic
            local before=_HttpService:JSONEncode(guardian_authored)
            local unconditional=_HttpService:JSONDecode(_HttpService:JSONEncode(guardian_authored[2]))
            unconditional.condition=nil
            for _,locale in ipairs({'ko','en','zh-cn','zh-tw','ja','es'}) do
                tooltip_locale=locale
                local plain=presenter:DescribeEffect(unconditional,1)
                local template=guardian_copy['skill.desc.eff.frontmost_only'][locale]
                local expected='· '..string.gsub(template,'{0}',function()return plain:sub(#'· '+1)end)
                assert(presenter:DescribeEffect(guardian_authored[2],1)==expected,locale..': missing buff condition')
                assert(not plain:find(template:match('^(.-){0}'),1,true),'unconditional buff must stay unconditional')
                local heal=presenter:DescribeEffect(guardian_authored[1],1)
                assert(not heal:find(template:match('^(.-){0}'),1,true),'healing does not require frontmost')
            end
            assert(_HttpService:JSONEncode(guardian_authored)==before,'describing a skill cannot change combat fields')
        ''')

    def test_effect_decorations_apply_once_across_operation_families(self):
        self.install_tooltip_copy()
        self.h.lua.execute('''
            local effects={
                {op='SHIELD',max_hp_rate=.1,duration_sec=3,condition='TARGET_FRONTMOST'},
                {op='APPLY_STATUS',status='SLOW',magnitude=.2,duration_sec=3,condition='TARGET_FRONTMOST'},
                {op='MODIFY_DAMAGE_REDUCTION',physical_pp=10,magic_pp=15,duration_sec=3,condition='TARGET_FRONTMOST'},
                {op='MODIFY_DAMAGE_REDUCTION_PP',value=15,duration_sec=3,condition='TARGET_FRONTMOST'}
            }
            local presenter=_SkillDescriptionPresenterLogic
            local before=_HttpService:JSONEncode(effects)
            for _,locale in ipairs({'ko','en','zh-cn','zh-tw','ja','es'}) do
                tooltip_locale=locale
                for _,effect in ipairs(effects) do
                    local body=presenter:DescribeEffectBody(effect,1)
                    assert(body~='')
                    assert(not body:find('3',1,true),'the body must not format its three-second duration')
                    local timed=presenter:WithDuration(body,effect)
                    local expected='· '..presenter:Fill(presenter:Copy('skill.desc.eff.frontmost_only'),timed,'','')
                    local actual=presenter:DescribeEffect(effect,1)
                    assert(actual==expected,'condition/duration must not depend on operation family')
                    local _,durationCount=string.gsub(actual,'3','')
                    assert(durationCount==1,'duration must appear exactly once')
                end
                assert(presenter:DescribeEffect({op='NOT_AUTHORED',duration_sec=3,condition='TARGET_FRONTMOST'},1)=='',
                    'an unknown effect cannot produce a condition-only tooltip')
            end
            assert(_HttpService:JSONEncode(effects)==before)
        ''')

    def test_damage_shape_descriptions_preserve_authored_riders(self):
        self.install_tooltip_copy()
        authored = slot_effects('skill_phantom_volley')[0]
        self.assertEqual(authored['op'], 'MULTI_HIT_DAMAGE')
        self.assertEqual(authored['hit_bonus_pp'], 25)
        self.h.lua.globals().volley_authored = self.h.lua.table_from(authored, recursive=True)
        self.h.lua.globals().chain_authored = self.h.lua.table_from(
            slot_effects('skill_chain_lightning')[0], recursive=True)
        self.h.lua.execute('''
            local presenter=_SkillDescriptionPresenterLogic
            local before=_HttpService:JSONEncode(volley_authored)
            for _,locale in ipairs({'ko','en','zh-cn','zh-tw','ja','es'}) do
                tooltip_locale=locale
                local expected=presenter:Fill(presenter:Copy('skill.desc.eff.damage_hit'),'25','','')
                local text=presenter:DescribeEffect(volley_authored,1)
                assert(text:find(expected,1,true),'multi-hit tooltip omits its authored hit bonus: '..locale)
                local first=text:find(expected,1,true)
                assert(not text:find(expected,first+#expected,true),'hit bonus must appear once')
                local runtime=_CombatSkillCatalogLogic:BuildHeadlessEffect(volley_authored)
                assert(runtime.count==volley_authored.hits and runtime.effect.hitBonusBp==2500)
                local headline=presenter:Fill(presenter:Copy('skill.desc.eff.multi_hit'),
                    presenter:BasisLabel(volley_authored.total_basis),
                    presenter:Num(volley_authored.total_multiplier*100),presenter:Num(volley_authored.hits))
                assert(text:find(headline,1,true),'total coefficient and hit count must stay intact')
                local chainText=presenter:DescribeEffect(chain_authored,1)
                local elementText=presenter:Fill(presenter:Copy('skill.desc.eff.damage_element'),
                    presenter:ElementLabel(chain_authored.element),'','')
                assert(chainText:find(elementText,1,true),'chain tooltip must show its authored element')
                local chainRuntime=_CombatSkillCatalogLogic:BuildHeadlessEffect(chain_authored)
                assert(#chainRuntime.effects==#chain_authored.multipliers)
                assert(chainRuntime.effects[1].element=='WIND' and chainRuntime.effects[1].elementShareBp==5000)
            end
            assert(_HttpService:JSONEncode(volley_authored)==before)
        ''')

    def test_ally_reduction_describes_enemy_proximity_instead_of_caster_radius(self):
        self.install_tooltip_copy()
        authored = next(effect for effect in slot_effects('skill_unbreakable_oath')
                        if effect['op'] == 'MODIFY_CLOSER_ALLY_DAMAGE_REDUCTION_PP')
        self.h.lua.globals().closer_ally_authored = self.h.lua.table_from(authored, recursive=True)
        self.h.lua.execute('''
            local before=_HttpService:JSONEncode(closer_ally_authored)
            fresh();values.STEP_MS=50
            a.cell=nil;a.positionMilli=0;b.cell=nil;b.positionMilli=1000
            local front=actor('F','PARTY',23);front.cell=nil;front.positionMilli=800
            local nearby=actor('N','PARTY',11);nearby.cell=nil;nearby.positionMilli=-1
            front.stableIndex=2;nearby.stableIndex=3;units={a,front,nearby,b}
            local effect=_CombatSkillCatalogLogic:BuildHeadlessEffect(closer_ally_authored)
            assert(effect.targetRule=='CLOSER_ALLIES' and effect.physicalBp==1500 and effect.magicBp==1500)
            assert(effect.durationTicks==120)
            for _,target in ipairs({a,front,nearby,b}) do
                _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=target,effect=effect,
                    units=units,cues=cues,tick=10,rng=rng})
            end
            assert(front.statuses.TEMP_DAMAGE_REDUCTION.physicalBp==1500)
            assert(front.statuses.TEMP_DAMAGE_REDUCTION.expireTick==130)
            assert(a.statuses.TEMP_DAMAGE_REDUCTION==nil and nearby.statuses.TEMP_DAMAGE_REDUCTION==nil
                and b.statuses.TEMP_DAMAGE_REDUCTION==nil)
            local proximity={ko='자신보다 적에게 가까운',en='closer to enemies than you',
                ['zh-cn']='比自身更靠近敌人',['zh-tw']='比自身更靠近敵人',
                ja='自分より敵に近い',es='más cerca de los enemigos que tú'}
            for locale,clause in pairs(proximity) do
                tooltip_locale=locale
                local text=_SkillDescriptionPresenterLogic:DescribeEffect(closer_ally_authored,1)
                assert(text:find(clause,1,true),locale..': '..text)
                assert(text:find('15%p',1,true),locale..': reduction is additive percentage points')
                assert(text:find('6',1,true),locale..': six-second duration must remain visible')
            end
            assert(_HttpService:JSONEncode(closer_ally_authored)==before)
        ''')

    def test_damage_heal_and_shield_describe_their_authored_stat_additions(self):
        self.install_tooltip_copy()
        examples = [slot_effects(skill_id)[0] for skill_id in
                    ['skill_shadow_attack', 'skill_lucky_heal', 'skill_brace_barrier']]
        self.h.lua.globals().stat_examples = self.h.lua.table_from(examples, recursive=True)
        self.h.lua.execute('''
            local presenter=_SkillDescriptionPresenterLogic
            local before=_HttpService:JSONEncode(stat_examples)
            for _,locale in ipairs({'ko','en','zh-cn','zh-tw','ja','es'}) do
                tooltip_locale=locale
                for _,effect in ipairs(stat_examples) do
                    local text=presenter:DescribeEffect(effect,1)
                    local runtime=_CombatSkillCatalogLogic:BuildHeadlessEffect(effect)
                    for stat,scale in pairs(effect.bonus_stats) do
                        assert(runtime.bonusStats[stat]==scale,'conversion must retain the same addition')
                        assert(text:find(presenter:StatLabel(stat),1,true),'tooltip omits a contributing stat')
                        assert(text:find(presenter:Num(scale*100)..'%',1,true),
                            'tooltip omits the stat coefficient')
                    end
                end
            end
            assert(_HttpService:JSONEncode(stat_examples)==before)
        ''')

    def test_party_luck_addition_describes_the_same_living_party_as_healing(self):
        self.install_tooltip_copy()
        authored = slot_effects('skill_miracle_of_fortune')[0]
        self.assertEqual(authored['bonus_stats']['party_luck_sum'], 0.15)
        self.h.lua.globals().party_heal_authored = self.h.lua.table_from(authored, recursive=True)
        self.h.lua.execute('''
            fresh();a.hp=500;a.stats={luck=10,int=0};a.modifiers.partyLuckCalcFlat=5
            local ally=actor('C','PARTY',18);ally.stats={luck=20};ally.modifiers.partyLuckCalcFlat=3
            local dead=actor('D','PARTY',17);dead.alive=false;dead.hp=0;dead.stats={luck=900}
            local outsider=actor('E','PARTY',16);outsider.stats={luck=900};outsider.ownerPartyId='P2'
            a.ownerPartyId='P1';ally.ownerPartyId='P1';dead.ownerPartyId='P1'
            for _,unit in ipairs({a,ally,dead,outsider}) do unit.bossCombatMode='SHARED_BOSS' end
            units={a,ally,b,dead,outsider}
            local runtime=_CombatSkillCatalogLogic:BuildHeadlessEffect(party_heal_authored)
            assert(runtime.partyLuckScaleBp==1500 and runtime.bonusStats.luck==1.2)
            assert(runtime.bonusStats.party_luck_sum==nil,'party sum must not become a personal stat')
            _HeadlessCombatVitalEffectLogic:ApplyHealKindEffect(a,a,runtime,units,cues,1,10000)
            assert(a.hp==544,'27 base + 12 personal Luck + floor(38*.15) living-party Luck')
            for _,locale in ipairs({'ko','en','zh-cn','zh-tw','ja','es'}) do
                tooltip_locale=locale
                local text=_SkillDescriptionPresenterLogic:DescribeEffect(party_heal_authored,1)
                local expected=_SkillDescriptionPresenterLogic:Fill(
                    guardian_copy['skill.desc.eff.party_luck_addition'][locale],'15','','')
                assert(text:find(expected,1,true),'tooltip must identify the living-party sum')
                assert(text:find('120%',1,true),'personal Luck and party Luck are separate additions')
            end
        ''')

    def test_execute_description_identifies_its_strict_hp_condition(self):
        self.install_tooltip_copy()
        authored = slot_effects('skill_executioner_blow')[0]
        self.assertEqual(authored['conditional_final_rate']['condition'], 'TARGET_HP_BELOW_35_PERCENT')
        self.h.lua.globals().execute_authored = self.h.lua.table_from(authored, recursive=True)
        self.h.lua.globals().ambush_authored = self.h.lua.table_from(
            slot_effects('skill_shadow_attack')[0], recursive=True)
        self.h.lua.execute('''
            local before=_HttpService:JSONEncode(execute_authored)
            for _,locale in ipairs({'ko','en','zh-cn','zh-tw','ja','es'}) do
                tooltip_locale=locale
                local text=_SkillDescriptionPresenterLogic:DescribeEffect(execute_authored,1)
                assert(text:find('35%',1,true),'the tooltip must identify the authored HP threshold')
                assert(text:find('25%',1,true),'the bonus magnitude must remain distinct from its trigger')
                local presenter=_SkillDescriptionPresenterLogic
                local expected=presenter:Fill(guardian_copy['skill.desc.eff.damage_conditional_low_hp'][locale],'25','','')
                assert(text:find(expected,1,true),'the HP trigger must use its strict localized condition')
                local runtime=_CombatSkillCatalogLogic:BuildHeadlessEffect(execute_authored)
                assert(runtime.conditionalCondition=='TARGET_HP_BELOW_35_PERCENT' and runtime.conditionalFinalRateBp==2500)
                local ambush=presenter:DescribeEffect(ambush_authored,1)
                expected=presenter:Fill(guardian_copy['skill.desc.eff.damage_conditional_ambush'][locale],'15','','')
                assert(ambush:find(expected,1,true),'the ambush trigger must not be described as a low-HP trigger')
                local unknown=_HttpService:JSONDecode(_HttpService:JSONEncode(execute_authored))
                unknown.conditional_final_rate.condition='UNKNOWN'
                expected=presenter:Fill(guardian_copy['skill.desc.eff.damage_conditional'][locale],'25','','')
                assert(presenter:DescribeEffect(unknown,1):find(expected,1,true),'the compatibility fallback remains available')
                unknown.conditional_final_rate.value=0
                assert(not presenter:DescribeEffect(unknown,1):find(expected,1,true),'zero bonuses cannot produce a condition-only line')
            end
            assert(_HttpService:JSONEncode(execute_authored)==before)
        ''')

    def test_legacy_unique_description_uses_combat_values_and_keeps_headers(self):
        self.install_tooltip_copy()
        self.h.load_class('SkillDescriptionPresenterLogic', {'DescribeUniqueCombat'})
        self.h.load_class('SkillSourceCatalogLogic', {'GetCombatRule'})
        self.h.load_class('PresentationCopyCatalogLogic', {'FormatLegacy'})
        self.h.lua.execute(r'''
            local presenter=_SkillDescriptionPresenterLogic
            for _,locale in ipairs({'ko','en','zh-cn','zh-tw','ja','es'}) do
                tooltip_locale=locale
                local damage=_SkillSourceCatalogLogic:GetCombatRule('unique_first_job_1001004',3)
                local text=presenter:DescribeUniqueCombat(damage,'ACTIVE',3)
                assert(text:find(tostring(damage.percent)..'%',1,true),'damage must use the actual combat coefficient')
                assert(text:find(presenter:Copy('skill.unique.combat.physical_attack'),1,true))
                assert(text:find(presenter:Copy('skill.unique.combat.active_footer'),1,true))
                local regen=_SkillSourceCatalogLogic:GetCombatRule('unique_first_job_1000000',5)
                text=presenter:DescribeUniqueCombat(regen,'PASSIVE',5)
                assert(text:find(tostring(regen.amount),1,true) and text:find(tostring(regen.interval),1,true))
                assert(text:find(presenter:Copy('skill.unique.combat.passive_footer'),1,true))
                local range=_SkillSourceCatalogLogic:GetCombatRule('unique_first_job_3000002',5)
                local body=presenter:DescribeUniqueCombat(range,'PASSIVE',5):match('\n(.-)\n')
                assert(body:find(tostring(range.cells),1,true),'range must not read a missing percent field')
                local critical=_SkillSourceCatalogLogic:GetCombatRule('unique_first_job_3000001',5)
                body=presenter:DescribeUniqueCombat(critical,'PASSIVE',5):match('\n(.-)\n')
                assert(body:find(tostring(critical.percent),1,true) and body:find(tostring(critical.criticalDamage),1,true))
                assert(presenter:DescribeUniqueCombat({kind='UNKNOWN'},'PASSIVE',1):match('\n(.-)\n')=='')
            end
        ''')

    def test_damage_facade_uses_frozen_offense_without_unrelated_resolution_guard(self):
        self.h.lua.execute('''
            fresh();a.stats={sense=10}
            local snapshot=_CombatDamageCalculationLogic:CaptureOffense(a)
            local effect={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000,flatDamage=25,
                bonusStats={sense=1},offenseSnapshot=snapshot}
            a.attack=9000;a.stats={sense=9000}
            local expectedRng={state=42,drawIndex=0}
            local actualRng={state=42,drawIndex=0}
            local expected=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,effect,expectedRng,10000)
            -- A damage-calculation entry point must not depend on the separate HP-write facade.
            local resolution=_HeadlessCombatDamageResolutionLogic
            _HeadlessCombatDamageResolutionLogic=nil
            local actual=_HeadlessCombatEffectLogic:ResolveDamageKindModifiers(a,b,effect,actualRng,10000)
            _HeadlessCombatDamageResolutionLogic=resolution
            assert(actual.amount==expected.amount,'facade used live offense instead of the captured snapshot')
            assert(actual.hit==expected.hit and actual.critical==expected.critical)
            assert(actualRng.state==expectedRng.state and actualRng.drawIndex==expectedRng.drawIndex)
            assert(a.attack==9000 and a.stats.sense==9000 and b.hp==1000,'calculation cannot apply damage or replace the actor')
        ''')

    def test_damage_facade_preserves_shields_mana_hp_and_credit(self):
        self.h.lua.execute('''
            local function resolve(viaFacade)
                fresh();b.mp=1;b.manaGuardBp=2000
                b.shieldStacks={{amount=40,expireTick=100,sourceId=a.id}}
                local effect={kind='DAMAGE'}
                local result={amount=130,absorbed=0,hit=true,critical=false,evolutionPreventedByStage={}}
                if viaFacade then
                    _HeadlessCombatEffectLogic:ApplyDamageKindHitResult(a,b,effect,units,cues,10,result)
                else
                    _HeadlessCombatDamageResolutionLogic:ApplyDamageKindHitResult(a,b,effect,units,cues,10,result)
                end
                assert(b.hp==928 and result.absorbed==58,'shield and mana guard must precede HP loss')
                return _HttpService:JSONEncode({sourceHp=a.hp,targetHp=b.hp,sourceMp=a.mp,targetMp=b.mp,
                    damageDealt=a.damageDealt,damageTaken=b.damageTaken,sourceProtection=a.protectionDone,
                    targetProtection=b.protectionDone,shields=b.shieldStacks,lastHitTick=b.lastHitTick,cues=cues})
            end
            local canonical=resolve(false)
            assert(resolve(true)==canonical,'the compatibility entry point must preserve the full damage write contract')
        ''')

    def test_legacy_rule_boundary_preserves_clamps_and_detached_results(self):
        self.h.load_class('SkillSourceCatalogLogic', {'GetCombatRule'})
        self.h.lua.execute('''
            local catalog=_SkillSourceCatalogLogic
            for _,id in ipairs({'','skill_minor_heal','skill_monster_mon_slime','unique_v2_venom_s5','unique_first_job_unknown'}) do
                assert(catalog:GetCombatRule(id,1)==nil,'another family cannot acquire a legacy combat rule')
            end
            local id='unique_first_job_1001004'
            assert(_HttpService:JSONEncode(catalog:GetCombatRule(id,0))==_HttpService:JSONEncode(catalog:GetCombatRule(id,1)))
            assert(_HttpService:JSONEncode(catalog:GetCombatRule(id,999))==_HttpService:JSONEncode(catalog:GetCombatRule(id,5)))
            local first=catalog:GetCombatRule(id,5)
            local second=catalog:GetCombatRule(id,5)
            second.percent=-1
            assert(first.percent>0 and catalog:GetCombatRule(id,5).percent==first.percent,
                'callers may adapt their copy without changing future lookups or another actor')
        ''')

    def test_guardian_taunt_preserves_live_hex_and_legacy_coordinate_contracts(self):
        self.h.lua.globals().taunt_authored = self.h.lua.table_from(
            slot_effects('skill_guardian_challenge')[0], recursive=True)
        self.h.lua.execute('''
            fresh();values.STEP_MS=50
            local effect=_CombatSkillCatalogLogic:BuildHeadlessEffect(taunt_authored)
            assert(effect.durationTicks==80 and effect.radiusMilli==6500)
            assert(effect.durationTicks*values.STEP_MS/1000==4,'live taunt lasts four seconds')
            local far=actor('C','MONSTER',56);far.stableIndex=2
            units={a,b,far}
            _HeadlessCombatEffectLogic:ApplyTauntKindEffect(a,a,effect,units,cues,10)
            assert(b.aggroLockSourceId==a.id and b.aggroLockUntilTick==90)
            assert(far.aggroLockSourceId==nil,'live hex taunt only selects adjacent enemies')
            fresh();far=actor('C','MONSTER',56);far.stableIndex=2
            a.cell=nil;a.positionMilli=0;b.cell=nil;b.positionMilli=6500
            far.cell=nil;far.positionMilli=6501;units={a,b,far}
            _HeadlessCombatEffectLogic:ApplyTauntKindEffect(a,a,effect,units,cues,10)
            assert(b.aggroLockUntilTick==90 and far.aggroLockSourceId==nil,'legacy coordinate radius is preserved')
        ''')


if __name__ == "__main__":
    unittest.main()
