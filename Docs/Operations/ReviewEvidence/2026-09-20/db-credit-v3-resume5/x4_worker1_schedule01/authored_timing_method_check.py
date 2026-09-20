"""Execute the current authored timing methods through the shared Lua 5.4 harness.

This is evidence only. Native Maker rendering, UI transitions and DataStorage are
outside this host check.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


def find_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "tools" / "msw" / "mlua_test_harness.py").is_file():
            return parent
    raise RuntimeError("repository root not found")


ROOT = find_root()
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness  # noqa: E402


def replay_speeds() -> list[float]:
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs/ExpeditionPresentationRuleData.csv"
    rows: list[tuple[int, float]] = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["enabled"] == "true" and row["groupId"] == "REPLAY_SPEED":
                rows.append((int(row["sortOrder"]), float(row["value"])))
    return [value for _, value in sorted(rows)]


def main() -> None:
    h = create_harness()
    h.load_class("LiveAutoExplorationUILogic", {"Poll"})
    h.load_class("ManualExplorationUILogic", {"CycleAutoReplaySpeed"})
    h.load_class("ManualExplorationEventPresentationSupportLogic",
                 {"RegisterView", "GetRegisteredView", "SupportStopAutoReplayTimer",
                  "SupportStartAutoReplayTimer"})
    h.load_class("CombatReplayDirectorLogic", {"SetSpeed", "ScheduleTick"})
    lua = h.lua
    supported = replay_speeds()
    lua.globals().authoredCombatSpeeds = lua.table_from(supported)
    lua.execute(r'''
        -- Execute LiveAutoExplorationUILogic.Poll at the exact source gate.
        sends={}
        _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON'}
        _UtilLogic.ElapsedSeconds=10
        live=_LiveAutoExplorationUILogic
        live.JobId='auto:evidence'; live.NextStepAt=11.25; live.StepPaused=false
        live.RecoveryAt=0; live.DeferredTakeover=false; live.TakeoverRequested=false
        live.DeferredAcknowledgement=''
        function live:Send(view,command,battleId) table.insert(sends,{command=command,battleId=battleId}) end
        view={RequestPhase='IDLE',RequestDeadline=0,ScreenRoot={Enable=true},Run={pendingBattleId=''}}
        _UtilLogic.ElapsedSeconds=11.249
        assert(live:Poll(view) and #sends==0)
        _UtilLogic.ElapsedSeconds=11.25
        assert(live:Poll(view) and #sends==1 and sends[1].command=='AUTO_STEP')
        view.Run.pendingBattleId='auto:evidence:1'
        _UtilLogic.ElapsedSeconds=20
        assert(live:Poll(view) and #sends==1)

        -- Execute completed-map replay speed cycle and authored timer interval.
        manual=_ManualExplorationUILogic
        manual.AutoReplaySpeed=1; manual.AutoReplayActive=false; manual.AutoReplayWaitingForBattle=false
        function manual:SetAutoReplayControlsEnabled(value) end
        function manual:StartAutoReplayTimer() end
        manual:CycleAutoReplaySpeed(); assert(manual.AutoReplaySpeed==2)
        manual:CycleAutoReplaySpeed(); assert(manual.AutoReplaySpeed==4)
        manual:CycleAutoReplaySpeed(); assert(manual.AutoReplaySpeed==1)

        intervals={}; timerSerial=0
        _TimerService={
            SetTimerRepeat=function(_,callback,interval,initial)
                timerSerial=timerSerial+1; table.insert(intervals,{interval=interval,initial=initial}); return timerSerial
            end,
            ClearTimer=function() end,
        }
        _ManualExplorationPresentationCatalogLogic={GetSharedWalkReturnSeconds=function() return 0.72 end}
        timerSupport=_ManualExplorationEventPresentationSupportLogic
        timerView={AutoReplayTimerId=0,AutoReplayActive=true,AutoReplayWaitingForBattle=false,
            AutoReplayTrace={{kind='MOVE'}},AutoReplaySpeed=4,AdvanceAutoReplay=function() end}
        timerSupport:RegisterView('evidence',timerView)
        timerSupport:SupportStartAutoReplayTimer('evidence')
        assert(#intervals==1 and math.abs(intervals[1].interval-0.18)<0.000001)

        -- Execute combat SetSpeed/ScheduleTick with the current data-backed catalog.
        function combatSpeedSupported(_,value)
            for _,authored in ipairs(authoredCombatSpeeds) do if authored==value then return true end end
            return false
        end
        _ExpeditionPresentationRuleCatalogLogic={IsReplaySpeedSupported=combatSpeedSupported}
        combat=_CombatReplayDirectorLogic
        combat.Speed=1; combat.ReplayStepSeconds=0.05; combat.ReplayData={cues={{type='END',tick=1}}}
        combat.IsPaused=false; combat.TimerId=0; combat.CombatStarted=true; combat.IntroActive=false
        combat.OnReplayTick=function() end
        combat:SetSpeed(4)
        assert(combat.Speed==1 and #intervals==1)
        combat:SetSpeed(2)
        assert(combat.Speed==2 and #intervals==2 and math.abs(intervals[2].interval-0.025)<0.000001)
    ''')
    result = {
        "ok": True,
        "authoredMethodsExecuted": [
            "LiveAutoExplorationUILogic.Poll",
            "ManualExplorationUILogic.CycleAutoReplaySpeed",
            "ManualExplorationEventPresentationSupportLogic.SupportStartAutoReplayTimer",
            "CombatReplayDirectorLogic.SetSpeed",
            "CombatReplayDirectorLogic.ScheduleTick",
        ],
        "observed": {
            "liveAutoStepGateSeconds": 1.25,
            "pendingBattleBlocksAutoStep": True,
            "completedMapSpeedCycle": [1, 2, 4, 1],
            "completedMap4xIntervalSeconds": 0.18,
            "combatReplayCatalogSpeeds": supported,
            "combatSetSpeed4Accepted": False,
            "combat2xTickSeconds": 0.025,
        },
        "scope": "Lua 5.4 authored-method host check; not native Maker/UI/DataStorage timing",
    }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
