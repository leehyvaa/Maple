"""Check the frozen main-boss fact in manual and auto dungeon reports.

This host fixture executes the report producer with dependency stubs. It does
not prove Maker build, play, persistence, or league settlement.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".builder-work" / "ui-review-deps"))
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness


class DungeonResultReportBossFactRegression(unittest.TestCase):
    def test_report_records_only_the_actual_main_boss_defeat_flag(self):
        harness = create_harness()
        harness.load_class("DungeonResultReportLogic", {"Build", "ResolveExitCode"})
        harness.lua.execute("""
            _ManualExplorationProjectionPolicyLogic={ProjectClientCombatDefeat=function()
                return {count=0,limit=0}
            end}
            _DungeonResultReportLogic.BuildTraceStats=function()
                return {eventCount=0,combatCount=0,rivalEncounterCount=0,
                    cooperationCount=0,miniGameCount=0}
            end
            _DungeonResultReportLogic.BuildTimeline=function() return {} end
            _DungeonResultReportLogic.BuildHints=function() return {} end

            local function report(state, exitCause, bossDefeated, hiddenBossDefeated, directive)
                local party={partyId='P',state=state,exitCause=exitCause,
                    injuryCause=exitCause or 'NONE',bossRewardEligible=bossDefeated}
                local run={parties={P=party},playerPartyId='P',turn=4,
                    environment={bossDefeated=bossDefeated,
                        hiddenBossDefeated=hiddenBossDefeated}}
                return _DungeonResultReportLogic:Build(run,directive,directive=='MANUAL'),run
            end

            local emergency=report('FINISHED_ESCAPE','EMERGENCY_ESCAPE',false,false,'AUTO')
            assert(emergency.summary.exitCode=='EMERGENCY_ESCAPE')
            assert(emergency.summary.outcomeCode=='SUCCESS')
            assert(emergency.summary.bossDefeated==false)

            local portNoKill=report('FINISHED_PORT',nil,false,false,'MANUAL')
            assert(portNoKill.summary.exitCode=='FORMAL_PORT')
            assert(portNoKill.summary.outcomeCode=='SUCCESS')
            assert(portNoKill.summary.bossDefeated==false)

            local sharedKill,sharedRun=report('FINISHED_PORT',nil,true,false,'AUTO')
            assert(sharedKill.summary.bossDefeated==true)
            assert(sharedKill.summary.hiddenBossDefeated==false)
            sharedRun.environment.bossDefeated=false
            assert(sharedKill.summary.bossDefeated==true, 'completed report must stay frozen')

            local hiddenOnly=report('FINISHED_PORT',nil,false,true,'MANUAL')
            assert(hiddenOnly.summary.bossDefeated==false)
            assert(hiddenOnly.summary.hiddenBossDefeated==true)
        """)


if __name__ == "__main__":
    unittest.main()
