"""One phase/cursor contract distinguishes invalid progress from real completion.

Authored domain methods execute against copied schema-1 inputs. Catalog and
native JSON are host ports; no feature gate is opened and no Maker runs.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LeaguePhaseProgress(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('LeagueSeasonDomainLogic')
        cls.h.load_class('LeaguePromotionDomainLogic')
        cls.h.load_class('LeagueScheduleDomainLogic')
        cls.lua.execute("""
            _LeagueCatalogLogic={GetTier=function()
                return {tierId='BRONZE',promoteDirectRank=0,playoffFromRank=0,playoffToRank=0,
                    hasRelegation=false,relegateFromRank=0,playoffPromoteSlots=1,nextTierId='SILVER'}
            end}
            function seasonCopy(phase)
                return {schemaVersion=1,tierId='BRONZE',phase=phase,currentRound=1,
                    schedule={rounds={{groupA='1',groupB='2'},{groupA='1',groupB='2'}}},
                    playoff={rounds={{groupA='1,2'},{groupA='1,2'}},currentRound=1,
                        teamIndexes={1,2},scores={['1']=100,['2']=50}},
                    teams={{teamId='PLAYER',isPlayer=true},{teamId='RIVAL',isPlayer=false}},
                    standings={{points=5,performance=100},{points=2,performance=50}},
                    pendingMatch={matchId='old-entry',receipt='old-entry-receipt'},
                    unclaimedReward={settlementId='old-settlement',gold=123}}
            end
            function requireFailure(season,code)
                local original=_HttpService:JSONEncode(season)
                local result=_LeaguePromotionDomainLogic:ResolveCompletionIfDue(season)
                assert(not result.ok and result.code==code,tostring(result.code))
                assert(_HttpService:JSONEncode(season)==original,'failed progress changed saved facts')
                assert(not _LeagueSeasonDomainLogic:IsMatchAvailable(season))
            end
        """)

    def test_missing_empty_and_sparse_rounds_cannot_complete_regular_or_playoff(self):
        self.lua.execute("""
            for _,phase in ipairs({'REGULAR','PLAYOFF'}) do
                for _,shape in ipairs({'MISSING','EMPTY','SPARSE'}) do
                    local season=seasonCopy(phase)
                    local progress=phase=='REGULAR' and season.schedule or season.playoff
                    if shape=='MISSING' then progress.rounds=nil
                    elseif shape=='EMPTY' then progress.rounds={}
                    else progress.rounds={[1]={groupA='1,2'},[3]={groupA='1,2'}} end
                    -- Sparse arrays have no JSON representation; compare the domain result and references.
                    if shape=='SPARSE' then
                        local result=_LeaguePromotionDomainLogic:ResolveCompletionIfDue(season)
                        assert(not result.ok and result.code=='LEAGUE_SCHEDULE_INVALID')
                        assert(season.phase==phase and progress.rounds[3]~=nil and season.outcome==nil)
                    else requireFailure(season,'LEAGUE_SCHEDULE_INVALID') end
                end
            end
        """)

    def test_bad_cursor_and_unknown_phase_do_not_award_promotion(self):
        self.lua.execute("""
            for _,phase in ipairs({'REGULAR','PLAYOFF'}) do
                for _,cursor in ipairs({0,-1,1.5,99,'broken'}) do
                    local season=seasonCopy(phase)
                    if phase=='REGULAR' then season.currentRound=cursor else season.playoff.currentRound=cursor end
                    requireFailure(season,'LEAGUE_ROUND_CURSOR_INVALID')
                end
            end
            requireFailure(seasonCopy('FUTURE_PHASE'),'LEAGUE_PHASE_INVALID')
        """)

    def test_failed_playoff_schedule_leaves_regular_season_unchanged_then_retries(self):
        self.lua.execute("""
            local priorTier=_LeagueCatalogLogic.GetTier
            local priorRule=_LeagueCatalogLogic.GetRuleInteger
            _LeagueCatalogLogic.GetTier=function()
                return {tierId='BRONZE',promoteDirectRank=0,playoffFromRank=1,playoffToRank=2,
                    hasRelegation=false,relegateFromRank=0,playoffPromoteSlots=1,nextTierId='SILVER'}
            end
            local matchCount=0
            _LeagueCatalogLogic.GetRuleInteger=function(_,key) assert(key=='PLAYOFF_MATCH_COUNT');return matchCount end
            local season=seasonCopy('REGULAR');season.currentRound=3
            local original=_HttpService:JSONEncode(season)
            local failed=_LeaguePromotionDomainLogic:ResolveCompletionIfDue(season)
            assert(not failed.ok and failed.code=='LEAGUE_PLAYOFF_RULE_INVALID')
            assert(_HttpService:JSONEncode(season)==original,'failed transition published partial final standings')
            matchCount=2
            local retried=_LeaguePromotionDomainLogic:ResolveCompletionIfDue(season)
            assert(retried.ok and season.phase=='PLAYOFF' and #season.playoff.rounds==2)
            assert(season.finalRank==1 and season.playoff.currentRound==1)
            assert(season.pendingMatch.receipt=='old-entry-receipt' and season.unclaimedReward.gold==123)
            _LeagueCatalogLogic.GetTier=priorTier
            _LeagueCatalogLogic.GetRuleInteger=priorRule
        """)

    def test_existing_schedules_own_the_boundary_and_completion_is_once_only(self):
        self.lua.execute("""
            for _,phase in ipairs({'REGULAR','PLAYOFF'}) do
                local season=seasonCopy(phase)
                local before=_HttpService:JSONEncode(season)
                assert(_LeaguePromotionDomainLogic:ResolveCompletionIfDue(season).code=='IN_PROGRESS')
                assert(_HttpService:JSONEncode(season)==before)
                if phase=='REGULAR' then season.currentRound=3 else season.playoff.currentRound=3 end
                local done=_LeaguePromotionDomainLogic:ResolveCompletionIfDue(season)
                assert(done.ok and season.phase=='COMPLETE' and season.outcome~=nil)
                assert(season.pendingMatch.receipt=='old-entry-receipt' and season.unclaimedReward.gold==123)
                if phase=='PLAYOFF' then assert(season.outcome.classification=='PROMOTED_PLAYOFF') end
                local persisted=_HttpService:JSONEncode(season)
                local reloaded=_HttpService:JSONDecode(persisted)
                local beforeReplay=_HttpService:JSONEncode(reloaded)
                local again=_LeaguePromotionDomainLogic:ResolveCompletionIfDue(reloaded)
                assert(again.ok and _HttpService:JSONEncode(reloaded)==beforeReplay,'completion replay changed outcome')
                assert(reloaded.pendingMatch.receipt=='old-entry-receipt' and reloaded.unclaimedReward.gold==123)
            end
        """)

    def test_absent_and_old_numeric_string_cursor_keep_the_first_match_contract(self):
        self.lua.execute("""
            for _,phase in ipairs({'REGULAR','PLAYOFF'}) do
                for _,shape in ipairs({'ABSENT','STRING'}) do
                    local season=seasonCopy(phase)
                    if phase=='REGULAR' then season.currentRound=shape=='STRING' and '1' or nil
                    else season.playoff.currentRound=shape=='STRING' and '1' or nil end
                    local original=_HttpService:JSONEncode(season)
                    local progress=_LeagueSeasonDomainLogic:GetMatchProgress(season)
                    assert(progress.ok and progress.hasRemaining and progress.roundIndex==1 and progress.totalRounds==2)
                    assert(_LeagueSeasonDomainLogic:IsMatchAvailable(season))
                    assert(_HttpService:JSONEncode(season)==original,'read normalized persisted cursor')
                end
            end
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
