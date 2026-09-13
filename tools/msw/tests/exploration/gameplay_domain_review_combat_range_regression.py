"""Targeted Combat regressions found by the gameplay domain review.

Executes authored mLua method bodies through mlua_test_harness; this is not a
substitute for Maker compilation.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class GameplayDomainReviewCombatRangeRegression(unittest.TestCase):
    def test_legal_equipped_range_effect_is_not_rejected_as_melee_only(self):
        h = create_harness()
        h.load_class("CombatColliderLogic", {"IsTargetInAttackBox"})
        h.load_class("HeadlessCombatEffectLogic", {"ApplyEffect"})
        h.lua.execute("""
            _CombatRuntimeCatalogLogic = {GetInteger=function(self, key)
                if key == 'MAX_EFFECT_DEPTH' then return 8 end
                if key == 'BASIS_POINTS' then return 10000 end
                return 1
            end}
            local source = {id='C02', team='PARTY', alive=true, cell=19,
                gridQ=0, gridR=0, rangeCells=2}
            local target = {id='M01', team='MONSTER', alive=true, cell=21,
                gridQ=2, gridR=0}
            assert(_CombatColliderLogic:IsTargetInAttackBox(source, target, {}) == true,
                'production collider must accept an enemy at the equipped two-cell range')

            local applications = 0
            _HeadlessCombatEffectLogic.ApplyDamageKindEffect = function(self, actualSource, actualTarget)
                assert(actualSource == source and actualTarget == target)
                applications = applications + 1
            end
            _HeadlessCombatEffectLogic:ApplyEffect({source=source, target=target,
                effect={kind='DAMAGE'}, units={source,target}, projectiles={}, cues={},
                tick=1, rng={}, coverage={}, depth=0})
            assert(applications == 1,
                'legal ranged target was discarded before its authored effect executed')

            source.rangeCells = 1
            _HeadlessCombatEffectLogic:ApplyEffect({source=source, target=target,
                effect={kind='DAMAGE'}, units={source,target}, projectiles={}, cues={},
                tick=2, rng={}, coverage={}, depth=0})
            assert(applications == 1,
                'effect guard must still reject enemies outside the equipped range')
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
