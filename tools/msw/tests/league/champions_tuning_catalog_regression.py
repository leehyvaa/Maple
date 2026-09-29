"""Authored tournament rules, procedural rosters and fail-closed prep policy."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

EXPECTED = {
    'PROCEDURAL_MEMBER_DEFAULT_HP': 100, 'PROCEDURAL_MEMBER_DEFAULT_OFFENSE': 10,
    'PROCEDURAL_MEMBER_DEFAULT_DEFENSE': 10, 'PROCEDURAL_MEMBER_DEFAULT_POWER': 50,
    'PROCEDURAL_EMPTY_HP': 1000, 'PROCEDURAL_EMPTY_OFFENSE': 100,
    'PROCEDURAL_EMPTY_DEFENSE': 40, 'PROCEDURAL_EMPTY_POWER': 500,
    'PROCEDURAL_BASE_STAT_MIN': 5, 'PROCEDURAL_POWER_STAT_DIVISOR': 10,
    'PROCEDURAL_DEFENSE_POWER_BP': 800, 'PROCEDURAL_PRIMARY_STAT_BP': 15000,
    'PROCEDURAL_SECONDARY_STAT_BP': 8000, 'PROCEDURAL_WARRIOR_VIT_BP': 13000,
    'COMPLETED_MATCH_KEEP_COUNT': 20, 'REPLAY_BUNDLE_KEEP_COUNT': 20,
    'STRATEGY_SCORE_MULTIPLIER_DEFAULT': 100, 'STRATEGY_SCORE_MULTIPLIER_BOSS': 120,
    'STRATEGY_SCORE_MULTIPLIER_FAST': 110, 'STRATEGY_SCORE_MULTIPLIER_TREASURE': 130,
    'BOSS_STRATEGY_WIN_MODULUS': 3, 'OTHER_STRATEGY_WIN_MODULUS': 7,
}


class ChampionsTuningCatalogRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/ChampionsRuleData.csv').open(encoding='utf-8-sig', newline='') as stream:
            self.rows = list(csv.DictReader(stream))
        data = self.lua.table_from({
            'GetRowCount': lambda _: len(self.rows),
            'GetCell': lambda _, index, key: self.rows[int(index) - 1].get(key, ''),
        })
        self.lua.globals()._DataService = self.lua.table_from({'GetTable': lambda _, name: data})
        # Manifest cardinality is covered separately; this fixture exercises rule publication.
        self.lua.execute('_DataSetManifestCatalogLogic={HasDeclaredRows=function() return true end}')
        for name in ('MasterDataValueLogic', 'ChampionsLeagueCatalogLogic', 'ChampionsLeaguePolicyLogic',
                     'ChampionsMatchRosterDomainLogic', 'ChampionsMatchDomainLogic'):
            self.h.load_class(name)
        self.catalog = self.lua.globals()._ChampionsLeagueCatalogLogic
        rules = self.catalog.LoadRules(self.catalog)
        self.assertIsNotNone(rules)
        self.catalog.RulesByKey = rules
        self.catalog.CatalogReady = True

    def test_values_and_required_rule_rejection(self):
        authored = self.rows
        for key, value in EXPECTED.items():
            with self.subTest(key=key):
                self.assertEqual(self.catalog.GetRuleInteger(self.catalog, key), value)
                self.rows = [row for row in authored if row['ruleKey'] != key]
                self.assertIsNone(self.catalog.LoadRules(self.catalog))
        self.rows = [dict(row, value='0') if row['ruleKey'] == 'PROCEDURAL_POWER_STAT_DIVISOR' else row for row in authored]
        self.assertIsNone(self.catalog.LoadRules(self.catalog))

    def test_empty_population_and_role_stats_preserve_original_roster(self):
        self.lua.execute('''
            local domain=_ChampionsMatchRosterDomainLogic
            local profile=domain:ComputeProceduralAverages({registrations={}},'A','PRELIMINARY',{})
            assert(profile.avgMaxHp==1000 and profile.avgAttack==100 and profile.avgDefense==40 and profile.avgPower==500)
            local roster=domain:GenerateProceduralRoster({},'A','PRELIMINARY',{ownerToken='AI',proceduralProfile=profile})
            assert(#roster==9 and roster[1].maxHp==1000 and roster[1].defense==40)
            assert(roster[1].stats.str==75 and roster[1].stats.agi==40 and roster[1].stats.vit==65)
            assert(roster[2].stats.int==75 and roster[2].stats.vit==50)
            local partial=domain:ComputeProceduralAverages({registrations={A={league='A',roster={{maxHp=200,attack=30},{}}}}},'A','PRELIMINARY',{})
            assert(partial.avgMaxHp==150 and partial.avgAttack==20 and partial.avgPower==50)
        ''')

    def test_strategy_scores_and_retention_keep_original_behavior(self):
        self.lua.execute('''
            _ChampionsSimulationDomainLogic={ComputeFairPower=function() return 100 end}
            _ChampionsLeagueCatalogLogic.GetScoreRule=function() return {coefficient=0} end
            for strategy,expected in pairs({DEFAULT=100,BOSS=120,FAST=110,TREASURE=130,TREASURE_HUNTER=125}) do
                local result=_ChampionsMatchDomainLogic:ScoreParty({teamId='T',strategyId=strategy,huntToken=''}, {matchId='M'},1,{})
                assert(result.score==expected,strategy..':'..tostring(result.score))
            end
            local season={matches={}}
            for i=1,22 do season.matches[tostring(i)]={matchId=tostring(i),status='RESOLVED',createdAtUtcMs=i} end
            assert(_ChampionsMatchDomainLogic:PruneCompletedMatches(season,nil).changed)
            assert(season.matches['1']==nil and season.matches['2']==nil and season.matches['3']~=nil)
        ''')

    def test_missing_prep_rule_cannot_mutate_match_or_allocate_identity(self):
        self.lua.execute('''
            _ChampionsLeagueCatalogLogic.RulesByKey.ROUND_PREP_MS=nil
            local domain=_ChampionsMatchDomainLogic
            local season={matches={},matchSequence=0}
            local players={{isAi=true,ownerToken='unchanged'}}
            assert(domain:CreateMatch(season,'A','PRELIMINARY',players,1000)==nil)
            assert(season.matchSequence==0 and next(season.matches)==nil and players[1].ownerToken=='unchanged')
            local match={roundIndex=1,status='PREP'}
            local result=domain:ApplyRound(season,match,{ok=true,shared={}},'',false)
            assert(not result.ok and result.code=='CHAMPIONS_RULE_DATA_INVALID' and match.roundIndex==1)
            result=domain:CollectExpiredRoundPreps(season,100000)
            assert(not result.ok and not result.changed and #result.resolvable==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
