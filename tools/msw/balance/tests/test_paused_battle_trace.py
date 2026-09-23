import copy
import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.cohort_report import build_cohort_report
from tools.msw.balance.cohort_runner import _WORKER, _publish_account, atomic_json, jobs_for
from tools.msw.balance.report import write_report
from tools.msw.balance.tests.test_analysis_core import scenario


def activity_events():
    rows = []
    for kind, base, prefix in (
        ("EXPEDITION", 0, "expedition"),
        ("LEAGUE_MATCH", 200, "league"),
    ):
        rows.extend([
            {
                "time_ms": base + 100,
                "kind": kind,
                "domain": "exploration" if kind == "EXPEDITION" else "league",
                "resource_id": "DUN_FIXTURE" if kind == "EXPEDITION" else "",
                "delta": 0,
                "reason": "PAUSED_ONLINE_WINDOW",
                "source": "SYNTHETIC_VALIDATION_INPUT_ONLY",
                "details": {
                    "started_at_ms": base,
                    "paused": True,
                    "resumed": False,
                    "terminal": {"battleTrace": [{"battleId": prefix + "-paused", "turn": 1}]},
                },
            },
            {
                "time_ms": base + 200,
                "kind": kind,
                "domain": "exploration" if kind == "EXPEDITION" else "league",
                "resource_id": "DUN_FIXTURE" if kind == "EXPEDITION" else "",
                "delta": 1,
                "reason": "OK",
                "source": "SYNTHETIC_VALIDATION_INPUT_ONLY",
                "details": {
                    "started_at_ms": base + 100,
                    "paused": False,
                    "resumed": True,
                    "terminal": {"battleTrace": [{"battleId": prefix + "-completed", "turn": 2}]},
                },
            },
        ])
    return rows


def account(profile_id="free"):
    return {
        "status": "COMPLETE",
        "profile_id": profile_id,
        "seed": 7,
        "replica": 0,
        "initial_state": {"resources": {"gold": 0}},
        "opening_balances": {"resources.gold": 0},
        "final_state": {"resources": {"gold": 0}},
        "metrics": {"completed_runs": 1, "run_history": []},
        "daily": [],
        "milestones": {},
        "milestone_status": {},
        "events": activity_events(),
    }


class PausedBattleTraceTests(unittest.TestCase):
    expected_settlements = {
        "expedition-paused": None,
        "expedition-completed": 200,
        "league-paused": None,
        "league-completed": 400,
    }

    def setUp(self):
        self.original_worker = copy.copy(_WORKER)

    def tearDown(self):
        _WORKER.clear()
        _WORKER.update(self.original_worker)

    def assert_trace_contract(self, rows):
        self.assertEqual([row["battleId"] for row in rows], list(self.expected_settlements))
        self.assertEqual([row["activity_event_sequence"] for row in rows], [0, 1, 2, 3])
        self.assertEqual([row["turn"] for row in rows], [1, 2, 1, 2])
        self.assertEqual(
            {row["battleId"]: row["activity_settled_at_ms"] for row in rows},
            self.expected_settlements,
        )

    def test_write_report_does_not_label_paused_activity_as_settled(self):
        value = account()
        report = {
            "status": "COMPLETE_WITH_DECLARED_ASSUMPTIONS",
            "snapshot_id": "SYNTHETIC_VALIDATION_INPUT_ONLY",
            "scenario_hash": "fixture-scenario-hash",
            "scenario": {"id": "paused-trace-fixture", "profiles": [], "timing": {}},
            "coverage": [],
            "warnings": [],
            "execution": {"tool_source_hashes": {}},
            "fidelity_manifest": {},
            "performance": {},
            "reproducibility": {},
            "summary": {"profiles": []},
            "accounts": [{**value, "resource_ledger": {"flows": [], "reconciliation": []}}],
        }
        with tempfile.TemporaryDirectory() as root:
            output = Path(root) / "report"
            write_report(report, output)
            rows = [json.loads(line) for line in (output / "battle_trace.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assert_trace_contract(rows)

    def test_cohort_report_does_not_label_paused_activity_as_settled(self):
        value = scenario()
        value["count"] = 1
        value["horizon_days"] = 1
        job = jobs_for(value)[0]
        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            attempt = output / "accounts" / job["job_id"] / "attempt-test"
            attempt.mkdir(parents=True)
            _WORKER.update(output=output, contract_hash="fixture-contract")
            descriptor = _publish_account(job, account(job["profile_id"]), attempt, 1.0, {})
            atomic_json(output / "cohort_manifest.json", {
                "scenario": value,
                "jobs": [job],
                "committed": {job["job_id"]: descriptor},
                "status": "COMPLETE_WITH_DECLARED_ASSUMPTIONS",
                "contract": {
                    "snapshot_id": "SYNTHETIC_VALIDATION_INPUT_ONLY",
                    "scenario_hash": "fixture-scenario-hash",
                    "tool_source_hashes": {},
                    "frozen_bank_files": {},
                },
            })
            build_cohort_report(output)
            rows = [json.loads(line) for line in (output / "battle_trace.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assert_trace_contract(rows)


if __name__ == "__main__":
    unittest.main()
