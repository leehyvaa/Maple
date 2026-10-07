"""CSV-backed reflection/first-strike boundary regression; not a Maker result.

Install beside the existing exploration fixtures before running. Native/catalog
ports come from V2Effects; the live reflection ARM and BOLD value come from CSV.
This exercises the real ARM, reflection, derived damage and direct hit methods,
not the complete cast/flight/character snapshot producers or RunBattle loop.
"""
import csv
import json
import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))

import monster_skill_v2_effect_regression as v2_support


class ProjectileReflectionFirstStrike(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v2_support.V2Effects.setUpClass()

    def setUp(self):
        self.support = v2_support.V2Effects('test_obstacle_hp_target_and_expiry')
        self.support.setUp()
        self.h = self.support.h
        catalogs = v2_support.ROOT / 'RootDesk/MyDesk/Data/Catalogs'
        with (catalogs / 'MonsterSkillData.csv').open(encoding='utf-8-sig', newline='') as handle:
            row = next(row for row in csv.DictReader(handle)
                       if row['skillId'] == 'skill_monster_mon_forest_jr_balrog_elite')
        self.assertEqual(row['acquisitionEnabled'], 'false')
        operations = json.loads(row['parametersJson'])['v2']['ops']
        arm = next(op for op in operations if op['op'] == 'ARM'
                   and op['kind'] == 'PROJECTILE_REFLECT')
        self.assertEqual((arm['charges'], arm['rateBp'], arm['capAttackBp']), (1, 62, 5000))
        with (catalogs / 'PersonalityData.csv').open(encoding='utf-8-sig', newline='') as handle:
            bold = next(row for row in csv.DictReader(handle) if row['personalityTag'] == 'BOLD')
        self.assertEqual(bold['enabled'], 'true')
        first_strike_bp = json.loads(bold['modifiersJson'])['firstStrikeDamageBp']
        self.assertEqual(first_strike_bp, 5000)
        self.h.lua.globals().live_reflection_arm = self.h.lua.table_from(arm)
        self.h.lua.globals().live_first_strike_bp = first_strike_bp
        self.h.lua.execute('''
            function prepareReflector(incomingAttack)
                fresh()
                a.attack=200 b.attack=incomingAttack
                a.modifiers.firstStrikeDamageBp=live_first_strike_bp
                local ctx={source=a,units=units,cues=cues,tick=1,rng=rng,
                    id='skill_monster_mon_forest_jr_balrog_elite',root='REFLECT_CAST',
                    rule={damageType='PHYSICAL'}}
                _MonsterSkillV2EffectLogic:ApplyArmMark(ctx,a,live_reflection_arm)
                return _CombatStatusLogic:Bucket(a,'ARM').PROJECTILE_REFLECT
            end
            function reflectIncoming()
                return _MonsterSkillV2PassiveLogic:ReflectProjectile(b,a,
                    {skill={id='ENEMY_BASIC'},impact={kind='DAMAGE',coefficientBp=10000,
                        damageType='PHYSICAL'}},units,cues,2,rng)
            end
            function directAttack(tick)
                local before=b.hp
                _HeadlessCombatHitPipelineLogic:ApplyDirectHit(a,b,
                    {kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL'},
                    units,{},cues,tick,rng,10000)
                return before-b.hp
            end
        ''')

    def test_reflection_preserves_first_direct_attack_at_rate_and_cap(self):
        for incoming, reflected in ((1000, 6), (100000, 100)):
            with self.subTest(incoming_attack=incoming):
                self.h.lua.globals().incoming_attack = incoming
                self.h.lua.globals().expected_reflected = reflected
                self.h.lua.execute('''
                    local arm=prepareReflector(incoming_attack)
                    assert(a.firstStrikeConsumed~=true)
                    assert(reflectIncoming())
                    assert(a.hp==1000 and 1000-b.hp==expected_reflected)
                    assert(arm.charges==0 and not reflectIncoming())
                    assert(a.firstStrikeConsumed~=true,
                        'fixed reflection must not consume the reflector first attack')
                    assert(directAttack(3)==300 and a.firstStrikeConsumed==true)
                    assert(directAttack(4)==200)
                ''')

    def test_reflection_does_not_restore_an_already_consumed_first_attack(self):
        self.h.lua.execute('''
            local arm=prepareReflector(1000)
            assert(directAttack(1)==300 and a.firstStrikeConsumed==true)
            local before=b.hp
            assert(reflectIncoming() and before-b.hp==6)
            assert(arm.charges==0 and a.firstStrikeConsumed==true)
            assert(directAttack(3)==200)
        ''')

    def test_original_projectile_still_consumes_its_own_first_attack(self):
        self.h.lua.execute('''
            prepareReflector(1000)
            b.modifiers.firstStrikeDamageBp=live_first_strike_bp
            assert(reflectIncoming() and 1000-b.hp==9)
            assert(b.firstStrikeConsumed==true,
                'the original projectile attack retains its existing consumption')
            assert(a.firstStrikeConsumed~=true)
            assert(directAttack(3)==300 and a.firstStrikeConsumed==true)
        ''')

    def test_non_bold_reflection_and_ordinary_attacks_remain_unchanged(self):
        self.h.lua.execute('''
            prepareReflector(1000)
            a.modifiers.firstStrikeDamageBp=nil
            assert(reflectIncoming() and 1000-b.hp==6)
            assert(a.firstStrikeConsumed~=true)
            assert(directAttack(3)==200 and directAttack(4)==200)
            assert(a.firstStrikeConsumed~=true)
        ''')


if __name__ == '__main__':
    unittest.main()
