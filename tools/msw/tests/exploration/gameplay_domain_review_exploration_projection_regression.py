"""Targeted Exploration regressions found by the gameplay domain review.

Executes authored mLua method bodies through mlua_test_harness; this is not a
substitute for Maker compilation.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class GameplayDomainReviewExplorationProjectionRegression(unittest.TestCase):
    def test_live_hidden_boss_projects_percent_not_boolean(self):
        h = create_harness()
        h.load_class("PlayerRunStateClientProjectionSupportLogic", {"ProjectClientEnvironment", "IsBossEngagedForProjection", "CopyClientSafe"})
        h.lua.execute("""
            _ExplorationRuleCatalogLogic = {GetInteger=function(self, key)
                if key == 'MANUAL_BOSS_INITIAL_HP' then return 1000 end
                if key == 'MANUAL_DEFAULT_PORT_OPEN_TICK' then return 0 end
                if key == 'MANUAL_DEFAULT_PORT_OPEN_TURN' then return 0 end
                return 0
            end}
            _SystemTextCatalogLogic = {Get=function(self, key) return key end}
            local projected = _PlayerRunStateClientProjectionSupportLogic:ProjectClientEnvironment({
                bossHp=1000, bossMaxHp=1000,
                hiddenBoss={active=true, defeated=false, hp=250, maxHp=1000},
                weeklyMutation={id='NONE'}, earthquakeState={}, fogState={}
            })
            assert(type(projected.hiddenBossHealth.hpPercent) == 'number',
                'live hidden-boss hpPercent must remain a numeric percentage')
            assert(projected.hiddenBossHealth.hpPercent == 25,
                'hidden-boss percentage must be derived from persistent hp/maxHp')
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
