"""League duel revamp (2026-10-23): schedule, standings, placement, timeout and live-season migration.

Authored league/combat methods run against JSON copies of season records. Catalogs,
team generation and season creation are explicit host ports; no Maker or live DB.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

CATALOGS = ROOT / 'RootDesk/MyDesk/Data/Catalogs'


def csv_rows(name):
    with (CATALOGS / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


class LeagueDuelRevamp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('CoreSchemaLogic', 'DeterministicRandomLogic', 'LeagueScheduleDomainLogic',
                     'LeagueSeasonDomainLogic', 'LeaguePromotionDomainLogic', 'LeagueDuelBattleDomainLogic',
                     'LeagueCatalogLogic'):
            cls.h.load_class(name)
        cls.h.load_class('HeadlessCombatLogic', {'ResolveHpRatioTimeoutWinner'})
        cls.h.load_class('LeagueSeasonRewardDomainLogic', {'EnqueueRegularSeasonReward', 'BuildPreview'})
        cls.h.load_class('LeagueApplicationLogic', {'EnsureSeason', 'MigrateLegacySeason'})
        cls.h.load_class('PlayerLeagueComponent', {'ValidateStoredRecord'})
        rules = {row['ruleKey']: int(row['value']) for row in csv_rows('LeagueRuleData') if row['enabled'] == 'true'}
        cls.lua.globals().authoredLeagueRules = cls.lua.table_from(rules)
        cls.lua.execute('''
            realCatalog=_LeagueCatalogLogic
            catalogPort={GetRuleInteger=function(_,key) return assert(authoredLeagueRules[key],key) end,
                GetTier=function(_,id)
                    if id=='MISSING' then return nil end
                    return {tierId=id,promoteDirectRank=2,playoffFromRank=3,playoffToRank=8,playoffPromoteSlots=1,
                        relegateFromRank=11,hasRelegation=true,nextTierId='SILVER',prevTierId='',
                        battleSize=3,roundsToWin=1,revealOpponents=true,dungeonGrade='LOWER'} end}
            _LeagueCatalogLogic=catalogPort
            _PlacementCombatGridLogic={CellCount=56,Columns=8,TeamColumns=4,
                IsReserved=function(_,cell) return cell>=1 and cell<=56 and (cell-1)%8>=4 end}
            _FixedPointMathLogic={BasisPointsFull=function() return 10000 end}
            function makeTeams(count)
                local teams={}
                for index=1,count do
                    teams[index]={teamId=index==1 and 'TEAM_PLAYER' or string.format('TEAM_%02d',index),
                        isPlayer=index==1,source=index==1 and 'PLAYER' or 'GENERATED',power=100,members={}}
                end
                return teams
            end
            _LeagueTeamDomainLogic={BuildSeasonTeams=function(_,request)
                lastTeamRequest=request
                return {ok=true,code='OK',teams=makeTeams(12)} end}
            function duelSeason()
                local created=_LeagueSeasonDomainLogic:CreateDuelSeason({tier=catalogPort:GetTier('BRONZE'),
                    seasonSeed=4242,seasonIndex=3,nowUtcMs=77,anchorPower=900})
                assert(created.ok,created.code)
                return created.season
            end
            function playRound(season,homeWinsFor)
                local round=_LeagueScheduleDomainLogic:ResolveDuelPairs(season,season.currentRound)
                local results={}
                for _,pair in ipairs(round.pairs) do
                    local winner=homeWinsFor(pair) and pair[1] or pair[2]
                    table.insert(results,{homeTeamIndex=pair[1],awayTeamIndex=pair[2],winnerTeamIndex=winner,
                        homeWins=winner==pair[1] and 1 or 0,awayWins=winner==pair[2] and 1 or 0,
                        games={{winnerTeamIndex=winner,homeHpBp=winner==pair[1] and 4000 or 0,
                            awayHpBp=winner==pair[2] and 2500 or 0,endTick=600}}})
                end
                return _LeagueSeasonDomainLogic:ApplyDuelRound(season,results),results
            end
        ''')

    def test_schedule_pairs_every_team_once_per_round_and_each_pair_twice_back_to_back(self):
        rounds = json.loads(self.lua.eval('_HttpService:JSONEncode(duelSeason().schedule.rounds)'))
        self.assertEqual(22, len(rounds))
        meetings = {}
        for index, round_ in enumerate(rounds, start=1):
            self.assertEqual(index, round_['roundIndex'])
            pairs = [tuple(int(x) for x in token.split('-')) for token in round_['pairs'].split(',')]
            teams = [team for pair in pairs for team in pair]
            self.assertEqual(sorted(teams), list(range(1, 13)))
            for pair in pairs:
                self.assertLess(pair[0], pair[1])
                meetings.setdefault(pair, []).append(index)
        self.assertEqual(66, len(meetings))
        for pair, played in meetings.items():
            self.assertEqual(2, len(played), pair)
            self.assertEqual(played[0] + 1, played[1], pair)
            self.assertEqual(1, played[0] % 2, pair)
        again = json.loads(self.lua.eval('_HttpService:JSONEncode(duelSeason().schedule.rounds)'))
        self.assertEqual(rounds, again)

    def test_duel_pairs_reject_malformed_or_incomplete_rounds(self):
        self.lua.execute('season=duelSeason()')
        self.assertEqual(int(self.lua.eval('#_LeagueScheduleDomainLogic:ResolveDuelPairs(season,1).pairs')), 6)
        good = self.lua.eval('season.schedule.rounds[1].pairs')
        first, rest = good.split(',', 1)
        a, b = first.split('-')
        for broken in ('', '1-1,' + rest, '0' + a + '-' + b + ',' + rest, a + '.0-' + b + ',' + rest,
                       rest, good + ',' + first, 'x-y,' + rest, a + '-13,' + rest):
            with self.subTest(broken=broken):
                self.lua.globals().broken = broken
                self.assertIsNone(self.lua.eval('''(function()
                    local copySeason=copy(season); copySeason.schedule.rounds[1].pairs=broken
                    return _LeagueScheduleDomainLogic:ResolveDuelPairs(copySeason,1) end)()'''))

    def test_round_awards_three_zero_and_ranks_by_points_round_diff_then_hp(self):
        self.lua.execute('''
            season=duelSeason()
            applied=playRound(season,function(pair) return true end)
        ''')
        self.assertTrue(self.lua.eval('applied.ok'))
        standings = json.loads(self.lua.eval('_HttpService:JSONEncode(season.standings)'))
        winners = {pair_home for pair_home in range(1, 13)
                   if standings[pair_home - 1]['wins'] == 1}
        for index, row in enumerate(standings, start=1):
            self.assertEqual(1, row['played'])
            self.assertEqual(3 if index in winners else 0, row['points'])
            self.assertEqual(4000 if index in winners else 0, row['performance'])
        self.assertEqual(6, len(winners))
        self.assertEqual(2, int(self.lua.eval('season.currentRound')))
        self.assertEqual(5, int(self.lua.eval('#season.lastMatch.otherResults')))
        ranked = json.loads(self.lua.eval('_HttpService:JSONEncode(_LeagueSeasonDomainLogic:BuildStandings(season))'))
        self.assertTrue(all(row['points'] == 3 for row in ranked[:6]))
        # Equal points, better round difference first, then remaining HP.
        self.lua.execute('''
            local tie=duelSeason()
            tie.standings[2]={points=3,played=1,wins=1,losses=0,roundsFor=2,roundsAgainst=1,performance=9000}
            tie.standings[3]={points=3,played=1,wins=1,losses=0,roundsFor=2,roundsAgainst=0,performance=100}
            tie.standings[4]={points=3,played=1,wins=1,losses=0,roundsFor=2,roundsAgainst=0,performance=200}
            tieRanks=_LeagueSeasonDomainLogic:BuildStandings(tie)
        ''')
        self.assertEqual(['TEAM_04', 'TEAM_03', 'TEAM_02'],
                         [self.lua.eval('tieRanks[%d].teamId' % i) for i in (1, 2, 3)])

    def test_invalid_round_results_change_nothing(self):
        self.lua.execute('''
            season=duelSeason()
            local round=_LeagueScheduleDomainLogic:ResolveDuelPairs(season,1)
            local function result(pair,winner)
                return {homeTeamIndex=pair[1],awayTeamIndex=pair[2],winnerTeamIndex=winner,homeWins=1,awayWins=0,
                    games={{winnerTeamIndex=winner,homeHpBp=1,awayHpBp=0}}}
            end
            local full={}
            for _,pair in ipairs(round.pairs) do table.insert(full,result(pair,pair[1])) end
            missing=copy(full); table.remove(missing)
            duplicated=copy(full); table.insert(duplicated,copy(full[1]))
            foreign=copy(full); foreign[1].winnerTeamIndex=99
            empty=copy(full); empty[1].games={}
        ''')
        for name in ('missing', 'duplicated', 'foreign', 'empty'):
            with self.subTest(name=name):
                before = self.lua.eval('_HttpService:JSONEncode(season)')
                self.assertFalse(self.lua.eval('_LeagueSeasonDomainLogic:ApplyDuelRound(season,%s).ok' % name))
                self.assertEqual(before, self.lua.eval('_HttpService:JSONEncode(season)'))

    def test_season_completes_without_playoff_and_rewards_wait_for_the_end(self):
        self.lua.execute('''
            season=duelSeason()
            data={seasonRewards={schemaVersion=1,lastEnqueuedSeasonIndex=0,outbox={schemaVersion=1}}}
            _LeagueSeasonRewardDomainLogic.EnsureLoaded=function() return true end
            _LeagueSeasonRewardDomainLogic.GetSeasonItems=function() return {count=1,items={gold=10}} end
            midSeason=_LeagueSeasonRewardDomainLogic:EnqueueRegularSeasonReward(data,season)
            for _=1,22 do
                local applied=playRound(season,function(pair) return pair[1]<pair[2] and pair[2]~=1 end)
                assert(applied.ok,applied.code)
            end
            completion=_LeaguePromotionDomainLogic:ResolveCompletionIfDue(season)
            finalReward=_LeagueSeasonRewardDomainLogic:EnqueueRegularSeasonReward(data,season)
        ''')
        self.assertEqual(0, int(self.lua.eval('midSeason')))
        self.assertTrue(self.lua.eval('completion.ok'))
        self.assertEqual('COMPLETE', self.lua.eval('season.phase'))
        self.assertNotEqual('PLAYOFF', self.lua.eval('season.outcome.classification'))
        self.assertEqual(22, int(self.lua.eval('season.standings[1].played')))
        self.assertEqual(1, int(self.lua.eval('finalReward')))
        self.assertFalse(self.lua.eval('_LeagueSeasonDomainLogic:HasRemainingRound(season)'))

    def test_ai_placement_puts_tanks_in_front_and_others_seeded_in_back(self):
        self.lua.execute('''
            _HeadlessCombatLogic.ResolvePartyProfile=function(_,snapshot) return {ownerIndex=snapshot.owner} end
            squad={{owner=2},{owner=1},{owner=3},{owner=1},{owner=2}}
            first=_LeagueDuelBattleDomainLogic:AutoPlaceCells(squad,99)
            second=_LeagueDuelBattleDomainLogic:AutoPlaceCells(squad,99)
            other=_LeagueDuelBattleDomainLogic:AutoPlaceCells(squad,100)
        ''')
        first = [int(self.lua.eval('first[%d]' % i)) for i in range(1, 6)]
        self.assertEqual(first, [int(self.lua.eval('second[%d]' % i)) for i in range(1, 6)])
        self.assertEqual(len(set(first)), 5)
        column = lambda cell: (cell - 1) % 8
        row = lambda cell: (cell - 1) // 8
        self.assertEqual((3, 3), (column(first[1]), row(first[1])))
        self.assertEqual((3, 2), (column(first[3]), row(first[3])))
        for index in (0, 2, 4):
            self.assertIn(column(first[index]), (0, 1, 2))
        self.assertEqual(22, int(self.lua.eval('_LeagueDuelBattleDomainLogic:MirrorCell(19)')))
        self.assertEqual(1, int(self.lua.eval('_LeagueDuelBattleDomainLogic:MirrorCell(8)')))

    def test_timeout_goes_to_higher_hp_share_then_survivors_then_defender(self):
        cases = (
            ('{hp=50,maxHp=100},{hp=0,maxHp=100}', '{hp=90,maxHp=400}', 'PARTY'),
            ('{hp=10,maxHp=100}', '{hp=60,maxHp=500}', 'MONSTER'),
            ('{hp=50,maxHp=100},{hp=50,maxHp=100}', '{hp=100,maxHp=200}', 'PARTY'),
            ('{hp=100,maxHp=200}', '{hp=100,maxHp=200}', 'MONSTER'),
        )
        for party, monster, winner in cases:
            with self.subTest(party=party, monster=monster):
                result = self.lua.eval('''(function()
                    local units={}
                    for _,u in ipairs({%s}) do u.team='PARTY'; table.insert(units,u) end
                    for _,u in ipairs({%s}) do u.team='MONSTER'; table.insert(units,u) end
                    table.insert(units,{team='MONSTER',hp=999,maxHp=999,isSkillObstacle=true})
                    return _HeadlessCombatLogic:ResolveHpRatioTimeoutWinner(units) end)()''' % (party, monster))
                self.assertEqual(winner, result)

    def test_catalog_reads_authored_tier_sizes_and_rejects_bad_values(self):
        self.lua.globals().tierRows = self.lua.table_from(
            [self.lua.table_from(row) for row in csv_rows('LeagueTierData')])
        self.lua.execute('''
            _LeagueCatalogLogic=realCatalog
            function handle(rows) return {GetRowCount=function() return #rows end,
                GetCell=function(_,index,column) return rows[index][column] end} end
            loaded=realCatalog:LoadTiers(handle(tierRows))
            local broken=copy(tierRows); broken[1].battleSize='6'
            tooBig=realCatalog:LoadTiers(handle(broken))
            local missing=copy(tierRows); missing[2].revealOpponents=''
            noReveal=realCatalog:LoadTiers(handle(missing))
            _LeagueCatalogLogic=catalogPort
        ''')
        self.assertTrue(self.lua.eval('loaded.ok'))
        sizes = {self.lua.eval('loaded.tiers[%d].tierId' % i): (
            int(self.lua.eval('loaded.tiers[%d].battleSize' % i)), int(self.lua.eval('loaded.tiers[%d].roundsToWin' % i)),
            self.lua.eval('loaded.tiers[%d].revealOpponents' % i)) for i in range(1, 6)}
        self.assertEqual({'BRONZE': (3, 1, True), 'SILVER': (4, 1, True), 'GOLD': (5, 1, True),
                          'PLATINUM': (5, 1, False), 'DIAMOND': (5, 2, False)}, sizes)
        self.assertFalse(self.lua.eval('tooBig.ok'))
        self.assertFalse(self.lua.eval('noReveal.ok'))
        rules = {row['ruleKey']: int(row['value']) for row in csv_rows('LeagueRuleData')}
        self.assertEqual((3, 0, 1200, 2), (rules['WIN_POINTS'], rules['LOSS_POINTS'], rules['BATTLE_MAX_TICKS'],
                                           rules['DUEL_MATCH_REPEAT']))
        manifest = {row['dataSetName']: row for row in csv_rows('DataSetManifestData')}
        self.assertEqual(len(csv_rows('LeagueRuleData')), int(manifest['LeagueRuleData']['minRows']))
        limits = csv_rows('RequestRateLimitData')
        self.assertEqual(len(limits), int(manifest['RequestRateLimitData']['minRows']))
        names = {row['functionName'] for row in limits}
        self.assertTrue({'RequestStartLeagueDuel', 'RequestRegisterLeagueDuelRoster'} <= names)


class LeagueDuelDiamondAndSettlement(unittest.TestCase):
    """Diamond defence markers hold one formation per game; duel settlements project pair results."""

    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('CoreSchemaLogic')
        cls.h.load_class('LeagueRivalRosterLogic', {'HasDiamondMemberIds', 'NeedsDiamondRegistration', 'DiamondSideSize',
                                                    'DiamondGameCount', 'IsFormation', 'UnionMemberIds', 'IsDiamondDefence'})
        cls.h.load_class('LeagueApplicationLogic', {'RememberDiamondFormation'})
        cls.h.load_class('DiamondLeagueRegistrationLogic', {'BuildPublishedFormations'})
        cls.h.load_class('LeagueSettlementProjectionSupportLogic',
                         {'BuildSettlementView', 'BuildStandingsView', 'BuildEntryView'})
        cls.h.load_class('PlayerLeagueComponent', {'ValidateStoredRecord', 'ValidateStoredRewardChest'})
        cls.lua.execute('''
            _LeagueCatalogLogic={GetTier=function(_,id) return {tierId=id,battleSize=5,roundsToWin=2,promoteDirectRank=2,
                playoffFromRank=0,playoffToRank=0,relegateFromRank=11,hasRelegation=true} end}
            _PlacementCombatGridLogic={CellCount=56,IsReserved=function(_,cell) return (cell-1)%8>=4 end}
            _LeagueSeasonRewardDomainLogic={BuildPreview=function() return {available=false} end}
            _LeagueRewardChestDomainLogic={BuildView=function() return {available=false} end}
            _LeaguePromotionDomainLogic={}
            _RivalSquadGenerationLogic={IsValidCombatRosterOfSize=function(_,c,n) return type(c)=='table' and #c==n end}
            -- One formation per game; memberIds is their distinct union in first-use order.
            function marker(formations)
                return {schemaVersion=1,setupComplete=true,formations=formations,
                    memberIds=formations and _LeagueRivalRosterLogic:UnionMemberIds(formations) or {'a','b','c'}}
            end
            function f(ids,cells) return {memberIds=ids,cells=cells} end
        ''')

    def test_diamond_marker_needs_one_five_member_formation_per_game(self):
        self.lua.execute('''
            ids={'a','b','c','d','e'}
            good=f(ids,{1,2,3,4,9})
            ok=_LeagueRivalRosterLogic:HasDiamondMemberIds(marker({good,f({'a','b','c','d','x'},{1,2,3,4,9}),good}))
            okMembers=marker({good,f({'a','b','c','d','x'},{1,2,3,4,9}),good}).memberIds
            oldThree=_LeagueRivalRosterLogic:HasDiamondMemberIds(marker(nil))
            twoGames=_LeagueRivalRosterLogic:HasDiamondMemberIds(marker({good,good}))
            enemyHalf=_LeagueRivalRosterLogic:HasDiamondMemberIds(marker({good,f(ids,{1,2,3,4,5}),good}))
            sameCell=_LeagueRivalRosterLogic:HasDiamondMemberIds(marker({good,good,f(ids,{1,2,3,4,4})}))
            shortCells=_LeagueRivalRosterLogic:HasDiamondMemberIds(marker({f(ids,{1,2,3,4}),good,good}))
            dupMember=_LeagueRivalRosterLogic:HasDiamondMemberIds(marker({good,f({'a','a','c','d','e'},{1,2,3,4,9}),good}))
            local stale=marker({good,good,good}); stale.memberIds={'a','b','c','d','e','z'}
            staleUnion=_LeagueRivalRosterLogic:HasDiamondMemberIds(stale)
            needsOld=_LeagueRivalRosterLogic:NeedsDiamondRegistration({season={tierId='DIAMOND'},diamondRoster=marker(nil)})
        ''')
        self.assertTrue(self.lua.eval('ok'))
        self.assertEqual(['a', 'b', 'c', 'd', 'e', 'x'], list(self.lua.eval('okMembers').values()))
        for name in ('oldThree', 'twoGames', 'enemyHalf', 'sameCell', 'shortCells', 'dupMember', 'staleUnion'):
            with self.subTest(name=name):
                self.assertFalse(self.lua.eval(name))
        self.assertTrue(self.lua.eval('needsOld'))

    def test_each_diamond_game_remembers_its_formation_for_the_next_series_and_publication(self):
        self.lua.execute('''
            ids={'a','b','c','d','e'}
            local good=f(ids,{1,2,3,4,9})
            working={season={tierId='DIAMOND'},diamondRoster=marker({good,f(ids,{1,2,3,4,9}),f(ids,{1,2,3,4,9})})}
            working.diamondRoster.version=4; working.diamondRoster.publicationPending=false
            _LeagueApplicationLogic:RememberDiamondFormation(working,2,{'a','b','c','d','x'},{9,10,11,12,17})
            afterChange=_HttpService:JSONEncode(working.diamondRoster)
            _LeagueApplicationLogic:RememberDiamondFormation(working,2,{'a','b','c','d','x'},{9,10,11,12,17})
            afterSame=_HttpService:JSONEncode(working.diamondRoster)
            published=_DiamondLeagueRegistrationLogic:BuildPublishedFormations(working.diamondRoster)
            local gold={season={tierId='GOLD'},diamondRoster=marker({good,good,good})}
            local before=_HttpService:JSONEncode(gold)
            _LeagueApplicationLogic:RememberDiamondFormation(gold,1,{'a','b','c','d','x'},{9,10,11,12,17})
            goldUntouched=_HttpService:JSONEncode(gold)==before
        ''')
        marker = json.loads(self.lua.eval('afterChange'))
        self.assertEqual({'memberIds': ['a', 'b', 'c', 'd', 'x'], 'cells': [9, 10, 11, 12, 17]}, marker['formations'][1])
        self.assertEqual(['a', 'b', 'c', 'd', 'e'], marker['formations'][0]['memberIds'])
        self.assertEqual(['a', 'b', 'c', 'd', 'e', 'x'], marker['memberIds'])
        self.assertEqual((5, True), (marker['version'], marker['publicationPending']))
        self.assertEqual(self.lua.eval('afterChange'), self.lua.eval('afterSame'))
        self.assertTrue(self.lua.eval('_LeagueRivalRosterLogic:HasDiamondMemberIds(working.diamondRoster)'))
        self.assertEqual([[1, 2, 3, 4, 5], [1, 2, 3, 4, 6], [1, 2, 3, 4, 5]],
                         [g['slots'] for g in json.loads(self.lua.eval('_HttpService:JSONEncode(published)'))])
        self.assertTrue(self.lua.eval('goldUntouched'))

    def test_published_defence_needs_valid_slots_cells_and_bounded_members(self):
        self.lua.execute('''
            function defence(count,formations)
                local c={} for i=1,count do c[i]={power=1} end
                return {combatants=c,formations=formations}
            end
            local g={slots={1,2,3,4,5},cells={1,9,17,25,33}}
            ok=_LeagueRivalRosterLogic:IsDiamondDefence(defence(6,{g,{slots={1,2,3,4,6},cells={1,9,17,25,33}},g}))
            badSlot=_LeagueRivalRosterLogic:IsDiamondDefence(defence(5,{g,{slots={1,2,3,4,6},cells={1,9,17,25,33}},g}))
            dupSlot=_LeagueRivalRosterLogic:IsDiamondDefence(defence(5,{g,{slots={1,2,3,4,4},cells={1,9,17,25,33}},g}))
            enemyCell=_LeagueRivalRosterLogic:IsDiamondDefence(defence(5,{g,{slots={1,2,3,4,5},cells={1,9,17,25,5}},g}))
            twoGames=_LeagueRivalRosterLogic:IsDiamondDefence(defence(5,{g,g}))
            tooMany=_LeagueRivalRosterLogic:IsDiamondDefence(defence(16,{g,g,g}))
            legacy=_LeagueRivalRosterLogic:IsDiamondDefence(defence(3,nil))
        ''')
        self.assertTrue(self.lua.eval('ok'))
        for name in ('badSlot', 'dupSlot', 'enemyCell', 'twoGames', 'tooMany', 'legacy'):
            with self.subTest(name=name):
                self.assertFalse(self.lua.eval(name))

    def test_stored_marker_cells_must_be_whole_numbers_and_old_markers_still_load(self):
        self.lua.execute('''
            local function record(cells) return {schemaVersion=1,hasSeason=false,
                diamondRoster={schemaVersion=1,memberIds={'a','b','c'},
                    formations=cells and {{memberIds={'a','b','c'},cells=cells}} or nil}} end
            legacy=_PlayerLeagueComponent:ValidateStoredRecord(record(nil))
            good=_PlayerLeagueComponent:ValidateStoredRecord(record({1,2,3}))
            fraction=_PlayerLeagueComponent:ValidateStoredRecord(record({1,2.5,3}))
            text=_PlayerLeagueComponent:ValidateStoredRecord(record({1,'2',3}))
        ''')
        self.assertTrue(self.lua.eval('legacy'))
        self.assertTrue(self.lua.eval('good'))
        self.assertFalse(self.lua.eval('fraction'))
        self.assertFalse(self.lua.eval('text'))

    def test_duel_settlement_view_carries_pair_results_and_standing_transition(self):
        self.lua.execute('''
            local before={{teamIndex=1,teamId='TEAM_PLAYER',isPlayer=true,rank=4,points=6,performance=900,played=3,
                wins=2,losses=1,roundDiff=1},{teamIndex=2,teamId='TEAM_02',rank=1,points=9,performance=1000,played=3,
                wins=3,losses=0,roundDiff=3}}
            local after={{teamIndex=1,teamId='TEAM_PLAYER',isPlayer=true,rank=2,points=9,performance=1300,played=4,
                wins=3,losses=1,roundDiff=2},{teamIndex=2,teamId='TEAM_02',rank=1,points=9,performance=1000,played=4,
                wins=3,losses=1,roundDiff=2}}
            view=_LeagueSettlementProjectionSupportLogic:BuildSettlementView({pendingSettlement={active=true,
                format='DUEL_V1',settlementId='S2:DUEL:R4',seasonIndex=2,tierId='GOLD',phase='DUEL',roundIndex=4,
                won=true,points=3,playerResult={winnerTeamIndex=1,homeWins=1,awayWins=0},otherResults={{winnerTeamIndex=3}},
                beforeStandings=before,afterStandings=after,postSettlementPhase='DUEL'},
                season={teams={{teamId='TEAM_PLAYER',isPlayer=true},{teamId='TEAM_02'}}}},{name='Me',emblemId='E'})
        ''')
        self.assertEqual('DUEL_V1', self.lua.eval('view.format'))
        self.assertTrue(self.lua.eval('view.duel.won'))
        self.assertEqual(3, self.lua.eval('view.duel.points'))
        self.assertEqual(1, self.lua.eval('#view.duel.otherResults'))
        self.assertTrue(self.lua.eval('view.standingsTransition.available'))
        self.assertEqual(3, self.lua.eval('view.playerSummary.gainedPoints'))
        self.assertEqual(2, self.lua.eval('view.playerSummary.rankDelta'))
        self.assertEqual(3, self.lua.eval('view.afterStandings[1].wins'))
        self.assertEqual(2, self.lua.eval('view.afterStandings[1].roundDiff'))
        self.assertEqual('PLAYER', self.lua.eval('view.transitionRows[1].matchGroup'))
        self.assertEqual(3, self.lua.eval('view.transitionRows[1].gainedPoints'))
        self.assertEqual('OTHER', self.lua.eval('view.transitionRows[2].matchGroup'))


class LeagueDuelLiveGhostRosters(unittest.TestCase):
    """Diamond duel seasons keep user teams by reference and read the owners' current rosters per game."""

    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('CoreSchemaLogic', 'DeterministicRandomLogic', 'LeagueDuelBattleDomainLogic'):
            cls.h.load_class(name)
        cls.h.load_class('LeagueTeamDomainLogic', {'BuildRivalTeam', 'BuildGhostRoster', 'SumRosterPower', 'BuildTeamId',
                                                   'DerivedSeed', 'FixStandInCells'})
        cls.h.load_class('LeagueRivalRosterLogic', {'DiamondSideSize', 'DiamondGameCount', 'IsFormation', 'IsDiamondDefence'})
        cls.h.load_class('DiamondLeagueRosterStorageLogic', {'ReadLiveRosters', 'IsUsableRoster', 'Query'})
        cls.h.load_class('LeagueProjectionSupportLogic', {'BuildRivalRosters'})
        cls.lua.execute('''
            nowMs=1000000
            _UtcSchedulePolicyLogic={NowUtcMs=function() return nowMs end}
            _LeagueCatalogLogic={GetRuleInteger=function(_,key)
                if key=='DUEL_GHOST_CACHE_SECONDS' then return 600 end
                if key=='RIVAL_ROSTER_VIEW_LIMIT' then return 20 end
                error(key) end,
                GetTier=function(_,id) return {tierId=id,battleSize=5,roundsToWin=2} end}
            _LeagueSeasonDomainLogic={BuildStandings=function() return {} end}
            _PlacementCombatGridLogic={CellCount=56,Columns=8,TeamColumns=4,
                IsReserved=function(_,cell) return (cell-1)%8>=4 end}
            durable=true
            _SharedEndgameStorageLogic={IsDurableRelease=function() return durable end}
            reads={}; failRead=false; stored={}
            _SharedStorageBatchLogic={ReadGlobal=function(_,name,keys)
                table.insert(reads,{name=name,keys=copy(keys)})
                if failRead then return {code=1000004} end
                local items={}
                for _,key in ipairs(keys) do
                    table.insert(items,{KeyInfo={Key=key},Value=stored[key] and _HttpService:JSONEncode(stored[key]) or nil})
                end
                return {code=0,pages={IsLastPage=true,GetCurrentPageDatas=function() return items end}}
            end}
            _RivalSquadGenerationLogic={
                IsValidCombatRosterOfSize=function(_,c,n) return type(c)=='table' and #c==n end,
                IsForeignSnapshot=function(_,g,owner) return g.publicOwnerId~=nil and g.publicOwnerId~=owner end,
                BuildSquadOfSize=function(_,ref,anchor,seed,prefix,n)
                    local c={} for i=1,n do c[i]={characterId=prefix..':'..i,power=50,compactAi=true} end
                    return {ok=true,combatants=c} end,
                CompactRoster=function(_,c) return c end,
                ExpandMember=function(_,m) return copy(m) end}
            _HeadlessCombatLogic={ResolvePartyProfile=function() return {ownerIndex=2} end}
            _LeagueProjectionSupportLogic.BuildMemberView=function(_,m) return {characterId=m.characterId} end
            -- Six distinct members; game 2 swaps member 5 for member 6 and moves everyone one row down.
            function ghost(owner,power)
                local c={} for i=1,6 do c[i]={power=power,stats={str=1}} end
                return {publicOwnerId=owner,snapshotId='snapshot:diamond:'..owner,active=true,leagueTierId='DIAMOND',
                    combatants=c,expeditionName='Real '..owner,emblemId='E',
                    formations={{slots={1,2,3,4,5},cells={1,9,17,25,33}},{slots={1,2,3,4,6},cells={2,10,18,26,34}},
                        {slots={1,2,3,4,5},cells={1,9,17,25,33}}}}
            end
            function team(owner)
                return _LeagueTeamDomainLogic:BuildRivalTeam({tier={opponentSource='USER_GHOST'},rosterSize=5,
                    seasonSeed=7,ghosts={ghost(owner,300)},ownerId='SELF',liveGhosts=true,anchorPower=900,
                    growthReference={}},1,'N1','E1')
            end
        ''')

    def reset(self):
        self.lua.execute('reads={}; failRead=false; stored={}; durable=true; nowMs=1000000; '
                         '_DiamondLeagueRosterStorageLogic.LiveCache={}')

    def test_season_stores_reference_and_stand_in_not_the_user_loadout(self):
        self.reset()
        built = json.loads(self.lua.eval('_HttpService:JSONEncode(team("U1"))'))
        self.assertEqual('USER_GHOST', built['source'])
        self.assertEqual('snapshot:diamond:U1', built['snapshotId'])
        self.assertEqual(1500, built['power'])
        self.assertEqual('Real U1', built['displayName'])
        self.assertEqual(5, len(built['members']))
        self.assertTrue(all(m['characterId'].startswith('generated:league:') for m in built['members']))
        # The stand-in fights in one stored formation all season.
        cells = [m['registeredCell'] for m in built['members']]
        self.assertEqual(5, len(set(cells)))
        self.assertTrue(all((c - 1) % 8 < 4 for c in cells))
        noFormations = json.loads(self.lua.eval('''_HttpService:JSONEncode((function()
            local g=ghost('U3',300); g.formations=nil
            return _LeagueTeamDomainLogic:BuildRivalTeam({tier={opponentSource='USER_GHOST'},rosterSize=5,seasonSeed=7,
                ghosts={g},ownerId='SELF',liveGhosts=true,anchorPower=900,growthReference={}},1,'N1','E1') end)())'''))
        self.assertEqual('GENERATED', noFormations['source'])
        # A Diamond team with no usable user is an AI side too and keeps fixed cells; other tiers stay auto placed.
        self.assertEqual(5, len({m.get('registeredCell') for m in noFormations['members']} - {None}))
        lower = json.loads(self.lua.eval('''_HttpService:JSONEncode(_LeagueTeamDomainLogic:BuildRivalTeam(
            {tier={opponentSource='GENERATED'},rosterSize=5,seasonSeed=7,ghosts={},ownerId='SELF',liveGhosts=true,
             anchorPower=900,growthReference={}},1,'N1','E1'))'''))
        self.assertTrue(all(m.get('registeredCell') is None for m in lower['members']))
        legacy = json.loads(self.lua.eval('''_HttpService:JSONEncode((function()
            local g=ghost('U2',300); g.formations=nil; table.remove(g.combatants)
            return _LeagueTeamDomainLogic:BuildRivalTeam({tier={opponentSource='USER_GHOST'},rosterSize=5,seasonSeed=7,
                ghosts={g},ownerId='SELF',anchorPower=900,growthReference={}},1,'N1','E1') end)())'''))
        self.assertNotIn('snapshotId', legacy)
        self.assertTrue(all(m['characterId'].startswith('ghost:U2:') for m in legacy['members']))

    def test_games_use_the_current_roster_and_fall_back_only_when_it_is_gone(self):
        self.reset()
        self.lua.execute('''
            season={battleSize=5,teams={{teamId='TEAM_PLAYER',isPlayer=true,members={}},team('U1'),team('U2'),team('U3')}}
            season.teams[3].teamId='TEAM_03'; season.teams[4].teamId='TEAM_04'
            stored['snapshot:diamond:U1']=ghost('U1',400)
            local demoted=ghost('U2',400); demoted.active=false; demoted.leagueTierId=''
            stored['snapshot:diamond:U2']=demoted
            resolved=_LeagueDuelBattleDomainLogic:ResolveLiveTeams(season,{2,3,4},'')
        ''')
        result = json.loads(self.lua.eval('_HttpService:JSONEncode(resolved)'))
        self.assertTrue(result['ok'])
        self.assertEqual((1, 2), (result['live'], result['standIn']))
        teams = result['teams']
        teams = {str(k): v for k, v in (teams.items() if isinstance(teams, dict) else enumerate(teams, start=1))}
        self.assertIn('liveDefence', teams['2'])
        games = json.loads(self.lua.eval(
            "_HttpService:JSONEncode({_LeagueDuelBattleDomainLogic:GameTeam(resolved.teams[2],1,5),"
            "_LeagueDuelBattleDomainLogic:GameTeam(resolved.teams[2],2,5),_LeagueDuelBattleDomainLogic:GameTeam(resolved.teams[3],2,5)})"))
        self.assertEqual(['ghost:U1:S%d' % i for i in range(1, 6)], [m['characterId'] for m in games[0]['members']])
        self.assertEqual([1, 9, 17, 25, 33], [m['registeredCell'] for m in games[0]['members']])
        self.assertEqual(['ghost:U1:S%d' % i for i in (1, 2, 3, 4, 6)], [m['characterId'] for m in games[1]['members']])
        self.assertEqual([2, 10, 18, 26, 34], [m['registeredCell'] for m in games[1]['members']])
        self.assertNotIn('liveDefence', games[0])
        self.assertTrue(all(m['characterId'].startswith('generated:') for m in games[2]['members']))
        for index in ('3', '4'):
            self.assertTrue(all(m['characterId'].startswith('generated:') for m in teams[index]['members']))
        # The stored season is never rewritten by a read.
        self.assertTrue(self.lua.eval("season.teams[2].members[1].characterId:sub(1,10)=='generated:'"))
        self.assertEqual(1, int(self.lua.eval('#reads')))
        # A record now owned by someone else is not this team's roster.
        self.lua.execute("_DiamondLeagueRosterStorageLogic.LiveCache={}; local other=ghost('U9',400); "
                         "other.snapshotId='snapshot:diamond:U3'; stored['snapshot:diamond:U3']=other")
        swapped = self.lua.eval("_LeagueDuelBattleDomainLogic:ResolveLiveTeams(season,{4},'')")
        self.assertEqual((0, 1), (swapped.live, swapped.standIn))

    def test_cache_reuses_reads_within_ttl_and_a_failed_read_fails_the_game(self):
        self.reset()
        self.lua.execute('''
            season={battleSize=5,teams={{isPlayer=true,members={}},team('U1'),team('U2')}}
            stored['snapshot:diamond:U1']=ghost('U1',400)
            first=_LeagueDuelBattleDomainLogic:ResolveLiveTeams(season,{2,3},'')
            second=_LeagueDuelBattleDomainLogic:ResolveLiveTeams(season,{2,3},'')
        ''')
        self.assertEqual(1, int(self.lua.eval('#reads')))
        self.assertEqual(2, int(self.lua.eval('#reads[1].keys')))
        self.assertEqual(0, int(self.lua.eval('second.read')))
        self.assertEqual((1, 1), (int(self.lua.eval('second.live')), int(self.lua.eval('second.standIn'))))
        self.lua.execute("nowMs=nowMs+601000; failRead=true; third=_LeagueDuelBattleDomainLogic:ResolveLiveTeams(season,{2},'')")
        self.assertFalse(self.lua.eval('third.ok'))
        self.assertEqual('LEAGUE_RIVAL_READ_FAILED', self.lua.eval('third.code'))
        self.lua.execute("failRead=false; fourth=_LeagueDuelBattleDomainLogic:ResolveLiveTeams(season,{2},'')")
        self.assertEqual((3, 1), (int(self.lua.eval('#reads')), int(self.lua.eval('fourth.live'))))

    def test_hidden_board_previews_the_live_side_of_this_game_and_skips_a_failed_read(self):
        # 2026-10-23: a hidden tier's board carries the opponent so it can step out on "3" without the reply.
        self.reset()
        self.h.load_class('LeagueApplicationLogic', {'BuildDuelBoard'})
        self.lua.execute('''
            _LeagueSeasonDomainLogic.IsDuelSeason=function() return true end
            _LeagueScheduleDomainLogic={ResolveDuelPairs=function() return {opponentTeamIndex=2,playerTeamIndex=1,pairs={}} end}
            _LeagueProjectionSupportLogic.BuildDuelSeriesView=function() return {gameIndex=2} end
            _LeagueProjectionSupportLogic.BuildDuelPreparationReplay=function(_,cues,dungeonId)
                return {preparation=true,leagueDuel=true,dungeonId=dungeonId,cues=cues} end
            _LeagueDuelBattleDomainLogic.BackdropDungeonId=function() return 'DUN_X' end
            _LeagueCatalogLogic.GetRuleInteger=(function(base) return function(self,key)
                if key=='DUEL_COUNTDOWN_SECONDS' then return 3 end
                if key=='BATTLE_MAX_TICKS' then return 1200 end
                return base(self,key) end end)(_LeagueCatalogLogic.GetRuleInteger)
            _CombatRuntimeCatalogLogic={GetInteger=function(_,key) return key=='STEP_MS' and 50 or 1000 end}
            _ManualExplorationEncounterDomainLogic={BuildRivalCombatEncounter=function(_,members)
                local monsters={} for i,m in ipairs(members) do monsters[i]={unitId='E'..i,characterId=m.characterId} end
                return {monsters=monsters} end}
            _HeadlessCombatLogic.SimRuleVersion='v'
            _HeadlessCombatLogic.InitializeBattleState=function(_,party,encounter) return {units=encounter.monsters,cues={}} end
            _HeadlessCombatLogic.EmitBattleSpawnCues=function(_,units,cues)
                for _,u in ipairs(units) do table.insert(cues,{type='SPAWN',team='MONSTER',unitId=u.unitId,
                    characterId=u.characterId,cell=u.placementCell}) end end
            season={tierId='DIAMOND',phase='DUEL',currentRound=1,battleSize=5,revealOpponents=false,seasonSeed=7,
                teams={{teamId='TEAM_PLAYER',isPlayer=true,members={}},team('U1')}}
            season.teams[2].teamId='TEAM_02'
            stored['snapshot:diamond:U1']=ghost('U1',400)
            board=_LeagueApplicationLogic:BuildDuelBoard(season,'TOP',nil)
        ''')
        board = json.loads(self.lua.eval('_HttpService:JSONEncode(board)'))
        self.assertFalse(board['revealed'])
        self.assertEqual(2, board['gameIndex'])
        cues = board['replay']['cues']
        # Game 2 of the live defence: member 6 in, everyone one row down, mirrored onto the enemy half.
        self.assertEqual(['ghost:U1:S%d' % i for i in (1, 2, 3, 4, 6)], [c['characterId'] for c in cues])
        mirror = [int(self.lua.eval('_LeagueDuelBattleDomainLogic:MirrorCell(%d)' % c)) for c in (2, 10, 18, 26, 34)]
        self.assertEqual(mirror, [c['cell'] for c in cues])
        self.assertEqual(1, int(self.lua.eval('#reads')))
        # The battle reads the same cached side; a failed read sends the board without a preview.
        self.lua.execute("_DiamondLeagueRosterStorageLogic.LiveCache={}; failRead=true; "
                         "failed=_LeagueApplicationLogic:BuildDuelBoard(season,'TOP',nil)")
        self.assertTrue(self.lua.eval('failed ~= nil and failed.replay == nil and failed.battleSize == 5'))

    def test_maker_mode_reads_the_in_memory_registry_and_scouting_hides_stand_ins(self):
        self.reset()
        self.lua.execute('''
            durable=false
            _DiamondLeagueRosterStorageLogic.MakerRosters={['snapshot:diamond:U1']=ghost('U1',400)}
            season={battleSize=5,teams={{isPlayer=true,members={}},team('U1'),
                {teamId='TEAM_03',source='GENERATED',members={{characterId='g1'}}}}}
            maker=_LeagueDuelBattleDomainLogic:ResolveLiveTeams(season,{2},'')
            rosters=_LeagueProjectionSupportLogic:BuildRivalRosters(season)
        ''')
        self.assertEqual(0, int(self.lua.eval('#reads')))
        self.assertEqual(1, int(self.lua.eval('maker.live')))
        self.assertEqual('ghost:U1:S6', self.lua.eval(
            '_LeagueDuelBattleDomainLogic:GameTeam(maker.teams[2],2,5).members[5].characterId'))
        rosters = json.loads(self.lua.eval('_HttpService:JSONEncode(rosters)'))
        self.assertEqual([True, False], [r['liveRoster'] for r in rosters])
        self.assertEqual([0, 1], [len(r['members']) for r in rosters])


