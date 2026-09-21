from __future__ import annotations

import ast
import json
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = next(parent for parent in HERE.parents if (parent / "AGENTS.md").is_file())
sys.path.insert(0, str(ROOT / "tools/msw/tests/lifecycle"))
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

from injury_facility_completion_regression import InjuryFacilityCompletionRegression
import credit_mature_account_probe as mature


def main() -> None:
    probe_path = ROOT / "tools/msw/probes/credit_mature_account_probe.py"
    source = probe_path.read_text(encoding="utf-8")
    ast.parse(source)
    dependency_line = (
        'settlement_probe._extend(case, "FacilityTrainingPolicyLogic", {"NormalizeCharacter"})'
    )
    if dependency_line not in source:
        raise AssertionError("mature healing loader is missing FacilityTrainingPolicyLogic.NormalizeCharacter")

    fixture = InjuryFacilityCompletionRegression(
        "test_cancelled_or_claimed_old_job_does_not_clear_later_injury"
    )
    fixture.setUp()
    fixture.lua.execute(
        r'''
        fixture("HEAVY", "")
        local started = start("worker2-clinic-start")
        assert(started.ok and started.code == "OK")
        local job = healJob()
        assert(job ~= nil and job.state == "RUNNING")
        local completedAt = job.completeAtUtcMs
        local refreshed = _FacilityJobDomainLogic:RefreshJob(
            pending:EnsureLifecycle(), "JOB_1", completedAt)
        assert(refreshed.ok and refreshed.job.state == "READY")
        local characterData = characters:CreateWorkingCopy()
        local byId = { hero = characterData.characters[1] }
        local claimed = _FacilityJobDomainLogic:ClaimJob(
            pending:EnsureLifecycle(), byId, "JOB_1", completedAt, "worker2-clinic-claim")
        assert(claimed.ok and claimed.code == "OK" and claimed.job.state == "CLAIMED")
        assert(byId.hero.injury.severity == "NONE")
        worker2ClinicWitness = {
            start = started.code,
            running = true,
            ready = refreshed.job.state == "CLAIMED" or refreshed.job.state == "READY",
            claim = claimed.code,
            finalState = claimed.job.state,
            injuryAfter = byId.hero.injury.severity,
        }
        '''
    )
    witness = fixture.lua.globals().worker2ClinicWitness
    result = {
        "schemaVersion": 1,
        "scope": "host authored lifecycle real-call witness; no native DataStorage",
        "root": str(ROOT),
        "probe": str(probe_path.relative_to(ROOT).as_posix()),
        "loaderDependency": "FacilityTrainingPolicyLogic.NormalizeCharacter",
        "syntaxOk": True,
        "start": str(witness.start),
        "runningObserved": bool(witness.running),
        "readyObserved": bool(witness.ready),
        "claim": str(witness.claim),
        "finalState": str(witness.finalState),
        "injuryAfter": str(witness.injuryAfter),
        "nativeBillingMeasured": False,
    }
    result_path = HERE / "clinic_loader_realcall_result.json"
    with result_path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
