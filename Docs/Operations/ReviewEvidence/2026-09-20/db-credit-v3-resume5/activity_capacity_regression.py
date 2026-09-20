"""Synthetic arithmetic/schema checks only; no game or native workload evidence."""
import copy
import unittest

import activity_capacity as model


class ActivityCapacityRegression(unittest.TestCase):
    def setUp(self):
        self.activities = {'newAccountLogin': {'Get': 13, 'Set': 13, 'Delete': 0, 'ListSorted': 1},
                           'expeditionThroughAck': {'Get': 4, 'Set': 20, 'Delete': 3, 'ListSorted': 0},
                           'userLeave': {'Get': 0, 'Set': 1, 'Delete': 0, 'ListSorted': 0},
                           'returningColdLogin': {'Get': 13, 'Set': 0, 'Delete': 0, 'ListSorted': 1},
                           'retainedArchiveView': {'Get': 2, 'Set': 0, 'Delete': 0, 'ListSorted': 0}}
        self.spec = {'worldwideConnectedN': 25, 'safetyFraction': .75,
                     'ratesPerMinute': {name: 1 for name in self.activities},
                     'otherCreditsPerMinute': {group: 0 for group in model.ALL_GROUPS}}

    def test_worldwide_ledgers_and_activity_units_are_not_merged(self):
        result = model.mixed_activity_envelope(self.activities, self.spec)
        groups = result['independentGroups']
        self.assertEqual(groups['Get']['creditsPerMinute'], 350)
        self.assertEqual(groups['Set']['creditsPerMinute'], 350)
        self.assertEqual(groups['Delete']['creditsPerMinute'], 100)
        self.assertEqual(groups['List']['creditsPerMinute'], 60)
        self.assertEqual(groups['Set']['archivedMaximumBank'], 700)
        self.assertEqual(groups['Get']['modeledDemandPerMinute'], 32)
        self.assertEqual(groups['Set']['modeledDemandPerMinute'], 34)
        self.assertEqual(groups['Set']['analysisHeadroomPerMinute'], 228.5)

    def test_unknown_groups_and_other_work_never_become_zero_cost_or_operational_pass(self):
        self.spec['otherCreditsPerMinute']['Get'] = None
        result = model.mixed_activity_envelope(self.activities, self.spec)
        for group in ('Get', 'List', 'ListDataStorage', 'DeleteDataStorage'):
            self.assertIsNone(result['independentGroups'][group]['withinModeledSafeBudget'])
        self.assertFalse(result['fullWorkloadCovered'])
        self.assertFalse(result['operationalPassClaimed'])
        self.assertFalse(result['initialBankObserved'])
        self.assertEqual(result['launchTargetStatus'], 'UNCONFIRMED')

    def test_other_group_traffic_reduces_only_that_group_headroom(self):
        self.spec['otherCreditsPerMinute']['Set'] = 300
        result = model.mixed_activity_envelope(self.activities, self.spec)['independentGroups']
        self.assertFalse(result['Set']['withinModeledSafeBudget'])
        self.assertTrue(result['Get']['withinModeledSafeBudget'])
        self.assertEqual(result['Set']['analysisHeadroomPerMinute'], -71.5)

    def test_decimal_safe_budget_boundary_is_not_changed_by_binary_rounding(self):
        self.spec['safetyFraction'] = .7
        self.spec['ratesPerMinute'] = {name: 0 for name in self.activities}
        self.spec['ratesPerMinute']['expeditionThroughAck'] = 12.25
        result = model.mixed_activity_envelope(self.activities, self.spec)['independentGroups']['Set']
        self.assertEqual(result['analysisSafeCreditsPerMinute'], 245)
        self.assertEqual(result['modeledDemandPerMinute'], 245)
        self.assertEqual(result['analysisHeadroomPerMinute'], 0)
        self.assertTrue(result['withinModeledSafeBudget'])

    def test_missing_rates_unknown_fields_and_nonfinite_inputs_are_rejected(self):
        mutations = [lambda value: value.update(instances=2),
                     lambda value: value['ratesPerMinute'].pop('userLeave'),
                     lambda value: value['otherCreditsPerMinute'].pop('List'),
                     lambda value: value.update(worldwideConnectedN=True),
                     lambda value: value.update(safetyFraction=0),
                     lambda value: value.update(safetyFraction=1.01)]
        for invalid in (-1, True, float('nan'), float('inf')):
            mutations.append(lambda value, invalid=invalid: value['ratesPerMinute'].update(expeditionThroughAck=invalid))
        for change in mutations:
            with self.subTest(change=change):
                spec = copy.deepcopy(self.spec)
                change(spec)
                with self.assertRaises(ValueError):
                    model.mixed_activity_envelope(self.activities, spec)

    def test_retention_arrival_service_and_recovery_slack_do_not_shorten_retention(self):
        def calculate(created, calls):
            return model.retention_queue_envelope(archives_created_per_minute=created,
                eligible_cleanup_calls_per_minute=calls, max_detached_purges_per_call=1, retention_ms=604800000)
        balanced, growing, draining = calculate(1, 1), calculate(2, 1), calculate(1, 2)
        self.assertEqual(balanced['minimumRetainedReferencesAtConstantRate'], 10080)
        self.assertFalse(balanced['strictSlackForCatchingUpAfterFailure'])
        self.assertEqual(growing['expiredBacklogGrowthLowerBoundPerMinute'], 1)
        self.assertTrue(draining['strictSlackForCatchingUpAfterFailure'])
        self.assertEqual(growing['retentionMsUnchanged'], 604800000)
        self.assertFalse(growing['storageBytesOrCreditsInferredFromCounts'])
        self.assertFalse(growing['operationalPassClaimed'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
