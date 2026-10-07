"""Exercise production League score projection with frozen dungeon outcomes."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class LeaguePerformanceScoreRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        cls.harness.load_class("LeagueMatchDomainLogic", {"ReadCount", "BuildPerformanceScoreBreakdown"})
        cls.harness.load_class("LeagueApplicationSupportLogic", {"Failure", "SettleAutoMatch"})

    def setUp(self):
        self.lua.execute("""
            _LeagueCatalogLogic = {GetRuleInteger=function(self,key)
                return ({SCORE_ESCAPE_BASE=8000,SCORE_FAILED_BASE=1200,
                    SCORE_RESOURCE_COEFFICIENT=120,SCORE_RIVAL_DEFEAT_COEFFICIENT=300,
                    SCORE_BOSS_BONUS=6000})[key] or 0
            end}
            score=function(summary)
                return _LeagueMatchDomainLogic:BuildPerformanceScoreBreakdown(summary)
            end
            autoSummary=function(exitCode,bossDefeated,outcomeCode,resourceAmount,rivalDefeats)
                local job={result={status='COMPLETE',settlement={cargo={explorationScore=resourceAmount}},
                    report={summary={outcomeCode=outcomeCode,exitCode=exitCode,
                        bossDefeated=bossDefeated,rivalDefeatCount=rivalDefeats}}}}
                return _LeagueProjectionSupportLogic:BuildAutoRunSummary(job)
            end
        """)

    def test_auto_escape_port_and_actual_boss_clear(self):
        self.lua.execute("""
            local emergency=score(autoSummary('EMERGENCY_ESCAPE',false,'SUCCESS',2,1))
            assert(emergency.base==1200 and emergency.resource==240
                and emergency.rivalDefeat==300 and emergency.bossBonus==0
                and emergency.total==1740)
            local port=score(autoSummary('FORMAL_PORT',false,'SUCCESS',0,0))
            assert(port.base==8000 and port.bossBonus==0 and port.total==8000)
            local boss=score(autoSummary('CENTRAL_GATE',true,'SUCCESS',0,0))
            assert(boss.base==8000 and boss.bossBonus==6000 and boss.total==14000)
            local failedAtBossExit=score(autoSummary('BOSS_DIRECT_EXIT',false,'FAILED',0,0))
            assert(failedAtBossExit.base==1200 and failedAtBossExit.bossBonus==0)
            local oldReport=score(autoSummary('FORMAL_PORT',nil,'SUCCESS',0,0))
            assert(oldReport.base==8000 and oldReport.bossBonus==0)
        """)

    def test_manual_score_uses_projected_boss_fact(self):
        self.lua.execute("""
            local function manual(outcome,bossDefeated)
                return _LeagueProjectionSupportLogic:BuildRunSummary({
                    run={settlementOutcome=outcome,winner='PARTY',manual={environment={
                        bossHealth={defeated=bossDefeated}}}},
                    cargo={explorationScore=0},rivalDefeatCount=0})
            end
            local port=score(manual('SUCCESS',false))
            assert(port.base==8000 and port.bossBonus==0 and port.total==8000)
            local boss=score(manual('SUCCESS',true))
            assert(boss.base==8000 and boss.bossBonus==6000 and boss.total==14000)
            local emergency=score(manual('EMERGENCY_ESCAPE',false))
            assert(emergency.base==1200 and emergency.bossBonus==0)
        """)

    def test_duplicate_auto_claim_does_not_score_again(self):
        self.lua.execute("""
            local data={pendingMatch={active=true,dungeonId='D',squadId='LEAGUE',
                memberIds={'C1','C2','C3'},startedAtUtcMs=900},lastSettledRunId=''}
            local league={GetData=function() return data end,
                HasPendingSettlement=function() return data.pendingSettlement~=nil end}
            _LeagueApplicationSupportLogic.ResolveDomains=function() return {league=league} end
            _LeagueApplicationSupportLogic.ResolveSettlementTarget=function()
                return {ok=true,data=data,domains={league=league}}
            end
            _LeagueApplicationSupportLogic.ResolveProfile=function() return {} end
            _LeagueProjectionSupportLogic.BuildLeagueView=function() return {} end
            local calls,credited=0,0
            _LeagueApplicationSupportLogic.ApplyMatchSettlement=function(self,domains,settledData,jobId,summary)
                calls=calls+1
                credited=credited+score(summary).total
                settledData.pendingMatch=nil
                settledData.pendingSettlement={active=true}
                settledData.lastSettledRunId=jobId
                return {ok=true,code='OK'}
            end
            local job={jobId='auto:league',jobType='AUTO_EXPLORATION',state='SETTLEMENT',
                dungeonId='D',startedAtUtcMs=1000,
                snapshot={squadId='LEAGUE',memberIds={'C1','C2','C3'}},
                result={status='COMPLETE',settlement={cargo={explorationScore=2}},
                    report={summary={outcomeCode='SUCCESS',exitCode='EMERGENCY_ESCAPE',
                        bossDefeated=false,rivalDefeatCount=1}}}}
            local first=_LeagueApplicationSupportLogic:SettleAutoMatch({},'auto:league',job,'claim-1')
            local replay=_LeagueApplicationSupportLogic:SettleAutoMatch({},'auto:league',job,'claim-1')
            assert(first.ok and replay.ok and replay.duplicate==true)
            assert(calls==1 and credited==1740)
        """)

    def test_unrepresentable_frozen_counts_cannot_poison_serializable_league_score(self):
        self.lua.execute("""
            for _,bad in ipairs({'1e309','1e308',math.huge,0/0}) do
                local summary=autoSummary('FORMAL_PORT',false,'SUCCESS',bad,bad)
                assert(summary.resourceAmount==0 and summary.rivalDefeatCount==0,
                    'unrepresentable frozen count passed projection')
                local projected=score(summary)
                assert(projected.total==8000 and projected.resource==0 and projected.rivalDefeat==0)
                local direct=score({escaped=true,resourceAmount=bad,rivalDefeatCount=bad})
                assert(direct.total==8000,'direct scoring accepted unrepresentable count')
                assert(type(_HttpService:JSONEncode(direct))=='string')
            end
            local ordinary=score(autoSummary('FORMAL_PORT',false,'SUCCESS','2.9','1.9'))
            assert(ordinary.resource==240 and ordinary.rivalDefeat==300 and ordinary.total==8540)
        """)


if __name__ == "__main__":
    unittest.main()
