"""Failed league settlement must retain the entry and every pre-settlement fact."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/league'))
import league_round_membership_regression as MEMBERSHIP


class LeagueSettlementTransition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        MEMBERSHIP.LeagueRoundMembership.setUpClass()
        cls.h, cls.lua = MEMBERSHIP.LeagueRoundMembership.h, MEMBERSHIP.LeagueRoundMembership.lua
        cls.h.load_class('PlayerLeagueComponent')
        cls.h.load_class('LeagueTicketPolicyLogic')
        cls.h.load_class('LeagueApplicationSupportLogic', {'Failure', 'ApplyMatchSettlement', 'ResolveProgressMode'})

    def setUp(self):
        MEMBERSHIP.LeagueRoundMembership().setUp()
        self.lua.execute('''
            local existingRule=_LeagueCatalogLogic.GetRuleInteger
            _LeagueCatalogLogic.GetRuleInteger=function(self,key)
                local scoreRules={SCORE_ESCAPE_BASE=100,SCORE_FAILED_BASE=10,SCORE_RESOURCE_COEFFICIENT=1,
                    SCORE_RIVAL_DEFEAT_COEFFICIENT=1,SCORE_BOSS_BONUS=10,TICKET_HOLD_MAX=20,TICKET_MAX=10,
                    TICKET_RECHARGE_COST=30,TICKET_RECHARGE_AMOUNT=5,TICKET_RECHARGE_DAILY_LIMIT=3,
                    TICKET_DAILY_GRANT=1}
                return scoreRules[key] or existingRule(self,key)
            end
            _LeagueRewardChestDomainLogic={Roll=function() return {schemaVersion=1,
                grantOperationId='earned-chest',pickedSlot=0,slots={{slot=1,itemId='gold',amount=10}}} end}
            completionFails=false
            _LeaguePromotionDomainLogic={ResolveCompletionIfDue=function()
                return completionFails and {ok=false,code='LEAGUE_PLAYOFF_RULE_INVALID'}
                    or {ok=true,code='IN_PROGRESS'}
            end}
            _LeagueProjectionSupportLogic.BuildLeagueView=function() return {} end
            _LeagueApplicationSupportLogic.ResolveProfile=function() return {} end
            _UtcSchedulePolicyLogic.NowUtcMs=function() return 1000 end
            stores=0
            _PersistenceHooksLogic.MarkDomainDirty=function() stores=stores+1 end
            league=setmetatable({CachedJson='',_T={},Entity={}}, {__index=_PlayerLeagueComponent})
            local season=makeSeason('REGULAR','1,2','3,4')
            local data={schemaVersion=1,dataVersion=1,hasSeason=true,season=season,
                ticket={balance=4,rechargeCount=0,grantCycleId='',rechargeCycleId=''},
                pendingMatch={active=true,phase='REGULAR',roundIndex=1,matchId='earned-match',receipt='entry-receipt'},
                pendingSettlement={active=false},seasonHistory={schemaVersion=1},unknown={keep=true}}
            league:Hydrate(_HttpService:JSONEncode(data))
            function settle()
                return _LeagueApplicationSupportLogic:ApplyMatchSettlement({league=league},league:GetData(),
                    'completed-run',{escaped=true,resourceAmount=2},'original-claim')
            end
        ''')

    def test_round_failure_does_not_clear_pending_entry_or_publish_draft(self):
        self.lua.execute('''
            local data=league:GetData();data.season.schedule.rounds[1].groupA='1,1';league:Store(data);stores=0
            local raw=league.PayloadJson
            local result=settle()
            assert(not result.ok and result.code=='LEAGUE_ROUND_GROUPS_MISSING',result.code)
            assert(league.PayloadJson==raw and stores==0,'failed round erased pending entry')
            assert(league:GetData().pendingMatch.receipt=='entry-receipt')
            league:Hydrate(raw);assert(league:GetData().pendingMatch.active)
        ''')

    def test_promotion_failure_preserves_round_then_retry_scores_once(self):
        self.lua.execute('''
            completionFails=true
            local raw=league.PayloadJson
            local before=_HttpService:JSONEncode(league:GetData())
            local result=settle()
            assert(not result.ok and result.code=='LEAGUE_PLAYOFF_RULE_INVALID',result.code)
            assert(league.PayloadJson==raw and stores==0,'failed promotion published partial settlement')
            assert(_HttpService:JSONEncode(league:GetData())==before,'failed transition leaked into read cache')
            league:Hydrate(raw);completionFails=false
            assert(settle().ok)
            local data=league:GetData()
            assert(stores==1 and data.pendingMatch.active==false and data.season.currentRound==2)
            assert(data.pendingSettlement.active and data.pendingSettlement.rewardChest.grantOperationId=='earned-chest')
            assert(data.lastSettledRunId=='completed-run' and data.unknown.keep)
            local saved=league.PayloadJson;league:Hydrate(saved)
            assert(league:GetData().season.currentRound==2 and league.PayloadJson==saved)
        ''')


class LeaguePlayoffBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = MEMBERSHIP.create_harness()
        cls.lua = cls.h.lua
        for name in ('LeagueScheduleDomainLogic', 'LeagueSeasonDomainLogic', 'LeagueMatchDomainLogic',
                     'LeaguePromotionDomainLogic', 'LeagueSettlementProjectionSupportLogic'):
            cls.h.load_class(name)

    def setUp(self):
        fixture = MEMBERSHIP.LeagueRoundMembership()
        fixture.lua = self.lua
        fixture.setUp()
        self.lua.execute('''
            _LeagueCatalogLogic.GetTier=function() return {playoffPromoteSlots=1} end
            season=makeSeason('PLAYOFF','1,2','')
            season.playoff.rounds={{groupA='1,2'},{groupA='1,2'},{groupA='1,2'}}
            season.playoff.currentRound=3
            season.teams[1].teamId='Z';season.teams[2].teamId='A'
            season.playoff.scores={['1']=110,['2']=120}
            season.finalStandings={{teamIndex=1,rank=3},{teamIndex=2,rank=4}}
            pending={phase='PLAYOFF',seasonIndex=8,tierId='BRONZE',roundIndex=2,
                playerEntries={{teamIndex=1,score=10},{teamIndex=2,score=20}}}
        ''')

    def test_later_round_ties_keep_authoritative_prior_rank(self):
        self.lua.execute('''
            local board=_LeagueSettlementProjectionSupportLogic:BuildPlayoffBoard(pending,season,{})
            assert(board.available and board.playedMatches==2)
            assert(board.rows[1].teamId=='A' and board.rows[1].beforeRank==1,
                'later-round tie used regular seed instead of the previous playoff rank')
            assert(board.rows[2].teamId=='Z' and board.rows[2].beforeRank==2)
        ''')

    def test_intro_and_first_round_keep_regular_seed_order(self):
        self.lua.execute('''
            pending.phase='REGULAR';pending.postSettlementPhase='PLAYOFF'
            season.playoff.currentRound=1;season.playoff.scores={}
            local intro=_LeagueSettlementProjectionSupportLogic:BuildPlayoffBoard(pending,season,{})
            assert(intro.rows[1].teamId=='Z' and intro.rows[1].beforeRank==1)
            pending.phase='PLAYOFF';pending.roundIndex=1
            season.playoff.currentRound=2;season.playoff.scores={['1']=10,['2']=20}
            local first=_LeagueSettlementProjectionSupportLogic:BuildPlayoffBoard(pending,season,{})
            assert(first.rows[1].teamId=='A' and first.rows[1].beforeRank==2)
        ''')

    def test_invalid_cursor_returns_unavailable_board_without_throwing_or_rewriting(self):
        self.lua.execute('''
            season.playoff.currentRound='broken'
            local before=_HttpService:JSONEncode(season)
            local ok,board=pcall(function() return
                _LeagueSettlementProjectionSupportLogic:BuildPlayoffBoard(pending,season,{}) end)
            assert(ok,'invalid cursor crashed settlement projection')
            assert(not board.available and #board.rows==0)
            assert(_HttpService:JSONEncode(season)==before)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
