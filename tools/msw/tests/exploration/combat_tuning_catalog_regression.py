"""Value preservation and fail-closed loading for extracted combat tuning."""
import csv
import unittest

import monster_skill_duration_regression as ports


EXPECTED = {
    "BASIC_MELEE_BOX_WIDTH_MILLI": 1500,
    "BASIC_MAGIC_BOX_WIDTH_MILLI": 6000,
    "BASIC_BOX_HEIGHT_MILLI": 1200,
    'MANA_MAX_MP': 3, 'MANA_DAMAGE_DEALT_GAIN_MILLI': 1000,
    'MANA_DAMAGE_TAKEN_GAIN_MILLI': 500, 'MONSTER_CONTROL_PADDING_SECONDS': 3,
    'MONSTER_EXECUTE_TARGET_HP_BP': 3000, 'MONSTER_HEAL_REDUCTION_SECONDS': 4,
    'MONSTER_STORE_RATE_DEFAULT_BP': 2000, 'MONSTER_STORE_CAP_DEFAULT_BP': 6000,
    'MONSTER_CURSE_DEFAULT_BP': 1500, 'MONSTER_CURSE_DEFAULT_SECONDS': 3,
    'MONSTER_CHASE_DEFAULT_SECONDS': 3, 'GHOST_WALK_DEFAULT_THRESHOLD_BP': 3500,
    'MONSTER_MASTERY_HEAL_CAP_BP': 5000, 'MONSTER_MASTERY_SHIELD_CAP_BP': 3000,
    'MONSTER_MASTERY_VALUE_CAP_BP': 5000, 'MONSTER_MASTERY_CURSE_CAP_BP': 5000,
    'MONSTER_MASTERY_STORE_RATE_CAP_BP': 10000, 'MONSTER_MASTERY_STORE_CAP_CAP_BP': 10000,
    'PLACEMENT_CHASE_SPEED_BP': 11500,
    'MANA_NATURAL_RECOVERY_GAIN_MILLI': 300, 'PHYSICAL_DODGE_CAP_BP': 3500,
    'ATTACK_SPEED_MIN_RATE_BP': 1000, 'PROJECTILE_SPEED_MIN_RATE_BP': 1000,
    'DEFAULT_COOLDOWN_ALLY_TARGETS': 3, 'MOVEMENT_RANGE_BONUS_MAX_MILLI': 0,
    'MOVEMENT_RANGE_BONUS_PER_CELL_BP': 1000, 'EQUIPMENT_OPTIMIZATION_BONUS_BP': 1000,
    'EQUIPMENT_OPTIMIZATION_MAX_HP_BP': 1000,
}


