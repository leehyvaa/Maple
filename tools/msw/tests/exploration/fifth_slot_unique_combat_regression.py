"""Fifth-slot unique effects use the existing combat states and common MP."""
import unittest
import inherited_unique_combat_regression as existing


class FifthSlotUniqueCombat(unittest.TestCase):
    def setUp(self):
        existing.InheritedUniqueCombat.setUp(self)
        self.h.load_class('SkillMasteryScalingLogic')

    def test_every_fifth_stage_initializes_alongside_native_and_casts_from_shared_mp(self):
        self.lua.execute('''
            for _,id in ipairs(_UniqueSkillEvolutionCatalogLogic:GetIds()) do
                sharedFixture('unique_v2_vitality_s1',{})
                first.ownedSlotUniqueSkillIds={id..'_s5'}
                first.skillMastery={slot5=1}
                _PlacementCombatManaLogic:Initialize(first)
                assert(#first.evolutions==2 and first.evolutions[2].rule.stageSkillId==id..'_s5')
                assert(first.evolutions[2].rule.stage==5 and first.maxMp==3)
            end
            sharedFixture('unique_v2_flurry_s1',{})
            first.ownedSlotUniqueSkillIds={'unique_v2_gravity_s5'}
            first.skillMastery={slot5=1}
            _PlacementCombatManaLogic:Initialize(first)
            assert(castAt(1) and first.mp==0)
            assert(first.evolutions[2].rule.stageSkillId=='unique_v2_gravity_s5')
        ''')

    def test_mastery_scales_detached_fifth_slot_rule_and_keeps_counts_and_native_rule(self):
        self.lua.execute('''
            _SkillMasteryScalingLogic.GetPowerBp=function() return 15000 end
            _SkillMasteryScalingLogic.GetSensitiveBp=function() return 11000 end
            _FixedPointMathLogic.BasisPointsFull=function() return 10000 end
            _FixedPointMathLogic.RoundHalfUp=function(self,x) return math.floor(x+0.5) end
            sharedFixture('unique_v2_vitality_s1',{})
            first.ownedSlotUniqueSkillIds={'unique_v2_vitality_s5'}
            first.skillMastery={slot5=4}
            local before=_UniqueSkillEvolutionCatalogLogic:Get('unique_v2_vitality_s5',1)
            _PlacementCombatManaLogic:Initialize(first)
            local trained=first.evolutions[2].rule
            assert(trained.parameters.healHpBp>before.parameters.healHpBp)
            assert(trained.parameters.targets==before.parameters.targets and trained.parameters.durationSec==before.parameters.durationSec)
            assert(_UniqueSkillEvolutionCatalogLogic:Get('unique_v2_vitality_s5',1).parameters.healHpBp==before.parameters.healHpBp)
            assert(first.evolutions[1].rule.stageSkillId=='unique_v2_vitality_s1')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
