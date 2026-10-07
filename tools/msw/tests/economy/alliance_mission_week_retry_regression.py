"""Exercise production Alliance mission week binding across the game-week reset."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class AllianceMissionWeekRetryRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        cls.harness.load_class("CalendarRuleCatalogLogic", {"GetUtcDayIndex", "GetUtcWeekIndex"})
        cls.harness.load_class("AllianceCatalogLogic", {"ResolveMissionDefinition", "GetMissionByCanonicalId"})
        cls.harness.load_class("AllianceAggregatePolicyLogic", {"EnsureSchema"})
        cls.harness.load_class("AllianceSocialDomainLogic", {"ResolveMissionDefinition", "CompleteMission", "CompleteMissionForResolvedWeek"})
        cls.harness.load_class("EndgameAllianceCommandLogic", {"ExecuteAllianceCommand",
            "ResolveAllianceCommandArgument", "ApplyAllianceCommand", "AllianceCommandResult"})

    def setUp(self):
        self.lua.execute("""
            -- Sunday UTC 19:00 is the Monday KST 04:00 game-day and game-week reset.
            boundary=63926737200000
            before=boundary-1
            after=boundary+1
            DateTime.UtcNow.Elapsed=before
            _AllianceCatalogLogic.Missions={DAILY_EXPLORE={missionId='DAILY_EXPLORE',
                cadence='DAILY',canonicalPrefix='DAILY_EXPLORE_D',score=10}}
            _AllianceCatalogLogic.MissionOrder={'DAILY_EXPLORE'}
            _AllianceCatalogLogic.EnsureLoaded=function() return true end
            _AllianceCatalogLogic.CopyValue=function(self,value) return copy(value) end
            _AllianceCatalogLogic.GetRuleInteger=function(self,key)
                return ({MISSION_WEEK_RETAINED=3,MISSION_TREASURY_DIVISOR=2})[key] or 0
            end
            _AllianceAggregatePolicyLogic.EnsureSchema=function(self,alliance)
                alliance.weeklyMissionClaims=alliance.weeklyMissionClaims or {}
                alliance.missionWeekOrder=alliance.missionWeekOrder or {}
                return alliance
            end
            aggregate={allianceId='A',status='ACTIVE',members={P={contribution=0},Q={contribution=0}},
                treasury=0,weeklyMissionClaims={},missionWeekOrder={}}
            flipClock=false
            _EndgameAllianceCommandLogic.PrepareAllianceAggregate=function(self)
                if flipClock then DateTime.UtcNow.Elapsed=after end
                return {ok=true,alliance=aggregate,token='v1',durable=true}
            end
            _SharedEndgameStorageLogic={GetMaxCasRetries=function() return 2 end,
                CompareAndSwapAlliance=function() return {ok=true,durable=true} end,
                IsDurableRelease=function() return true end}
            mission=function(member,actionId)
                return _EndgameAllianceCommandLogic:ExecuteAllianceCommand(
                    'A',member,'MISSION','DAILY_EXPLORE',0,actionId)
            end
            oldDay=_CalendarRuleCatalogLogic:GetUtcDayIndex(before)
            newDay=_CalendarRuleCatalogLogic:GetUtcDayIndex(after)
            oldWeek='W'..tostring(_CalendarRuleCatalogLogic:GetUtcWeekIndex(before))
            newWeek='W'..tostring(_CalendarRuleCatalogLogic:GetUtcWeekIndex(after))
            assert(oldDay~=newDay and oldWeek~=newWeek)
        """)

    def test_inflight_old_mission_stays_in_old_week(self):
        self.lua.execute("""
            flipClock=true
            local first=mission('P','mission-action-1')
            assert(first.ok and not first.duplicate)
            local oldId='DAILY_EXPLORE_D'..tostring(oldDay)
            local newId='DAILY_EXPLORE_D'..tostring(newDay)
            assert(aggregate.weeklyMissionClaims[oldWeek].P[oldId]==true)
            assert(aggregate.weeklyMissionClaims[newWeek]==nil)
            assert(aggregate.members.P.contribution==10 and aggregate.treasury==5)
            flipClock=false
            local fresh=mission('P','mission-action-2')
            assert(fresh.ok and not fresh.duplicate)
            assert(aggregate.weeklyMissionClaims[newWeek].P[newId]==true)
            assert(aggregate.members.P.contribution==20 and aggregate.treasury==10)
            assert(aggregate.missionWeekOrder[1]==oldWeek and aggregate.missionWeekOrder[2]==newWeek)
        """)

    def test_late_old_week_is_sorted_after_new_week_was_created(self):
        self.lua.execute("""
            aggregate.weeklyMissionClaims[newWeek]={P={['DAILY_EXPLORE_D'..tostring(newDay)]=true}}
            aggregate.missionWeekOrder={newWeek}
            DateTime.UtcNow.Elapsed=before
            flipClock=true
            local result=mission('Q','mission-action-old')
            assert(result.ok and not result.duplicate)
            assert(aggregate.weeklyMissionClaims[oldWeek].Q['DAILY_EXPLORE_D'..tostring(oldDay)]==true)
            assert(aggregate.missionWeekOrder[1]==oldWeek and aggregate.missionWeekOrder[2]==newWeek)
            assert(aggregate.members.Q.contribution==10 and aggregate.treasury==5)
        """)

    def test_expired_old_week_cannot_evict_the_three_retained_weeks(self):
        self.lua.execute("""
            local oldIndex=tonumber(string.sub(oldWeek,2))
            local recent={}
            for offset=1,3 do
                local id='W'..tostring(oldIndex+offset)
                table.insert(recent,id)
                aggregate.weeklyMissionClaims[id]={P={}}
            end
            aggregate.missionWeekOrder=recent
            local result=_AllianceSocialDomainLogic:CompleteMissionForResolvedWeek(
                aggregate,'Q','DAILY_EXPLORE_D'..tostring(oldDay),10,oldWeek)
            assert(not result.ok and result.code=='MISSION_WEEK_EXPIRED')
            assert(#aggregate.missionWeekOrder==3)
            assert(aggregate.missionWeekOrder[1]==recent[1])
            assert(aggregate.weeklyMissionClaims[oldWeek]==nil)
            assert(aggregate.members.Q.contribution==0 and aggregate.treasury==0)
        """)


if __name__ == "__main__":
    unittest.main()
