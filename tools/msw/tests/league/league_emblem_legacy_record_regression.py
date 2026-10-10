"""Legacy cosmetic defaults must not invalidate a frozen league season.

Runs authored reconciliation against JSON copies with explicit catalogue ports.
No native data or Maker interaction.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LeagueLegacyEmblems(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('LeagueTeamDomainLogic', {'ReconcileEmblems', 'PickEmblemIds', 'FirstUnusedEmblemId'})

    def setUp(self):
        self.lua.execute('''
            _LeagueTeamDomainLogic.DerivedSeed=function() return 42 end
            emblems={}
            _LeagueEmblemCatalogLogic={
                GetEmblems=function() return emblems end,
                IsKnownEmblemId=function(_,id)
                    for _,e in ipairs(emblems) do if e.emblemId==id then return true end end
                    return false
                end}
            season={schemaVersion=1,seasonIndex=12,seasonSeed=42,phase='REGULAR',
                teams={{teamId='TEAM_PLAYER',isPlayer=true},{teamId='TEAM_01',score=40},
                    {teamId='TEAM_02',score=20,emblemId='OLD'}},
                pendingMatch={active=true,matchId='frozen-match'},
                appliedMatches={schemaVersion=1,receipt='paid'},unknownLegacy={keep=true}}
            raw=_HttpService:JSONEncode(season)
            season=_HttpService:JSONDecode(raw)
        ''')

    def test_empty_catalog_preserves_legacy_missing_emblem_and_frozen_state(self):
        before = json.loads(self.lua.eval('_HttpService:JSONEncode(season)'))
        self.lua.execute('''
            assert(not _LeagueTeamDomainLogic:ReconcileEmblems(season,'PLAYER_MARK'))
            season=_HttpService:JSONDecode(_HttpService:JSONEncode(season))
            assert(not _LeagueTeamDomainLogic:ReconcileEmblems(season,'PLAYER_MARK'))
            assert(season.pendingMatch.matchId=='frozen-match' and season.appliedMatches.receipt=='paid')
        ''')
        self.assertEqual(before, json.loads(self.lua.eval('_HttpService:JSONEncode(season)')))

    def test_restored_catalog_repairs_cosmetics_once_and_preserves_progress(self):
        self.lua.execute('''
            emblems={{emblemId='PLAYER_MARK'},{emblemId='A'},{emblemId='B'}}
            assert(_LeagueTeamDomainLogic:ReconcileEmblems(season,'PLAYER_MARK'))
            assert(season.teams[2].emblemId~='PLAYER_MARK' and season.teams[3].emblemId~='PLAYER_MARK')
            assert(season.teams[2].emblemId~=season.teams[3].emblemId)
            assert(season.teams[2].score==40 and season.teams[3].score==20)
            assert(season.pendingMatch.matchId=='frozen-match' and season.appliedMatches.receipt=='paid')
            assert(season.unknownLegacy.keep)
        ''')
        saved = json.loads(self.lua.eval('_HttpService:JSONEncode(season)'))
        self.lua.execute('''
            season=_HttpService:JSONDecode(_HttpService:JSONEncode(season))
            assert(not _LeagueTeamDomainLogic:ReconcileEmblems(season,'PLAYER_MARK'))
        ''')
        self.assertEqual(saved, json.loads(self.lua.eval('_HttpService:JSONEncode(season)')))


if __name__ == '__main__':
    unittest.main(verbosity=2)
