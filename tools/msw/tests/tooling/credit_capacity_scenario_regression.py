"""Pure arithmetic/model tests; synthetic counters are not real play throughput."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
from credit_capacity_scenario import scenario


class CreditCapacityScenarioRegression(unittest.TestCase):
    def sample(self):
        return {'totals': {'Get': 1, 'Set': 2, 'Delete': 1},
            'checkpointKeysCreated': 1, 'checkpointKeysDeleted': 1,
            'excludedPhases': ['native login and reward settlement']}

    def test_worldwide_base_is_not_multiplied_by_instance_count(self):
        a = scenario(self.sample(), users=25, active_users=25, cycles_per_hour=600, instances=1)
        b = scenario(self.sample(), users=25, active_users=25, cycles_per_hour=600, instances=9)
        self.assertEqual(a['groups'], b['groups'])
        self.assertEqual(a['groups']['Set']['worldwideCreditsPerMinute'], 350)
        self.assertEqual(a['groups']['Delete']['worldwideCreditsPerMinute'], 100)

    def test_independent_group_deficits_cannot_borrow_unused_get_credits(self):
        value = scenario(self.sample(), users=25, active_users=25, cycles_per_hour=600)
        self.assertEqual(value['groups']['Set']['assumedConsumptionPerMinute'], 500)
        self.assertEqual(value['groups']['Get']['headroomPerMinute'], 100)
        self.assertEqual(value['groups']['Delete']['headroomPerMinute'], -150)
        self.assertEqual(value['modelStatus'], 'LOWER_BOUND_EXCEEDS_BUDGET')

    def test_two_minute_accumulation_delays_but_does_not_cure_steady_deficit(self):
        value = scenario(self.sample(), users=25, active_users=25, cycles_per_hour=600)
        self.assertAlmostEqual(value['groups']['Set']['firstUniformDeficitAfterMinutes'], 700/150)
        self.assertEqual(value['groups']['Set']['minimumDeficitAfterDuration'], 3800)
        empty = scenario(self.sample(), users=25, active_users=25, cycles_per_hour=600, initial_buffer_minutes=0)
        self.assertEqual(empty['groups']['Set']['firstUniformDeficitAfterMinutes'], 0)

    def test_fitting_partial_trace_never_claims_launch_or_native_pass(self):
        value = scenario(self.sample(), users=100, active_users=1, cycles_per_hour=1)
        self.assertEqual(value['modelStatus'], 'LOWER_BOUND_FITS_FULL_TRACE_REQUIRED')
        self.assertFalse(value['operationalPassClaimed'])
        self.assertFalse(value['nativeLoadExecuted'])
        self.assertEqual(value['missingCoverage'], ['native login and reward settlement'])

    def test_cleanup_demand_includes_deletes_and_does_not_hide_failure_orphans(self):
        value = scenario(self.sample(), users=25, active_users=25, cycles_per_hour=600)
        self.assertEqual(value['cleanup']['observedRemainingPerSuccessfulCycle'], 0)
        self.assertEqual(value['cleanup']['minimumCleanupBacklogGrowthPerMinuteAtFullDeleteBudget'], 150)
        self.assertFalse(value['cleanup']['failureCandidateDiscoveryCovered'])

    def test_boundary_zero_cost_and_no_active_users_do_not_divide_by_zero(self):
        sample = self.sample()
        sample['totals']['Get'] = 0
        value = scenario(sample, users=0, active_users=0, cycles_per_hour=0)
        self.assertIsNone(value['groups']['Get']['maximumActiveCyclesPerHourAtThisLowerBound'])
        self.assertIsNone(value['groups']['Set']['firstUniformDeficitAfterMinutes'])

    def test_invalid_population_rates_duration_and_incomplete_counters_are_rejected(self):
        for patch in [{'users': True}, {'active_users': 26}, {'cycles_per_hour': float('nan')},
                      {'cycles_per_hour': float('inf')}, {'duration_minutes': 2}, {'instances': 0},
                      {'initial_buffer_minutes': 2.01}]:
            args = {'users': 25, 'active_users': 25, 'cycles_per_hour': 600}
            args.update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                scenario(self.sample(), **args)
        with self.assertRaises(ValueError):
            scenario({'totals': {'Get': 1}}, users=1, active_users=1, cycles_per_hour=1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
