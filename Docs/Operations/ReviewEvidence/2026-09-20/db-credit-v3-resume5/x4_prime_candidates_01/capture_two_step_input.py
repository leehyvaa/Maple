"""Capture a bounded actual source input, not a lifecycle or rate acceptance run.

Two normal AUTO_STEP commits are enough to inspect the initial repeated body.
This intentionally does not finish/settle the job; no state is made CLAIMABLE.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "AGENTS.md").is_file())
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from credit_source_timed_flow_probe import NonCombatCadence
from credit_full_flow_probe import build_actual_lifecycle_report
from credit_capacity_scenario import producer_hashes


class WitnessCaptured(Exception):
    pass


class TwoStepWitness(NonCombatCadence):
    def after_command(self, command, battle_id, result, before, after):
        super().after_command(command, battle_id, result, before, after)
        if len(self.commands) == 2:
            raise WitnessCaptured("two normal commits observed; lifecycle intentionally incomplete")


def main():
    evidence = HERE / "two_step_actual_01"
    evidence.mkdir(exist_ok=False)
    before = producer_hashes()
    drivers = []
    def factory(branch):
        driver = TwoStepWitness(branch, evidence)
        drivers.append(driver)
        return driver
    started = time.perf_counter()
    try:
        build_actual_lifecycle_report(strategy="BOSS", source_timing_factory=factory)
    except WitnessCaptured:
        pass
    else:
        raise AssertionError("bounded witness did not stop at the intended observation")
    after = producer_hashes()
    changed = sorted(key for key in set(before) | set(after) if before.get(key) != after.get(key))
    report = {"status": "SOURCE_GENERATED_INPUT_ONLY_NOT_LIFECYCLE_OR_X4_PASS",
              "intentionalObservationStop": True, "jobCompletedOrSettled": False,
              "hostExecutionSeconds": time.perf_counter() - started,
              "producerInputsStable": not changed, "changedInputs": changed,
              "producerInputCount": len(before),
              "producerManifestSha256": hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
              "timing": drivers[0].report()}
    with (evidence / "witness_report.json").open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=True, indent=2)
    print(json.dumps({"status": report["status"], "producerInputsStable": not changed,
                      "changedInputs": changed, "commands": len(drivers[0].commands),
                      "fieldDiagnostics": drivers[0].report()["fieldDiagnostics"]}, sort_keys=True))


if __name__ == "__main__":
    main()
