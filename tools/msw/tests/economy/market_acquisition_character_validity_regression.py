"""Won market members must pass the Characters save codec; an invalid one is held, never written. Host Lua only."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class MarketAcquisitionCharacterValidity(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("CharacterDomainLogic", {"SanitizeTransferCharacter", "IsSupportedLevelVersion"})
        self.h.load_class("CharacterDataComponent", {"ImportFromMarket", "ValidateCharacter"})
        self.lua.execute("""
            _CharacterDomainLogic.ResolveDisplayName = function(_, c) return c.displayName or 'name' end
            _CharacterLifecycleCatalogLogic = {GetLifecycleRule=function() return {promotionPotentialCap=100} end}
            _UniqueSkillEvolutionCatalogLogic = {ValidateOwnership=function() return 'OK' end}
            _CharacterMetaDomainLogic = {ValidateRosterCapacityData=function() return {ok=true, code='OK'} end}
            -- The exact shape of a 2026-10-10 daily NPC listing: generated before skill counters were stamped.
            function dailyNpc()
                return {schemaVersion=2, characterId='NPC_739897_1', templateId='CHAR_GUARDIAN', displayName='npc',
                    level=20, levelVersion=2, exp=0, overflowExp=0, promotion=1, potential=89, ability=6,
                    stats={str=1, agi=1, int=1, vit=1, sense=1, luck=1},
                    uniqueSkillId='unique_v2_flurry_s1', uniqueSkillLevel=2,
                    skillSlots={slot1='', slot2='', slot3='', slot4='', slot5=''},
                    growthPolicy={kind='BALANCED'}, appearance={},
                    injury={severity='NONE', healCompleteAtUtcMs=0},
                    runLockId='', instructorId='', equipmentVersion=0, retired=false}
            end
            function newRoster()
                local chars = _CharacterDataComponent
                chars:RestorePayload(_HttpService:JSONEncode({schemaVersion=2, dataVersion=7, characters={}}))
                return chars
            end
        """)

    def test_daily_npc_without_skill_counters_imports_as_a_valid_member(self):
        result = self.lua.eval("""(function()
            local chars = newRoster()
            local r = chars:ImportFromMarket(dailyNpc(), 'daily:739897:1', 'acquire:daily:739897:1')
            local imported = chars:GetData().characters[1]
            return r.ok, r.code, imported.skillFailStreak, imported.skillFragments, chars:ValidateCharacter(imported),
                imported.characterId, chars:GetData().dataVersion
        end)()""")
        self.assertEqual((True, "OK", 0, 0, True, "MARKET_daily7398971", 8), tuple(result))

    def test_sanitize_keeps_existing_counters(self):
        result = self.lua.eval("""(function()
            local npc = dailyNpc(); npc.skillFailStreak = 3; npc.skillFragments = 9
            local copy = _CharacterDomainLogic:SanitizeTransferCharacter(npc)
            return copy.skillFailStreak, copy.skillFragments, npc.skillFailStreak
        end)()""")
        self.assertEqual((3, 9, 3), tuple(result))

    def test_invalid_member_is_refused_without_touching_the_roster(self):
        result = self.lua.eval("""(function()
            local chars = newRoster()
            local before = chars.PayloadJson
            local npc = dailyNpc(); npc.ability = 999
            local r = chars:ImportFromMarket(npc, 'daily:739897:2', 'acquire:daily:739897:2')
            return r.ok, r.code, r.mutated, chars.PayloadJson == before
        end)()""")
        self.assertEqual((False, "MARKET_CHARACTER_INVALID", False, True), tuple(result))


if __name__ == "__main__":
    unittest.main()