class LeagueLiveSeasonMigration(unittest.TestCase):
    """Pre-revamp seasons keep tier, tickets and unclaimed rewards; the archive keeps the original once."""

    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ('CoreSchemaLogic', 'LeagueSeasonDomainLogic'):
            cls.h.load_class(name)
        cls.h.load_class('LeagueApplicationLogic', {'EnsureSeason', 'MigrateLegacySeason'})
        cls.h.load_class('PlayerLeagueComponent', {'ValidateStoredRecord', 'ValidateStoredRewardChest'})
        cls.lua.execute('''
            _LeagueCatalogLogic={GetTier=function(_,id) if id=='GONE' then return nil end return {tierId=id} end}
            created={}
            _LeagueApplicationLogic.CreateNextSeason=function(self,owner,domains,data,tierId,seasonIndex,now)
                if failCreate then return {ok=false,code='LEAGUE_TEAM_ROSTER_INVALID'} end
                table.insert(created,{tierId=tierId,seasonIndex=seasonIndex})
                local season={schemaVersion=1,format='DUEL_V1',phase='DUEL',tierId=tierId,seasonIndex=seasonIndex,
                    teams={},standings={},schedule={rounds={}}}
                data.season=season; data.hasSeason=true
                return {ok=true,code='OK',season=season,mutated=true}
            end
            _LeagueSeasonRewardDomainLogic={EnqueueRegularSeasonReward=function(_,data,season)
                if refuseReward then return 0 end
                data.seasonRewards.lastEnqueuedSeasonIndex=season.seasonIndex
                data.seasonRewards.outbox['S'..season.seasonIndex..':SEASON']={operationId='regular-'..season.seasonIndex}
                return 1 end}
            league={HasPendingSettlement=function(_,data)
                return data.pendingSettlement~=nil and data.pendingSettlement.active==true end}
            domains={league=league}
            function legacy(phase)
                return {schemaVersion=1,dataVersion=41,hasSeason=true,
                    season={schemaVersion=1,tierId='GOLD',seasonIndex=4,seasonSeed=7,phase=phase,currentRound=17,
                        teams={{teamId='TEAM_PLAYER',isPlayer=true,members={}},
                            {teamId='TEAM_02',displayName='Rival',power=900,members={{templateId='t',power=300},{templateId='u',power=300}}}},
                        standings={{points=88,performance=1}},
                        schedule={rounds={{groupA='1,2',groupB='3,4'}}},history={{roundIndex=16}},
                        playoff=phase=='PLAYOFF' and {rounds={{groupA='1,2'}},currentRound=1} or nil},
                    ticket={schemaVersion=1,balance=17,grantCycleId='2026-10-23',rechargeCycleId='2026-10-23',rechargeCount=2},
                    pendingMatch={active=false},pendingSettlement={active=false},
                    lastAcknowledgedSettlementId='S4:REGULAR:R16',
                    seasonRewards={schemaVersion=1,lastEnqueuedSeasonIndex=3,
                        outbox={schemaVersion=1,['S3:SEASON']={operationId='league-season:GOLD:S3:1',items={gold=5}}}},
                    seasonHistory={schemaVersion=1,S3={seasonIndex=3,tierId='SILVER',rank=1,classification='PROMOTED_DIRECT'}},
                    leagueMilestones={schemaVersion=1,highestTierOrder=3},
                    diamondRoster={schemaVersion=1,setupComplete=true,memberIds={'a','b','c'}}}
            end
        ''')

    def migrate(self, setup):
        self.lua.execute('created={}; failCreate=false; refuseReward=false')
        self.lua.execute(setup)
        self.lua.execute('original=_HttpService:JSONEncode(data.season); before=_HttpService:JSONEncode(data)')
        return self.lua.eval('_LeagueApplicationLogic:EnsureSeason({},domains,data,1234)')

    def test_open_regular_season_restarts_with_tier_tickets_rewards_and_history_kept(self):
        result = self.migrate('data=legacy("REGULAR")')
        self.assertTrue(result.ok)
        self.assertTrue(result.mutated)
        after = json.loads(self.lua.eval('_HttpService:JSONEncode(data)'))
        before = json.loads(self.lua.eval('before'))
        self.assertEqual({'tierId': 'GOLD', 'seasonIndex': 5}, json.loads(self.lua.eval('_HttpService:JSONEncode(created[1])')))
        self.assertEqual('DUEL_V1', after['season']['format'])
        for kept in ('ticket', 'seasonRewards', 'seasonHistory', 'leagueMilestones', 'pendingSettlement',
                     'lastAcknowledgedSettlementId', 'diamondRoster', 'dataVersion'):
            self.assertEqual(before[kept], after[kept], kept)
        # Everything but rival roster bodies is archived; members are dropped on purpose (save budget).
        original = json.loads(self.lua.eval('original'))
        archived = after['legacySeasonArchive']['season']
        self.assertTrue(archived.pop('membersOmitted'))
        self.assertEqual([2 if t['teamId'] == 'TEAM_02' else 0 for t in archived['teams']],
                         [t.pop('memberCount') for t in archived['teams']])
        for team in original['teams']:
            team.pop('members', None)
        self.assertEqual(original, archived)
        self.assertEqual(1, after['legacySeasonArchive']['schemaVersion'])
        self.assertTrue(self.lua.eval('_PlayerLeagueComponent:ValidateStoredRecord(data)'))

    def test_open_legacy_settlement_or_entry_defers_migration_untouched(self):
        for setup in ('data=legacy("REGULAR"); data.pendingSettlement={active=true,settlementId="S4:REGULAR:R17",'
                      'rewardChest={grantOperationId="chest-1",slots={{itemId="gold",amount=3}}}}',
                      'data=legacy("REGULAR"); data.pendingMatch={active=true,clientActionId="entry-1",ticketSpent=true}'):
            with self.subTest(setup=setup):
                result = self.migrate(setup)
                self.assertTrue(result.ok)
                self.assertEqual('LEGACY_PENDING', result.code)
                self.assertFalse(result.mutated)
                self.assertEqual(self.lua.eval('before'), self.lua.eval('_HttpService:JSONEncode(data)'))
                self.assertEqual(0, int(self.lua.eval('#created')))

    def test_playoff_season_queues_its_regular_reward_before_restarting(self):
        result = self.migrate('data=legacy("PLAYOFF")')
        self.assertTrue(result.ok)
        self.assertEqual('regular-4', self.lua.eval('data.seasonRewards.outbox["S4:SEASON"].operationId'))
        self.assertEqual('league-season:GOLD:S3:1', self.lua.eval('data.seasonRewards.outbox["S3:SEASON"].operationId'))
        result = self.migrate('data=legacy("PLAYOFF"); refuseReward=true')
        self.assertFalse(result.ok)
        self.assertEqual('LEAGUE_SEASON_REWARD_PENDING', result.code)
        self.assertEqual(0, int(self.lua.eval('#created')))

    def test_failures_keep_the_record_and_reruns_keep_the_first_archive(self):
        for setup, code in (('data=legacy("REGULAR"); data.season.tierId="GONE"', 'LEAGUE_TIER_MISSING'),
                            ('data=legacy("REGULAR"); data.season.seasonIndex=1.5', 'LEAGUE_SEASON_INDEX_INVALID'),
                            ('data=legacy("REGULAR"); failCreate=true', 'LEAGUE_TEAM_ROSTER_INVALID')):
            with self.subTest(code=code):
                result = self.migrate(setup)
                self.assertFalse(result.ok)
                self.assertEqual(code, result.code)
                self.assertEqual(self.lua.eval('before'), self.lua.eval('_HttpService:JSONEncode(data)'))
        self.migrate('data=legacy("REGULAR"); data.legacySeasonArchive={schemaVersion=1,season={seasonIndex=2,tierId="SILVER"}}')
        self.assertEqual(2, int(self.lua.eval('data.legacySeasonArchive.season.seasonIndex')))
        self.assertFalse(self.lua.eval('_PlayerLeagueComponent:ValidateStoredRecord({schemaVersion=1,'
                                       'legacySeasonArchive={schemaVersion=1}})'))
        self.assertFalse(self.lua.eval('_PlayerLeagueComponent:ValidateStoredRecord({schemaVersion=1,'
                                       'legacySeasonArchive={schemaVersion=2,season={}}})'))


if __name__ == '__main__':
    unittest.main()