class CombatTuningCatalogRegression(unittest.TestCase):
    def setUp(self):
        port = ports.MonsterSkillDurationRegression()
        port.setUp()
        self.h, self.lua = port.h, port.lua

    def test_extracted_values_match_the_original_literals(self):
        catalog = self.lua.globals()._CombatRuntimeCatalogLogic
        for key, value in EXPECTED.items():
            with self.subTest(key=key):
                self.assertEqual(catalog.GetInteger(catalog, key), value)

    def test_missing_or_out_of_range_mechanics_reject_publication(self):
        with (ports.ROOT / 'RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv').open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        catalog = self.lua.globals()._CombatRuntimeCatalogLogic

        def validate(records):
            data = self.lua.table_from({
                'GetRowCount': lambda _: len(records),
                'GetCell': lambda _, index, key: records[int(index) - 1].get(key, ''),
            })
            return catalog.LoadCombatRuntimeRules(catalog, data, None)['ok']

        self.assertTrue(validate(rows))
        for key in EXPECTED:
            with self.subTest(missing=key):
                self.assertFalse(validate([r for r in rows if r['ruleId'] != key]))
        self.assertFalse(validate([dict(r, integerValue='-1') if r['ruleId'] == 'MANA_MAX_MP' else r for r in rows]))

    def test_approach_and_attack_use_whole_hex_cells(self):
        from combat_fixture_host_runner import create_fixture_harness
        h = create_fixture_harness()
        h.lua.execute('''
            _HeadlessCombatLogic:OnBeginPlay()
            local pair=_CombatDeterminismFixtureLogic:BuildActionFixturePair(20,23,1)
            local source=pair.archer
            assert(_CombatGridGeometryLogic:Distance(source.cell,pair.monster.cell)==3)
            assert(source.rangeCells==2)
            _HeadlessCombatActionLogic:StepUnits({source},pair.units,{}, {},1,{state=1,drawIndex=0},{})
            assert(source.state=='MOVING' and source.cell==math.floor(source.cell))
            assert(_CombatGridGeometryLogic:Distance(20,source.cell)==1)
            assert(_CombatGridGeometryLogic:Distance(source.cell,pair.monster.cell)==2)
            local arrived=source.cell
            _HeadlessCombatActionLogic:StepUnits({source},pair.units,{}, {},11,{state=1,drawIndex=0},{})
            assert(source.state=='WINDUP' and source.cell==arrived and source.rangeCells==2)
            local ready=_CombatDeterminismFixtureLogic:BuildActionFixturePair(20,22,1)
            _HeadlessCombatActionLogic:StepUnits({ready.archer},ready.units,{}, {},1,{state=1,drawIndex=0},{})
            assert(ready.archer.state=='WINDUP' and ready.archer.cell==20)
        ''')

    def test_damage_mana_gains_clamp_and_reuse_cached_rules(self):
        self.h.load_class('CombatManaStateLogic')
        self.lua.execute('''
            _HeadlessCombatResultLogic={PushCue=function(self,cues,cue) table.insert(cues,cue) end}
            local function unit(team)
                return {cell=19,team=team,alive=true,hp=100,maxMp=team=='PARTY' and 3 or 0,mp=0}
            end
            local source,target=unit('PARTY'),unit('MONSTER')
            local mana=_CombatManaStateLogic
            local cues={}
            mana:OnDamage(source,target,0,cues,1)
            assert(source.mp==0 and #cues==0)
            mana:OnDamage(source,target,10,cues,2)
            assert(source.mp==1 and target.mp==0)
            local enemy,defender=unit('MONSTER'),unit('PARTY')
            mana:OnDamage(enemy,defender,10,cues,3)
            assert(defender.mp==0.5)
            _CombatRuntimeCatalogLogic.GetInteger=function() error('repeated catalog query') end
            for tick=4,20 do mana:OnDamage(source,target,10,cues,tick) end
            assert(source.mp==3)
            defender.hp=0
            mana:OnDamage(enemy,defender,10,cues,21)
            assert(defender.mp==0.5)
        ''')

    def test_mastery_caps_preserve_original_store_and_curse_outputs(self):
        self.h.load_class('SkillMasteryScalingLogic')
        self.h.load_class('FixedPointMathLogic')
        self.lua.execute('''
            _SkillGrowthRuleCatalogLogic={GetOwnedMasteryLevel=function() return {powerBp=30000,sensitiveBp=40000} end}
            local scaling=_SkillMasteryScalingLogic
            local source={op='MONSTER_PASSIVE',parameters={passive='STORE',healBp=3000,shieldBp=2000,valueBp=2000}}
            local scaled=scaling:ScaleMonsterPassive(source,2).parameters
            assert(scaled.storeRateBp==6000 and scaled.storeCapBp==10000)
            assert(scaled.healBp==5000 and scaled.shieldBp==3000 and scaled.valueBp==5000)
            assert(source.parameters.storeRateBp==nil and source.parameters.healBp==3000)
            local curse=scaling:ScaleMonsterPassive({op='MONSTER_PASSIVE',parameters={passive='CURSE'}},2)
            assert(curse.parameters.curseBp==5000)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
