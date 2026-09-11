"""Regression for the replay exception reproduced by the actual Maker QA suite."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class ChampionsReplayReview(unittest.TestCase):
    def test_versioned_party_map_retains_metadata_without_duplicate_battles(self):
        h = create_harness()
        h.load_class("ChampionsSimulationDomainLogic", {"BuildChampionshipRawReplay"})
        h.lua.execute("""
            _DungeonCatalogLogic = {GetDungeon=function() return {displayName='fixture'} end}
            _ChampionsSimulationDomainLogic.ProjectReplayNodeLayout = function() return {} end
            local battle = {winner='PARTY', cues={{type='END'}}}
            local party = {partyId='P01', hpPercent=70, snapshots={{characterId='C1'}},
                lastCombatReplay=battle}
            local simulation = {run={parties={schemaVersion=1, P01=party},
                autoBattleReplays={battle}}}
            local replay = _ChampionsSimulationDomainLogic:BuildChampionshipRawReplay(
                {memberIds={'C1'}}, {dungeonId='fixture'}, simulation, 'SAFE', 1)
            assert(replay.parties.schemaVersion == 1, 'party map schema metadata was lost')
            assert(replay.parties.P01.hpPercent == 70)
            assert(replay.parties.P01.lastCombatReplay == nil, 'last battle was duplicated')
            assert(#replay.battleReplays == 1 and replay.battleReplays[1].winner == 'PARTY')
            replay.parties.P01.snapshots[1].characterId = 'changed'
            replay.battleReplays[1].winner = 'changed'
            assert(party.snapshots[1].characterId == 'C1', 'projection exposed mutable run state')
            assert(battle.winner == 'PARTY' and party.lastCombatReplay == battle)
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
