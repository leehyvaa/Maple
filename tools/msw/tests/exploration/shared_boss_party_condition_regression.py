"""C01~C04: Shared boss party condition and relationship isolation regression tests (R09).

Verifies that ally condition evaluation (HasAllyBelow, ALLY_BELOW_65) only inspects
the unit's own party in SHARED_BOSS mode, ignoring other neutral parties, while
preserving traditional team-based behavior in regular non-shared combat.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


def boot():
    harness = create_harness()
    for name in (
        "SharedBossCombatPolicyLogic",
        "HeadlessCombatUnitTargetLogic",
        "HeadlessCombatEffectLogic",
        "HeadlessCombatActionLogic",
        "CombatRuntimeCatalogLogic",
    ):
        harness.load_class(name)
    harness.lua.execute("""
        if _CombatRuntimeCatalogLogic ~= nil then
            _CombatRuntimeCatalogLogic.Integers = {
                BASIS_POINTS = 10000,
                CONDITIONAL_ALLY_HP_BP = 6500,
                STEP_MS = 50,
                MILLISECONDS_PER_SECOND = 1000,
                EXECUTE_TARGET_HP_BP = 3500
            }
            _CombatRuntimeCatalogLogic.EnsureLoaded = function() return true end
        end
    """)
    return harness


class SharedBossPartyConditionRegression(unittest.TestCase):
    def setUp(self):
        self.harness = boot()
        self.lua = self.harness.lua

    def test_c01_my_party_full_neutral_party_low_hp_evaluates_false(self):
        self.lua.execute("""
            local units = {
                { id = "P1_m1", partyId = "P01", team = "PARTY", hp = 100, maxHp = 100, alive = true, bossCombatMode = "SHARED_BOSS" },
                { id = "P1_m2", partyId = "P01", team = "PARTY", hp = 100, maxHp = 100, alive = true, bossCombatMode = "SHARED_BOSS" },
                { id = "P2_m1", partyId = "P02", team = "PARTY", hp = 10, maxHp = 100, alive = true, bossCombatMode = "SHARED_BOSS" },
                { id = "BOSS", team = "MONSTER", hp = 1000, maxHp = 1000, alive = true, boss = true, bossCombatMode = "SHARED_BOSS" }
            }
            local myUnit = units[1]
            local hasLowAlly = _HeadlessCombatUnitTargetLogic:HasAllyBelow(units, "PARTY", 6500, myUnit)
            assert(hasLowAlly == false, 'Neutral party P02 low HP must not trigger P01 ally below condition')
        """)

    def test_c02_my_party_member_low_hp_evaluates_true(self):
        self.lua.execute("""
            local units = {
                { id = "P1_m1", partyId = "P01", team = "PARTY", hp = 100, maxHp = 100, alive = true, bossCombatMode = "SHARED_BOSS" },
                { id = "P1_m2", partyId = "P01", team = "PARTY", hp = 20, maxHp = 100, alive = true, bossCombatMode = "SHARED_BOSS" },
                { id = "P2_m1", partyId = "P02", team = "PARTY", hp = 100, maxHp = 100, alive = true, bossCombatMode = "SHARED_BOSS" },
                { id = "BOSS", team = "MONSTER", hp = 1000, maxHp = 1000, alive = true, boss = true, bossCombatMode = "SHARED_BOSS" }
            }
            local myUnit = units[1]
            local hasLowAlly = _HeadlessCombatUnitTargetLogic:HasAllyBelow(units, "PARTY", 6500, myUnit)
            assert(hasLowAlly == true, 'Own party member low HP must trigger ally below condition')
        """)

    def test_c03_adding_or_removing_neutral_party_does_not_change_condition_result(self):
        self.lua.execute("""
            local soloUnits = {
                { id = "P1_m1", partyId = "P01", team = "PARTY", hp = 100, maxHp = 100, alive = true, bossCombatMode = "SHARED_BOSS" },
                { id = "BOSS", team = "MONSTER", hp = 1000, maxHp = 1000, alive = true, boss = true, bossCombatMode = "SHARED_BOSS" }
            }
            local soloResult = _HeadlessCombatUnitTargetLogic:HasAllyBelow(soloUnits, "PARTY", 6500, soloUnits[1])
            assert(soloResult == false)

            -- Add two more neutral parties with critically low HP
            table.insert(soloUnits, { id = "P2_m1", partyId = "P02", team = "PARTY", hp = 5, maxHp = 100, alive = true, bossCombatMode = "SHARED_BOSS" })
            table.insert(soloUnits, { id = "P3_m1", partyId = "P03", team = "PARTY", hp = 5, maxHp = 100, alive = true, bossCombatMode = "SHARED_BOSS" })

            local multiResult = _HeadlessCombatUnitTargetLogic:HasAllyBelow(soloUnits, "PARTY", 6500, soloUnits[1])
            assert(multiResult == soloResult, 'Adding neutral low HP parties must not alter condition evaluation')
        """)

    def test_c04_regular_combat_preserves_standard_team_based_evaluation(self):
        self.lua.execute("""
            -- In regular combat (non-SHARED_BOSS mode), any unit on same team is considered ally
            local regularUnits = {
                { id = "u1", team = "PARTY", hp = 100, maxHp = 100, alive = true },
                { id = "u2", team = "PARTY", hp = 20, maxHp = 100, alive = true },
                { id = "m1", team = "MONSTER", hp = 100, maxHp = 100, alive = true }
            }
            local res = _HeadlessCombatUnitTargetLogic:HasAllyBelow(regularUnits, "PARTY", 6500, regularUnits[1])
            assert(res == true, 'Regular combat must preserve team-based ally evaluation')
        """)


if __name__ == "__main__":
    unittest.main()
