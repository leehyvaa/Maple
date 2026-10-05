"""Live trace age drives current AI penalties; journal age remains historical.

Actual relocation/observation, intel upkeep, footprint projection and AI penalty
bodies are loaded. Existing footprint_harness supplies explicit sensing, route,
catalog and native ports. This does not execute a full NPC turn, combat, Maker,
UI rendering, or storage; the AI scalar values come from the current CSV.
"""
import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exploration_journal_regression import footprint_harness

ROOT = Path(__file__).resolve().parents[4]


def age_harness():
    h = footprint_harness()
    h.load_class("AutoExplorationDecisionLogic", {
        "GetUncertaintyPenalty", "GetCompetitionPenaltyWithRoutes", "CountKnownOccupants"})
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv").open(
            encoding="utf-8-sig", newline="") as f:
        scalar = {row["ruleId"]: int(row["integerValue"])
                  for row in csv.DictReader(f) if row["enabled"] == "true"}
    h.lua.globals().scalar = h.lua.table_from(scalar)
    h.lua.execute('''
        _AutoExplorationPolicyCatalogLogic={GetInteger=function(self,key)
            assert(scalar[key]~=nil,key); return scalar[key] end}
        _AutoExplorationRouteTableSupportLogic={ReadRivalRoute=function()
            return {ok=false} end}
    ''')
    return h


class LiveTraceAgeRegression(unittest.TestCase):
    def test_same_turn_departure_observation_ages_without_rewriting_history(self):
        h = age_harness()
        h.lua.execute('''
            local run,viewer,mover=scenario()
            _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run,mover,'N2','N1')
            local intel=viewer.rivalIntelByPartyId.P02.trace
            assert(intel.traceCreatedTick==80 and intel.observedTurn==8 and intel.expiresTick==130)
            assert(viewer.lastTraceIntel.age==0)
            viewer.visited.N2=true
            local history=_HttpService:JSONEncode(viewer.explorationJournal)
            local observations=_HttpService:JSONEncode(viewer.knownFootprints)
            local source=_HttpService:JSONEncode(run.traces)
            local decision=_AutoExplorationDecisionLogic
            local evaluation={kind='EMPTY'}
            local ownPath={ok=true,etaTicks=1}
            local uncertain=decision:GetUncertaintyPenalty(run,viewer,'N2',evaluation)
            local competing=decision:GetCompetitionPenaltyWithRoutes(run,viewer,'N2',evaluation,ownPath,{})
            run.turn=run.turn+100
            _ManualExplorationPartyDomainLogic:ExpireRivalIntel(run)
            assert(viewer.lastTraceIntel.age==0, 'action turns must not age a tick based trace')
            for tick=81,110 do
                run.elapsedTicks=tick
                _ManualExplorationPartyDomainLogic:ExpireRivalIntel(run)
                assert(viewer.lastTraceIntel.age==tick-80)
            end
            assert(viewer.rivalIntelByPartyId.P02.trace==intel and intel.observedTurn==8)
            assert(intel.expiresTick==130 and viewer.lastTraceIntel.sourceTraceKey==intel.sourceTraceKey)
            assert(decision:GetUncertaintyPenalty(run,viewer,'N2',evaluation)==uncertain+6)
            assert(decision:GetCompetitionPenaltyWithRoutes(run,viewer,'N2',evaluation,ownPath,{})==competing+6)
            local footprints=projected(run,viewer)
            assert(#footprints==1 and footprints[1].ageTicks==30 and footprints[1].freshness=='OLD')
            assert(_HttpService:JSONEncode(viewer.explorationJournal)==history)
            assert(_HttpService:JSONEncode(viewer.knownFootprints)==observations)
            assert(_HttpService:JSONEncode(run.traces)==source)
            _ManualExplorationPartyDomainLogic:ExpireRivalIntel(run)
            assert(viewer.lastTraceIntel.age==30)
        ''')

    def test_missing_identity_or_birth_time_is_not_guessed(self):
        h = age_harness()
        h.lua.execute('''
            for _,boundary in ipairs({'MISSING_KEY','DIFFERENT_KEY','EXPIRED'}) do
                local run,viewer,mover=scenario()
                _ManualExplorationPartyDomainLogic:AfterPartyRelocated(run,mover,'N2','N1')
                local last=viewer.lastTraceIntel
                local trace=viewer.rivalIntelByPartyId.P02.trace
                last.age=2
                if boundary=='MISSING_KEY' then last.sourceTraceKey=nil end
                if boundary=='DIFFERENT_KEY' then last.sourceTraceKey='unrelated-trace' end
                if boundary=='EXPIRED' then run.elapsedTicks=130 end
                _ManualExplorationPartyDomainLogic:ExpireRivalIntel(run)
                assert(last.age==2, boundary)
                if boundary=='EXPIRED' then assert(viewer.rivalIntelByPartyId.P02.trace==nil) end
            end
        ''')


if __name__ == "__main__":
    unittest.main()
