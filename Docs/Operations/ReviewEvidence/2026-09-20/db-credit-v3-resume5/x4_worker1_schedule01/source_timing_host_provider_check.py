"""Narrow adapter check: SourceTimingDriver consumes the authored host terminal provider."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "tools/msw/mlua_test_harness.py").is_file())
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools/msw"))

from mlua_test_harness import create_harness  # noqa: E402
from source_timing_driver import SourceTimingDriver  # noqa: E402
from combat_source_timed_host_model import source_timing_terminal_provider  # noqa: E402


def main() -> None:
    replay = json.loads((HERE / "authored_supplied_mana_replay.json").read_text(encoding="utf-8"))
    h = create_harness()
    g = h.lua.globals()
    g.DateTime.UtcNow.Elapsed = 1_000_000
    g._UtilLogic.ElapsedSeconds = 1000.0
    driver = SourceTimingDriver("adapter-check", battle_terminal_provider=source_timing_terminal_provider)
    dispatch = {"jobId": "auto:host", "squadId": "S01"}
    driver.install(h, dispatch, {"jobId": "auto:host", "run": {"runId": "auto:host"}})

    before = json.dumps({"jobs": {"AUTO:S01": {"version": 1}}}, separators=(",", ":"))
    after = json.dumps({"jobs": {"AUTO:S01": {"version": 2}}}, separators=(",", ":"))
    driver.after_command(
        "AUTO_STEP", "",
        SimpleNamespace(payloadJson=json.dumps({"run": {"pendingBattleId": "auto:host:1"}})),
        before, after)
    session = {
        "acknowledgedBattles": 0,
        "run": {"autoBattleReplays": [{"replay": replay}]},
    }
    driver.before_command("AUTO_ACK_REPLAY", "auto:host:1", session, {"version": 2})
    report = driver.report()
    terminal = report["observedBattleTerminals"][0]
    assert terminal["observationKind"] == "FALLBACK_SOURCE_TIMED_HOST_MODEL"
    assert terminal["nativeCadencePass"] is False
    assert terminal["hostCompletionDurationMs"] == 1950
    assert terminal["fallbackObservations"]["impactFirstPendingMs"] == 300
    assert terminal["fallbackObservations"]["impactFirstStartedMs"] == 1200
    assert terminal["fallbackObservations"]["motionClearedAfterSeenMs"] == 1200
    result = {
        "ok": True,
        "model": terminal["observationKind"],
        "hostCompletionDurationMs": terminal["hostCompletionDurationMs"],
        "fastestSourceFloorMs": terminal["sourcePresentationFloor"]["floorMs"],
        "impactPendingMs": terminal["fallbackObservations"]["impactFirstPendingMs"],
        "impactStartedBySourceFallbackMs": terminal["fallbackObservations"]["impactFirstStartedMs"],
        "motionClearedBySourceFallbackMs": terminal["fallbackObservations"]["motionClearedAfterSeenMs"],
        "completedElapsedMs": terminal["completedElapsedMs"],
        "nativeCadencePass": terminal["nativeCadencePass"],
    }
    (HERE / "source_timing_host_provider_check.json").write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
