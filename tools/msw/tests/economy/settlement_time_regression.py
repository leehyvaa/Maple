"""Authored settlement/fact clocks across reset and event boundaries.

Host Lua test: clock, cargo calculation, simulation and save ports are explicit fixtures.
No Maker/native storage or published-server equivalence is claimed.
"""
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class SettlementTimeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("UtcSchedulePolicyLogic")
        self.h.load_class("SettlementLogic", {"EnsureSettlement"})
        self.h.load_class("GameplayFactOutboxLogic", {"Stage"})
        self.lua.execute('''
            function clock(ms) DateTime.UtcNow.Elapsed = 62135596800000 + ms end
            clock(1800000000000)
            _SettlementLogic.BuildRewardCargo = function() return {gold=10} end
        ''')

    def test_settlement_clock_survives_json_retry_and_day_week_boundary(self):
        self.lua.execute('''
            for _, cycle in ipairs({"DAY", "WEEK"}) do
                local boundary = _UtcSchedulePolicyLogic:GetNextBoundaryUtcMs(cycle, 1800000000000)
                clock(boundary-1000)
                local run = {runId="time", startedAtUtcMs=boundary-999999}
                local first = _SettlementLogic:EnsureSettlement(run)
                assert(first.settlementAtUtcMs == boundary-1000)
                run = _HttpService:JSONDecode(_HttpService:JSONEncode(run))
                clock(boundary+1000)
                local retry = _SettlementLogic:EnsureSettlement(run)
                assert(retry.settlementAtUtcMs == boundary-1000 and retry.cargo.gold == 10)
                local nextRun = {runId="next", startedAtUtcMs=boundary-999999}
                local result = _SettlementLogic:EnsureSettlement(nextRun)
                assert(_UtcSchedulePolicyLogic:GetCycleStartUtcMs(cycle,result.settlementAtUtcMs)==boundary)
            end
        ''')

    def test_legacy_unfinished_binds_once_completed_receipts_remain_unchanged(self):
        self.lua.execute('''
            local old = {runId="old",settlement={state="GRANT_INVENTORY",cargo={gold=7}}}
            local first = _SettlementLogic:EnsureSettlement(old).settlementAtUtcMs
            clock(1800086400000)
            assert(_SettlementLogic:EnsureSettlement(old).settlementAtUtcMs==first)
            assert(old.settlement.cargo.gold==7)
            local complete={settlement={state="COMPLETE",cargo={gold=9}}}
            assert(_SettlementLogic:EnsureSettlement(complete).settlementAtUtcMs==nil)
        ''')

    def test_outbox_uses_fixed_settlement_time_and_duplicate_cannot_move_it(self):
        self.lua.execute('''
            local state = {receipts={},pending={}}
            local outbox={CreateWorkingCopy=function() return state end,Store=function(_,s) state=s return true end}
            local owner={GetComponent=function() return outbox end}
            local run={runId="fact"}
            local at=_SettlementLogic:EnsureSettlement(run).settlementAtUtcMs
            clock(at+86400000)
            assert(_GameplayFactOutboxLogic:Stage(owner,"clear:fact","DUNGEON_CLEAR",1,
                _HttpService:JSONEncode({occurredAtUtcMs=at})))
            assert(state.pending["clear:fact"].occurredAtUtcMs==at)
            assert(_GameplayFactOutboxLogic:Stage(owner,"clear:fact","DUNGEON_CLEAR",1,"{}"))
            assert(state.pending["clear:fact"].occurredAtUtcMs==at)
        ''')

    def test_auto_paused_envelope_survives_pending_reload(self):
        self.h.load_class("ExplorationSettlementServiceLogic", {
            "ClaimAutoSettleClaimableJob", "SupportSimulateAutoSettleJob", "RevertAutoJobToClaimable"})
        self.lua.execute('''
            _AutoSnapshotRetentionLogic={LoadArchive=function() return {combatants={},rivalRoster={}} end}
            _AutoExplorationLogic={SimulateWithFrozenSnapshot=function()
                return {ok=true,winner="PARTY",run={turn=2}}
            end}
            _SettlementLogic.ResumeAll=function(self,run)
                self:EnsureSettlement(run).state="BLOCKED_USER_CHOICE"
                return {ok=false,code="BLOCKED_USER_CHOICE"}
            end
            local job={jobId="auto:time",seed=1,version=4,state="CLAIMABLE",dispatchStorageKey="archive",
                snapshot={memberIds={"c1"}},transitionTrace={}}
            local data={job=job}
            local raw=nil
            local pending={ReplaceData=function(_,value) raw=_HttpService:JSONEncode(value) end}
            local app=_ExplorationSettlementServiceLogic
            local result=app:ClaimAutoSettleClaimableJob({}, {}, {pending=pending}, data, job,
                "squad",job.jobId,"claim",{})
            assert(result.result.mutated and raw~=nil)
            local at=job.settlement.settlementAtUtcMs
            clock(at+86400000)
            local restored=_HttpService:JSONDecode(raw).job
            local nextRun=app:SupportSimulateAutoSettleJob({},restored,restored.version,0).run
            assert(_SettlementLogic:EnsureSettlement(nextRun).settlementAtUtcMs==at)
            assert(nextRun.settlement.cargo.gold==10)
        ''')

    def test_scheduled_objective_uses_fact_time_not_delivery_or_lifetime_count(self):
        self.h.load_class("LeagueSeasonRewardDomainLogic", {"ResolveMilestones"})
        # Match the existing fact regression's syntax-only lowering for nested inline ends.
        original_read = Path.read_text
        def read_for_lua(path, *args, **kwargs):
            text = original_read(path, *args, **kwargs)
            if path.name == "ObjectiveProgressLogic.mlua":
                text = text.replace("count += 1 end end", "count = count + 1 end end")
            return text
        with patch.object(Path, "read_text", read_for_lua):
            self.h.load_class("ObjectiveProgressLogic", {
                "CycleStartUtcMs", "ApplyCycleReset", "SeedLifetimeCounters", "IsCounterMilestone",
                "UpgradeDailyAttemptObjectives", "RefreshMilestones", "IsAvailable", "EnsureConditionValues", "RefreshCompletion",
                "MatchesCondition", "ApplyConditionValue", "ApplyFactRecord"})
        self.lua.execute('''
            local q={quests={},facts={},cycleReset={},activityDay=0}
            local a={achievements={},facts={},counterSchema=1,cycleReset={}}
            local progress=_ObjectiveProgressLogic
            local start=1800000000000
            local objective={objectiveId="EVENT",kind="ACHIEVEMENT",enabled=true,cycle="NONE",
                startUtcMs=start,endUtcMs=start+10000,factType="DUNGEON_CLEAR",targetValue=1,
                conditions={{factType="DUNGEON_CLEAR",operator="AT_LEAST",dimensionKey="",dimensionValue="",progressKey="DUNGEON_CLEAR",targetValue=1}}}
            _ObjectiveCatalogLogic={Objectives={EVENT=objective},EnsureLoaded=function() return true end}
            _OperationalFlagLogic={IsFeatureEnabled=function() return true end}
            local owner={GetComponent=function(_,name)
                if name=="script.PlayerQuestProgressComponent" then
                    return {GetData=function() return q end,Store=function(_,s) q=s end}
                elseif name=="script.PlayerAchievementProgressComponent" then
                    return {GetData=function() return a end,Store=function(_,s) a=s end}
                end
            end}
            clock(start+20000)
            assert(progress:ApplyFactRecord(owner,{factType="DUNGEON_CLEAR",amount=1,occurredAtUtcMs=start-1}))
            assert((a.achievements.EVENT.value or 0)==0,"pre-event lifetime count leaked")
            assert(progress:ApplyFactRecord(owner,{factType="DUNGEON_CLEAR",amount=1,occurredAtUtcMs=start+10000}))
            assert((a.achievements.EVENT.value or 0)==0,"end boundary included")
            assert(progress:ApplyFactRecord(owner,{factType="DUNGEON_CLEAR",amount=1,occurredAtUtcMs=start}))
            assert(a.achievements.EVENT.state=="COMPLETABLE","delayed earned fact lost")
            assert(not progress:IsCounterMilestone(objective))
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
