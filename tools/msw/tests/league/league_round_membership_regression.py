"""Frozen round membership must agree between encounter injection and scoring.

Authored schedule/season/match/roster methods run against JSON copies. Catalogue
and combat-loadout expansion are explicit host ports; no native DB or Maker.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LeagueRoundMembership(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('LeagueScheduleDomainLogic', 'LeagueSeasonDomainLogic', 'LeagueMatchDomainLogic'):
            cls.h.load_class(name)
        cls.h.load_class('LeagueRivalRosterLogic', {'ResolveRunMatch'})

    def setUp(self):
        self.lua.execute('''
            _LeagueCatalogLogic={GetRuleInteger=function(_,key)
                return assert(({TEAM_COUNT=12,MATCH_TEAM_COUNT=6,ROSTER_SIZE=3,
                    MATCH_HISTORY_RETAINED=30,SCORE_POWER_COEFFICIENT=1,
                    BASIS_POINTS_DENOMINATOR=10000,RIVAL_SCORE_VARIANCE_BP=0})[key],key)
            end,GetPlacementPoint=function(_,rank) return 10-rank end}
            _DeterministicRandomLogic={HashV1=function() return 123 end}
            _SquadRuleCatalogLogic={GetLeagueSquadId=function() return 'LEAGUE' end}
            _RivalSquadGenerationLogic={ExpandMember=function(_,snapshot) return snapshot end}
            _LeagueSeasonDomainLogic.TuningValue=0
            function makeSeason(phase,a,b)
                local teams,standings={},{}
                for index=1,4 do
                    teams[index]={teamId='T'..index,isPlayer=index==1,power=10,source='GENERATED',
                        members={{characterId='C'..index..'A'},{characterId='C'..index..'B'},{characterId='C'..index..'C'}}}
                    standings[index]={points=5,performance=10,played=1}
                end
                return {schemaVersion=1,phase=phase,tierId='BRONZE',seasonIndex=8,seasonSeed=42,
                    playerTeamIndex=1,currentRound=1,teams=teams,standings=standings,history={},
                    schedule={rounds={{groupA=a,groupB=b}}},
                    playoff={rounds={{groupA=a,groupB=b}},teamIndexes={1,2},scores={['1']=100,['2']=50},currentRound=1},
                    unknownLegacy={keep=true},appliedMatches={receipt='paid-match'},
                    pendingReward={id='unclaimed-reward',amount=99}}
            end
            function applySeason(season)
                if season.phase=='PLAYOFF' then return _LeagueSeasonDomainLogic:ApplyPlayoffMatch(season,100) end
                return _LeagueSeasonDomainLogic:ApplyRegularRound(season,100)
            end
            function encounter(season)
                return _LeagueRivalRosterLogic:ResolveRunMatch({season=season,
                    pendingMatch={active=true,phase=season.phase,roundIndex=1}},'OWNER','LEAGUE')
            end
        ''')

    def test_corrupt_regular_groups_do_not_inject_or_score_duplicate_and_missing_teams(self):
        for first, second in (('1,1', '3,4'), ('1,2', '2,4'), ('1.5,2', '3,4'),
                              ('1,,2', '3,4'), ('1,broken,2', '3,4'), ('2,3', '3,4')):
            with self.subTest(first=first, second=second):
                self.lua.globals().firstGroup, self.lua.globals().secondGroup = first, second
                self.lua.execute("season=makeSeason('REGULAR',firstGroup,secondGroup)")
                before = json.loads(self.lua.eval('_HttpService:JSONEncode(season)'))
                self.lua.execute('''
                    local run=encounter(season)
                    assert(not run.ok,'invalid schedule injected opponents')
                    local result=applySeason(season)
                    assert(not result.ok,'invalid schedule scored a round')
                ''')
                self.assertEqual(before, json.loads(self.lua.eval('_HttpService:JSONEncode(season)')))

    def test_corrupt_playoff_membership_does_not_inject_or_advance(self):
        for first, second in (('1,1', ''), ('2,3', ''), ('1.5,2', ''), ('1,broken,2', ''),
                              ('1,2', '3,4'), ('1,3', '')):
            with self.subTest(first=first, second=second):
                self.lua.globals().firstGroup, self.lua.globals().secondGroup = first, second
                self.lua.execute("season=makeSeason('PLAYOFF',firstGroup,secondGroup)")
                before = json.loads(self.lua.eval('_HttpService:JSONEncode(season)'))
                self.lua.execute('''
                    assert(not encounter(season).ok,'invalid playoff injected opponents')
                    assert(not applySeason(season).ok,'invalid playoff advanced')
                ''')
                self.assertEqual(before, json.loads(self.lua.eval('_HttpService:JSONEncode(season)')))

    def test_valid_frozen_rounds_own_the_membership_after_current_rule_changes(self):
        for phase, first, second in (('REGULAR', '1,2', '3,4'), ('PLAYOFF', '1,2', '')):
            with self.subTest(phase=phase):
                self.lua.globals().phase, self.lua.globals().firstGroup, self.lua.globals().secondGroup = phase, first, second
                self.lua.execute('''
                    season=makeSeason(phase,firstGroup,secondGroup)
                    season=_HttpService:JSONDecode(_HttpService:JSONEncode(season))
                    local run=encounter(season)
                    assert(run.ok and #run.parties==1,run.code)
                    assert(run.parties[1].teamId=='T2')
                    local result=applySeason(season)
                    assert(result.ok and result.playerEntry.teamIndex==1,result.code)
                    if phase=='REGULAR' then
                        for _,row in ipairs(season.standings) do assert(row.played==2) end
                        assert(season.currentRound==2)
                    else assert(season.playoff.currentRound==2 and season.playoff.scores['1']==200) end
                    assert(season.appliedMatches.receipt=='paid-match' and season.pendingReward.amount==99)
                    assert(season.unknownLegacy.keep)
                ''')

    def test_legacy_playoff_without_index_list_keeps_valid_integer_token_semantics(self):
        self.lua.execute('''
            season=makeSeason('PLAYOFF',' 1.0,2 ',nil)
            season.playoff.teamIndexes=nil
            season.playoff.scores={['1']='100',['2']='50',retained='unknown-owned-key'}
            season=_HttpService:JSONDecode(_HttpService:JSONEncode(season))
            local groups=_LeagueScheduleDomainLogic:ResolveSeasonRoundGroups(season,1,'PLAYOFF')
            assert(groups and #groups.playerGroup==2 and #groups.otherGroup==0)
            assert(encounter(season).ok)
            assert(applySeason(season).ok)
            assert(season.playoff.currentRound==2 and season.playoff.scores['1']==200)
            assert(season.appliedMatches.receipt=='paid-match' and season.pendingReward.amount==99)
            assert(season.playoff.scores.retained=='unknown-owned-key')
            local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(season))
            assert(restored.playoff.scores.retained=='unknown-owned-key' and restored.playoff.scores['1']==200)
            assert(restored.appliedMatches.receipt=='paid-match' and restored.pendingReward.amount==99)
        ''')

    def test_playoff_score_overflow_retains_every_total_and_receipt(self):
        self.lua.execute('''
            local season=makeSeason('PLAYOFF','1,2','')
            season.playoff.scores['1']=9007199254740991
            local before=_HttpService:JSONEncode(season)
            local result=applySeason(season)
            assert(not result.ok and result.code=='LEAGUE_PLAYOFF_SCORE_INVALID',tostring(result.code))
            assert(_HttpService:JSONEncode(season)==before,'overflow published partial scores')
        ''')

    def test_legacy_absent_player_index_uses_frozen_player_identity_for_scoring(self):
        self.lua.execute('''
            local season=makeSeason('PLAYOFF','1,2','')
            season.playerTeamIndex=nil
            local rivals=encounter(season)
            assert(rivals.ok and #rivals.parties==1 and rivals.parties[1].teamId=='T2',
                'legacy player was injected as their own AI opponent')
            local result=applySeason(season)
            assert(result.ok and result.playerEntry.teamIndex==1,tostring(result.code))
            assert(season.playoff.scores['1']==200,'legacy player was scored as an AI rival')
            assert(season.playerTeamIndex==nil,'legacy read introduced a stored header')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
