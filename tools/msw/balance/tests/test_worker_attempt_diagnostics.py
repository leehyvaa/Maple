"""Synthetic storage diagnostics only; never gameplay or worker-crash success evidence."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.cohort_runner import (
    _WORKER,
    _publish_account,
    _run_job,
    atomic_json,
    jobs_for,
    verify_commit,
)
from tools.msw.balance.tests.test_analysis_core import scenario
from tools.msw.balance.tests.test_cohort_runner import account


class WorkerAttemptDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.original_worker = dict(_WORKER)

    def tearDown(self):
        _WORKER.clear()
        _WORKER.update(self.original_worker)

    def _worker_fixture(self, output: Path):
        value = scenario()
        _WORKER.clear()
        _WORKER.update(
            snapshot=object(),
            adapter=object(),
            scenario=value,
            output=output,
            options={
                "simulation_work_budget": 1,
                "retained_diagnostic_budget": 0,
                "streamed_event_storage_budget": 4096,
            },
            coverage=[],
            contract_hash="fixture-contract",
        )
        return value, jobs_for(value)[0]

    def test_attempt_metadata_precedes_game_call_and_exception_contract_is_preserved(self):
        with tempfile.TemporaryDirectory() as name:
            output = Path(name)
            _scenario, job = self._worker_fixture(output)

            def fail_before_gameplay(*_args, **_kwargs):
                attempts = list((output / "accounts" / job["job_id"]).glob("attempt-*"))
                self.assertEqual(len(attempts), 1)
                metadata_path = attempts[0] / "ATTEMPT_STARTED.json"
                self.assertTrue(metadata_path.is_file())
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                self.assertEqual(metadata["status"], "STARTED_NOT_COMMITTED")
                self.assertEqual(metadata["diagnostic_scope"], "UNCOMMITTED_DIAGNOSTIC_NOT_POPULATION_RESULT")
                self.assertEqual(metadata["job"], job)
                self.assertEqual(metadata["profile"], {"id": job["profile_id"], "index": job["profile_index"]})
                self.assertEqual(metadata["contract_hash"], "fixture-contract")
                self.assertEqual(metadata["worker_pid"], os.getpid())
                self.assertIsInstance(metadata["python_version"], str)
                self.assertIsInstance(metadata["faulthandler_enabled"], bool)
                self.assertIsInstance(metadata["host_wall_time_unix_ms"], int)
                self.assertGreater(metadata["host_wall_time_unix_ms"], 0)
                self.assertLess(metadata["host_wall_time_unix_ms"], 2**53)
                raise RuntimeError("SYNTHETIC_DIAGNOSTIC_FAILURE")

            with patch("tools.msw.balance.account_simulator._simulate_account", side_effect=fail_before_gameplay):
                with self.assertRaisesRegex(RuntimeError, "SYNTHETIC_DIAGNOSTIC_FAILURE"):
                    _run_job(job)

            attempt = next((output / "accounts" / job["job_id"]).glob("attempt-*"))
            failure = json.loads((attempt / "failure.json").read_text(encoding="utf-8"))
            self.assertEqual(failure["status"], "ERROR_WORKER_ATTEMPT_NOT_COMMITTED")
            self.assertEqual(failure["population_outcome"], "UNKNOWN_NOT_CENSORED")
            self.assertEqual(failure["job_id"], job["job_id"])
            self.assertFalse((attempt / "COMMITTED.json").exists())

    def test_committed_metadata_hash_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            output = Path(name)
            _WORKER.clear()
            _WORKER.update(output=output, contract_hash="fixture-contract")
            job = jobs_for(scenario())[0]
            attempt = output / "accounts/p000-r000000/attempt-test"
            attempt.mkdir(parents=True)
            atomic_json(attempt / "ATTEMPT_STARTED.json", {
                "status": "STARTED_NOT_COMMITTED", "worker_pid": 1, "host_wall_time_unix_ms": 1})
            descriptor = _publish_account(job, account(), attempt, 1.0, {})
            self.assertIn("ATTEMPT_STARTED.json", descriptor["files"])
            verify_commit(output, descriptor)
            atomic_json(attempt / "ATTEMPT_STARTED.json", {
                "status": "STARTED_NOT_COMMITTED", "worker_pid": 999, "host_wall_time_unix_ms": 2})
            with self.assertRaises(InputError):
                verify_commit(output, descriptor)

    def test_attempt_pid_and_time_do_not_change_semantic_account_digest(self):
        with tempfile.TemporaryDirectory() as name:
            output = Path(name)
            _WORKER.clear()
            _WORKER.update(output=output, contract_hash="fixture-contract")
            job = jobs_for(scenario())[0]
            descriptors = []
            for index in range(2):
                attempt = output / f"attempt-{index}"
                attempt.mkdir()
                atomic_json(attempt / "ATTEMPT_STARTED.json", {
                    "status": "STARTED_NOT_COMMITTED",
                    "worker_pid": 100 + index,
                    "host_wall_time_unix_ms": 1000 + index,
                })
                descriptors.append(_publish_account(job, account(), attempt, 1.0 + index, {}))
            self.assertNotEqual(
                descriptors[0]["files"]["ATTEMPT_STARTED.json"],
                descriptors[1]["files"]["ATTEMPT_STARTED.json"],
            )
            self.assertEqual(descriptors[0]["semantic_sha256"], descriptors[1]["semantic_sha256"])


if __name__ == "__main__":
    unittest.main()
