"""Synthetic cohort storage/recovery tests; no invented player evidence."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.msw.balance.account_simulator import _simulate_account
from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.cohort_report import build_cohort_report
from tools.msw.balance.cohort_runner import (_WORKER, _publish_account, atomic_json, file_hash,
                                            iter_account_events, jobs_for, verify_commit, run_cohort)
from tools.msw.balance.event_journal import EventJournal
from tools.msw.balance.tests.test_account_simulator import FakeSnapshot, FakeRuntimeAdapter
from tools.msw.balance.tests.test_analysis_core import scenario
from tools.msw.balance.scenario_schema import validate_scenario


def account():
    return {"status": "COMPLETE", "profile_id": "free", "seed": 7, "replica": 0,
            "initial_state": {"resources": {"gold": 0}}, "opening_balances": {"resources.gold": 0},
            "final_state": {"resources": {"gold": 10}},
            "metrics": {"completed_runs": 1, "run_history": [{"dungeon_id": "DUN_LOW_FOREST", "cleared": True}]},
            "daily": [{"day": 0, "completed_runs": 1, "end_snapshot": {"gold": 10}}],
            "milestones": {"one": 100}, "milestone_status": {"one": "REACHED"},
            "events": [{"time_ms": 100, "kind": "STATE_DELTA", "domain": "economy", "resource_id": "resources.gold",
                        "delta": 10, "reason": "EXPEDITION", "source": "SYNTHETIC_VALIDATION_INPUT_ONLY",
                        "details": {"before": 0, "after": 10}}]}


class CohortTests(unittest.TestCase):
    def setUp(self):
        self.original_worker = dict(_WORKER)

    def tearDown(self):
        _WORKER.clear(); _WORKER.update(self.original_worker)

    def test_publish_hash_sequence_and_corruption_rejection(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root)
            attempt = output / "accounts/p000-r000000/attempt-test"; attempt.mkdir(parents=True)
            _WORKER.update(output=output, contract_hash="fixture-contract")
            job = jobs_for(scenario())[0]
            committed = _publish_account(job, account(), attempt, 1.0, {})
            verify_commit(output, committed)
            self.assertEqual(list(iter_account_events(output, committed)), account()["events"])
            self.assertEqual(json.loads((attempt / "account.json").read_text(encoding="utf-8"))["resource_ledger"]["status"], "PASS")
            (attempt / "events.jsonl.gz").write_bytes(b"corrupt")
            with self.assertRaises(InputError):
                verify_commit(output, committed)

    def test_completed_account_digest_ignores_attempt_path_and_host_time(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root); _WORKER.update(output=output, contract_hash="fixture-contract")
            job = jobs_for(scenario())[0]
            descriptors = []
            for index in range(2):
                path = output / f"attempt-{index}"; path.mkdir()
                value = account(); value["events"][0]["details"]["host_timing_ms"] = {"total": index * 100}
                descriptors.append(_publish_account(job, value, path, index + 1.0, {}))
            self.assertEqual(descriptors[0]["semantic_sha256"], descriptors[1]["semantic_sha256"])

    def test_disk_summary_keeps_not_run_in_denominator(self):
        with tempfile.TemporaryDirectory() as root:
            output = Path(root); _WORKER.update(output=output, contract_hash="fixture-contract")
            value = scenario()
            jobs = jobs_for(value)
            attempt = output / "accounts/p000-r000000/attempt-test"; attempt.mkdir(parents=True)
            descriptor = _publish_account(jobs[0], account(), attempt, 1, {})
            atomic_json(output / "cohort_manifest.json", {"scenario": value, "jobs": jobs,
                "committed": {jobs[0]["job_id"]: descriptor}, "status": "PAUSED_COHORT_WORK_BUDGET"})
            summary = build_cohort_report(output)
            target = summary["profiles"][0]["targets"][0]
            self.assertEqual(target["population"], 2)
            self.assertEqual(target["reached"], 1)
            self.assertEqual(target["unknown"], 1)
            self.assertIsNone(target["p90_days"])
            self.assertEqual(summary["profiles"][0]["economy"]["gold"]["net"], 10)
            gold = next(row for row in summary["profiles"][0]["daily_series"] if row["metric"] == "end_snapshot.gold")
            self.assertEqual(gold["p50"], 10)
            self.assertTrue((output / "profile_summary.csv").is_file())
            self.assertTrue((output / "expedition_level_energy_trace.csv").is_file())
            self.assertTrue((output / "expedition_xp_trace.csv").is_file())
            self.assertTrue((output / "playtime_milestones.csv").is_file())
            self.assertTrue((output / "wait_intervals.csv").is_file())
            self.assertTrue((output / "battle_trace.jsonl").is_file())
            self.assertTrue((output / "xp_reconciliation.json").is_file())
            self.assertTrue((output / "diagnostic_manifest.json").is_file())

    def test_journal_and_in_memory_account_loop_equal(self):
        value = scenario(); value["count"] = 1; value["horizon_days"] = 1
        with tempfile.TemporaryDirectory() as root:
            def run(factory=None):
                return _simulate_account(FakeSnapshot(), FakeRuntimeAdapter(FakeSnapshot.root, value), value,
                    value["profiles"][0], 0, 0, [], [], event_sink_factory=factory, simulation_work_budget=1000)
            expected = run()
            journals = []
            def factory(control):
                journal = EventJournal(Path(root) / "events.partial", control, retained_diagnostics=1)
                journals.append(journal); return journal
            observed = run(factory)
            observed["events"] = list(observed["events"])
            self.assertEqual(observed, expected)
            self.assertGreater(len(observed["events"]), len(journals[0].retained))
            journals[0].finish()

    def test_committed_account_resume_and_commit_window_recovery(self):
        value = scenario(); value["horizon_days"] = 1
        class Snapshot(FakeSnapshot):
            snapshot_id = "SYNTHETIC_COHORT_CONTRACT"
            def __init__(self, root): self.root = Path(root)
            def verify(self): pass
        calls = []
        def initialize(snapshot_root, config, output, options):
            _WORKER.clear()
            _WORKER.update(snapshot=Snapshot(snapshot_root), adapter=FakeRuntimeAdapter(Path(snapshot_root), config),
                scenario=config, output=Path(output), options=options, coverage=[],
                contract_hash=json.loads((Path(output) / "cohort_manifest.json").read_text(encoding="utf-8"))["contract_hash"])
            calls.append(output)
        with tempfile.TemporaryDirectory() as root, \
                patch("tools.msw.balance.cohort_runner.CatalogSnapshot", Snapshot), \
                patch("tools.msw.balance.cohort_runner.validate_scenario", lambda s, _: validate_scenario(s)), \
                patch("tools.msw.balance.cohort_runner.tool_hashes", lambda: {"fixture": "fixed"}), \
                patch("tools.msw.balance.cohort_runner._worker_initialize", initialize):
            output = Path(root) / "resumed"
            first = run_cohort(Path(root), value, output, max_accounts=1)
            self.assertEqual(first["status"], "PAUSED_COHORT_WORK_BUDGET")
            original_descriptor = copy.deepcopy(first["committed"])
            # Emulate power loss after a valid shard commit but before the parent manifest write.
            first["committed"] = {}
            atomic_json(output / "cohort_manifest.json", first)
            resumed = run_cohort(Path(root), value, output, resume=True)
            self.assertEqual(resumed["status"], "COMPLETE_WITH_DECLARED_ASSUMPTIONS")
            self.assertEqual(resumed["committed"]["p000-r000000"], original_descriptor["p000-r000000"])
            uninterrupted = run_cohort(Path(root), value, Path(root) / "continuous")
            self.assertEqual({k: r["semantic_sha256"] for k, r in resumed["committed"].items()},
                             {k: r["semantic_sha256"] for k, r in uninterrupted["committed"].items()})
            changed = copy.deepcopy(value); changed["seed"] += 1
            with self.assertRaisesRegex(InputError, "contract changed"):
                run_cohort(Path(root), changed, output, resume=True)


if __name__ == "__main__":
    unittest.main()
