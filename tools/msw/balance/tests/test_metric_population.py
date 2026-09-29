"""Sparse metric populations must not certify a full-cohort design goal.

Inputs model the simulator's sparse boss/dungeon clear counters; these are
synthetic statistics fixtures, not measured player progression.
"""
import copy
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.cohort_report import build_cohort_report
from tools.msw.balance.cohort_runner import _WORKER, _publish_account, atomic_json, jobs_for
from tools.msw.balance.compare import evaluate_goals
from tools.msw.balance.metrics import summarize
from tools.msw.balance.tests.test_analysis_core import scenario
from tools.msw.balance.tests.test_cohort_runner import account


METRIC = "boss_clears.DUN_LOW_FOREST"


def population():
    first = account()
    first["metrics"]["boss_clears"] = {"DUN_LOW_FOREST": 1}
    second = copy.deepcopy(first)
    second["seed"] += 1
    second["replica"] = 1
    second["metrics"]["boss_clears"] = {}
    return [first, second]


def goals():
    return {"schema_version": 1, "goals": [{"id": "population-boss-clear",
        "profile_id": "free", "metric": METRIC, "statistic": "mean",
        "operator": ">=", "value": .75}]}


class MetricPopulationTests(unittest.TestCase):
    def disk_summary(self, accounts):
        previous = dict(_WORKER)
        try:
            with tempfile.TemporaryDirectory() as root:
                output = Path(root)
                _WORKER.clear()
                _WORKER.update(output=output, contract_hash="synthetic-metric-population")
                config = scenario()
                jobs = jobs_for(config)
                committed = {}
                for job, value in zip(jobs, accounts):
                    attempt = output / "accounts" / job["job_id"] / "attempt-test"
                    attempt.mkdir(parents=True)
                    committed[job["job_id"]] = _publish_account(job, value, attempt, 0, {})
                atomic_json(output / "cohort_manifest.json", {
                    "scenario": config, "jobs": jobs, "committed": committed,
                    "status": "COMPLETE_WITH_DECLARED_ASSUMPTIONS",
                })
                return build_cohort_report(output)
        finally:
            _WORKER.clear()
            _WORKER.update(previous)

    def test_in_memory_summary_does_not_mark_missing_metric_as_fully_observed(self):
        result = summarize({"accounts": population()}, scenario())
        metric = result["profiles"][0]["metrics"][METRIC]
        self.assertEqual((metric["n"], metric["population"]), (1, 2))
        self.assertEqual(metric["mean"], 1)
        self.assertEqual(metric["unknown"], 1)
        self.assertEqual(metric["status"], "PARTIAL_POPULATION")

    def test_disk_summary_preserves_missing_metric_population(self):
        result = self.disk_summary(population())
        metric = result["profiles"][0]["metrics"][METRIC]
        self.assertEqual((metric["n"], metric["population"]), (1, 2))
        self.assertEqual(metric["unknown"], 1)
        self.assertEqual(metric["status"], "PARTIAL_POPULATION")

    def test_sparse_metric_cannot_pass_a_population_goal(self):
        for build in (lambda values: summarize({"accounts": values}, scenario()), self.disk_summary):
            with self.subTest(builder=build.__name__):
                summary = build(population())
                result = evaluate_goals({"summary": summary}, goals())[0]
                self.assertEqual(result["status"], "UNKNOWN")
                self.assertEqual(result["evidence"], "INCOMPLETE_METRIC_POPULATION")
                self.assertIsNone(result["value"])

    def test_explicit_zero_counts_remain_observed_and_goal_fails(self):
        accounts = population()
        accounts[1]["metrics"]["boss_clears"]["DUN_LOW_FOREST"] = 0
        for build in (lambda values: summarize({"accounts": values}, scenario()), self.disk_summary):
            with self.subTest(builder=build.__name__):
                summary = build(copy.deepcopy(accounts))
                metric = summary["profiles"][0]["metrics"][METRIC]
                self.assertEqual(metric["unknown"], 0)
                self.assertEqual(metric["mean"], .5)
                self.assertEqual(metric["status"], "OBSERVED")
                self.assertEqual(evaluate_goals({"summary": summary}, goals())[0]["status"], "FAIL")

    def test_incomplete_account_is_counted_once_not_twice(self):
        accounts = population()
        accounts[1]["status"] = "INCOMPLETE"
        for build in (lambda values: summarize({"accounts": values}, scenario()), self.disk_summary):
            with self.subTest(builder=build.__name__):
                summary = build(copy.deepcopy(accounts))
                metric = summary["profiles"][0]["metrics"][METRIC]
                self.assertEqual(metric["unknown"], 1)
                self.assertEqual(metric["n"] + metric["unknown"], metric["population"])


if __name__ == "__main__":
    unittest.main()
