"""Synthetic failure/recovery regressions; no game or player data is changed."""
from __future__ import annotations

import copy
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from tools.msw.balance import account_simulator, cohort_runner
from tools.msw.balance.catalog_snapshot import InputError, read_json
from tools.msw.balance.scenario_schema import validate_scenario
from tools.msw.balance.tests.test_account_simulator import FakeRuntimeAdapter, FakeSnapshot
from tools.msw.balance.tests.test_analysis_core import scenario


class CohortErrorResumeTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        previous_worker = dict(cohort_runner._WORKER)

        def restore_worker():
            cohort_runner._WORKER.clear()
            cohort_runner._WORKER.update(previous_worker)

        self.addCleanup(restore_worker)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.output = self.root / "cohort"
        self.scenario = scenario()
        self.scenario["horizon_days"] = 1
        self.scenario["count"] = 2

        class Snapshot(FakeSnapshot):
            snapshot_id = "SYNTHETIC_FAILURE_RESUME_CONTRACT"

            def __init__(self, root):
                self.root = Path(root)

            def verify(self):
                pass

        def initialize(snapshot_root, config, output, options):
            cohort_runner._WORKER.clear()
            cohort_runner._WORKER.update(
                snapshot=Snapshot(snapshot_root),
                adapter=FakeRuntimeAdapter(Path(snapshot_root), config),
                scenario=config, output=Path(output), options=options, coverage=[],
                contract_hash=read_json(Path(output) / "cohort_manifest.json")["contract_hash"],
            )

        for name, value in (
            ("CatalogSnapshot", Snapshot),
            ("validate_scenario", lambda value, _: validate_scenario(value)),
            ("tool_hashes", lambda: {"fixture": "fixed"}),
            ("_worker_initialize", initialize),
        ):
            self.stack.enter_context(patch.object(cohort_runner, name, value))

    def run_cohort(self, **options):
        return cohort_runner.run_cohort(self.root, self.scenario, self.output, **options)

    def test_resume_retries_only_the_uncommitted_worker_and_preserves_failure_evidence(self):
        simulate = account_simulator._simulate_account
        calls = []

        def fail_once(*args, **kwargs):
            replica = args[5]
            calls.append(replica)
            if replica == 0 and calls.count(0) == 1:
                raise RuntimeError("synthetic interruption before account commit")
            return simulate(*args, **kwargs)

        with patch.object(account_simulator, "_simulate_account", side_effect=fail_once):
            first = self.run_cohort()
            self.assertEqual(first["status"], "PARTIAL_EXECUTION_ERRORS")
            saved = copy.deepcopy(first["committed"]["p000-r000001"])
            failures = {path: path.read_bytes() for path in self.output.glob("accounts/*/attempt-*/failure.json")}
            self.assertEqual(len(failures), 1)
            resumed = self.run_cohort(resume=True)

        self.assertEqual(calls, [0, 1, 0], "--resume must retry the account without a committed shard")
        self.assertEqual(resumed["status"], "COMPLETE_WITH_DECLARED_ASSUMPTIONS")
        self.assertEqual(resumed["error_accounts"], 0)
        self.assertEqual(resumed["invocations"][-1]["requested_jobs"], 1)
        self.assertEqual(resumed["committed"]["p000-r000001"], saved)
        for path, raw in failures.items():
            self.assertEqual(path.read_bytes(), raw)
        for descriptor in resumed["committed"].values():
            cohort_runner.verify_commit(self.output, descriptor)

    def test_resume_recovers_valid_shard_after_parent_manifest_write_failed(self):
        atomic_json = cohort_runner.atomic_json
        failed = False

        def fail_parent_once(path, value):
            nonlocal failed
            completed = value.get("committed", {}).get("p000-r000000", {})
            if (path == self.output / "cohort_manifest.json" and not failed
                    and value.get("status") == "RUNNING" and completed.get("directory")):
                failed = True
                raise OSError("synthetic parent-manifest write failure after shard commit")
            return atomic_json(path, value)

        with patch.object(cohort_runner, "atomic_json", side_effect=fail_parent_once), \
                patch.object(cohort_runner, "_run_job", wraps=cohort_runner._run_job) as run_job:
            first = self.run_cohort()
            self.assertTrue(failed)
            self.assertEqual(first["committed"]["p000-r000000"]["status"], "ERROR_WORKER")
            markers = list(self.output.glob("accounts/p000-r000000/attempt-*/COMMITTED.json"))
            self.assertEqual(len(markers), 1)
            expected = read_json(markers[0])
            saved = copy.deepcopy(first["committed"]["p000-r000001"])
            resumed = self.run_cohort(resume=True)
            self.assertEqual(run_job.call_count, 2, "A valid committed shard must not be executed again")

        self.assertEqual(resumed["status"], "COMPLETE_WITH_DECLARED_ASSUMPTIONS")
        self.assertEqual(resumed["invocations"][-1]["requested_jobs"], 0)
        self.assertEqual(resumed["committed"]["p000-r000000"], expected)
        self.assertEqual(resumed["committed"]["p000-r000001"], saved)

    def test_resume_keeps_a_committed_incomplete_account(self):
        simulate = account_simulator._simulate_account

        def incomplete(*args, **kwargs):
            value = simulate(*args, **kwargs)
            value["status"] = "INCOMPLETE"
            return value

        with patch.object(account_simulator, "_simulate_account", side_effect=incomplete), \
                patch.object(cohort_runner, "_run_job", wraps=cohort_runner._run_job) as run_job:
            first = self.run_cohort()
            resumed = self.run_cohort(resume=True)
            self.assertEqual(run_job.call_count, 2)
        self.assertEqual(resumed["committed"], first["committed"])
        self.assertEqual(resumed["status"], "PARTIAL_EXECUTION_ERRORS")

    def test_resume_rejects_previously_invalidated_cohort_even_if_inputs_are_restored(self):
        calls = 0

        def changed_during_first_run():
            nonlocal calls
            calls += 1
            return {"fixture": "fixed" if calls == 1 else "changed"}

        with patch.object(cohort_runner, "tool_hashes", side_effect=changed_during_first_run):
            first = self.run_cohort()
        self.assertEqual(first["status"], "INVALIDATED_INPUT_CHANGED_DURING_EXECUTION")
        before = {path.relative_to(self.output).as_posix(): path.read_bytes()
                  for path in self.output.rglob("*") if path.is_file()}

        with patch.object(cohort_runner, "tool_hashes", return_value={"fixture": "fixed"}), \
                self.assertRaisesRegex(InputError, "invalidated.*fresh output"):
            self.run_cohort(resume=True)

        after = {path.relative_to(self.output).as_posix(): path.read_bytes()
                 for path in self.output.rglob("*") if path.is_file()}
        self.assertEqual(after, before, "Rejected resume must preserve every existing evidence byte")

    def test_snapshot_verification_failure_persists_invalidation_before_raising(self):
        with patch.object(cohort_runner.CatalogSnapshot, "verify",
                          side_effect=InputError("synthetic snapshot input changed during execution")):
            with self.assertRaisesRegex(InputError, "snapshot input changed"):
                self.run_cohort()

        manifest = read_json(self.output / "cohort_manifest.json")
        self.assertEqual(manifest["status"], "INVALIDATED_INPUT_CHANGED_DURING_EXECUTION")

        with patch.object(cohort_runner.CatalogSnapshot, "verify", return_value=None), \
                self.assertRaisesRegex(InputError, "invalidated.*fresh output"):
            self.run_cohort(resume=True)

    def test_resume_still_rejects_conflicting_committed_shards(self):
        self.run_cohort()
        marker = next(self.output.glob("accounts/p000-r000000/attempt-*/COMMITTED.json"))
        descriptor = read_json(marker)
        conflicting = copy.deepcopy(descriptor)
        conflicting["semantic_sha256"] = "conflicting-synthetic-result"
        duplicate = self.output / "accounts/p000-r000000/attempt-conflict/COMMITTED.json"
        cohort_runner.atomic_json(duplicate, conflicting)
        with self.assertRaisesRegex(InputError, "Conflicting committed attempts"):
            self.run_cohort(resume=True)


if __name__ == "__main__":
    unittest.main()
