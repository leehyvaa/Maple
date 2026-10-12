"""Board drop highlight (2026-10-11): drops at the dungeon's rarest droppable grade carry `topGrade`.

Runs the authored CombatDropCueDomainLogic body in Lua 5.4 with catalog doubles. The flag is cosmetic metadata on
existing replay death cues: no grant, quantity or RNG changes. Engine rendering is outside this fixture.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class DropTopGradeHighlightRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("CombatDropCueDomainLogic", {"Attach", "TopDropGradeOrder"})
        self.h.lua.execute("""
            log = log or function() end
            local grades = { common_ore = "COMMON", rare_ring = "RARE", epic_sword = "EPIC" }
            local order = { COMMON = 1, RARE = 2, EPIC = 3 }
            _GrowthItemCatalogLogic = {
                ResolveItemGrade = function(_, id) return grades[id] or "COMMON" end,
                GradeOrder = function(_, grade) return order[grade] or 1 end }
            poolReads = 0
            _DungeonContentRepositoryLogic = {
                GetDungeonMonsterPool = function() poolReads = poolReads + 1
                    return { { monsterId = "slime" }, { monsterId = "orc" } } end,
                GetMonsterDropEntries = function(_, monsterId)
                    if monsterId == "slime" then return { { itemTemplateId = "common_ore", minGradeOrder = 1 } } end
                    -- The epic sword only drops in grade 3+ dungeons.
                    return { { itemTemplateId = "rare_ring", minGradeOrder = 1 }, { itemTemplateId = "epic_sword", minGradeOrder = 3 } }
                end }
            dungeonGrade = 1
            _DungeonCatalogLogic = { GetDungeon = function() return { gradeOrder = dungeonGrade } end }
            _ResourceEconomyCatalogLogic = { GetSettlementNumber = function() return 10000 end }
            authored = {}
            _ManualProgressionCargoSupportLogic = {
                AppendAuthoredMonsterDropsForBattle = function(_, list) for _, row in ipairs(authored) do table.insert(list, row) end end,
                BuildRecoveredItemDeltaRows = function() return {} end }
            _ManualRewardSummaryDomainLogic = { GetOrderedResourceIds = function() return {} end }
            function battle()
                return { winner = "PARTY", cues = {
                    { type = "SPAWN", team = "MONSTER", monsterId = "orc", unitId = "m1" },
                    { type = "DEATH", unitId = "m1" } } }
            end
        """)

    def test_rarest_reachable_grade_is_marked_and_nothing_else(self):
        self.h.lua.execute("""
            authored = { { kind = "EQUIPMENT", templateId = "rare_ring", quantity = 1 },
                { kind = "MATERIAL", templateId = "common_ore", quantity = 2 } }
            local b = battle()
            _CombatDropCueDomainLogic:Attach({ dungeonId = "DUN_A" }, {}, b, "battle-1", {})
            local drops = b.cues[2].drops
            assert(#drops == 2)
            -- Grade 1 dungeon: the epic sword is gated off, so RARE is the top and only the ring flashes.
            assert(drops[1].templateId == "rare_ring" and drops[1].topGrade == true)
            assert(drops[2].topGrade == nil and drops[2].quantity == 2, "quantities untouched")
            -- The top grade is cached per dungeon and grade.
            local reads = poolReads
            _CombatDropCueDomainLogic:Attach({ dungeonId = "DUN_A" }, {}, battle(), "battle-2", {})
            assert(poolReads == reads)
        """)

    def test_higher_grade_dungeon_raises_the_bar_and_common_tops_mark_nothing(self):
        self.h.lua.execute("""
            dungeonGrade = 3
            authored = { { kind = "EQUIPMENT", templateId = "rare_ring", quantity = 1 } }
            local b = battle()
            _CombatDropCueDomainLogic:Attach({ dungeonId = "DUN_B" }, {}, b, "battle-1", {})
            assert(b.cues[2].drops[1].topGrade == nil, "RARE is not the top where EPIC can drop")
            _DungeonContentRepositoryLogic.GetDungeonMonsterPool = function() return { { monsterId = "slime" } } end
            authored = { { kind = "MATERIAL", templateId = "common_ore", quantity = 1 } }
            local c = battle()
            _CombatDropCueDomainLogic:Attach({ dungeonId = "DUN_C" }, {}, c, "battle-1", {})
            assert(c.cues[2].drops[1].topGrade == nil, "a dungeon whose best drop is COMMON never flashes")
        """)


if __name__ == "__main__":
    unittest.main()
