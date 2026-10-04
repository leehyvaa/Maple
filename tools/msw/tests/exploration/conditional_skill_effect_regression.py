"""Focused host checks for the authored shadow and guardian slot skill conditions.

The authored CSV is read directly; mLua execution uses the existing host harness.
This is not a Maker play result.
"""
import csv
import json
import unittest
from pathlib import Path

from monster_skill_v2_effect_regression import V2Effects, ROOT


def slot_effects(skill_id):
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv"
    with path.open(encoding="utf-8-sig", newline="") as stream:
        row = next(row for row in csv.DictReader(stream) if row["skillId"] == skill_id)
    return json.loads(row["effectsJson"])


class ConditionalSkillEffects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        V2Effects.setUpClass()

    def setUp(self):
        self.base = V2Effects("test_obstacle_hp_target_and_expiry")
        self.base.setUp()
        self.h = self.base.h
        self.h.load_class("SharedBossCombatPolicyLogic")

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
                local state={used=false,p={v2={passive='FIRST_PHYSICAL',reductionBp=5000}}}
                if firstPhysical then b.monsterPassives={state} end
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
            b.hp=350
            local edge=_CombatDamageCalculationLogic:ResolveDamageKindModifiers(a,b,execute,rng,10000)
            b.hp=349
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


if __name__ == "__main__":
    unittest.main()
